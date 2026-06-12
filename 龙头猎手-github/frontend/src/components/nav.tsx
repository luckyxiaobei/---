"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Home,
  TrendingUp,
  Flame,
  BarChart3,
  Activity,
  CandlestickChart,
  Search,
} from "lucide-react";

const navItems = [
  { href: "/", label: "看盘", icon: Home },
  { href: "/strategy", label: "选股", icon: TrendingUp },
  { href: "/concepts", label: "题材", icon: Flame },
  { href: "/backtest", label: "回测", icon: BarChart3 },
  { href: "/simulation", label: "模拟盘", icon: Activity },
  { href: "/kline", label: "K线", icon: CandlestickChart },
  { href: "/stocks", label: "查询", icon: Search },
];

export default function Nav() {
  const pathname = usePathname();

  return (
    <nav className="fixed bottom-0 left-0 right-0 bg-[#0f172a] border-t border-[#334155] md:top-0 md:bottom-auto md:border-t-0 md:border-b z-50">
      <div className="max-w-screen-xl mx-auto flex items-center justify-between px-2 py-1 md:py-2">
        <div className="hidden md:flex items-center gap-2 mr-4">
          <Activity size={18} style={{ color: "#22c55e" }} />
          <span className="text-sm font-bold whitespace-nowrap">
            龙头猎手
          </span>
        </div>
        <div className="flex items-center gap-1 w-full md:w-auto justify-around md:justify-start">
          {navItems.map(({ href, label, icon: Icon }) => {
            const isActive = pathname === href;
            return (
              <Link
                key={href}
                href={href}
                className={`flex flex-col md:flex-row items-center gap-0.5 md:gap-1.5 px-2 md:px-3 py-1.5 rounded-lg text-xs md:text-sm transition-colors ${
                  isActive
                    ? "text-white bg-[#1e293b]"
                    : "text-gray-400 hover:text-white"
                }`}
              >
                <Icon size={14} />
                <span>{label}</span>
              </Link>
            );
          })}
        </div>
      </div>
    </nav>
  );
}
