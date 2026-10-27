// App Mode & Global Context Types — frontend-only mode model.
//
// SCHOOL  = ผู้ใช้สังกัดโรงเรียน (มี teacher profile + school_id) — เห็นทุกกลุ่มเมนู
// STANDALONE = ครูอิสระ/ผู้ใช้เดี่ยว — ซ่อนเมนูงานบริหารโรงเรียน (frontend-only;
// backend มีแค่ 7 roles — ไม่มี standalone_user — ADR ดู docs/adr)
export type AppMode = "SCHOOL" | "STANDALONE";

// 7 roles จริงจาก backend (app/models/user.py) — ห้ามเพิ่มเอง
export type UserRole =
  | "admin"
  | "school_admin"
  | "academic_head"
  | "mep_head"
  | "director"
  | "teacher"
  | "viewer";

export interface AppContextState {
  currentMode: AppMode;
  schoolId: string | null;
  schoolName: string | null;
  academicYear: string;
  term: string;
  userRole: UserRole | null;
  setMode: (mode: AppMode) => void;
  /** re-read kru_teacher_profile + re-infer โหมด (ถ้า user ยังไม่เลือกเอง) */
  refreshProfile: () => void;
}

export const MODE_LABELS: Record<AppMode, string> = {
  SCHOOL: "โหมดโรงเรียน",
  STANDALONE: "โหมดอิสระ",
};

export const MODE_SHORT_LABELS: Record<AppMode, string> = {
  SCHOOL: "โรงเรียน",
  STANDALONE: "อิสระ",
};

export const ACADEMIC_YEAR_DEFAULT = "2569";
export const TERM_DEFAULT = "1";
