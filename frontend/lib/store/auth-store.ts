import { create } from "zustand";
import { devtools, persist } from "zustand/middleware";
import { User, authApi } from "../api/auth";

import { clearAuthData } from "../auth";

interface AuthState {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  error: string | null;
  login: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  register: (userData: any) => Promise<void>;
  refreshUser: () => Promise<void>;
  clearError: () => void;
}

/**
 * Shape of the auth response returned by /auth/login, /auth/register, /auth/google.
 * The backend `_format_user_output` includes `role`, `is_superuser`, etc.
 */
interface AuthResponseShape {
  user: User;
  access_token?: string;
  refresh_token?: string;
  token?: string;
  token_type?: string;
}

/**
 * Hydrate the zustand auth store from a raw auth API response.
 *
 * Login/register/google flows in the app use `saveAuthData()` (which only
 * writes the non-sensitive user profile to localStorage). Without this helper,
 * `useAuthStore.user` stays null and role-gated UI (e.g. the sidebar
 * "Administration" section) never renders. Call this immediately after
 * `saveAuthData(data)` so the store mirrors the freshly-authenticated user.
 */
export function hydrateAuthStore(data: AuthResponseShape): void {
  useAuthStore.setState({
    user: data.user,
    token: data.access_token ?? data.token ?? null,
    isAuthenticated: true,
    isLoading: false,
    error: null,
  });
}

export const useAuthStore = create<AuthState>()(
  devtools(
    persist(
      (set, get) => ({
        user: null,
        token: null,
        isAuthenticated: false,
        isLoading: false,
        error: null,

        login: async (email: string, password: string) => {
          set({ isLoading: true, error: null });
          try {
            const response = await authApi.login({ email, password });
            
            set({
              user: response.user,
              token: response.token,
              isAuthenticated: true,
              isLoading: false,
            });

            // Phase 2.1: token is delivered via httpOnly cookie by the backend.
            // We keep the in-memory token for legacy selectors but no longer
            // persist it to localStorage.
          } catch (error: any) {
            set({
              error: error.message || "Login failed",
              isLoading: false,
            });
            throw error;
          }
        },

        logout: async () => {
          set({ isLoading: true });
          try {
            await authApi.logout();
          } catch (error) {
            console.error("Logout error:", error);
            throw error;
          } finally {
            set({
              user: null,
              token: null,
              isAuthenticated: false,
              isLoading: false,
            });
            clearAuthData();
          }
        },

        register: async (userData: any) => {
          set({ isLoading: true, error: null });
          try {
            const response = await authApi.register(userData);
            
            set({
              user: response.user,
              token: response.token,
              isAuthenticated: true,
              isLoading: false,
            });

            // Phase 2.1: token delivered via httpOnly cookie — no localStorage write.
          } catch (error: any) {
            set({
              error: error.message || "Registration failed",
              isLoading: false,
            });
            throw error;
          }
        },

        refreshUser: async () => {
          try {
            const user = await authApi.getCurrentUser();
            set({ user: user as User, isAuthenticated: true });
          } catch (error) {
            set({ user: null, isAuthenticated: false });
            throw error;
          }
        },

        clearError: () => {
          set({ error: null });
        },
      }),
      {
        name: "sro-app-auth",
        partialize: (state) => ({
          user: state.user,
          token: state.token,
          isAuthenticated: state.isAuthenticated,
        }),
      }
    ),
    { name: "Auth Store" }
  )
);

// Selectors for selective subscriptions
export const selectUser = (state: AuthState) => state.user;
export const selectIsAuthenticated = (state: AuthState) => state.isAuthenticated;
export const selectToken = (state: AuthState) => state.token;
