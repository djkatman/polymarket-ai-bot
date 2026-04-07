export default function TradeTable({ trades }: { trades: any[] }) {
  if (!trades.length) return <p className="text-gray-500">取引履歴がありません。</p>;

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm border-collapse bg-white rounded-xl shadow overflow-hidden">
        <thead>
          <tr className="bg-gray-100 text-gray-600 text-left">
            <th className="px-4 py-3">日時</th>
            <th className="px-4 py-3">マーケット</th>
            <th className="px-4 py-3 text-center">方向</th>
            <th className="px-4 py-3 text-right">価格</th>
            <th className="px-4 py-3 text-right">サイズ</th>
            <th className="px-4 py-3 text-right">Edge</th>
            <th className="px-4 py-3 text-center">結果</th>
            <th className="px-4 py-3 text-right">PnL</th>
          </tr>
        </thead>
        <tbody>
          {trades.map((t: any, i: number) => {
            const pnl = t.pnl ?? null;
            const pnlColor = pnl === null ? "text-gray-400" : pnl >= 0 ? "text-green-600" : "text-red-600";
            const statusLabel = t.status === "won" ? "✅ 勝" : t.status === "lost" ? "❌ 負" : "⏳";
            return (
              <tr key={i} className="border-t hover:bg-gray-50">
                <td className="px-4 py-3 whitespace-nowrap text-gray-500 text-xs">{t.timestamp ? new Date(t.timestamp).toLocaleString("ja-JP") : "-"}</td>
                <td className="px-4 py-3 max-w-xs truncate">{t.question ?? t.market}</td>
                <td className="px-4 py-3 text-center">
                  <span className={`px-2 py-0.5 rounded text-xs font-bold ${t.side === "YES" ? "bg-green-100 text-green-700" : "bg-red-100 text-red-700"}`}>
                    {t.side}
                  </span>
                </td>
                <td className="px-4 py-3 text-right">{(t.price * 100).toFixed(1)}%</td>
                <td className="px-4 py-3 text-right">${t.size_usdc ?? t.size}</td>
                <td className="px-4 py-3 text-right">{t.edge !== undefined ? `${t.edge > 0 ? "+" : ""}${(t.edge * 100).toFixed(1)}%` : "-"}</td>
                <td className="px-4 py-3 text-center">{statusLabel}</td>
                <td className={`px-4 py-3 text-right font-semibold ${pnlColor}`}>
                  {pnl !== null ? `$${pnl.toFixed(2)}` : "-"}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
