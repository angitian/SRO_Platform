import axios, { AxiosError } from "axios";
import type { Agent, AgentStatus, DebateSession, SystemMetrics, RiskAnalysis, Alert } from "@/types/api";

declare module "axios" {
  interface InternalAxiosRequestConfig {
    _retry?: boolean;
  }
}

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "";
const POSTGRES_API_BASE_URL = process.env.NEXT_PUBLIC_POSTGRES_API_URL || "/api/v1";

// Simple in-memory cache
const cache = new Map<string, { data: unknown; timestamp: number }>();
const CACHE_TTL = 5 * 60 * 1000; // 5 minutes

// Request deduplication
const pendingRequests = new Map<string, Promise<unknown>>();

// CSRF: state-changing methods that must include the X-CSRF-Token header.
const CSRF_METHODS = new Set(["post", "put", "patch", "delete"]);

function readCsrfCookie(): string | null {
  if (typeof document === "undefined") return null;
  const match = document.cookie
    .split("; ")
    .find((row) => row.startsWith("sro_csrf_token="));
  return match ? decodeURIComponent(match.split("=")[1] ?? "") : null;
}

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
  timeout: 10000,
  withCredentials: true, // Phase 2.1: send/receive httpOnly auth cookies
});

// PostgreSQL-specific API client
export const postgresApi = axios.create({
  baseURL: POSTGRES_API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
  timeout: 15000,
  withCredentials: true, // Phase 2.1: send/receive httpOnly auth cookies
});

// Public no-auth client — ONLY for /api/v1/public/* (timetable share viewer).
// No auth/CSRF interceptors, no credentials: the schedule is gated by an
// unguessable share token, not by the session (ADR-0023).
export const publicApi = axios.create({
  baseURL: POSTGRES_API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
  timeout: 15000,
});

// PostgreSQL error codes
const POSTGRES_ERROR_CODES = {
  CONNECTION_FAILURE: "08000",
  CONNECTION_DOES_NOT_EXIST: "08003",
  CONNECTION_EXCEPTION: "08006",
  DEADLOCK_DETECTED: "40P01",
  UNIQUE_VIOLATION: "23505",
  FOREIGN_KEY_VIOLATION: "23503",
  CHECK_VIOLATION: "23514",
};

// PostgreSQL error handler
const handlePostgresError = (error: AxiosError<Record<string, unknown>>) => {
  if (error.response?.data?.code) {
    const errorCode = error.response.data.code as string;
    if (errorCode === POSTGRES_ERROR_CODES.CONNECTION_FAILURE ||
        errorCode === POSTGRES_ERROR_CODES.CONNECTION_EXCEPTION) {
      console.error("PostgreSQL connection error:", error);
      return new Error("Database connection failed. Please try again.");
    }
    if (errorCode === POSTGRES_ERROR_CODES.DEADLOCK_DETECTED) {
      console.error("PostgreSQL deadlock:", error);
      return new Error("Transaction conflict. Please retry.");
    }
    if (errorCode === POSTGRES_ERROR_CODES.UNIQUE_VIOLATION) {
      return new Error("Duplicate entry detected.");
    }
  }
  return error;
};

// Retry logic for PostgreSQL connection issues
const retryRequest = async <T>(fn: () => Promise<T>, retries = 3, delay = 1000): Promise<T> => {
  try {
    return await fn();
  } catch (error: unknown) {
    const axiosError = error as AxiosError;
    if (retries > 0 && (axiosError.code === "ECONNABORTED" || axiosError.code === "ECONNREFUSED")) {
      console.log(`Retrying request... (${retries} attempts remaining)`);
      await new Promise(resolve => setTimeout(resolve, delay));
      return retryRequest(fn, retries - 1, delay * 2);
    }
    throw error;
  }
};

import { clearAuthData } from "./auth";

// ── Token refresh state ──────────────────────────────────────────────────────
let isRefreshing = false;
let refreshQueue: Array<(token: string) => void> = [];

async function tryRefreshOrLogout(): Promise<string> {
  if (isRefreshing) {
    return new Promise<string>((resolve, reject) => {
      refreshQueue.push((token: string) => (token ? resolve(token) : reject(new Error("session_expired"))));
    });
  }
  isRefreshing = true;
  try {
    // Phase 2.1: refresh token is now in an httpOnly cookie — backend reads it
    // automatically because withCredentials=true. We still send an empty
    // refresh_token body for backward compatibility with older backend versions.
    const res = await postgresApi.post("/auth/refresh", { refresh_token: "" });
    const newToken: string | undefined = res.data?.access_token;
    if (!newToken) throw new Error("no_access_token");
    // Tokens are stored in cookies by the backend; no localStorage writes.
    refreshQueue.forEach((cb) => cb(newToken));
    return newToken;
  } catch {
    refreshQueue.forEach((cb) => cb(""));
    clearAuthData();
    if (typeof window !== "undefined") {
      setTimeout(() => { window.location.href = "/login"; }, 0);
    }
    throw new Error("session_expired");
  } finally {
    isRefreshing = false;
    refreshQueue = [];
  }
}

// ── Admin school scope ──────────────────────────────────────────────────────
// โรงเรียนที่ super admin เลือกทำงานอยู่ (AdminSchoolContext) — แนบเป็น
// ?school_id= ให้ทุก request ของ postgresApi; backend honors it for
// role=admin เท่านั้น (non-admin ถูก ignore ที่ resolver).
let adminSchoolScope: string | null = null;
export function setAdminSchoolScope(schoolId: string | null): void {
  adminSchoolScope = schoolId;
}

// Request interceptor with caching
apiClient.interceptors.request.use(
  (config) => {
    // Phase 2.1: token comes from httpOnly cookie automatically via withCredentials.
    // We still attach a Bearer header if a token was cached in-memory by a refresh
    // so the very next retry can succeed before the cookie is read.
    const token = (config as any).__injectedToken as string | undefined;
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    // Phase 2.2: attach CSRF header for state-changing requests
    if (CSRF_METHODS.has((config.method || "get").toLowerCase())) {
      const csrf = readCsrfCookie();
      if (csrf) config.headers["X-CSRF-Token"] = csrf;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// PostgreSQL request interceptor with connection pooling simulation
postgresApi.interceptors.request.use(
  (config) => {
    const token = (config as any).__injectedToken as string | undefined;
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    // Add connection pooling hint
    config.headers["X-Connection-Pool"] = "true";
    // Phase 2.2: attach CSRF header for state-changing requests
    if (CSRF_METHODS.has((config.method || "get").toLowerCase())) {
      const csrf = readCsrfCookie();
      if (csrf) config.headers["X-CSRF-Token"] = csrf;
    }
    // Admin school scope: propagate the selected school (?school_id=) to all
    // school-bound endpoints. Never overrides an explicitly-passed school_id.
    const params = config.params as Record<string, unknown> | undefined;
    if (adminSchoolScope && (!params || params.constructor === Object) && !params?.school_id) {
      config.params = { ...(params ?? {}), school_id: adminSchoolScope };
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Response interceptor with caching
apiClient.interceptors.response.use(
  (response) => {
    // Cache GET requests if not explicitly disabled
    if (response.config.method === "get" && response.config.headers["X-Cache"] !== "false") {
      const cacheKey = `${response.config.url}:${JSON.stringify(response.config.params)}`;
      cache.set(cacheKey, { data: response.data, timestamp: Date.now() });
    }
    return response;
  },
  async (error) => {
    if (error.response?.status === 401 && !error.config?._retry && !String(error.config?.url ?? "").includes("/auth/refresh")) {
      error.config._retry = true;
      const newToken = await tryRefreshOrLogout();
      (error.config as any).__injectedToken = newToken;
      return apiClient(error.config);
    }
    if (error.response?.status === 429) {
      console.warn("Rate limit exceeded. Please try again later.");
    }
    return Promise.reject(error);
  }
);

// PostgreSQL response interceptor with error handling
postgresApi.interceptors.response.use(
  (response) => {
    // Cache GET requests if not explicitly disabled
    if (response.config.method === "get" && response.config.headers["X-Cache"] !== "false") {
      const cacheKey = `${response.config.url}:${JSON.stringify(response.config.params)}`;
      cache.set(cacheKey, { data: response.data, timestamp: Date.now() });
    }
    return response;
  },
  async (error) => {
    if (error.response?.status === 401 && !error.config?._retry && !String(error.config?.url ?? "").includes("/auth/refresh")) {
      error.config._retry = true;
      const newToken = await tryRefreshOrLogout();
      (error.config as any).__injectedToken = newToken;
      return postgresApi(error.config);
    }
    const postgresError = handlePostgresError(error);
    if (postgresError !== error) {
      return Promise.reject(postgresError);
    }
    return Promise.reject(error);
  }
);

// Cached GET request helper
export const cachedGet = async <T>(url: string, config?: unknown): Promise<T> => {
  const cacheKey = `${url}:${JSON.stringify((config as Record<string, unknown>)?.params || {})}`;
  const cached = cache.get(cacheKey);
  
  if (cached && Date.now() - cached.timestamp < CACHE_TTL) {
    return cached.data as T;
  }
  
  // Deduplicate pending requests
  const existingRequest = pendingRequests.get(cacheKey);
  if (existingRequest) {
    return existingRequest as Promise<T>;
  }
  
  // Store promise that resolves to .data for consistent return type
  const request = postgresApi.get<T>(url, config as Record<string, unknown>).then((response) => {
    cache.set(cacheKey, { data: response.data, timestamp: Date.now() });
    return response.data;
  });
  pendingRequests.set(cacheKey, request);
  
  try {
    return await request;
  } finally {
    pendingRequests.delete(cacheKey);
  }
};

// Helper to clear global api cache
export const clearApiCache = () => {
  cache.clear();
  pendingRequests.clear();
};

// Optimistic update helper
export const optimisticUpdate = async <T>(
  updateFn: () => Promise<T>,
  optimisticData: T,
  rollbackFn: (data: T) => void
): Promise<T> => {
  try {
    return await updateFn();
  } catch (error) {
    rollbackFn(optimisticData);
    throw error;
  }
};

// Query batching helper
export const batchQueries = async <T,>(
  queries: Array<() => Promise<T>>,
  batchSize = 5
): Promise<T[]> => {
  const results: T[] = [];
  
  for (let i = 0; i < queries.length; i += batchSize) {
    const batch = queries.slice(i, i + batchSize);
    const batchResults = await Promise.all(batch.map(q => q()));
    results.push(...batchResults);
  }
  
  return results;
};

// Agent API
export const agentApi = {
  list: () => apiClient.get("/api/v1/agents"),
  activate: (agentId: string) =>
    apiClient.post(`/api/v1/agents/${agentId}/activate`),
  getStatus: (agentId: string) =>
    apiClient.get(`/api/v1/agents/${agentId}/status`),
  configure: (agentId: string, config: Record<string, unknown>) =>
    apiClient.post(`/api/v1/agents/${agentId}/configure`, config),
};

// Debate API
export const debateApi = {
  start: (topic: string, participants: string[], maxRounds = 3) =>
    apiClient.post("/api/v1/debate/start", { topic, participants, max_rounds: maxRounds }),
  getStatus: (debateId: string) =>
    apiClient.get(`/api/v1/debate/${debateId}/status`),
  contribute: (debateId: string, agentId: string, content: string) =>
    apiClient.post(`/api/v1/debate/${debateId}/contribute`, { debate_id: debateId, agent_id: agentId, content }),
  getResults: (debateId: string) =>
    apiClient.get(`/api/v1/debate/${debateId}/results`),
};

// Monitoring API
export const monitoringApi = {
  getMetrics: () => apiClient.get("/api/v1/monitoring/metrics"),
  getRisks: () => apiClient.get("/api/v1/monitoring/risks"),
  getAlerts: () => apiClient.get("/api/v1/monitoring/alerts"),
  acknowledgeAlert: (alertId: string) =>
    apiClient.post("/api/v1/monitoring/acknowledge", { alert_id: alertId }),
};
