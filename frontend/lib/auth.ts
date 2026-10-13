// Authentication utilities for SRO App Frontend
//
// Phase 2.1: JWT tokens are now stored in httpOnly cookies set by the backend.
// The frontend no longer writes access/refresh tokens to localStorage. The user
// object (non-sensitive profile data) is still cached in localStorage so the UI
// can render without an extra /me round-trip on every page load.
//
// During the transition period, getToken()/getRefreshToken() still return any
// token the backend happened to put in the JSON body, so Bearer-header clients
// keep working. New code should rely on cookies + `credentials: 'include'`.

const API_BASE = `${process.env.NEXT_PUBLIC_API_URL || ""}/api/v1`;

export interface AuthUser {
  id: string;
  email: string;
  username: string;
  full_name: string;
  is_active: boolean;
  is_superuser: boolean;
  role: "admin" | "school_admin" | "teacher" | "viewer" | "mep_head" | "academic_head" | "director";
  created_at: string;
  updated_at: string;
}

export interface AuthResponse {
  user: AuthUser;
  access_token: string;
  refresh_token: string;
  token_type: string;
  csrf_token?: string;
}

// ---- Token / User storage ----
// Tokens now live in httpOnly cookies. These helpers remain for backward
// compatibility with code paths that still read tokens from localStorage, but
// saveAuthData() no longer writes tokens to localStorage.

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  // httpOnly cookies are not readable from JS — return null and let the API
  // client rely on `credentials: 'include'` instead.
  return null;
}

export function setToken(_token: string): void {
  // No-op: tokens are managed by the backend via httpOnly cookies.
}

export function getRefreshToken(): string | null {
  if (typeof window === "undefined") return null;
  // httpOnly cookies are not readable from JS.
  return null;
}

export function getCsrfToken(): string | null {
  if (typeof window === "undefined") return null;
  // CSRF cookie is NOT httpOnly, so JS can read it for the double-submit pattern.
  const match = document.cookie
    .split("; ")
    .find((row) => row.startsWith("sro_csrf_token="));
  return match ? decodeURIComponent(match.split("=")[1] ?? "") : null;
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

/**
 * Role-based landing path (ux-ui-v2 §7.1/§7.5):
 * admin → /legacy (ภาพรวมระบบเดิม) · roles ใหม่ทั้งหมด → / (Role Dashboard)
 */
export function getRoleLandingPath(role?: string): string {
  return role === "admin" ? "/legacy" : "/";
}

export function saveAuthData(data: AuthResponse): void {
  // Only cache the non-sensitive user profile in localStorage.
  // Tokens are delivered via httpOnly Set-Cookie headers from the backend.
  localStorage.setItem("sro_user", JSON.stringify(data.user));
  // Clear any stale API cache from previous session
  import("./api").then((m) => m.clearApiCache()).catch(() => {});
}

export function clearAuthData(): void {
  if (typeof window === "undefined") return;
  // Tokens are cleared by calling /auth/logout (which clears cookies), but we
  // also drop any stale localStorage entries from the previous scheme.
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
  // We cannot read httpOnly cookies from JS, so treat presence of cached user
  // data as the signal. The API client will receive a 401 if the cookie is
  // missing/expired and trigger the refresh flow.
  return !!getUser();
}

// ---- API calls (using fetch with relative URL → nginx proxies to backend) ----
// `credentials: 'include'` ensures cookies are sent and Set-Cookie is honored.

export async function loginApi(identifier: string, password: string): Promise<AuthResponse> {
  const res = await fetch(`${API_BASE}/auth/login`, {
    method: "POST",
    credentials: "include",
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
    credentials: "include",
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
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ credential }),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || data.detail || "Google login failed");
  return data as AuthResponse;
}

export async function logoutApi(): Promise<void> {
  try {
    await fetch(`${API_BASE}/auth/logout`, {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
    });
  } catch {
    // Best-effort — cookies may already be gone.
  }
}

