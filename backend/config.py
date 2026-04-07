import os

POLYMARKET_API = "https://clob.polymarket.com"

# エッジ閾値：この値を超えた場合のみトレード
EDGE_THRESHOLD = 0.12

# ポジションサイジング
TRADE_SIZE_BASE = 50      # USDC ベースサイズ
MAX_TRADE_SIZE = 500      # USDC 1回あたり上限
MAX_DAILY_LOSS = 500      # USDC 日次損失上限（超えたらその日のトレード停止）

# マーケットフィルター
MIN_VOLUME = 5_000        # 最低取引量 (USDC)

# ボットループ間隔（秒）
BOT_INTERVAL = 180        # 3分

# ドライラン（仮想取引）モード
# True の場合、実際の注文は送信せず仮想トレードとして記録する
DRY_RUN = os.getenv("DRY_RUN", "true").lower() == "true"

# Polymarket 認証
PRIVATE_KEY = os.getenv("POLY_PRIVATE_KEY")
ADDRESS = os.getenv("POLY_ADDRESS")
API_KEY = os.getenv("POLY_API_KEY")
API_SECRET = os.getenv("POLY_SECRET")
PASSPHRASE = os.getenv("POLY_PASSPHRASE")

# AI
ANTHROPIC_KEY = os.getenv("ANTHROPIC_API_KEY")

# Web検索（オプション）: Brave Search API https://brave.com/search/api/
BRAVE_API_KEY = os.getenv("BRAVE_API_KEY", "").strip() or None
