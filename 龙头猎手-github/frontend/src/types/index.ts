export interface StockBasic {
  code: string;
  name: string;
  industry?: string;
  concept?: string;
  market?: string;
}

export interface KlineData {
  time: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume?: number;
  amount?: number;
}

export interface MarketPulse {
  date: string;
  limit_up_count: number;
  limit_down_count: number;
  total_board_count: number;
  multi_board_count: number;
  open_board_rate: number;
  emotion_score: number;
  market_temp: string;
}

export interface ConceptHeat {
  rank: number;
  name: string;
  score: number;
  limit_up_count: number;
  board_count: number;
  leader_stock?: string;
  leader_name?: string;
}

export interface StrategyStock {
  rank: number;
  code: string;
  name: string;
  score: number;
  level: string;
  reason?: string;
  concept?: string;
}

export interface DragonStock {
  rank: number;
  code: string;
  name: string;
  score: number;
  level: string;
  reason?: string;
}

export interface WeakToStrongStock {
  rank: number;
  code: string;
  name: string;
  score: number;
  level: string;
  detail?: {
    auction_strength: number;
    open_pct: number;
    seal_quality: number;
    concept_heat: number;
    is_weak_to_strong: boolean;
  };
}

export interface BoardLadderEntry {
  level: number;
  stocks: {
    code: string;
    name: string;
    board_count: number;
    first_limit_time: string;
    seal_amount: number;
    open_board_count: number;
    limit_type: string;
  }[];
}

export interface LimitUpStock {
  code: string;
  name: string;
  board_count: number;
  first_limit_time: string;
  seal_amount: number;
  open_board_count: number;
  limit_type: string;
  volume_shrink: boolean;
  shrink_reason: string;
  concept: string;
  concept_tags: string[];
  is_first_board: boolean;
  has_sector_effect: boolean;
}

export interface MarketAnalysis {
  date: string;
  phase: string;
  max_level: number;
  total_limit_up: number;
  top_stocks: { code: string; name: string; board_count: number }[];
  analysis: string;
  strategy: string;
}

export interface BacktestResult {
  id: number;
  strategy: string;
  start_date: string;
  end_date: string;
  win_rate: number;
  total_return: number;
  max_drawdown: number;
  sharpe_ratio: number;
  total_trades: number;
}

export type SortConfig = {
  key: string;
  direction: "asc" | "desc";
} | null;