"use client";

// PublicGrid — read-only 5×8 grid for the public schedule viewer (/s/{token}).
// Shows classroom (or teacher) × period cells with subject colors. No editing,
// no drag-drop — pure view (time_table.md §6.3 View by Classroom / Teacher).

import { useMemo } from "react";
import { cn } from "@/lib/utils";
import type { TimetableSlot } from "@/types/timetable";
import { DAY_LABELS } from "@/types/timetable";
import { BlockCard } from "./BlockCard";

interface PublicGridProps {
  entries: TimetableSlot[];
  /** "classroom" → rows are classrooms (filter by teacher optional) · "teacher" → rows are teachers */
  viewBy: "classroom" | "teacher";
  /** classroom or teacher NAME (not id) for filtering */
  filterValue: string;
  classrooms: string[];
  teachers: string[];
  onFilterChange: (value: string) => void;
}

export function PublicGrid({
  entries,
  viewBy,
  filterValue,
  classrooms,
  teachers,
  onFilterChange,
}: PublicGridProps) {
  const rows = useMemo(() => {
    const options = viewBy === "classroom" ? classrooms : teachers;
    const map = new Map<string, Map<number, TimetableSlot[]>>();
    for (const e of entries) {
      const key = viewBy === "classroom" ? e.classroom_name : e.teacher_name;
      const byPeriod = map.get(key) ?? new Map<number, TimetableSlot[]>();
      const list = byPeriod.get(e.period) ?? [];
      list.push(e);
      byPeriod.set(e.period, list);
      map.set(key, byPeriod);
    }
    return options
      .filter((o) => !filterValue || o === filterValue)
      .map((o) => ({ name: o, cells: map.get(o) ?? new Map() }));
  }, [entries, viewBy, classrooms, teachers, filterValue]);

  // Public viewer has no schedule config — derive period count from entries.
  const periodCount = useMemo(
    () => Math.max(8, ...entries.map((e) => e.period)),
    [entries]
  );

  const effectiveFilter = filterValue || (rows[0]?.name ?? "");

  return (
    <div className="space-y-3">
      {/* filter bar */}
      <div className="flex flex-wrap items-center gap-2">
        <div className="grid grid-cols-2 overflow-hidden rounded-lg border text-sm font-medium">
          <button
            onClick={() => onFilterChange("")}
            className={cn(
              "px-3 py-1.5",
              viewBy === "classroom" ? "bg-slate-800 text-white" : "bg-white text-slate-600"
            )}
          >
            ดูตามห้อง
          </button>
          <button
            onClick={() => onFilterChange("")}
            className={cn(
              "px-3 py-1.5",
              viewBy === "teacher" ? "bg-slate-800 text-white" : "bg-white text-slate-600"
            )}
          >
            ดูตามครู
          </button>
        </div>
        <select
          value={effectiveFilter}
          onChange={(e) => onFilterChange(e.target.value)}
          className="max-w-[260px] rounded border px-2 py-1.5 text-base"
          aria-label={viewBy === "classroom" ? "เลือกห้อง" : "เลือกครู"}
        >
          {rows.map((r) => (
            <option key={r.name} value={r.name}>
              {r.name}
            </option>
          ))}
        </select>
        <span className="text-sm text-slate-400">{rows.length} รายการ</span>
      </div>

      {/* grid */}
      <div className="overflow-x-auto rounded-xl border bg-white">
        <table className="w-full min-w-[640px] border-collapse">
          <thead>
            <tr>
              <th className="sticky left-0 z-10 border-b border-r bg-slate-50 p-2 text-left text-sm font-medium text-slate-500">
                {viewBy === "classroom" ? "ห้อง / คาบ" : "ครู / คาบ"}
              </th>
              {DAY_LABELS.map((d) => (
                <th key={d} className="border-b border-r bg-slate-50 p-2 text-center text-base font-semibold text-slate-700">
                  {d}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.name} className="align-top">
                <td className="sticky left-0 z-10 border-b border-r bg-slate-50 p-2 text-sm font-medium text-slate-600">
                  {row.name}
                </td>
                {DAY_LABELS.map((_, di) => {
                  const day = di + 1;
                  return (
                    <td key={di} className="h-16 w-[120px] border-b border-r p-1 align-top">
                      {Array.from({ length: periodCount }, (_, pi) => {
                        const period = pi + 1;
                        const cells: TimetableSlot[] = row.cells.get(period) ?? [];
                        const isSecondHalf = cells.some(
                          (c) =>
                            c.is_double_period &&
                            period > 1 &&
                            (row.cells.get(period - 1) ?? []).some((p: TimetableSlot) => p.block_id === c.block_id)
                        );
                        const first = cells[0];
                        if (!first || isSecondHalf) return null;
                        return (
                          <BlockCard
                            key={`${day}-${period}`}
                            subject={first.subject_area}
                            teacher={viewBy === "classroom" ? first.teacher_name : first.classroom_name}
                            room={first.room_name}
                            isHomeroom={first.is_homeroom}
                            isDoublePeriod={first.is_double_period}
                            isOutdoorPe={first.is_outdoor_pe}
                            isHeavySubject={first.is_heavy_subject}
                            compact
                            className="mb-0.5"
                          />
                        );
                      })}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}