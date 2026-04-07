export default function EdgeAlert({ markets }: { markets: any[] }) {
  const opportunities = markets.filter((m: any) => Math.abs(m.edge ?? 0) >= 0.12);
  if (opportunities.length === 0) return null;

  return (
    <div className="mb-6">
      <h2 className="text-lg font-semibold mb-2 text-red-600">トレード機会検出中 ({opportunities.length}件)</h2>
      <div className="flex flex-col gap-2">
        {opportunities.map((m: any, i: number) => (
          <div key={i} className="bg-red-50 border border-red-400 text-red-800 rounded-lg px-4 py-3 flex justify-between items-center">
            <span className="text-sm font-medium truncate max-w-xl">{m.question}</span>
            <span className="ml-4 font-bold whitespace-nowrap">
              Edge: {m.edge > 0 ? "+" : ""}{(m.edge * 100).toFixed(1)}%
              &nbsp;→&nbsp;{m.edge > 0 ? "BUY YES" : "BUY NO"}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
