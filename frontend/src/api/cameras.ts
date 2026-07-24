import { apiClient } from "./client";
import type { CameraItem } from "./types";

export function listCameras() {
  return apiClient.get<{ data: CameraItem[] }>("/cameras").then((r) => r.data.data);
}
