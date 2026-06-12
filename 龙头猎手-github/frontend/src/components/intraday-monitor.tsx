"use client";

import { useEffect, useState, useCallback, useRef } from "react";
import {
  getIntradayMonitor, getIntradayAlerts, getStrongSignals, loadIntradayPool,
} from "@/lib/api";
import type { MonitoredStock, SnapBuySignal, IntradayAlert, IntradayMonitorData } from "@/types/intraday";
import intradayWs from "@/services/websocket";
import { BuySignalBadge, BuySignalPopup, BuySignalMini } from "@/components/buy-signal-popup";
import {
  Activity, Zap, Target, TrendingUp, Shield, AlertTriangle,
  RefreshCw, Radio, Filter, Eye, EyeOff, ChevronDown, ChevronUp,
} from "lucide-react";

type FilterTab = "all" | "detected" | "strong" | "alerts";
type ViewMode = "card" | "list";

const moduleConfig = [
  { id: "rapid_rise", label: "快速拉升", icon: Zap, color: "#f97316" },
  { id: "board_monitor", label: "梯队监控", icon: Target, color: "#a78bfa" },
  { id: "sector_link", label: "板块联动", icon: TrendingUp, color: "#22c55e" },
  { id: "large_order", label: "大单追踪", icon: Activity, color: "#3b82f6" },
];

function getSignalScoreColor(score: number): string {
  if (score >= 85) return "#ef4444";
  if (score >= 70) return "#f97316";
  if (score >= 55) return "#eab308";
  return "#6b7280";
}

function getChangeColor(pct: number): string {
  if (pct > 5) return "#ef4444";
  if (pct > 2) return "#f97316";
  if (pct > 0) return "#eab308";
  if (pct < -2) return "#22c55e";
  return "#6b7280";
}

function ModuleLegend() {
  return (
    <div className="flex flex-wrap gap-3 text-xs text-gray-400">
      {moduleConfig.map((m) => (
        <div key={m.id} className="flex items-center gap-1">
          <m.icon size={12} style={{ color: m.color }} />
          <span>{m.label}</span>
        </div>
      ))}
    </div>
  );
}

// Single monitored stock card
function StockCard({
  stock,
  isHighlighted,
  onHover,
  onClick,
}: {
  stock: MonitoredStock;
  isHighlighted: boolean;
  onHover: (stock: MonitoredStock | null) => void;
  onClick: (stock: MonitoredStock) => void;
}) {
  const signal = stock.buy_signal;
  const isStrong = signal?.is_strong_recommend;
  const score = signal?.total_score || 0;
  const changeColor = stock.change_pct !== undefined ? getChangeColor(stock.change_pct) : "#666";

  return (
    <div
      className="relative rounded-lg border cursor-pointer transition-all duration-200"
      style={{
        backgroundColor: isStrong ? "#1a0f0f" : "#1e293b",
        borderColor: isStrong ? "#7f1d1d" : isHighlighted ? "#3b82f6" : "#334155",
        boxShadow: isStrong ? "0 0 12px rgba(239, 68, 68, 0.2)" : "none",
      }}
      onMouseEnter={() => onHover(stock)}
      onMouseLeave={() => onHover(null)}
      onClick={() => onClick(stock)}
    >
      <div className="p-3">
        {/* Header */}
        <div className="flex items-center justify-between mb-2">
          <div className="flex items-center gap-2">
            <span className="text-white font-bold text-sm">{stock.name}</span>
            <span className="text-gray-500 text-xs">{stock.code}</span>
            {stock.board_count > 1 && (
              <span className="text-xs bg-blue-500/20 text-blue-300 px-1.5 py-0.5 rounded">
                {stock.board_count}板
              </span>
            )}
          </div>
          {stock.rapid_rise_triggered && (
            <Zap size={14} className="text-orange-400" />
          )}
        </div>

        {/* Price info */}
        <div className="flex items-center justify-between mb-2">
          <div>
            <span className="text-lg font-bold" style={{ color: changeColor }}>
              {stock.price?.toFixed(2) || "--"}
            </span>
            {stock.change_pct !== undefined && (
              <span className="text-xs ml-2" style={{ color: changeColor }}>
                {stock.change_pct >= 0 ? "+" : ""}{stock.change_pct.toFixed(2)}%
              </span>
            )}
          </div>
          {stock.distance_to_limit !== undefined && (
            <span className="text-xs text-gray-400">
              距涨停 {stock.distance_to_limit.toFixed(1)}%
            </span>
          )}
        </div>

        {/* Tags Row */}
        <div className="flex items-center gap-1 flex-wrap">
          {stock.tier_status && (
            <span className={`text-xs px-1.5 py-0.5 rounded ${
              stock.tier_status === "炸板" ? "bg-red-500/20 text-red-400" :
              stock.tier_status === "封板" ? "bg-green-500/20 text-green-400" :
              stock.tier_status === "回封" ? "bg-blue-500/20 text-blue-400" :
              stock.tier_status === "断板" ? "bg-gray-500/20 text-gray-400" :
              "bg-[#334155] text-gray-300"
            }`}>
              {stock.tier_status}
            </span>
          )}
          {stock.cumulative_big_net > 0 && (
            <span className="text-xs text-green-400">
              大单+{stock.cumulative_big_net}手
            </span>
          )}
          {stock.concept_tags?.slice(0, 2).map((tag) => (
            <span key={tag} className="text-xs text-gray-500">#{tag}</span>
          ))}
        </div>

        {/* Buy Signal Badge */}
        {signal && (
          <div className="mt-2 pt-2 border-t border-[#334155] flex items-center justify-between">
            <BuySignalBadge signal={signal} size="sm" />
            <span className="text-xs text-gray-500">{signal.timestamp}</span>
          </div>
        )}
      </div>

      {/* Glow edge for strong buys */}
      {isStrong && (
        <div className="absolute -inset-0.5 rounded-lg border-2 border-red-500/30 pointer-events-none" />
      )}
    </div>
  );
}

export default function IntradayMonitor() {
  const [stocks, setStocks] = useState<MonitoredStock[]>([]);
  const [alerts, setAlerts] = useState<IntradayAlert[]>([]);
  const [loading, setLoading] = useState(true);
  const [filterTab, setFilterTab] = useState<FilterTab>("detected");
  const [viewMode, setViewMode] = useState<ViewMode>("card");
  const [hoveredStock, setHoveredStock] = useState<MonitoredStock | null>(null);
  const [selectedStock, setSelectedStock] = useState<MonitoredStock | null>(null);
  const [wsConnected, setWsConnected] = useState(false);
  const [stats, setStats] = useState<any>(null);
  const [poolLoaded, setPoolLoaded] = useState(false);

  const popupRef = useRef<HTMLDivElement>(null);

  // Load data
  const loadData = useCallback(async () => {
    try {
      const data = await getIntradayMonitor(filterTab === "strong", filterTab === "strong");
      if (data) {
        setStocks(data.stocks || []);
        setStats(data.stats || null);
      }
    } catch (e) {
      // noop, ws polling
    }
    try {
      const alertData = await getIntradayAlerts(20);
      setAlerts(alertData?.alerts || []);
    } catch (e) {}
    setLoading(false);
  }, [filterTab]);

  useEffect(() => {
    setLoading(true);
    loadData();

    // Connect WebSocket
    intradayWs.connect();

    // Listen for WS updates
    const unsubInit = intradayWs.on("init", (_, data) => {
      if (data?.stocks) setStocks(data.stocks);
      if (data?.alerts) setAlerts(data.alerts);
      if (data?.stats) setStats(data.stats);
      setLoading(false);
    });

    const unsubAlert = intradayWs.on("alert", (_, data) => {
      setAlerts((prev) => {
        const updated = [data, ...prev].slice(0, 50);
        return updated;
      });
    });

    const unsubConn = intradayWs.on("connection", (_, data) => {
      setWsConnected(data.status === "connected");
    });

    // Poll for data if no WS connection
    const interval = setInterval(() => {
      if (!intradayWs.connected && !loading) {
        loadData();
      }
    }, 10000);

    return () => {
      unsubInit();
      unsubAlert();
      unsubConn();
      clearInterval(interval);
    };
  }, [loadData, loading]);

  // Load pool on first mount
  useEffect(() => {
    if (!poolLoaded) {
      loadIntradayPool().then((r) => {
        if (r.status === "ok") setPoolLoaded(true);
      }).catch(() => {});
    }
  }, [poolLoaded]);

  // Filter stocks
  const filteredStocks = stocks.filter((s) => {
    if (filterTab === "detected") return s.buy_signal != null;
    if (filterTab === "strong") return s.buy_signal?.is_strong_recommend;
    return true;
  }).sort((a, b) => {
    const aScore = a.buy_signal?.total_score || 0;
    const bScore = b.buy_signal?.total_score || 0;
    return bScore - aScore;
  });

  const tabs = [
    { id: "detected" as FilterTab, label: "检测信号", count: stocks.filter((s) => s.buy_signal).length, emoji: "!" },
    { id: "strong" as FilterTab, label: "强烈推荐", count: stocks.filter((s) => s.buy_signal?.is_strong_recommend).length, emoji: "🔥" },
    { id: "all" as FilterTab, label: "全部监控", count: stocks.length, emoji: "📡" },
    { id: "alerts" as FilterTab, label: "预警记录", count: alerts.length, emoji: "🔔" },
  ];

  return (
    <div className="space-y-3">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <h2 className="text-lg font-semibold flex items-center gap-2">
            <Radio size={18} style={{ color: wsConnected ? "#22c55e" : "#6b7280" }} />
            盘中实时监控
          </h2>
          <span className={`text-xs px-2 py-0.5 rounded-full ${
            wsConnected ? "bg-green-500/20 text-green-400" : "bg-gray-500/20 text-gray-400"
          }`}>
            {wsConnected ? "已连接" : "未连接"}
          </span>
        </div>
        <div className="flex items-center gap-2">
          <ModuleLegend />
          <button
            onClick={() => setViewMode(viewMode === "card" ? "list" : "card")}
            className="text-xs text-gray-400 hover:text-white px-2 py-1 rounded bg-[#1e293b] border border-[#334155]"
          >
            {viewMode === "card" ? "列表" : "卡片"}
          </button>
          <button
            onClick={loadData}
            className="flex items-center gap-1 text-xs text-gray-400 hover:text-white px-2 py-1 rounded bg-[#1e293b] border border-[#334155]"
          >
            <RefreshCw size={12} /> 刷新
          </button>
        </div>
      </div>

      {/* Stats bar */}
      {stats && (
        <div className="flex flex-wrap gap-4 text-xs text-gray-400 bg-[#1e293b] rounded-lg px-4 py-2 border border-[#334155]">
          <span>监控 {stats.total_monitored} 只</span>
          <span>检测 {stats.detected_count} 只</span>
          <span className="text-red-400 font-bold">强烈推荐 {stats.strong_buy_count} 只</span>
          <span>快速拉升 {stats.stats?.rapid_rise_count || 0}</span>
          <span>梯队变化 {stats.stats?.tier_change_count || 0}</span>
          <span>板块联动 {stats.stats?.sector_link_count || 0}</span>
          <span>大单追踪 {stats.stats?.large_order_count || 0}</span>
        </div>
      )}

      {/* Tab bar */}
      <div className="flex gap-1 bg-[#1e293b] rounded-lg p-1">
        {tabs.map(({ id, label, count, emoji }) => (
          <button
            key={id}
            onClick={() => setFilterTab(id)}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium transition-all ${
              filterTab === id
                ? "bg-[#334155] text-white"
                : "text-gray-400 hover:text-white"
            }`}
          >
            {emoji} {label}
            <span className="text-xs bg-[#0f172a] px-1.5 py-0.5 rounded">{count}</span>
          </button>
        ))}
      </div>

      {/* Main content */}
      {loading ? (
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-3">
          {[...Array(8)].map((_, i) => (
            <div key={i} className="card animate-pulse h-32" />
          ))}
        </div>
      ) : filterTab === "alerts" ? (
        /* Alert history */
        <div className="card">
          {alerts.length === 0 ? (
            <p className="text-sm text-gray-500 text-center py-4">暂无预警记录</p>
          ) : (
            <div className="space-y-1 max-h-96 overflow-y-auto">
              {alerts.map((alert, idx) => (
                <div
                  key={idx}
                  className="flex items-start gap-3 px-3 py-2 rounded hover:bg-[#1e293b] text-xs"
                >
                  <span className="text-gray-500 shrink-0 w-12">{alert.timestamp}</span>
                  <span className={`font-medium ${
                    alert.level === "danger" ? "text-red-400" :
                    alert.level === "warning" ? "text-orange-400" : "text-blue-400"
                  }`}>
                    {alert.name}
                  </span>
                  <span className="text-gray-300 flex-1">{alert.message}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      ) : filteredStocks.length === 0 ? (
        <div className="card text-center py-8">
          <EyeOff size={32} className="mx-auto mb-2 text-gray-600" />
          <p className="text-sm text-gray-500">暂无符合条件的监控信号</p>
          <p className="text-xs text-gray-600 mt-1">正在监控 {stocks.length} 只股票，等待发现...</p>
        </div>
      ) : viewMode === "card" ? (
        /* Card view */
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-3">
          {filteredStocks.map((stock) => (
            <div key={stock.code} className="relative">
              <StockCard
                stock={stock}
                isHighlighted={hoveredStock?.code === stock.code}
                onHover={setHoveredStock}
                onClick={(s) => setSelectedStock(s)}
              />
              {/* Popup on hover */}
              {hoveredStock?.code === stock.code && stock.buy_signal && (
                <div
                  ref={popupRef}
                  className="absolute z-50"
                  style={{ top: "100%", left: "50%", transform: "translateX(-50%)", marginTop: "8px" }}
                >
                  <BuySignalPopup stock={stock} />
                </div>
              )}
            </div>
          ))}
        </div>
      ) : (
        /* List view */
        <div className="card p-0 overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="text-gray-400 border-b border-[#334155]">
                <th className="text-left py-2 px-3">名称</th>
                <th className="text-left py-2 px-3">代码</th>
                <th className="text-right py-2 px-3">价格</th>
                <th className="text-right py-2 px-3">涨幅</th>
                <th className="text-right py-2 px-3">评分</th>
                <th className="text-left py-2 px-3">信号</th>
                <th className="text-left py-2 px-3">梯队</th>
                <th className="text-right py-2 px-3">大单净</th>
                <th className="text-left py-2 px-3">模块</th>
              </tr>
            </thead>
            <tbody>
              {filteredStocks.map((s) => {
                const sig = s.buy_signal;
                return (
                  <tr
                    key={s.code}
                    className="border-b border-[#1e293b] hover:bg-[#1e293b]/50 cursor-pointer"
                    onMouseEnter={() => setHoveredStock(s)}
                    onMouseLeave={() => setHoveredStock(null)}
                    onClick={() => setSelectedStock(s)}
                  >
                    <td className="py-2 px-3">
                      <span className="font-medium text-white">{s.name}</span>
                    </td>
                    <td className="py-2 px-3 text-gray-400">{s.code}</td>
                    <td className="py-2 px-3 text-right text-gray-200">{s.price?.toFixed(2)}</td>
                    <td className="py-2 px-3 text-right" style={{ color: getChangeColor(s.change_pct || 0) }}>
                      {s.change_pct != null ? `${s.change_pct >= 0 ? "+" : ""}${s.change_pct.toFixed(2)}%` : "--"}
                    </td>
                    <td className="py-2 px-3 text-right">
                      {sig ? (
                        <span className="font-bold" style={{ color: getSignalScoreColor(sig.total_score) }}>
                          {sig.total_score}
                        </span>
                      ) : "--"}
                    </td>
                    <td className="py-2 px-3">
                      {sig && <BuySignalMini signal={sig} />}
                    </td>
                    <td className="py-2 px-3">
                      {s.tier_status && (
                        <span className={`px-1.5 py-0.5 rounded text-xs ${
                          s.tier_status === "炸板" ? "bg-red-500/20 text-red-400" :
                          s.tier_status === "封板" ? "bg-green-500/20 text-green-400" :
                          "bg-[#334155] text-gray-300"
                        }`}>
                          {s.tier_status}
                        </span>
                      )}
                    </td>
                    <td className="py-2 px-3 text-right">
                      <span className={s.cumulative_big_net > 0 ? "text-green-400" : "text-gray-500"}>
                        {s.cumulative_big_net > 0 ? `+${s.cumulative_big_net}` : "--"}
                      </span>
                    </td>
                    <td className="py-2 px-3">
                      <div className="flex gap-1">
                        {sig?.detected_by.map((m) => {
                          const cfg = moduleConfig.find((c) => c.id === m);
                          return cfg ? (
                            <span key={m} className="text-xs" style={{ color: cfg.color }}>{cfg.label}</span>
                          ) : null;
                        })}
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      {/* Selected stock popup modal */}
      {selectedStock && selectedStock.buy_signal && (
        <div
          className="fixed inset-0 z-[10000] flex items-center justify-center bg-black/50"
          onClick={() => setSelectedStock(null)}
        >
          <div onClick={(e) => e.stopPropagation()}>
            <BuySignalPopup stock={selectedStock} onClose={() => setSelectedStock(null)} />
          </div>
        </div>
      )}

      {/* WebSocket disconnected indicator */}
      {!wsConnected && !loading && (
        <div className="fixed top-4 right-4 z-[9999] bg-yellow-500/10 border border-yellow-500/30 rounded-lg px-3 py-2 text-xs text-yellow-400 flex items-center gap-2">
          <AlertTriangle size={14} />
          实时连接断开，使用轮询模式
        </div>
      )}
    </div>
  );
}
