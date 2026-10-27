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
  /** Multi-slot pins — [{day, period}] (คาบ.xlsx Fixed_Slots format) */
  fixed_slots?: { day: number; period: number }[] | null;
  /** Shared-activity key — expanded blocks lock to identical slots */
  activity_group?: string | null;
  /** คาบแล็บ — periods/week that must land in room_id */
  lab_periods?: number | null;
  is_homeroom: boolean;
  grade_group?: string | null;
  // ── Facility & pedagogy flags (SRO_Timetable/logic.md) ──
  room_id?: string | null;
  is_outdoor_pe: boolean;
  is_heavy_subject: boolean;
  schedule_id?: string | null; // owning timetable (null = legacy term scope)
  is_active: boolean;
  created_at?: string | null;
  updated_at?: string | null;
}

/** ห้อง/ห้องพิเศษ (lab, computer_room…) — capacity-aware facility resource */
export interface Room {
  id: string;
  school_id: string;
  name: string;
  capacity: number;
  facility_type?: string | null;
  is_active: boolean;
  created_at?: string | null;
  updated_at?: string | null;
}

export interface SlotAssignment {
  block_id: string;
  day: number; // 1–5 (จ–ศ)
  period: number; // 1–8
}

/** A block the solver could not fully place (P3 — PARTIAL result) */
export interface MissingBlock {
  block_id: string;
  subject_area: string;
  teacher_id?: string | null;
  teacher_name?: string | null;
  classroom_id?: string | null;
  classroom_name?: string | null;
  periods_missing: number;
}

export interface GenerateResponse {
  status: "OPTIMAL" | "FEASIBLE" | "PARTIAL" | "INFEASIBLE";
  objective: number;
  assignments: SlotAssignment[];
  conflicts: string[];
  preflight: { ok: boolean; errors: string[]; warnings: string[] };
  /** P3 — unplaced blocks when status === "PARTIAL" */
  missing_blocks?: MissingBlock[];
  /** Thai summary — e.g. "จัดได้ 285/294 คาบ — ขาด: ภาษาไทย ป.5/1 2 คาบ" */
  note?: string | null;
}

export interface ValidateMoveResponse {
  allowed: boolean;
  conflicts: string[];
}

/** POC preflight report — deterministic checks before solving (Thai text). */
export interface PreflightOut {
  ok: boolean;
  errors: string[];
  warnings: string[];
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
  room_id?: string | null;
  room_name?: string | null;
  is_outdoor_pe: boolean;
  is_heavy_subject: boolean;
}

// ── Variant days (per-date master overrides — Timetable Studio) ─────────────

export type VariantEntryMode = "pinned" | "solved" | "cut";
export type VariantDayStatus = "draft" | "active";

export interface VariantDay {
  id: string;
  school_id: string;
  academic_year: string;
  semester: string;
  variant_date: string; // ISO YYYY-MM-DD
  day_of_week: number; // 1–5
  label?: string | null;
  reason?: string | null;
  status: VariantDayStatus;
  created_at?: string | null;
}

export interface VariantEntry {
  block_id: string;
  period?: number | null; // null when mode === cut
  mode: VariantEntryMode;
}

/** หนึ่งช่อง (ห้อง × คาบ) ของ variant day */
export interface VariantSlot {
  classroom_id: string;
  classroom_name: string;
  period: number;
  block_id?: string | null;
  subject_area?: string | null;
  teacher_name?: string | null;
  mode?: VariantEntryMode | "master" | null;
  is_double_period: boolean;
  is_homeroom: boolean;
  room_name?: string | null;
  is_outdoor_pe: boolean;
  is_heavy_subject: boolean;
}

export interface VariantDayDetail {
  variant: VariantDay;
  slots: VariantSlot[];
  master_entries: TimetableSlot[];
  conflicts: string[];
  solved: boolean;
}

export interface VariantSolveResponse {
  status: "OPTIMAL" | "FEASIBLE" | "INFEASIBLE";
  objective: number;
  assignments: SlotAssignment[];
  conflicts: string[];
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

/** Period labels for N periods/day — schedules may use 1–12 periods. */
export const periodLabels = (n: number) =>
  Array.from({ length: n }, (_, i) => `คาบ ${i + 1}`);

export const GRADE_GROUP_LABELS: Record<string, string> = {
  primary_low: "ป.ต้น",
  primary_high: "ป.ปลาย",
  lower_secondary: "ม.ต้น",
  upper_secondary: "ม.ปลาย",
};

// ── Public share links (time_table.md §6.2/6.3) ────────────────────────────

export interface ShareLink {
  id: string;
  school_id: string;
  token: string;
  academic_year: string;
  semester: string;
  label?: string | null;
  is_active: boolean;
  created_at?: string | null;
}

// ── Teacher workload (ภาระงานครู — logic.md §3.2) ───────────────────────────

export interface WorkloadRow {
  teacher_id: string;
  teacher_name: string;
  periods_per_week: number;
  max_per_day: number;
  consecutive_max: number;
  gaps: number;
  daily: boolean[][]; // 5 days × 8 periods busy mask
}

export interface WorkloadResponse {
  academic_year: string;
  semester: string;
  published: boolean;
  rows: WorkloadRow[];
}

// ── Public schedule (no-auth viewer) ────────────────────────────────────────

export interface PublicScheduleMeta {
  token: string;
  school_name: string;
  academic_year: string;
  semester: string;
  version: string;
  classrooms: string[];
  teachers: string[];
}

export interface PublicSchedule {
  token: string;
  school_name: string;
  academic_year: string;
  semester: string;
  version: string;
  entries: TimetableSlot[];
}

// ── Timetable schedules (multiple named timetables per term) ────────────────

export type ConstraintMode = "off" | "soft" | "hard";

export interface SchedulePeriod {
  id?: string;
  period_num: number;
  start_time?: string | null;
  end_time?: string | null;
  period_type: "class" | "break" | "lunch" | "assembly";
  label?: string | null;
}

export interface ScheduleClassroom {
  id?: string;
  classroom_id?: string | null;
  name: string;
  grade_level?: number | null;
  is_extra: boolean;
}

export interface TimetableSchedule {
  id: string;
  school_id: string;
  name: string;
  description?: string | null;
  academic_year: string;
  semester: string;
  days_per_week: number;
  periods_per_day: number;
  lunch_periods?: number[] | null;
  assembly_slots?: { day: number; period: number }[] | null;
  pe_hot_periods?: number[] | null;
  max_consecutive_mode: ConstraintMode;
  max_consecutive_limit: number;
  heavy_morning_mode: ConstraintMode;
  // ── POC solver rule packs ──
  optimization_mode?: "fast" | "balanced" | "deep";
  workload_balance_mode?: ConstraintMode;
  subject_day_spacing_mode?: ConstraintMode;
  gap_clustering_mode?: ConstraintMode;
  am_pm_free_mode?: ConstraintMode;
  subject_time_rules?: SubjectTimeRule[] | null;
  teacher_constraints?: Record<string, TeacherConstraints> | null;
  source: "manual" | "clone" | "excel";
  source_schedule_id?: string | null;
  is_active: boolean;
  created_at?: string | null;
  periods: SchedulePeriod[];
  classrooms: ScheduleClassroom[];
}

/** POC subject day/time rule — forbid/allow days + morning/afternoon pref */
export interface SubjectTimeRule {
  subject_area: string;
  allowed_days?: number[] | null;
  forbidden_days?: number[] | null;
  preferred_time?: "morning" | "afternoon" | null;
  mode?: "soft" | "hard";
}

/** POC Teacher_Constraints — per-teacher scheduling rules (per schedule) */
export interface TeacherConstraints {
  unavailable_slots?: { day: number; period: number }[];
  admin_role?: "discipline" | "finance" | "admin" | null;
  min_periods_per_week?: number | null;
  max_periods_per_week?: number | null;
  max_periods_per_day?: number | null;
  no_first_period?: boolean;
  no_last_period?: boolean;
  max_consecutive_teaching?: number | null;
  spread_free_periods?: boolean;
}

/** Per-sheet result inside a workbook import (P1 accounting) */
export interface ScheduleImportSheet {
  sheet: string;
  total_rows: number;
  imported: number;
  merged: number;
  upserted: number;
  skipped: number;
  errors: string[];
}

/** P1 import summary — every input row accounted for (zero silent drops):
 * total_rows == imported + merged + skipped + errors */
export interface ScheduleImportResult {
  total_rows: number;
  parsed: number;
  imported: number;
  merged: number;
  skipped: number;
  upserted_teachers: number;
  upserted_classrooms: number;
  upserted_rooms: number;
  classrooms_created: number;
  rooms_created: number;
  errors: string[];
  sheets?: ScheduleImportSheet[];
}
