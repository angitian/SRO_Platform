// Timetable types — mirror plugins/kru/timetable/schemas.py 1:1 (AGENTS 5)

export interface LessonBlock {
  id: string;
  school_id: string;
  teacher_id: string;
  secondary_teacher_id?: string | null;
  class_teachers?: string[] | null;
  classroom_id: string;
  subject_area: string;
  periods_per_week: number;
  is_double_period: boolean;
  fixed_day?: number | null;
  fixed_period?: number | null;
  is_homeroom: boolean;
  grade_group?: string | null;
  is_active: boolean;
  created_at?: string | null;
  updated_at?: string | null;
}

export interface SlotAssignment {
  block_id: string;
  day: number; // 1–5 (จ–ศ)
  period: number; // 1–8
}

export interface GenerateResponse {
  status: "OPTIMAL" | "FEASIBLE" | "INFEASIBLE";
  objective: number;
  assignments: SlotAssignment[];
  conflicts: string[];
  preflight: { ok: boolean; errors: string[]; warnings: string[] };
}

export interface ValidateMoveResponse {
  allowed: boolean;
  conflicts: string[];
}

export interface PublishResponse {
  published: boolean;
  entries_count: number;
  auto_assign: {
    added: number;
    updated: number;
    primary_by_classroom: Record<string, string>;
    classroom_count: number;
  };
  publish_log_id: string;
}

export interface TimetableSlot {
  entry_id: string;
  day: number;
  period: number;
  block_id: string;
  classroom_id: string;
  classroom_name: string;
  teacher_id: string;
  teacher_name: string;
  secondary_teacher_id?: string | null;
  secondary_teacher_name?: string | null;
  subject_area: string;
  is_double_period: boolean;
  is_homeroom: boolean;
  grade_group?: string | null;
}

export interface SubstituteCandidate {
  teacher_id: string;
  teacher_name: string;
  subject_areas: string[];
  free: boolean;
  ledger_hours: number;
}

export interface LedgerRow {
  teacher_id: string;
  teacher_name: string;
  approved_hours: number;
}

export const DAY_LABELS = ["จันทร์", "อังคาร", "พุธ", "พฤหัส", "ศุกร์"];
export const PERIOD_LABELS = Array.from({ length: 8 }, (_, i) => `คาบ ${i + 1}`);

export const GRADE_GROUP_LABELS: Record<string, string> = {
  primary_low: "ป.ต้น",
  primary_high: "ป.ปลาย",
  lower_secondary: "ม.ต้น",
  upper_secondary: "ม.ปลาย",
};
