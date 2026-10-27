/* ════════════════════════════════════════════════════════════════════════
 * mock-data.js — constants + helpers + in-memory seed DB for the prototype.
 *
 * CONTRACT: every constant/helper/field name below is copied 1:1 from the
 * production code so the mock needs no re-mapping:
 *   types/staff-assignment.ts   — STAFF_GRID_HEADERS, WORKLOAD_LABELS,
 *                                 PROGRAM_TYPES, TeacherStatus, labels
 *   lib/staff-tsv.ts            — splitThaiFullName, parseStaffTsv,
 *                                 parseSheetAoa, validateStaffRow,
 *                                 computeWorkloadTotals, staffTemplateAoa,
 *                                 gradeBandFromClassroom, GRADE_BAND_LABELS,
 *                                 mapSubjectToDepartment
 *   lib/staff-assignments.ts    — workloadStatusFor, groupRowsByTeacher,
 *                                 teacherGroupKey, computeDraftTotal
 *   types/subject.ts            — gradeLevelLabel, GRADE_LEVEL_OPTIONS,
 *                                 SUBJECT_AREAS_TH
 * ════════════════════════════════════════════════════════════════════════ */
(function () {
"use strict";

// ── constants (types/staff-assignment.ts) ──────────────────────────────────
// v2: appended "ห้องปฏิบัติการ" (12th col — matches ตัวอย่างข้อมูลการเรียน.xlsx)
const STAFF_GRID_HEADERS = [
  "รหัสครู", "ชื่อ-นามสกุล", "กลุ่มสาระ", "แผนการเรียน", "ห้องประจำชั้น",
  "รหัสวิชา", "ชื่อวิชา", "ห้องที่สอน", "คาบ/สัปดาห์", "ครูร่วมสอน", "อีเมล",
  "ห้องปฏิบัติการ",
];

// v5 SaaS grid — display-only headers for the compact 7-column edit table.
// NOT the export contract: template/export still uses STAFF_GRID_HEADERS above.
const STAFF_GRID_HEADERS_COMPACT = [
  "ครูผู้สอน", "วิชาที่สอน", "ห้องเรียน/สถานที่", "แผนการเรียน",
  "คาบ/สัปดาห์", "ครูร่วมสอน", "จัดการ",
];

const PROGRAM_TYPES = ["regular", "mep", "ep"];
// v4 a11y/UX — Thai labels for display only; stored values stay the raw keys above
const PROGRAM_TYPE_LABELS = { regular: "ปกติ", mep: "MEP", ep: "EP" };

const WORKLOAD_LABELS = {
  NORMAL: "ปกติ",
  OVERLOAD: "เกินภาระ",
  UNDERLOAD: "ว่าง",
};

const DEFAULT_MAX_WEEKLY_PERIODS = 20; // lib/staff-assignments.ts

const STATUS_OPTIONS = [
  { value: "active", label: "ปกติ" },
  { value: "on_leave", label: "ลาศึกษาต่อ" },
  { value: "seconded", label: "ช่วยราชการที่อื่น" },
];
const TEACHER_STATUS_LABELS = {
  active: "ปกติ", on_leave: "ลาศึกษาต่อ", seconded: "ช่วยราชการที่อื่น",
};
const TITLE_OPTIONS = ["นาย", "นาง", "นางสาว", "ดร.", "พระครู", "อื่นๆ"];
const ROLE_SUGGESTIONS = [
  "หัวหน้ากลุ่มสาระ", "ฝ่ายวิชาการ", "เจ้าหน้าที่พัสดุ", "ครูแนะแนว", "ครูเวรประจำวัน",
];
const RANK_SUGGESTIONS = [
  "ครูผู้ช่วย", "ครู คศ.1", "ครู คศ.2", "ครู คศ.3",
  "ครูชำนาญการพิเศษ", "ครูเชี่ยวชาญ",
];

// ── constants (types/subject.ts) ───────────────────────────────────────────
const SUBJECT_AREAS_TH = [
  "ภาษาไทย", "คณิตศาสตร์", "วิทยาศาสตร์และเทคโนโลยี",
  "สังคมศึกษา ศาสนา และวัฒนธรรม", "สุขศึกษาและพลศึกษา", "ศิลปะ",
  "การงานอาชีพ", "ภาษาต่างประเทศ",
];

const GRADE_LEVEL_OPTIONS = [
  { label: "อ.1", level: 13 }, { label: "อ.2", level: 14 }, { label: "อ.3", level: 15 },
  { label: "ป.1", level: 1 }, { label: "ป.2", level: 2 }, { label: "ป.3", level: 3 },
  { label: "ป.4", level: 4 }, { label: "ป.5", level: 5 }, { label: "ป.6", level: 6 },
  { label: "ม.1", level: 7 }, { label: "ม.2", level: 8 }, { label: "ม.3", level: 9 },
  { label: "ม.4", level: 10 }, { label: "ม.5", level: 11 }, { label: "ม.6", level: 12 },
];

/** ป.1=1 … ม.6=12; อ.1-3 = 13-15 — same as types/subject.ts gradeLevelLabel. */
function gradeLevelLabel(level) {
  if (level >= 1 && level <= 6) return `ป.${level}`;
  if (level >= 7 && level <= 12) return `ม.${level - 6}`;
  if (level >= 13 && level <= 15) return `อ.${level - 12}`;
  return String(level);
}

// ── constants (types/room.ts, types/special-activity.ts — contract v2, NEW) ──
const ROOM_TYPES = ["homeroom", "lab", "special"];
const ROOM_TYPE_LABELS = {
  homeroom: "ห้องเรียนประจำชั้น",
  lab: "ห้องปฏิบัติการ",
  special: "ห้องพิเศษ/อื่นๆ",
};
const DAY_LABELS = {
  1: "จันทร์", 2: "อังคาร", 3: "พุธ", 4: "พฤหัสบดี",
  5: "ศุกร์", 6: "เสาร์", 7: "อาทิตย์",
};
const DAY_OPTIONS = [1, 2, 3, 4, 5, 6, 7];
const BAND_ORDER = ["early_childhood", "primary_low", "primary_high", "lower_secondary", "upper_secondary"];
// Full Thai names for room-registry section headings (v2.5 — new constant;
// short labels below stay untouched for contract parity with lib/staff-tsv.ts).
const GRADE_BAND_FULL_LABELS = {
  early_childhood: "ปฐมวัย",
  primary_low: "ประถมศึกษาตอนต้น",
  primary_high: "ประถมศึกษาตอนปลาย",
  lower_secondary: "มัธยมศึกษาตอนต้น",
  upper_secondary: "มัธยมศึกษาตอนปลาย",
};

// ── helpers (lib/staff-tsv.ts — copied verbatim) ───────────────────────────
const TITLE_RE = /^(นางสาว|นาย|นาง|ด\.ช\.|ด\.ญ\.|เด็กชาย|เด็กหญิง)\s*/;

function splitThaiFullName(fullName) {
  const cleaned = (fullName ?? "").trim().replace(TITLE_RE, "").replace(/\s+/g, " ");
  const tokens = cleaned.split(" ");
  if (tokens.length === 0 || cleaned === "") return { first_name: "", last_name: "" };
  if (tokens.length === 1) return { first_name: tokens[0] ?? "", last_name: "" };
  return { first_name: tokens[0] ?? "", last_name: tokens.slice(1).join(" ") };
}

const HEADER_ALIASES = {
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
  lab_room: ["ห้องปฏิบัติการ", "ห้องแล็บ", "lab", "lab_room"],
};

const HEADER_STRONG = [
  "รหัสครู", "ชื่อครู", "ชื่อ-นามสกุล", "ห้องเรียน", "ห้องที่สอน", "คาบ/สัปดาห์",
  "คาบคู่", "กลุ่มสาระ", "แผนการเรียน", "รหัสวิชา", "ห้องปฏิบัติการ",
  "teacher_code", "subject_code",
];
const HEADER_WEAK = ["วิชา", "คาบ", "อีเมล", "email", "name"];

function isHeaderRow(cells) {
  let strong = 0, weak = 0;
  for (const c of cells) {
    const n = c.trim().toLowerCase();
    if (HEADER_STRONG.includes(n)) strong += 1;
    else if (HEADER_WEAK.some((w) => n.includes(w))) weak += 1;
  }
  return strong >= 2 || (strong === 1 && weak >= 1);
}

function mapHeaderIndexes(headers) {
  const norm = (s) => s.trim().toLowerCase();
  const contains = (nh, a) =>
    a === "วิชา" ? nh === "วิชา" || nh.endsWith(" วิชา") : nh.includes(a);
  const find = (aliases) =>
    headers.findIndex((h) => aliases.some((a) => contains(norm(h), a)));
  const out = {};
  Object.keys(HEADER_ALIASES).forEach((key) => {
    const i = find(HEADER_ALIASES[key]);
    out[key] = i >= 0 ? i : undefined;
  });
  return out;
}

function boolFromYesNo(v) {
  const n = (v ?? "").trim().toLowerCase();
  return n === "ใช่" || n === "true" || n === "y" || n === "yes" || n === "1";
}

const SUBJECT_DEPT_RULES = [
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

function mapSubjectToDepartment(subject) {
  const n = (subject ?? "").trim().toLowerCase();
  if (!n) return null;
  for (const [keywords, dept] of SUBJECT_DEPT_RULES) {
    if (keywords.some((k) => n.includes(k))) return dept;
  }
  return "อื่นๆ";
}

/** co-teacher cell → code list (v5: multi-select contract — paste may carry
 *  "K001, K002" in one cell; array is the new field, single code kept for
 *  backward compat). */
function splitCodeList(v) {
  return (v ?? "").split(/[,;|]/).map((s) => s.trim()).filter(Boolean);
}

function rowsFromMappedCells(dataRows, idx) {
  const rows = [];
  for (const c of dataRows) {
    const get = (k) => (idx[k] === undefined ? "" : String(c[idx[k]] ?? "").trim());
    const fullName = get("full_name");
    const parts = fullName.split(/\s+/);
    const periods = parseInt(get("periods"), 10);
    const subjectName = get("subject_name");
    const coCodes = splitCodeList(get("secondary"));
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
      periods_per_week: Number.isNaN(periods) ? 0 : periods,
      is_double_period: boolFromYesNo(get("double_period")),
      secondary_teacher_code: coCodes[0] ?? null,   // legacy single-code field
      secondary_teacher_codes: coCodes,              // v5 contract: multi co-teacher
      email: get("email") || null,
      lab_classroom_name: get("lab_room") || null,
    });
  }
  return rows.filter((r) => r.first_name || r.teacher_code);
}

function parseStaffTsv(text) {
  const lines = (text ?? "").split(/\r?\n/);
  const cellRows = [];
  for (const line of lines) {
    const cells = line.split("\t").map((c) => c.trim());
    if (cells.length === 1 && cells[0] === "") continue;
    if (cells.every((c) => c === "")) continue;
    cellRows.push(cells);
  }
  if (cellRows.length === 0) return [];
  const firstRow = cellRows[0];
  if (firstRow && isHeaderRow(firstRow)) {
    return rowsFromMappedCells(cellRows.slice(1), mapHeaderIndexes(firstRow));
  }
  return cellRows.map((cells) => {
    // v5 — 13th positional column = คาบคู่ (header-aware parse already maps it;
    // this keeps positional paste of the legacy 13-col files working).
    const [teacher_code, full_name, department, program_type, homeroom_classroom,
           subject_code, subject_name, classroom_name, periods_raw, secondary_teacher_code,
           email, lab_room, double_period] = cells;
    const { first_name, last_name } = splitThaiFullName(full_name ?? "");
    const periods = parseInt(periods_raw ?? "", 10);
    const coCodes = splitCodeList(secondary_teacher_code);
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
      is_double_period: boolFromYesNo(double_period ?? ""),
      secondary_teacher_code: coCodes[0] ?? null,
      secondary_teacher_codes: coCodes,
      email: email || null,
      lab_classroom_name: lab_room || null,
    };
  });
}

function parseSheetAoa(aoa) {
  if (!aoa.length) return [];
  const headers = (aoa[0] ?? []).map(String);
  if (!isHeaderRow(headers)) return [];
  const idx = mapHeaderIndexes(headers);
  const dataRows = aoa.slice(1).map((r) => r.map((c) => String(c ?? "").trim()));
  return rowsFromMappedCells(dataRows, idx);
}

function validateStaffRow(row, rowNum) {
  const errors = [];
  if (!row.first_name) errors.push(`แถว ${rowNum}: ต้องระบุชื่อครู`);
  if (!Number.isInteger(row.periods_per_week) || row.periods_per_week < 0) {
    errors.push(`แถว ${rowNum}: คาบ/สัปดาห์ ต้องเป็นตัวเลข 0 ขึ้นไป`);
  } else if (row.periods_per_week > 40) {
    errors.push(`แถว ${rowNum}: คาบ/สัปดาห์ เกิน 40`);
  }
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

function computeWorkloadTotals(rows, maxWeeklyPeriods = DEFAULT_MAX_WEEKLY_PERIODS) {
  const totals = new Map();
  for (const row of rows) {
    if (!row.subject_code) continue;
    const key = row.teacher_code || `${row.first_name} ${row.last_name}`;
    totals.set(key, (totals.get(key) ?? 0) + (row.periods_per_week || 0));
  }
  return [...totals.entries()]
    .map(([teacher_key, total]) => ({
      teacher_key, total, max: maxWeeklyPeriods, over: total > maxWeeklyPeriods,
    }))
    .sort((a, b) => b.total - a.total);
}

function staffTemplateAoa() {
  return [
    [...STAFF_GRID_HEADERS],
    ["K001", "สมชาย ใจดี", "คณิตศาสตร์", "regular", "ม.1/1", "ค21101", "คณิตศาสตร์พื้นฐาน", "ม.1/1", 6, "", "somchai@demo.school", ""],
    ["K002", "วิชัย พูนสุข", "วิทยาศาสตร์และเทคโนโลยี", "regular", "", "ค21101", "วิทยาศาสตร์", "ป.2/1", 4, "", "", "ห้องปฏิบัติการเคมี"],
  ];
}

// ── v5 SaaS grid — ingest-time master-data normalization ───────────────────
/** map pasted/imported StaffGridRows onto the registries so the compact grid
 *  shows consistent, deduplicated data without re-typing master fields:
 *  - teacher_code match → fill name/department/email/homeroom/program_type
 *  - unique name match (title-aware) → fill teacher_code + the same fields
 *  - subject_code in catalog → fills subject_name when empty; unique name
 *    match → subject_code filled (save-time collision guard still applies)
 *  - legacy single `secondary_teacher_code` → normalized `secondary_teacher_codes[]`
 *  Only fills fields the row is missing — explicit column values always win. */
function enrichRowsFromMaster(rows) {
  const tByCode = new Map(), tByName = new Map();
  for (const t of teachers) {
    if (!t.is_active) continue;
    if (t.teacher_code) tByCode.set(t.teacher_code.trim().toLowerCase(), t);
    const p = splitThaiFullName(t.full_name);
    const key = `${p.first_name} ${p.last_name}`.trim().toLowerCase();
    if (key) tByName.set(key, t);
  }
  const sByCode = new Map(), sByName = new Map();
  for (const s of subjects) {
    if (!s.is_active) continue;
    if (s.subject_code) sByCode.set(s.subject_code.trim().toLowerCase(), s);
    const k = (s.name ?? "").trim().toLowerCase();
    if (k) {
      const list = sByName.get(k) ?? [];
      list.push(s); sByName.set(k, list);
    }
  }
  for (const r of rows) {
    // ── teacher → fill profile fields the row doesn't carry ──
    let t = r.teacher_code ? tByCode.get(r.teacher_code.trim().toLowerCase()) : null;
    if (!t) {
      const key = `${r.first_name ?? ""} ${r.last_name ?? ""}`.trim().toLowerCase();
      if (key) t = tByName.get(key) ?? null;
    }
    if (t) {
      const p = splitThaiFullName(t.full_name);
      if (!r.first_name && p.first_name) r.first_name = p.first_name;
      if (!r.last_name && p.last_name) r.last_name = p.last_name;
      if (!r.teacher_code && t.teacher_code) r.teacher_code = t.teacher_code;
      if (!r.department && t.department) r.department = t.department;
      if (!r.email && t.email) r.email = t.email;
      if (!r.homeroom_classroom && (t.homeroom_classrooms ?? []).length)
        r.homeroom_classroom = t.homeroom_classrooms[0];
      if ((!r.program_type || r.program_type === "regular") && t.program_type)
        r.program_type = t.program_type;
    }
    // ── subject → keep code/name consistent with the catalog ──
    const sCode = (r.subject_code ?? "").trim().toLowerCase();
    const sName = (r.subject_name ?? "").trim().toLowerCase();
    const catalogHit = sCode ? sByCode.get(sCode) : null;
    if (catalogHit) {
      r.subject_code = catalogHit.subject_code;
      if (!r.subject_name || r.subject_name.trim() === "") r.subject_name = catalogHit.name;
    } else if (sName) {
      const hits = sByName.get(sName) ?? [];
      if (hits.length === 1 && !r.subject_code) r.subject_code = hits[0].subject_code;
    }
    // ── co-teacher contract: array is canonical, legacy single kept in sync ──
    if (!Array.isArray(r.secondary_teacher_codes))
      r.secondary_teacher_codes = r.secondary_teacher_code ? [r.secondary_teacher_code] : [];
    r.secondary_teacher_code = r.secondary_teacher_codes[0] ?? null;
  }
  return rows;
}

// grade band — lib/staff-tsv.ts (+ early_childhood for อ.1-3)
const GRADE_BAND_LABELS = {
  early_childhood: "ปฐมวัย", primary_low: "ป.ต้น", primary_high: "ป.ปลาย",
  lower_secondary: "ม.ต้น", upper_secondary: "ม.ปลาย",
};

function gradeBandFromClassroom(name) {
  const m = /^(ป|ม|อ)\s*\.?\s*(\d+)/.exec((name ?? "").trim());
  if (!m) return null;
  const prefix = m[1] ?? "";
  const num = parseInt(m[2] ?? "0", 10);
  if (prefix === "อ") return "early_childhood";
  if (prefix === "ป") return num <= 3 ? "primary_low" : "primary_high";
  if (prefix === "ม") return num <= 3 ? "lower_secondary" : "upper_secondary";
  return null;
}

// ── helpers (lib/staff-assignments.ts) ─────────────────────────────────────
function workloadStatusFor(total, max = DEFAULT_MAX_WEEKLY_PERIODS) {
  if (total > max) return "OVERLOAD";
  if (total <= Math.floor(max / 2)) return "UNDERLOAD";
  return "NORMAL";
}

function teacherGroupKey(r) {
  const code = r.teacher_code?.trim();
  if (code) return code;
  const name = `${r.first_name} ${r.last_name}`.trim();
  return name ? `name:${name}` : "_";
}

function groupRowsByTeacher(rows) {
  const map = new Map();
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
    if (home && !g.homeroom_classrooms.includes(home)) g.homeroom_classrooms.push(home);
    if (r.subject_code?.trim() || r.subject_name?.trim() || r.classroom_name?.trim()) {
      g.subjects.push(r);
      g.total_periods += r.periods_per_week || 0;
    }
  }
  return [...map.values()].sort((a, b) => a.teacher_name.localeCompare(b.teacher_name, "th"));
}

function computeDraftTotal(rows) {
  return rows.reduce((sum, r) => sum + (r.periods_per_week || 0) * (r.classrooms?.length || 0), 0);
}
function draftRowIsComplete(r) {
  return r.subject_name.trim().length > 0 && r.classrooms.some((c) => c.trim());
}
function draftRowIsEmpty(r) {
  return !r.subject_code.trim() && !r.subject_name.trim() &&
    r.classrooms.every((c) => !c.trim()) && !r.secondary_teacher_code.trim() &&
    !(r.lab_classroom_name ?? "").trim();
}

// ── helpers (lib/rooms.ts, lib/activities.ts — contract v2, NEW) ───────────
/** ป.4/1 → 4 ; ม.1/2 → 7 ; อ.2 → 14 — inverse of gradeLevelLabel for room names. */
function gradeLevelFromRoomName(name) {
  const m = /^(ป|ม|อ)\s*\.?\s*(\d+)/.exec((name ?? "").trim());
  if (!m) return null;
  const n = parseInt(m[2] ?? "0", 10);
  if (m[1] === "ป") return n;
  if (m[1] === "ม") return n + 6;
  if (m[1] === "อ") return n + 12;
  return null;
}

/** Band of a room — prefer stored band, fall back to name parsing. */
function bandOfRoom(room) {
  return room?.band ?? gradeBandFromClassroom(room?.name ?? "");
}

function roomByName(name) {
  const n = (name ?? "").trim().toLowerCase();
  return rooms.find((r) => (r.name ?? "").trim().toLowerCase() === n) ?? null;
}
function roomById(id) { return rooms.find((r) => r.id === id) ?? null; }

/** Thai/English label → room_type; null = fall back to name detection. */
function roomTypeFromLabel(text) {
  const n = (text ?? "").trim().toLowerCase();
  if (!n) return null;
  if (/ปฏิบัติการ|แล็บ|lab|คอมพิวเตอร์|computer/.test(n)) return "lab";
  if (/พิเศษ|ส่วนกลาง|อื่น/.test(n)) return "special";
  if (/ประจำชั้น|ห้องเรียน|home/.test(n)) return "homeroom";
  return null;
}

function roomTypeFromName(name) {
  if (gradeLevelFromRoomName(name)) return "homeroom";
  // lab keywords in the name (ห้องปฏิบัติการ…/ห้องคอมพิวเตอร์…/LAB…) → lab
  return roomTypeFromLabel(name) === "lab" ? "lab" : "special";
}

/** create a room object from a free-text name (auto-created on import/save) */
function buildRoomFromName(name) {
  const nm = (name ?? "").trim();
  const level = gradeLevelFromRoomName(nm);
  const type = roomTypeFromName(nm);
  return {
    id: newRoomId(), name: nm, room_code: null, room_type: type,
    band: type === "homeroom" ? gradeBandFromClassroom(nm) : null,
    grade_level: type === "homeroom" ? level : null,
    building: null, floor: null, previous_names: [],
    auto_created: true, is_active: true, tags: [], extra: {},
  };
}

/** distinct room tags across the registry — drives TagInput suggestions +
 *  the "โครงการ" quick-filter pills in the rooms view. */
function allRoomTags() {
  const set = new Set();
  rooms.forEach((r) => (r.tags ?? []).forEach((t) => set.add(t)));
  return [...set].sort((a, b) => a.localeCompare(b, "th"));
}

/** suggestions for classroom pickers — rooms registry is the single source. */
function roomSuggestions(type) {
  return rooms.filter((r) => r.is_active && (!type || r.room_type === type))
    .map((r) => r.name).sort((a, b) => a.localeCompare(b, "th"));
}

/** distinct tags across the subject catalog / special activities — drives
 *  tag suggestions in SubjectModal / ActivityModal + the "โครงการ" lens (v3). */
function allSubjectTags() {
  const set = new Set();
  subjects.forEach((s) => (s.tags ?? []).forEach((t) => set.add(t)));
  return [...set].sort((a, b) => a.localeCompare(b, "th"));
}
function allActivityTags() {
  const set = new Set();
  activities.forEach((a) => (a.tags ?? []).forEach((t) => set.add(t)));
  return [...set].sort((a, b) => a.localeCompare(b, "th"));
}

// ── room import parsing (v2.5 — mirrors planned lib/rooms-import.ts) ───────
/** room-form row → SchoolRoom fields (id assigned by the API, not here). */
function roomFromRow({ name, room_code, room_type, band, grade_level, building, floor, tags }) {
  const nm = (name ?? "").trim();
  const type = room_type ?? roomTypeFromName(nm);
  return {
    name: nm,
    room_code: (room_code ?? "").trim() || null,
    room_type: type,
    band: band ?? (type === "homeroom" ? gradeBandFromClassroom(nm) : null),
    grade_level: grade_level ?? (type === "homeroom" ? gradeLevelFromRoomName(nm) : null),
    building: (building ?? "").trim() || null,
    floor: normFloor(floor) || null,
    previous_names: [],
    tags: (tags ?? []).filter(Boolean),
  };
}

const ROOM_HEADER_ALIASES = {
  name: ["ชื่อห้อง", "ชื่อ", "room", "name"],
  room_code: ["รหัสห้อง", "room_code", "code"],
  room_type: ["ประเภท", "ชนิด", "room_type", "type"],
  building: ["อาคาร", "building"],
  floor: ["ชั้น", "floor"],
};

function isRoomHeaderRow(cells) {
  return (cells ?? []).some((c) =>
    ROOM_HEADER_ALIASES.name.some((a) => (c ?? "").trim().toLowerCase() === a));
}

function mapRoomHeaderIndexes(headers) {
  const norm = (s) => (s ?? "").trim().toLowerCase();
  const out = {};
  Object.keys(ROOM_HEADER_ALIASES).forEach((key) => {
    const i = headers.findIndex((h) =>
      ROOM_HEADER_ALIASES[key].some((a) => norm(h) === a || norm(h).includes(a)));
    out[key] = i >= 0 ? i : undefined;
  });
  return out;
}

/** floor may arrive as "ชั้น 2" — store just the number/word itself. */
function normFloor(s) {
  return (s ?? "").trim().replace(/^ชั้น\s*/i, "");
}

function roomRowFromMapped(cells, idx) {
  const get = (k) => (idx[k] === undefined ? "" : String(cells[idx[k]] ?? "").trim());
  return roomFromRow({
    name: get("name"), room_code: get("room_code"),
    room_type: roomTypeFromLabel(get("room_type")),
    building: get("building"), floor: get("floor"),
  });
}

/** positional row — used when no header is present:
 *    1 col  → [name]
 *    2 cols → [name, room_code|building]   (code-like → room_code)
 *    3 cols → [name, code, type]           (last col is a type label)
 *             or [name, building, floor]   (per the quick-paste example)
 *    4+ cols→ [name, room_code, type, building, floor]  (template order) */
function roomRowFromCells(cells) {
  const f = (cells ?? []).map((c) => String(c ?? "").trim());
  if (!f[0]) return null;
  let code = "", typeT = "", building = "", floor = "";
  const codeLike = (v) => /^[A-Za-z0-9][A-Za-z0-9._-]*$/.test(v);
  if (f.length === 2) {
    if (codeLike(f[1])) code = f[1]; else building = f[1];
  } else if (f.length === 3) {
    if (roomTypeFromLabel(f[2])) { code = f[1]; typeT = f[2]; }
    else { building = f[1]; floor = f[2]; }
  } else if (f.length >= 4) {
    code = f[1]; typeT = f[2]; building = f[3]; floor = f[4];
  }
  return roomFromRow({
    name: f[0], room_code: code,
    room_type: roomTypeFromLabel(typeT), building, floor,
  });
}

/** parse "ป.1/1, อาคาร 1, ชั้น 1" lines — comma- or tab-separated, header-aware. */
function parseRoomCsv(text) {
  const lines = (text ?? "").split(/\r?\n/).filter((l) => l.trim());
  const cellRows = lines.map((l) =>
    (l.includes("\t") ? l.split("\t") : l.split(",")).map((c) => c.trim()));
  if (!cellRows.length) return [];
  let start = 0, idx = null;
  if (isRoomHeaderRow(cellRows[0])) { idx = mapRoomHeaderIndexes(cellRows[0]); start = 1; }
  const rows = [];
  for (let i = start; i < cellRows.length; i++) {
    const r = idx ? roomRowFromMapped(cellRows[i], idx) : roomRowFromCells(cellRows[i]);
    if (r && r.name) rows.push(r);
  }
  return rows;
}

/** SheetJS sheet_to_json(header:1) → same shape as parseRoomCsv. */
function parseRoomAoa(aoa) {
  if (!aoa?.length) return [];
  const rows = aoa.map((r) => (r ?? []).map((c) => String(c ?? "").trim()));
  let start = 0, idx = null;
  if (isRoomHeaderRow(rows[0])) { idx = mapRoomHeaderIndexes(rows[0]); start = 1; }
  const out = [];
  for (let i = start; i < rows.length; i++) {
    if (rows[i].every((x) => !x)) continue;
    const r = idx ? roomRowFromMapped(rows[i], idx) : roomRowFromCells(rows[i]);
    if (r && r.name) out.push(r);
  }
  return out;
}

function roomTemplateAoa() {
  return [
    ["ชื่อห้อง", "รหัสห้อง", "ประเภท", "อาคาร", "ชั้น"],
    ["ป.4/1", "R401", "ห้องเรียนประจำชั้น", "อาคาร 1", "ชั้น 4"],
    ["ห้องปฏิบัติการชีวะ", "LAB04", "ห้องปฏิบัติการ", "อาคารวิทยาศาสตร์", "ชั้น 3"],
  ];
}

function dayLabel(d) { return DAY_LABELS[d] ?? String(d); }

function activityLabel(a) {
  const band = GRADE_BAND_LABELS[a.band] ?? "ทุกช่วงชั้น";
  const p = (a.periods ?? []).join(",");
  return `${a.name} · ${band} · ${dayLabel(a.day)} คาบ ${p}`;
}

// ── special-activity file import (ตัวอย่างคาบพิเศษ.xlsx — 7 columns) ──────
const ACTIVITY_HEADER_ALIASES = {
  name:          ["ชื่อกิจกรรม", "กิจกรรม", "activity", "name"],
  band:          ["ช่วงชั้น", "ห้อง", "band", "grade"],
  day:           ["วัน", "day"],
  periods:       ["คาบ", "periods", "period"],
  periods_count: ["จำนวนคาบ", "จำนวน"],
  teachers:      ["ครูผู้สอน", "ครู", "teachers", "teacher"],
  fixed:         ["ตรึงคาบ", "fixed"],
};

function isActivityHeaderRow(cells) {
  return (cells ?? []).some((c) =>
    ACTIVITY_HEADER_ALIASES.name.some((a) => (c ?? "").trim().toLowerCase() === a));
}

function mapActivityHeaderIndexes(headers) {
  const norm = (s) => (s ?? "").trim().toLowerCase();
  const out = {};
  // exact-match pass first so "คาบ" doesn't steal "จำนวนคาบ"'s index
  Object.keys(ACTIVITY_HEADER_ALIASES).forEach((key) => {
    let i = headers.findIndex((h) =>
      ACTIVITY_HEADER_ALIASES[key].some((a) => norm(h) === a));
    if (i < 0) i = headers.findIndex((h) =>
      ACTIVITY_HEADER_ALIASES[key].some((a) => norm(h).includes(a)));
    out[key] = i >= 0 ? i : undefined;
  });
  return out;
}

/** Thai day name / number → 1-7 ("พุธ"→3, "วันศุกร์"→5, "4"→4). */
function dayFromLabel(v) {
  const s = String(v ?? "").trim().replace(/^วัน/, "").replace(/\./g, "");
  if (!s) return null;
  const n = parseInt(s, 10);
  if (n >= 1 && n <= 7) return n;
  for (const [d, label] of Object.entries(DAY_LABELS))
    if (label === s || label.startsWith(s)) return +d;  // "พฤหัส" → พฤหัสบดี
  const ABBREV = { "จัน": 1, "อัง": 2, "อ": 2, "พุ": 3, "พฤ": 4, "ศุก": 5, "ศ": 5, "เสา": 6, "ส": 6, "อาท": 7, "อา": 7 };
  return ABBREV[s] ?? null;
}

/** "6,7" → [6,7] · "6-7" → [6,7] · "6" → [6]. */
function periodsFromText(v) {
  const s = String(v ?? "").trim();
  if (!s) return [];
  if (/^\d+\s*[-–]\s*\d+$/.test(s)) {
    const [a, b] = s.split(/[-–]/).map((x) => parseInt(x.trim(), 10));
    const out = [];
    for (let p = Math.min(a, b); p <= Math.max(a, b); p++) out.push(p);
    return out;
  }
  return s.split(/[,،;]/).map((x) => parseInt(x.trim(), 10)).filter((n) => n >= 1 && n <= 10);
}

/** "ป.1,ป.2,ป.3" → "primary_low" · spans bands / "ทุกชั้น" → null. */
function bandFromBandText(v) {
  const s = String(v ?? "").trim();
  if (!s || /ทุก/.test(s)) return null;
  const bands = new Set();
  s.split(/[,،;]/).forEach((tok) => {
    const b = gradeBandFromClassroom(tok.trim());
    if (b) bands.add(b);
  });
  return bands.size === 1 ? [...bands][0] : null;
}

/** "อ.สมชาย ใจดี, ดร.วิชัย" → ["สมชาย ใจดี", "วิชัย"]. */
function teacherNamesFromText(v) {
  return String(v ?? "").split(/[,،]/).map((t) =>
    t.trim().replace(/^(อาจารย์|อ\.|ดร\.|ผศ\.|รศ\.|ศ\.|ครู|นาย|นางสาว|นาง)\s*/, "").trim()
  ).filter(Boolean);
}

function activityRowFromCells(cells) {
  const f = (cells ?? []).map((c) => String(c ?? "").trim());
  if (!f[0]) return null;
  const [name, bandT, dayT, periodsT, countT, teachersT, fixedT] = f;
  const periods = periodsFromText(periodsT);
  return {
    name,
    band: bandFromBandText(bandT),
    day: dayFromLabel(dayT),
    periods,
    periods_count: parseInt(countT, 10) || periods.length,
    teacher_names: teacherNamesFromText(teachersT ?? ""),
    fixed_periods: /^(true|ใช่|1|yes|y)$/i.test((fixedT ?? "").trim()),
  };
}

function activityRowFromMapped(cells, idx) {
  const get = (k) => (idx[k] === undefined ? "" : String(cells[idx[k]] ?? "").trim());
  return activityRowFromCells([
    get("name"), get("band"), get("day"), get("periods"),
    get("periods_count"), get("teachers"), get("fixed"),
  ]);
}

/** parse text (TSV/CSV) of the 7-col special-period format. */
function parseActivityCsv(text) {
  const lines = (text ?? "").split(/\r?\n/).filter((l) => l.trim());
  const cellRows = lines.map((l) =>
    (l.includes("\t") ? l.split("\t") : l.split(",")).map((c) => c.trim()));
  if (!cellRows.length) return [];
  let start = 0, idx = null;
  if (isActivityHeaderRow(cellRows[0])) { idx = mapActivityHeaderIndexes(cellRows[0]); start = 1; }
  const rows = [];
  for (let i = start; i < cellRows.length; i++) {
    const r = idx ? activityRowFromMapped(cellRows[i], idx) : activityRowFromCells(cellRows[i]);
    if (r?.name) rows.push(r);
  }
  return rows;
}

/** SheetJS sheet_to_json(header:1) → same shape as parseActivityCsv. */
function parseActivityAoa(aoa) {
  if (!aoa?.length) return [];
  const rows = aoa.map((r) => (r ?? []).map((c) => String(c ?? "").trim()));
  let start = 0, idx = null;
  if (isActivityHeaderRow(rows[0])) { idx = mapActivityHeaderIndexes(rows[0]); start = 1; }
  const out = [];
  for (let i = start; i < rows.length; i++) {
    if (rows[i].every((x) => !x)) continue;
    const r = idx ? activityRowFromMapped(rows[i], idx) : activityRowFromCells(rows[i]);
    if (r?.name) out.push(r);
  }
  return out;
}

function activityTemplateAoa() {
  return [
    ["ชื่อกิจกรรม", "ช่วงชั้น/ห้อง", "วัน", "คาบ", "จำนวนคาบ", "ครูผู้สอน (คั่นด้วยเครื่องหมายจุลภาค)", "ตรึงคาบ"],
    ["ลูกเสือ", "ป.1,ป.2,ป.3", "พุธ", "6", "1", "อ.สมชาย ใจดี, อ.มาลี บุญชู", "True"],
    ["บูรณาการ", "ป.4,ป.5,ป.6", "ศุกร์", "6,7", "2", "อ.วิชัย พูนสุข", "True"],
  ];
}

/** distinct subject names in each department whose grid rows have no teacher assigned. */
function unstaffedSubjectsByDept(rows) {
  const map = new Map();
  for (const r of rows ?? []) {
    const hasTeacher = (r.teacher_code ?? "").trim() || `${r.first_name ?? ""}${r.last_name ?? ""}`.trim();
    const subj = (r.subject_name ?? r.subject_code ?? "").trim();
    if (!hasTeacher && subj) {
      const dept = (r.department ?? "").trim() || "อื่นๆ";
      if (!map.has(dept)) map.set(dept, new Set());
      map.get(dept).add(subj);
    }
  }
  return map;
}

// ── subject import (ตัวอย่างคลังวิชา — 5 columns) ──────────────────────────
const SUBJECT_HEADER_ALIASES = {
  name:         ["ชื่อวิชา", "subject", "name"],
  subject_code: ["รหัสวิชา", "subject_code", "code"],
  area:         ["กลุ่มสาระ", "สาระ", "department", "area"],
  levels:       ["ระดับชั้น", "ชั้น", "grade", "levels"],
  teachers:     ["ครูผู้สอน", "ครู", "teachers", "teacher"],
};

function isSubjectHeaderRow(cells) {
  return (cells ?? []).some((c) =>
    SUBJECT_HEADER_ALIASES.name.some((a) => (c ?? "").trim().toLowerCase() === a));
}
function mapSubjectHeaderIndexes(headers) {
  const norm = (s) => (s ?? "").trim().toLowerCase();
  const out = {};
  Object.keys(SUBJECT_HEADER_ALIASES).forEach((key) => {
    let i = headers.findIndex((h) =>
      SUBJECT_HEADER_ALIASES[key].some((a) => norm(h) === a));
    if (i < 0) i = headers.findIndex((h) =>
      SUBJECT_HEADER_ALIASES[key].some((a) => norm(h).includes(a)));
    out[key] = i >= 0 ? i : undefined;
  });
  return out;
}

/** "ป.1, ป.2" / "ป.4-6" / "ม.1-3" → level list [1,2]/[4,5,6]/[7,8,9]. */
function levelsFromGradeText(v) {
  const s = String(v ?? "").trim();
  if (!s || /ทุก/.test(s)) return [];
  const levels = new Set();
  s.split(/[,،;]/).forEach((tok) => {
    const t = tok.trim();
    const range = /^([ปมอ])\.?\s*(\d+)\s*[-–]\s*(?:[ปมอ]\s*\.?)?\s*(\d+)$/.exec(t);
    if (range) {
      const a = gradeTokenToLevel(range[1], range[2]);
      const b = gradeTokenToLevel(range[1], range[3]);
      for (let l = Math.min(a, b); l <= Math.max(a, b); l++) levels.add(l);
      return;
    }
    const l = gradeLevelFromRoomName(t);
    if (l) levels.add(l);
  });
  return [...levels].sort((a, b) => a - b);
}
function gradeTokenToLevel(pref, n) {
  const num = parseInt(n, 10);
  return pref === "ป" ? num : pref === "ม" ? num + 6 : num + 12;
}

/** area cell → one of the 8 สพฐ. groups (or กิจกรรมพัฒนาผู้เรียน); else fall back to name-map. */
function normalizeSubjectArea(area, name) {
  const s = String(area ?? "").trim();
  const known = [...SUBJECT_AREAS_TH, "กิจกรรมพัฒนาผู้เรียน"];
  if (known.includes(s)) return s;
  return mapSubjectToDepartment(name || s) ?? (s || null);
}

function subjectRowFromCells(cells) {
  const f = (cells ?? []).map((c) => String(c ?? "").trim());
  if (!f[0]) return null;
  const [name, code, area, levels, teachers] = f;
  return {
    name,
    subject_code: code || null,
    subject_area: normalizeSubjectArea(area, name),
    grade_levels: levelsFromGradeText(levels),
    teacher_names: teacherNamesFromText(teachers ?? ""),
  };
}
function subjectRowFromMapped(cells, idx) {
  const get = (k) => (idx[k] === undefined ? "" : String(cells[idx[k]] ?? "").trim());
  return subjectRowFromCells([get("name"), get("subject_code"), get("area"), get("levels"), get("teachers")]);
}
function parseSubjectCsv(text) {
  const lines = (text ?? "").split(/\r?\n/).filter((l) => l.trim());
  const cellRows = lines.map((l) =>
    (l.includes("\t") ? l.split("\t") : l.split(",")).map((c) => c.trim()));
  if (!cellRows.length) return [];
  let start = 0, idx = null;
  if (isSubjectHeaderRow(cellRows[0])) { idx = mapSubjectHeaderIndexes(cellRows[0]); start = 1; }
  const rows = [];
  for (let i = start; i < cellRows.length; i++) {
    const r = idx ? subjectRowFromMapped(cellRows[i], idx) : subjectRowFromCells(cellRows[i]);
    if (r?.name) rows.push(r);
  }
  return rows;
}
function parseSubjectAoa(aoa) {
  if (!aoa?.length) return [];
  const rows = aoa.map((r) => (r ?? []).map((c) => String(c ?? "").trim()));
  let start = 0, idx = null;
  if (isSubjectHeaderRow(rows[0])) { idx = mapSubjectHeaderIndexes(rows[0]); start = 1; }
  const out = [];
  for (let i = start; i < rows.length; i++) {
    if (rows[i].every((x) => !x)) continue;
    const r = idx ? subjectRowFromMapped(rows[i], idx) : subjectRowFromCells(rows[i]);
    if (r?.name) out.push(r);
  }
  return out;
}
function subjectTemplateAoa() {
  return [
    ["ชื่อวิชา", "รหัสวิชา", "กลุ่มสาระ", "ระดับชั้น", "ครูผู้สอน"],
    ["คณิตศาสตร์", "ค11101", "คณิตศาสตร์", "ป.1", "อ.สมชาย ใจดี"],
    ["วิทยาศาสตร์", "ว11101", "วิทยาศาสตร์และเทคโนโลยี", "ป.1-3", "อ.มาลี บุญชู"],
  ];
}

// ── teacher duty roster (ตารางครูเวร — contract v6, NEW) ──────────────────
// Template: 5 columns — ingestion only (no auto-generation). Col 1 accepts a
// teacher_code OR a full name (optionally "K001 · สมชาย ใจดี"); col 4 accepts a
// Thai day name OR a YYYY-MM-DD date (day 1-7 is derived into `day`).
const DUTY_GRID_HEADERS = [
  "รหัสครู/ชื่อครู", "สถานที่/จุดปฏิบัติหน้าที่", "ช่วงเวลา", "วัน/วันที่", "หมายเหตุ",
];

const DUTY_HEADER_ALIASES = {
  teacher:   ["รหัสครู/ชื่อครู", "รหัสครู", "ชื่อครู", "ครู", "teacher", "name"],
  location:  ["สถานที่/จุดปฏิบัติหน้าที่", "สถานที่", "จุดปฏิบัติหน้าที่", "จุดเวร", "location"],
  time_slot: ["ช่วงเวลา", "เวลา", "time", "time_slot"],
  duty_date: ["วัน/วันที่", "วัน", "วันที่", "date", "day"],
  notes:     ["หมายเหตุ", "note", "notes"],
};

function isDutyHeaderRow(cells) {
  return (cells ?? []).some((c) =>
    DUTY_HEADER_ALIASES.teacher.some((a) => (c ?? "").trim().toLowerCase() === a));
}

function mapDutyHeaderIndexes(headers) {
  const norm = (s) => (s ?? "").trim().toLowerCase();
  const out = {};
  // exact-match pass first so "วัน" doesn't steal "วัน/วันที่"'s index and
  // "ครู" doesn't steal "รหัสครู/ชื่อครู"'s (same trick as activities)
  Object.keys(DUTY_HEADER_ALIASES).forEach((key) => {
    let i = headers.findIndex((h) =>
      DUTY_HEADER_ALIASES[key].some((a) => norm(h) === a));
    if (i < 0) i = headers.findIndex((h) =>
      DUTY_HEADER_ALIASES[key].some((a) => norm(h).includes(a)));
    out[key] = i >= 0 ? i : undefined;
  });
  return out;
}

/** Thai day name / YYYY-MM-DD → 1-7 (null = undetermined). "วันจันทร์"→1,
 *  "2026-10-26"→1 (date → weekday). Reuses dayFromLabel for names. */
function dutyDayFromText(v) {
  const s = String(v ?? "").trim();
  if (!s) return null;
  const named = dayFromLabel(s);
  if (named != null) return named;
  const m = /^(\d{4})-(\d{1,2})-(\d{1,2})$/.exec(s);
  if (m) {
    const d = new Date(+m[1], +m[2] - 1, +m[3]);
    if (!Number.isNaN(d.getTime())) {
      const w = d.getDay();
      return w === 0 ? 7 : w;
    }
  }
  return null;
}

function dutyRowFromCells(cells) {
  const f = (cells ?? []).map((c) => String(c ?? "").trim());
  if (!f[0] && !f[1]) return null;
  const [teacherT, location, time_slot, duty_date, notes] = f;
  // col 1 may be "K001", "K001 · สมชาย ใจดี", or "สมชาย ใจดี" — split code/name
  const sep = teacherT.split(/\s*[·|]\s*/);
  const codeTok = sep[0] && /^[A-Za-z0-9][A-Za-z0-9._-]*$/.test(sep[0]) ? sep[0] : "";
  const nameTok = codeTok ? sep.slice(1).join(" ").trim() : teacherT;
  const { first_name, last_name } = splitThaiFullName(nameTok);
  const rawDate = duty_date ?? "";
  return {
    teacher_code: codeTok || null,
    teacher_name: nameTok || null,
    first_name, last_name,                     // keeps name split for enrich
    location: location ?? "",
    time_slot: time_slot ?? "",
    duty_date: rawDate,
    day: dutyDayFromText(rawDate),
    notes: notes ?? "",
  };
}

function dutyRowFromMapped(cells, idx) {
  const get = (k) => (idx[k] === undefined ? "" : String(cells[idx[k]] ?? "").trim());
  return dutyRowFromCells([get("teacher"), get("location"), get("time_slot"), get("duty_date"), get("notes")]);
}

/** parse text (TSV/CSV) of the 5-col duty template — header-aware. */
function parseDutyCsv(text) {
  const lines = (text ?? "").split(/\r?\n/).filter((l) => l.trim());
  const cellRows = lines.map((l) =>
    (l.includes("\t") ? l.split("\t") : l.split(",")).map((c) => c.trim()));
  if (!cellRows.length) return [];
  let start = 0, idx = null;
  if (isDutyHeaderRow(cellRows[0])) { idx = mapDutyHeaderIndexes(cellRows[0]); start = 1; }
  const rows = [];
  for (let i = start; i < cellRows.length; i++) {
    const r = idx ? dutyRowFromMapped(cellRows[i], idx) : dutyRowFromCells(cellRows[i]);
    if (r) rows.push(r);
  }
  return rows;
}

/** SheetJS sheet_to_json(header:1) → same shape as parseDutyCsv. */
function parseDutyAoa(aoa) {
  if (!aoa?.length) return [];
  const rows = aoa.map((r) => (r ?? []).map((c) => String(c ?? "").trim()));
  let start = 0, idx = null;
  if (isDutyHeaderRow(rows[0])) { idx = mapDutyHeaderIndexes(rows[0]); start = 1; }
  const out = [];
  for (let i = start; i < rows.length; i++) {
    if (rows[i].every((x) => !x)) continue;
    const r = idx ? dutyRowFromMapped(rows[i], idx) : dutyRowFromCells(rows[i]);
    if (r) out.push(r);
  }
  return out;
}

/** map pasted/imported duty rows onto the teacher roster — mirrors
 *  enrichRowsFromMaster: code match → fill name (+vice versa); name match is
 *  title-aware. Unmatched rows get _errs so the preview can flag them. */
function enrichDutyRowsFromMaster(rows) {
  const tByCode = new Map(), tByName = new Map();
  for (const t of teachers) {
    if (!t.is_active) continue;
    if (t.teacher_code) tByCode.set(t.teacher_code.trim().toLowerCase(), t);
    const p = splitThaiFullName(t.full_name);
    const key = `${p.first_name} ${p.last_name}`.trim().toLowerCase();
    if (key) tByName.set(key, t);
  }
  for (const r of rows) {
    let t = r.teacher_code ? tByCode.get(r.teacher_code.trim().toLowerCase()) : null;
    if (!t) {
      const key = `${r.first_name ?? ""} ${r.last_name ?? ""}`.trim().toLowerCase()
        || (r.teacher_name ?? "").trim().toLowerCase();
      if (key) t = tByName.get(key) ?? null;
    }
    if (t) {
      const p = splitThaiFullName(t.full_name);
      if (!r.teacher_code) r.teacher_code = t.teacher_code;
      r.teacher_name = t.full_name;              // canonical display name
      if (!r.first_name && p.first_name) r.first_name = p.first_name;
      if (!r.last_name && p.last_name) r.last_name = p.last_name;
      r._matched = true;
    } else if (r.teacher_code || r.teacher_name) {
      r._matched = false;
      (r._errs ??= []).push(`ไม่พบครูในระบบ: ${r.teacher_code ?? r.teacher_name}`);
    }
  }
  return rows;
}

function dutyTemplateAoa() {
  return [
    [...DUTY_GRID_HEADERS],
    ["K001", "ประตูหน้าโรงเรียน (จุด 1)", "เช้า (07:00 - 08:00)", "จันทร์", ""],
    ["T041", "โรงอาหาร", "กลางวัน (11:30 - 12:30)", "จันทร์", "เสริมเวรกลางวัน"],
  ];
}

// ══════════════════════════ seed database ══════════════════════════════════
// Schools — school 2 stays empty to exercise empty states.
const schools = [
  { id: "sch-1", name: "โรงเรียนทดสอบ วิทยาคม" },
  { id: "sch-2", name: "โรงเรียนบ้านหนองบัว" },
];

// teachers — TeacherRosterItem shape
const teachers = [
  { id: "t-001", teacher_code: "K001", employee_id: "EMP-001", title: "นาย",
    first_name: "สมชาย", last_name: "ใจดี", full_name: "นายสมชาย ใจดี",
    email: "somchai@school.ac.th", department: "คณิตศาสตร์", program_type: "regular",
    academic_rank: "ครู คศ.1", academic_roles: ["หัวหน้ากลุ่มสาระ"], status: "active",
    homeroom_classrooms: ["ป.4/1"], is_active: true },
  { id: "t-002", teacher_code: "T041", employee_id: null, title: "นางสาว",
    first_name: "สมหญิง", last_name: "รักดี", full_name: "นางสาวสมหญิง รักดี",
    email: "somying@school.ac.th", department: "ภาษาไทย", program_type: "mep",
    academic_rank: "ครูผู้ช่วย", academic_roles: [], status: "active",
    homeroom_classrooms: ["ป.1/1"], is_active: true },
  { id: "t-003", teacher_code: "T042", employee_id: null, title: "อ.",
    first_name: "Dono", last_name: "Meko", full_name: "Dono Meko",
    email: null, department: "วิทยาศาสตร์", program_type: "regular",
    academic_rank: null, academic_roles: [], status: "active",
    homeroom_classrooms: [], is_active: true },
  { id: "t-004", teacher_code: "T043", employee_id: null, title: "นางสาว",
    first_name: "ลลิล", last_name: "สดใส", full_name: "นางสาวลลิล สดใส",
    email: "lil@school.ac.th", department: "สังคมศึกษา ศาสนาและวัฒนธรรม",
    program_type: "regular", academic_rank: "ครู คศ.2", academic_roles: [],
    status: "active", homeroom_classrooms: ["ม.1/1"], is_active: true },
  { id: "t-005", teacher_code: "K002", employee_id: "EMP-002", title: "นาย",
    first_name: "วิชัย", last_name: "พูนสุข", full_name: "นายวิชัย พูนสุข",
    email: "wichai@school.ac.th", department: "ภาษาต่างประเทศ", program_type: "ep",
    academic_rank: "ครู คศ.3", academic_roles: ["ครูแนะแนว"], status: "on_leave",
    homeroom_classrooms: [], is_active: true },
  { id: "t-006", teacher_code: "K003", employee_id: null, title: "นาง",
    first_name: "ศิริพร", last_name: "แก้วดี", full_name: "นางศิริพร แก้วดี",
    email: "siri@school.ac.th", department: "สุขศึกษาและพลศึกษา", program_type: "regular",
    academic_rank: "ครูชำนาญการพิเศษ", academic_roles: ["ครูเวรประจำวัน"],
    status: "seconded", homeroom_classrooms: [], is_active: true },
  { id: "t-007", teacher_code: null, employee_id: null, title: "นางสาว",
    first_name: "อรทัย", last_name: "มั่งมี", full_name: "นางสาวอรทัย มั่งมี",
    email: null, department: "การงานอาชีพ", program_type: "regular",
    academic_rank: null, academic_roles: [], status: "active",
    homeroom_classrooms: [], is_active: true },
  { id: "t-008", teacher_code: "K004", employee_id: null, title: "นางสาว",
    first_name: "นภัสสร", last_name: "ชื่นบาน", full_name: "นางสาวนภัสสร ชื่นบาน",
    email: null, department: "ศิลปะ", program_type: "regular",
    academic_rank: null, academic_roles: [], status: "active",
    homeroom_classrooms: [], is_active: false },
];

// school_subjects — SchoolSubject shape
const subjects = [
  { id: "s-001", name: "คณิตศาสตร์", subject_code: "ค11101",
    subject_area: "คณิตศาสตร์", grade_levels: [1], auto_created: false,
    is_active: true, card_count: 2,
    teachers: [{ id: "t-001", teacher_code: "K001", first_name: "สมชาย", last_name: "ใจดี" }] },
  { id: "s-002", name: "คณิตศาสตร์", subject_code: "ค12101",
    subject_area: "คณิตศาสตร์", grade_levels: [2], auto_created: false,
    is_active: true, card_count: 1,
    teachers: [{ id: "t-001", teacher_code: "K001", first_name: "สมชาย", last_name: "ใจดี" }] },
  { id: "s-003", name: "คณิตศาสตร์", subject_code: "ค13101",
    subject_area: "คณิตศาสตร์", grade_levels: [3], auto_created: false,
    is_active: true, card_count: 0, teachers: [] },
  { id: "s-004", name: "ภาษาไทย", subject_code: "ท11101",
    subject_area: "ภาษาไทย", grade_levels: [1], auto_created: false,
    is_active: true, card_count: 1,
    teachers: [{ id: "t-002", teacher_code: "T041", first_name: "สมหญิง", last_name: "รักดี" }] },
  { id: "s-005", name: "วิทยาศาสตร์", subject_code: "ค21101",
    subject_area: "วิทยาศาสตร์และเทคโนโลยี", grade_levels: [1], tags: ["Gifted"],
    auto_created: true, is_active: true, card_count: 0,
    teachers: [{ id: "t-003", teacher_code: "T042", first_name: "Dono", last_name: "Meko" }] },
  { id: "s-006", name: "ภาษาอังกฤษ", subject_code: "SUBJ-001",
    subject_area: "ภาษาต่างประเทศ", grade_levels: [1, 2], tags: ["MEP", "สองภาษา"], auto_created: true,
    is_active: true, card_count: 0,
    teachers: [{ id: "t-005", teacher_code: "K002", first_name: "วิชัย", last_name: "พูนสุข" }] },
  { id: "s-007", name: "สังคมศึกษา", subject_code: "ส11101",
    subject_area: "สังคมศึกษา ศาสนา และวัฒนธรรม", grade_levels: [3],
    auto_created: false, is_active: true, card_count: 0,
    teachers: [{ id: "t-004", teacher_code: "T043", first_name: "ลลิล", last_name: "สดใส" }] },
  { id: "s-008", name: "สุขศึกษา", subject_code: null,
    subject_area: "สุขศึกษาและพลศึกษา", grade_levels: [], auto_created: true,
    is_active: true, card_count: 0, teachers: [] },
];

// school_rooms — SchoolRoom shape (contract v2): the single room registry.
// v2.5: room_code + building + floor + previous_names[] seeded for demo.
let roomSeq = 0;
function mkRoom(name, type, opts = {}) {
  const level = gradeLevelFromRoomName(name);
  roomSeq += 1;
  return {
    id: `r-${String(roomSeq).padStart(3, "0")}`,
    name, room_code: opts.room_code ?? null,
    room_type: type ?? (level ? "homeroom" : "special"),
    band: level ? gradeBandFromClassroom(name) : null,
    grade_level: level,
    building: opts.building ?? null, floor: opts.floor ?? null,
    previous_names: opts.previous_names ?? [],
    auto_created: false, is_active: true, tags: opts.tags ?? [], extra: {},
  };
}
const rooms = [
  // อาคาร 1 — ห้องเรียนประจำชั้นประถม (ชั้นตามระดับชั้น)
  mkRoom("ป.1/1", null, { room_code: "R101", building: "อาคาร 1", floor: "1" }),
  mkRoom("ป.1/2", null, { room_code: "R102", building: "อาคาร 1", floor: "1" }),
  mkRoom("ป.1/3", null, { room_code: "R103", building: "อาคาร 1", floor: "1" }),
  mkRoom("ป.2/1", null, { room_code: "R201", building: "อาคาร 1", floor: "2" }),
  mkRoom("ป.2/2", null, { room_code: "R202", building: "อาคาร 1", floor: "2" }),
  mkRoom("ป.3/1", null, { room_code: "R301", building: "อาคาร 1", floor: "3" }),
  mkRoom("ป.3/2", null, { room_code: "R302", building: "อาคาร 1", floor: "3" }),
  mkRoom("ป.4/1", null, { room_code: "R401", building: "อาคาร 1", floor: "4" }),
  mkRoom("ป.4/2", null, { room_code: "R402", building: "อาคาร 1", floor: "4",
    previous_names: [{ name: "ป.4/3", changed_at: "2026-05-20T09:00:00", academic_year: "2568", term: "2" }] }),
  mkRoom("ป.5/1", null, { room_code: "R501", building: "อาคาร 1", floor: "5" }),
  mkRoom("ป.5/2", null, { room_code: "R502", building: "อาคาร 1", floor: "5" }),
  mkRoom("ป.6/1", null, { room_code: "R601", building: "อาคาร 1", floor: "6" }),
  mkRoom("ป.6/2", null, { room_code: "R602", building: "อาคาร 1", floor: "6" }),
  // อาคาร 3 — ห้องเรียนประจำชั้นมัธยม
  mkRoom("ม.1/1", null, { room_code: "M101", building: "อาคาร 3", floor: "1", tags: ["MEP", "สองภาษา"] }),
  mkRoom("ม.1/2", null, { room_code: "M102", building: "อาคาร 3", floor: "1" }),
  mkRoom("ม.2/1", null, { room_code: "M201", building: "อาคาร 3", floor: "2" }),
  mkRoom("ม.2/2", null, { room_code: "M202", building: "อาคาร 3", floor: "2" }),
  mkRoom("ม.3/1", null, { room_code: "M301", building: "อาคาร 3", floor: "3" }),
  mkRoom("ม.3/2", null, { room_code: "M302", building: "อาคาร 3", floor: "3" }),
  mkRoom("ม.4/1", null, { room_code: "M401", building: "อาคาร 3", floor: "4", tags: ["Gifted", "วิทย์-คณิต"] }),
  mkRoom("ม.4/2", null, { room_code: "M402", building: "อาคาร 3", floor: "4" }),
  mkRoom("ม.5/1", null, { room_code: "M501", building: "อาคาร 3", floor: "5" }),
  mkRoom("ม.6/1", null, { room_code: "M601", building: "อาคาร 3", floor: "6" }),
  // ห้องปฏิบัติการ — อาคารวิทยาศาสตร์
  mkRoom("ห้องคอมพิวเตอร์", "lab", { room_code: "LAB01", building: "อาคารวิทยาศาสตร์", floor: "3" }),
  mkRoom("ห้องปฏิบัติการเคมี", "lab", { room_code: "LAB02", building: "อาคารวิทยาศาสตร์", floor: "3" }),
  mkRoom("ห้องปฏิบัติการฟิสิกส์", "lab", { room_code: "LAB03", building: "อาคารวิทยาศาสตร์", floor: "3" }),
  // ห้องพิเศษ/ส่วนกลาง — อาคาร 2
  mkRoom("ห้องดนตรี", "special", { room_code: "SP01", building: "อาคาร 2", floor: "2" }),
  mkRoom("ห้องศิลปะ", "special", { room_code: "SP02", building: "อาคาร 2", floor: "2" }),
  mkRoom("โถงอเนกประสงค์", "special", { room_code: "SP03", building: "อาคาร 2", floor: "1" }),
];

// special_activities — SpecialActivity shape (contract v2): fixed-period
// activities (ลูกเสือ/บูรณาการ/ศักยภาพ/อาชีพ) the timetable must respect.
const activities = [
  { id: "sp-001", name: "ลูกเสือ", band: "primary_low", day: 3,
    periods: [6], periods_count: 1, teacher_ids: ["t-001","t-002","t-003"],
    fixed_periods: true, auto_created: false, academic_year: "2569", term: "1", is_active: true },
  { id: "sp-002", name: "บูรณาการ", band: "primary_low", day: 5,
    periods: [6,7], periods_count: 2, teacher_ids: ["t-002","t-004","t-007"],
    fixed_periods: true, auto_created: false, academic_year: "2569", term: "1", is_active: true },
  { id: "sp-003", name: "ลูกเสือ", band: "primary_high", day: 3,
    periods: [1], periods_count: 1, teacher_ids: ["t-001","t-006"],
    fixed_periods: true, auto_created: false, academic_year: "2569", term: "1", is_active: true },
  { id: "sp-004", name: "บูรณาการ", band: "primary_high", day: 5,
    periods: [6,7], periods_count: 2, teacher_ids: ["t-004","t-008"],
    fixed_periods: true, auto_created: false, academic_year: "2569", term: "1", is_active: true },
  { id: "sp-005", name: "ศักยภาพ", band: "lower_secondary", day: 2,
    periods: [6,7], periods_count: 2, teacher_ids: ["t-003","t-005"], tags: ["Gifted"],
    fixed_periods: true, auto_created: false, academic_year: "2569", term: "1", is_active: true },
  { id: "sp-006", name: "อาชีพ", band: "upper_secondary", day: 5,
    periods: [5,6,7], periods_count: 3, teacher_ids: ["t-007"], tags: ["MEP"],
    fixed_periods: true, auto_created: false, academic_year: "2569", term: "1", is_active: true },
];

// duty roster — TeacherDuty shape (contract v6): term-scoped, teacher ↔
// location × time_slot × day. Seed covers the 2569/1 demo term.
// duty_locations — DutyLocation master registry (v6.1): {id, name,
// default_time_slot, order}. Ingestion auto-creates missing locations.
const duty_locations = [
  { id: "LOC-01", name: "ประตูหน้าโรงเรียน (จุด 1)", default_time_slot: "เช้า (07:00 - 08:00)",
    default_time_slots: ["เช้า (07:00 - 08:00)"], order: 1 },
  { id: "LOC-02", name: "โรงอาหาร", default_time_slot: "กลางวัน (11:30 - 12:30)",
    default_time_slots: ["กลางวัน (11:30 - 12:30)"], order: 2 },
  { id: "LOC-03", name: "สนามเด็กเล่น", default_time_slot: "เย็น (16:00 - 17:00)",
    default_time_slots: ["เย็น (16:00 - 17:00)"], order: 3 },
  { id: "LOC-04", name: "โถงอเนกประสงค์", default_time_slot: "เช้า (07:00 - 08:00)",
    default_time_slots: ["เช้า (07:00 - 08:00)"], order: 4 },
];
const duties = [
  { id: "DUTY-001", term_id: "2569/1", teacher_code: "K001", teacher_name: "นายสมชาย ใจดี",
    location: "ประตูหน้าโรงเรียน (จุด 1)", time_slot: "เช้า (07:00 - 08:00)",
    duty_date: "จันทร์", day: 1, notes: "", duty_type: "regular", is_active: true },
  { id: "DUTY-002", term_id: "2569/1", teacher_code: "T041", teacher_name: "นางสาวสมหญิง รักดี",
    location: "โรงอาหาร", time_slot: "กลางวัน (11:30 - 12:30)",
    duty_date: "จันทร์", day: 1, notes: "เสริมเวรกลางวัน", duty_type: "regular", is_active: true },
  { id: "DUTY-003", term_id: "2569/1", teacher_code: "T042", teacher_name: "Dono Meko",
    location: "ประตูหน้าโรงเรียน (จุด 2)", time_slot: "เช้า (07:00 - 08:00)",
    duty_date: "อังคาร", day: 2, notes: "", duty_type: "regular", is_active: true },
  { id: "DUTY-004", term_id: "2569/1", teacher_code: "T043", teacher_name: "นางสาวลลิล สดใส",
    location: "โรงอาหาร", time_slot: "กลางวัน (11:30 - 12:30)",
    duty_date: "อังคาร", day: 2, notes: "", duty_type: "regular", is_active: true },
  { id: "DUTY-005", term_id: "2569/1", teacher_code: "K002", teacher_name: "นายวิชัย พูนสุข",
    location: "สนามเด็กเล่น", time_slot: "เย็น (16:00 - 17:00)",
    duty_date: "พุธ", day: 3, notes: "", duty_type: "regular", is_active: true },
  { id: "DUTY-006", term_id: "2569/1", teacher_code: "K003", teacher_name: "นางศิริพร แก้วดี",
    location: "โถงอเนกประสงค์", time_slot: "เช้า (07:00 - 08:00)",
    duty_date: "พฤหัสบดี", day: 4, notes: "", duty_type: "regular", is_active: true },
];

// term assignments keyed by "year-term" — each value is TermAssignment[]
// (one object per teacher, with nested homeroom_assignments/subject_assignments)
function mkAssign(id, t, dept, prog, max, homerooms, subjects) {
  const total = subjects.reduce((s, x) => s + x.periods_per_week, 0);
  return {
    id, teacher_id: t.id, teacher_code: t.teacher_code,
    teacher_name: t.full_name, teacher_email: t.email,
    department: dept, program_type: prog, max_weekly_periods: max,
    homeroom_assignments: homerooms.map((h, i) => ({
      id: `${id}-h${i}`, classroom_id: roomByName(h)?.id ?? `c-${h}`,
      classroom_name: h, is_primary: i === 0,
    })),
    subject_assignments: subjects.map((s, i) => ({
      id: `${id}-s${i}`, subject_code: s.code, subject_name: s.name,
      classroom_id: roomByName(s.room)?.id ?? `c-${s.room}`,
      classroom_name: s.room,
      periods_per_week: s.periods, is_double_period: !!s.dbl,
      lab_classroom_id: s.lab ? (roomByName(s.lab)?.id ?? null) : null,
      lab_classroom_name: s.lab ?? null,
      secondary_teacher_id: s.co?.id ?? null, secondary_teacher_name: s.co?.full_name ?? null,
      secondary_teacher_names: s.co ? [s.co.full_name] : [],
    })),
    total_periods_assigned: total,
    workload_status: workloadStatusFor(total, max),
  };
}
const T = Object.fromEntries(teachers.map((t) => [t.id, t]));

const assignments = {
  "2569-1": [
    mkAssign("a-001", T["t-001"], "คณิตศาสตร์", "regular", 20, ["ป.4/1"], [
      { code: "ค11101", name: "คณิตศาสตร์พื้นฐาน", room: "ป.1/1", periods: 4 },
      { code: "ค12101", name: "คณิตศาสตร์พื้นฐาน", room: "ป.2/1", periods: 4 },
      { code: "ค11101", name: "คณิตศาสตร์เพิ่มเติม", room: "ป.1/2", periods: 4 },
    ]),
    mkAssign("a-002", T["t-002"], "ภาษาไทย", "mep", 20, ["ป.1/1"], [
      { code: "ท11101", name: "ภาษาไทย", room: "ป.1/1", periods: 6 },
      { code: "ท11101", name: "ภาษาไทย", room: "ป.1/2", periods: 6 },
      { code: "ท11101", name: "ภาษาไทยพื้นฐาน", room: "ป.1/3", periods: 5 },
    ]),
    mkAssign("a-003", T["t-003"], "วิทยาศาสตร์", "regular", 20, [], [
      { code: "ค21101", name: "วิทยาศาสตร์", room: "ป.1/1", periods: 4, co: T["t-001"] },
      { code: "ค21101", name: "วิทยาศาสตร์", room: "ป.2/1", periods: 4, dbl: true, lab: "ห้องปฏิบัติการเคมี" },
    ]),
    mkAssign("a-004", T["t-004"], "สังคมศึกษา ศาสนาและวัฒนธรรม", "regular", 20, ["ม.1/1"], [
      { code: "ส11101", name: "สังคมศึกษา", room: "ม.1/1", periods: 4 },
      { code: "ส11101", name: "สังคมศึกษา", room: "ม.1/2", periods: 4 },
      { code: "ส11101", name: "สังคมศึกษา", room: "ม.2/1", periods: 4 },
      { code: "ส11101", name: "สังคมศึกษา", room: "ม.2/2", periods: 4 },
      { code: "ส11101", name: "สังคมศึกษา", room: "ม.3/1", periods: 4 },
      { code: "ส11101", name: "สังคมศึกษา", room: "ม.3/2", periods: 4 },
    ]),
    mkAssign("a-006", T["t-006"], "สุขศึกษาและพลศึกษา", "regular", 20, [], [
      { code: "ท31104", name: "พลศึกษา", room: "ป.4/1", periods: 2 },
    ]),
    mkAssign("a-008", T["t-008"], "ศิลปะ", "regular", 20, [], [
      { code: "ท31101", name: "ศิลปะ", room: "ป.3/1", periods: 2 },
    ]),
  ],
  "2569-2": [],
  "2568-1": [
    mkAssign("a-old-001", T["t-001"], "คณิตศาสตร์", "regular", 20, ["ป.3/1"], [
      { code: "ค11101", name: "คณิตศาสตร์พื้นฐาน", room: "ป.1/1", periods: 5 },
    ]),
    mkAssign("a-old-002", T["t-002"], "ภาษาไทย", "mep", 20, ["ป.1/1"], [
      { code: "ท11101", name: "ภาษาไทย", room: "ป.1/1", periods: 8 },
    ]),
  ],
};

// prior revision copies for "เปิดดูเวอร์ชันนี้" (revision_no < latest)
const revisions = {
  "2569-1": {
    1: [mkAssign("a-001", T["t-001"], "คณิตศาสตร์", "regular", 20, ["ป.4/1"], [
      { code: "ค11101", name: "คณิตศาสตร์พื้นฐาน", room: "ป.1/1", periods: 4 },
    ]), mkAssign("a-002", T["t-002"], "ภาษาไทย", "mep", 20, ["ป.1/1"], [
      { code: "ท11101", name: "ภาษาไทย", room: "ป.1/1", periods: 6 },
    ])],
  },
};

// snapshots — TermSnapshot shape
const snapshots = [
  { academic_year: "2569", term: "1", revision_no: 2, label: "เทอม 1-2",
    teacher_count: 45, created_at: "2026-10-23T13:48:00",
    created_by_name: "ผู้ดูแลโรงเรียน", note: null },
  { academic_year: "2569", term: "1", revision_no: 1, label: "เทอม 1-1",
    teacher_count: 43, created_at: "2026-10-23T08:07:00",
    created_by_name: "ระบบ (นำเข้าเดิม)", note: "นำเข้าจาก Excel ครั้งแรก" },
  { academic_year: "2568", term: "2", revision_no: 1, label: "เทอม 2",
    teacher_count: 41, created_at: "2025-11-10T10:00:00",
    created_by_name: "ผู้ดูแลโรงเรียน", note: null },
  { academic_year: "2568", term: "1", revision_no: 1, label: "เทอม 1",
    teacher_count: 40, created_at: "2025-05-20T09:00:00",
    created_by_name: "ผู้ดูแลโรงเรียน", note: null },
];

// terms — SchoolTerm registry: the single source for the top-bar year/term
// dropdowns + CreateTermModal sources. New terms are appended by createTerm.
let termSeq = 0;
function mkTerm(academic_year, term) {
  termSeq += 1;
  return {
    id: `term-${termSeq}`, academic_year, term,
    created_at: "2025-05-01T00:00:00", created_by_name: "ระบบ (เริ่มต้น)",
  };
}
const terms = [
  mkTerm("2567", "1"), mkTerm("2567", "2"),
  mkTerm("2568", "1"), mkTerm("2568", "2"),
  mkTerm("2569", "1"), mkTerm("2569", "2"),
  mkTerm("2570", "1"), mkTerm("2570", "2"),
];

// ── id / code counters ─────────────────────────────────────────────────────
const counters = {
  teacher: 100,        // teacher id "t-###"
  assignment: 100,     // assignment id "a-###"
  subject: 100,        // subject id "s-###"
  room: roomSeq,       // continue after seed rooms (r-###)
  activity: 6,         // after seed sp-001..sp-006
  term: termSeq,       // continue after seed terms (term-#)
  teacherCode: 44,     // next T### (T041–T043 used, K-series separate)
  subjectCode: 3,      // next SUBJ-### (SUBJ-001, SUBJ-002 used)
  duty: 6,             // after seed DUTY-001..DUTY-006
  dutyLoc: 4,          // after seed LOC-01..LOC-04
};

function newTeacherId() { return `t-${++counters.teacher}`; }
function newAssignmentId() { return `a-${++counters.assignment}`; }
function newSubjectId() { return `s-${++counters.subject}`; }
function newRoomId() { return `r-${String(++counters.room).padStart(3, "0")}`; }
function newActivityId() { return `sp-${++counters.activity}`; }
function newTermId() { return `term-${++counters.term}`; }
function generateTeacherCode() { return `T${String(++counters.teacherCode).padStart(3, "0")}`; }
function generateSubjectCode() { return `SUBJ-${String(++counters.subjectCode).padStart(3, "0")}`; }
function newDutyId() { return `DUTY-${String(++counters.duty).padStart(3, "0")}`; }
function newDutyLocationId() { return `LOC-${String(++counters.dutyLoc).padStart(2, "0")}`; }

// ── exports ────────────────────────────────────────────────────────────────
window.MockDB = {
  schools, teachers, subjects, rooms, activities, duties, duty_locations,
  assignments, revisions, snapshots, terms,
  newTeacherId, newAssignmentId, newSubjectId, newRoomId, newActivityId,
  newTermId, generateTeacherCode, generateSubjectCode, newDutyId, newDutyLocationId,
};
window.KruData = {
  STAFF_GRID_HEADERS, STAFF_GRID_HEADERS_COMPACT,
  PROGRAM_TYPES, PROGRAM_TYPE_LABELS, WORKLOAD_LABELS, DEFAULT_MAX_WEEKLY_PERIODS,
  STATUS_OPTIONS, TEACHER_STATUS_LABELS, TITLE_OPTIONS, ROLE_SUGGESTIONS, RANK_SUGGESTIONS,
  SUBJECT_AREAS_TH, GRADE_LEVEL_OPTIONS, gradeLevelLabel,
  ROOM_TYPES, ROOM_TYPE_LABELS, DAY_LABELS, DAY_OPTIONS, BAND_ORDER,
  GRADE_BAND_FULL_LABELS,
  splitThaiFullName, isHeaderRow, mapHeaderIndexes, rowsFromMappedCells,
  parseStaffTsv, parseSheetAoa, mapSubjectToDepartment, validateStaffRow,
  computeWorkloadTotals, staffTemplateAoa, enrichRowsFromMaster, splitCodeList,
  GRADE_BAND_LABELS, gradeBandFromClassroom,
  workloadStatusFor, teacherGroupKey, groupRowsByTeacher,
  computeDraftTotal, draftRowIsComplete, draftRowIsEmpty,
  gradeLevelFromRoomName, bandOfRoom, roomByName, roomById, roomTypeFromName,
  roomTypeFromLabel, roomFromRow, roomTemplateAoa, parseRoomCsv, parseRoomAoa,
  buildRoomFromName, roomSuggestions, allRoomTags, allSubjectTags, allActivityTags,
  dayLabel, activityLabel,
  dayFromLabel, periodsFromText, bandFromBandText, teacherNamesFromText,
  parseActivityCsv, parseActivityAoa, activityTemplateAoa,
  parseSubjectCsv, parseSubjectAoa, subjectTemplateAoa, levelsFromGradeText,
  normalizeSubjectArea, unstaffedSubjectsByDept,
  DUTY_GRID_HEADERS, DUTY_HEADER_ALIASES, isDutyHeaderRow, mapDutyHeaderIndexes,
  dutyDayFromText, parseDutyCsv, parseDutyAoa, dutyTemplateAoa,
  enrichDutyRowsFromMaster,
};
})();
