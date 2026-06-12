"use client";

import { useEffect, useState } from "react";
import { getKlineData } from "@/lib/api";
import { KlineData } from "@/types";
import KlineChart from "@/components/kline-chart";

const defaultStock = "000001";

export default function KlinePage() {
  const [code, setCode] = useState(defaultStock);
  const [data, setData] = useState<KlineData[]>([]);

  useEffect(() => {
    getKlineData(code).then(setData).catch(console.error);
  }, [code]);

  return (
    <div className="min-h-screen bg-[#0f172a] p-4 md:p-6">
      <div className="max-w-6xl mx-auto space-y-4">
        <header className="flex items-center justify-between">
          <h1 className="text-xl font-bold">K线分析</h1>
          <div className="flex gap-2">
            <input
              type="text"
              value={code}
              onChange={(e) => setCode(e.target.value)}
              placeholder="输入股票代码"
              className="px-3 py-1.5 bg-[#1e293b] border border-[#334155] rounded-lg text-sm w-32 focus:outline-none focus:border-blue-500"
            />
            <button
              onClick={() => getKlineData(code).then(setData)}
              className="px-3 py-1.5 bg-blue-600 rounded-lg text-sm hover:bg-blue-700 transition-colors"
            >
              查询
            </button>
          </div>
        </header>
        <KlineChart data={data} height={500} />
      </div>
    </div>
  );
}
