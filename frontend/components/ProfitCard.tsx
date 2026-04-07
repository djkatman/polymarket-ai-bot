export default function ProfitCard({ summary }: { summary: any }) {
  if (!summary) return null;

  const cards = [
    { label: "総損益", value: `$${summary.total_pnl_usdc?.toFixed(2) ?? "0.00"}`, color: summary.total_pnl_usdc >= 0 ? "text-green-600" : "text-red-600" },
    { label: "勝率", value: `${((summary.win_rate ?? 0) * 100).toFixed(1)}%`, color: "text-blue-600" },
    { label: "総トレード数", value: summary.total_trades ?? 0, color: "text-gray-800" },
    { label: "勝 / 負", value: `${summary.won ?? 0} / ${summary.lost ?? 0}`, color: "text-gray-800" },
    { label: "オープン中", value: summary.open ?? 0, color: "text-yellow-600" },
    { label: "ROI", value: `${((summary.roi_pct ?? 0) * 100).toFixed(2)}%`, color: summary.roi_pct >= 0 ? "text-green-600" : "text-red-600" },
  ];

  return (
    <div className="grid grid-cols-2 md:grid-cols-3 gap-4 mb-8">
      {cards.map((c) => (
        <div key={c.label} className="bg-white rounded-xl shadow p-5">
          <p className="text-sm text-gray-500">{c.label}</p>
          <p className={`text-2xl font-bold mt-1 ${c.color}`}>{c.value}</p>
        </div>
      ))}
    </div>
  );
}
