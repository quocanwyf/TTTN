import { apiClient } from "./client";
import type { PagedResponse, UnknownLogItem } from "./types";

export interface ListUnknownLogsParams {
  from?: string;
  to?: string;
  is_reviewed?: boolean;
  page?: number;
  limit?: number;
}

export function listUnknownLogs(params: ListUnknownLogsParams) {
  return apiClient.get<PagedResponse<UnknownLogItem>>("/unknown-logs", { params }).then((r) => r.data);
}

export function markUnknownLogReviewed(unknownLogId: number, isReviewed: boolean) {
  return apiClient.patch(`/unknown-logs/${unknownLogId}`, { is_reviewed: isReviewed }).then((r) => r.data);
}

export function deleteUnknownLog(unknownLogId: number) {
  return apiClient.delete(`/unknown-logs/${unknownLogId}`);
}

/** Base gốc backend (không kèm /api/v1) — dùng để dựng URL ảnh phục vụ từ /media. */
export function apiOrigin(): string {
  return (apiClient.defaults.baseURL ?? "").replace(/\/api\/v1\/?$/, "");
}
