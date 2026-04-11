"""
ボットのメインループ。FastAPI startup イベントで非同期タスクとして起動する。

- サイクル間隔: 3分（ニュース発生直後のエッジを捉える）
- ポジションサイジング: エッジに比例するスケーリング（最大500 USDC）
- 日次損失上限: MAX_DAILY_LOSS を超えたらその日のトレードを停止
- AI: Claude claude-opus-4-6 + Brave Search ニュースコンテキスト
- 注文: DRY_RUN=true → paper_trades.py に仮想記録 / false → py-clob-client
"""
import asyncio
import logging
from datetime import date
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from market_service import fetch_markets
from market_scorer import select_top_markets
from ai_engine import ai_probability
from edge_detector import detect_edge
from trader import place_order
from auto_resolver import auto_resolve_trades
import config

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# 日次損益の追跡（コンテナ再起動でリセット。DRY_RUNでは期待値ベースの推定値）
_daily_pnl: dict[date, float] = {}

# 最後のBot分析結果（ダッシュボード表示用）
_last_market_analysis: list[dict] = []

# 当日取引済みマーケットのセット（重複取引防止）
_traded_today: dict[date, set] = {}


def get_daily_pnl() -> float:
    return _daily_pnl.get(date.today(), 0.0)


def record_trade_pnl(pnl: float):
    today = date.today()
    _daily_pnl[today] = _daily_pnl.get(today, 0.0) + pnl


def calc_trade_size(edge: float) -> float:
    """エッジの大きさに比例してトレードサイズを決定する（最大 MAX_TRADE_SIZE）"""
    multiplier = abs(edge) / config.EDGE_THRESHOLD
    return min(config.TRADE_SIZE_BASE * multiplier, config.MAX_TRADE_SIZE)


def run():
    mode = "[DRY RUN] " if config.DRY_RUN else ""
    logger.info(f"=== {mode}ボット起動 ===")

    # オープン中の仮想トレードを自動解決
    if config.DRY_RUN:
        resolved = auto_resolve_trades()
        if resolved:
            logger.info(f"自動解決: {resolved}件のトレードが解決されました")

    daily_pnl = get_daily_pnl()
    if daily_pnl <= -config.MAX_DAILY_LOSS:
        logger.warning(f"日次損失上限 ({config.MAX_DAILY_LOSS} USDC) に達しました。本日のトレードを停止します。")
        return

    markets = fetch_markets()
    logger.info(f"取得マーケット数: {len(markets)}")
    markets = select_top_markets(markets)

    today = date.today()
    if today not in _traded_today:
        _traded_today[today] = set()
    traded_today = _traded_today[today]

    trade_count = 0
    analysis_results = []
    for m in markets:
        try:
            question = m.get("question", "")
            tokens = m.get("tokens", [])
            if not tokens:
                continue

            yes_token = next((t for t in tokens if t.get("outcome", "").upper() == "YES"), None)
            no_token = next((t for t in tokens if t.get("outcome", "").upper() == "NO"), None)
            if not yes_token:
                continue

            market_prob = float(yes_token.get("price", 0.5) or 0.5)

            ai_prob = ai_probability(question, market_prob)
            signal, edge = detect_edge(market_prob, ai_prob)

            analysis_results.append({
                "question": question,
                "market_prob": round(market_prob, 4),
                "ai_prob": round(ai_prob, 4),
                "edge": round(edge, 4),
                "volume": m.get("volumeNum") or m.get("volume"),
            })

            logger.info(
                f"[{question[:60]}] market={market_prob:.2f} ai={ai_prob:.2f} edge={edge:+.2f}"
            )

            if signal:
                if question in traded_today:
                    logger.debug(f"スキップ（当日取引済み）: {question[:50]}")
                    continue
                side = "YES" if edge > 0 else "NO"
                size = calc_trade_size(edge)

                if side == "NO":
                    if not no_token:
                        logger.warning(f"NOトークンが見つかりません: {question[:40]}")
                        continue
                    token_id = no_token["token_id"]
                    price = float(no_token.get("price", 1 - market_prob) or (1 - market_prob))
                else:
                    token_id = yes_token["token_id"]
                    price = market_prob

                condition_id = m.get("conditionId", "")
                logger.info(f"  → {mode}TRADE: {side}  size={size:.1f} USDC  price={price:.2f}")
                place_order(
                    token_id, side, size, price,
                    question=question,
                    market_prob=market_prob,
                    ai_prob=ai_prob,
                    edge=edge,
                    condition_id=condition_id,
                )

                traded_today.add(question)
                record_trade_pnl(size * abs(edge))
                trade_count += 1

        except Exception as e:
            logger.error(f"マーケット処理エラー ({m.get('question', '?')[:40]}): {e}")

    global _last_market_analysis
    _last_market_analysis = sorted(analysis_results, key=lambda x: abs(x["edge"]), reverse=True)
    logger.info(f"=== サイクル完了: {mode}トレード {trade_count}件 / 日次期待PnL: {get_daily_pnl():.1f} USDC ===")


async def run_bot():
    while True:
        try:
            run()
        except Exception as e:
            logger.error(f"ボットループエラー: {e}")
        await asyncio.sleep(config.BOT_INTERVAL)


@app.on_event("startup")
async def start_bot():
    asyncio.create_task(run_bot())


@app.get("/markets")
def get_markets():
    return _last_market_analysis


@app.get("/health")
def health():
    return {
        "status": "ok",
        "dry_run": config.DRY_RUN,
        "daily_expected_pnl_usdc": get_daily_pnl(),
    }


@app.get("/paper-trades")
def get_paper_trades():
    """仮想取引の一覧（DRY_RUN=true のときのみ有効）"""
    from paper_trades import get_all_trades, get_summary
    return {
        "summary": get_summary(),
        "trades": get_all_trades(),
    }


@app.post("/paper-trades/{trade_id}/resolve")
def resolve_paper_trade(trade_id: int, won: bool):
    """
    マーケット解決後に手動で勝敗を記録する。
    例: POST /paper-trades/3/resolve?won=true
    """
    from paper_trades import resolve_trade
    result = resolve_trade(trade_id, won)
    if result is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Trade not found or already resolved")
    return result


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=False)
