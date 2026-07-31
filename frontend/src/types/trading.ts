/**
 * Trading Types
 *
 * Shared TypeScript interfaces for trading-related data structures.
 */

export interface TradeOrder {
  symbol: string;
  action: 'BUY' | 'SELL';
  risk_percentage: number;
  entry_price: number;
  stop_loss: number;
  take_profit: number;
  prompt_used?: string;
  ai_rationale?: string;
}

export interface TradeOrderResponse {
  status: string;
  ticket: number;
  volume: number;
  price: number;
  order_type: string;
  comment: string;
}

export interface Position {
  ticket: number;
  symbol: string;
  type: string;
  volume: number;
  price_open: number;
  price_current: number;
  sl: number;
  tp: number;
  profit: number;
}
