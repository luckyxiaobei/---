"use client";

import { useEffect, useState } from "react";
import { getBoardLadder } from "@/lib/api";
import { BoardLadderEntry } from "@/types";
import { Trophy, TrendingUp, Flame, BarChart3 } from "lucide-react";

const levelColors = [
  { bg: "from-yellow-300 to-amber-500", text: "text-yellow-900", border: "border-yellow-400" },
  { bg: "from-slate-300 to-slate-500", text: "text-slate-900", border: "border-slate-400" },
  { bg: "from-orange-300 to-orange-500", text: "text-orange-900", border: "border-orange-400" },
  { bg: "from-amber-200 to-amber-400", text: "text-amber-900", border: "border-amber-300" },
  { bg: "from-blue-200 to-blue-400", text: "text-blue-900", border: "border-blue-300" },
  { bg: "from-green-200 to-green-400", text: "text-green-900", border: "border-green-300" },
  { bg: "from-purple-200 to-purple-400", text: "text-purple-900", border: "border-purple-300" },
];

const levelIcons = [Trophy, Flame, TrendingUp, TrendingUp, TrendingUp, TrendingUp, TrendingUp];

export default function BoardLadder() {
  const [ladder, setLadder] = useState<BoardLadderEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [hovered, setHovered] = useState<string | null>(null);

  useEffect(() => {
    getBoardLadder()
      .then(setLadder)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="card">
        <div className="animate-pulse space-y-2">
          {[...Array(4)].map((_, i) => (
            <div key={i} className="h-10 bg-[#1e293b] rounded" />
          ))}
        </div>
      </div>
    );
  }

  if (!ladder.length) return null;

  return (
    <div className="card">
      <div className="flex items-center gap-2 mb-4">
        <BarChart3 size={16} style={{ color: "#22c55e" }} />
        <h3 className="text-sm font-semibold">连板梯队</h3>
      </div>
      <div className="space-y-1.5">
        {ladder.map((item) => {
          const idx = Math.min(item.level - 1, levelColors.length - 1);
          const Icon = levelIcons[idx] || TrendingUp;
          const colors = levelColors[idx] || levelColors[levelColors.length - 1];
          return (
            <div key={item.level} className="flex items-stretch gap-2">
              <div className={`flex items-center justify-center w-8 h-full rounded-l bg-gradient-to-b ${colors.bg} ${colors.text} text-xs font-bold shrink-0`}>
                {item.level}
              </div>
              <div className="flex flex-wrap gap-1.5 flex-1 py-0.5">
                {item.stocks.map((s) => (
                  <div
                    key={s.code}
                    className={`relative px-2.5 py-1 rounded text-xs font-medium cursor-default transition-colors bg-[#1e293b] hover:bg-[#334155] ${
                      hovered === s.code ? "ring-1 ring-blue-400" : ""
                    }`}
                    onMouseEnter={() => setHovered(s.code)}
                    onMouseLeave={() => setHovered(null)}
                  >
                    <span className="text-white">{s.name}</span>
                    {hovered === s.code && (
                      <div className="absolute bottom-full left-1/2 -translate-x-1/2 mb-1.5 px-2.5 py-1.5 rounded-lg bg-[#1e293b] border border-[#334155] text-xs whitespace-nowrap z-10 shadow-lg">
                        <div className="text-gray-300">{s.code}</div>
                        <div className="text-gray-400">
                          {s.first_limit_time} 涨停
                          {s.seal_amount > 0 && ` | 封单${(s.seal_amount / 1e8).toFixed(1)}亿`}
                          {s.open_board_count > 0 && ` | 炸板${s.open_board_count}次`}
                        </div>
                        <div className="text-gray-500">{s.limit_type || "自然涨停"}</div>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}