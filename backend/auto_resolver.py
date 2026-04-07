"""
仮想取引の自動解決モジュール。

Botサイクルごとにオープン中のトレードをチェックし、
マーケットが解決済みであれば自動的に勝敗を記録する。

解決の判定方法:
- Gamma API でマーケットを取得
- closed=True かつ outcomePrices が [1, 0] or [0, 1] になっていれば解決済み
- トレードの side (YES/NO) と勝利トークンを照合して勝敗を判定
"""
import json
import logging
import requests
from paper_trades import _load, resolve_trade

logger = logging.getLogger(__name__)

GAMMA_API = "https://gamma-api.polymarket.com"


def _fetch_market_result(condition_id: str) -> str | None:
    """
    condition_id でマーケットを検索し、勝利した outcome ("YES" or "NO") を返す。
    未解決の場合は None を返す。
    """
    try:
        r = requests.get(
            f"{GAMMA_API}/markets",
            params={"conditionId": condition_id},
            timeout=10,
        )
        r.raise_for_status()
        data = r.json()
        if not data:
            return None
        m = data[0]

        if not m.get("closed"):
            return None

        outcomes = json.loads(m.get("outcomes", "[]"))
        prices = json.loads(m.get("outcomePrices", "[]"))

        # 勝利トークンの価格は 1.0 になる
        for outcome, price in zip(outcomes, prices):
            if float(price) >= 0.99:
                return outcome.upper()  # "YES" or "NO"

        return None
    except Exception as e:
        logger.debug(f"マーケット結果取得エラー ({condition_id[:12]}...): {e}")
        return None


def _get_condition_id_from_token(token_id: str) -> str | None:
    """token_id から conditionId を逆引きする。"""
    try:
        r = requests.get(
            f"{GAMMA_API}/markets",
            params={"clobTokenIds": token_id},
            timeout=10,
        )
        r.raise_for_status()
        data = r.json()
        if data:
            return data[0].get("conditionId")
        return None
    except Exception:
        return None


def auto_resolve_trades() -> int:
    """
    オープン中のトレードを確認し、解決済みのものを自動解決する。
    解決したトレード数を返す。
    """
    trades = _load()
    open_trades = [t for t in trades if t["status"] == "open"]

    if not open_trades:
        return 0

    resolved_count = 0
    for trade in open_trades:
        token_id = trade.get("token_id", "")
        side = trade.get("side", "")

        condition_id = _get_condition_id_from_token(token_id)
        if not condition_id:
            continue

        winner = _fetch_market_result(condition_id)
        if winner is None:
            continue  # まだ未解決

        won = (winner == side)
        result = resolve_trade(trade["id"], won)
        if result:
            resolved_count += 1
            logger.info(
                f"自動解決 #{trade['id']} {side} → {'勝' if won else '負'} "
                f"PnL={result['pnl']:+.2f} USDC | {trade['question'][:50]}"
            )

    return resolved_count
