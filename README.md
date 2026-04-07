# Polymarket AI Trading Bot

Polymarketのマーケットデータを取得し、Claude claude-opus-4-6による確率予測と市場確率の乖離（Edge）を利用してトレードを行う自動トレードシステムです。

## システム構成

```
Frontend (Next.js Dashboard)
        │
        ▼
Backend (FastAPI + AI BOT)
        │
        ▼
PostgreSQL Database
        │
        ▼
Polymarket CLOB API
```

| サービス | URL |
|---|---|
| Frontend Dashboard | http://localhost:3000 |
| Backend API | http://localhost:8000 |
| PostgreSQL | localhost:5432 |

## 必要環境

- Docker
- Docker Compose

## セットアップ

### 1. 環境変数

プロジェクトルートに `.env` を作成します。

```
POLY_PRIVATE_KEY=your_private_key
POLY_ADDRESS=your_wallet_address

POLY_API_KEY=your_api_key
POLY_SECRET=your_secret
POLY_PASSPHRASE=your_passphrase

ANTHROPIC_API_KEY=your_anthropic_api_key

DATABASE_URL=postgresql://polymarket:polymarket@db:5432/polymarket

# オプション: Brave Search API（最新ニュースを参照してAIの精度を向上）
# https://brave.com/search/api/ の無料枠で2,000クエリ/月まで利用可能
BRAVE_API_KEY=your_brave_api_key

# 仮想取引モード（デフォルト: true）
DRY_RUN=true
```

各項目の取得方法：

| 変数 | 取得方法 |
|---|---|
| `POLY_PRIVATE_KEY` | Metamask等のウォレットの秘密鍵（Polygon mainnet） |
| `POLY_ADDRESS` | 上記ウォレットのアドレス（0x...） |
| `POLY_API_KEY` / `POLY_SECRET` / `POLY_PASSPHRASE` | [Polymarket](https://polymarket.com) にログイン後、Settings → API Keys から生成 |
| `ANTHROPIC_API_KEY` | [console.anthropic.com](https://console.anthropic.com) → API Keys から生成 |
| `BRAVE_API_KEY` | [brave.com/search/api](https://brave.com/search/api/) → 無料プランで2,000クエリ/月 |
| `DATABASE_URL` | Docker Compose が自動で起動するため変更不要 |
| `DRY_RUN` | `true`（仮想取引）/ `false`（実取引）。最初は `true` を推奨 |

### 2. 起動

```bash
docker compose up --build
```

### 3. 停止

```bash
# 停止
docker compose down

# 停止 + DBデータ削除
docker compose down -v
```

## トレードロジック

BOTはFastAPI起動時に自動開始し、**3分ごと**にマーケットを分析します。

```
1. Polymarket CLOB API からアクティブマーケットを取得
   - 出来高 $5,000 以上の流動性があるマーケットのみ
   - YES価格が 0.05〜0.95 の範囲（ほぼ確定済みを除外）
2. 各マーケットの YES 価格（市場確率）を取得
3. Brave Search で関連ニュースを取得（BRAVE_API_KEY設定時）
4. Claude claude-opus-4-6 にマーケット質問 + 最新ニュースを渡し確率を推定
5. Edge = AI確率 - 市場確率 を計算
6. |Edge| > 0.12 の場合にトレード実行
   - Edge > 0 → YES トークンを購入
   - Edge < 0 → NO トークンを購入
   - サイズ: 50 USDC × (|Edge| / 0.12)、上限 500 USDC
7. 日次損失が 500 USDC を超えた場合、当日のトレードを停止
```

## 仮想取引（ペーパートレード）

実際の資金を使わずにBotの実績を検証できます。デフォルトは仮想取引モードです。

### モード切り替え

```
# .env
DRY_RUN=true   # 仮想取引（デフォルト・省略可）
DRY_RUN=false  # 実際の注文を送信
```

### 実績の確認

**サマリー + 取引一覧**

```
GET http://localhost:8000/paper-trades
```

```json
{
  "summary": {
    "total_trades": 42,
    "open": 30,
    "won": 8,
    "lost": 4,
    "total_pnl_usdc": 14.50,
    "win_rate": 0.667,
    "total_invested_usdc": 1850.00,
    "roi_pct": 0.78
  },
  "trades": [ ... ]
}
```

**マーケット解決後に勝敗を記録**

```
POST http://localhost:8000/paper-trades/{id}/resolve?won=true
POST http://localhost:8000/paper-trades/{id}/resolve?won=false
```

仮想取引の記録は `backend/paper_trades.json` に保存されるため、コンテナ再起動後も保持されます。

### 推奨フロー

1. `DRY_RUN=true`（デフォルト）で1〜2週間稼働させる
2. マーケットが解決するたびに `/resolve` で勝敗を記録
3. `win_rate` と `roi_pct` が安定してプラスであれば `DRY_RUN=false` に切り替えて実取引へ移行

## Backend API

| エンドポイント | 説明 |
|---|---|
| `GET /markets` | アクティブマーケット一覧 |
| `GET /health` | ヘルスチェック（DRY_RUNフラグ・日次PnL含む） |
| `GET /paper-trades` | 仮想取引の一覧とサマリー |
| `POST /paper-trades/{id}/resolve` | マーケット解決後に勝敗を記録（`?won=true/false`） |

## ディレクトリ構成

```
backend/
  main.py           # FastAPI + ボットループ（3分間隔）
  market_service.py # Polymarket CLOB API からマーケット取得・フィルタリング
  ai_engine.py      # Claude claude-opus-4-6 + Brave Search による確率推定
  edge_detector.py  # Edge計算（閾値: 0.12）
  trader.py         # py-clob-client（公式SDK）による注文送信
  config.py         # 定数・環境変数
  place_order.py    # 手動テスト用スクリプト
  requirements.txt  # Python依存パッケージ
  auth.py           # HMAC-SHA256 リクエスト署名（レガシー）
  order_signer.py   # EIP-712 オーダー署名（レガシー）

frontend/
  app/              # Next.js App Router（Dashboard / Markets / Trades）
  components/       # ProfitCard, MarketTable, TradeTable, EdgeAlert
  lib/api.ts        # axios クライアント（baseURL: localhost:8000）
```

## ログ確認

```bash
docker logs polymarket-backend -f
```

出力例：

```
2026-04-05 12:00:00 INFO === ボット起動 ===
2026-04-05 12:00:02 INFO フィルター後マーケット数: 87 (最低出来高: $5,000)
2026-04-05 12:00:04 INFO [Will BTC reach $100k by end of 2025?] market=0.63 ai=0.78 edge=+0.15
2026-04-05 12:00:04 INFO   → TRADE: YES  size=62.5 USDC  price=0.63
2026-04-05 12:00:05 INFO 注文結果 [YES]: {"status": "matched", ...}
2026-04-05 12:03:00 INFO === サイクル完了: トレード 3件 / 日次PnL予想: 18.2 USDC ===
```

## 開発

コンテナ内で直接 Python を実行する場合：

```bash
docker exec -it polymarket-backend bash
python main.py
```

手動で注文テストを行う場合：

```bash
docker exec -it polymarket-backend python place_order.py
```

## ダッシュボードの使い方

ブラウザで http://localhost:3000 を開きます。

### ページ一覧

| ページ | URL | 内容 |
|---|---|---|
| ダッシュボード | `/` | 日次PnL・総損益・取引数のサマリー |
| マーケット | `/markets` | Botが監視中のアクティブマーケット一覧とEdge値 |
| 取引履歴 | `/trades` | 過去のトレード一覧（日時・マーケット・サイズ・結果） |

### 見方

- **ProfitCard**: 日次PnLが緑（プラス）/ 赤（マイナス）で表示されます
- **EdgeAlert**: Edge が閾値（0.12）を超えたマーケットがリアルタイムでハイライトされます
- **MarketTable**: `market_prob`（市場確率）と `ai_prob`（AI推定確率）の差がEdgeです

ページは手動リロードで最新データに更新されます。

## トラブルシューティング

### `next: not found` でフロントエンドが起動しない

```bash
docker compose down
docker compose up --build
```

ビルドキャッシュが原因の場合はキャッシュを削除して再ビルド：

```bash
docker compose build --no-cache
docker compose up
```

### Polymarket API認証エラー

`.env` の `POLY_API_KEY` / `POLY_SECRET` / `POLY_PASSPHRASE` が正しいか確認してください。Polymarket の Settings → API Keys から再生成できます。

### Botがトレードしない

以下を順番に確認してください：

1. **ログを確認**: `docker logs polymarket-backend -f`
2. **フィルター条件**: 出来高 $5,000 以上かつ YES価格 0.05〜0.95 のマーケットがなければスキップされます
3. **Edge不足**: `|Edge| > 0.12` を超えるマーケットがなければトレードは発生しません
4. **日次損失上限**: 当日の損失が $500 を超えると自動停止します（翌日リセット）
5. **DRY_RUNの確認**: `.env` で `DRY_RUN=false` になっているか確認

### DBに接続できない

```bash
# DBコンテナの状態確認
docker logs polymarket-db

# DBデータをリセットして再起動
docker compose down -v
docker compose up --build
```

## 注意事項

- このソフトウェアは教育目的です。実際のトレードは自己責任で行ってください。
- `.env` ファイルは絶対に Git にコミットしないでください。

## License

MIT
