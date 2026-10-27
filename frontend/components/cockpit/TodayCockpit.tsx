"use client";

/**
 * TodayCockpit — หน้าแรกใหม่ ("ภาพรวมวันนี้") — 3 โซน:
 * Zone 1: ตารางวันนี้ (DailyTimelineZone)
 * Zone 2: งานด่วน (ActionTasksZone)
 * Zone 3: Pacing Radar / สอนแทน+สัปดาห์ข้างหน้า (PacingRadarZone — สลับตาม role)
 *
 * Data: GET /kru/calendar/daily ×5 วัน + /tasks + /events + (pacing | ledger)
 * ทั้งหมดผ่าน proxy :3000 (AGENTS 8)
 */
import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { Building2, Loader2, Sparkles } from "lucide-react";
import { selectEffectiveRole, useAuthStore } from "@/lib/store/auth-store";
import { useAppMode } from "@/lib/context/app-mode-context";
import { kruApi } from "@/lib/kru-api";
import { SUBJECT_TH } from "@/lib/constants/kru-education";
import type { CalendarEvent } from "@/types/mission-control";
import {
  buildDayHorizon,
  computeTaskUrgency,
  type CockpitTaskItem,
  type CoursePacingSummary,
  type DailyScheduleSlot,
  type DayHorizonStatus,
} from "@/types/cockpit";
import { DailyTimelineZone } from "./DailyTimelineZone";
import { ActionTasksZone } from "./ActionTasksZone";
import { PacingRadarZone } from "./PacingRadarZone";

const ROLE_LABELS: Record<string, string> = {
  teacher: "ครูผู้สอน",
  mep_head: "หัวหน้าวิชาการ MEP",
  academic_head: "หัวหน้าฝ่ายวิชาการ",
  school_admin: "ผู้ดูแลโรงเรียน",
  director: "ผู้อำนวยการ",
  admin: "ผู้ดูแลระบบ",
  viewer: "ผู้ชม",
};

const THAI_DAYS = ["อาทิตย์", "จันทร์", "อังคาร", "พุธ", "พฤหัส", "ศุกร์", "เสาร์"];
const THAI_MONTHS = [
  "มกราคม", "กุมภาพันธ์", "มีนาคม", "เมษายน", "พฤษภาคม", "มิถุนายน",
  "กรกฎาคม", "สิงหาคม", "กันยายน", "ตุลาคม", "พฤศจิกายน", "ธันวาคม",
];

function todayThai(): string {
  const now = new Date();
  return `${THAI_DAYS[now.getDay()]}ที่ ${now.getDate()} ${THAI_MONTHS[now.getMonth()]} ${now.getFullYear() + 543}`;
}

function iso(date: Date): string {
  const m = String(date.getMonth() + 1).padStart(2, "0");
  const d = String(date.getDate()).padStart(2, "0");
  return `${date.getFullYear()}-${m}-${d}`;
}

function addDays(isoDate: string, days: number): string {
  const d = new Date(`${isoDate}T00:00:00`);
  d.setDate(d.getDate() + days);
  return iso(d);
}

export function TodayCockpit() {
  const userRole = useAuthStore(selectEffectiveRole);
  const { currentMode, academicYear, term } = useAppMode();
  const role = userRole ?? "teacher";
  const isPacingRole = ["school_admin", "academic_head", "admin"].includes(role);

  const todayIso = useMemo(() => iso(new Date()), []);
  const horizonDates = useMemo(
    () => Array.from({ length: 5 }, (_, i) => addDays(todayIso, i)),
    [todayIso]
  );

  const [slotsByDay, setSlotsByDay] = useState<Record<string, DailyScheduleSlot[]>>({});
  const [tasks, setTasks] = useState<CockpitTaskItem[]>([]);
  const [events, setEvents] = useState<CalendarEvent[]>([]);
  const [pacing, setPacing] = useState<CoursePacingSummary[]>([]);
  const [substituteHours, setSubstituteHours] = useState(0);
  const [completingIds, setCompletingIds] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [errors, setErrors] = useState<string[]>([]);
  // บัญชีที่ยังไม่มี teacher profile/school — calendar API จะ 403 ทั้งหมด
  const [noSchoolContext, setNoSchoolContext] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setErrors([]);
    setNoSchoolContext(false);
    const fromDate = addDays(todayIso, -1);
    const toDate = addDays(todayIso, 7);
    const calls: Promise<unknown>[] = [
      ...horizonDates.map((d) => kruApi.getDailySchedule({ date: d })),
      kruApi.getCalendarTasks(false),
      kruApi.getCalendarEvents({ from_date: fromDate, to_date: toDate }),
    ];
    if (isPacingRole) {
      calls.push(
        kruApi.getPacing({ academic_year: academicYear, term }),
        kruApi.getClassrooms({})
      );
    } else {
      calls.push(kruApi.getSubstituteLedger({}));
    }
    const results = await Promise.allSettled(calls);

    // calendar APIs ต้องการ teacher profile + school — 403 ทั้งหมด = ยังไม่มีโรงเรียน
    const firstDaily: any = results[0];
    if (
      firstDaily?.status === "rejected" &&
      firstDaily.reason?.response?.status === 403
    ) {
      setNoSchoolContext(true);
    }

    const daySlots: Record<string, DailyScheduleSlot[]> = {};
    horizonDates.forEach((d, i) => {
      const r: any = results[i];
      if (r?.status === "fulfilled") daySlots[d] = r.value?.data ?? [];
      else daySlots[d] = [];
    });
    setSlotsByDay(daySlots);

    const idx = horizonDates.length;
    if (results[idx]?.status === "fulfilled") {
      const raw = (results[idx] as PromiseFulfilledResult<any>).value?.data ?? [];
      setTasks(
        raw.map((t: any) => {
          const { urgency, days_overdue } = computeTaskUrgency(t.due_datetime);
          return { ...t, urgency, days_overdue } as CockpitTaskItem;
        })
      );
    } else setErrors((e) => [...e, "งานด่วน"]);

    if (results[idx + 1]?.status === "fulfilled") {
      setEvents((results[idx + 1] as PromiseFulfilledResult<any>).value?.data ?? []);
    } else setErrors((e) => [...e, "กิจกรรม"]);

    if (isPacingRole) {
      const paceRes = results[idx + 2];
      const clsRes = results[idx + 3];
      if (paceRes?.status === "fulfilled" && clsRes?.status === "fulfilled") {
        const radar: any[] = (paceRes as PromiseFulfilledResult<any>).value?.data?.risk_radar ?? [];
        const classrooms = (clsRes as PromiseFulfilledResult<any>).value?.data?.items ?? [];
        const nameById = new Map<string, string>(
          classrooms.map((c: any) => [c.id, c.name] as [string, string])
        );
        setPacing(
          radar.map((r) => ({
            tracker_id: r.tracker_id,
            class_id: r.class_id,
            classroom_name: nameById.get(r.class_id) ?? "—",
            subject_id: r.subject_id,
            subject_name: SUBJECT_TH[r.subject_id] ?? r.subject_id,
            scheduled: r.scheduled,
            lost: r.lost,
            taught: r.taught,
            made_up: r.made_up,
            mandated: r.mandated,
            pacing_status: r.pacing_status,
            attendance_pct: r.mandated ? Math.round((r.taught / r.mandated) * 100) : 100,
          }))
        );
      } else if (paceRes?.status === "fulfilled") {
        setPacing([]);
      } else {
        setPacing([]);
        setErrors((e) => [...e, "Pacing"]);
      }
    } else {
      const ledgerRes = results[idx + 2];
      if (ledgerRes?.status === "fulfilled") {
        const rows: any[] = (ledgerRes as PromiseFulfilledResult<any>).value?.data ?? [];
        setSubstituteHours(rows.reduce((s, r) => s + (r.approved_hours ?? 0), 0));
      } else setErrors((e) => [...e, "สอนแทน"]);
    }
    setLoading(false);
  }, [todayIso, horizonDates, isPacingRole, academicYear, term]);

  useEffect(() => {
    load();
  }, [load]);

  const completeTask = useCallback(
    async (taskId: string) => {
      if (completingIds.includes(taskId)) return;
      setCompletingIds((ids) => [...ids, taskId]);
      try {
        await kruApi.completeCalendarTask(taskId);
        await load();
      } catch {
        setErrors((e) => [...e, "ติ๊กเสร็จ"]);
      } finally {
        setCompletingIds((ids) => ids.filter((id) => id !== taskId));
      }
    },
    [completingIds, load]
  );

  const horizon: DayHorizonStatus[] = useMemo(() => {
    const suppressedByDay = new Map<string, number[]>();
    Object.entries(slotsByDay).forEach(([day, daySlots]) => {
      const suppressed = daySlots
        .filter((s) => s.operational_status === "SUPPRESSED_BY_EVENT")
        .map((s) => s.period);
      if (suppressed.length) suppressedByDay.set(day, suppressed);
    });
    return buildDayHorizon(new Date(`${todayIso}T00:00:00`), 5, events, suppressedByDay);
  }, [todayIso, slotsByDay, events]);

  const todaySlots = slotsByDay[todayIso] ?? [];

  if (loading) {
    return (
      <div className="flex min-h-[60vh] items-center justify-center text-muted-foreground">
        <Loader2 className="mr-2 h-5 w-5 animate-spin" /> กำลังโหลดภาพรวมวันนี้...
      </div>
    );
  }

  // ยังไม่มี teacher profile/school — ระบบตาราง/งานต้องมีบริบทโรงเรียน
  if (noSchoolContext) {
    return (
      <div className="mx-auto max-w-lg rounded-xl border bg-card p-8 text-center shadow-sm">
        <Building2 className="mx-auto mb-3 h-10 w-10 text-muted-foreground" />
        <h1 className="text-lg font-bold">ยังไม่มีข้อมูลโรงเรียน</h1>
        <p className="mt-2 text-sm text-muted-foreground">
          ภาพรวมวันนี้ (ตารางสอน/งานด่วน/กิจกรรม) ต้องมีบัญชีครูที่ผูกกับโรงเรียน
          — ติดต่อผู้ดูแลโรงเรียนเพื่อตั้งค่า หรือตรวจสอบโปรไฟล์ที่{" "}
          <Link href="/plugins/kru/profile" className="text-blue-600 hover:underline dark:text-blue-400">
            ประวัติส่วนตัว
          </Link>
        </p>
      </div>
    );
  }

  return (
    <div className="min-h-full space-y-6">
      {/* Header */}
      <div>
        <div className="mb-1 flex items-center gap-2">
          <Sparkles className="h-5 w-5 text-primary" />
          <span className="text-sm font-medium text-primary">SRO Platform V2</span>
          <span className="rounded bg-indigo-50 px-1.5 py-0.5 text-[11px] font-medium text-indigo-600 dark:bg-indigo-950/60 dark:text-indigo-300">
            {currentMode === "SCHOOL" ? "โหมดโรงเรียน" : "โหมดอิสระ"}
          </span>
        </div>
        <h1 className="text-3xl font-bold tracking-tight">ภาพรวมวันนี้</h1>
        <p className="text-muted-foreground">
          {todayThai()} ·{" "}
          <span className="rounded bg-primary/10 px-1.5 py-0.5 text-xs font-medium text-primary">
            {ROLE_LABELS[role] ?? role}
          </span>
        </p>
        {errors.length > 0 && (
          <p className="mt-2 text-xs text-amber-600">
            โหลดไม่ได้: {errors.join(", ")} — รีเฟรชอีกครั้ง
          </p>
        )}
      </div>

      {/* Zone 1 + 2 — desktop 2 คอลัมน์, mobile 1 คอลัมน์ */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <DailyTimelineZone slots={todaySlots} events={events} date={todayIso} />
        <ActionTasksZone tasks={tasks} onComplete={completeTask} completingIds={completingIds} />
      </div>

      {/* Zone 3 — กว้างเต็มบรรทัด (สลับตาม role) */}
      <PacingRadarZone
        variant={isPacingRole ? "pacing" : "teacher"}
        pacing={pacing}
        horizon={horizon}
        substituteHours={substituteHours}
      />

      <p className="text-xs text-muted-foreground">
        ข้อมูลจาก Mission Control —{" "}
        <Link href="/plugins/kru/mission-control" className="text-blue-600 hover:underline dark:text-blue-400">
          เปิดหน้าจัดการปฏิทิน/งาน
        </Link>
      </p>
    </div>
  );
}
