/**
 * Subject Catalog (ทะเบียนวิชาเรียน — หน้า "จัดการวิชาเรียน").
 *
 * One row = one course-offering identity in the school's master list. Same
 * name across grades stays separate rows because each carries its own สพฐ.
 * code (คณิตศาสตร์ ค11101 ป.1 ≠ ค12101 ป.2).
 */
export interface SubjectTeacher {
  id: string;
  teacher_code: string | null;
  first_name: string;
  last_name: string | null;
}

export interface SchoolSubject {
  id: string;
  name: string;
  subject_code: string | null;
  subject_area: string | null;
  /** ป.1=1 … ม.6=12; อ.1-3 = 13-15 (avoids colliding with ป.1-3). */
  grade_levels: number[];
  /** แท็กโครงการพิเศษ — ใช้กรอง/จัดกลุ่มตามโครงการใน staff studio */
  tags: string[];
  auto_created: boolean;
  is_active: boolean;
  /** Academic contexts (การ์ดวิชา) linked to this catalog row. */
  card_count: number;
  /** ครูประจำวิชา pool. */
  teachers: SubjectTeacher[];
}

export interface SubjectListResponse {
  subjects: SchoolSubject[];
}

export interface SubjectDetailResponse {
  subject: SchoolSubject;
}

export interface SubjectFormValues {
  name: string;
  subject_code: string;
  subject_area: string;
  grade_levels: number[];
  teacher_ids: string[];
}

/** Thai grade label for a stored level int (ป.1=1 … ม.6=12, อ.1-3=13-15). */
export function gradeLevelLabel(level: number): string {
  if (level >= 1 && level <= 6) return `ป.${level}`;
  if (level >= 7 && level <= 12) return `ม.${level - 6}`;
  if (level >= 13 && level <= 15) return `อ.${level - 12}`;
  return String(level);
}

/** Checkbox-grid mapping for SubjectModal — อ.1-3 / ป.1-6 / ม.1-6. */
export const GRADE_LEVEL_OPTIONS: Array<{ label: string; level: number }> = [
  { label: "อ.1", level: 13 },
  { label: "อ.2", level: 14 },
  { label: "อ.3", level: 15 },
  { label: "ป.1", level: 1 },
  { label: "ป.2", level: 2 },
  { label: "ป.3", level: 3 },
  { label: "ป.4", level: 4 },
  { label: "ป.5", level: 5 },
  { label: "ป.6", level: 6 },
  { label: "ม.1", level: 7 },
  { label: "ม.2", level: 8 },
  { label: "ม.3", level: 9 },
  { label: "ม.4", level: 10 },
  { label: "ม.5", level: 11 },
  { label: "ม.6", level: 12 },
];

/** OBEC 8 กลุ่มสาระการเรียนรู้ (canonical Thai — matches backend aliases). */
export const SUBJECT_AREAS_TH = [
  "ภาษาไทย",
  "คณิตศาสตร์",
  "วิทยาศาสตร์และเทคโนโลยี",
  "สังคมศึกษา ศาสนา และวัฒนธรรม",
  "สุขศึกษาและพลศึกษา",
  "ศิลปะ",
  "การงานอาชีพ",
  "ภาษาต่างประเทศ",
] as const;
