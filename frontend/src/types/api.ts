/**
 * API Response Types
 *
 * Generic wrapper types for API responses.
 */

export interface ApiResponse<T> {
  data: T;
  status: string;
  message?: string;
}

export interface ApiError {
  detail: string;
  status_code: number;
}
