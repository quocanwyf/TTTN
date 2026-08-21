import { apiClient } from "./client";
import type { AccessDirection, AccessLogItem, AccessLogStatistics, CurrentStatus, PagedResponse } from "./types";

export interface ListAccessLogsParams {
  user_id?: number;
  visitor_id?: number;
  subject_type?: "user" | "visitor";
  from?: string;
  to?: string;
  direction?: AccessDirection;
  page?: number;
  limit?: number;
}

export function listAccessLogs(params: ListAccessLogsParams) {
  return apiClient.get<PagedResponse<AccessLogItem>>("/access-logs", { params }).then((r) => r.data);
}

export function getAccessLogStatistics(params: { from: string; to: string; group_by: "day" | "user"; user_id?: number; visitor_id?: number }) {
  return apiClient.get<AccessLogStatistics>("/access-logs/statistics", { params }).then((r) => r.data);
}

export function getCurrentStatus(userId: number) {
  return apiClient.get<CurrentStatus>(`/access-logs/current-status/${userId}`).then((r) => r.data);
}

export function createManualAccessLog(payload: {
  user_id?: number;
  visitor_id?: number;
  direction: AccessDirection;
  event_time?: string;
  note?: string;
}) {
  return apiClient.post("/access-logs", payload).then((r) => r.data);
}

export interface ExportAccessLogsParams {
  user_id?: number;
  visitor_id?: number;
  subject_type?: "user" | "visitor";
  from?: string;
  to?: string;
  direction?: AccessDirection;
}

/** Tải file Excel từ /access-logs/export và trigger browser download */
export async function exportAccessLogsExcel(params: ExportAccessLogsParams): Promise<void> {
  const res = await apiClient.get("/access-logs/export", {
    params,
    responseType: "blob",
  });

  // Lấy tên file từ header Content-Disposition hoặc fallback
  const disposition: string = res.headers["content-disposition"] ?? "";
  const match = disposition.match(/filename=([^;]+)/);
  const filename = match ? match[1].trim() : "access_log.xlsx";

  // Trigger download
  const url = URL.createObjectURL(new Blob([res.data as BlobPart]));
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}
