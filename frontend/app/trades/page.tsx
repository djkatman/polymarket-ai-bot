"use client";

import { useEffect, useState } from "react";
import { getPaperTrades } from "../../lib/api";
import TradeTable from "../../components/TradeTable";

export default function TradesPage() {
  const [trades, setTrades] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getPaperTrades()
      .then((res: any) => setTrades(res.data.trades ?? []))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">取引履歴</h1>
      {loading ? <p className="text-gray-400">読み込み中...</p> : <TradeTable trades={trades} />}
    </div>
  );
}
