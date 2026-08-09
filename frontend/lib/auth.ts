// Authentication utilities for SRO App Frontend

const API_BASE = `${process.env.NEXT_PUBLIC_API_URL || ""}/api/v1`;

export interface AuthUser {
  id: string;
  email: string;
  username: string;
  full_name: string;
  is_active: boolean;
  is_superuser: boolean;
  created_at: string;
  updated_at: string;
}

export interface AuthResponse {
  user: AuthUser;
  access_token: string;
  refresh_token: string;
  token_type: string;
}

// ---- Token / User storage ----

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("sro_access_token");
}

export function setToken(token: string): void {
  if (typeof window === "undefined") return;
  localStorage.setItem("sro_access_token", token);
}

export function getRefreshToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("sro_refresh_token");
}

export function getUser(): AuthUser | null {
  if (typeof window === "undefined") return null;
  const raw = localStorage.getItem("sro_user");
  try {
    return raw ? (JSON.parse(raw) as AuthUser) : null;
  } catch {
    return null;
  }
}

export function saveAuthData(data: AuthResponse): void {
  setToken(data.access_token);
  localStorage.setItem("sro_refresh_token", data.refresh_token);
  localStorage.setItem("sro_user", JSON.stringify(data.user));
  // Clear any stale API cache from previous session
  import("./api").then((m) => m.clearApiCache()).catch(() => {});
}

export function clearAuthData(): void {
  if (typeof window === "undefined") return;
  localStorage.removeItem("sro_access_token");
  localStorage.removeItem("sro_refresh_token");
  localStorage.removeItem("sro_user");
  // Keep kru_teacher_profile to preserve profile data across logout/login
  // localStorage.removeItem("kru_teacher_profile");
  localStorage.removeItem("sro_teacher_encryption_keys");
  localStorage.removeItem("sro_school_encryption_keys");
  localStorage.removeItem("sro_student_decrypt_key");
  localStorage.removeItem("lastExamAnalysis");
}

export function isAuthenticated(): boolean {
  return !!getToken();
}

// ---- API calls (using fetch with relative URL → nginx proxies to backend) ----

export async function loginApi(identifier: string, password: string): Promise<AuthResponse> {
  const res = await fetch(`${API_BASE}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ identifier, password }),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || data.detail || "Login failed");
  return data as AuthResponse;
}

export async function registerApi(
  email: string,
  username: string,
  password: string,
  full_name: string
): Promise<AuthResponse> {
  const res = await fetch(`${API_BASE}/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, username, password, full_name }),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || data.detail || "Registration failed");
  return data as AuthResponse;
}

export async function googleLoginApi(credential: string): Promise<AuthResponse> {
  const res = await fetch(`${API_BASE}/auth/google`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ credential }),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || data.detail || "Google login failed");
  return data as AuthResponse;
}

