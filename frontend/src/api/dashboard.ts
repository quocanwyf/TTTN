import { apiClient } from "./client";

export interface HourlyStat {
  hour: number;
  in: number;
  out: number;
}

export interface DashboardSummary {
  today_in: number;
  visitors_inside: number;
  hourly: HourlyStat[];
}

export function getDashboardSummary() {
  return apiClient.get<DashboardSummary>("/dashboard-stats/summary").then((r) => r.data);
}
