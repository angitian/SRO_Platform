// Staff grid helpers — clipboard TSV + Excel AOA parsing (header-aware),
// row validation, workload rollups, วิชา→สาระ auto-map. Pure functions so
// they are unit-testable (AGENTS 13).
import {
  DEFAULT_MAX_WEEKLY_PERIODS,
  STAFF_GRID_HEADERS,
  StaffGridRow,
} from "@/types/staff-assignment";

// Order matters: longer titles first so "นางสาว" isn't eaten by "นาง".
const TITLE_RE = /^(นางสาว|นาย|นาง|ด\.ช\.|ด\.ญ\.|เด็กชาย|เด็กหญิง)\s*/;

/** แยก "ชื่อ-นามสกุล" → first_name / last_name (ตัดคำนำหน้าแบบไทย)
 *  ชื่อเดียว (ไม่มีนามสกุล) → last_name = "" (รองรับไฟล์ตารางสอนจริง) */
export function splitThaiFullName(fullName: string): { first_name: string; last_name: string } {
  const cleaned = (fullName ?? "").trim().replace(TITLE_RE, "").replace(/\s+/g, " ");
  const tokens = cleaned.split(" ");
  if (tokens.length === 0 || cleaned === "") {
    return { first_name: "", last_name: "" };
  }
  if (tokens.length === 1) {
    return { first_name: tokens[0] ?? "", last_name: "" };
  }
  return { first_name: tokens[0] ?? "", last_name: tokens.slice(1).join(" ") };
}

// ── header mapping (shared: clipboard TSV + Excel AOA) ──────────────────────
type HeaderKey =
  | "teacher_code" | "full_name" | "department" | "program_type" | "homeroom"
  | "subject_code" | "subject_name" | "classroom" | "periods" | "secondary"
  | "double_period" | "email" | "lab";

const HEADER_ALIASES: Record<HeaderKey, string[]> = {
  teacher_code: ["รหัสครู", "teacher_code", "teachercode"],
  full_name: ["ชื่อ-นามสกุล", "ชื่อครู", "ชื่อ", "name"],
  department: ["กลุ่มสาระ", "สาระ", "department"],
  program_type: ["แผนการเรียน", "program"],
  homeroom: ["ห้องประจำชั้น", "homeroom", "ประจำชั้น"],
  subject_code: ["รหัสวิชา", "subject_code", "subjectcode"],
  subject_name: ["ชื่อวิชา", "วิชา", "subject_name", "subjectname"],
  classroom: ["ห้องที่สอน", "ห้องเรียน", "classroom"],
  periods: ["คาบ/สัปดาห์", "คาบต่อสัปดาห์", "คาบ", "periods"],
  secondary: ["ครูร่วมสอน", "ครูผู้สอนร่วม", "secondary", "co_teacher"],
  double_period: ["คาบคู่", "double", "double_period"],
  email: ["อีเมล", "email"],
  lab: ["ห้องปฏิบัติการ", "ห้องแล็บ", "lab", "lab_classroom"],
};

/** ตรวจว่าแถวนี้เป็น header ของไฟล์ตารางสอนจริง/เทมเพลตหรือไม่
 *  กัน false-positive: ต้องการ strong marker ≥2 ตัว (หรือ 1 strong + 1 weak) —
 *  เพราะข้อมูลอาจมีคำว่า "วิชา"/"คาบ" เป็นชื่อวิชา/ค่าในคอลัมน์ */
const HEADER_STRONG = [
  "รหัสครู", "ชื่อครู", "ชื่อ-นามสกุล", "ห้องเรียน", "ห้องที่สอน", "คาบ/สัปดาห์",
  "คาบคู่", "กลุ่มสาระ", "แผนการเรียน", "รหัสวิชา", "teacher_code", "subject_code",
];
const HEADER_WEAK = ["วิชา", "คาบ", "อีเมล", "email", "name"];

export function isHeaderRow(cells: string[]): boolean {
  let strong = 0;
  let weak = 0;
  for (const c of cells) {
    const n = c.trim().toLowerCase();
    if (HEADER_STRONG.includes(n)) strong += 1;
    else if (HEADER_WEAK.some((w) => n.includes(w))) weak += 1;
  }
  return strong >= 2 || (strong === 1 && weak >= 1);
}

/** Map header names → column index (tolerant Thai/English aliases). */
export function mapHeaderIndexes(headers: string[]): Record<HeaderKey, number | undefined> {
  const norm = (s: string) => s.trim().toLowerCase();
  // กันชน: "วิชา" ต้องตรงเป๊ะ (ไม่งั้น "รหัสวิชา"/"ห้องที่สอน" จะชน)
  const contains = (nh: string, a: string) =>
    a === "วิชา" ? nh === "วิชา" || nh.endsWith(" วิชา") : nh.includes(a);
  const find = (aliases: string[]) =>
    headers.findIndex((h) => aliases.some((a) => contains(norm(h), a)));
  const out = {} as Record<HeaderKey, number | undefined>;
  (Object.keys(HEADER_ALIASES) as HeaderKey[]).forEach((key) => {
    const i = find(HEADER_ALIASES[key]);
    out[key] = i >= 0 ? i : undefined;
  });
  return out;
}

function boolFromYesNo(v: string | undefined | null): boolean {
  const n = (v ?? "").trim().toLowerCase();
  return n === "ใช่" || n === "true" || n === "y" || n === "yes" || n === "1";
}

/** Convert mapped cells → StaffGridRow (shared by TSV-header & Excel paths). */
export function rowsFromMappedCells(
  dataRows: string[][],
  idx: Record<HeaderKey, number | undefined>,
): StaffGridRow[] {
  const rows: StaffGridRow[] = [];
  for (const c of dataRows) {
    const get = (k: HeaderKey) => (idx[k] === undefined ? "" : String(c[idx[k]!] ?? "").trim());
    const fullName = get("full_name");
    const parts = fullName.split(/\s+/);
    const periods = parseInt(get("periods"), 10);
    const subjectName = get("subject_name");
    rows.push({
      teacher_code: get("teacher_code") || null,
      first_name: parts[0] ?? "",
      last_name: parts.slice(1).join(" ") ?? "",
      department: get("department") || mapSubjectToDepartment(subjectName) || null,
      program_type: get("program_type") || "regular",
      homeroom_classroom: get("homeroom") || null,
      subject_code: get("subject_code") || null,
      subject_name: subjectName || null,
      classroom_name: get("classroom") || null,
      lab_classroom_name: get("lab") || null,
      periods_per_week: Number.isNaN(periods) ? 0 : periods,
      is_double_period: boolFromYesNo(get("double_period")),
      secondary_teacher_code: get("secondary") || null,
      email: get("email") || null,
    });
  }
  return rows.filter((r) => r.first_name || r.teacher_code);
}

/**
 * Parse TSV text pasted from Excel.
 * - ถ้าพบ header (ชื่อครู/วิชา/ห้องเรียน...) → header-mapped mode (รองรับไฟล์
 *   ตารางสอนจริง 8-11 คอลัมน์, ลำดับคอลัมน์ไม่สำคัญ)
 * - ไม่พบ header → positional ตาม STAFF_GRID_HEADERS (11 คอลัมน์, backward-compatible)
 */
export function parseStaffTsv(text: string): StaffGridRow[] {
  const lines = (text ?? "").split(/\r?\n/);
  const cellRows: string[][] = [];
  for (const line of lines) {
    const cells = line.split("\t").map((c) => c.trim());
    if (cells.length === 1 && cells[0] === "") continue; // blank line
    if (cells.every((c) => c === "")) continue;           // fully empty row
    cellRows.push(cells);
  }
  if (cellRows.length === 0) return [];

  const firstRow = cellRows[0];
  if (firstRow && isHeaderRow(firstRow)) {
    return rowsFromMappedCells(cellRows.slice(1), mapHeaderIndexes(firstRow));
  }

  // positional mode — 11 columns (10-col pastes backward-compatible)
  return cellRows.map((cells) => {
    const [teacher_code, full_name, department, program_type, homeroom_classroom,
           subject_code, subject_name, classroom_name, periods_raw, secondary_teacher_code,
           email] = cells;
    const { first_name, last_name } = splitThaiFullName(full_name ?? "");
    const periods = parseInt(periods_raw ?? "", 10);
    return {
      teacher_code: teacher_code || null,
      first_name,
      last_name,
      department: department || mapSubjectToDepartment(subject_name) || null,
      program_type: program_type || "regular",
      homeroom_classroom: homeroom_classroom || null,
      subject_code: subject_code || null,
      subject_name: subject_name || null,
      classroom_name: classroom_name || null,
      periods_per_week: Number.isNaN(periods) ? 0 : periods,
      is_double_period: boolFromYesNo(""),
      secondary_teacher_code: secondary_teacher_code || null,
      email: email || null,
    };
  });
}

/** Parse an Excel sheet (with header row) — same header-mapped logic as TSV. */
export function parseSheetAoa(aoa: unknown[][]): StaffGridRow[] {
  if (!aoa.length) return [];
  const headers = (aoa[0] ?? []).map(String);
  if (!isHeaderRow(headers)) return [];
  const idx = mapHeaderIndexes(headers);
  const dataRows = aoa.slice(1).map((r) => r.map((c) => String(c ?? "").trim()));
  return rowsFromMappedCells(dataRows, idx);
}

// ── วิชา → กลุ่มสาระ (auto-map; วิชาที่ไม่รู้จัก → "อื่นๆ") ─────────────────────
const SUBJECT_DEPT_RULES: Array<[string[], string]> = [
  [["ภาษาไทย", "ไทย"], "ภาษาไทย"],
  [["คณิต", "math", "mathematic"], "คณิตศาสตร์"],
  [["วิทย", "science"], "วิทยาศาสตร์"],
  [["อังกฤษ", "english", "conversation", "communication"], "ภาษาต่างประเทศ"],
  [["สังคม", "ประวัติ", "social"], "สังคมศึกษา ศาสนาและวัฒนธรรม"],
  [["ศิลปะ", "ดนตรี", "นาฏ"], "ศิลปะ"],
  [["พลศึกษา", "สุขภาพ", "สุข", "physical", "pe"], "สุขศึกษาและพลศึกษา"],
  [["การงาน", "occupation"], "การงานอาชีพ"],
  [["coding", "คอมพิวเตอร์", "คอม", "technology", "วิทยาการ"], "เทคโนโลยี"],
  [["ลูกเสือ", "บูรณาการ", "club", "แนะแนว", "หน้าที่", "เสริมศักยภาพ", "กิจกรรม"], "กิจกรรมพัฒนาผู้เรียน"],
];

export function mapSubjectToDepartment(subject: string | null | undefined): string | null {
  const n = (subject ?? "").trim().toLowerCase();
  if (!n) return null;
  for (const [keywords, dept] of SUBJECT_DEPT_RULES) {
    if (keywords.some((k) => n.includes(k))) return dept;
  }
  return "อื่นๆ";
}

/** Client-side validation — returns error messages (empty = valid).
 *  last_name ว่าง (ชื่อเดียว) ถือว่าใช้ได้ — ไฟล์ตารางสอนจริงมักไม่มีนามสกุล */
export function validateStaffRow(row: StaffGridRow, rowNum: number): string[] {
  const errors: string[] = [];
  if (!row.first_name) {
    errors.push(`แถว ${rowNum}: ต้องระบุชื่อครู`);
  }
  if (!Number.isInteger(row.periods_per_week) || row.periods_per_week < 0) {
    errors.push(`แถว ${rowNum}: คาบ/สัปดาห์ ต้องเป็นตัวเลข 0 ขึ้นไป`);
  } else if (row.periods_per_week > 40) {
    errors.push(`แถว ${rowNum}: คาบ/สัปดาห์ เกิน 40`);
  }
  // Subject block: ถ้ามีฟิลด์วิชาใด → ต้องมี ชื่อวิชา + ห้องที่สอน
  // (รหัสวิชา optional — ไฟล์ตารางสอนจริงไม่มีรหัส; backend auto-generate)
  const subjectFields = [row.subject_code, row.subject_name, row.classroom_name];
  const anySubject = subjectFields.some((v) => v && v.trim() !== "");
  if (anySubject && (!row.subject_name || !row.classroom_name)) {
    errors.push(`แถว ${rowNum}: ต้องระบุ ชื่อวิชา และห้องที่สอน ครบถ้วน`);
  }
  if (row.subject_name && row.periods_per_week < 1) {
    errors.push(`แถว ${rowNum}: วิชาต้องมีคาบ/สัปดาห์ อย่างน้อย 1 (0 = แถวที่ไม่มีภาระวิชา)`);
  }
  return errors;
}

/**
 * Running weekly workload per teacher, compared against max_weekly_periods
 * (default 22). Returns [{teacher_code, total, max, over}] sorted by total desc.
 */
export function computeWorkloadTotals(
  rows: StaffGridRow[],
  maxWeeklyPeriods: number = DEFAULT_MAX_WEEKLY_PERIODS,
): Array<{ teacher_key: string; total: number; max: number; over: boolean }> {
  const totals = new Map<string, number>();
  for (const row of rows) {
    if (!row.subject_code) continue; // homeroom-only rows carry no subject load
    const key = row.teacher_code || `${row.first_name} ${row.last_name}`;
    totals.set(key, (totals.get(key) ?? 0) + (row.periods_per_week || 0));
  }
  return [...totals.entries()]
    .map(([teacher_key, total]) => ({
      teacher_key,
      total,
      max: maxWeeklyPeriods,
      over: total > maxWeeklyPeriods,
    }))
    .sort((a, b) => b.total - a.total);
}

/** AOA for the Excel template (header + 1 example row) — SheetJS writeFile. */
export function staffTemplateAoa(): (string | number)[][] {
  return [
    [...STAFF_GRID_HEADERS],
    ["สมชาย ใจดี", "คณิตศาสตร์", "regular", "ม.1/1", "ค21101", "คณิตศาสตร์พื้นฐาน", "ม.1/1", 6, "", "somchai@demo.school"],
  ];
}

// ── grade band (ช่วงชั้น) — derived from the Thai classroom token ─────────────
export type GradeBand = "primary_low" | "primary_high" | "lower_secondary" | "upper_secondary";

export const GRADE_BAND_LABELS: Record<GradeBand, string> = {
  primary_low: "ป.ต้น",
  primary_high: "ป.ปลาย",
  lower_secondary: "ม.ต้น",
  upper_secondary: "ม.ปลาย",
};

/** ป.1–3 → ป.ต้น · ป.4–6 → ป.ปลาย · ม.1–3 → ม.ต้น · ม.4–6 → ม.ปลาย (null ถ้าอ่านไม่ได้) */
export function gradeBandFromClassroom(name: string | null | undefined): GradeBand | null {
  const m = /^(ป|ม|อ)\s*\.?\s*(\d+)/.exec((name ?? "").trim());
  if (!m) return null;
  const prefix = m[1] ?? "";
  const num = parseInt(m[2] ?? "0", 10);
  if (prefix === "ป") return num <= 3 ? "primary_low" : "primary_high";
  if (prefix === "ม") return num <= 3 ? "lower_secondary" : "upper_secondary";
  return null; // อนุบาล
}
