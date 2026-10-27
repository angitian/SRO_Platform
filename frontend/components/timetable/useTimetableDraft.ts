"use client";

// Local conflict computation + draft/undo state for the Timetable Studio grid.
// The authoritative check still runs `validate-move` on drop; this module makes
// the grid responsive (green/gray highlighting while dragging).

import { useCallback, useRef, useState } from "react";
import type { LessonBlock, TimetableSlot } from "@/types/timetable";

export interface SlotConflict {
  allowed: boolean;
  conflicts: string[];
}

/** Local candidate check for dropping `block` at (day, period). */
export function localCheckMove(
  entries: TimetableSlot[],
  blocks: LessonBlock[],
  block: LessonBlock,
  day: number,
  period: number,
  classroomsById: Map<string, string>
): SlotConflict {
  const conflicts: string[] = [];

  if (block.is_double_period && period > 7) {
    return { allowed: false, conflicts: ["วิชาคาบคู่ต้องเริ่มที่คาบ 1–7"] };
  }
  if (block.fixed_day != null && block.fixed_period != null) {
    if (block.fixed_day !== day || block.fixed_period !== period) {
      return {
        allowed: false,
        conflicts: [`บล็อกนี้ถูกตรึงที่วัน ${day} คาบ ${period} แล้ว`],
      };
    }
  }

  const teacherIds = new Set<string>([block.teacher_id]);
  if (block.secondary_teacher_id) teacherIds.add(block.secondary_teacher_id);
  for (const t of block.class_teachers ?? []) teacherIds.add(t);

  const occupiedPeriods = [period];
  if (block.is_double_period) occupiedPeriods.push(period + 1);

  for (const e of entries) {
    if (e.block_id === block.id) continue; // moving the block itself
    for (const p of occupiedPeriods) {
      if (e.day !== day || e.period !== p) continue;
      if (e.classroom_id === block.classroom_id) {
        conflicts.push(`ห้อง ${classroomsById.get(e.classroom_id) ?? e.classroom_id} มีวิชานี้คาบนี้อยู่แล้ว`);
      }
      if (teacherIds.has(e.teacher_id)) {
        conflicts.push(`ครู ${e.teacher_name || e.teacher_id} สอนวิชา ${e.subject_area} คาบนี้แล้ว`);
      }
      if (e.secondary_teacher_id && teacherIds.has(e.secondary_teacher_id)) {
        conflicts.push(`ครูคู่ ${e.secondary_teacher_name || e.secondary_teacher_id} ไม่ว่างคาบนี้`);
      }
      if (block.room_id && e.room_id && e.room_id === block.room_id) {
        conflicts.push(`ห้องเรียน ${e.room_name ?? e.room_id} ถูกใช้คาบนี้แล้ว`);
      }
    }
  }
  return { allowed: conflicts.length === 0, conflicts: Array.from(new Set(conflicts)) };
}

export function useTimetableDraft(initial: TimetableSlot[]) {
  const [entries, setEntries] = useState<TimetableSlot[]>(initial);
  const [past, setPast] = useState<TimetableSlot[][]>([]);
  const [future, setFuture] = useState<TimetableSlot[][]>([]);
  const initialized = useRef(false);

  // Keep draft in sync when the source data changes (e.g. after generate/publish).
  if (!initialized.current && initial.length) {
    setEntries(initial);
    initialized.current = true;
  }

  const commit = useCallback((next: TimetableSlot[]) => {
    setPast((p) => [...p.slice(-49), entries]);
    setFuture([]);
    setEntries(next);
  }, [entries]);

  const undo = useCallback(() => {
    setPast((p) => {
      if (!p.length) return p;
      const prev = p[p.length - 1];
      if (!prev) return p;
      setFuture((f) => [...f, entries]);
      setEntries(prev);
      return p.slice(0, -1);
    });
  }, [entries]);

  const redo = useCallback(() => {
    setFuture((f) => {
      if (!f.length) return f;
      const next = f[f.length - 1];
      if (!next) return f;
      setPast((p) => [...p, entries]);
      setEntries(next);
      return f.slice(0, -1);
    });
  }, [entries]);

  const reset = useCallback((next: TimetableSlot[]) => {
    setEntries(next);
    setPast([]);
    setFuture([]);
    initialized.current = true;
  }, []);

  return { entries, setEntries, commit, undo, redo, reset, canUndo: past.length > 0, canRedo: future.length > 0 };
}
