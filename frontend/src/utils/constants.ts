/**
 * Frontend Constants
 *
 * Immutable values used across the frontend application.
 */

export const BACKEND_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

export const ASSET_CLASSES = [
  'XAUUSD',
  'BTCUSD',
  'XAGUSD',
  'USOIL.cash',
  'US30.cash',
  'US100.cash',
  'US500.cash',
  'US2000.cash',
] as const;

export type AssetSymbol = (typeof ASSET_CLASSES)[number];

export const KILLZONE_LONDON = { start: 8, end: 12 } as const;
export const KILLZONE_NEW_YORK = { start: 13, end: 17 } as const;
