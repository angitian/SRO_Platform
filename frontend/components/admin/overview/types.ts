// Shared types for the /admin overview page and its sub-components.
// Schema mirrors the backend snake_case responses (AGENTS.md §5 — contract
// alignment). Keep in sync with backend/app/api/v1/admin/control.py.

export interface AdminOverviewKpi {
  total_users: number;
  active_users: number;
  total_schools: number;
  total_classrooms: number;
  llm_requests: number;
  llm_cost_thb: number;
  llm_total_tokens: number;
  files_uploaded: number;
  queue_pending: number;
  queue_failed: number;
}

export interface AdminOverviewAttention {
  inactive_users_90d: number;
  failed_files: number;
  failed_llm_calls: number;
  failed_logins: number;
}

export interface AdminOverviewResponse {
  days: number;
  kpi: AdminOverviewKpi;
  attention: AdminOverviewAttention;
}

export interface UsageTimeSeriesPoint {
  date: string;
  requests: number;
  tokens_in: number;
  tokens_out: number;
  total_tokens: number;
  cost_thb: number;
  success: number;
  failed: number;
}

export interface UsageTimeSeriesResponse {
  days: number;
  series: UsageTimeSeriesPoint[];
}

export interface FileActivitySummaryByDate {
  date: string;
  action: string;
  count: number;
}

export interface FileActivitySummaryByAction {
  action: string;
  count: number;
}

export interface FileActivitySummaryResponse {
  days: number;
  by_date: FileActivitySummaryByDate[];
  by_action: FileActivitySummaryByAction[];
}

export interface AuthAuditSummaryByDate {
  date: string;
  success_count: number;
  failed_count: number;
}

export interface AuthAuditSummaryByEvent {
  event: string;
  success: number;
  failed: number;
  total: number;
}

export interface AuthAuditSummaryResponse {
  days: number;
  by_date: AuthAuditSummaryByDate[];
  by_event: AuthAuditSummaryByEvent[];
}
