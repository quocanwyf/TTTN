import { apiClient } from "./client";
import type { AccessDirection, AccessLogItem, AccessLogStatistics, CurrentStatus, PagedResponse } from "./types";

export interface ListAccessLogsParams {
  user_id?: number;
  from?: string;
  to?: string;
  direction?: AccessDirection;
  page?: number;
  limit?: number;
}

export function listAccessLogs(params: ListAccessLogsParams) {
  return apiClient.get<PagedResponse<AccessLogItem>>("/access-logs", { params }).then((r) => r.data);
}

export function getAccessLogStatistics(params: { from: string; to: string; group_by: "day" | "user"; user_id?: number }) {
  return apiClient.get<AccessLogStatistics>("/access-logs/statistics", { params }).then((r) => r.data);
}

export function getCurrentStatus(userId: number) {
  return apiClient.get<CurrentStatus>(`/access-logs/current-status/${userId}`).then((r) => r.data);
}

export function createManualAccessLog(payload: {
  user_id: number;
  direction: AccessDirection;
  event_time?: string;
  note?: string;
}) {
  return apiClient.post("/access-logs", payload).then((r) => r.data);
}
