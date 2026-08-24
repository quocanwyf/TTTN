import { apiClient } from "./client";
import type { AddEmbeddingsResult, EnrollResult, PagedResponse, UserDetail, UserListItem } from "./types";

export interface ListUsersParams {
  search?: string;
  is_active?: boolean;
  page?: number;
  limit?: number;
}

export function listUsers(params: ListUsersParams) {
  return apiClient.get<PagedResponse<UserListItem>>("/users", { params }).then((r) => r.data);
}

export function getUser(userId: number) {
  return apiClient.get<UserDetail>(`/users/${userId}`).then((r) => r.data);
}

export interface EnrollPayload {
  user_code: string;
  full_name: string;
  email?: string;
  role?: "resident" | "staff" | "contractor";
  images: File[];
}

export function enrollUser(payload: EnrollPayload) {
  const form = new FormData();
  form.append("user_code", payload.user_code);
  form.append("full_name", payload.full_name);
  if (payload.email) form.append("email", payload.email);
  if (payload.role) form.append("role", payload.role);
  payload.images.forEach((file) => form.append("images", file));

  return apiClient.post<EnrollResult>("/users", form).then((r) => r.data);
}

export function updateUser(userId: number, payload: { full_name?: string; email?: string; role?: "resident" | "staff" | "contractor" }) {
  return apiClient.patch(`/users/${userId}`, payload).then((r) => r.data);
}

export function addEmbeddings(userId: number, images: File[]) {
  const form = new FormData();
  images.forEach((file) => form.append("images", file));
  return apiClient.post<AddEmbeddingsResult>(`/users/${userId}/embeddings`, form).then((r) => r.data);
}

export function deleteEmbedding(userId: number, embeddingId: number) {
  return apiClient.delete(`/users/${userId}/embeddings/${embeddingId}`);
}

export function softDeleteUser(userId: number) {
  return apiClient.delete(`/users/${userId}`);
}

export function restoreUser(userId: number) {
  return apiClient.post(`/users/${userId}/restore`);
}
