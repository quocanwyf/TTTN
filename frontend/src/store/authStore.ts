import { create } from "zustand";
import { persist } from "zustand/middleware";
import type { AdminInfo } from "../api/types";

interface AuthState {
  accessToken: string | null;
  refreshToken: string | null;
  admin: AdminInfo | null;
  setSession: (accessToken: string, refreshToken: string, admin: AdminInfo) => void;
  setAccessToken: (accessToken: string) => void;
  setTokens: (accessToken: string, refreshToken: string) => void;
  markPasswordChanged: () => void;
  clear: () => void;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      accessToken: null,
      refreshToken: null,
      admin: null,
      setSession: (accessToken, refreshToken, admin) => set({ accessToken, refreshToken, admin }),
      setAccessToken: (accessToken) => set({ accessToken }),
      setTokens: (accessToken, refreshToken) => set({ accessToken, refreshToken }),
      markPasswordChanged: () => set((state) => ({ admin: state.admin ? { ...state.admin, must_change_password: false } : null })),
      clear: () => set({ accessToken: null, refreshToken: null, admin: null }),
    }),
    { name: "tttn-auth" },
  ),
);
