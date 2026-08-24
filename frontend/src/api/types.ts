export interface AdminInfo {
  admin_id: number;
  username: string;
  full_name: string;
  role: "super_admin" | "staff";
  must_change_password?: boolean;
}

export interface LoginResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  admin: AdminInfo;
}

export interface UserListItem {
  user_id: number;
  user_code: string;
  full_name: string;
  email: string | null;
  role: "resident" | "staff" | "contractor";
  is_active: boolean;
}

export interface EmbeddingItem {
  embedding_id: number;
  source_image_path: string;
  is_active: boolean;
  created_at: string;
}

export interface UserDetail extends UserListItem {
  created_by: number;
  created_at: string;
  embeddings: EmbeddingItem[];
}

export interface PagedResponse<T> {
  data: T[];
  meta: { page: number; limit: number; total: number };
}

export interface EnrollResult {
  user_id: number;
  user_code: string;
  full_name: string;
  role: "resident" | "staff" | "contractor";
  is_active: boolean;
  embeddings_created: number;
  rejected_images: { filename: string; reason: string }[];
}

export interface AddEmbeddingsResult {
  embeddings_created: number;
  rejected_images: { filename: string; reason: string }[];
}

export interface ApiErrorBody {
  error: {
    code: string;
    message: string;
    details?: { field: string; issue: string }[];
  };
}

export type AccessDirection = "IN" | "OUT";

export interface AccessLogItem {
  access_log_id: number;
  user_id: number | null;
  visitor_id: number | null;
  subject_type: string;
  full_name: string;
  event_time: string;
  direction: AccessDirection;
  camera_id: number | null;
  source: "AUTO" | "MANUAL";
  note: string | null;
  created_by_admin: number | null;
}

export interface AccessLogStatDay {
  date: string;
  total_in: number;
  total_out: number;
  total_events: number;
}

export interface AccessLogStatUser extends AccessLogStatDay {
  user_id: number;
  full_name: string;
}

export interface AccessLogStatistics {
  group_by: "day" | "user";
  data: AccessLogStatDay[] | AccessLogStatUser[];
}

export interface CurrentStatus {
  user_id: number;
  current_state: "INSIDE" | "OUTSIDE";
  last_event: { direction: AccessDirection; event_time: string } | null;
}

export interface UnknownLogItem {
  unknown_log_id: number;
  image_url: string;
  captured_at: string;
  camera_id: number;
  max_similarity_score: number | null;
  is_reviewed: boolean;
}

export interface CameraItem {
  camera_id: number;
  camera_name: string;
  location: string | null;
  status: "ONLINE" | "OFFLINE" | "ERROR";
  last_heartbeat: string | null;
}
