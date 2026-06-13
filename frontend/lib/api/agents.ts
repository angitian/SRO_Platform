import { postgresApi, cachedGet, optimisticUpdate } from "../api";

export interface Agent {
  id: string;
  name: string;
  role: string;
  status: "running" | "stopped" | "paused" | "error";
  config: Record<string, any>;
  uptime: number;
  tasks_completed: number;
  performance: number;
  created_at: string;
  updated_at: string;
}

export interface CreateAgentRequest {
  name: string;
  role: string;
  config: Record<string, any>;
}

export interface UpdateAgentRequest {
  name?: string;
  role?: string;
  status?: "running" | "stopped" | "paused" | "error";
  config?: Record<string, any>;
}

export const agentsApi = {
  list: async (filters?: { status?: string; role?: string }) => {
    return cachedGet("/agents", { params: filters });
  },

  getById: async (id: string): Promise<Agent> => {
    return cachedGet(`/agents/${id}`);
  },

  create: async (agent: CreateAgentRequest): Promise<Agent> => {
    const response = await postgresApi.post("/agents", agent);
    return response.data;
  },

  update: async (id: string, agent: UpdateAgentRequest): Promise<Agent> => {
    return optimisticUpdate(
      () => postgresApi.patch(`/agents/${id}`, agent).then(r => r.data),
      await agentsApi.getById(id),
      (data) => console.log("Rollback:", data)
    );
  },

  delete: async (id: string) => {
    const response = await postgresApi.delete(`/agents/${id}`);
    return response.data;
  },

  start: async (id: string) => {
    const response = await postgresApi.post(`/agents/${id}/start`);
    return response.data;
  },

  stop: async (id: string) => {
    const response = await postgresApi.post(`/agents/${id}/stop`);
    return response.data;
  },

  pause: async (id: string) => {
    const response = await postgresApi.post(`/agents/${id}/pause`);
    return response.data;
  },

  getPerformance: async (id: string) => {
    return cachedGet(`/agents/${id}/performance`);
  },

  getLogs: async (id: string) => {
    return cachedGet(`/agents/${id}/logs`);
  },

  configure: async (id: string, config: Record<string, any>) => {
    const response = await postgresApi.post(`/agents/${id}/configure`, config);
    return response.data;
  },

  getCollaborationMetrics: async () => {
    return cachedGet("/agents/collaboration");
  },

  search: async (query: string) => {
    return cachedGet("/agents/search", { params: { q: query } });
  },
};
