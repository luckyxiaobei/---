"use client";

import { useEffect, useState } from "react";
import { getConceptHeat } from "@/lib/api";
import { ConceptHeat } from "@/types";
import { Flame, TrendingUp } from "lucide-react";

export default function ConceptHeatBoard() {
  const [concepts, setConcepts] = useState<ConceptHeat[]>([]);

  useEffect(() => {
    getConceptHeat(15).then(setConcepts).catch(console.error);
    const interval = setInterval(() => {
      getConceptHeat(15).then(setConcepts).catch(console.error);
    }, 60000);
    return () => clearInterval(interval);
  }, []);

  const maxScore = Math.max(...concepts.map((c) => c.score), 1);

  return (
    <div className="card">
      <div className="flex items-center gap-2 mb-4">
        <Flame size={16} style={{ color: "#f97316" }} />
        <h3 className="text-sm font-semibold">题材热度排行</h3>
      </div>
      <div className="space-y-2">
        {concepts.map((c) => (
          <div key={c.name} className="group">
            <div className="flex items-center justify-between text-sm mb-1">
              <div className="flex items-center gap-2">
                <span className="text-xs text-gray-500 w-4">{c.rank}</span>
                <span className="font-medium">{c.name}</span>
                {c.rank <= 3 && (
                  <TrendingUp size={12} style={{ color: "#ef4444" }} />
                )}
              </div>
              <div className="flex items-center gap-3">
                <span className="text-xs text-gray-400">
                  涨停{c.limit_up_count}
                </span>
                <span
                  className="text-sm font-bold"
                  style={{
                    color:
                      c.score > 80
                        ? "#ef4444"
                        : c.score > 50
                        ? "#f59e0b"
                        : "#3b82f6",
                  }}
                >
                  {c.score}
                </span>
              </div>
            </div>
            <div className="w-full h-1.5 bg-[#1e293b] rounded-full overflow-hidden">
              <div
                className="h-full rounded-full transition-all duration-500"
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
  );
}
