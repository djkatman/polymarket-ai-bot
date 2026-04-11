"""
Polymarket CLOB API への注文送信。
DRY_RUN=true の場合は実際の注文を送信せず、paper_trades.py に記録する。
"""
import logging
import config

logger = logging.getLogger(__name__)

if not config.DRY_RUN:
    try:
        from py_clob_client.client import ClobClient
        from py_clob_client.clob_types import ApiCreds, OrderArgs, OrderType
        from py_clob_client.order_builder.constants import BUY
        _clob_available = True
    except ImportError:
        logger.error(
            "py-clob-client がインストールされていません。"
            "`pip install py-clob-client` を実行してください。"
        )
        _clob_available = False
else:
    _clob_available = False


def _get_client() -> "ClobClient":
    if not _clob_available:
        raise RuntimeError("py-clob-client is not installed")
    return ClobClient(
        host=config.POLYMARKET_API,
        key=config.PRIVATE_KEY,
        chain_id=137,
        creds=ApiCreds(
            api_key=config.API_KEY,
            api_secret=config.API_SECRET,
            api_passphrase=config.PASSPHRASE,
        ),
    )


def place_order(
    token_id: str,
    side: str,
    amount: float,
    price: float,
    *,
    question: str = "",
    market_prob: float = 0.0,
    ai_prob: float = 0.0,
    edge: float = 0.0,
    condition_id: str = "",
) -> dict:
    """
    GTC 指値注文を送信する。DRY_RUN=True の場合は仮想記録のみ。

    token_id   : YES または NO トークンの ID
    side       : "YES" or "NO"（ログ表示用）
    amount     : USDC額（例: 50.0）
    price      : 0〜1 の小数（例: 0.63）
    question   : マーケット質問文（ペーパートレード記録用）
    market_prob: 市場確率（ペーパートレード記録用）
    ai_prob    : AI推定確率（ペーパートレード記録用）
    edge       : エッジ値（ペーパートレード記録用）
    """
    if config.DRY_RUN:
        from paper_trades import record_trade
        return record_trade(
            question=question,
            token_id=token_id,
            condition_id=condition_id,
            side=side,
            price=price,
            size=amount,
            market_prob=market_prob,
            ai_prob=ai_prob,
            edge=edge,
        )

    # 実注文
    client = _get_client()
    order_args = OrderArgs(
        token_id=token_id,
        price=round(price, 2),
        size=round(amount, 2),
        side=BUY,
    )
    signed_order = client.create_order(order_args)
    resp = client.post_order(signed_order, OrderType.GTC)
    logger.info(f"注文結果 [{side}] token={token_id[:12]}... size={amount} price={price:.2f}: {resp}")
    return resp
