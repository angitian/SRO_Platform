"use client";

// Variant-day editor — per-date master overrides (Timetable Studio).
// Master timetable stays untouched: blocks are PINNED (🔒 ตรึง), CUT (✂️ ตัด)
// or re-SOLVED for that day only (e.g. วันกีฬาสี / ครูไปอบรม).

import { useCallback, useEffect, useMemo, useState } from "react";
import {
  ArrowLeftRight,
  CalendarDays,
  CheckCircle2,
  Clock,
  Loader2,
  Lock,
  Plus,
  Scissors,
  Sparkles,
  Trash2,
  Undo2,
  X,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { kruApi } from "@/lib/kru-api";
import type { LessonBlock, TimetableSlot, VariantDay, VariantDayDetail, VariantSlot } from "@/types/timetable";
import { DAY_LABELS, periodLabels } from "@/types/timetable";
import { BlockCard } from "./BlockCard";

interface DayVariantViewProps {
  year: string;
  semester: string;
  blocks: LessonBlock[];
  entries: TimetableSlot[];
  onNotice: (msg: string) => void;
  onError: (msg: string) => void;
  periodsPerDay?: number;
  scheduleId?: string | null;
}

function nextWeekdayDate(base: Date): string {
  const d = new Date(base);
  let dow = d.getDay(); // 0=อาทิตย์
  while (dow === 0 || dow === 6) {
    d.setDate(d.getDate() + 1);
    dow = d.getDay();
  }
  return d.toISOString().slice(0, 10);
}

function weekdayOf(dateStr: string): number {
  // 1=จันทร์ .. 5=ศุกร์ (isoweekday)
  const d = new Date(`${dateStr}T00:00:00`);
  const iso = d.getDay() === 0 ? 7 : d.getDay();
  return iso;
}

export function DayVariantView({ year, semester, entries, onNotice, onError, periodsPerDay = 8, scheduleId }: DayVariantViewProps) {
  const labels = periodLabels(periodsPerDay);
  const [date, setDate] = useState(() => nextWeekdayDate(new Date()));
  const [variants, setVariants] = useState<VariantDay[]>([]);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [detail, setDetail] = useState<VariantDayDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [solving, setSolving] = useState(false);
  const [creating, setCreating] = useState(false);
  const [menu, setMenu] = useState<{ classroomId: string; period: number } | null>(null);
  const [movePeriod, setMovePeriod] = useState(1);
  const [showCreate, setShowCreate] = useState(false);
  const [newLabel, setNewLabel] = useState("");
  const [newReason, setNewReason] = useState("");

  const dow = weekdayOf(date);

  // Master preview for the selected weekday (client-side, no variant yet).
  const masterSlots = useMemo<VariantSlot[]>(() => {
    const byClassroom = new Map<string, string>();
    const cells = new Map<string, VariantSlot>();
    for (const e of entries) {
      if (e.day !== dow) continue;
      byClassroom.set(e.classroom_id, e.classroom_name);
      cells.set(`${e.classroom_id}-${e.period}`, {
        classroom_id: e.classroom_id,
        classroom_name: e.classroom_name,
        period: e.period,
        block_id: e.block_id,
        subject_area: e.subject_area,
        teacher_name: e.teacher_name,
        mode: "master",
        is_double_period: e.is_double_period,
        is_homeroom: e.is_homeroom,
        room_name: e.room_name,
        is_outdoor_pe: e.is_outdoor_pe,
        is_heavy_subject: e.is_heavy_subject,
      });
    }
    const out: VariantSlot[] = [];
    for (const [cid, cname] of byClassroom) {
      for (let p = 1; p <= 8; p++) {
        out.push(
          cells.get(`${cid}-${p}`) ?? {
            classroom_id: cid,
            classroom_name: cname,
            period: p,
            block_id: null,
            subject_area: null,
            teacher_name: null,
            mode: null,
            is_double_period: false,
            is_homeroom: false,
            room_name: null,
            is_outdoor_pe: false,
            is_heavy_subject: false,
          }
        );
      }
    }
    return out;
  }, [entries, dow]);

  const loadVariants = useCallback(async () => {
    try {
      const res = await kruApi.getTimetableVariants({ academic_year: year, semester });
      setVariants(res.data ?? []);
    } catch {
      /* non-fatal */
    }
  }, [year, semester]);

  const loadDetail = useCallback(
    async (id: string) => {
      setLoading(true);
      try {
        const res = await kruApi.getTimetableVariant(id);
        setDetail(res.data);
        setActiveId(id);
      } catch (e: any) {
        onError(e?.response?.data?.detail ?? e?.message ?? "โหลด variant ไม่สำเร็จ");
      } finally {
        setLoading(false);
      }
    },
    [onError]
  );

  // On mount / year-semester change: load variant list; auto-open a variant for
  // the selected date if one exists.
  useEffect(() => {
    loadVariants();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [loadVariants, date]);

  useEffect(() => {
    const existing = variants.find((v) => v.variant_date === date);
    if (existing) {
      if (activeId !== existing.id) loadDetail(existing.id);
      else setDetail((d) => (d && d.variant.id === existing.id ? d : d));
    } else {
      setActiveId(null);
      setDetail(null);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [variants, date]);

  const refreshDetail = useCallback(async () => {
    if (!activeId) return;
    const res = await kruApi.getTimetableVariant(activeId);
    setDetail(res.data);
  }, [activeId]);

  const createVariant = async () => {
    if (dow > 5) {
      onError("เลือกวันจันทร์–ศุกร์ ก่อนสร้างตารางปรับวัน");
      return;
    }
    setCreating(true);
    try {
      const res = await kruApi.createTimetableVariant({
        academic_year: year,
        semester,
        variant_date: date,
        label: newLabel || undefined,
        reason: newReason || undefined,
      });
      onNotice(`สร้างตารางปรับวัน ${date} แล้ว (draft)`);
      setShowCreate(false);
      setNewLabel("");
      setNewReason("");
      await loadVariants();
      await loadDetail(res.data.id);
    } catch (e: any) {
      onError(e?.response?.data?.detail ?? e?.message ?? "สร้าง variant ไม่สำเร็จ");
    } finally {
      setCreating(false);
    }
  };

  const pinBlock = async (blockId: string, period: number) => {
    if (!activeId) return;
    try {
      await kruApi.pinTimetableVariantBlock(activeId, blockId, period);
      onNotice(`ปักหมุดบล็อกไว้ที่คาบ ${period} แล้ว`);
      await refreshDetail();
    } catch (e: any) {
      onError(e?.response?.data?.detail ?? e?.message ?? "ปักหมุดไม่สำเร็จ");
    }
    setMenu(null);
  };

  const cutBlock = async (blockId: string) => {
    if (!activeId) return;
    try {
      await kruApi.cutTimetableVariantBlock(activeId, blockId);
      onNotice("ตัดบล็อกออกจากวันนี้แล้ว (ตารางหลักไม่เปลี่ยน)");
      await refreshDetail();
    } catch (e: any) {
      onError(e?.response?.data?.detail ?? e?.message ?? "ตัดออกไม่สำเร็จ");
    }
    setMenu(null);
  };

  const revertBlock = async (blockId: string) => {
    if (!activeId) return;
    try {
      await kruApi.revertTimetableVariantBlock(activeId, blockId);
      onNotice("คืนค่าบล็อกกลับตามตารางหลักแล้ว");
      await refreshDetail();
    } catch (e: any) {
      onError(e?.response?.data?.detail ?? e?.message ?? "คืนค่าไม่สำเร็จ");
    }
    setMenu(null);
  };

  const solveDay = async () => {
    if (!activeId) return;
    setSolving(true);
    try {
      const res = await kruApi.solveTimetableVariant(activeId, 15, scheduleId ?? undefined);
      const data = res.data as { status: string; conflicts: string[] };
      if (data.status === "INFEASIBLE") {
        onError(data.conflicts.join(" · ") || "จัดตารางวันนี้ไม่สำเร็จ — ตรวจสอบการปักหมุด/ตัด");
      } else {
        onNotice(`จัดตารางใหม่สำหรับวันนี้สำเร็จ (${data.status}) — ยืนยันผลแล้ว ดูได้จากตาราง`);
      }
      await refreshDetail();
    } catch (e: any) {
      onError(e?.response?.data?.detail ?? e?.message ?? "จัดตารางวันนี้ไม่สำเร็จ");
    } finally {
      setSolving(false);
    }
  };

  const toggleActivate = async () => {
    if (!activeId || !detail) return;
    try {
      if (detail.variant.status === "active") {
        await kruApi.deactivateTimetableVariant(activeId);
        onNotice("เปลี่ยนกลับเป็น draft แล้ว");
      } else {
        await kruApi.activateTimetableVariant(activeId);
        onNotice(`เปิดใช้ตารางปรับวัน ${date} แล้ว — มีผลเฉพาะวันนี้ ตารางหลักไม่เปลี่ยน`);
      }
      await refreshDetail();
    } catch (e: any) {
      onError(e?.response?.data?.detail ?? e?.message ?? "เปลี่ยนสถานะไม่สำเร็จ");
    }
  };

  const deleteVariant = async () => {
    if (!activeId) return;
    try {
      await kruApi.deleteTimetableVariant(activeId);
      onNotice("ลบตารางปรับวันแล้ว — กลับไปใช้ตารางหลัก");
      setActiveId(null);
      setDetail(null);
      await loadVariants();
    } catch (e: any) {
      onError(e?.response?.data?.detail ?? e?.message ?? "ลบไม่สำเร็จ");
    }
  };

  const slots = detail ? detail.slots : masterSlots;
  const classrooms = useMemo(() => {
    const map = new Map<string, string>();
    for (const s of slots) map.set(s.classroom_id, s.classroom_name);
    return Array.from(map.entries()).sort((a, b) => a[1].localeCompare(b[1], "th"));
  }, [slots]);

  return (
    <div className="flex h-full flex-col gap-3 overflow-hidden">
      {/* header controls */}
      <div className="flex flex-wrap items-center gap-2 rounded-xl border bg-card px-3 py-2 shadow-sm">
        <CalendarDays className="h-4 w-4 text-violet-600" />
        <input
          type="date"
          value={date}
          onChange={(e) => e.target.value && setDate(e.target.value)}
          className="rounded border px-2 py-1 text-base"
          aria-label="เลือกวันที่"
        />
        <span className="rounded bg-violet-100 px-2 py-1 text-sm font-medium text-violet-700">
          {DAY_LABELS[dow - 1] ?? "—"}
        </span>
        <span className="hidden rounded bg-slate-100 px-2 py-1 text-sm text-slate-600 sm:inline">
          ตารางหลักทั้งเทอมจะไม่ถูกเปลี่ยน
        </span>

        <div className="ml-auto flex flex-wrap items-center gap-2">
          {!activeId ? (
            <button
              onClick={() => setShowCreate((s) => !s)}
              className="flex items-center gap-1 rounded-md bg-violet-600 px-3 py-1.5 text-base text-white hover:bg-violet-700"
            >
              <Plus className="h-4 w-4" /> สร้างตารางปรับวันนี้
            </button>
          ) : (
            <>
              <button
                onClick={solveDay}
                disabled={solving}
                className="flex items-center gap-1 rounded-md bg-sky-600 px-3 py-1.5 text-base text-white hover:bg-sky-700 disabled:opacity-50"
              >
                {solving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
                จัดใหม่สำหรับวันนี้
              </button>
              <button
                onClick={toggleActivate}
                className={cn(
                  "flex items-center gap-1 rounded-md px-3 py-1.5 text-base text-white",
                  detail?.variant.status === "active"
                    ? "bg-amber-600 hover:bg-amber-700"
                    : "bg-emerald-600 hover:bg-emerald-700"
                )}
              >
                <CheckCircle2 className="h-4 w-4" />
                {detail?.variant.status === "active" ? "ยกเลิกการเปิดใช้" : "เปิดใช้ตารางนี้"}
              </button>
              <button
                onClick={deleteVariant}
                className="flex items-center gap-1 rounded-md border px-3 py-1.5 text-base text-red-600 hover:bg-red-50"
              >
                <Trash2 className="h-4 w-4" /> ลบ
              </button>
            </>
          )}
        </div>
      </div>

      {showCreate && !activeId && (
        <div className="flex flex-wrap items-center gap-2 rounded-xl border border-violet-200 bg-violet-50 p-3">
          <input
            value={newLabel}
            onChange={(e) => setNewLabel(e.target.value)}
            placeholder="ชื่อเหตุการณ์ เช่น วันกีฬาสี / ครูไปอบรม"
            className="min-w-[220px] flex-1 rounded border px-2 py-1.5 text-base"
          />
          <input
            value={newReason}
            onChange={(e) => setNewReason(e.target.value)}
            placeholder="รายละเอียด (ไม่บังคับ)"
            className="min-w-[180px] flex-1 rounded border px-2 py-1.5 text-base"
          />
          <button
            onClick={createVariant}
            disabled={creating}
            className="rounded-md bg-violet-600 px-3 py-1.5 text-base text-white hover:bg-violet-700 disabled:opacity-50"
          >
            {creating ? "กำลังสร้าง..." : "สร้าง"}
          </button>
          <button onClick={() => setShowCreate(false)} className="rounded-md px-2 py-1.5 text-base text-slate-500">
            ยกเลิก
          </button>
        </div>
      )}

      {/* variant switcher (existing days this term) */}
      {variants.length > 0 && (
        <div className="flex flex-wrap items-center gap-1.5 rounded-xl border bg-card px-3 py-2 shadow-sm">
          <Clock className="h-3.5 w-3.5 text-muted-foreground" />
          <span className="mr-1 text-sm text-muted-foreground">ตารางปรับวันที่สร้างไว้:</span>
          {variants.map((v) => (
            <button
              key={v.id}
              onClick={() => {
                setDate(v.variant_date);
                loadDetail(v.id);
              }}
              className={cn(
                "rounded-full border px-2.5 py-0.5 text-sm",
                activeId === v.id
                  ? "border-violet-400 bg-violet-100 text-violet-700"
                  : "border-slate-200 text-slate-600 hover:bg-slate-50"
              )}
            >
              {v.variant_date} {v.label ? `· ${v.label}` : ""}
              {v.status === "active" && <span className="ml-1 text-emerald-600">●</span>}
            </button>
          ))}
        </div>
      )}

      {/* day grid: rows = คาบ, columns = ห้อง */}
      <div className="min-h-0 flex-1 overflow-auto rounded-xl border bg-card shadow-sm">
        <table className="w-full min-w-[720px] border-collapse">
          <thead>
            <tr>
              <th className="sticky left-0 z-10 border-b border-r bg-muted/60 p-2 text-left text-sm font-medium text-muted-foreground">
                คาบ
              </th>
              {classrooms.map(([, name]) => (
                <th key={name} className="border-b border-r bg-muted/40 p-2 text-center text-base font-semibold">
                  {name}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {labels.map((pl, pi) => {
              const period = pi + 1;
              return (
                <tr key={pl}>
                  <td className="sticky left-0 z-10 border-b border-r bg-muted/60 p-2 text-center text-sm font-medium text-muted-foreground">
                    {pl}
                  </td>
                  {classrooms.map(([cid]) => {
                    const s = slots.find((x) => x.classroom_id === cid && x.period === period);
                    if (!s) return <td key={cid} className="border-b border-r p-1" />;
                    const isSecondHalf =
                      s.is_double_period && s.block_id && period > 1
                        ? slots.some(
                            (x) =>
                              x.classroom_id === cid && x.period === period - 1 && x.block_id === s.block_id
                          )
                        : false;
                    return (
                      <td key={cid} className="relative h-[68px] border-b border-r p-1 align-top">
                        {s.block_id ? (
                          <div className="relative h-full">
                            {!isSecondHalf && (
                              <BlockCard
                                subject={s.subject_area}
                                teacher={s.teacher_name}
                                room={s.room_name}
                                isHomeroom={s.is_homeroom}
                                isDoublePeriod={s.is_double_period}
                                isOutdoorPe={s.is_outdoor_pe}
                                isHeavySubject={s.is_heavy_subject}
                                mode={s.mode === "master" ? "master" : (s.mode as "pinned" | "solved" | "cut")}
                                compact
                                onClick={() => activeId && setMenu({ classroomId: cid, period })}
                                className="h-full"
                                title={
                                  s.mode === "master"
                                    ? "คาบตามตารางหลัก — คลิกเพื่อปักหมุด/ตัด"
                                    : s.mode === "pinned"
                                      ? "ปักหมุด (ตรึง) — คลิกเพื่อจัดการ"
                                      : s.mode === "solved"
                                        ? "จัดใหม่โดย solver — คลิกเพื่อจัดการ"
                                        : "ถูกตัดออกจากวันนี้"
                                }
                              />
                            )}
                            {menu && menu.classroomId === cid && menu.period === period && s.block_id && (
                              <div className="absolute left-0 top-full z-30 mt-1 w-48 rounded-lg border bg-white p-2 shadow-lg">
                                <div className="mb-1 flex items-center justify-between text-sm font-semibold text-slate-700">
                                  {s.subject_area}
                                  <button onClick={() => setMenu(null)} aria-label="ปิด">
                                    <X className="h-3.5 w-3.5 text-slate-400" />
                                  </button>
                                </div>
                                {s.mode !== "pinned" && (
                                  <button
                                    onClick={() => s.block_id && pinBlock(s.block_id, period)}
                                    className="flex w-full items-center gap-1.5 rounded px-2 py-1 text-left text-sm text-violet-700 hover:bg-violet-50"
                                  >
                                    <Lock className="h-3.5 w-3.5" /> ปักหมุดที่คาบนี้
                                  </button>
                                )}
                                <div className="flex items-center gap-1.5 px-2 py-1 text-sm text-slate-600">
                                  <ArrowLeftRight className="h-3.5 w-3.5" /> ย้ายไปคาบ
                                  <select
                                    value={movePeriod}
                                    onChange={(e) => setMovePeriod(Number(e.target.value))}
                                    className="rounded border px-1 py-0.5 text-sm"
                                  >
                                    {labels.map((p, i) => (
                                      <option key={p} value={i + 1}>
                                        {p}
                                      </option>
                                    ))}
                                  </select>
                                  <button
                                    onClick={() => s.block_id && pinBlock(s.block_id, movePeriod)}
                                    className="rounded bg-slate-700 px-1.5 py-0.5 text-white hover:bg-slate-800"
                                  >
                                    ไป
                                  </button>
                                </div>
                                {s.mode !== "cut" && (
                                  <button
                                    onClick={() => s.block_id && cutBlock(s.block_id)}
                                    className="flex w-full items-center gap-1.5 rounded px-2 py-1 text-left text-sm text-red-600 hover:bg-red-50"
                                  >
                                    <Scissors className="h-3.5 w-3.5" /> ตัดออกจากวันนี้
                                  </button>
                                )}
                                {s.mode !== "master" && (
                                  <button
                                    onClick={() => s.block_id && revertBlock(s.block_id)}
                                    className="flex w-full items-center gap-1.5 rounded px-2 py-1 text-left text-sm text-slate-600 hover:bg-slate-50"
                                  >
                                    <Undo2 className="h-3.5 w-3.5" /> คืนค่าตามตารางหลัก
                                  </button>
                                )}
                              </div>
                            )}
                          </div>
                        ) : (
                          <div className="flex h-full w-full items-center justify-center">
                            {activeId && (
                              <button
                                onClick={() => setMenu(null)}
                                className="rounded bg-slate-100 px-2 py-0.5 text-xs text-slate-400 hover:bg-slate-200"
                              >
                                ว่าง
                              </button>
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

      <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
        <Lock className="h-3 w-3 text-violet-600" /> ปักหมุด
        <Scissors className="h-3 w-3 text-red-500" /> ตัดออก
        <Sparkles className="h-3 w-3 text-sky-600" /> จัดใหม่โดย solver
        <span className="rounded bg-slate-100 px-1.5 py-0.5">ไม่มีป้าย = ตามตารางหลัก</span>
        {loading && <Loader2 className="ml-auto h-4 w-4 animate-spin" />}
      </div>
    </div>
  );
}
