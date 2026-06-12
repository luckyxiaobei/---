"use client";

import { useEffect, useState } from "react";
import {
  getMarketPulse, getFirstToSecond, getConceptHeat,
  getDragons, getWeakToStrong, getMarketAnalysis,
  getBoardLadder, getLimitUpList,
} from "@/lib/api";
import MarketPulseComp from "@/components/market-pulse";
import StockTable from "@/components/stock-table";
import ConceptHeatBoard from "@/components/concept-heat";
import BoardLadder from "@/components/board-ladder";
import IntradayMonitorComp from "@/components/intraday-monitor";
import {
  StrategyStock, DragonStock, WeakToStrongStock,
  MarketPulse as MarketPulseType, MarketAnalysis, LimitUpStock,
} from "@/types";
import {
  RefreshCw, TrendingUp, Zap, Target, Activity,
  Lightbulb, Shield, Filter, ChevronDown, ChevronUp, Radio,
} from "lucide-react";

type TabType = "intraday" | "dragons" | "first_to_second" | "weak_to_strong";

export default function Dashboard() {
  const [tab, setTab] = useState<TabType>("intraday");
  const [firstToSecond, setFirstToSecond] = useState<StrategyStock[]>([]);
  const [weakToStrong, setWeakToStrongData] = useState<WeakToStrongStock[]>([]);
  const [dragons, setDragons] = useState<DragonStock[]>([]);
  const [marketData, setMarketData] = useState<MarketPulseType | null>(null);
  const [analysis, setAnalysis] = useState<MarketAnalysis | null>(null);
  const [limitUps, setLimitUps] = useState<LimitUpStock[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchData = () => {
    setLoading(true);
    setError(null);
    Promise.all([
      getMarketPulse().then(setMarketData).catch(() => {}),
      getMarketAnalysis().then(setAnalysis).catch(() => {}),
      getFirstToSecond().then(setFirstToSecond).catch(() => []),
      getWeakToStrong().then(setWeakToStrongData).catch(() => []),
      getDragons().then(setDragons).catch(() => []),
      getLimitUpList().then(setLimitUps).catch(() => []),
      getConceptHeat(15).catch(() => []),
    ]).catch((e) => setError(e.message)).finally(() => setLoading(false));
  };

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 60000);
    return () => clearInterval(interval);
  }, []);

  const filteredFirstBoards = limitUps.filter(
    (s) => s.is_first_board && !s.volume_shrink && s.has_sector_effect
  );

  const tabs = [
    { key: "intraday" as TabType, label: "盘中监控", icon: Radio, count: 0 },
    { key: "dragons" as TabType, label: "龙头识别", icon: Target, count: dragons.length },
    { key: "first_to_second" as TabType, label: "一进二", icon: TrendingUp, count: filteredFirstBoards.length },
    { key: "weak_to_strong" as TabType, label: "弱转强", icon: Zap, count: weakToStrong.length },
  ];

  const currentData =
    tab === "intraday" ? [] :
    tab === "dragons" ? dragons
    : tab === "first_to_second" ? firstToSecond
    : weakToStrong;

  const phaseColors: Record<string, string> = {
    "龙头主升": "text-green-400",
    "龙头试错": "text-yellow-400",
    "一进二活跃": "text-blue-400",
    "混沌期": "text-gray-400",
  };

  return (
    <div className="min-h-screen bg-[#0f172a] p-4 md:p-6 space-y-4">
      {/* Header */}
      <header className="flex items-center justify-between mb-2">
        <div>
          <h1 className="text-xl font-bold flex items-center gap-2">
            <Activity size={20} style={{ color: "#22c55e" }} />
            一进二龙头猎手
          </h1>
          <p className="text-xs text-gray-400 mt-0.5">A股短线情绪量化系统 · 实时监控</p>
        </div>
        <button
          onClick={fetchData}
          disabled={loading}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#1e293b] border border-[#334155] text-sm hover:bg-[#334155] transition-colors"
        >
          <RefreshCw size={14} className={loading ? "animate-spin" : ""} />
          刷新
        </button>
      </header>

      {/* 顶部：当前适合做什么 */}
      {analysis && tab !== "intraday" && (
        <div className="card border-l-4 border-l-blue-500">
          <div className="flex items-start gap-4">
            <div className="p-3 rounded-lg bg-blue-500/10 shrink-0">
              <Lightbulb size={24} style={{ color: "#3b82f6" }} />
            </div>
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-3 mb-2 flex-wrap">
                <h2 className="text-base font-bold">当前适合做什么</h2>
                <span className={`text-sm font-bold px-2.5 py-0.5 rounded ${phaseColors[analysis.phase] || "text-gray-400"} bg-white/5`}>
                  {analysis.phase}
                </span>
                {analysis.max_level > 0 && (
                  <span className="text-xs text-gray-400">最高板 {analysis.max_level} 板 · {analysis.total_limit_up} 只涨停</span>
                )}
              </div>
              <p className="text-sm text-gray-200 leading-relaxed">{analysis.analysis}</p>
              <div className="mt-3 flex items-center gap-2 text-sm">
                <Shield size={16} className="text-green-400 shrink-0" />
                <span className="text-green-300 font-medium">{analysis.strategy}</span>
              </div>
              {analysis.top_stocks.length > 0 && (
                <div className="mt-3 flex gap-2 flex-wrap">
                  {analysis.top_stocks.map((s) => (
                    <span key={s.code} className="text-xs bg-[#1e293b] text-blue-300 px-2.5 py-1 rounded">
                      {s.name} ({s.board_count}板)
                    </span>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* 市场情绪 */}
      <MarketPulseComp />

      {/* 连板梯队 */}
      <BoardLadder />

      {/* Error */}
      {error && (
        <div className="bg-red-500/10 border border-red-500/20 rounded-lg p-3 text-sm text-red-400">{error}</div>
      )}

      {/* 主要内容区域 */}
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
        <div className="lg:col-span-3 space-y-4">
          {/* Tab切换 */}
          <div className="flex gap-1 bg-[#1e293b] rounded-lg p-1">
            {tabs.map(({ key, label, icon: Icon, count }) => (
              <button
                key={key}
                onClick={() => setTab(key)}
                className={`flex items-center gap-2 px-4 py-2 rounded-md text-sm font-medium transition-all ${
                  tab === key
                    ? "bg-[#334155] text-white shadow-sm"
                    : "text-gray-400 hover:text-white"
                }`}
              >
                <Icon size={14} />
                {label}
                {key !== "intraday" && (
                  <span className="text-xs bg-[#1e293b] px-1.5 py-0.5 rounded">{count}</span>
                )}
              </button>
            ))}
          </div>

          {/* Content */}
          {tab === "intraday" ? (
            <IntradayMonitorComp />
          ) : loading && currentData.length === 0 ? (
            <div className="card">
              <div className="animate-pulse space-y-3">
                {[...Array(5)].map((_, i) => (
                  <div key={i} className="h-12 bg-[#1e293b] rounded" />
                ))}
              </div>
            </div>
          ) : tab === "first_to_second" ? (
            <div className="card">
              <h3 className="text-sm font-semibold mb-3">
                一进二候选池
                <span className="text-xs bg-green-500/10 text-green-400 px-1.5 py-0.5 rounded ml-2">
                  {filteredFirstBoards.length} 只
                </span>
              </h3>
              {filteredFirstBoards.length === 0 ? (
                <p className="text-sm text-gray-500">暂无符合条件的候选</p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-xs">
                    <thead>
                      <tr className="text-gray-400 border-b border-[#334155]">
                        <th className="text-left py-2 px-2">#</th>
                        <th className="text-left py-2 px-2">名称</th>
                        <th className="text-left py-2 px-2">代码</th>
                        <th className="text-left py-2 px-2">涨停时间</th>
                        <th className="text-right py-2 px-2">封单</th>
                        <th className="text-right py-2 px-2">炸板</th>
                        <th className="text-left py-2 px-2">原因</th>
                      </tr>
                    </thead>
                    <tbody>
                      {filteredFirstBoards.map((s, idx) => (
                        <tr key={s.code} className="border-b border-[#1e293b] hover:bg-[#1e293b]/50">
                          <td className="py-2 px-2 text-gray-400">{idx + 1}</td>
                          <td className="py-2 px-2 text-white font-medium">{s.name}</td>
                          <td className="py-2 px-2 text-gray-400">{s.code}</td>
                          <td className="py-2 px-2 text-gray-300">{s.first_limit_time}</td>
                          <td className="py-2 px-2 text-right text-green-400">
                            {s.seal_amount > 0 ? `${(s.seal_amount / 1e8).toFixed(1)}亿` : "-"}
                          </td>
                          <td className="py-2 px-2 text-right">
                            <span className={s.open_board_count > 0 ? "text-red-400" : "text-green-400"}>
                              {s.open_board_count > 0 ? `${s.open_board_count}次` : "零炸板"}
                            </span>
                          </td>
                          <td className="py-2 px-2 text-gray-400">
                            {s.seal_amount > 0 && !s.volume_shrink ? "封板强" : ""}
                            {s.volume_shrink ? "缩量" : ""}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          ) : (
            <StockTable
              title={
                tab === "dragons" ? "龙头排行榜（连板股）"
                : tab === "weak_to_strong" ? "弱转强信号"
                : ""
              }
              stocks={currentData}
              type={tab}
            />
          )}
        </div>

        {/* 右侧：题材热度 */}
        <div className="lg:col-span-1">
          <ConceptHeatBoard />
        </div>
      </div>
    </div>
  );
}
