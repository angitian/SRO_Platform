// Client-side Excel parser using SheetJS (xlsx)
// Parses score sheets: [name, q1, q2, ..., total] rows

import * as XLSX from "xlsx";

export interface ParsedScoreRow {
  rowNum: number;          // 1-based Excel row number
  name: string;            // ชื่อ-นามสกุล
  nameNormalized: string;  // ชื่อ normalize สำหรับ matching
  scores: Record<string, number | null>; // key = column header, value = score
  total: number | null;    // คะแนนรวม (auto-detected)
}

function normalizeThaiName(name: string): string {
  return name
    .trim()
    .replace(/\s+/g, " ")
    .replace(/^(ด\.ช\.|ด\.ญ\.|นาย|นางสาว|นาง)\s*/, "")
    .trim();
}

function isQuestionHeader(h: string): boolean {
  const lower = h.toLowerCase().trim();
  if (lower.startsWith("ข้อ")) return true;
  if (/^q\d+$/i.test(lower)) return true;
  if (/^\d+$/.test(lower)) return true;
  if (/^(item|question|no\.?|num)\s*\d*$/i.test(lower)) return true;
  return false;
}

function isTotalHeader(h: string): boolean {
  const lower = h.toLowerCase().trim();
  return lower === "รวม" || lower === "total" || lower === "sum" || lower === "score" || lower === "คะแนนรวม" || lower === "full score";
}

function isNameHeader(h: string): boolean {
  const lower = h.toLowerCase().trim();
  return lower.includes("ชื่อ") || lower.includes("name") || lower.includes("fullname");
}

function parseScoreValue(v: unknown): number | null {
  if (v === null || v === undefined || v === "") return null;
  if (typeof v === "number") return Number.isFinite(v) ? v : null;
  const str = String(v).trim();
  if (str === "") return null;
  const n = Number(str);
  return Number.isFinite(n) ? n : null;
}

/**
 * Parse Excel/CSV score file
 * Expected columns: name, question1, question2, ..., total
 */
export function parseScoreExcel(file: ArrayBuffer): ParsedScoreRow[] {
  const workbook = XLSX.read(file, { type: "array", codepage: 65001 });
  const sheetName = workbook.SheetNames[0];
  if (!sheetName) {
    throw new Error("Excel file contains no sheets");
  }
  const worksheet = workbook.Sheets[sheetName]!;

  const rawData: unknown[][] = XLSX.utils.sheet_to_json(worksheet, {
    header: 1,
    defval: null,
    blankrows: false,
  }) as unknown[][];

  if (rawData.length < 2) {
    throw new Error("File must contain at least a header row and one data row");
  }

  // Identify column types from first row (header)
  const headers = (rawData[0] ?? []).map((h) => String(h ?? "").trim());

  let finalNameIndex = headers.findIndex(isNameHeader);
  if (finalNameIndex === -1) {
    // Fallback: first column that looks like text names
    const sampleRow = rawData[1];
    if (sampleRow) {
      const textCol = sampleRow.findIndex(
        (v) => typeof v === "string" && v.length > 3 && /[\u0E00-\u0E7F]/.test(v)
      );
      if (textCol !== -1) {
        finalNameIndex = textCol;
      }
    }
    if (finalNameIndex === -1) {
      throw new Error("Could not find name column. Please ensure header contains ชื่อ, name, or เลขที่");
    }
  }

  const questionIndices: { col: number; header: string }[] = [];
  const totalIndices: number[] = [];

  headers.forEach((h, i) => {
    if (i === finalNameIndex) return;
    if (isTotalHeader(h)) {
      totalIndices.push(i);
    } else if (isQuestionHeader(h)) {
      questionIndices.push({ col: i, header: h });
    } else {
      // Also treat numeric-looking headers in the middle as questions
      const n = parseScoreValue(h);
      if (n !== null && n > 0) {
        questionIndices.push({ col: i, header: h });
      }
    }
  });

  // If no explicit question headers, treat all remaining numeric columns as questions
  if (questionIndices.length === 0) {
    headers.forEach((h, i) => {
      if (i === finalNameIndex) return;
      if (totalIndices.includes(i)) return;
      questionIndices.push({ col: i, header: h || `Col${i + 1}` });
    });
  }

  const rows: ParsedScoreRow[] = [];

  for (let r = 1; r < rawData.length; r++) {
    const rawRow = rawData[r];
    if (!rawRow) continue;
    const rawName = rawRow[finalNameIndex];
    if (rawName == null || String(rawName).trim() === "") continue;

    const name = String(rawName).trim();
    const scores: Record<string, number | null> = {};

    for (const q of questionIndices) {
      scores[q.header] = parseScoreValue(rawRow[q.col]);
    }

    // Pick first total column found
    let total: number | null = null;
    for (const ti of totalIndices) {
      const v = parseScoreValue(rawRow[ti]);
      if (v !== null) {
        total = v;
        break;
      }
    }

    rows.push({
      rowNum: r + 1,
      name,
      nameNormalized: normalizeThaiName(name),
      scores,
      total,
    });
  }

  return rows;
}

/**
 * Build question → indicator mapping from exam analysis result
 * Returns Map<questionNumberString, indicatorNumber>
 */
export function buildQuestionIndicatorMap(
  indicators: Array<{
    indicator_number: string;
    matched_question: string | null;
  }>
): Map<string, string> {
  const map = new Map<string, string>();
  for (const ind of indicators) {
    if (!ind.matched_question) continue;
    // Parse strings like "ข้อ 1, 2, 3" or "1, 2" or "ข้อ 14"
    const matches = ind.matched_question.match(/\d+/g);
    if (matches) {
      for (const num of matches) {
        map.set(num, ind.indicator_number);
      }
    }
  }
  return map;
}

/**
 * Convert per-question scores to per-indicator scores
 */
export function mapScoresToIndicators(
  questionScores: Record<string, number | null>,
  questionIndicatorMap: Map<string, string>,
  maxScorePerQuestion: number = 1
): Record<string, { score: number; max: number; count: number }> {
  const indicatorAgg: Record<string, { score: number; max: number; count: number }> = {};

  for (const [qHeader, qScore] of Object.entries(questionScores)) {
    if (qScore === null) continue;
    // Extract question number from header (e.g. "ข้อ1" → "1", "Q5" → "5")
    const qNumMatch = qHeader.match(/(\d+)/);
    if (!qNumMatch) continue;
    const qNum = qNumMatch[1];
    if (!qNum) continue;

    const indicator = questionIndicatorMap.get(qNum);
    if (!indicator) continue;

    if (!indicatorAgg[indicator]) {
      indicatorAgg[indicator] = { score: 0, max: 0, count: 0 };
    }
    indicatorAgg[indicator].score += qScore;
    indicatorAgg[indicator].max += maxScorePerQuestion;
    indicatorAgg[indicator].count += 1;
  }

  return indicatorAgg;
}
