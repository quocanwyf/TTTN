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
  token: string;
  images: File[];
}

export function submitEnrollmentRequest(payload: SubmitEnrollmentRequestPayload) {
  const form = new FormData();
  form.append("token", payload.token);
  payload.images.forEach((file) => form.append("images", file));

  return apiClient.post<{ message: string; request_id: number }>("/enrollment-requests", form).then((r) => r.data);
}

export interface InvitationIdentity { full_name: string; user_code: string; role: string; phone: string | null; email: string | null; expires_at: string }
export function verifyInvitation(token: string) {
  return apiClient.get<InvitationIdentity>(`/enrollment-invitations/verify/${encodeURIComponent(token)}`).then((r) => r.data);
}

export interface InvitationCreate { full_name: string; user_code: string; role: string; phone?: string; email?: string; expires_in_hours?: number }
export function createInvitation(payload: InvitationCreate) {
  return apiClient.post<{ invitation_id: number; token: string; expires_at: string }>("/enrollment-invitations", payload).then((r) => r.data);
}
export interface InvitationItem extends InvitationIdentity { invitation_id: number; status: "ACTIVE" | "USED" | "EXPIRED" | "REVOKED"; created_at: string }
export function listInvitations() { return apiClient.get<{data: InvitationItem[]}>("/enrollment-invitations").then((r) => r.data.data); }
export function revokeInvitation(id: number) { return apiClient.post(`/enrollment-invitations/${id}/revoke`).then((r) => r.data); }

export function listEnrollmentRequests(params?: { status_filter?: string; page?: number; limit?: number }) {
  return apiClient.get<PagedResponse<EnrollmentRequestItem>>("/enrollment-requests", { params }).then((r) => r.data);
}

export function reviewEnrollmentRequest(requestId: number, payload: { action: "APPROVE" | "REJECT"; notes?: string }) {
  return apiClient.post<{ message: string; user_id?: number; embeddings_created?: number; rejected_images?: any[] }>(`/enrollment-requests/${requestId}/review`, payload).then((r) => r.data);
}
