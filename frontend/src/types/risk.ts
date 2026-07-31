/**
 * Risk Types
 *
 * Shared TypeScript interfaces for risk-related data structures.
 */

export interface RiskPlan {
  action: 'BUY' | 'SELL' | 'WAIT';
  risk_percentage: number;
  entry: number | null;
  sl: number | null;
  tp: number | null;
}

export interface RiskStatus {
  daily_loss_pct: number;
  max_daily_loss_pct: number;
  circuit_breaker_active: boolean;
  equity: number;
  balance: number;
  floating_pnl: number;
}
