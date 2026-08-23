/**
 * Authenticated API client
 * Uses relative URL `/api/v1/...` — nginx proxies to backend in production,
 * next.config.js rewrite handles dev mode.
 *
 * Phase 2.1: tokens are delivered via httpOnly cookies. We rely on
 * `credentials: 'include'` to send them automatically. CSRF header is added
 * for state-changing requests (double-submit cookie pattern).
 */
import { clearAuthData, getCsrfToken } from "@/lib/auth";

const BASE = "/api/v1";
const CSRF_METHODS = new Set(["POST", "PUT", "PATCH", "DELETE"]);

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
    this.name = "ApiError";
  }
}

async function handleResponse<T>(res: Response): Promise<T> {
  if (res.status === 401) {
    clearAuthData();
    window.location.href = "/login";
    throw new ApiError(401, "Unauthorized");
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new ApiError(res.status, data.error || data.detail || `HTTP ${res.status}`);
  }
  return data as T;
}

export async function apiFetch<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const method = (options.method || "GET").toUpperCase();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string>),
  };
  if (CSRF_METHODS.has(method)) {
    const csrf = getCsrfToken();
    if (csrf) headers["X-CSRF-Token"] = csrf;
  }

  const res = await fetch(`${BASE}${path}`, {
    ...options,
    headers,
    credentials: "include",
  });
  return handleResponse<T>(res);
}

/** Multipart upload — does NOT set Content-Type (browser sets boundary) */
export async function apiUpload<T>(path: string, body: FormData): Promise<T> {
  const csrf = getCsrfToken();
  const headers: Record<string, string> = csrf
    ? { "X-CSRF-Token": csrf }
    : {};

  const res = await fetch(`${BASE}${path}`, {
    method: "POST",
    headers,
    body,
    credentials: "include",
  });
  return handleResponse<T>(res);
}
