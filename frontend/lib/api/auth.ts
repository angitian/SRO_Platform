import { postgresApi, cachedGet, optimisticUpdate } from "../api";

export interface User {
  id: string;
  email: string;
  username: string;
  full_name: string;
  is_active: boolean;
  is_superuser: boolean;
  role: "admin" | "school_admin" | "teacher" | "viewer" | "mep_head" | "academic_head" | "director";
  created_at?: string;
  updated_at?: string;
  last_login?: string | null;
  school?: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface RegisterRequest {
  email: string;
  password: string;
  name: string;
  role: string;
  school?: string;
}

export interface Session {
  userId: string;
  token: string;
  expiresAt: string;
  createdAt: string;
}

export const authApi = {
  login: async (credentials: LoginRequest) => {
    const response = await postgresApi.post("/auth/login", credentials);
    return response.data;
  },

  register: async (userData: RegisterRequest) => {
    const response = await postgresApi.post("/auth/register", userData);
    return response.data;
  },

  logout: async () => {
    const response = await postgresApi.post("/auth/logout");
    return response.data;
  },

  getCurrentUser: async () => {
    return cachedGet("/auth/me");
  },

  refreshToken: async () => {
    // Phase 2.1: refresh token is in an httpOnly cookie; withCredentials sends it.
    // We pass an empty string for backward compatibility with older backends.
    const response = await postgresApi.post("/auth/refresh", { refresh_token: "" });
    return response.data;
  },

  createSession: async (userId: string): Promise<Session> => {
    const response = await postgresApi.post("/auth/sessions", { user_id: userId });
    return response.data;
  },

  getSessions: async (userId: string): Promise<Session[]> => {
    return cachedGet(`/auth/sessions/${userId}`);
  },

  revokeSession: async (sessionId: string) => {
    const response = await postgresApi.delete(`/auth/sessions/${sessionId}`);
    return response.data;
  },

  resetPassword: async (email: string) => {
    const response = await postgresApi.post("/auth/reset-password", { email });
    return response.data;
  },

  changePassword: async (oldPassword: string, newPassword: string) => {
    const response = await postgresApi.post("/auth/change-password", {
      old_password: oldPassword,
      new_password: newPassword,
    });
    return response.data;
  },
};
