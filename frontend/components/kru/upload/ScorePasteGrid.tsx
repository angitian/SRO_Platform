"use client";

import React, { useState, useMemo, useCallback, useRef, useEffect } from "react";
import { useRouter } from "next/navigation";
import { Loader2, Save, ClipboardPaste, AlertTriangle, Table, UserPlus, Info, X } from "lucide-react";

export interface GridStudent {
  id: string;
  anonymized_id: string;
  student_no?: string;
  name: string;
}

export interface GridItem {
  id: string;
  question_no: number;
  title: string;
  max_points: number;
}

export interface GridClassroom {
  id: string;
  name: string;
  class_size?: number;
  /** Actual student count from the DB (P16-audit). Falls back to
   *  class_size when the backend doesn't return it. */
  student_count?: number;
}

export interface GridExamBatch {
  id: string;
  source_filename: string;
  total_items_extracted?: number;
  document_id?: string | null;
  items?: any[];
}

type ScoreMode = "per_item" | "total";

interface ScorePasteGridProps {
  /** Classroom list for the dropdown. */
  classroomList: GridClassroom[];
  /** Exam batch list for the dropdown. */
  examBatchList: GridExamBatch[];
  /** Currently selected classroom id. */
  selectedClassroomId: string;
  /** Called when the teacher picks a classroom. */
  onSelectClassroom: (id: string) => void;
  /** Currently selected exam batch id ("" = none). */
  selectedExamBatchId: string;
  /** Called when the teacher picks an exam batch. */
  onSelectExamBatch: (id: string) => void;
  /** Score entry mode: per-item columns or a single total column. */
  scoreMode: ScoreMode;
  /** Called when the teacher toggles the score mode. */
  onScoreModeChange: (m: ScoreMode) => void;
  /** Decrypted roster for the selected classroom. */
  students: GridStudent[];
  /** Assessment items for the selected exam batch. */
  items: GridItem[];
  /** Roster/items loading state. */
  loading?: boolean;
  /** Roster/items error message. */
  error?: string | null;
  /** Whether the teacher has imported an encryption key. */
  hasKey?: boolean;
  /** Called when the teacher clicks "บันทึกและวิเคราะห์". */
  onSave: (scoresJson: string) => Promise<void> | void;
  /** Saving state. */
  saving?: boolean;
  /** Called when the teacher clicks the close (✕) button to exit the grid. */
  onClose: () => void;
}

interface CellError {
  type: "invalid" | "overmax" | "required";
  msg: string;
}

/**
 * P14-followup v2: full-width web-based spreadsheet-like score entry grid.
 *
 * Rows = classroom roster, columns = exam questions (ข้อ 1..N) when in
 * per-item mode + an exam batch is selected, or a single คะแนนรวม column
 * when in total mode (or when no batch is selected). Supports:
 * - Native clipboard paste (TSV from Excel) into multiple cells
 * - Per-cell validation (numeric, 0..max_points)
 * - Auto-sum per row (real-time)
 * - Sticky left column for student names
 * - Horizontal scroll for exams with up to 40+ questions
 * - Save → JSON payload to /scores/upload (scores_json mode)
 *
 * No external grid library — uses a plain HTML table + React state to
 * keep the bundle small and match the existing UI patterns.
 */
export function ScorePasteGrid({
  classroomList,
  examBatchList,
  selectedClassroomId,
  onSelectClassroom,
  selectedExamBatchId,
  onSelectExamBatch,
  scoreMode,
  onScoreModeChange,
  students,
  items,
  loading,
  error,
  hasKey,
  onSave,
  saving,
  onClose,
}: ScorePasteGridProps) {
  const router = useRouter();
  // scores[studentId] = [score1, score2, ...] (aligned with columns order)
  const [scores, setScores] = useState<Record<string, (number | null)[]>>({});
  const [pasteError, setPasteError] = useState<string | null>(null);
  const tableRef = useRef<HTMLTableElement>(null);

  // ── Excel-like selection state (native, no grid library) ──
  // anchor = where the drag started; cur = where the pointer/key currently is.
  // A single-cell "selection" is just anchor === cur (the active/focused cell).
  interface RangeSel { anchorR: number; anchorC: number; curR: number; curC: number; }
  const [selection, setSelection] = useState<RangeSel | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const draggingRef = useRef(false);
  // Paste feedback flash: brief blue highlight over the just-pasted rectangle.
  // `n` is a counter so re-pasting the same rect still retriggers the animation.
  const [flash, setFlash] = useState<{ r0: number; c0: number; r1: number; c1: number; n: number } | null>(null);

  // End drag on window mouseup (covers pointer leaving the table mid-drag).
  useEffect(() => {
    const endDrag = () => {
      if (draggingRef.current) {
        draggingRef.current = false;
        setIsDragging(false);
      }
    };
    window.addEventListener("mouseup", endDrag);
    return () => window.removeEventListener("mouseup", endDrag);
  }, []);

  // Auto-clear the paste flash after the animation window (~250ms).
  useEffect(() => {
    if (!flash) return;
    const t = setTimeout(() => setFlash(null), 250);
    return () => clearTimeout(t);
  }, [flash]);

  // Focus the input at (row, col) by querying its data-cell attribute.
  // Falls back silently if the cell isn't mounted (e.g. out of range).
  const focusCell = useCallback((row: number, col: number) => {
    const el = tableRef.current?.querySelector<HTMLInputElement>(
      `input[data-cell="${row}:${col}"]`
    );
    if (el) {
      el.focus();
      el.select();
    }
  }, []);

  // Normalize a selection into a min/max rectangle.
  const selRect = useCallback((sel: RangeSel) => ({
    r0: Math.min(sel.anchorR, sel.curR),
    r1: Math.max(sel.anchorR, sel.curR),
    c0: Math.min(sel.anchorC, sel.curC),
    c1: Math.max(sel.anchorC, sel.curC),
  }), []);

  const isInRange = useCallback((sel: RangeSel, r: number, c: number) => {
    const { r0, r1, c0, c1 } = selRect(sel);
    return r >= r0 && r <= r1 && c >= c0 && c <= c1;
  }, [selRect]);

  // A selection is a "range" (multi-cell) only when anchor != cur in either axis.
  const isRange = useCallback((sel: RangeSel | null) => {
    if (!sel) return false;
    return sel.anchorR !== sel.curR || sel.anchorC !== sel.curC;
  }, []);

  // Column definitions depend on the score mode + available items.
  // - per_item + items present → ข้อ 1..N (max = each item's max_points)
  // - total (or per_item with no items) → single คะแนนรวม column
  const columns = useMemo(() => {
    if (scoreMode === "per_item" && items.length > 0) {
      return items.map((it) => ({
        id: it.id,
        label: `ข้อ ${it.question_no}`,
        max: it.max_points,
      }));
    }
    // Total mode: a single column whose max is the sum of item max_points
    // (when known) or 100 as a sensible default.
    const sumMax = items.length > 0
      ? items.reduce((s, it) => s + (it.max_points || 0), 0)
      : 100;
    return [{ id: "total", label: "คะแนนรวม", max: sumMax > 0 ? sumMax : 100 }];
  }, [scoreMode, items]);

  const numCols = columns.length;
  const isPerItem = scoreMode === "per_item" && items.length > 0;

  // Reset selection when the grid shape changes (roster/mode/exam) so we never
  // hold coordinates that point at removed rows/columns.
  useEffect(() => {
    setSelection(null);
    setFlash(null);
  }, [students, numCols]);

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
        const student = students[startRowIdx + r];
        if (!student) continue;
        const studentId = student.id;
        const row = prev[studentId] ? [...prev[studentId]] : new Array(numCols).fill(null);
        if (row.length !== numCols) {
          const fixed = new Array(numCols).fill(null);
          for (let i = 0; i < Math.min(row.length, numCols); i++) fixed[i] = row[i];
          row.splice(0, row.length, ...fixed);
        }
        const parsedRow = parsed[r];
        if (!parsedRow) continue;
        for (let c = 0; c < parsedRow.length && (startColIdx + c) < numCols; c++) {
          const cellText = parsedRow[c]?.trim() ?? "";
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

    // After a successful paste: expand the selection to cover the pasted
    // rectangle (so the teacher sees what was filled) and trigger the
    // blue flash animation for ~0.2s as paste feedback.
    const endRow = Math.min(startRowIdx + parsed.length - 1, students.length - 1);
    const endCol = Math.min(startColIdx + (parsed[0]?.length || 1) - 1, numCols - 1);
    if (endRow >= startRowIdx && endCol >= startColIdx) {
      setSelection({ anchorR: startRowIdx, anchorC: startColIdx, curR: endRow, curC: endCol });
      setFlash({ r0: startRowIdx, c0: startColIdx, r1: endRow, c1: endCol, n: (flash?.n || 0) + 1 });
    }
  }, [students, numCols, flash]);

  // ── Keyboard navigation + range actions (Excel-like) ──
  // Arrows/Enter/Home/End move focus between score cells. Delete/Backspace
  // clears the whole selected range. Escape collapses the range to the
  // active cell. Ctrl/Cmd+C copies the selected range as TSV.
  const handleKeyDown = useCallback((e: React.KeyboardEvent<HTMLInputElement>, ri: number, ci: number) => {
    const isRangeSel = isRange(selection);

    // Ctrl/Cmd+C → copy selected range as TSV (only when a multi-cell range
    // is active; a single cell falls back to the browser's native copy).
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "c" && isRangeSel && selection) {
      e.preventDefault();
      const { r0, r1, c0, c1 } = selRect(selection);
      const tsv: string[] = [];
      for (let r = r0; r <= r1; r++) {
        const student = students[r];
        const row = student ? getRow(student.id) : [];
        const cells: string[] = [];
        for (let c = c0; c <= c1; c++) {
          const v = row[c];
          cells.push(v === null || v === undefined ? "" : String(v));
        }
        tsv.push(cells.join("\t"));
      }
      const text = tsv.join("\n");
      const writePromise = navigator.clipboard?.writeText?.(text);
      if (!writePromise) {
        // Fallback for non-secure contexts (e.g. http://localhost without HTTPS).
        try {
          const ta = document.createElement("textarea");
          ta.value = text;
          ta.style.position = "fixed";
          ta.style.opacity = "0";
          document.body.appendChild(ta);
          ta.select();
          document.execCommand("copy");
          document.body.removeChild(ta);
        } catch {
          /* ignore — clipboard may be unavailable */
        }
      }
      return;
    }

    // Delete/Backspace on a multi-cell range → clear every cell in the rect.
    // (Single-cell selection: let the native input handle the keystroke so
    // the selected text gets deleted normally via onChange → setCell(null).)
    if ((e.key === "Delete" || e.key === "Backspace") && isRangeSel && selection) {
      e.preventDefault();
      const { r0, r1, c0, c1 } = selRect(selection);
      setScores(prev => {
        const next = { ...prev };
        for (let r = r0; r <= r1; r++) {
          const student = students[r];
          if (!student) continue;
          const existing = prev[student.id];
          const row = existing ? [...existing] : new Array(numCols).fill(null);
          if (row.length !== numCols) {
            const fixed = new Array(numCols).fill(null);
            for (let i = 0; i < Math.min(row.length, numCols); i++) fixed[i] = row[i];
            row.splice(0, row.length, ...fixed);
          }
          for (let c = c0; c <= c1; c++) row[c] = null;
          next[student.id] = row;
        }
        return next;
      });
      // Keep the range highlighted (Excel does this) — selection stays.
      return;
    }

    // Escape → collapse the range to the active cell only.
    if (e.key === "Escape" && selection) {
      e.preventDefault();
      setSelection({ anchorR: ri, anchorC: ci, curR: ri, curC: ci });
      return;
    }

    let nextR = ri;
    let nextC = ci;
    let handled = false;

    switch (e.key) {
      case "ArrowDown":
        nextR = Math.min(ri + 1, students.length - 1);
        handled = true;
        break;
      case "ArrowUp":
        nextR = Math.max(ri - 1, 0);
        handled = true;
        break;
      case "ArrowRight":
        if (ci + 1 < numCols) {
          nextC = ci + 1;
        } else if (ri + 1 < students.length) {
          // Wrap to the first column of the next row (Excel-like).
          nextR = ri + 1;
          nextC = 0;
        }
        handled = true;
        break;
      case "ArrowLeft":
        if (ci - 1 >= 0) {
          nextC = ci - 1;
        } else if (ri - 1 >= 0) {
          // Wrap to the last column of the previous row.
          nextR = ri - 1;
          nextC = numCols - 1;
        }
        handled = true;
        break;
      case "Enter":
        // Enter moves down; Shift+Enter moves up (Excel default).
        nextR = e.shiftKey ? Math.max(ri - 1, 0) : Math.min(ri + 1, students.length - 1);
        handled = true;
        break;
      case "Home":
        nextC = 0;
        handled = true;
        break;
      case "End":
        nextC = numCols - 1;
        handled = true;
        break;
      default:
        break;
    }

    if (handled) {
      e.preventDefault();
      // Collapse selection to the new active cell (no range after a nav key).
      setSelection({ anchorR: nextR, anchorC: nextC, curR: nextR, curC: nextC });
      focusCell(nextR, nextC);
    }
  }, [selection, isRange, selRect, students, getRow, numCols, focusCell]);

  // ── Mouse drag selection ──
  // mousedown sets the anchor; while dragging, mouseenter on a cell extends
  // the current corner. mouseup (handled on window) ends the drag.
  const handleCellMouseDown = useCallback((e: React.MouseEvent, ri: number, ci: number) => {
    // Right-click or middle-click: let the browser handle context menu etc.
    if (e.button !== 0) return;
    if (e.shiftKey && selection) {
      // Shift+click extends the existing range from the anchor.
      setSelection(s => s ? { ...s, curR: ri, curC: ci } : { anchorR: ri, anchorC: ci, curR: ri, curC: ci });
    } else {
      setSelection({ anchorR: ri, anchorC: ci, curR: ri, curC: ci });
    }
    draggingRef.current = true;
    setIsDragging(true);
  }, [selection]);

  const handleCellMouseEnter = useCallback((ri: number, ci: number) => {
    if (!draggingRef.current) return;
    setSelection(s => s ? { ...s, curR: ri, curC: ci } : null);
  }, []);

  // Build the inline style for a score cell based on selection + flash state.
  const cellStyle = useCallback((ri: number, ci: number): React.CSSProperties => {
    const style: React.CSSProperties = {};
    if (selection && isInRange(selection, ri, ci)) {
      style.backgroundColor = "rgba(56,189,248,0.22)";
      if (selection.curR === ri && selection.curC === ci) {
        style.boxShadow = "inset 0 0 0 2px rgba(14,165,233,0.85)";
      }
    }
    if (flash && ri >= flash.r0 && ri <= flash.r1 && ci >= flash.c0 && ci <= flash.c1) {
      // Re-trigger the keyframes via a unique animation name per flash tick.
      style.animation = `paste-flash 0.2s ease-out`;
    }
    return style;
  }, [selection, isInRange, flash]);

  // Compute row totals and validation status
  const rowStats = useMemo(() => {
    return students.map(s => {
      const row = getRow(s.id);
      const total = row.reduce<number>((sum, v) => sum + (v || 0), 0);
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

  // ── Body states (moved here from TabPerformance so the grid component
  // owns its own empty/loading/error UI). ──
  const selectedClassroomName = classroomList.find(c => c.id === selectedClassroomId)?.name;
  const selectedBatch = examBatchList.find(b => b.id === selectedExamBatchId);

  let body: React.ReactNode;
  if (!selectedClassroomId) {
    body = (
      <div className="text-center py-10 text-xs text-muted-foreground">
        <Table className="w-8 h-8 mx-auto mb-2 opacity-40" />
        เลือกห้องเรียนด้านบนเพื่อเริ่มกรอกคะแนนในตาราง
      </div>
    );
  } else if (!hasKey) {
    body = (
      <div className="text-center py-10 text-xs text-muted-foreground">
        <Info className="w-8 h-8 mx-auto mb-2 opacity-40" />
        กรุณานำเข้า encryption key ก่อนใช้ตารางกรอกคะแนน
      </div>
    );
  } else if (loading) {
    body = (
      <div className="flex items-center justify-center py-10 gap-2 text-xs text-muted-foreground">
        <Loader2 className="w-4 h-4 animate-spin" />
        กำลังโหลดรายชื่อนักเรียน...
      </div>
    );
  } else if (error) {
    body = (
      <div className="text-xs text-red-600 dark:text-red-400 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 rounded-lg px-3 py-2">
        ⚠️ {error}
      </div>
    );
  } else if (students.length === 0) {
    body = (
      <div className="text-center py-10 text-xs text-muted-foreground space-y-3">
        <div>
          <UserPlus className="w-8 h-8 mx-auto mb-2 opacity-40" />
          ห้องเรียน
          <span className="font-medium text-foreground">
            {" "}{selectedClassroomName || "ที่เลือก"}{" "}
          </span>
          ยังไม่มีนักเรียนในระบบ
        </div>
        <button
          type="button"
          onClick={() => router.push("/plugins/kru/students")}
          className="inline-flex items-center gap-1.5 text-xs font-medium text-indigo-600 dark:text-indigo-400 bg-indigo-50 dark:bg-indigo-950/40 hover:bg-indigo-100 dark:hover:bg-indigo-900/40 border border-indigo-200 dark:border-indigo-800 rounded-lg px-3 py-2 transition-colors"
        >
          <UserPlus className="w-3.5 h-3.5" />
          ไปเพิ่มนักเรียน
        </button>
      </div>
    );
  } else {
    body = (
      <>
        {/* Paste hint */}
        <div className="flex items-center gap-1.5 text-xxs text-muted-foreground bg-muted/30 rounded-lg px-2.5 py-1.5 mb-3 flex-wrap">
          <ClipboardPaste className="w-3.5 h-3.5 shrink-0" />
          <span>
            คัดลอกจาก Excel แล้ววางในเซลล์แรกของช่วงที่จะวาง — ระบบกระจายคะแนนตามตำแหน่ง
            <span className="mx-1.5 text-muted-foreground/50">·</span>
            ลูกศร / Tab / Enter เคลื่อนที่
            <span className="mx-1.5 text-muted-foreground/50">·</span>
            ลากคลุมแล้ว Ctrl+C คัดลอก / Delete ล้างช่วง
            <span className="mx-1.5 text-muted-foreground/50">·</span>
            Esc ยกเลือกช่วง
          </span>
        </div>

        {/* Keyframes for the paste-feedback flash (kept local to this component). */}
        <style>{`
          @keyframes paste-flash {
            from { background-color: rgba(56,189,248,0.45); }
            to   { background-color: transparent; }
          }
        `}</style>

        {pasteError && (
          <div role="alert" className="text-xs text-red-600 dark:text-red-400 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 rounded-lg px-3 py-2 mb-3 flex items-center gap-1.5">
            <AlertTriangle className="w-3.5 h-3.5 shrink-0" />
            {pasteError}
          </div>
        )}

        {/* Grid — full-width, horizontal scroll for many columns.
            Spreadsheet look: continuous borders, transparent inputs. */}
        <div className={`overflow-x-auto rounded-xl ${isDragging ? "select-none" : ""}`}>
          <table ref={tableRef} className="text-xs border-collapse border border-slate-200 dark:border-slate-800 min-w-max w-full">
            <thead>
              <tr className="bg-muted/50">
                <th className="text-left px-3 py-2 font-medium text-muted-foreground border border-slate-200 dark:border-slate-800 sticky left-0 bg-muted/50 z-10 min-w-[200px]">
                  เลขที่ · ชื่อ-นามสกุล
                </th>
                {columns.map((col, ci) => (
                  <th key={col.id + ci} className="text-center px-2 py-2 font-medium text-muted-foreground border border-slate-200 dark:border-slate-800 min-w-[64px]">
                    {col.label}
                    <div className="text-xxs text-muted-foreground/70 font-normal">
                      (เต็ม {col.max})
                    </div>
                  </th>
                ))}
                {isPerItem && (
                  <th className="text-center px-2 py-2 font-medium text-muted-foreground border border-slate-200 dark:border-slate-800 bg-muted/50 min-w-[80px] sticky right-0 z-10">
                    รวม
                  </th>
                )}
              </tr>
            </thead>
            <tbody>
              {students.map((s, ri) => {
                const row = getRow(s.id);
                const stats = rowStats[ri];
                return (
                  <tr key={s.id} className="hover:bg-muted/20">
                    <td className="p-0 sticky left-0 bg-card z-10 border border-slate-200 dark:border-slate-800">
                      <div className="flex items-center gap-2 px-3 py-1.5">
                        <span className="text-xxs text-muted-foreground font-mono shrink-0 w-8 text-right">
                          {s.student_no || ri + 1}
                        </span>
                        <span className="text-foreground whitespace-nowrap">{s.name}</span>
                      </div>
                    </td>
                    {columns.map((col, ci) => {
                      const val = row[ci];
                      const err = stats?.errors[ci] || null;
                      return (
                        <td key={col.id + ci} className="p-0 text-center border border-slate-200 dark:border-slate-800">
                          <input
                            type="number"
                            inputMode="decimal"
                            step="0.5"
                            min={0}
                            max={col.max}
                            value={val ?? ""}
                            data-cell={`${ri}:${ci}`}
                            onChange={(e) => {
                              const v = e.target.value === "" ? null : parseFloat(e.target.value);
                              setCell(s.id, ci, v);
                            }}
                            onPaste={(e) => handlePaste(e, ri, ci)}
                            onKeyDown={(e) => handleKeyDown(e, ri, ci)}
                            onFocus={(e) => {
                              e.currentTarget.select();
                              // Make this the active cell without collapsing an
                              // existing range (so keyboard nav starts here).
                              setSelection(sel => sel && isRange(sel)
                                ? { ...sel, curR: ri, curC: ci }
                                : { anchorR: ri, anchorC: ci, curR: ri, curC: ci });
                            }}
                            onClick={(e) => e.currentTarget.select()}
                            onMouseDown={(e) => handleCellMouseDown(e, ri, ci)}
                            onMouseEnter={() => handleCellMouseEnter(ri, ci)}
                            style={cellStyle(ri, ci)}
                            className={`w-full h-full border-none rounded-none bg-transparent text-center px-1 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-inset focus:ring-sky-500 [appearance:textfield] [&::-webkit-inner-spin-button]:appearance-none [&::-webkit-outer-spin-button]:appearance-none ${
                              err
                                ? "text-red-700 dark:text-red-400"
                                : "text-foreground"
                            }`}
                            title={err?.msg || ""}
                            aria-label={`${s.name} - ${col.label}`}
                          />
                        </td>
                      );
                    })}
                    {isPerItem && (
                      <td className="p-0 sticky right-0 z-10 border border-slate-200 dark:border-slate-800">
                        <span className={`block px-2 py-1.5 text-center font-mono text-xxs bg-muted/20 ${stats?.hasError ? "text-red-600 dark:text-red-400" : "text-foreground font-medium"}`}>
                          {stats?.total ?? 0}
                        </span>
                      </td>
                    )}
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </>
    );
  }

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="กรอกคะแนนในตาราง"
      className="fixed inset-0 z-50 bg-white dark:bg-background flex flex-col p-6"
    >
      {/* ── Toolbar (header + controls + save + close in one row) ── */}
      <div className="flex flex-wrap items-end gap-3 mb-4 pb-3 border-b border-border">
        {/* Title + subtitle + badges */}
        <div className="flex items-center gap-2 mr-auto">
          <Table className="w-5 h-5 text-emerald-600 shrink-0" />
          <div className="min-w-0">
            <p className="text-sm font-bold text-foreground">กรอกคะแนนในตาราง</p>
            <p className="text-xxs text-muted-foreground truncate">
              {selectedClassroomName ? `ห้อง: ${selectedClassroomName} · ` : ""}
              {selectedBatch ? `ข้อสอบ: ${selectedBatch.source_filename} · ` : ""}
              {students.length} นักเรียน · {numCols} คอลัมน์
            </p>
          </div>
          {totalFilled > 0 && (
            <span className="text-xxs text-emerald-600 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 rounded-full px-2 py-0.5 shrink-0">
              {totalFilled}/{students.length} คน
            </span>
          )}
          {totalErrors > 0 && (
            <span className="text-xxs text-red-600 dark:text-red-400 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 rounded-full px-2 py-0.5 shrink-0">
              {totalErrors} ข้อผิด
            </span>
          )}
        </div>

        {/* Classroom select (compact) */}
        <div className="shrink-0">
          <label htmlFor="grid-classroom-select" className="block text-xxs font-medium text-muted-foreground mb-1">ห้องเรียน</label>
          <select
            id="grid-classroom-select"
            value={selectedClassroomId}
            onChange={(e) => onSelectClassroom(e.target.value)}
            className="w-44 border border-input bg-background text-foreground rounded-lg px-2.5 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-emerald-400"
          >
            <option value="">-- เลือกห้องเรียน --</option>
            {classroomList.map((cls) => (
              <option key={cls.id} value={cls.id}>
                {cls.name} ({cls.student_count ?? cls.class_size ?? 0} คน)
              </option>
            ))}
          </select>
        </div>

        {/* Exam batch select (compact) */}
        <div className="shrink-0">
          <label htmlFor="grid-batch-select" className="block text-xxs font-medium text-muted-foreground mb-1">ชุดข้อสอบ</label>
          <select
            id="grid-batch-select"
            value={selectedExamBatchId}
            onChange={(e) => onSelectExamBatch(e.target.value)}
            className="w-56 max-w-[60vw] border border-input bg-background text-foreground rounded-lg px-2.5 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-emerald-400"
          >
            <option value="">-- ไม่เลือก (คะแนนรวม) --</option>
            {examBatchList.map((b) => (
              <option key={b.id} value={b.id}>
                {b.source_filename} ({b.total_items_extracted || (b.items?.length || 0)} ข้อ)
              </option>
            ))}
          </select>
        </div>

        {/* Score mode toggle (compact) */}
        <div className="shrink-0">
          <label className="block text-xxs font-medium text-muted-foreground mb-1">โหมดคะแนน</label>
          <div className="flex gap-0.5 bg-muted/30 rounded-lg p-0.5">
            <button
              type="button"
              onClick={() => onScoreModeChange("per_item")}
              className={`flex items-center justify-center px-2.5 py-1 text-xxs font-medium rounded-md transition-all ${
                scoreMode === "per_item"
                  ? "bg-card text-foreground shadow-sm"
                  : "text-muted-foreground hover:text-foreground"
              }`}
            >
              รายข้อ
            </button>
            <button
              type="button"
              onClick={() => onScoreModeChange("total")}
              className={`flex items-center justify-center px-2.5 py-1 text-xxs font-medium rounded-md transition-all ${
                scoreMode === "total"
                  ? "bg-card text-foreground shadow-sm"
                  : "text-muted-foreground hover:text-foreground"
              }`}
            >
              รวม
            </button>
          </div>
        </div>

        {/* Save button */}
        <div className="shrink-0">
          <span className="block text-xxs font-medium text-muted-foreground mb-1">&nbsp;</span>
          <button
            type="button"
            onClick={handleSave}
            disabled={saving || totalFilled === 0 || totalErrors > 0}
            className="inline-flex items-center gap-1.5 px-3.5 py-1.5 bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 disabled:cursor-not-allowed text-white text-xs font-semibold rounded-lg transition-all"
          >
            {saving ? (
              <>
                <Loader2 className="w-3.5 h-3.5 animate-spin" />
                กำลังบันทึก...
              </>
            ) : (
              <>
                <Save className="w-3.5 h-3.5" />
                บันทึกและวิเคราะห์
              </>
            )}
          </button>
        </div>

        {/* Close (✕) */}
        <div className="shrink-0">
          <span className="block text-xxs font-medium text-muted-foreground mb-1">&nbsp;</span>
          <button
            type="button"
            onClick={onClose}
            title="ปิดตาราง"
            aria-label="ปิดตาราง"
            className="inline-flex items-center justify-center p-1.5 rounded-lg border border-border text-muted-foreground hover:text-foreground hover:bg-muted/40 transition-colors"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* ── Body: table fills the remaining space, scrolls both axes ── */}
      <div className="flex-1 overflow-auto min-h-0">
        {body}
      </div>
    </div>
  );
}
