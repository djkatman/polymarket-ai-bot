"""
Claude + Brave Search API（オプション）による確率推定エンジン。
BRAVE_API_KEY が設定されている場合は最新ニュースをコンテキストとして渡す。
"""
import logging
import time
import requests
from datetime import datetime
from anthropic import Anthropic
import config

logger = logging.getLogger(__name__)
client = Anthropic(api_key=config.ANTHROPIC_KEY)

# 確率推定キャッシュ: {question: (ai_prob, timestamp)}
# 同じマーケットを1時間以内に再分析しない
_prob_cache: dict[str, tuple[float, float]] = {}
CACHE_TTL_SEC = 3600  # 1時間


def fetch_news_context(query: str) -> str:
    """Brave Search API でクエリに関連する最新ニュースを取得する。BRAVE_API_KEY 未設定時は空文字を返す。"""
    if not config.BRAVE_API_KEY:
        return ""
    try:
        r = requests.get(
            "https://api.search.brave.com/res/v1/news/search",
            params={"q": query, "count": 5, "freshness": "pw"},
            headers={
                "Accept": "application/json",
                "Accept-Encoding": "gzip",
                "X-Subscription-Token": config.BRAVE_API_KEY,
            },
            timeout=5,
        )
        r.raise_for_status()
        articles = r.json().get("results", [])
        if not articles:
            return ""
        return "\n".join(
            f"- {a['title']}: {a.get('description', '').strip()}" for a in articles[:5]
        )
    except Exception as e:
        logger.warning(f"ニュース取得失敗: {e}")
        return ""


def ai_probability(question: str, market_prob: float) -> float:
    """
    Claude でイベントの解決確率を推定する。
    同じ質問は CACHE_TTL_SEC 秒間キャッシュして API コストを削減する。
    """
    now = time.time()
    if question in _prob_cache:
        cached_prob, cached_at = _prob_cache[question]
        if now - cached_at < CACHE_TTL_SEC:
            return cached_prob

    news = fetch_news_context(question)
    today = datetime.now().strftime("%Y-%m-%d")
    news_block = f"\nRecent news:\n{news}\n" if news else ""

    prompt = (
        f"You are an expert prediction market analyst. Today is {today}.\n"
        f"The current market probability for this event is {market_prob:.2f} "
        f"(set by many traders including professionals).\n"
        f"{news_block}\n"
        "Instructions:\n"
        "- Consider base rates, current news, and domain knowledge.\n"
        "- The market price is usually well-calibrated; only deviate if you have strong evidence.\n"
        "- Typical edge opportunities arise from very recent news not yet priced in.\n"
        "- Ignore noise; focus on fundamental probability.\n\n"
        f"Estimate the probability (0.00–1.00) that this resolves YES:\n"
        f"Event: {question}\n\n"
        "Reply with ONLY a single decimal number between 0.00 and 1.00. "
        "No explanation, no text, just the number. Example: 0.63"
    )

    res = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=10,
        messages=[{"role": "user", "content": prompt}],
    )

    raw = res.content[0].text.strip()
    prob = _parse_prob(raw)
    _prob_cache[question] = (prob, now)
    return prob


def _parse_prob(text: str) -> float:
    """
    Claudeの返答から確率値を抽出する。
    数値だけでなく文章で返ってきた場合も正規表現でパースする。
    """
    import re
    # 小数点付き数値を先頭から探す (例: "0.63" "0.7" ".45")
    match = re.search(r"\b(0?\.\d+|1\.0+|0|1)\b", text)
    if match:
        return max(0.0, min(1.0, float(match.group())))
    # 見つからない場合はデフォルト値（市場確率をそのまま使う意図で0.5）
    logger.warning(f"確率パース失敗、デフォルト0.5を使用: {text[:80]}")
    return 0.5
