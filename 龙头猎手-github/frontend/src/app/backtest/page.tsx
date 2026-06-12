"use client";

import { useEffect, useState } from "react";
import { getBacktestHistory } from "@/lib/api";
import { BacktestResult } from "@/types";
import { BarChart3, TrendingUp, TrendingDown, Activity, Award } from "lucide-react";

export default function BacktestPage() {
  const [results, setResults] = useState<BacktestResult[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getBacktestHistory()
      .then(setResults)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="min-h-screen bg-[#0f172a] p-4 md:p-6">
      <div className="max-w-6xl mx-auto space-y-4">
        <header>
          <h1 className="text-xl font-bold flex items-center gap-2">
            <BarChart3 size={20} style={{ color: "#22c55e" }} />
            策略回测
          </h1>
          <p className="text-xs text-gray-400 mt-0.5">
            历史回测结果 · 验证策略有效性
          </p>
        </header>

        {loading ? (
          <div className="card animate-pulse h-40" />
        ) : results.length === 0 ? (
          <div className="card text-center py-12">
            <Activity size={40} className="mx-auto mb-3 text-gray-500" />
            <p className="text-gray-400">暂无回测结果</p>
            <p className="text-xs text-gray-500 mt-1">
              运行回测后数据将显示于此
            </p>
          </div>
        ) : (
          <div className="grid gap-4">
            {results.map((r) => (
              <div key={r.id} className="card">
                <div className="flex items-center justify-between mb-4">
                  <div>
                    <h3 className="font-semibold">{r.strategy}</h3>
                    <span className="text-xs text-gray-400">
                      {r.start_date} ~ {r.end_date}
                    </span>
                  </div>
                  <span className="text-sm text-gray-400">
                    {r.total_trades} 笔交易
                  </span>
                </div>

                <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
                  <div>
                    <span className="text-xs text-gray-400">总收益率</span>
                    <div
                      className="text-xl font-bold"
                      style={{
                        color: r.total_return >= 0 ? "#ef4444" : "#22c55e",
                      }}
                    >
                      {r.total_return >= 0 ? "+" : ""}
                      {r.total_return}%
                    </div>
                  </div>
                  <div>
                    <span className="text-xs text-gray-400">胜率</span>
                    <div className="text-xl font-bold text-blue-400">
                      {r.win_rate}%
                    </div>
                  </div>
                  <div>
                    <span className="text-xs text-gray-400">最大回撤</span>
                    <div className="text-xl font-bold text-red-400">
                      -{r.max_drawdown}%
                    </div>
                  </div>
                  <div>
                    <span className="text-xs text-gray-400">夏普比率</span>
                    <div
                      className="text-xl font-bold"
                      style={{
                        color: r.sharpe_ratio >= 1 ? "#22c55e" : "#f59e0b",
                      }}
                    >
                      {r.sharpe_ratio}
                    </div>
                  </div>
                  <div>
                    <span className="text-xs text-gray-400">盈亏比</span>
                    <div className="text-xl font-bold text-purple-400">
                      {r.sharpe_ratio}
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
