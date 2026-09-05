// Shared types for the /admin/usage page and its tab components.
// Schema mirrors the backend snake_case responses (AGENTS.md §5 — contract
// alignment). Keep in sync with backend/app/api/v1/admin/control.py and
// backend/app/api/v1/kru/academic_context.py.

export interface LLMUsageSummary {
  total_requests: number;
  total_prompt_tokens: number;
  total_output_tokens: number;
  total_tokens: number;
  total_cost_usd: number;
  total_cost_thb: number;
  by_task_type: Record<
    string,
    { requests: number; tokens: number; cost_usd: number; cost_thb: number }
  >;
  by_provider: Record<
    string,
    { requests: number; tokens: number; cost_usd: number; cost_thb: number }
  >;
  recent_requests: Array<{
    id: string;
    task_type: string;
    provider: string;
    model: string;
    total_tokens: number;
    estimated_cost_usd: number;
    estimated_cost_thb: number;
    created_at: string;
  }>;
}

export interface ConsentLog {
  id: string;
  teacher_id: string;
  document_title: string;
  consent_type: string;
  granted: boolean;
  created_at: string;
}

export interface KeyMigrationLog {
  id: string;
  school_id: string;
  migration_type: string | null;
  from_key_type: string | null;
  to_key_type: string | null;
  students_migrated: number | null;
  migrated_by: string | null;
  reason: string | null;
  created_at: string | null;
}

export interface PerUserUsage {
  user_id: string;
  email: string;
  username: string;
  full_name: string;
  role: string;
  is_active: boolean;
  school: string;
  classrooms: number;
  uploads: number;
  tokens_in: number;
  tokens_out: number;
  total_tokens: number;
  cost_thb: number;
  llm_calls: number;
  last_login: string | null;
}

export interface PerUserResponse {
  items: PerUserUsage[];
  total: number;
  page: number;
  size: number;
}

export interface PerSchoolUsage {
  school_id: string;
  school_name: string;
  // Additive (Tab 2 school overview table). Both default to "" / 0 when
  // absent so the type stays backward-compatible with older responses.
  school_code?: string;
  total_files?: number;
  teacher_count: number;
  tokens_in: number;
  tokens_out: number;
  total_tokens: number;
  cost_thb: number;
  llm_calls: number;
}

/**
 * Aggregate row for users with no Teacher profile or whose Teacher row
 * points at the UNASSIGNED school. Rendered as the bottom
 * "ยังไม่ระบุโรงเรียน/อิสระ" row in the Tab 2 school overview table.
 * ``school_id`` is the sentinel string "unassigned" (not a UUID) so the
 * frontend can distinguish it from real schools when drilling down.
 */
export interface UnassignedUsage {
  school_id: "unassigned";
  school_name: string;
  school_code: string;
  teacher_count: number;
  total_files: number;
  tokens_in: number;
  tokens_out: number;
  total_tokens: number;
  cost_thb: number;
  llm_calls: number;
}

/**
 * Response from GET /admin/usage/per-school — items plus the optional
 * unassigned aggregate block (null when there are no unassigned users
 * or when a school_admin is scoped to a non-UNASSIGNED school).
 */
export interface PerSchoolResponse {
  items: PerSchoolUsage[];
  total: number;
  unassigned?: UnassignedUsage | null;
}

// ── User Usage Inspector Drawer (GET /admin/usage/users/{id}/breakdown) ──────

export interface UserUsageUserInfo {
  id: string;
  full_name: string;
  email: string;
  school_name: string;
  last_login: string | null;
}

export interface UserUsageSummary {
  total_cost_thb: number;
  total_tokens: number;
  total_files: number;
  avg_cost_per_file: number;
}

export interface CategoryBreakdownEntry {
  key: "exams" | "scores" | "lesson_plans" | "analysis";
  category_name: string;
  file_count: number;
  total_tokens: number;
  cost_thb: number;
  llm_calls: number;
}

export interface RecentActivityEntry {
  type: "llm" | "file";
  created_at: string | null;
  label: string;
  tokens: number;
  cost_thb: number;
  status: "success" | "failed";
}

export interface UserUsageBreakdown {
  user_info: UserUsageUserInfo;
  summary: UserUsageSummary;
  category_breakdown: CategoryBreakdownEntry[];
  recent_activities: RecentActivityEntry[];
}

export interface AuthAuditEntry {
  id: string;
  user_id: string | null;
  event: string;
  success: boolean;
  ip_address: string | null;
  user_agent: string | null;
  details: Record<string, unknown>;
  created_at: string | null;
}

export interface AuthAuditResponse {
  items: AuthAuditEntry[];
  total: number;
  page: number;
  size: number;
}

export interface FileActivityEntry {
  id: string;
  user_id: string | null;
  classroom_id: string | null;
  action: string;
  filename: string | null;
  row_count: number | null;
  file_size: number | null;
  ip_address: string | null;
  details: Record<string, unknown>;
  error: string | null;
  created_at: string | null;
}

export interface FileActivityResponse {
  items: FileActivityEntry[];
  total: number;
  page: number;
  size: number;
}

export type UsageTabKey = "llm" | "schools" | "teachers" | "files" | "security";
