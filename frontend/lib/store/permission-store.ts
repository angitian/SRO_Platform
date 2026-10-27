// Permission store — effective feature access for the current user (ADR-0021).
// Drives the App Directory gate; falls back to hardcoded APP_ACCESS when the
// registry API is unavailable (offline / error / not logged in).
import { create } from "zustand";
import { postgresApi } from "@/lib/api";

interface PermissionState {
  /** feature_key → allowed (resolved for the current user's role + school) */
  effective: Record<string, boolean> | null;
  loaded: boolean;
  load: () => Promise<void>;
  reset: () => void;
}

export const usePermissionStore = create<PermissionState>((set) => ({
  effective: null,
  loaded: false,

  load: async () => {
    try {
      const res = await postgresApi.get("/permissions/effective", {
        headers: { "X-Cache": "false" },
      });
      const items: Array<{ feature_key: string; allowed: boolean }> = res.data?.items ?? [];
      const map: Record<string, boolean> = {};
      for (const item of items) {
        map[item.feature_key] = item.allowed;
      }
      set({ effective: map, loaded: true });
    } catch {
      // fallback: resolveAppAccess ใช้ APP_ACCESS hardcode เดิม
      set({ effective: null, loaded: false });
    }
  },

  reset: () => set({ effective: null, loaded: false }),
}));
