import { StockBasic, KlineData, MarketPulse, ConceptHeat } from './index';

// ===== 盘中监控类型定义 =====

export interface SnapBuySignal {
  code: string;
  name: string;
  total_score: number;
  level: string;
  breakdown: Record<string, number>;
  detected_by: string[];
  is_strong_recommend: boolean;
  current_price: number;
  change_pct: number;
  distance_to_limit: number;
  board_count: number;
  concept: string;
  timestamp: string;
}

export interface MonitoredStock {
  code: string;
  name: string;
  board_count: number;
  concept: string;
  concept_tags: string[];
  tier_status: string;
  tier_changed_at: string;
  rapid_rise_triggered: boolean;
  rapid_rise_time: string;
  cumulative_big_net: number;
  is_limit_up: boolean;
  price?: number;
  change_pct?: number;
  distance_to_limit?: number;
  volume?: number;
  amount?: number;
  buy_signal?: SnapBuySignal;
}

export interface IntradayAlert {
  code: string;
  name: string;
  alert_type: string;
  message: string;
  level: string;
  timestamp: string;
  detail?: Record<string, any>;
}

export interface IntradayStats {
  total_monitored: number;
  detected_count: number;
  strong_buy_count: number;
  alert_history_count: number;
  stats: {
    rapid_rise_count: number;
    tier_change_count: number;
    sector_link_count: number;
    large_order_count: number;
    buy_signal_count: number;
  };
}

export interface IntradayMonitorData {
  count: number;
  stocks: MonitoredStock[];
  stats: IntradayStats;
}

export interface WSMessage {
  type: string;
  data: any;
}
