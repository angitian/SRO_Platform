/**
 * Authenticated API client
 * Uses relative URL `/api/v1/...` — nginx proxies to backend in production,
 * next.config.js rewrite handles dev mode.
 */
import { getToken, clearAuthData } from "@/lib/auth";

const BASE = "/api/v1";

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
  const token = getToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options.headers as Record<string, string>),
  };

  const res = await fetch(`${BASE}${path}`, { ...options, headers });
  return handleResponse<T>(res);
}

/** Multipart upload — does NOT set Content-Type (browser sets boundary) */
export async function apiUpload<T>(path: string, body: FormData): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = token
    ? { Authorization: `Bearer ${token}` }
    : {};

  const res = await fetch(`${BASE}${path}`, {
    method: "POST",
    headers,
    body,
  });
  return handleResponse<T>(res);
}
