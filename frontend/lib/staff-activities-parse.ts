// กิจกรรมพิเศษ & คาบล็อก — XLSX/CSV parser (port จาก prototype mock-data.js
// parseActivityAoa/parseActivityCsv). Output feeds kruApi.saveStaffActivity.
import { GradeBand } from "./staff-tsv";

export interface ActivityImportRow {
  name: string;
  band?: GradeBand | null;
  day?: number | null;
  periods?: number[] | null;
  teacher?: string | null;        // ชื่อครูเดียว (backward-compat)
  teacher_names?: string[];       // ครูหลายคน (คั่นจุลภาค) — resolve ฝั่ง backend
}

/** split ชื่อครูหลายคน — "ลลิล, สุรีรัตน์" → ["ลลิล","สุรีรัตน์"] */
function splitTeacherNames(v: unknown): string[] {
  const s = String(v ?? "").trim();
  if (!s) return [];
  return s.split(/[,،;、/]| และ /).map((x) => x.trim()).filter(Boolean);
}

const DAY_LABELS: Record<number, string> = {
  1: "จันทร์", 2: "อังคาร", 3: "พุธ", 4: "พฤหัส", 5: "ศุกร์", 6: "เสาร์", 7: "อาทิตย์",
};

const ACTIVITY_HEADER_ALIASES: Record<string, string[]> = {
  name: ["ชื่อกิจกรรม", "กิจกรรม", "activity", "name"],
  band: ["ช่วงชั้น", "ห้อง", "band", "grade"],
  day: ["วัน", "day"],
  periods: ["คาบ", "periods", "period"],
  teacher: ["ครูผู้สอน", "ครู", "ชื่อครู", "teacher"],
};

const norm = (s: unknown) => String(s ?? "").trim().toLowerCase();

function isActivityHeaderRow(cells: string[]): boolean {
  const nameAliases = ACTIVITY_HEADER_ALIASES["name"] ?? [];
  return cells.some((c) => nameAliases.some((a) => norm(c) === a));
}

function mapActivityHeaderIndexes(headers: string[]): Record<string, number | undefined> {
  const out: Record<string, number | undefined> = {};
  for (const key of Object.keys(ACTIVITY_HEADER_ALIASES)) {
    const aliases = ACTIVITY_HEADER_ALIASES[key] ?? [];
    let i = headers.findIndex((h) => aliases.some((a) => norm(h) === a));
    if (i < 0) i = headers.findIndex((h) => aliases.some((a) => norm(h).includes(a)));
    out[key] = i >= 0 ? i : undefined;
  }
  return out;
}

/** "พุธ"→3 · "วันศุกร์"→5 · "4"→4 · "ศ"→5 */
export function dayFromLabel(v: unknown): number | null {
  const s = String(v ?? "").trim().replace(/^วัน/, "").replace(/\./g, "");
  if (!s) return null;
  const n = parseInt(s, 10);
  if (n >= 1 && n <= 7) return n;
  for (const [d, label] of Object.entries(DAY_LABELS))
    if (label === s || label.startsWith(s)) return +d;
  const ABBREV: Record<string, number> = {
    จัน: 1, อัง: 2, "อ": 2, พุ: 3, พฤ: 4, ศุก: 5, "ศ": 5, เสา: 6, "ส": 6, อาท: 7, "อา": 7,
  };
  return ABBREV[s] ?? null;
}

/** "6,7" → [6,7] · "6-7" → [6,7] · "6" → [6] */
function periodsFromText(v: unknown): number[] {
  const s = String(v ?? "").trim();
  if (!s) return [];
  if (/^\d+\s*[-–]\s*\d+$/.test(s)) {
    const [a, b] = s.split(/[-–]/).map((x) => parseInt(x.trim(), 10)) as [number, number];
    const out: number[] = [];
    for (let p = Math.min(a, b); p <= Math.max(a, b); p++) out.push(p);
    return out;
  }
  return s
    .split(/[,;\s]+/)
    .map((x) => parseInt(x, 10))
    .filter((n) => !isNaN(n) && n > 0);
}

/** "ป.1,ป.2,ป.3" → primary_low · "ม.4-6" → upper_secondary · "ห้องคอม" → null */
function bandFromBandText(v: unknown): GradeBand | null {
  const s = String(v ?? "").trim();
  if (!s) return null;
  const nums = (s.match(/\d+/g) ?? []).map((x) => parseInt(x, 10));
  if (!nums.length) return null;
  const mx = Math.max(...nums);
  const mn = Math.min(...nums);
  if (/ป|ประถม/i.test(s) || (mn >= 1 && mx <= 6 && !/ม/i.test(s))) {
    return mx <= 3 ? "primary_low" : "primary_high";
  }
  if (/ม|มัธยม/i.test(s)) return mx <= 3 ? "lower_secondary" : "upper_secondary";
  return null;
}

function rowFromCells(cells: string[]): ActivityImportRow | null {
  const f = cells.map((c) => String(c ?? "").trim());
  if (!f[0]) return null;
  return {
    name: f[0],
    band: bandFromBandText(f[1]),
    day: dayFromLabel(f[2]),
    periods: periodsFromText(f[3]) || null,
    teacher: f[4] || null,
    teacher_names: splitTeacherNames(f[4]),
  };
}

function rowFromMapped(cells: string[], idx: Record<string, number | undefined>): ActivityImportRow | null {
  const get = (k: string) => (idx[k] != null ? cells[idx[k]!] : undefined);
  const name = String(get("name") ?? "").trim();
  if (!name) return null;
  return {
    name,
    band: bandFromBandText(get("band")),
    day: dayFromLabel(get("day")),
    periods: periodsFromText(get("periods")) || null,
    teacher: String(get("teacher") ?? "").trim() || null,
    teacher_names: splitTeacherNames(get("teacher")),
  };
}

/** CSV/TSV text → activity rows (header optional). */
export function parseActivityCsv(text: string): ActivityImportRow[] {
  const lines = (text ?? "").split(/\r?\n/).filter((l) => l.trim());
  const cellRows = lines.map((l) =>
    (l.includes("\t") ? l.split("\t") : l.split(",")).map((c) => c.trim()));
  if (!cellRows.length) return [];
  let start = 0;
  let idx: Record<string, number | undefined> | null = null;
  const hdr = cellRows[0];
  if (hdr && isActivityHeaderRow(hdr)) { idx = mapActivityHeaderIndexes(hdr); start = 1; }
  const rows: ActivityImportRow[] = [];
  for (let i = start; i < cellRows.length; i++) {
    const row = cellRows[i];
    if (!row) continue;
    const r = idx ? rowFromMapped(row, idx) : rowFromCells(row);
    if (r?.name) rows.push(r);
  }
  return rows;
}

/** SheetJS sheet_to_json(header:1) aoa → activity rows. */
export function parseActivityAoa(aoa: unknown[][]): ActivityImportRow[] {
  if (!aoa?.length) return [];
  const rows = aoa.map((r) => (r ?? []).map((c) => String(c ?? "").trim()));
  let start = 0;
  let idx: Record<string, number | undefined> | null = null;
  const hdr = rows[0];
  if (hdr && isActivityHeaderRow(hdr)) { idx = mapActivityHeaderIndexes(hdr); start = 1; }
  const out: ActivityImportRow[] = [];
  for (let i = start; i < rows.length; i++) {
    const row = rows[i];
    if (!row || row.every((x) => !x)) continue;
    const r = idx ? rowFromMapped(row, idx) : rowFromCells(row);
    if (r?.name) out.push(r);
  }
  return out;
}

export const ACTIVITY_GRID_HEADERS = ["ชื่อกิจกรรม", "ช่วงชั้น", "วัน", "คาบ", "ครูผู้สอน"] as const;

/** AOA for the Excel template (header + example rows) — SheetJS writeFile. */
export function activityTemplateAoa(): (string | number)[][] {
  return [
    [...ACTIVITY_GRID_HEADERS],
    ["ลูกเสือ", "ป.4-6", "พุธ", "8", "ครูสมชาย ใจดี"],
    ["ชมรมวิทยาศาสตร์", "ม.1-3", "พฤหัส", "9-10", ""],
  ];
}
