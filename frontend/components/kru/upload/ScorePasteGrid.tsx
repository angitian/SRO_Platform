"use client";

import React, { useState, useMemo, useCallback, useRef } from "react";
import { Loader2, Save, ClipboardPaste, AlertTriangle, CheckCircle, Table } from "lucide-react";

export interface GridStudent {
  id: string;
  anonymized_id: string;
  name: string;
}

export interface GridItem {
  id: string;
  question_no: number;
  title: string;
  max_points: number;
}

interface ScorePasteGridProps {
  students: GridStudent[];
  items: GridItem[];
  /** Called when the teacher clicks "บันทึกและวิเคราะห์". */
  onSave: (scoresJson: string) => Promise<void> | void;
  saving?: boolean;
  /** Optional: classroom + exam context for the header. */
  classroomName?: string;
  examName?: string;
}

interface CellError {
  type: "invalid" | "overmax" | "required";
  msg: string;
}

/**
 * P14-followup: web-based spreadsheet-like score entry grid.
 *
 * Rows = classroom roster, columns = exam questions (ข้อ 1..N) or a
 * single คะแนนรวม column when no exam batch is selected. Supports:
 * - Native clipboard paste (TSV from Excel) into multiple cells
 * - Per-cell validation (numeric, 0..max_points)
 * - Auto-sum per row
 * - Save → JSON payload to /scores/upload (scores_json mode)
 *
 * No external grid library — uses a plain HTML table + React state to
 * keep the bundle small and match the existing UI patterns.
 */
export function ScorePasteGrid({
  students,
  items,
  onSave,
  saving,
  classroomName,
  examName,
}: ScorePasteGridProps) {
  // scores[studentId] = [score1, score2, ...] (aligned with items order)
  const [scores, setScores] = useState<Record<string, (number | null)[]>>({});
  const [pasteError, setPasteError] = useState<string | null>(null);
  const tableRef = useRef<HTMLTableElement>(null);

  // Column definitions: per-item columns when items exist, else a single
  // คะแนนรวม column.
  const columns = useMemo(() => {
    if (items.length > 0) {
      return items.map((it) => ({
        id: it.id,
        label: `ข้อ ${it.question_no}`,
        max: it.max_points,
      }));
    }
    return [{ id: "total", label: "คะแนนรวม", max: 100 }];
  }, [items]);

  const numCols = columns.length;

  // Ensure each student has a scores array of the right length
  const getRow = useCallback((studentId: string): (number | null)[] => {
    const row = scores[studentId];
    if (!row || row.length !== numCols) {
      return new Array(numCols).fill(null);
    }
    return row;
  }, [scores, numCols]);

  const setCell = useCallback((studentId: string, colIdx: number, value: number | null) => {
    setScores(prev => {
      const row = prev[studentId] ? [...prev[studentId]] : new Array(numCols).fill(null);
      if (row.length !== numCols) {
        const fixed = new Array(numCols).fill(null);
        for (let i = 0; i < Math.min(row.length, numCols); i++) fixed[i] = row[i];
        row.splice(0, row.length, ...fixed);
      }
      row[colIdx] = value;
      return { ...prev, [studentId]: row };
    });
  }, [numCols]);

  // Validate a single cell
  const validateCell = useCallback((val: number | null, colIdx: number): CellError | null => {
    if (val === null) return null; // empty is OK (treated as 0 on save)
    if (isNaN(val) || val < 0) return { type: "invalid", msg: "คะแนนต้องเป็นตัวเลข ≥ 0" };
    const max = columns[colIdx]?.max ?? 100;
    if (val > max) return { type: "overmax", msg: `คะแนนเต็ม ${max}` };
    return null;
  }, [columns]);

  // Handle paste — parse TSV (tab-separated, newline-delimited) and
  // fill cells starting from the focused cell's row/col.
  const handlePaste = useCallback((e: React.ClipboardEvent, startRowIdx: number, startColIdx: number) => {
    e.preventDefault();
    const text = e.clipboardData.getData("text/plain");
    if (!text) return;

    const lines = text.split(/\r?\n/).filter(l => l.trim() !== "");
    if (lines.length === 0) return;

    // Parse TSV — each line is a row, each tab-separated value is a cell
    const parsed: string[][] = lines.map(line => line.split(/\t/));

    // Check if the pasted block fits within the grid bounds
    if (startRowIdx + parsed.length > students.length) {
      setPasteError(`วางเกินจำนวนนักเรียน (ต้องการ ${startRowIdx + parsed.length} แถว มี ${students.length})`);
      // Still paste what fits
    } else {
      setPasteError(null);
    }

    setScores(prev => {
      const next = { ...prev };
      for (let r = 0; r < parsed.length && (startRowIdx + r) < students.length; r++) {
        const studentId = students[startRowIdx + r].id;
        const row = prev[studentId] ? [...prev[studentId]] : new Array(numCols).fill(null);
        if (row.length !== numCols) {
          const fixed = new Array(numCols).fill(null);
          for (let i = 0; i < Math.min(row.length, numCols); i++) fixed[i] = row[i];
          row.splice(0, row.length, ...fixed);
        }
        for (let c = 0; c < parsed[r].length && (startColIdx + c) < numCols; c++) {
          const cellText = parsed[r][c].trim();
          if (cellText === "") {
            row[startColIdx + c] = null;
          } else {
            const num = parseFloat(cellText);
            row[startColIdx + c] = isNaN(num) ? null : num;
          }
        }
        next[studentId] = row;
      }
      return next;
    });
  }, [students, numCols]);

  // Compute row totals and validation status
  const rowStats = useMemo(() => {
    return students.map(s => {
      const row = getRow(s.id);
      const total = row.reduce((sum, v) => sum + (v || 0), 0);
      const errors: (CellError | null)[] = row.map((v, i) => validateCell(v, i));
      const hasError = errors.some(e => e !== null);
      const filledCount = row.filter(v => v !== null).length;
      return { total, hasError, filledCount, errors };
    });
  }, [students, getRow, validateCell]);

  const totalErrors = rowStats.filter(r => r.hasError).length;
  const totalFilled = rowStats.filter(r => r.filledCount > 0).length;

  const handleSave = useCallback(() => {
    if (totalErrors > 0) {
      setPasteError(`มี ${totalErrors} แถวที่คะแนนผิด — กรุณาแก้ก่อนบันทึก`);
      return;
    }
    setPasteError(null);
    const payload = students.map(s => ({
      student_id: s.id,
      scores: getRow(s.id).map(v => (v === null ? 0 : v)),
    }));
    onSave(JSON.stringify(payload));
  }, [students, getRow, onSave, totalErrors]);

  return (
    <div className="bg-card border border-border rounded-2xl p-4 shadow-sm">
      {/* Header */}
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <Table className="w-5 h-5 text-emerald-600" />
          <div>
            <p className="text-sm font-bold text-foreground">กรอกคะแนนในตาราง</p>
            <p className="text-xxs text-muted-foreground">
              {classroomName ? `ห้อง: ${classroomName} · ` : ""}
              {examName ? `ข้อสอบ: ${examName} · ` : ""}
              {students.length} นักเรียน · {numCols} คอลัมน์
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          {totalFilled > 0 && (
            <span className="text-xxs text-emerald-600 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 rounded-full px-2 py-0.5">
              {totalFilled}/{students.length} คน
            </span>
          )}
          {totalErrors > 0 && (
            <span className="text-xxs text-red-600 dark:text-red-400 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 rounded-full px-2 py-0.5">
              {totalErrors} ข้อผิด
            </span>
          )}
        </div>
      </div>

      {/* Paste hint */}
      <div className="flex items-center gap-1.5 text-xxs text-muted-foreground bg-muted/30 rounded-lg px-2.5 py-1.5 mb-3">
        <ClipboardPaste className="w-3.5 h-3.5" />
        คัดลอกจาก Excel แล้ววางในเซลล์แรกของแถวที่จะวาง — ระบบจะกระจายคะแนนให้ตามตำแหน่ง
      </div>

      {pasteError && (
        <div role="alert" className="text-xs text-red-600 dark:text-red-400 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 rounded-lg px-3 py-2 mb-3 flex items-center gap-1.5">
          <AlertTriangle className="w-3.5 h-3.5 shrink-0" />
          {pasteError}
        </div>
      )}

      {/* Grid */}
      <div className="overflow-x-auto border border-border rounded-xl">
        <table ref={tableRef} className="w-full text-xs border-collapse">
          <thead>
            <tr className="bg-muted/50 border-b border-border">
              <th className="text-left px-2 py-1.5 font-medium text-muted-foreground sticky left-0 bg-muted/50 z-10 min-w-[120px]">
                เลขที่ / ชื่อ
              </th>
              {columns.map((col, ci) => (
                <th key={col.id + ci} className="text-center px-2 py-1.5 font-medium text-muted-foreground min-w-[60px]">
                  {col.label}
                  <div className="text-xxs text-muted-foreground/70 font-normal">
                    (เต็ม {col.max})
                  </div>
                </th>
              ))}
              <th className="text-center px-2 py-1.5 font-medium text-muted-foreground bg-muted/30 min-w-[70px]">
                รวม
              </th>
            </tr>
          </thead>
          <tbody>
            {students.map((s, ri) => {
              const row = getRow(s.id);
              const stats = rowStats[ri];
              return (
                <tr key={s.id} className="border-b border-border/50 hover:bg-muted/20 transition-colors">
                  <td className="px-2 py-1.5 sticky left-0 bg-card z-10">
                    <div className="flex items-center gap-1.5">
                      <span className="text-xxs text-muted-foreground font-mono shrink-0">{s.anonymized_id || ri + 1}</span>
                      <span className="text-foreground truncate max-w-[100px]">{s.name}</span>
                    </div>
                  </td>
                  {columns.map((col, ci) => {
                    const val = row[ci];
                    const err = stats?.errors[ci] || null;
                    return (
                      <td key={col.id + ci} className="px-1 py-1 text-center">
                        <input
                          type="number"
                          inputMode="decimal"
                          step="0.5"
                          min={0}
                          max={col.max}
                          value={val ?? ""}
                          onChange={(e) => {
                            const v = e.target.value === "" ? null : parseFloat(e.target.value);
                            setCell(s.id, ci, v);
                          }}
                          onPaste={(e) => handlePaste(e, ri, ci)}
                          className={`w-full text-center border rounded px-1 py-0.5 text-xs focus:outline-none focus:ring-1 focus:ring-emerald-400 transition-colors ${
                            err
                              ? "border-red-400 bg-red-50 dark:bg-red-950/30 text-red-700 dark:text-red-400"
                              : val !== null
                              ? "border-emerald-300 bg-emerald-50/30 dark:bg-emerald-950/20 text-foreground"
                              : "border-border bg-background text-foreground"
                          }`}
                          title={err?.msg || ""}
                          aria-label={`${s.name} - ${col.label}`}
                        />
                      </td>
                    );
                  })}
                  <td className="px-2 py-1.5 text-center font-mono text-xxs bg-muted/20">
                    <span className={stats?.hasError ? "text-red-600 dark:text-red-400" : "text-foreground font-medium"}>
                      {stats?.total ?? 0}
                    </span>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {/* Save button */}
      <div className="mt-4 flex items-center justify-between">
        <p className="text-xxs text-muted-foreground">
          {totalFilled > 0
            ? `${totalFilled}/${students.length} นักเรียนมีคะแนน`
            : "ยังไม่มีคะแนน — กรอกหรือวางคะแนนในตาราง"}
        </p>
        <button
          type="button"
          onClick={handleSave}
          disabled={saving || totalFilled === 0 || totalErrors > 0}
          className="inline-flex items-center gap-2 px-4 py-2 bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 disabled:cursor-not-allowed text-white text-xs font-semibold rounded-lg transition-all"
        >
          {saving ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin" />
              กำลังบันทึก...
            </>
          ) : (
            <>
              <Save className="w-4 h-4" />
              บันทึกและวิเคราะห์
            </>
          )}
        </button>
      </div>
    </div>
  );
}
