// Staff assignment helpers — grouping, multi-classroom normalization, workload.
//
// Two-tier flow (TeacherProfileModal + TeacherAssignmentDrawer): the drawer
// edits rows where one subject may target many classrooms (tag input). Before
// save the rows normalize into either the API contract (SubjectAssignmentIn —
// server expands per classroom) or a flat preview list used by tests/previews.
import {
  StaffGridRow,
  SubjectAssignmentIn,
  WorkloadStatus,
} from "@/types/staff-assignment";

/** Backend default — plugins/kru/staff/service.py: DEFAULT_MAX_WEEKLY_PERIODS */
export const DEFAULT_MAX_WEEKLY_PERIODS = 20;

// ── draft row edited inside TeacherAssignmentDrawer ──────────────────────────
export interface DraftAssignmentRow {
  subject_code: string;
  subject_name: string;
  classrooms: string[]; // multi-select tag input, e.g. ["ป.4/1","ป.4/2"]
  periods_per_week: number;
  is_double_period: boolean;
  secondary_teacher_code: string;      // legacy single — kept for grid round-trip
  secondary_teacher_codes: string[];   // v5 — ครูร่วมหลายคน (tag input)
  lab_classroom_name: string;          // v2 — ห้องปฏิบัติการ
}

export const EMPTY_DRAFT_ROW: DraftAssignmentRow = {
  subject_code: "",
  subject_name: "",
  classrooms: [],
  periods_per_week: 3,
  is_double_period: false,
  secondary_teacher_code: "",
  secondary_teacher_codes: [],
  lab_classroom_name: "",
};

// ── normalization ────────────────────────────────────────────────────────────
/** Drawer rows → API payload (server expands each classroom server-side). */
export function draftToPayload(rows: DraftAssignmentRow[]): SubjectAssignmentIn[] {
  return rows.map((r) => ({
    subject_code: r.subject_code.trim() || null,
    subject_name: r.subject_name.trim(),
    classrooms: r.classrooms.map((c) => c.trim()).filter(Boolean),
    periods_per_week: r.periods_per_week || 1,
    is_double_period: r.is_double_period,
    secondary_teacher_code:
      (r.secondary_teacher_codes?.[0] ?? r.secondary_teacher_code).trim() || null,
    secondary_teacher_codes: (r.secondary_teacher_codes ?? [])
      .map((c) => c.trim())
      .filter(Boolean),
    lab_classroom_name: r.lab_classroom_name?.trim() || null,
  }));
}

/** Flat expansion for previews/tests: one record per (row, classroom). */
export function expandToFlatRows(rows: DraftAssignmentRow[]): Array<{
  subject_code: string | null;
  subject_name: string;
  classroom: string;
  periods: number;
  secondary_teacher_code: string | null;
}> {
  return draftToPayload(rows).flatMap((r) =>
    r.classrooms.map((c) => ({
      subject_code: r.subject_code ?? null,
      subject_name: r.subject_name,
      classroom: c,
      periods: r.periods_per_week,
      secondary_teacher_code: r.secondary_teacher_code ?? null,
    }))
  );
}

/** A drawer row is saveable only with a subject name and ≥1 classroom. */
export function draftRowIsComplete(r: DraftAssignmentRow): boolean {
  return r.subject_name.trim().length > 0 && r.classrooms.some((c) => c.trim());
}

/** A drawer row is "empty" (skippable) when nothing meaningful was typed. */
export function draftRowIsEmpty(r: DraftAssignmentRow): boolean {
  return (
    !r.subject_code.trim() &&
    !r.subject_name.trim() &&
    r.classrooms.every((c) => !c.trim()) &&
    !r.secondary_teacher_code.trim() &&
    (r.secondary_teacher_codes ?? []).every((c) => !c.trim()) &&
    !(r.lab_classroom_name ?? "").trim()
  );
}

// ── workload ─────────────────────────────────────────────────────────────────
/** Live total for the drawer header badge — periods × classrooms per row. */
export function computeDraftTotal(rows: DraftAssignmentRow[]): number {
  return rows.reduce(
    (sum, r) => sum + (r.periods_per_week || 0) * (r.classrooms?.length || 0),
    0
  );
}

export function workloadStatusFor(
  total: number,
  max: number = DEFAULT_MAX_WEEKLY_PERIODS
): WorkloadStatus {
  if (total > max) return "OVERLOAD";
  if (total <= Math.floor(max / 2)) return "UNDERLOAD";
  return "NORMAL";
}

// ── grid row grouping (preview accordion + grouped grid view) ────────────────
export interface GroupedTeacher {
  key: string; // teacher_code, else name key
  teacher_code: string | null;
  teacher_name: string;
  department: string | null;
  program_type: string | null;
  email: string | null;
  homeroom_classrooms: string[]; // deduped, first-seen order
  subjects: StaffGridRow[]; // rows carrying subject data
  total_periods: number;
}

export function teacherGroupKey(r: StaffGridRow): string {
  const code = r.teacher_code?.trim();
  if (code) return code;
  const name = `${r.first_name} ${r.last_name}`.trim();
  return name ? `name:${name}` : "_";
}

export function groupRowsByTeacher(rows: StaffGridRow[]): GroupedTeacher[] {
  const map = new Map<string, GroupedTeacher>();
  for (const r of rows) {
    const key = teacherGroupKey(r);
    let g = map.get(key);
    if (!g) {
      g = {
        key,
        teacher_code: r.teacher_code ?? null,
        teacher_name: `${r.first_name} ${r.last_name}`.trim(),
        department: r.department ?? null,
        program_type: r.program_type ?? null,
        email: r.email ?? null,
        homeroom_classrooms: [],
        subjects: [],
        total_periods: 0,
      };
      map.set(key, g);
    }
    const home = r.homeroom_classroom?.trim();
    if (home && !g.homeroom_classrooms.includes(home)) {
      g.homeroom_classrooms.push(home);
    }
    if (r.subject_code?.trim() || r.subject_name?.trim() || r.classroom_name?.trim()) {
      g.subjects.push(r);
      g.total_periods += r.periods_per_week || 0;
    }
  }
  return [...map.values()].sort((a, b) =>
    a.teacher_name.localeCompare(b.teacher_name, "th")
  );
}
