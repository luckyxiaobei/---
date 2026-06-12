"use client";

import { useState } from "react";
import { StockBasic } from "@/types";
import { Search, ExternalLink } from "lucide-react";
import { useRouter } from "next/navigation";

export default function StocksPage() {
  const [query, setQuery] = useState("");
  const router = useRouter();

  const handleSearch = () => {
    if (query) {
      router.push(`/kline?code=${query}`);
    }
  };

  return (
    <div className="min-h-screen bg-[#0f172a] p-4 md:p-6">
      <div className="max-w-2xl mx-auto space-y-4">
        <header>
          <h1 className="text-xl font-bold flex items-center gap-2">
            <Search size={20} />
            股票查询
          </h1>
          <p className="text-xs text-gray-400 mt-0.5">
            输入股票代码或名称查看K线
          </p>
        </header>

        <div className="card">
          <div className="flex gap-2">
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleSearch()}
              placeholder="股票代码 (如 000001)"
              className="flex-1 px-3 py-2 bg-[#0f172a] border border-[#334155] rounded-lg text-sm focus:outline-none focus:border-blue-500"
            />
            <button
              onClick={handleSearch}
              className="px-4 py-2 bg-blue-600 rounded-lg text-sm hover:bg-blue-700 transition-colors"
            >
              查询
            </button>
          </div>
        </div>

        <div className="card">
          <h3 className="text-sm font-semibold mb-3">快速导航</h3>
          <div className="grid grid-cols-3 gap-2 text-sm">
            {["000001", "000300", "399001", "399006", "000688", "000016"].map(
              (c) => (
                <button
                  key={c}
                  onClick={() => router.push(`/kline?code=${c}`)}
                  className="px-3 py-2 bg-[#1e293b] rounded-lg hover:bg-[#334155] transition-colors text-left flex items-center gap-2"
                >
                  <span>{c}</span>
                  <ExternalLink size={12} className="text-gray-500" />
                </button>
              )
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
