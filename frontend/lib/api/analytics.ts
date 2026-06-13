import { postgresApi, cachedGet } from "../api";

export interface AnalyticsMetrics {
  total_sros: number;
  avg_confidence: number;
  total_documents: number;
  total_agents: number;
  avg_debate_time: number;
  consensus_rate: number;
  error_rate: number;
}

export interface TimeSeriesData {
  timestamp: string;
  value: number;
}

export interface TrendAnalysis {
  metric: string;
  current: number;
  previous: number;
  change: number;
  trend: "up" | "down" | "stable";
  prediction: number;
}

export const analyticsApi = {
  getMetrics: async (): Promise<AnalyticsMetrics> => {
    return cachedGet("/analytics/metrics");
  },

  getTimeSeries: async (
    metric: string,
    startDate: string,
    endDate: string
  ): Promise<TimeSeriesData[]> => {
    return cachedGet("/analytics/timeseries", {
      params: { metric, start_date: startDate, end_date: endDate },
    });
  },

  getTrends: async (): Promise<TrendAnalysis[]> => {
    return cachedGet("/analytics/trends");
  },

  getPerformance: async (agentId?: string) => {
    return cachedGet("/analytics/performance", { params: { agent_id: agentId } });
  },

  getEfficiency: async () => {
    return cachedGet("/analytics/efficiency");
  },

  getCollaboration: async () => {
    return cachedGet("/analytics/collaboration");
  },

  getAnomalies: async () => {
    return cachedGet("/analytics/anomalies");
  },

  getPredictions: async (metric: string, horizon: number) => {
    return cachedGet("/analytics/predictions", {
      params: { metric, horizon },
    });
  },

  exportReport: async (startDate: string, endDate: string, format: "pdf" | "csv") => {
    const response = await postgresApi.get("/analytics/export", {
      params: { start_date: startDate, end_date: endDate, format },
      responseType: "blob",
    });
    return response.data;
  },

  getBenchmark: async (metric: string) => {
    return cachedGet("/analytics/benchmark", { params: { metric } });
  },
};
