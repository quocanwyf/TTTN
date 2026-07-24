import axios from "axios";

/**
 * Axios client dùng chung cho toàn bộ gọi REST API (docs/07-RestApi.md, base /api/v1).
 * Interceptor gắn Bearer token và refresh token sẽ bổ sung ở Giai đoạn 3 khi có Auth thật.
 */
export const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api/v1",
});
