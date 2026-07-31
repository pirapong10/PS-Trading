/**
 * Formatters
 *
 * Pure utility functions for display formatting.
 */

import type { MarketData } from '../types/market';

/**
 * Safely convert the news field (string | object | array) into a display string.
 */
export function formatNews(news: MarketData['news']): string {
  if (typeof news === 'string') return news;
  if (Array.isArray(news))
    return news.map((n) => `${n.headline} (${n.sentiment})`).join(' | ');
  if (news && typeof news === 'object') return `${news.headline} (${news.sentiment})`;
  return 'N/A';
}

/**
 * Format a price based on symbol type.
 */
export function formatPrice(price: number, symbol: string): string {
  const decimals = symbol.includes('.cash') || symbol === 'BTCUSD' ? 2 : 5;
  return price.toFixed(decimals);
}
