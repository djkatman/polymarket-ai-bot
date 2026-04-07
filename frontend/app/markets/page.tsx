"use client";

import { useEffect, useState } from "react";
import { getMarkets } from "../../lib/api";
import MarketTable from "../../components/MarketTable";

export default function MarketsPage() {
  const [markets, setMarkets] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getMarkets()
      .then(res => setMarkets(res.data))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">監視中のマーケット</h1>
      {loading ? <p className="text-gray-400">読み込み中...</p> : <MarketTable markets={markets} />}
    </div>
  );
}
