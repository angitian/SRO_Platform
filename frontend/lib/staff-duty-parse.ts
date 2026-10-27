// ตารางครูเวร (teacher duty roster) — XLSX/CSV parser
// Port จาก prototype mock-data.js (parseDutyAoa/parseDutyCsv/dutyTemplateAoa).
// Output feeds kruApi.bulkCreateStaffDuties → POST /kru/staff/duties/bulk.
import { splitThaiFullName } from "./staff-tsv";
import { dayFromLabel } from "./staff-activities-parse";

export interface DutyImportRow {
  teacher_code?: string | null;
  teacher_name?: string | null;
  first_name?: string | null;
  last_name?: string | null;
  location?: string | null;
  time_slot?: string | null;
  duty_date?: string | null;
  day?: number | null;
  notes?: string | null;
  _matched?: boolean;
  _errs?: string[];
  _dup?: boolean;
}

export interface DutyRosterTeacher {
  teacher_code?: string | null;
  full_name?: string | null;
  is_active?: boolean | null;
}

export const DUTY_GRID_HEADERS = [
  "รหัสครู/ชื่อครู",
  "สถานที่/จุดปฏิบัติหน้าที่",
  "ช่วงเวลา",
  "วัน/วันที่",
  "หมายเหตุ",
] as const;

const DUTY_HEADER_ALIASES: Record<string, string[]> = {
  teacher: ["รหัสครู/ชื่อครู", "รหัสครู", "ชื่อครู", "ครู", "teacher", "name"],
  location: ["สถานที่/จุดปฏิบัติหน้าที่", "สถานที่", "จุดปฏิบัติหน้าที่", "จุดเวร", "location"],
  time_slot: ["ช่วงเวลา", "เวลา", "time", "time_slot"],
  duty_date: ["วัน/วันที่", "วัน", "วันที่", "date", "day"],
  notes: ["หมายเหตุ", "note", "notes"],
};

const norm = (s: unknown) => String(s ?? "").trim().toLowerCase();

function isDutyHeaderRow(cells: string[]): boolean {
  return cells.some((c) =>
    DUTY_HEADER_ALIASES.teacher!.some((a) => norm(c) === a));
}

function mapDutyHeaderIndexes(headers: string[]): Record<string, number | undefined> {
  const out: Record<string, number | undefined> = {};
  // exact-match pass first so "วัน" doesn't steal "วัน/วันที่"'s index and
  // "ครู" doesn't steal "รหัสครู/ชื่อครู"'s (same trick as activities)
  for (const key of Object.keys(DUTY_HEADER_ALIASES)) {
    const aliases = DUTY_HEADER_ALIASES[key]!;
    let i = headers.findIndex((h) => aliases.some((a) => norm(h) === a));
    if (i < 0) i = headers.findIndex((h) => aliases.some((a) => norm(h).includes(a)));
    out[key] = i >= 0 ? i : undefined;
  }
  return out;
}

/** Thai day name / YYYY-MM-DD → 1-7 (null = undetermined). */
export function dutyDayFromText(v: unknown): number | null {
  const s = String(v ?? "").trim();
  if (!s) return null;
  const named = dayFromLabel(s);
  if (named != null) return named;
  const m = /^(\d{4})-(\d{1,2})-(\d{1,2})$/.exec(s);
  if (m) {
    const d = new Date(+m[1]!, +m[2]! - 1, +m[3]!);
    if (!Number.isNaN(d.getTime())) {
      const w = d.getDay();
      return w === 0 ? 7 : w;
    }
  }
  return null;
}

export function dutyDayLabel(day: number | null | undefined): string {
  const L: Record<number, string> = {
    1: "จันทร์", 2: "อังคาร", 3: "พุธ", 4: "พฤหัส", 5: "ศุกร์", 6: "เสาร์", 7: "อาทิตย์",
  };
  return day ? L[day] ?? "?" : "—";
}

function dutyRowFromCells(cells: string[]): DutyImportRow | null {
  const f = (cells ?? []).map((c) => String(c ?? "").trim());
  if (!f[0] && !f[1]) return null;
  const [teacherT, location, time_slot, duty_date, notes] = f;
  // col 1 may be "K001", "K001 · สมชาย ใจดี", or "สมชาย ใจดี" — split code/name
  const sep = (teacherT ?? "").split(/\s*[·|]\s*/);
  const first = sep[0] ?? "";
  const codeTok = first && /^[A-Za-z0-9][A-Za-z0-9._-]*$/.test(first) ? first : "";
  const nameTok = codeTok ? sep.slice(1).join(" ").trim() : (teacherT ?? "");
  const { first_name, last_name } = splitThaiFullName(nameTok);
  const rawDate = duty_date ?? "";
  return {
    teacher_code: codeTok || null,
    teacher_name: nameTok || null,
    first_name,
    last_name,
    location: location ?? "",
    time_slot: time_slot ?? "",
    duty_date: rawDate,
    day: dutyDayFromText(rawDate),
    notes: notes ?? "",
  };
}

function dutyRowFromMapped(cells: string[], idx: Record<string, number | undefined>): DutyImportRow | null {
  const get = (k: string) => (idx[k] === undefined ? "" : String(cells[idx[k]!] ?? "").trim());
  return dutyRowFromCells([get("teacher"), get("location"), get("time_slot"), get("duty_date"), get("notes")]);
}

/** CSV/TSV text → duty rows (header-aware). */
export function parseDutyCsv(text: string): DutyImportRow[] {
  const lines = (text ?? "").split(/\r?\n/).filter((l) => l.trim());
  const cellRows = lines.map((l) =>
    (l.includes("\t") ? l.split("\t") : l.split(",")).map((c) => c.trim()));
  if (!cellRows.length) return [];
  let start = 0;
  let idx: Record<string, number | undefined> | null = null;
  const hdr = cellRows[0];
  if (hdr && isDutyHeaderRow(hdr)) { idx = mapDutyHeaderIndexes(hdr); start = 1; }
  const rows: DutyImportRow[] = [];
  for (let i = start; i < cellRows.length; i++) {
    const row = cellRows[i];
    if (!row) continue;
    const r = idx ? dutyRowFromMapped(row, idx) : dutyRowFromCells(row);
    if (r) rows.push(r);
  }
  return rows;
}

/** SheetJS sheet_to_json(header:1) aoa → duty rows. */
export function parseDutyAoa(aoa: unknown[][]): DutyImportRow[] {
  if (!aoa?.length) return [];
  const rows = aoa.map((r) => (r ?? []).map((c) => String(c ?? "").trim()));
  let start = 0;
  let idx: Record<string, number | undefined> | null = null;
  const hdr = rows[0];
  if (hdr && isDutyHeaderRow(hdr)) { idx = mapDutyHeaderIndexes(hdr); start = 1; }
  const out: DutyImportRow[] = [];
  for (let i = start; i < rows.length; i++) {
    const row = rows[i];
    if (!row || row.every((x) => !x)) continue;
    const r = idx ? dutyRowFromMapped(row, idx) : dutyRowFromCells(row);
    if (r) out.push(r);
  }
  return out;
}

/** Map imported rows onto the teacher roster — code match → fill name (+vice
 *  versa); unmatched rows get _errs so the preview can flag them. */
export function enrichDutyRowsFromRoster(
  rows: DutyImportRow[],
  roster: DutyRosterTeacher[],
): DutyImportRow[] {
  const tByCode = new Map<string, DutyRosterTeacher>();
  const tByName = new Map<string, DutyRosterTeacher>();
  for (const t of roster) {
    if (t.is_active === false) continue;
    if (t.teacher_code) tByCode.set(t.teacher_code.trim().toLowerCase(), t);
    const p = splitThaiFullName(t.full_name ?? "");
    const key = `${p.first_name} ${p.last_name}`.trim().toLowerCase();
    if (key) tByName.set(key, t);
  }
  for (const r of rows) {
    let t = r.teacher_code ? tByCode.get(r.teacher_code.trim().toLowerCase()) : undefined;
    if (!t) {
      const key = `${r.first_name ?? ""} ${r.last_name ?? ""}`.trim().toLowerCase()
        || (r.teacher_name ?? "").trim().toLowerCase();
      if (key) t = tByName.get(key);
    }
    if (t) {
      const p = splitThaiFullName(t.full_name ?? "");
      if (!r.teacher_code) r.teacher_code = t.teacher_code;
      r.teacher_name = t.full_name;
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

/** Flag _errs (missing fields, dup in file, dup vs existing duties) for preview. */
export function markDutyRows(
  rows: DutyImportRow[],
  existing: Array<{ teacher_code?: string | null; location?: string | null; time_slot?: string | null; day?: number | null }>,
): DutyImportRow[] {
  const seen = new Set<string>();
  for (const r of rows) {
    r._errs = r._errs ?? [];
    r._dup = false;
    if (!r.location?.trim()) r._errs.push("ไม่มีสถานที่");
    if (!r._matched && !r.teacher_code?.trim() && !r.teacher_name?.trim())
      r._errs.push("ไม่มีครู");
    const k = `${(r.teacher_code ?? "").toLowerCase()}|${(r.location ?? "").toLowerCase()}|${(r.time_slot ?? "").toLowerCase()}|${r.day ?? ""}`;
    if (!r._errs.length) {
      if (seen.has(k)) r._errs.push("ซ้ำในไฟล์");
      else {
        seen.add(k);
        if (existing.some((d) =>
          (d.teacher_code ?? "").toLowerCase() === (r.teacher_code ?? "").toLowerCase()
          && (d.location ?? "").toLowerCase() === (r.location ?? "").toLowerCase()
          && (d.time_slot ?? "").toLowerCase() === (r.time_slot ?? "").toLowerCase()
          && d.day === r.day)) r._dup = true;
      }
    }
  }
  return rows;
}

/** AOA for the Excel template (header + example rows) — SheetJS writeFile. */
export function dutyTemplateAoa(): (string | number)[][] {
  return [
    [...DUTY_GRID_HEADERS],
    ["K001", "ประตูหน้าโรงเรียน (จุด 1)", "เช้า (07:00 - 08:00)", "จันทร์", ""],
    ["T041", "โรงอาหาร", "กลางวัน (11:30 - 12:30)", "จันทร์", "เสริมเวรกลางวัน"],
  ];
}
