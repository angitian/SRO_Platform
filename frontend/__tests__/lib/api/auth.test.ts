import { authApi } from "@/lib/api/auth";
import axios from "axios";

jest.mock("axios");

describe("authApi", () => {
  beforeEach(() => {
    jest.clearAllMocks();
    (axios.create as jest.Mock).mockReturnValue({
      post: jest.fn(),
      get: jest.fn(),
      interceptors: {
        request: { use: jest.fn() },
        response: { use: jest.fn() },
      },
    });
  });

  describe("login", () => {
    it("should login successfully", async () => {
      const mockResponse = {
        data: {
          user: { id: "1", email: "test@example.com", name: "Test User" },
          token: "mock-token",
        },
      };

      const mockAxios = axios.create();
      (mockAxios.post as jest.Mock).mockResolvedValue(mockResponse);

      const result = await authApi.login({ email: "test@example.com", password: "password" });

      expect(result).toEqual(mockResponse.data);
      expect(mockAxios.post).toHaveBeenCalledWith("/auth/login", {
        email: "test@example.com",
        password: "password",
      });
    });

    it("should handle login error", async () => {
      const mockError = new Error("Invalid credentials");
      const mockAxios = axios.create();
      (mockAxios.post as jest.Mock).mockRejectedValue(mockError);

      await expect(
        authApi.login({ email: "test@example.com", password: "wrong" })
      ).rejects.toThrow("Invalid credentials");
    });
  });

  describe("logout", () => {
    it("should logout successfully", async () => {
      const mockAxios = axios.create();
      (mockAxios.post as jest.Mock).mockResolvedValue({ data: { success: true } });

      const result = await authApi.logout();

      expect(result).toEqual({ success: true });
      expect(mockAxios.post).toHaveBeenCalledWith("/auth/logout");
    });
  });

  describe("getCurrentUser", () => {
    it("should get current user", async () => {
      const mockUser = { id: "1", email: "test@example.com", name: "Test User" };
      const mockAxios = axios.create();
      (mockAxios.get as jest.Mock).mockResolvedValue({ data: mockUser });

      const result = await authApi.getCurrentUser();

      expect(result).toEqual(mockUser);
      expect(mockAxios.get).toHaveBeenCalledWith("/auth/me");
    });
  });
});
