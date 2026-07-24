import { apiClient } from "./client";
import type { LoginResponse } from "./types";

export function login(username: string, password: string) {
  return apiClient.post<LoginResponse>("/auth/login", { username, password }).then((r) => r.data);
}

export function logout(refreshToken: string) {
  return apiClient.post("/auth/logout", { refresh_token: refreshToken });
}

export function changePassword(oldPassword: string, newPassword: string) {
  return apiClient.patch("/auth/password", { old_password: oldPassword, new_password: newPassword });
}
