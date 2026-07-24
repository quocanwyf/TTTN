export interface AdminInfo {
  admin_id: number;
  username: string;
  full_name: string;
  role: "super_admin" | "staff";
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
