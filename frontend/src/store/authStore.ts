import { create } from "zustand";
import { persist } from "zustand/middleware";
import type { AdminInfo } from "../api/types";

interface AuthState {
  accessToken: string | null;
  refreshToken: string | null;
  admin: AdminInfo | null;
  setSession: (accessToken: string, refreshToken: string, admin: AdminInfo) => void;
  setAccessToken: (accessToken: string) => void;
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
      clear: () => set({ accessToken: null, refreshToken: null, admin: null }),
    }),
    { name: "tttn-auth" },
  ),
);
