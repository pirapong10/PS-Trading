/**
 * Market Service
 *
 * API calls for market data endpoints.
 */

import { apiClient } from './api';
import type { MarketData } from '../types/market';

export const marketService = {
  /**
   * Fetch real-time market data for a symbol.
   */
  getMarketData: (symbol: string): Promise<MarketData> =>
    apiClient<MarketData>(`/market/${symbol}`),
};
