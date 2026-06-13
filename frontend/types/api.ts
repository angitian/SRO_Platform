export interface Agent {
  agent_id: string;
  name: string;
  type: string;
  status: "idle" | "active" | "busy" | "error" | "stopped";
  capabilities: string[];
}

export interface AgentStatus {
  agent_id: string;
  status: string;
  active_tasks: number;
  total_tasks_completed: number;
  last_activity: string | null;
}

export interface DebateSession {
  debate_id: string;
  topic: string;
  status: string;
  current_round: number;
  total_rounds: number;
  participants: string[];
  started_at: string;
}

export interface Contribution {
  agent_id: string;
  content: string;
  timestamp: number;
}

export interface SystemMetrics {
  total_requests: number;
  active_agents: number;
  queue_size: number;
  error_rate: number;
  avg_response_time: number;
  cpu_usage: number;
  memory_usage: number;
}

export interface RiskAnalysis {
  overall_risk: string;
  risk_score: number;
  factors: Record<string, number>;
  recommendations: string[];
}

export interface Alert {
  alert_id: string;
  type: "warning" | "error" | "info";
  message: string;
  priority: string;
  timestamp: string;
  acknowledged: boolean;
}
