import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";

const geistSans = Geist({ variable: "--font-geist-sans", subsets: ["latin"] });
const geistMono = Geist_Mono({ variable: "--font-geist-mono", subsets: ["latin"] });

export const metadata: Metadata = {
  title: "TenderFish — Autonomous Procurement Intelligence",
  description: "AI-powered opportunity search across government procurement portals.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark">
      <body className={`${geistSans.variable} ${geistMono.variable} antialiased bg-[#0a0a0f] text-[#e0e0e8] min-h-screen`}>
        <nav className="sticky top-0 z-50 backdrop-blur-md border-b border-[#1e1e2e]" style={{ background: "rgba(10,10,15,0.85)" }}>
          <div className="max-w-6xl mx-auto px-6 py-4 flex items-center justify-between">
            <a href="/" className="text-lg font-bold tracking-tight">
              <span className="text-[#22d3ee]">Tender</span>
              <span className="text-[#4f8fff]">Fish</span>
            </a>
            <span className="text-sm text-[#8888a0]">Autonomous Procurement Intelligence</span>
          </div>
        </nav>
        <main className="max-w-6xl mx-auto px-6 py-8">{children}</main>
      </body>
    </html>
  );
}
