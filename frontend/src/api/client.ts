import axios, { AxiosError } from "axios";
import { useAuthStore } from "../store/authStore";

/**
 * Axios client dùng chung cho toàn bộ gọi REST API (docs/07-RestApi.md, base /api/v1).
 * Interceptor gắn Bearer token; nếu access token hết hạn (401) thì tự refresh 1 lần rồi
 * gọi lại request gốc, refresh thất bại thì đăng xuất (BR-10).
 */
export const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api/v1",
});

apiClient.interceptors.request.use((config) => {
  const token = useAuthStore.getState().accessToken;
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

let refreshPromise: Promise<string> | null = null;

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const original = error.config as (typeof error.config & { _retried?: boolean }) | undefined;
    const isAuthEndpoint = original?.url?.includes("/auth/login") || original?.url?.includes("/auth/refresh");

    if (error.response?.status === 401 && original && !original._retried && !isAuthEndpoint) {
      original._retried = true;
      const refreshToken = useAuthStore.getState().refreshToken;
      if (!refreshToken) {
        useAuthStore.getState().clear();
        return Promise.reject(error);
      }

      try {
        refreshPromise ??= axios
          .post(`${apiClient.defaults.baseURL}/auth/refresh`, { refresh_token: refreshToken })
          .then((res) => {
            useAuthStore.getState().setAccessToken(res.data.access_token);
            return res.data.access_token as string;
          })
          .finally(() => {
            refreshPromise = null;
          });

        const newToken = await refreshPromise;
        original.headers = original.headers ?? {};
        original.headers.Authorization = `Bearer ${newToken}`;
        return apiClient.request(original);
      } catch {
        useAuthStore.getState().clear();
        return Promise.reject(error);
      }
    }

    return Promise.reject(error);
  },
);
