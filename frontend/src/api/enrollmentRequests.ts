import { apiClient } from "./client";
import type { PagedResponse } from "./types";

export interface EnrollmentRequestImage {
  image_id: number;
  image_path: string;
  created_at: string;
}

export interface EnrollmentRequestItem {
  request_id: number;
  full_name: string;
  user_code: string;
  email: string | null;
  phone: string | null;
  role: string;
  status: "PENDING" | "APPROVED" | "REJECTED";
  notes: string | null;
  created_at: string;
  updated_at: string;
  images: EnrollmentRequestImage[];
}

export interface SubmitEnrollmentRequestPayload {
  full_name: string;
  user_code: string;
  email?: string;
  phone?: string;
  role: string;
  images: File[];
}

export function submitEnrollmentRequest(payload: SubmitEnrollmentRequestPayload) {
  const form = new FormData();
  form.append("full_name", payload.full_name);
  form.append("user_code", payload.user_code);
  if (payload.email) form.append("email", payload.email);
  if (payload.phone) form.append("phone", payload.phone);
  form.append("role", payload.role);
  payload.images.forEach((file) => form.append("images", file));

  return apiClient.post<{ message: string; request_id: number }>("/enrollment-requests", form).then((r) => r.data);
}

export function listEnrollmentRequests(params?: { status_filter?: string; page?: number; limit?: number }) {
  return apiClient.get<PagedResponse<EnrollmentRequestItem>>("/enrollment-requests", { params }).then((r) => r.data);
}

export function reviewEnrollmentRequest(requestId: number, payload: { action: "APPROVE" | "REJECT"; notes?: string }) {
  return apiClient.post<{ message: string; user_id?: number; embeddings_created?: number; rejected_images?: any[] }>(`/enrollment-requests/${requestId}/review`, payload).then((r) => r.data);
}
