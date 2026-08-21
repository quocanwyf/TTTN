import { apiClient } from "./client";
export interface SystemConfigItem { config_key: string; config_value: string; description: string | null; updated_at: string; }
export function listSystemConfigs() { return apiClient.get<{ data: SystemConfigItem[] }>("/system-configs").then((r) => r.data.data); }
export function updateSystemConfig(key: string, value: string) { return apiClient.put<SystemConfigItem>(`/system-configs/${key}`, { config_value: value }).then((r) => r.data); }
