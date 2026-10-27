"use client";

// Master weekly grid (5 วัน × 8 คาบ) for the Timetable Studio.
// Shows colored blocks, double-period merging, homeroom/activity badges,
// drag & drop with live green/gray candidate highlighting + conflict tooltips.

import { useMemo } from "react";
import { Lock, X } from "lucide-react";
import { cn } from "@/lib/utils";
import type { LessonBlock, TimetableSlot } from "@/types/timetable";
import { DAY_LABELS, periodLabels } from "@/types/timetable";
import { localCheckMove } from "./useTimetableDraft";
import { BlockCard } from "./BlockCard";

interface WeeklyGridProps {
  entries: TimetableSlot[];
  blocks: LessonBlock[];
  classroomsById: Map<string, string>;
  viewBy: "classroom" | "teacher";
  selectedClassroom: string;
  selectedTeacher: string;
  dragBlockId: string | null;
  setDragBlockId: (id: string | null) => void;
  onDrop: (day: number, period: number) => void;
  onUndo?: () => void;
  canUndo?: boolean;
  periodsPerDay?: number;
  peHotPeriods?: number[];
}

export function WeeklyGrid({
  entries,
  blocks,
  classroomsById,
  viewBy,
  selectedClassroom,
  selectedTeacher,
  dragBlockId,
  setDragBlockId,
  onDrop,
  onUndo,
  canUndo,
  periodsPerDay = 8,
  peHotPeriods = [4, 5, 6],
}: WeeklyGridProps) {
  const blockById = useMemo(() => new Map(blocks.map((b) => [b.id, b])), [blocks]);

  // Filter entries by the active view (classroom or teacher).
  const visible = useMemo(() => {
    if (viewBy === "teacher" && selectedTeacher) {
      return entries.filter(
        (e) => e.teacher_id === selectedTeacher || e.secondary_teacher_id === selectedTeacher
      );
    }
    if (viewBy === "classroom" && selectedClassroom) {
      return entries.filter((e) => e.classroom_id === selectedClassroom);
    }
    return entries;
  }, [entries, viewBy, selectedClassroom, selectedTeacher]);

  const cellMap = useMemo(() => {
    const map: Record<string, TimetableSlot[]> = {};
    for (const e of visible) {
      const key = `${e.day}-${e.period}`;
      (map[key] = map[key] ?? []).push(e);
    }
    return map;
  }, [visible]);

  // Candidate map while dragging: (day-period) → allowed / conflicts.
  const candidates = useMemo(() => {
    const map: Record<string, { allowed: boolean; conflicts: string[] }> = {};
    if (!dragBlockId) return map;
    const block = blockById.get(dragBlockId);
    if (!block) return map;
    for (let d = 1; d <= 5; d++) {
      for (let p = 1; p <= periodsPerDay; p++) {
        map[`${d}-${p}`] = localCheckMove(entries, blocks, block, d, p, classroomsById);
      }
    }
    return map;
  }, [dragBlockId, blockById, entries, blocks, classroomsById, periodsPerDay]);

  const dragging = dragBlockId ? blockById.get(dragBlockId) : null;
  const draggingTeacherIds = useMemo(() => {
    if (!dragging) return new Set<string>();
    const s = new Set<string>([dragging.teacher_id]);
    if (dragging.secondary_teacher_id) s.add(dragging.secondary_teacher_id);
    for (const t of dragging.class_teachers ?? []) s.add(t);
    return s;
  }, [dragging]);

  return (
    <div className="flex h-full flex-col overflow-hidden rounded-xl border bg-card shadow-sm">
      <div className="flex items-center justify-between border-b px-3 py-2">
        <div className="text-sm text-muted-foreground">
          {viewBy === "teacher"
            ? "มุมมองครู — แสดงเฉพาะคาบของครูที่เลือก"
            : `มุมมองห้องเรียน — ${(classroomsById.get(selectedClassroom) ?? selectedClassroom) || "—"}`}
        </div>
        {dragging ? (
          <span className="flex items-center gap-2 text-sm text-slate-600">
            กำลังย้าย <b>{dragging.subject_area}</b> · ช่องเขียว=วางได้ เทา=วางไม่ได้
          </span>
        ) : (
          <span className="text-sm text-muted-foreground">ลากบล็อกเพื่อย้ายคาบ · คลิกขวาเพื่อดูรายละเอียด</span>
        )}
      </div>

      <div className="min-h-0 flex-1 overflow-auto">
        <table className="w-full min-w-[720px] border-collapse">
          <thead>
            <tr>
              <th className="sticky left-0 z-10 border-b border-r bg-muted/60 p-2 text-left text-sm font-medium text-muted-foreground">
                คาบ
              </th>
              {DAY_LABELS.map((d, i) => (
                <th
                  key={d}
                  className={cn(
                    "border-b border-r p-2 text-center text-base font-semibold",
                    i % 2 === 1 ? "bg-muted/40" : "bg-muted/60"
                  )}
                >
                  {d}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {periodLabels(periodsPerDay).map((pl, pi) => {
              const period = pi + 1;
              return (
                <tr key={pl}>
                  <td className="sticky left-0 z-10 border-b border-r bg-muted/60 p-2 text-center text-sm font-medium text-muted-foreground">
                    {pl}
                    {peHotPeriods.includes(period) && (
                      <div className="text-xs text-orange-500">☀️</div>
                    )}
                  </td>
                  {DAY_LABELS.map((_, di) => {
                    const day = di + 1;
                    const key = `${day}-${period}`;
                    const cells = cellMap[key] ?? [];
                    const cand = candidates[key];
                    // hide the second half of a double-period block (merged visually)
                    const merged = cells.length > 0;
                    const isBlocked = cand && !cand.allowed;
                    return (
                      <td
                        key={di}
                        className={cn(
                          "relative h-[68px] border-b border-r p-1 align-top transition-colors",
                          di % 2 === 1 ? "bg-muted/20" : "bg-card",
                          cand?.allowed && "bg-emerald-50",
                          isBlocked && "bg-slate-100",
                          !merged && cand && !isBlocked && "ring-2 ring-inset ring-emerald-300",
                          isBlocked && "ring-2 ring-inset ring-slate-300"
                        )}
                        onDragOver={(e) => e.preventDefault()}
                        onDrop={() => onDrop(day, period)}
                      >
                        {merged ? (
                          cells.map((c) => {
                            const isSecondHalf =
                              c.is_double_period &&
                              period > 1 &&
                              (cellMap[`${day}-${period - 1}`] ?? []).some(
                                (prev) => prev.block_id === c.block_id
                              );
                            return (
                              <div key={c.entry_id} className="h-full">
                                {!isSecondHalf && (
                                  <BlockCard
                                    subject={c.subject_area}
                                    teacher={c.teacher_name}
                                    room={c.room_name}
                                    isHomeroom={c.is_homeroom}
                                    isDoublePeriod={c.is_double_period}
                                    isOutdoorPe={c.is_outdoor_pe}
                                    isHeavySubject={c.is_heavy_subject}
                                    mode={c.is_homeroom ? "master" : "master"}
                                    compact
                                    draggable
                                    onDragStart={() => setDragBlockId(c.block_id)}
                                    title={`${c.subject_area} · ${c.teacher_name}${c.room_name ? " · " + c.room_name : ""}`}
                                    className="h-full"
                                  />
                                )}
                              </div>
                            );
                          })
                        ) : (
                          <div className="flex h-full w-full items-center justify-center">
                            {cand && (
                              <div
                                className={cn(
                                  "flex items-center gap-1 rounded-full px-2 py-0.5 text-xs",
                                  cand.allowed
                                    ? "bg-emerald-500 text-white"
                                    : "bg-slate-400 text-white"
                                )}
                                title={cand.conflicts.join("\n")}
                              >
                                {cand.allowed ? "วางได้" : <X className="h-3 w-3" />}
                                {isBlocked && draggingTeacherIds.size > 0 && (
                                  <span className="hidden xl:inline max-w-[140px] truncate">
                                    {cand.conflicts[0]}
                                  </span>
                                )}
                              </div>
                            )}
                          </div>
                        )}
                      </td>
                    );
                  })}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <div className="flex items-center gap-2 border-t px-3 py-1.5 text-xs text-muted-foreground">
        <Lock className="h-3 w-3 text-violet-500" /> บล็อกตรึง (fixed)
        <span className="ml-2 rounded bg-orange-100 px-1 text-orange-600">☀️ คาบ 4–6</span>
        {onUndo && (
          <button
            onClick={onUndo}
            disabled={!canUndo}
            className="ml-auto rounded border px-2 py-0.5 hover:bg-accent disabled:opacity-40"
          >
            ย้อนกลับ (Undo)
          </button>
        )}
      </div>
    </div>
  );
}
