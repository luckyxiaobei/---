"use client";

import { useState } from "react";
import { runBacktest } from "@/lib/api";
import { Activity, Play } from "lucide-react";

export default function SimulationPage() {
  const [startDate, setStartDate] = useState("2024-01-01");
  const [endDate, setEndDate] = useState("2024-12-31");
  const [capital, setCapital] = useState(100000);
  const [result, setResult] = useState<any>(null);
  const [running, setRunning] = useState(false);

  const handleRun = async () => {
    setRunning(true);
    try {
      const res = await runBacktest(startDate, endDate, capital);
      setResult(res.result);
    } catch (e) {
      console.error(e);
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#0f172a] p-4 md:p-6">
      <div className="max-w-4xl mx-auto space-y-4">
        <header>
          <h1 className="text-xl font-bold flex items-center gap-2">
            <Activity size={20} style={{ color: "#22c55e" }} />
            模拟回测
          </h1>
          <p className="text-xs text-gray-400 mt-0.5">
            一进二龙头策略历史回测
          </p>
        </header>

        <div className="card">
          <div className="grid grid-cols-3 gap-4 mb-4">
            <div>
              <label className="text-xs text-gray-400 mb-1 block">开始日期</label>
              <input
                type="date"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                className="w-full px-3 py-2 bg-[#0f172a] border border-[#334155] rounded-lg text-sm"
              />
            </div>
            <div>
              <label className="text-xs text-gray-400 mb-1 block">结束日期</label>
              <input
                type="date"
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
                className="w-full px-3 py-2 bg-[#0f172a] border border-[#334155] rounded-lg text-sm"
              />
            </div>
            <div>
              <label className="text-xs text-gray-400 mb-1 block">初始资金</label>
              <input
                type="number"
                value={capital}
                onChange={(e) => setCapital(Number(e.target.value))}
                className="w-full px-3 py-2 bg-[#0f172a] border border-[#334155] rounded-lg text-sm"
              />
            </div>
          </div>
          <button
            onClick={handleRun}
            disabled={running}
            className="flex items-center gap-2 px-4 py-2 bg-gradient-to-r from-green-600 to-emerald-600 rounded-lg text-sm font-medium hover:from-green-500 hover:to-emerald-500 transition-all disabled:opacity-50"
          >
            {running ? (
              <Activity size={14} className="animate-spin" />
            ) : (
              <Play size={14} />
            )}
            {running ? "回测中..." : "开始回测"}
          </button>
        </div>

        {result && (
          <div className="card">
            <h3 className="font-semibold mb-4">回测结果</h3>
            <div className="grid grid-cols-2 md:grid-cols-5 gap-4 mb-4">
              <div>
                <span className="text-xs text-gray-400">总收益率</span>
                <div className={`text-2xl font-bold ${result.total_return >= 0 ? "text-red-400" : "text-green-400"}`}>
                  {result.total_return >= 0 ? "+" : ""}{result.total_return}%
                </div>
              </div>
              <div>
                <span className="text-xs text-gray-400">胜率</span>
                <div className="text-2xl font-bold text-blue-400">{result.win_rate}%</div>
              </div>
              <div>
                <span className="text-xs text-gray-400">最大回撤</span>
                <div className="text-2xl font-bold text-red-400">-{result.max_drawdown}%</div>
              </div>
              <div>
                <span className="text-xs text-gray-400">夏普比率</span>
                <div className="text-2xl font-bold text-emerald-400">{result.sharpe_ratio}</div>
              </div>
              <div>
                <span className="text-xs text-gray-400">交易次数</span>
                <div className="text-2xl font-bold text-purple-400">{result.total_trades}</div>
              </div>
            </div>
            {result.trade_details && (
              <div className="mt-4">
                <h4 className="text-sm font-medium mb-2">近期交易</h4>
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b border-[#334155]">
                        <th className="text-left py-2 text-gray-400">股票</th>
                        <th className="text-left py-2 text-gray-400">买入</th>
                        <th className="text-left py-2 text-gray-400">卖出</th>
                        <th className="text-right py-2 text-gray-400">盈亏</th>
                        <th className="text-right py-2 text-gray-400">收益率</th>
                      </tr>
                    </thead>
                    <tbody>
                      {result.trade_details.slice(-10).reverse().map((t: any, i: number) => (
                        <tr key={i} className="border-b border-[#1e293b]">
                          <td className="py-2">{t.code}</td>
                          <td className="py-2 text-gray-400">{t.buy_date}</td>
                          <td className="py-2 text-gray-400">{t.sell_date}</td>
                          <td className={`py-2 text-right ${t.profit >= 0 ? "text-red-400" : "text-green-400"}`}>
                            {t.profit >= 0 ? "+" : ""}¥{t.profit.toFixed(2)}
                          </td>
                          <td className={`py-2 text-right ${t.profit_pct >= 0 ? "text-red-400" : "text-green-400"}`}>
                            {t.profit_pct >= 0 ? "+" : ""}{t.profit_pct}%
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
