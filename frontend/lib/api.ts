import axios, { AxiosError } from "axios";
import type { Agent, AgentStatus, DebateSession, SystemMetrics, RiskAnalysis, Alert } from "@/types/api";

declare module "axios" {
  interface InternalAxiosRequestConfig {
    _retry?: boolean;
  }
}

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const POSTGRES_API_BASE_URL = process.env.NEXT_PUBLIC_POSTGRES_API_URL || "http://localhost:8000/api/v1";

// Simple in-memory cache
const cache = new Map<string, { data: unknown; timestamp: number }>();
const CACHE_TTL = 5 * 60 * 1000; // 5 minutes

// Request deduplication
const pendingRequests = new Map<string, Promise<unknown>>();

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
  timeout: 10000,
});

// PostgreSQL-specific API client
export const postgresApi = axios.create({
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
    const rt = localStorage.getItem("sro_refresh_token");
    if (!rt) throw new Error("no_refresh_token");
    const res = await postgresApi.post("/auth/refresh", { refresh_token: rt });
    const newToken: string | undefined = res.data?.access_token;
    if (!newToken) throw new Error("no_access_token");
    localStorage.setItem("sro_access_token", newToken);
    if (res.data?.refresh_token) localStorage.setItem("sro_refresh_token", res.data.refresh_token);
    refreshQueue.forEach((cb) => cb(newToken));
    return newToken;
  } catch {
    refreshQueue.forEach((cb) => cb(""));
    localStorage.removeItem("sro_access_token");
    localStorage.removeItem("sro_refresh_token");
    localStorage.removeItem("sro_user");
    window.location.href = "/login";
    throw new Error("session_expired");
  } finally {
    isRefreshing = false;
    refreshQueue = [];
  }
}

// Request interceptor with caching
apiClient.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem("sro_access_token");
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// PostgreSQL request interceptor with connection pooling simulation
postgresApi.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem("sro_access_token");
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    // Add connection pooling hint
    config.headers["X-Connection-Pool"] = "true";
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
      error.config.headers.Authorization = `Bearer ${newToken}`;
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
      error.config.headers.Authorization = `Bearer ${newToken}`;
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
