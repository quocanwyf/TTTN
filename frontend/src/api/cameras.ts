import { apiClient } from "./client";
import type { CameraItem } from "./types";

export interface CameraDetail extends CameraItem {
  connection_string: string;
  updated_at: string;
}

export interface CameraCreateBody {
  camera_name: string;
  location?: string;
  connection_string: string;
}

export interface CameraUpdateBody {
  camera_name?: string;
  location?: string;
  connection_string?: string;
}

export function listCameras(): Promise<CameraItem[]> {
  return apiClient.get<{ data: CameraItem[] }>("/cameras").then((r) => r.data.data);
}

export function createCamera(body: CameraCreateBody): Promise<CameraDetail> {
  return apiClient.post<CameraDetail>("/cameras", body).then((r) => r.data);
}

export function updateCamera(id: number, body: CameraUpdateBody): Promise<CameraDetail> {
  return apiClient.put<CameraDetail>(`/cameras/${id}`, body).then((r) => r.data);
}

export function deleteCamera(id: number): Promise<void> {
  return apiClient.delete(`/cameras/${id}`).then(() => undefined);
}
