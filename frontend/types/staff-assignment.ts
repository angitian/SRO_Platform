// Staff Directory & Term Assignment types — mirror plugins/kru/staff/schemas.py 1:1 (AGENTS 5)

// ── grid ingestion (Excel upload / clipboard paste share one shape) ─────────
export interface StaffGridRow {
  teacher_code?: string | null;          // รหัสครู
  first_name: string;                    // ชื่อ
  last_name: string;                     // นามสกุล
  department?: string | null;            // กลุ่มสาระ
  program_type?: string | null;          // regular | mep | ep (แผนการเรียน)
  homeroom_classroom?: string | null;    // ห้องประจำชั้น (classroom name)
  subject_code?: string | null;          // รหัสวิชา
  subject_name?: string | null;          // ชื่อวิชา
  classroom_name?: string | null;        // ห้องที่สอน (classroom name)
  periods_per_week: number;              // คาบ/สัปดาห์
  is_double_period?: boolean;            // คาบคู่ (optional)
  secondary_teacher_code?: string | null; // ครูร่วมสอน
  secondary_teacher_name?: string | null; // ครูร่วมสอน (ชื่อ — display ใน grid editor)
  email?: string | null;                 // คอลัมน์ 11 — auto-link User (ADR-0020 v2)
  lab_classroom_name?: string | null;    // คอลัมน์ 12 — ห้องปฏิบัติการ (v2)
}

export interface StaffRowError {
  row: number;      // 1-based grid row
  message: string;
}

export interface BatchSaveRequest {
  academic_year: string;
  term: string;
  rows: StaffGridRow[];
}

export interface BatchSaveResponse {
  saved_teachers: number;
  saved_assignments: number;
  errors: StaffRowError[];
}

// ── read views ───────────────────────────────────────────────────────────────
export interface HomeroomAssignment {
  id: string;
  classroom_id: string;
  classroom_name?: string | null;
  is_primary: boolean;
}

export interface SubjectAssignment {
  id: string;
  subject_code: string;
  subject_name: string;
  classroom_id: string;
  classroom_name?: string | null;
  periods_per_week: number;
  is_double_period: boolean;
  secondary_teacher_id?: string | null;
  secondary_teacher_name?: string | null;
  // v5 — multi co-teacher (secondary_teacher_id/name = คนแรก legacy)
  secondary_teacher_ids?: string[];
  secondary_teacher_names?: (string | null)[];
  // v2 — ห้องปฏิบัติการ
  lab_classroom_id?: string | null;
  lab_classroom_name?: string | null;
}

export type WorkloadStatus = "NORMAL" | "OVERLOAD" | "UNDERLOAD";

export interface TermAssignment {
  id: string;
  teacher_id: string;
  teacher_code?: string | null;
  teacher_name: string;
  teacher_email?: string | null;
  department?: string | null;
  program_type?: string | null;
  max_weekly_periods: number;
  homeroom_assignments: HomeroomAssignment[];
  subject_assignments: SubjectAssignment[];
  total_periods_assigned: number;
  workload_status: WorkloadStatus;
}

export interface StaffAssignmentListResponse {
  items: TermAssignment[];
  total: number;
  revision_no?: number | null;   // ADR-0020 v4 — version ที่กำลังดู
}

export interface TermSnapshot {
  academic_year: string;
  term: string;
  revision_no: number;
  label: string;                 // "เทอม 1" / "เทอม 1-1"
  teacher_count: number;
  created_at?: string | null;    // audit — วันที่สร้าง/แก้
  created_by_name?: string | null; // audit — คนสร้าง/แก้
  note?: string | null;
}

export interface StaffTermsResponse {
  items: TermSnapshot[];
  total: number;
}

export interface TeacherRosterItem {
  id: string;
  teacher_code?: string | null;
  employee_id?: string | null;
  title?: string | null;
  first_name: string;
  last_name: string;
  full_name: string;
  email?: string | null;
  department?: string | null;
  program_type?: string | null;
  academic_rank?: string | null;    // ตำแหน่ง/วิทยฐานะ
  academic_roles?: string[];        // บทบาทพิเศษ
  status?: string | null;           // active | on_leave | seconded
  homeroom_classrooms?: string[];   // ห้องประจำชั้นของเทอมที่ query
  is_active: boolean;
}

export interface TeacherRosterListResponse {
  items: TeacherRosterItem[];
  total: number;
}

// ── clone term ───────────────────────────────────────────────────────────────
export interface CloneTermRequest {
  source_year: string;
  source_term: string;
  target_year: string;
  target_term: string;
}

export interface CloneTermResponse {
  cloned_teachers: number;
  cloned_assignments: number;
  target_exists: number;
  skipped_inactive: number;
  skipped_teachers: string[];
}

// ── single teacher CRUD (TeacherFormModal) ───────────────────────────────────
export interface SingleSaveTeacher {
  teacher_code?: string | null;
  employee_id?: string | null;
  first_name: string;
  last_name: string;
  email?: string | null;
  department?: string | null;
  program_type?: string | null;
  academic_rank?: string | null;
  title?: string | null;
  academic_roles?: string[];
  status?: string | null;
}

export interface SingleSubjectIn {
  subject_code: string;
  subject_name: string;
  classroom_name: string;
  periods_per_week: number;
  is_double_period?: boolean;
  secondary_teacher_code?: string | null;
  secondary_teacher_codes?: string[];      // v5 — ครูร่วมหลายคน
  lab_classroom_name?: string | null;      // v2 — ห้องปฏิบัติการ
}

export interface SingleSaveRequest {
  academic_year: string;
  term: string;
  teacher: SingleSaveTeacher;
  homeroom_classroom?: string | null;
  subjects: SingleSubjectIn[];
}

export interface SingleSaveResponse {
  teacher_id: string;
  term_assignment_id?: string | null;
  saved_subjects: number;
}

// ── two-tier entry flow (TeacherProfileModal + TeacherAssignmentDrawer) ─────
export interface ProfileSaveRequest {
  academic_year: string;
  term: string;
  teacher: SingleSaveTeacher;
  homeroom_classrooms: string[];   // multi-classroom tag input
}

export interface ProfileSaveResponse {
  teacher_id: string;
  term_assignment_id?: string | null;
  homeroom_saved: number;
  revision_no?: number | null;
}

/** Drawer row — one subject may target MULTIPLE classrooms in one row. */
export interface SubjectAssignmentIn {
  subject_code?: string | null;
  subject_name: string;
  classrooms: string[];            // ≥1 classroom names (tag input)
  periods_per_week: number;
  is_double_period?: boolean;
  secondary_teacher_code?: string | null;
  secondary_teacher_codes?: string[];      // v5 — multi co-teacher (first = secondary_teacher_code)
  lab_classroom_name?: string | null;      // v2 — ห้องปฏิบัติการ
}

export interface AssignmentSaveRequest {
  academic_year: string;
  term: string;
  homeroom_classrooms?: string[] | null;  // undefined/null = keep prior
  subjects: SubjectAssignmentIn[];
}

export interface AssignmentSaveResponse {
  teacher_id: string;
  term_assignment_id: string;
  saved_subjects: number;
  total_periods: number;
  revision_no?: number | null;
}

// ── merge duplicate teachers (ADR-0020 v3) ───────────────────────────────────
export interface MergeTeachersRequest {
  target_teacher_id: string;
  source_teacher_ids: string[];
}

export interface MergeTeachersResponse {
  moved_snapshots: number;
  merged_children: number;
  skipped_children: number;
  moved_classrooms: number;
  moved_user: boolean;
  deleted_sources: number;
}

// ── teacher duty roster (ตารางครูเวร — contract v6) ─────────────────────────
export interface DutyIn {
  id?: string | null;                  // update when set
  teacher_code?: string | null;        // preferred identifier
  teacher_name?: string | null;        // fallback identifier
  location?: string | null;            // สถานที่ (auto-create)
  time_slot?: string | null;           // เช้า/กลางวัน/เย็น
  duty_date?: string | null;           // ชื่อวัน หรือ YYYY-MM-DD
  day?: number | null;                 // 1-7 derived
  notes?: string | null;
}

export interface TeacherDuty {
  id: string;
  teacher_id: string;
  teacher_code?: string | null;
  teacher_name?: string | null;
  location_id?: string | null;
  location?: string | null;
  time_slot?: string | null;
  duty_date?: string | null;
  day?: number | null;
  notes?: string | null;
  is_active: boolean;
}

export interface DutyListResponse {
  items: TeacherDuty[];
  total: number;
}

export interface BulkDutyRequest {
  academic_year: string;
  term: string;
  items: DutyIn[];
}

export interface BulkDutyResponse {
  created: number;
  skipped: number;
  errors: StaffRowError[];
  warnings: StaffRowError[];
}

// ── UI helpers ───────────────────────────────────────────────────────────────
export const WORKLOAD_LABELS: Record<WorkloadStatus, string> = {
  NORMAL: "ปกติ",
  OVERLOAD: "เกินภาระ",
  UNDERLOAD: "ว่าง",
};

// 10-column grid header order used by the Excel template + TSV paste parser
// (รหัสครู column removed from UI — ระบบจับคู่ด้วยชื่อและออกรหัส T### ให้เอง;
// paste ที่มีคอลัมน์รหัสครูยัง parse ได้อยู่)
export const STAFF_GRID_HEADERS = [
  "ชื่อ-นามสกุล",
  "กลุ่มสาระ",
  "แผนการเรียน",
  "ห้องประจำชั้น",
  "รหัสวิชา",
  "ชื่อวิชา",
  "ห้องที่สอน",
  "คาบ/สัปดาห์",
  "ครูร่วมสอน",
  "อีเมล",
] as const;

export const DEFAULT_MAX_WEEKLY_PERIODS = 22;

// ── ทะเบียนห้องเรียน (rooms registry → classrooms shared table) ───────────────
export interface StaffRoom {
  id: string;
  name: string;
  room_type?: "homeroom" | "lab" | "special" | null;
  grade_level?: number | null;
  building?: string | null;
  floor?: string | null;
  tags?: string[] | null;
  teacher_id?: string | null;
  teacher_name?: string | null;
  teacher_code?: string | null;
  class_size?: number | null;
  academic_year?: string | null;
  semester?: string | null;
  is_active?: boolean;
  used_grades?: number[];  // ระดับชั้นที่ห้องนี้ถูกใช้สอนจริง (badge หลายชั้น lab/พิเศษ)
  usages?: RoomUsage[];    // ย่อ-ขยาย: ห้องถูกใช้กับชั้น/วิชา/ครูไหนบ้าง
}

export interface RoomUsage {
  grade_level?: number | null;
  subject_name?: string | null;
  teacher_name?: string | null;
  teacher_code?: string | null;
  periods_per_week?: number;
}

export interface StaffRoomIn {
  id?: string | null;
  name: string;
  room_type?: string | null;
  grade_level?: number | null;
  building?: string | null;
  floor?: string | null;
  tags?: string[] | null;
  teacher_code?: string | null;
  teacher_name?: string | null;    // fallback identifier (exact full name)
  class_size?: number | null;
  is_active?: boolean;
}

// ── กิจกรรมพิเศษ & คาบล็อก (school_activities — GradeGroup convention) ─────────
export interface SchoolActivity {
  id: string;
  name: string;
  band?: string | null;
  teacher_names?: string[] | null;
  teacher_codes?: (string | null)[] | null;
  day?: number | null;
  periods?: number[] | null;
  tags?: string[] | null;
  teacher_id?: string | null;
  teacher_name?: string | null;
  teacher_code?: string | null;
  academic_year?: string | null;
  term?: string | null;
  is_active?: boolean;
}

export interface SchoolActivityIn {
  id?: string | null;
  name: string;
  band?: string | null;
  day?: number | null;
  periods?: number[] | null;
  tags?: string[] | null;
  teacher_id?: string | null;
  teacher_code?: string | null;
  teacher_name?: string | null;
  is_active?: boolean;
}
