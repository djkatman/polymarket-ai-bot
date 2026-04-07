"use client";

import { useEffect, useState } from "react";
import { getMarkets, getPaperTrades, getHealth } from "../lib/api";
import ProfitCard from "../components/ProfitCard";
import EdgeAlert from "../components/EdgeAlert";
import MarketTable from "../components/MarketTable";

export default function Home() {
  const [summary, setSummary] = useState(null);
  const [markets, setMarkets] = useState([]);
  const [health, setHealth] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([getPaperTrades(), getMarkets(), getHealth()])
      .then(([pt, mk, h]) => {
        setSummary(pt.data.summary);
        setMarkets(mk.data);
        setHealth(h.data);
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">Dashboard</h1>
        {health && (
          <span className={`text-xs px-3 py-1 rounded-full font-medium ${health.dry_run ? "bg-yellow-100 text-yellow-700" : "bg-green-100 text-green-700"}`}>
            {health.dry_run ? "仮想取引モード" : "実取引モード"}
          </span>
        )}
      </div>

      {loading ? (
        <p className="text-gray-400">読み込み中...</p>
      ) : (
        <>
          <ProfitCard summary={summary} />
          <EdgeAlert markets={markets} />
          <h2 className="text-lg font-semibold mb-3">監視中のマーケット ({markets.length}件)</h2>
          <MarketTable markets={markets} />
        </>
      )}
    </div>
  );
}
