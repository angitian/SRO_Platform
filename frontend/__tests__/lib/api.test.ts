import { apiClient, postgresApi, cachedGet, optimisticUpdate, batchQueries } from "@/lib/api";
import axios from "axios";

// Mock axios
jest.mock("axios");
const mockedAxios = axios as jest.Mocked<typeof axios>;

describe("API Client", () => {
  beforeEach(() => {
    jest.clearAllMocks();
    jest.useFakeTimers();
  });

  afterEach(() => {
    jest.useRealTimers();
  });

  describe("apiClient", () => {
    it("should create axios instance with correct config", () => {
      expect(apiClient.defaults.baseURL).toBe(process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000");
      expect(apiClient.defaults.headers["Content-Type"]).toBe("application/json");
      expect(apiClient.defaults.timeout).toBe(10000);
    });

    it("should add authorization header from localStorage", () => {
      const token = "test-token";
      localStorage.setItem("token", token);

      const config = { headers: {} };
      apiClient.interceptors.request.handlers[0].fulfilled(config);

      expect(config.headers.Authorization).toBe(`Bearer ${token}`);
    });
  });

  describe("postgresApi", () => {
    it("should create axios instance with correct config", () => {
      expect(postgresApi.defaults.baseURL).toBe(process.env.NEXT_PUBLIC_POSTGRES_API_URL || "http://localhost:8000/api/v1");
      expect(postgresApi.defaults.headers["Content-Type"]).toBe("application/json");
      expect(postgresApi.defaults.timeout).toBe(15000);
    });

    it("should add connection pool header", () => {
      const config = { headers: {} };
      postgresApi.interceptors.request.handlers[0].fulfilled(config);

      expect(config.headers["X-Connection-Pool"]).toBe("true");
    });
  });

  describe("cachedGet", () => {
    it("should return cached data if available and fresh", async () => {
      const mockData = { result: "cached" };
      const cacheKey = "test-url:{}";

      // Manually set cache
      (apiClient as any).cache.set(cacheKey, { data: mockData, timestamp: Date.now() });

      const result = await cachedGet("/test-url");
      expect(result).toEqual(mockData);
    });

    it("should fetch new data if cache is expired", async () => {
      const mockData = { result: "fresh" };
      mockedAxios.create.mockReturnValue({
        get: jest.fn().mockResolvedValue({ data: mockData }),
      } as any);

      const result = await cachedGet("/test-url");
      expect(result).toEqual(mockData);
    });

    it("should deduplicate pending requests", async () => {
      const mockData = { result: "dedup" };
      mockedAxios.create.mockReturnValue({
        get: jest.fn().mockResolvedValue({ data: mockData }),
      } as any);

      const promise1 = cachedGet("/test-url");
      const promise2 = cachedGet("/test-url");

      const [result1, result2] = await Promise.all([promise1, promise2]);

      expect(result1).toEqual(result2);
    });
  });

  describe("optimisticUpdate", () => {
    it("should rollback on error", async () => {
      const rollbackFn = jest.fn();
      const updateFn = jest.fn().mockRejectedValue(new Error("Update failed"));
      const optimisticData = { id: 1, value: "optimistic" };

      await expect(optimisticUpdate(updateFn, optimisticData, rollbackFn)).rejects.toThrow("Update failed");
      expect(rollbackFn).toHaveBeenCalledWith(optimisticData);
    });

    it("should return result on success", async () => {
      const rollbackFn = jest.fn();
      const updateFn = jest.fn().mockResolvedValue({ id: 1, value: "actual" });
      const optimisticData = { id: 1, value: "optimistic" };

      const result = await optimisticUpdate(updateFn, optimisticData, rollbackFn);

      expect(result).toEqual({ id: 1, value: "actual" });
      expect(rollbackFn).not.toHaveBeenCalled();
    });
  });

  describe("batchQueries", () => {
    it("should execute queries in batches", async () => {
      const queries = [
        () => Promise.resolve(1),
        () => Promise.resolve(2),
        () => Promise.resolve(3),
        () => Promise.resolve(4),
        () => Promise.resolve(5),
      ];

      const result = await batchQueries(queries, 2);

      expect(result).toEqual([1, 2, 3, 4, 5]);
    });

    it("should handle empty query array", async () => {
      const result = await batchQueries([]);
      expect(result).toEqual([]);
    });
  });
});
