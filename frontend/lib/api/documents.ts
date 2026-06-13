import { postgresApi, cachedGet, optimisticUpdate } from "../api";

export interface Document {
  id: string;
  name: string;
  type: string;
  size: number;
  status: "uploaded" | "processing" | "completed" | "error";
  sros: number;
  accuracy: number;
  project_id: string;
  uploaded_by: string;
  uploaded_at: string;
  updated_at: string;
}

export interface UploadDocumentRequest {
  name: string;
  file: File;
  project_id: string;
}

export interface UpdateDocumentRequest {
  name?: string;
  status?: "uploaded" | "processing" | "completed" | "error";
}

export const documentsApi = {
  list: async (projectId?: string, filters?: { status?: string; type?: string }) => {
    return cachedGet("/documents", { params: { project_id: projectId, ...filters } });
  },

  getById: async (id: string): Promise<Document> => {
    return cachedGet(`/documents/${id}`);
  },

  upload: async (document: UploadDocumentRequest): Promise<Document> => {
    const formData = new FormData();
    formData.append("file", document.file);
    formData.append("name", document.name);
    formData.append("project_id", document.project_id);

    const response = await postgresApi.post("/documents/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    return response.data;
  },

  update: async (id: string, document: UpdateDocumentRequest): Promise<Document> => {
    return optimisticUpdate(
      () => postgresApi.patch(`/documents/${id}`, document).then(r => r.data),
      await documentsApi.getById(id),
      (data) => console.log("Rollback:", data)
    );
  },

  delete: async (id: string) => {
    const response = await postgresApi.delete(`/documents/${id}`);
    return response.data;
  },

  getProcessingStatus: async (id: string) => {
    return cachedGet(`/documents/${id}/status`);
  },

  getSROs: async (id: string) => {
    return cachedGet(`/documents/${id}/sros`);
  },

  download: async (id: string) => {
    const response = await postgresApi.get(`/documents/${id}/download`, {
      responseType: "blob",
    });
    return response.data;
  },

  batchDelete: async (ids: string[]) => {
    const response = await postgresApi.post("/documents/batch-delete", { ids });
    return response.data;
  },

  search: async (query: string) => {
    return cachedGet("/documents/search", { params: { q: query } });
  },
};
