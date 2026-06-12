const API_BASE = "/api";

async function fetchApi<T>(path: string): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    cache: "no-store",
  });
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

export async function getMarketPulse(tradeDate?: string) {
  const params = tradeDate ? `?trade_date=${tradeDate}` : "";
  return fetchApi<import("@/types").MarketPulse>(`/market/pulse${params}`);
}

export async function getMarketTemperature() {
  return fetchApi<{ date: string; limit_up_count: number }[]>("/market/temperature");
}

export async function getConceptHeat(topN: number = 10) {
  return fetchApi<import("@/types").ConceptHeat[]>(`/concepts/heat?top_n=${topN}`);
}

export async function getFirstToSecond(tradeDate?: string) {
  const params = tradeDate ? `?trade_date=${tradeDate}` : "";
  return fetchApi<import("@/types").StrategyStock[]>(`/strategy/first-to-second`);
}

export async function getWeakToStrong(tradeDate?: string) {
  const params = tradeDate ? `?trade_date=${tradeDate}` : "";
  return fetchApi<import("@/types").WeakToStrongStock[]>(`/strategy/weak-to-strong`);
}

export async function getDragons(tradeDate?: string) {
  const params = tradeDate ? `?trade_date=${tradeDate}` : "";
  return fetchApi<import("@/types").DragonStock[]>(`/strategy/dragons`);
}

export async function getBacktestHistory() {
  return fetchApi<import("@/types").BacktestResult[]>("/backtest/history");
}

export async function getKlineData(code: string) {
  return fetchApi<import("@/types").KlineData[]>(`/stocks/kline/${code}`);
}

export async function getMarketAnalysis() {
  return fetchApi<import("@/types").MarketAnalysis>("/market/analysis");
}

export async function getBoardLadder(tradeDate?: string) {
  const params = tradeDate ? `?trade_date=${tradeDate}` : "";
  return fetchApi<import("@/types").BoardLadderEntry[]>(`/market/board-ladder${params}`);
}

export async function getLimitUpList(tradeDate?: string) {
  const params = tradeDate ? `?trade_date=${tradeDate}` : "";
  return fetchApi<import("@/types").LimitUpStock[]>(`/market/limit-up-list${params}`);
}

export async function runAllStrategies() {
  const res = await fetch(`${API_BASE}/strategy/run-all`, { method: "POST" });
  return res.json();
}

export async function runBacktest(startDate: string, endDate: string, capital: number = 100000) {
  const res = await fetch(`${API_BASE}/backtest/run?start_date=${startDate}&end_date=${endDate}&initial_capital=${capital}`, { method: "POST" });
  return res.json();
}

// ===== 盘中监控 API =====
import type { IntradayMonitorData } from "@/types/intraday";

export async function getIntradayMonitor(
  onlyDetected?: boolean,
  strongOnly?: boolean
): Promise<IntradayMonitorData> {
  const params = new URLSearchParams();
  if (onlyDetected) params.set("only_detected", "true");
  if (strongOnly) params.set("strong_only", "true");
  const qs = params.toString();
  return fetchApi(`/intraday/monitor${qs ? "?" + qs : ""}`);
}

export async function getIntradayAlerts(limit: number = 50) {
  return fetchApi<{ alerts: any[] }>(`/intraday/alerts?limit=${limit}`);
}

export async function getStrongSignals() {
  return fetchApi<{ count: number; signals: any[] }>("/intraday/signals/strong");
}

export async function loadIntradayPool(tradeDate?: string) {
  const params = tradeDate ? `?trade_date=${tradeDate}` : "";
  const res = await fetch(`${API_BASE}/intraday/load-pool${params}`, { method: "POST" });
  return res.json();
}

export async function resetIntradayMonitor() {
  const res = await fetch(`${API_BASE}/intraday/reset`, { method: "POST" });
  return res.json();
}
