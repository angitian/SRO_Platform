"use client";

// Schedule config editor — modal for editing one timetable's shape:
// periods_per_day (1–12), per-period times/types, lunch + PE-hot windows, and
// the optional solver constraints (max_consecutive / heavy_morning) as
// off | soft | hard selects.

import { useEffect, useState } from "react";
import { Loader2, X } from "lucide-react";
import { cn } from "@/lib/utils";
import { kruApi } from "@/lib/kru-api";
import type {
  ConstraintMode,
  SchedulePeriod,
  TimetableSchedule,
} from "@/types/timetable";

interface Props {
  schedule: TimetableSchedule;
  onClose: () => void;
  onSaved: (s: TimetableSchedule) => void;
  onError: (m: string) => void;
}

const MODE_OPTIONS: { value: ConstraintMode; label: string }[] = [
  { value: "off", label: "ปิด" },
  { value: "soft", label: "นุ่มนวล (soft)" },
  { value: "hard", label: "เข้มงวด (hard)" },
];

const PTYPE_OPTIONS = [
  { value: "class", label: "คาบสอน" },
  { value: "break", label: "พัก" },
  { value: "lunch", label: "พักเที่ยง" },
  { value: "assembly", label: "เข้าแถว" },
];

const OPT_MODE_OPTIONS = [
  { value: "fast", label: "เร็ว (fast)" },
  { value: "balanced", label: "สมดุล (balanced)" },
  { value: "deep", label: "ละเอียด (deep)" },
];

export function ScheduleConfigEditor({ schedule, onClose, onSaved, onError }: Props) {
  const [name, setName] = useState(schedule.name);
  const [daysPerWeek, setDaysPerWeek] = useState(schedule.days_per_week ?? 5);
  const [periodsPerDay, setPeriodsPerDay] = useState(schedule.periods_per_day);
  const [lunchText, setLunchText] = useState((schedule.lunch_periods ?? []).join(","));
  const [peHotText, setPeHotText] = useState((schedule.pe_hot_periods ?? []).join(","));
  const [maxMode, setMaxMode] = useState<ConstraintMode>(schedule.max_consecutive_mode);
  const [maxLimit, setMaxLimit] = useState(schedule.max_consecutive_limit);
  const [heavyMode, setHeavyMode] = useState<ConstraintMode>(schedule.heavy_morning_mode);
  const [optMode, setOptMode] = useState(schedule.optimization_mode ?? "balanced");
  const [balanceMode, setBalanceMode] = useState<ConstraintMode>(schedule.workload_balance_mode ?? "soft");
  const [spacingMode, setSpacingMode] = useState<ConstraintMode>(schedule.subject_day_spacing_mode ?? "soft");
  const [gapMode, setGapMode] = useState<ConstraintMode>(schedule.gap_clustering_mode ?? "off");
  const [ampmMode, setAmpmMode] = useState<ConstraintMode>(schedule.am_pm_free_mode ?? "off");
  const [periods, setPeriods] = useState<SchedulePeriod[]>(schedule.periods ?? []);
  const [saving, setSaving] = useState(false);

  // Resize the period-definition table when periods_per_day changes.
  useEffect(() => {
    setPeriods((prev) => {
      const next = [...prev];
      while (next.length < periodsPerDay) {
        const n = next.length + 1;
        next.push({
          period_num: n,
          start_time: null,
          end_time: null,
          period_type: "class",
          label: `คาบ ${n}`,
        });
      }
      return next.slice(0, periodsPerDay).map((p, i) => ({ ...p, period_num: i + 1 }));
    });
  }, [periodsPerDay]);

  const setPeriod = (i: number, patch: Partial<SchedulePeriod>) => {
    setPeriods((prev) => prev.map((p, j) => (j === i ? { ...p, ...patch } : p)));
  };

  const parseNums = (text: string) =>
    text
      .split(/[,\s]+/)
      .map((t) => parseInt(t, 10))
      .filter((n) => Number.isFinite(n) && n >= 1 && n <= 12);

  const handleSave = async () => {
    setSaving(true);
    try {
      const res = await kruApi.updateTimetableSchedule(schedule.id, {
        name,
        days_per_week: daysPerWeek,
        periods_per_day: periodsPerDay,
        lunch_periods: parseNums(lunchText),
        pe_hot_periods: parseNums(peHotText),
        max_consecutive_mode: maxMode,
        max_consecutive_limit: maxLimit,
        heavy_morning_mode: heavyMode,
        optimization_mode: optMode,
        workload_balance_mode: balanceMode,
        subject_day_spacing_mode: spacingMode,
        gap_clustering_mode: gapMode,
        am_pm_free_mode: ampmMode,
        periods: periods.map((p) => ({
          period_num: p.period_num,
          start_time: p.start_time || null,
          end_time: p.end_time || null,
          period_type: p.period_type,
          label: p.label || null,
        })),
      });
      onSaved(res.data as TimetableSchedule);
    } catch (e: any) {
      onError(e?.response?.data?.detail ?? e?.message ?? "บันทึกไม่สำเร็จ");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
      <div className="max-h-[90vh] w-full max-w-3xl overflow-y-auto rounded-lg bg-card shadow-xl">
        <div className="sticky top-0 flex items-center justify-between border-b bg-card px-4 py-3">
          <div>
            <div className="text-base font-bold">ตั้งค่าตารางสอน</div>
            <div className="text-xs text-muted-foreground">
              โครงสร้างคาบ + เวลา + เงื่อนไข solver (off / soft / hard)
            </div>
          </div>
          <button onClick={onClose} aria-label="ปิด" className="rounded p-1 hover:bg-accent">
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="space-y-4 p-4">
          {/* name + shape */}
          <div className="grid gap-3 md:grid-cols-4">
            <label className="text-sm md:col-span-2">
              ชื่อตาราง
              <input
                value={name}
                onChange={(e) => setName(e.target.value)}
                className="mt-1 w-full rounded border px-2 py-1.5 text-base"
              />
            </label>
            <label className="text-sm">
              วันสอนต่อสัปดาห์ (1–7)
              <input
                type="number"
                min={1}
                max={7}
                value={daysPerWeek}
                onChange={(e) =>
                  setDaysPerWeek(Math.max(1, Math.min(7, parseInt(e.target.value, 10) || 5)))
                }
                className="mt-1 w-full rounded border px-2 py-1.5 text-base"
              />
            </label>
            <label className="text-sm">
              คาบต่อวัน (1–12)
              <input
                type="number"
                min={1}
                max={12}
                value={periodsPerDay}
                onChange={(e) =>
                  setPeriodsPerDay(Math.max(1, Math.min(12, parseInt(e.target.value, 10) || 8)))
                }
                className="mt-1 w-full rounded border px-2 py-1.5 text-base"
              />
            </label>
          </div>

          {/* windows */}
          <div className="grid gap-3 md:grid-cols-2">
            <label className="text-sm">
              คาบพักเที่ยง (เลขคาบ คั่นด้วยจุลภาค)
              <input
                value={lunchText}
                onChange={(e) => setLunchText(e.target.value)}
                placeholder="เช่น 5"
                className="mt-1 w-full rounded border px-2 py-1.5 text-base"
              />
            </label>
            <label className="text-sm">
              คาบแดดร้อน — ห้ามพละกลางแจ้ง
              <input
                value={peHotText}
                onChange={(e) => setPeHotText(e.target.value)}
                placeholder="เช่น 4,5,6"
                className="mt-1 w-full rounded border px-2 py-1.5 text-base"
              />
            </label>
          </div>

          {/* optional solver constraints */}
          <div className="rounded-md border bg-muted/40 p-3">
            <div className="mb-2 text-sm font-semibold">เงื่อนไขเสริมของ solver</div>
            <div className="grid gap-3 md:grid-cols-3">
              <label className="text-sm">
                ห้ามสอนติดกัน
                <select
                  value={maxMode}
                  onChange={(e) => setMaxMode(e.target.value as ConstraintMode)}
                  className="mt-1 w-full rounded border px-2 py-1.5 text-base"
                >
                  {MODE_OPTIONS.map((o) => (
                    <option key={o.value} value={o.value}>{o.label}</option>
                  ))}
                </select>
              </label>
              <label className="text-sm">
                จำกัดสูงสุด (คาบ)
                <input
                  type="number"
                  min={2}
                  max={8}
                  value={maxLimit}
                  onChange={(e) => setMaxLimit(parseInt(e.target.value, 10) || 4)}
                  disabled={maxMode === "off"}
                  className="mt-1 w-full rounded border px-2 py-1.5 text-base disabled:opacity-40"
                />
              </label>
              <label className="text-sm">
                วิชาหนักช่วงเช้าเท่านั้น
                <select
                  value={heavyMode}
                  onChange={(e) => setHeavyMode(e.target.value as ConstraintMode)}
                  className="mt-1 w-full rounded border px-2 py-1.5 text-base"
                >
                  {MODE_OPTIONS.map((o) => (
                    <option key={o.value} value={o.value}>{o.label}</option>
                  ))}
                </select>
              </label>
            </div>
            {/* POC rule packs */}
            <div className="mt-3 grid gap-3 border-t pt-3 md:grid-cols-3">
              <label className="text-sm">
                โหมดการค้นหา solver
                <select
                  value={optMode}
                  onChange={(e) => setOptMode(e.target.value as typeof optMode)}
                  className="mt-1 w-full rounded border px-2 py-1.5 text-base"
                >
                  {OPT_MODE_OPTIONS.map((o) => (
                    <option key={o.value} value={o.value}>{o.label}</option>
                  ))}
                </select>
              </label>
              <label className="text-sm">
                สมดุลภาระงานรายวัน
                <select
                  value={balanceMode}
                  onChange={(e) => setBalanceMode(e.target.value as ConstraintMode)}
                  className="mt-1 w-full rounded border px-2 py-1.5 text-base"
                >
                  {MODE_OPTIONS.map((o) => (
                    <option key={o.value} value={o.value}>{o.label}</option>
                  ))}
                </select>
              </label>
              <label className="text-sm">
                กระจายวิชาเดิมในวันเดียวกัน
                <select
                  value={spacingMode}
                  onChange={(e) => setSpacingMode(e.target.value as ConstraintMode)}
                  className="mt-1 w-full rounded border px-2 py-1.5 text-base"
                >
                  {MODE_OPTIONS.map((o) => (
                    <option key={o.value} value={o.value}>{o.label}</option>
                  ))}
                </select>
              </label>
              <label className="text-sm">
                รวมคาบว่างให้เป็นกลุ่ม
                <select
                  value={gapMode}
                  onChange={(e) => setGapMode(e.target.value as ConstraintMode)}
                  className="mt-1 w-full rounded border px-2 py-1.5 text-base"
                >
                  {MODE_OPTIONS.map((o) => (
                    <option key={o.value} value={o.value}>{o.label}</option>
                  ))}
                </select>
              </label>
              <label className="text-sm">
                คาบว่างครึ่งวัน (เช้า/บ่าย)
                <select
                  value={ampmMode}
                  onChange={(e) => setAmpmMode(e.target.value as ConstraintMode)}
                  className="mt-1 w-full rounded border px-2 py-1.5 text-base"
                >
                  {MODE_OPTIONS.map((o) => (
                    <option key={o.value} value={o.value}>{o.label}</option>
                  ))}
                </select>
              </label>
            </div>
            <p className="mt-2 text-xs text-muted-foreground">
              off = ไม่บังคับ · soft = ลงโทษใน objective (ยืดหยุ่น) · hard = บังคับเด็ดขาด (อาจทำให้จัดไม่ได้)
            </p>
          </div>

          {/* period definitions */}
          <div>
            <div className="mb-2 text-sm font-semibold">
              นิยามคาบ ({periods.length} คาบ) — เวลาเริ่ม/จบ + ประเภท
            </div>
            <div className="max-h-64 overflow-y-auto rounded-md border">
              <table className="w-full text-sm">
                <thead className="sticky top-0 bg-muted">
                  <tr>
                    <th className="px-2 py-1.5 text-left">คาบ</th>
                    <th className="px-2 py-1.5 text-left">เริ่ม</th>
                    <th className="px-2 py-1.5 text-left">จบ</th>
                    <th className="px-2 py-1.5 text-left">ประเภท</th>
                    <th className="px-2 py-1.5 text-left">ป้าย</th>
                  </tr>
                </thead>
                <tbody>
                  {periods.map((p, i) => (
                    <tr key={p.period_num} className="border-t">
                      <td className="px-2 py-1 font-medium">{p.period_num}</td>
                      <td className="px-1 py-1">
                        <input
                          value={p.start_time ?? ""}
                          onChange={(e) => setPeriod(i, { start_time: e.target.value })}
                          placeholder="08:30"
                          className="w-16 rounded border px-1 py-0.5 text-sm"
                        />
                      </td>
                      <td className="px-1 py-1">
                        <input
                          value={p.end_time ?? ""}
                          onChange={(e) => setPeriod(i, { end_time: e.target.value })}
                          placeholder="09:20"
                          className="w-16 rounded border px-1 py-0.5 text-sm"
                        />
                      </td>
                      <td className="px-1 py-1">
                        <select
                          value={p.period_type}
                          onChange={(e) =>
                            setPeriod(i, { period_type: e.target.value as SchedulePeriod["period_type"] })
                          }
                          className={cn(
                            "rounded border px-1 py-0.5 text-sm",
                            p.period_type !== "class" && "bg-amber-50"
                          )}
                        >
                          {PTYPE_OPTIONS.map((o) => (
                            <option key={o.value} value={o.value}>{o.label}</option>
                          ))}
                        </select>
                      </td>
                      <td className="px-1 py-1">
                        <input
                          value={p.label ?? ""}
                          onChange={(e) => setPeriod(i, { label: e.target.value })}
                          placeholder={`คาบ ${p.period_num}`}
                          className="w-24 rounded border px-1 py-0.5 text-sm"
                        />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>

        <div className="sticky bottom-0 flex justify-end gap-2 border-t bg-card px-4 py-3">
          <button onClick={onClose} className="rounded-md border px-3 py-1.5 text-base">
            ยกเลิก
          </button>
          <button
            onClick={() => void handleSave()}
            disabled={saving || !name.trim()}
            className="flex items-center gap-1.5 rounded-md bg-violet-600 px-4 py-1.5 text-base font-medium text-white hover:bg-violet-700 disabled:opacity-50"
          >
            {saving && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
            บันทึกการตั้งค่า
          </button>
        </div>
      </div>
    </div>
  );
}
