"use client";

import { useEffect, useState } from "react";
import { getMarketPulse, getMarketTemperature } from "@/lib/api";
import { MarketPulse as MarketPulseType } from "@/types";
import { getTempColor, cn } from "@/lib/utils";
import { TrendingUp, TrendingDown, BarChart3, Zap, Activity } from "lucide-react";

const metricConfig = [
  { key: "limit_up_count", label: "涨停数", color: "#ef4444", icon: TrendingUp },
  { key: "limit_down_count", label: "跌停数", color: "#22c55e", icon: TrendingDown },
  { key: "total_board_count", label: "连板总数", color: "#f59e0b", icon: BarChart3 },
  { key: "multi_board_count", label: "连板家数", color: "#a78bfa", icon: Zap },
  { key: "open_board_rate", label: "炸板率", color: "#f97316", suffix: "%", icon: Activity },
];

export default function MarketPulse() {
  const [pulse, setPulse] = useState<MarketPulseType | null>(null);

  useEffect(() => {
    getMarketPulse().then(setPulse).catch(console.error);
    const interval = setInterval(() => {
      getMarketPulse().then(setPulse).catch(console.error);
    }, 30000);
    return () => clearInterval(interval);
  }, []);

  if (!pulse) {
    return (
      <div className="grid grid-cols-2 md:grid-cols-6 gap-3">
        {[...Array(6)].map((_, i) => (
          <div key={i} className="card animate-pulse h-20" />
        ))}
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* 市场温度 */}
      <div className="flex items-center justify-between mb-2">
        <h2 className="text-lg font-semibold">市场情绪</h2>
        <div className="flex items-center gap-2">
          <span className="text-sm text-gray-400">温度:</span>
          <span
            className="text-lg font-bold"
            style={{ color: getTempColor(pulse.market_temp) }}
          >
            {pulse.market_temp}
          </span>
          <span className="text-2xl font-bold ml-4">
            {pulse.emotion_score}
            <span className="text-sm text-gray-400 ml-1">分</span>
          </span>
        </div>
      </div>

      {/* 指标卡片 */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
        {metricConfig.map(({ key, label, color, icon: Icon, suffix }) => (
          <div key={key} className="card">
            <div className="flex items-center gap-2 mb-2">
              <Icon size={14} style={{ color }} />
              <span className="text-xs text-gray-400">{label}</span>
            </div>
            <span className="text-xl font-bold" style={{ color }}>
              {pulse[key as keyof MarketPulseType]}
              {suffix || ""}
            </span>
          </div>
        ))}

        {/* 情绪评分 */}
        <div className="card">
          <div className="flex items-center gap-2 mb-2">
            <Activity size={14} style={{ color: "#22c55e" }} />
            <span className="text-xs text-gray-400">情绪评分</span>
          </div>
          <span className="text-xl font-bold" style={{ color: "#22c55e" }}>
            {pulse.emotion_score}
          </span>
        </div>
      </div>
    </div>
  );
}
