def detect_edge(market_prob, ai_prob):

    edge = ai_prob - market_prob

    if abs(edge) > 0.12:
        return True, edge

    return False, edge