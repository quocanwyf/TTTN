import { apiClient } from "./client";
import type { EnrollResult, PagedResponse } from "./types";

export interface VisitorItem {
  visitor_id: number;
  full_name: string;
  phone: string | null;
  host_user_id: number | null;
  host_name: string | null;
  valid_from: string;
  valid_until: string;
  created_at: string;
  created_by: number;
  embeddings_count: number;
}

export interface ListVisitorsParams {
  search?: string;
  is_active?: boolean;
  page?: number;
  limit?: number;
}

export function listVisitors(params: ListVisitorsParams) {
  return apiClient.get<PagedResponse<VisitorItem>>("/visitors", { params }).then((r) => r.data);
}

export interface EnrollVisitorPayload {
  full_name: string;
  phone?: string;
  host_user_id?: number;
  valid_from?: string;
  valid_until: string;
  images: File[];
}

export function enrollVisitor(payload: EnrollVisitorPayload) {
  const form = new FormData();
  form.append("full_name", payload.full_name);
  if (payload.phone) form.append("phone", payload.phone);
  if (payload.host_user_id) form.append("host_user_id", payload.host_user_id.toString());
  if (payload.valid_from) form.append("valid_from", payload.valid_from);
  form.append("valid_until", payload.valid_until);
  payload.images.forEach((file) => form.append("images", file));

  return apiClient.post<EnrollResult>("/visitors", form).then((r) => r.data);
}

export function deleteVisitor(visitorId: number) {
  return apiClient.delete(`/visitors/${visitorId}`);
}
