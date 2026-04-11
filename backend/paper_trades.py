"""
仮想取引（ペーパートレード）の記録・管理モジュール。

取引はJSONファイル（/app/paper_trades.json）に永続化される。
Dockerのボリュームマウント（./backend:/app）により、コンテナ再起動後も保持される。

各トレードの記録:
    id        : 連番
    timestamp : 記録日時 (ISO 8601)
    question  : マーケットの質問文
    token_id  : 対象トークンID
    side      : "YES" or "NO"
    price     : 約定仮想価格（0〜1）
    size      : 仮想取引サイズ（USDC）
    market_prob : 取引時点の市場確率
    ai_prob   : AIが推定した確率
    edge      : ai_prob - market_prob
    status    : "open" | "won" | "lost"  (解決後に更新)
    pnl       : 損益 USDC（解決後に更新）
"""
import json
import logging
import os
from datetime import datetime, timezone
from typing import Optional

logger = logging.getLogger(__name__)

TRADES_FILE = os.path.join(os.path.dirname(__file__), "paper_trades.json")


def _load() -> list[dict]:
    if not os.path.exists(TRADES_FILE):
        return []
    try:
        with open(TRADES_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"ペーパートレード読み込みエラー: {e}")
        return []


def _save(trades: list[dict]):
    try:
        with open(TRADES_FILE, "w", encoding="utf-8") as f:
            json.dump(trades, f, ensure_ascii=False, indent=2)
    except Exception as e:
        logger.error(f"ペーパートレード保存エラー: {e}")


def record_trade(
    question: str,
    token_id: str,
    side: str,
    price: float,
    size: float,
    market_prob: float,
    ai_prob: float,
    edge: float,
    condition_id: str = "",
) -> dict:
    """仮想トレードを記録して返す"""
    trades = _load()
    trade_id = len(trades) + 1

    trade = {
        "id": trade_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "question": question,
        "condition_id": condition_id,
        "token_id": token_id,
        "side": side,
        "price": round(price, 4),
        "size": round(size, 2),
        "market_prob": round(market_prob, 4),
        "ai_prob": round(ai_prob, 4),
        "edge": round(edge, 4),
        "status": "open",
        "pnl": None,
    }

    trades.append(trade)
    _save(trades)
    logger.info(
        f"[DRY RUN] #{trade_id} {side} {size:.1f} USDC @ {price:.2f} "
        f"edge={edge:+.2f} | {question[:50]}"
    )
    return trade


def get_all_trades() -> list[dict]:
    return _load()


def get_summary() -> dict:
    """ペーパートレードのサマリーを返す"""
    trades = _load()
    if not trades:
        return {
            "total_trades": 0,
            "open": 0,
            "won": 0,
            "lost": 0,
            "total_pnl_usdc": 0.0,
            "win_rate": None,
            "total_invested_usdc": 0.0,
            "roi_pct": None,
        }

    open_trades = [t for t in trades if t["status"] == "open"]
    won = [t for t in trades if t["status"] == "won"]
    lost = [t for t in trades if t["status"] == "lost"]
    resolved = won + lost

    total_pnl = sum(t["pnl"] for t in resolved if t["pnl"] is not None)
    total_invested = sum(t["size"] for t in trades)
    win_rate = len(won) / len(resolved) if resolved else None
    roi = (total_pnl / total_invested * 100) if total_invested > 0 else None

    # 未解決トレードの期待PnL（エッジ × サイズ）
    expected_open_pnl = sum(t["size"] * abs(t["edge"]) for t in open_trades)

    return {
        "total_trades": len(trades),
        "open": len(open_trades),
        "won": len(won),
        "lost": len(lost),
        "total_pnl_usdc": round(total_pnl, 2),
        "expected_open_pnl_usdc": round(expected_open_pnl, 2),
        "win_rate": round(win_rate, 3) if win_rate is not None else None,
        "total_invested_usdc": round(total_invested, 2),
        "roi_pct": round(roi, 2) if roi is not None else None,
    }


def resolve_trade(trade_id: int, won: bool) -> Optional[dict]:
    """
    マーケット解決後に呼び出し、トレードの結果を記録する。
    won=True の場合: 投資額 / 価格 の払い戻しが得られると仮定。
    """
    trades = _load()
    for t in trades:
        if t["id"] == trade_id and t["status"] == "open":
            if won:
                # 払い戻し = size / price（ペイアウト1ドル前提）
                payout = t["size"] / t["price"]
                t["pnl"] = round(payout - t["size"], 2)
                t["status"] = "won"
            else:
                t["pnl"] = -t["size"]
                t["status"] = "lost"
            _save(trades)
            return t
    return None
