import { postgresApi, cachedGet, optimisticUpdate, batchQueries } from "../api";

export interface Project {
  id: string;
  name: string;
  description: string;
  school: string;
  grade: string;
  subject: string;
  status: "active" | "archived" | "draft";
  documents: number;
  sros: number;
  created_at: string;
  updated_at: string;
}

export interface CreateProjectRequest {
  name: string;
  description: string;
  school: string;
  grade: string;
  subject: string;
  status: "active" | "archived" | "draft";
}

export interface UpdateProjectRequest {
  name?: string;
  description?: string;
  school?: string;
  grade?: string;
  subject?: string;
  status?: "active" | "archived" | "draft";
}

export const projectsApi = {
  list: async (filters?: { status?: string; school?: string; subject?: string }) => {
    return cachedGet("/projects", { params: filters });
  },

  getById: async (id: string): Promise<Project> => {
    return cachedGet(`/projects/${id}`);
  },

  create: async (project: CreateProjectRequest): Promise<Project> => {
    const response = await postgresApi.post("/projects", project);
    return response.data;
  },

  update: async (id: string, project: UpdateProjectRequest): Promise<Project> => {
    return optimisticUpdate(
      () => postgresApi.patch(`/projects/${id}`, project).then(r => r.data),
      await projectsApi.getById(id),
      (data) => console.log("Rollback:", data)
    );
  },

  delete: async (id: string) => {
    const response = await postgresApi.delete(`/projects/${id}`);
    return response.data;
  },

  archive: async (id: string) => {
    const response = await postgresApi.post(`/projects/${id}/archive`);
    return response.data;
  },

  restore: async (id: string) => {
    const response = await postgresApi.post(`/projects/${id}/restore`);
    return response.data;
  },

  getStats: async (id: string) => {
    return cachedGet(`/projects/${id}/stats`);
  },

  batchUpdate: async (updates: Array<{ id: string; data: UpdateProjectRequest }>) => {
    const queries = updates.map(({ id, data }) =>
      () => postgresApi.patch(`/projects/${id}`, data).then(r => r.data)
    );
    return batchQueries(queries);
  },

  search: async (query: string) => {
    return cachedGet("/projects/search", { params: { q: query } });
  },
};
