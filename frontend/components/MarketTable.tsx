export default function MarketTable({ markets }: { markets: any[] }) {
  if (!markets.length) return <p className="text-gray-500">マーケットデータがありません。</p>;

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm border-collapse bg-white rounded-xl shadow overflow-hidden">
        <thead>
          <tr className="bg-gray-100 text-gray-600 text-left">
            <th className="px-4 py-3">マーケット</th>
            <th className="px-4 py-3 text-right">市場確率</th>
            <th className="px-4 py-3 text-right">AI確率</th>
            <th className="px-4 py-3 text-right">Edge</th>
            <th className="px-4 py-3 text-right">出来高</th>
          </tr>
        </thead>
        <tbody>
          {markets.map((m: any, i: number) => {
            const edge = m.edge ?? null;
            const marketProb = m.market_prob ?? null;
            const aiProb = m.ai_prob ?? null;
            const edgeColor = edge !== null && Math.abs(edge) >= 0.12
              ? (edge > 0 ? "text-green-600 font-bold" : "text-red-600 font-bold")
              : "text-gray-700";
            const fmt = (v: number | null) => v !== null ? `${(v * 100).toFixed(1)}%` : "-";
            return (
              <tr key={i} className="border-t hover:bg-gray-50">
                <td className="px-4 py-3 max-w-md truncate">{m.question}</td>
                <td className="px-4 py-3 text-right">{fmt(marketProb)}</td>
                <td className="px-4 py-3 text-right">{fmt(aiProb)}</td>
                <td className={`px-4 py-3 text-right ${edgeColor}`}>
                  {edge !== null ? `${edge > 0 ? "+" : ""}${(edge * 100).toFixed(1)}%` : "-"}
                </td>
                <td className="px-4 py-3 text-right">${Number(m.volume ?? m.volumeNum ?? 0).toLocaleString()}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
