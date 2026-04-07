"""
アルゴリズムによるマーケットスコアリング。

Claude API を呼ぶ前に候補を絞り込み、コストと処理時間を削減する。

スコアリング基準:
1. スプレッド (bestAsk - bestBid)  — 広いほどEdgeが出やすい
2. 24時間出来高 (volume24hr)        — 流動性が高く実際に取引できる
3. 市場効率スコア (competitive)     — 低いほど非効率 = Edgeが出やすい
4. 最近の価格変動 (oneMonthPriceChange) — 動いているマーケットを優先
"""
import logging

logger = logging.getLogger(__name__)

# Claude に渡す上位マーケット数
TOP_N = 20


def score_market(m: dict) -> float:
    """
    マーケットのスコアを計算する。高いほど優先度が高い。
    """
    score = 0.0

    # 1. スプレッド: 広いほど非効率 = Edge の余地がある（最大40点）
    spread = float(m.get("spread") or 0)
    score += min(spread * 1000, 40)

    # 2. 24時間出来高: 流動性の証明（最大30点）
    vol24 = float(m.get("volume24hr") or 0)
    if vol24 > 0:
        import math
        score += min(math.log10(vol24) * 5, 30)

    # 3. 市場効率スコア: 低いほど非効率（最大20点）
    competitive = float(m.get("competitive") or 1.0)
    score += (1.0 - competitive) * 20

    # 4. 価格変動: 動いているマーケットを優先（最大10点）
    change = abs(float(m.get("oneMonthPriceChange") or 0))
    score += min(change * 100, 10)

    return score


def select_top_markets(markets: list[dict], n: int = TOP_N) -> list[dict]:
    """
    スコアリングで上位 n 件を選択して返す。
    """
    scored = [(score_market(m), m) for m in markets]
    scored.sort(key=lambda x: x[0], reverse=True)
    top = [m for _, m in scored[:n]]

    logger.info(
        f"アルゴリズム選別: {len(markets)}件 → 上位{len(top)}件をClaudeで分析"
    )
    if top:
        best_score, best_m = scored[0]
        logger.info(
            f"  最高スコア: {best_score:.1f} | {best_m.get('question','')[:60]}"
        )

    return top
