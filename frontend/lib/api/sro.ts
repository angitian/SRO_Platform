import { postgresApi, cachedGet, batchQueries } from "../api";

export interface SROTriple {
  id: string;
  document_id: string;
  subject: string;
  relation: string;
  object: string;
  confidence: number;
  source_page?: string;
  created_at: string;
}

export interface CreateSRORequest {
  document_id: string;
  subject: string;
  relation: string;
  object: string;
  confidence: number;
  source_page?: string;
}

export interface UpdateSRORequest {
  subject?: string;
  relation?: string;
  object?: string;
  confidence?: number;
}

export const sroApi = {
  list: async (documentId?: string, filters?: { confidence_min?: number; relation?: string }) => {
    return cachedGet("/sros", { params: { document_id: documentId, ...filters } });
  },

  getById: async (id: string): Promise<SROTriple> => {
    return cachedGet(`/sros/${id}`);
  },

  create: async (sro: CreateSRORequest): Promise<SROTriple> => {
    const response = await postgresApi.post("/sros", sro);
    return response.data;
  },

  update: async (id: string, sro: UpdateSRORequest): Promise<SROTriple> => {
    const response = await postgresApi.patch(`/sros/${id}`, sro);
    return response.data;
  },

  delete: async (id: string) => {
    const response = await postgresApi.delete(`/sros/${id}`);
    return response.data;
  },

  getByDocument: async (documentId: string): Promise<SROTriple[]> => {
    return cachedGet(`/sros/document/${documentId}`);
  },

  validate: async (sro: CreateSRORequest) => {
    const response = await postgresApi.post("/sros/validate", sro);
    return response.data;
  },

  batchCreate: async (sros: CreateSRORequest[]): Promise<SROTriple[]> => {
    const queries = sros.map((sro) =>
      () => postgresApi.post("/sros", sro).then(r => r.data)
    );
    return batchQueries(queries);
  },

  search: async (query: string, filters?: { subject?: string; relation?: string; object?: string }) => {
    return cachedGet("/sros/search", { params: { q: query, ...filters } });
  },

  getRelations: async () => {
    return cachedGet("/sros/relations");
  },

  getEntities: async () => {
    return cachedGet("/sros/entities");
  },

  export: async (documentId: string, format: "json" | "csv") => {
    const response = await postgresApi.get(`/sros/export/${documentId}`, {
      params: { format },
      responseType: "blob",
    });
    return response.data;
  },
};
