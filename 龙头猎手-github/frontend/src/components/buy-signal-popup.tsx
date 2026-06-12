"use client";

import type { SnapBuySignal, MonitoredStock } from "@/types/intraday";

const signalColors: Record<string, { bg: string; text: string; border: string }> = {
  "强烈推荐": { bg: "bg-red-500", text: "text-white", border: "border-red-400" },
  "推荐买入": { bg: "bg-orange-500", text: "text-white", border: "border-orange-400" },
  "关注": { bg: "bg-yellow-500", text: "text-yellow-900", border: "border-yellow-400" },
  "观望": { bg: "bg-gray-500", text: "text-gray-100", border: "border-gray-400" },
};

function getSignalScoreColor(score: number): string {
  if (score >= 85) return "#ef4444";
  if (score >= 70) return "#f97316";
  if (score >= 55) return "#eab308";
  return "#6b7280";
}

function getModuleLabel(type: string): string {
  const map: Record<string, string> = {
    rapid_rise: "快速拉升",
    board_monitor: "梯队监控",
    sector_link: "板块联动",
    large_order: "大单追踪",
  };
  return map[type] || type;
}

export function BuySignalBadge({ signal, size = "sm" }: { signal: SnapBuySignal; size?: "sm" | "md" | "lg" }) {
  const colors = signalColors[signal.level] || signalColors["观望"];
  const pxClass = size === "sm" ? "px-2 py-0.5" : size === "md" ? "px-3 py-1" : "px-4 py-1.5";
  const textClass = size === "sm" ? "text-xs" : "text-sm";
  const isStrong = signal.is_strong_recommend;

  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full font-bold ${pxClass} ${textClass} ${
        isStrong ? "animate-pulse shadow-lg shadow-red-500/40" : ""
      }`}
      style={{
        backgroundColor: isStrong ? "#ef4444" : getSignalScoreColor(signal.total_score),
        color: isStrong ? "white" : signal.total_score >= 70 ? "white" : "black",
      }}
    >
      {isStrong && (
        <span className="w-1.5 h-1.5 rounded-full bg-white" />
      )}
      {signal.total_score} {signal.level}
    </span>
  );
}

export function BuySignalPopup({ stock, onClose }: { stock: MonitoredStock; onClose?: () => void }) {
  const signal = stock.buy_signal;
  if (!signal) return null;

  const colors = signalColors[signal.level] || signalColors["观望"];
  const levelColor = getSignalScoreColor(signal.total_score);

  return (
    <div
      className="absolute z-50 w-72 p-3 rounded-lg border shadow-2xl"
      style={{
        backgroundColor: "#1a1f2e",
        borderColor: signal.is_strong_recommend ? "#ef4444" : "#334155",
        boxShadow: signal.is_strong_recommend
          ? "0 0 20px rgba(239, 68, 68, 0.3)"
          : "0 4px 12px rgba(0,0,0,0.5)",
      }}
    >
      {/* Header */}
      <div className="flex items-center justify-between mb-2">
        <div>
          <span className="text-white font-bold text-sm">{stock.name}</span>
          <span className="text-gray-400 text-xs ml-2">{stock.code}</span>
        </div>
        {onClose && (
          <button onClick={onClose} className="text-gray-500 hover:text-white text-xs">✕</button>
        )}
      </div>

      {/* Score Ring */}
      <div className="flex items-center justify-center my-2">
        <div
          className="w-16 h-16 rounded-full flex items-center justify-center text-2xl font-bold"
          style={{
            backgroundColor: `${levelColor}20`,
            color: levelColor,
            border: `3px solid ${levelColor}`,
          }}
        >
          {signal.total_score}
        </div>
      </div>

      {/* Level & Module tags */}
      <div className="flex items-center justify-center gap-2 mb-3">
        <span className={`px-2 py-0.5 rounded text-xs font-bold ${colors.bg} ${colors.text}`}>
          {signal.level}
        </span>
        {signal.detected_by.map((m) => (
          <span key={m} className="px-1.5 py-0.5 rounded text-xs bg-[#334155] text-gray-300">
            {getModuleLabel(m)}
          </span>
        ))}
      </div>

      {/* Breakdown */}
      <div className="space-y-1.5">
        {Object.entries(signal.breakdown).map(([key, val]) => (
          <div key={key} className="flex items-center justify-between text-xs">
            <span className="text-gray-400">{key}</span>
            <div className="flex items-center gap-2">
              <div className="w-20 h-1.5 bg-[#334155] rounded-full overflow-hidden">
                <div
                  className="h-full rounded-full transition-all"
                  style={{
                    width: `${Math.min(100, val)}%`,
                    backgroundColor: val >= 15 ? "#22c55e" : val >= 10 ? "#eab308" : "#6b7280",
                  }}
                />
              </div>
              <span className="text-gray-300 w-6 text-right">{val}</span>
            </div>
          </div>
        ))}
      </div>

      {/* Market Data */}
      <div className="mt-3 pt-2 border-t border-[#334155] grid grid-cols-3 gap-2 text-xs text-gray-400">
        <div>
          <span className="block text-gray-500">涨幅</span>
          <span className={signal.change_pct >= 0 ? "text-red-400" : "text-green-400"}>
            {signal.change_pct > 0 ? "+" : ""}{signal.change_pct}%
          </span>
        </div>
        <div>
          <span className="block text-gray-500">距涨停</span>
          <span>{signal.distance_to_limit}%</span>
        </div>
        <div>
          <span className="block text-gray-500">${stock.board_count}板</span>
          <span className="text-blue-300">{stock.tier_status}</span>
        </div>
      </div>

      {signal.concept && (
        <div className="mt-1 text-xs text-gray-500">
          题材: {signal.concept.split(",").slice(0, 3).join(", ")}
        </div>
      )}

      {signal.timestamp && (
        <div className="mt-1 text-xs text-gray-600 text-right">
          {signal.timestamp}
        </div>
      )}
    </div>
  );
}

// Mini version for list display
export function BuySignalMini({ signal }: { signal: SnapBuySignal }) {
  return (
    <span
      className="inline-flex items-center gap-1 text-xs font-bold"
      style={{ color: getSignalScoreColor(signal.total_score) }}
    >
      <span
        className="w-1.5 h-1.5 rounded-full"
        style={{
          backgroundColor: getSignalScoreColor(signal.total_score),
          animation: signal.is_strong_recommend ? "pulse 1s infinite" : "none",
        }}
      />
      {signal.total_score}分
    </span>
  );
}
