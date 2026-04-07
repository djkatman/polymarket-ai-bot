import "./globals.css";
import Link from "next/link";

export const metadata = {
  title: "Polymarket AI Bot",
  description: "Automated trading dashboard",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="ja">
      <body className="bg-gray-50 min-h-screen">
        <nav className="bg-gray-900 text-white px-6 py-3 flex items-center gap-6">
          <span className="font-bold text-lg mr-4">Polymarket AI Bot</span>
          <Link href="/" className="hover:text-green-400 transition-colors">Dashboard</Link>
          <Link href="/markets" className="hover:text-green-400 transition-colors">Markets</Link>
          <Link href="/trades" className="hover:text-green-400 transition-colors">Trades</Link>
        </nav>
        <main className="p-8">{children}</main>
      </body>
    </html>
  );
}
