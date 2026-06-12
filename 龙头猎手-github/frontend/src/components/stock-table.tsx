"use client";

import { formatMoney, formatPercent, getColorForValue, getLevelColor, cn } from "@/lib/utils";
import { StrategyStock } from "@/types";
import { ChevronUp, ChevronDown, Target } from "lucide-react";
import { useState, useMemo } from "react";

type SortKey = "rank" | "score" | "name";
type SortDir = "asc" | "desc";

export default function StockTable({
  title,
  stocks,
  type = "first_to_second",
  onSelect,
}: {
  title: string;
  stocks: StrategyStock[];
  type?: string;
  onSelect?: (stock: StrategyStock) => void;
}) {
  const [sortKey, setSortKey] = useState<SortKey>("rank");
  const [sortDir, setSortDir] = useState<SortDir>("asc");

  const sorted = useMemo(() => {
    return [...stocks].sort((a, b) => {
      const aVal = a[sortKey] ?? 0;
      const bVal = b[sortKey] ?? 0;
      return sortDir === "asc"
        ? aVal > bVal ? 1 : -1
        : aVal < bVal ? 1 : -1;
    });
  }, [stocks, sortKey, sortDir]);

  const toggleSort = (key: SortKey) => {
    if (sortKey === key) {
      setSortDir(sortDir === "asc" ? "desc" : "asc");
    } else {
      setSortKey(key);
      setSortDir("asc");
    }
  };

  return (
    <div className="card p-0 overflow-hidden">
      <div className="flex items-center justify-between px-4 py-3 border-b border-[#334155]">
        <h3 className="text-sm font-semibold">{title}</h3>
        <span className="text-xs text-gray-400">{stocks.length} 只</span>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full">
          <thead>
            <tr className="border-b border-[#334155]">
              <th
                className="table-header px-3 py-2 cursor-pointer hover:text-white"
                onClick={() => toggleSort("rank")}
              >
                排名 {sortKey === "rank" && (sortDir === "asc" ? "▲" : "▼")}
              </th>
              <th
                className="table-header px-3 py-2 cursor-pointer hover:text-white"
                onClick={() => toggleSort("name")}
              >
                名称
              </th>
              <th
                className="table-header px-3 py-2 cursor-pointer hover:text-white"
                onClick={() => toggleSort("score")}
              >
                评分 {sortKey === "score" && (sortDir === "asc" ? "▲" : "▼")}
              </th>
              <th className="table-header px-3 py-2">等级</th>
              <th className="table-header px-3 py-2 hidden md:table-cell">理由</th>
            </tr>
          </thead>
          <tbody>
            {sorted.map((stock) => (
              <tr
                key={stock.code}
                className="border-b border-[#1e293b] hover:bg-[#1e293b]/50 cursor-pointer transition-colors"
                onClick={() => onSelect?.(stock)}
              >
                <td className="table-cell px-3">
                  <span
                    className={cn(
                      "inline-flex items-center justify-center w-6 h-6 rounded text-xs font-bold",
                      stock.rank <= 3
                        ? "bg-yellow-500/20 text-yellow-400"
                        : "bg-gray-500/20 text-gray-400"
                    )}
                  >
                    {stock.rank}
                  </span>
                </td>
                <td className="table-cell px-3">
                  <div>
                    <span className="font-medium">{stock.name}</span>
                    <span className="text-xs text-gray-400 ml-2">
                      {stock.code}
                    </span>
                  </div>
                  {stock.concept && (
                    <div className="text-xs text-gray-500 mt-0.5">
                      {stock.concept.split(",").slice(0, 2).join(" · ")}
                    </div>
                  )}
                </td>
                <td className="table-cell px-3">
                  <span
                    className="text-lg font-bold"
                    style={{ color: getColorForValue(stock.score - 50) }}
                  >
                    {stock.score}
                  </span>
                </td>
                <td className="table-cell px-3">
                  <span
                    className="px-2 py-0.5 rounded text-xs font-bold"
                    style={{
                      backgroundColor: `${getLevelColor(stock.level)}20`,
                      color: getLevelColor(stock.level),
                    }}
                  >
                    {stock.level}
                  </span>
                </td>
                <td className="table-cell px-3 hidden md:table-cell">
                  <span className="text-xs text-gray-400 line-clamp-1">
                    {stock.reason}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
