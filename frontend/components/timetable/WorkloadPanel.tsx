"use client";

// WorkloadPanel — ขั้นตอน [5] ตรวจสอบภาระงานครู (logic.md §3.2):
// merge staff roster (ทุกครูจาก DB — รวมคนที่ยังไม่มีคาบ = 0 คาบ) กับ
// workload ที่คำนวณจาก timetable_entries ที่เผยแพร่ (คาบ/สัปดาห์,
// สูงสุด/วัน, คาบติดกัน, gap + heatmap 5×8). Filter: ทั้งหมด/มีคาบ/ยังไม่มีคาบ.

import { useCallback, useEffect, useMemo, useState } from "react";
import { BarChart3, Loader2, Users } from "lucide-react";
import { cn } from "@/lib/utils";
import { kruApi } from "@/lib/kru-api";
import type { WorkloadResponse, WorkloadRow } from "@/types/timetable";
import { DAY_LABELS, periodLabels } from "@/types/timetable";

interface WorkloadPanelProps {
  year: string;
  semester: string;
  onNotice: (msg: string) => void;
  onError: (msg: string) => void;
  scheduleId?: string | null;
  /** Step-1 teacher pool — empty/absent = all teachers */
  teacherFilter?: Set<string>;
}

const DAY_SHORT = ["จ", "อ", "พ", "พฤ", "ศ"];

interface RosterTeacher {
  id: string;
  full_name: string;
  department?: string | null;
  program_type?: string | null;
}

type FilterMode = "all" | "has" | "none";

export function WorkloadPanel({ year, semester, onError, scheduleId, teacherFilter }: WorkloadPanelProps) {
  const [workload, setWorkload] = useState<WorkloadResponse | null>(null);
  const [roster, setRoster] = useState<RosterTeacher[]>([]);
  const [loading, setLoading] = useState(true);
  const [selected, setSelected] = useState<string | null>(null);
  const [filter, setFilter] = useState<FilterMode>("all");

  const load = useCallback(async () => {
    setLoading(true);
    try {
      // roster ทุกคน + workload (เฉพาะครูที่มีคาบ) → merge ฝั่ง client
      const [wlRes, tRes] = await Promise.all([
        kruApi.getTimetableWorkload({
          academic_year: year,
          semester,
          ...(scheduleId ? { schedule_id: scheduleId } : {}),
        }),
        kruApi.getStaffTeachers({}),
      ]);
      setWorkload(wlRes.data);
      const tList: any[] = tRes?.data?.items ?? tRes?.data ?? [];
      setRoster(tList.map((t) => ({
        id: t.id,
        full_name: t.full_name || `${t.first_name ?? ""} ${t.last_name ?? ""}`.trim() || t.id,
        department: t.department ?? null,
        program_type: t.program_type ?? null,
      })));
    } catch (e: any) {
      onError(e?.response?.data?.detail ?? e?.message ?? "โหลดภาระงานไม่สำเร็จ");
    } finally {
      setLoading(false);
    }
  }, [year, semester, scheduleId, onError]);

  useEffect(() => {
    load();
  }, [load]);

  // merge: by teacher_id (Map dedupe) — ครู workload ที่ไม่อยู่ใน roster ยังโชว์;
  // ครู roster ที่ไม่มี workload = 0 คาบ
  const merged: WorkloadRow[] = useMemo(() => {
    const wlMap = new Map<string, WorkloadRow>((workload?.rows ?? []).map((r) => [r.teacher_id, r]));
    const rows = new Map<string, WorkloadRow>();
    for (const w of wlMap.values()) rows.set(w.teacher_id, w);
    for (const t of roster) {
      if (rows.has(t.id)) {
        const r = rows.get(t.id)!;
        if (!r.teacher_name || r.teacher_name === t.id) {
          rows.set(t.id, { ...r, teacher_name: t.full_name });
        }
      } else {
        rows.set(t.id, {
          teacher_id: t.id,
          teacher_name: t.full_name,
          periods_per_week: 0,
          max_per_day: 0,
          consecutive_max: 0,
          gaps: 0,
          daily: Array.from({ length: 5 }, () => Array(8).fill(false)),
        });
      }
    }
    return Array.from(rows.values()).sort(
      (a, b) => b.periods_per_week - a.periods_per_week || a.teacher_name.localeCompare(b.teacher_name, "th")
    );
  }, [workload, roster]);

  const filtered = useMemo(() => {
    let rows = merged;
    if (teacherFilter?.size) rows = rows.filter((r) => teacherFilter.has(r.teacher_id));
    if (filter === "has") return rows.filter((r) => r.periods_per_week > 0);
    if (filter === "none") return rows.filter((r) => r.periods_per_week === 0);
    return rows;
  }, [merged, filter, teacherFilter]);

  const selectedRow = useMemo(
    () => merged.find((r) => r.teacher_id === selected) ?? null,
    [merged, selected]
  );

  const totals = useMemo(() => {
    if (!merged.length) return null;
    const periods = merged.reduce((s, r) => s + r.periods_per_week, 0);
    const withLoad = merged.filter((r) => r.periods_per_week > 0).length;
    return { periods, teachers: merged.length, withLoad, avg: periods / merged.length };
  }, [merged]);

  const hasPublished = (workload?.published ?? false) || merged.some((r) => r.periods_per_week > 0);

  return (
    <div className="w-full space-y-4 p-2">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="flex items-center gap-2 text-xl font-bold text-slate-800">
            <BarChart3 className="h-5 w-5 text-violet-600" /> ขั้นตอน 5 — ตรวจสอบภาระงานครู
          </h2>
          <p className="text-base text-slate-500">
            ปี {year} · เทอม {semester} — ครูทุกคนจากทะเบียน (fatigue ≤5 คาบ/วัน, ไม่ติด 4+ คาบ, ลด gap)
          </p>
        </div>
      </div>

      {loading ? (
        <div className="py-10 text-center text-base text-muted-foreground">กำลังคำนวณภาระงาน...</div>
      ) : !hasPublished ? (
        <div className="rounded-xl border border-dashed p-8 text-center">
          <Users className="mx-auto mb-2 h-8 w-8 text-slate-300" />
          <p className="text-base text-slate-500">ยังไม่มีตารางที่เผยแพร่ — แสดงเฉพาะรายชื่อครูจากทะเบียน</p>
          <p className="mt-1 text-sm text-slate-400">
            ไปที่ "ตารางหลัก" (ขั้นตอน 6) → จัดตารางอัตโนมัติ → เผยแพร่ เพื่อดูภาระงานเต็ม
          </p>
        </div>
      ) : (
        <>
          {totals && (
            <div className="grid grid-cols-4 gap-3">
              <StatCard label="ครูทั้งหมด" value={totals.teachers} />
              <StatCard label="ครูที่มีคาบ" value={totals.withLoad} />
              <StatCard label="คาบรวม/สัปดาห์" value={totals.periods} />
              <StatCard label="เฉลี่ย คาบ/ครู" value={totals.avg.toFixed(1)} />
            </div>
          )}

          {/* filter */}
          <div className="flex flex-wrap items-center gap-1.5">
            <FilterChip active={filter === "all"} onClick={() => setFilter("all")} label={`ทั้งหมด (${merged.length})`} />
            <FilterChip active={filter === "has"} onClick={() => setFilter("has")} label={`มีคาบ (${merged.filter((r) => r.periods_per_week > 0).length})`} />
            <FilterChip active={filter === "none"} onClick={() => setFilter("none")} label={`ยังไม่มีคาบ (${merged.filter((r) => r.periods_per_week === 0).length})`} />
          </div>

          <div className="overflow-hidden rounded-xl border bg-white">
            <table className="w-full border-collapse text-base">
              <thead>
                <tr className="bg-slate-50 text-left text-sm text-slate-500">
                  <th className="border-b border-r p-2.5">ครู</th>
                  <th className="border-b border-r p-2.5 text-center">คาบ/สัปดาห์</th>
                  <th className="border-b border-r p-2.5 text-center">สูงสุด/วัน</th>
                  <th className="border-b border-r p-2.5 text-center">ติดกันสูงสุด</th>
                  <th className="border-b border-r p-2.5 text-center">ช่องว่าง (gap)</th>
                  <th className="border-b p-2.5 text-center">ตารางรายวัน</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((r) => (
                  <tr
                    key={r.teacher_id}
                    onClick={() => setSelected(selected === r.teacher_id ? null : r.teacher_id)}
                    className={cn(
                      "cursor-pointer border-b last:border-0 hover:bg-slate-50/60",
                      selected === r.teacher_id && "bg-violet-50/60",
                      r.periods_per_week === 0 && "opacity-60"
                    )}
                  >
                    <td className="p-2.5 font-medium text-slate-800">
                      {r.teacher_name}
                      {r.periods_per_week === 0 && (
                        <span className="ml-1.5 rounded bg-slate-100 px-1 py-0.5 text-xs text-slate-500">ยังไม่มีคาบ</span>
                      )}
                    </td>
                    <td className={cn("p-2.5 text-center", r.periods_per_week === 0 ? "text-slate-400" : "text-slate-600")}>
                      {r.periods_per_week}
                    </td>
                    <td className={cn("p-2.5 text-center", r.max_per_day > 5 ? "font-semibold text-red-600" : "text-slate-600")}>
                      {r.max_per_day || "—"}
                      {r.max_per_day > 5 && " ⚠️"}
                    </td>
                    <td className={cn("p-2.5 text-center", r.consecutive_max >= 4 ? "font-semibold text-amber-600" : "text-slate-600")}>
                      {r.consecutive_max || "—"}
                      {r.consecutive_max >= 4 && " ⚠️"}
                    </td>
                    <td className={cn("p-2.5 text-center", r.gaps > 2 ? "font-semibold text-amber-600" : "text-slate-600")}>
                      {r.gaps || "—"}
                    </td>
                    <td className="p-2.5">
                      <WeekHeatmap row={r} compact />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {selectedRow && selectedRow.periods_per_week > 0 && (
            <div className="rounded-xl border border-violet-200 bg-violet-50/50 p-4">
              <h3 className="mb-2 flex items-center gap-2 text-base font-semibold text-slate-800">
                <Users className="h-4 w-4 text-violet-600" /> {selectedRow.teacher_name} — ภาระงานรายวัน
              </h3>
              <WeekHeatmap row={selectedRow} />
            </div>
          )}
        </>
      )}
    </div>
  );
}

function StatCard({ label, value }: { label: string; value: number | string }) {
  return (
    <div className="rounded-xl border bg-white p-3 text-center">
      <div className="text-3xl font-bold text-slate-800">{value}</div>
      <div className="text-sm text-slate-500">{label}</div>
    </div>
  );
}

function FilterChip({ active, onClick, label }: { active: boolean; onClick: () => void; label: string }) {
  return (
    <button
      onClick={onClick}
      className={cn(
        "rounded-full border px-2.5 py-1 text-sm font-medium",
        active ? "border-violet-400 bg-violet-100 text-violet-700" : "border-slate-200 text-slate-600 hover:bg-slate-50"
      )}
    >
      {label}
    </button>
  );
}

function WeekHeatmap({ row, compact }: { row: WorkloadRow; compact?: boolean }) {
  const cell = compact ? "h-3 w-3" : "h-5 w-5";
  // daily mask columns follow the schedule's periods_per_day (dynamic from backend)
  const periodCount = row.daily[0]?.length ?? 8;
  const labels = periodLabels(periodCount);
  return (
    <div className={cn("flex gap-1", compact ? "justify-center" : "flex-col gap-1")}>
      {compact ? (
        <div className="flex items-center gap-1">
          {DAY_SHORT.map((d, di) => (
            <div key={d} className="flex gap-0.5">
              {Array.from({ length: periodCount }, (_, p) => (
                <span
                  key={p}
                  title={`${DAY_LABELS[di]} คาบ ${p + 1}${row.daily[di]?.[p] ? "" : " (ว่าง)"}`}
                  className={cn(cell, "rounded-sm", row.daily[di]?.[p] ? "bg-violet-500" : "bg-slate-100")}
                />
              ))}
            </div>
          ))}
        </div>
      ) : (
        <>
          <div className="flex gap-2">
            <div className="w-8" />
            {labels.map((p) => (
              <div key={p} className="w-5 text-center text-xs text-slate-400">{p.replace("คาบ ", "")}</div>
            ))}
          </div>
          {DAY_LABELS.map((d, di) => (
            <div key={d} className="flex items-center gap-2">
              <div className="w-8 text-xs text-slate-500">{DAY_SHORT[di]}</div>
              {Array.from({ length: periodCount }, (_, p) => (
                <span
                  key={p}
                  className={cn(cell, "rounded-sm", row.daily[di]?.[p] ? "bg-violet-500" : "bg-slate-100")}
                />
              ))}
            </div>
          ))}
        </>
      )}
    </div>
  );
}

export function WorkloadPanelLoading() {
  return (
    <div className="flex h-full items-center justify-center text-base text-muted-foreground">
      <Loader2 className="mr-2 h-4 w-4 animate-spin" /> กำลังโหลด...
    </div>
  );
}