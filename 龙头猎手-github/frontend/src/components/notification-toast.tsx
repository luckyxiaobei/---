"use client";

import { useEffect, useState, useCallback, useRef } from "react";
import type { IntradayAlert, SnapBuySignal } from "@/types/intraday";
import intradayWs from "@/services/websocket";

interface ToastItem {
  id: string;
  code: string;
  name: string;
  message: string;
  level: string;
  timestamp: string;
  detail?: any;
  isNew: boolean;
}

export default function NotificationToast() {
  const [toasts, setToasts] = useState<ToastItem[]>([]);
  const [isMinimized, setIsMinimized] = useState(false);
  const maxVisible = 5;
  const toastIdRef = useRef(0);

  const addToast = useCallback((alert: IntradayAlert | any) => {
    const id = `toast-${++toastIdRef.current}`;
    const isBuySignal = alert.alert_type === "buy_signal" || alert.detail?.is_strong_recommend;

    setToasts((prev) => {
      // 去重: 同一只股+同一类型+同一级别，不重复
      const dup = prev.find(
        (t) => t.code === (alert.code || "") && 
               t.message === (alert.message || "")
      );
      if (dup) return prev;

      const newToast: ToastItem = {
        id,
        code: alert.code || "",
        name: alert.name || "",
        message: alert.message || "",
        level: alert.level || "info",
        timestamp: alert.timestamp || new Date().toLocaleTimeString(),
        detail: alert.detail,
        isNew: true,
      };

      const updated = [newToast, ...prev].slice(0, 20);
      return updated;
    });

    // Desktop notification for buy signals
    if (isBuySignal && typeof window !== "undefined" && "Notification" in window) {
      const title = `发现买入信号: ${alert.name || ""}`;
      const body = alert.message || "";
      try {
        if (Notification.permission === "granted") {
          new Notification(title, { body, icon: "/favicon.ico" });
        } else if (Notification.permission !== "denied") {
          Notification.requestPermission().then((permission) => {
            if (permission === "granted") {
              new Notification(title, { body, icon: "/favicon.ico" });
            }
          });
        }
      } catch (e) {
        console.log("[通知] 桌面通知不可用");
      }
    }
  }, []);

  useEffect(() => {
    // 请求通知权限
    if (typeof window !== "undefined" && "Notification" in window && Notification.permission === "default") {
      Notification.requestPermission();
    }

    // 连接WebSocket
    intradayWs.connect();

    // 监听预警
    const unsubAlert = intradayWs.on("alert", (_, data) => {
      addToast(data);
    });

    // 监听买入信号
    const unsubSignal = intradayWs.on("buy_signal", (_, data) => {
      addToast(data);
    });

    // 初始化已有的strong signals
    const cache = intradayWs.getStockCache();
    cache.forEach((stock: any) => {
      if (stock.buy_signal?.is_strong_recommend) {
        addToast({
          code: stock.code,
          name: stock.name,
          message: `发现买入信号: ${stock.name} 评分${stock.buy_signal.total_score}`,
          level: "danger",
          timestamp: stock.buy_signal.timestamp,
          detail: stock.buy_signal,
          alert_type: "buy_signal",
        });
      }
    });

    return () => {
      unsubAlert();
      unsubSignal();
    };
  }, [addToast]);

  // 移除新标记动画
  useEffect(() => {
    if (toasts.length === 0) return;
    const timer = setTimeout(() => {
      setToasts((prev) => prev.map((t) => ({ ...t, isNew: false })));
    }, 2000);
    return () => clearTimeout(timer);
  }, [toasts.length]);

  // 自动移除旧消息
  const visibleToasts = isMinimized ? toasts.slice(0, 2) : toasts.slice(0, maxVisible);

  const dismissToast = (id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  };

  const getLevelStyle = (level: string, isNew: boolean): string => {
    const base = "transition-all duration-300 ";
    if (isNew) {
      switch (level) {
        case "danger": return base + "border-l-red-500 bg-red-500/10";
        case "warning": return base + "border-l-orange-500 bg-orange-500/10";
        default: return base + "border-l-blue-500 bg-blue-500/10";
      }
    }
    return base + "border-l-[#334155] bg-[#1e293b]/80";
  };

  return (
    <div className="fixed bottom-4 left-4 z-[9999] w-80 max-w-[90vw]">
      {/* Header */}
      <div
        className="flex items-center justify-between px-3 py-1.5 rounded-t-lg cursor-pointer select-none"
        style={{ backgroundColor: "#0f172a", border: "1px solid #334155", borderBottom: "none" }}
        onClick={() => setIsMinimized(!isMinimized)}
      >
        <div className="flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-red-500 animate-pulse" />
          <span className="text-xs font-bold text-gray-200">盘中监控</span>
          <span className="text-xs text-gray-500">{toasts.length}</span>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-xs text-gray-500">{isMinimized ? "展开" : "收起"}</span>
          <button
            onClick={(e) => { e.stopPropagation(); setToasts([]); }}
            className="text-gray-500 hover:text-white text-xs"
            title="清除"
          >
            清除
          </button>
        </div>
      </div>

      {/* Toast List */}
      <div
        className="overflow-hidden rounded-b-lg"
        style={{
          backgroundColor: "#0f172a",
          border: "1px solid #334155",
          borderTop: "none",
        }}
      >
        {visibleToasts.length === 0 ? (
          <div className="px-3 py-4 text-center text-xs text-gray-500">
            暂无预警信号
          </div>
        ) : (
          <div className="max-h-80 overflow-y-auto">
            {visibleToasts.map((toast) => (
              <div
                key={toast.id}
                className={`px-3 py-2 border-l-2 border-b border-[#1e293b] cursor-pointer hover:bg-[#1e293b]/50 relative group ${getLevelStyle(toast.level, toast.isNew)}`}
                onClick={() => dismissToast(toast.id)}
                title={toast.message}
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-1.5">
                      <span className={`text-xs font-bold ${toast.level === "danger" ? "text-red-400" : toast.level === "warning" ? "text-orange-400" : "text-blue-400"}`}>
                        {toast.name}
                      </span>
                      {toast.detail?.total_score && (
                        <span className={`text-xs font-bold ${toast.detail.is_strong_recommend ? "text-red-400 animate-pulse" : "text-orange-400"}`}>
                          {toast.detail.total_score}分
                        </span>
                      )}
                    </div>
                    <div className="text-xs text-gray-400 truncate mt-0.5">
                      {toast.message}
                    </div>
                    <div className="text-[10px] text-gray-600 mt-0.5">
                      {toast.timestamp}
                    </div>
                  </div>
                  <button
                    onClick={(e) => { e.stopPropagation(); dismissToast(toast.id); }}
                    className="text-gray-600 hover:text-white text-xs opacity-0 group-hover:opacity-100 transition-opacity shrink-0"
                  >
                    ✕
                  </button>
                </div>
                {toast.isNew && (
                  <div className="absolute right-2 top-2 w-1.5 h-1.5 rounded-full bg-red-500" />
                )}
              </div>
            ))}
          </div>
        )}

        {toasts.length > maxVisible && !isMinimized && (
          <div className="px-3 py-1.5 text-center text-xs text-gray-600 border-t border-[#1e293b]">
            还有 {toasts.length - maxVisible} 条消息
          </div>
        )}
      </div>
    </div>
  );
}
