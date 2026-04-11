"""
仮想取引の自動解決モジュール。

Botサイクルごとにオープン中のトレードをチェックし、
マーケットが解決済みであれば自動的に勝敗を記録する。

解決の判定方法:
- CLOB API GET /markets/{condition_id} を使い tokens[].winner フィールドで判定
- condition_id が未保存のトレードは Gamma API スキャンで補完し、見つかったら保存する
"""
import json
import logging
import requests
from paper_trades import _load, _save, resolve_trade

logger = logging.getLogger(__name__)

CLOB_API = "https://clob.polymarket.com"
GAMMA_API = "https://gamma-api.polymarket.com"

# 一時キャッシュ: token_id -> condition_id（プロセス内メモリ）
_token_condition_cache: dict[str, str] = {}

# スキャン開始オフセット（前回の終端を記憶して次回は続きから）
_scan_offset: int = 0


def _fetch_winner_from_clob(condition_id: str) -> str | None:
    """
    CLOB API でマーケットを取得し、勝利した outcome ("YES" or "NO") を返す。
    未解決の場合は None を返す。
    """
    try:
        r = requests.get(f"{CLOB_API}/markets/{condition_id}", timeout=10)
        if r.status_code == 404:
            return None
        r.raise_for_status()
        data = r.json()

        if not data.get("closed"):
            return None

        for token in data.get("tokens", []):
            if token.get("winner"):
                outcome = token.get("outcome", "").upper()
                if outcome in ("YES", "NO"):
                    return outcome

        return None
    except Exception as e:
        logger.debug(f"CLOB マーケット取得エラー ({condition_id[:16]}...): {e}")
        return None


def _scan_and_persist_condition_ids(token_ids: set[str]) -> dict[str, str]:
    """
    Gamma API を MAX_PAGES ページスキャンして token_id -> condition_id を返す。
    見つかったマッピングは paper_trades.json にも保存する。
    """
    global _scan_offset
    MAX_PAGES = 100  # 1サイクルあたり最大100ページ（10,000マーケット）
    found: dict[str, str] = {}
    remaining = set(token_ids)

    start_page = _scan_offset
    for i in range(MAX_PAGES):
        if not remaining:
            break
        page = start_page + i
        try:
            r = requests.get(
                f"{GAMMA_API}/markets",
                params={
                    "closed": "true",
                    "limit": 100,
                    "offset": page * 100,
                    "order": "id",
                    "ascending": "false",
                },
                timeout=15,
            )
            r.raise_for_status()
            data = r.json()
        except Exception as e:
            logger.debug(f"Gamma スキャンエラー (page={page}): {e}")
            break

        if not data:
            _scan_offset = 0  # リセット（全てスキャン済み）
            break

        for m in data:
            try:
                clob_ids = json.loads(m.get("clobTokenIds", "[]"))
            except Exception:
                continue
            condition_id = m.get("conditionId", "")
            if not condition_id:
                continue
            for cid in clob_ids:
                if cid in remaining:
                    found[cid] = condition_id
                    remaining.discard(cid)

        _scan_offset = page + 1

    if found:
        logger.info(f"Gamma スキャン: {len(found)}件の condition_id を発見・保存")
        # paper_trades.json に condition_id を永続化
        trades = _load()
        updated = False
        for t in trades:
            if t.get("token_id") in found and not t.get("condition_id"):
                t["condition_id"] = found[t["token_id"]]
                updated = True
        if updated:
            _save(trades)

    if remaining:
        logger.debug(f"Gamma スキャン: {len(remaining)}件未解決（次回サイクルで継続）")

    return found


def auto_resolve_trades() -> int:
    """
    オープン中のトレードを確認し、解決済みのものを自動解決する。
    解決したトレード数を返す。
    """
    trades = _load()
    open_trades = [t for t in trades if t["status"] == "open"]

    if not open_trades:
        return 0

    # condition_id が未保存かつキャッシュにもないトレードを収集
    missing_token_ids = {
        t["token_id"]
        for t in open_trades
        if not t.get("condition_id") and t.get("token_id")
        and t["token_id"] not in _token_condition_cache
    }

    # Gamma API スキャンで condition_id を補完し、JSONにも永続化
    if missing_token_ids:
        new_mappings = _scan_and_persist_condition_ids(missing_token_ids)
        _token_condition_cache.update(new_mappings)
        # スキャン後に再読み込み（condition_idが更新されている可能性）
        trades = _load()
        open_trades = [t for t in trades if t["status"] == "open"]

    resolved_count = 0
    for trade in open_trades:
        condition_id = trade.get("condition_id") or _token_condition_cache.get(trade.get("token_id", ""))
        side = trade.get("side", "")

        if not condition_id:
            continue

        winner = _fetch_winner_from_clob(condition_id)
        if winner is None:
            continue  # 未解決またはバイナリ以外

        won = (winner == side)
        result = resolve_trade(trade["id"], won)
        if result:
            resolved_count += 1
            logger.info(
                f"自動解決 #{trade['id']} {side} → {'勝' if won else '負'} "
                f"PnL={result['pnl']:+.2f} USDC | {trade.get('question','')[:50]}"
            )

    return resolved_count
