"use client";

import { useEffect, useState } from "react";
import { getConceptHeat } from "@/lib/api";
import { ConceptHeat } from "@/types";
import { Flame, TrendingUp, Search } from "lucide-react";

export default function ConceptsPage() {
  const [concepts, setConcepts] = useState<ConceptHeat[]>([]);
  const [search, setSearch] = useState("");

  useEffect(() => {
    getConceptHeat(50).then(setConcepts).catch(console.error);
  }, []);

  const filtered = concepts.filter((c) =>
    c.name.toLowerCase().includes(search.toLowerCase())
  );

  const maxScore = Math.max(...concepts.map((c) => c.score), 1);

  return (
    <div className="min-h-screen bg-[#0f172a] p-4 md:p-6">
      <div className="max-w-4xl mx-auto space-y-4">
        <header className="flex items-center justify-between">
          <div>
            <h1 className="text-xl font-bold flex items-center gap-2">
              <Flame size={20} style={{ color: "#f97316" }} />
              题材热度排行榜
            </h1>
            <p className="text-xs text-gray-400 mt-0.5">全市场题材实时热度监测</p>
          </div>
          <div className="relative">
            <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="搜索题材..."
              className="pl-8 pr-3 py-1.5 bg-[#1e293b] border border-[#334155] rounded-lg text-sm focus:outline-none focus:border-blue-500"
            />
          </div>
        </header>

        <div className="grid gap-2">
          {filtered.map((c) => (
            <div key={c.name} className="card hover:border-[#475569] transition-colors">
              <div className="flex items-center justify-between mb-2">
                <div className="flex items-center gap-3">
                  <span className="text-xs text-gray-500 w-6">{c.rank}</span>
                  <span className="font-medium">{c.name}</span>
                  {c.rank <= 3 && <TrendingUp size={14} style={{ color: "#ef4444" }} />}
                </div>
                <div className="flex items-center gap-4 text-sm">
                  <span className="text-gray-400">涨停: {c.limit_up_count}</span>
                  <span className="text-gray-400">连板: {c.board_count}</span>
                  <span
                    className="font-bold"
                    style={{
                      color: c.score > 80 ? "#ef4444" : c.score > 50 ? "#f59e0b" : "#3b82f6",
                    }}
                  >
                    {c.score}分
                  </span>
                </div>
              </div>
              <div className="w-full h-2 bg-[#1e293b] rounded-full overflow-hidden">
                <div
                  className="h-full rounded-full transition-all"
                  style={{
                    width: `${(c.score / maxScore) * 100}%`,
                    background:
                      c.score > 80
                        ? "linear-gradient(90deg, #ef4444, #dc2626)"
                        : c.score > 50
                        ? "linear-gradient(90deg, #f59e0b, #d97706)"
                        : "linear-gradient(90deg, #3b82f6, #2563eb)",
                  }}
                />
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
