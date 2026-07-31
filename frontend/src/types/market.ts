/**
 * Market Data Types
 *
 * Shared TypeScript interfaces for market-related data structures.
 */

export interface AccountInfo {
  balance: number;
  equity: number;
  margin_free: number;
}

export interface NewsItem {
  headline: string;
  sentiment: string;
  time: string;
}

export interface MarketData {
  symbol: string;
  price: number;
  bid: number;
  ask: number;
  mt5_server_time: number;
  news: string | NewsItem | NewsItem[];
  ohlcv_m15: Record<string, unknown>[];
  quant_logic: string;
  account: AccountInfo;
  timestamp: string;
}

export interface KillzoneStatus {
  label: string;
  color: string;
  glow: string;
}
