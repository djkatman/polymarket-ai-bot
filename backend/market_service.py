"""
Polymarket Gamma API からトレード可能なマーケットを取得する。

CLOB API（clob.polymarket.com）は古いマーケットを先頭に返すため、
現在アクティブなマーケットが取得できない。
Gamma API（gamma-api.polymarket.com）を使うことで現在のマーケットを取得できる。
"""
import json
import logging
import requests
from datetime import datetime, timezone, timedelta
import config

logger = logging.getLogger(__name__)

GAMMA_API = "https://gamma-api.polymarket.com"


def fetch_markets() -> list[dict]:
    """
    アクティブなマーケットを取得し、main.py が期待する tokens 形式に変換する。

    フィルター条件:
    - active=true, closed=false
    - volume >= MIN_VOLUME
    - acceptingOrders=true（注文受付中）
    - YES価格が 0.05〜0.95 の範囲
    """
    markets = []
    offset = 0
    limit = 100
    MAX_PAGES = 10

    for page in range(MAX_PAGES):
        logger.info(f"マーケット取得中... page={page + 1}")
        r = requests.get(
            f"{GAMMA_API}/markets",
            params={
                "limit": limit,
                "offset": offset,
                "active": "true",
                "closed": "false",
                "archived": "false",
                "order": "volume24hr",
                "ascending": "false",
            },
            timeout=15,
        )
        r.raise_for_status()
        data = r.json()

        if not data:
            break

        now = datetime.now(timezone.utc)
        # 締切まで1時間以上あるマーケットのみ対象
        cutoff = now + timedelta(hours=1)

        for m in data:
            # 注文受付中のみ
            if not m.get("acceptingOrders"):
                continue

            # 締切が近い・過去のマーケットを除外
            end_date = m.get("endDate") or m.get("endDateIso")
            if end_date:
                try:
                    end_dt = datetime.fromisoformat(end_date.replace("Z", "+00:00"))
                    if end_dt <= cutoff:
                        continue
                except Exception:
                    pass

            # 出来高フィルター
            volume = float(m.get("volumeNum") or 0)
            if volume < config.MIN_VOLUME:
                continue

            # YES/NO 価格を取得
            try:
                prices = json.loads(m.get("outcomePrices", "[]"))
                outcomes = json.loads(m.get("outcomes", "[]"))
                token_ids = json.loads(m.get("clobTokenIds", "[]"))
            except Exception:
                continue

            if len(prices) < 2 or len(token_ids) < 2:
                continue

            # outcomes が ["Yes","No"] または ["YES","NO"] の形式を想定
            yes_idx = next(
                (i for i, o in enumerate(outcomes) if o.upper() in ("YES", "Y")), 0
            )
            no_idx = 1 - yes_idx

            yes_price = float(prices[yes_idx] or 0)
            if not (0.05 <= yes_price <= 0.95):
                continue

            # main.py が期待する tokens 形式に変換
            m["tokens"] = [
                {
                    "outcome": "YES",
                    "price": yes_price,
                    "token_id": token_ids[yes_idx],
                },
                {
                    "outcome": "NO",
                    "price": float(prices[no_idx] or 0),
                    "token_id": token_ids[no_idx],
                },
            ]
            markets.append(m)

        if len(data) < limit:
            break
        offset += limit

    logger.info(f"フィルター後マーケット数: {len(markets)}")
    return markets
