"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import {
  Bell,
  CalendarDays,
  CalendarRange,
  ChevronRight,
  ClipboardList,
  FileText,
  GraduationCap,
  Radar,
  Sparkles,
  Table2,
  UserCheck,
  Loader2,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { kruApi } from "@/lib/kru-api";
import { getUser } from "@/lib/auth";

const ROLE_LABELS: Record<string, string> = {
  teacher: "ครูผู้สอน",
  mep_head: "หัวหน้าวิชาการ MEP",
  academic_head: "หัวหน้าฝ่ายวิชาการ",
  school_admin: "ผู้ดูแลโรงเรียน",
  director: "ผู้อำนวยการ",
  admin: "ผู้ดูแลระบบ",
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

function isoToday(): string {
  const now = new Date();
  const m = String(now.getMonth() + 1).padStart(2, "0");
  const d = String(now.getDate()).padStart(2, "0");
  return `${now.getFullYear()}-${m}-${d}`;
}

interface DailySlot {
  id: string;
  period: number;
  subject_id?: string | null;
  operational_status: string;
}

interface ActionTask {
  id: string;
  title: string;
  due_datetime: string;
  is_completed: boolean;
}

interface CalendarEvent {
  id: string;
  title: string;
  event_type: string;
  start_date: string;
}

const STATUS_CLS: Record<string, string> = {
  SCHEDULED: "bg-slate-100 text-slate-600",
  SUPPRESSED_BY_EVENT: "bg-red-100 text-red-700",
  SUBSTITUTED: "bg-amber-100 text-amber-700",
  COMPLETED: "bg-emerald-100 text-emerald-700",
  CANCELLED: "bg-slate-200 text-slate-500",
};

export function RoleDashboard() {
  const user = getUser();
  const role = user?.role ?? "teacher";
  const isTeacherOnly = role === "teacher" || role === "mep_head";
  const isReadOnly = role === "director";
  const isManager = role === "school_admin" || role === "academic_head";

  const [slots, setSlots] = useState<DailySlot[]>([]);
  const [tasks, setTasks] = useState<ActionTask[]>([]);
  const [ledger, setLedger] = useState<{ teacher_id: string; teacher_name: string; approved_hours: number }[]>([]);
  const [events, setEvents] = useState<CalendarEvent[]>([]);
  const [loading, setLoading] = useState(true);
  const [errors, setErrors] = useState<string[]>([]);

  const load = useCallback(async () => {
    setLoading(true);
    setErrors([]);
    const results = await Promise.allSettled([
      kruApi.getDailySchedule({ date: isoToday() }),
      kruApi.getCalendarTasks(false),
      kruApi.getSubstituteLedger({}),
      kruApi.getCalendarEvents(),
    ]);
    if (results[0].status === "fulfilled") setSlots(results[0].value.data ?? []);
    else setErrors((e) => [...e, "ตารางวันนี้"]);
    if (results[1].status === "fulfilled") setTasks(results[1].value.data ?? []);
    else setErrors((e) => [...e, "งานด่วน"]);
    if (results[2].status === "fulfilled") setLedger(results[2].value.data ?? []);
    else setErrors((e) => [...e, "สอนแทน"]);
    if (results[3].status === "fulfilled") setEvents(results[3].value.data ?? []);
    else setErrors((e) => [...e, "กิจกรรม"]);
    setLoading(false);
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const dueSoonCount = useMemo(
    () => tasks.filter((t) => {
      const due = new Date(t.due_datetime).getTime();
      return !t.is_completed && due - Date.now() < 3 * 24 * 3600 * 1000;
    }).length,
    [tasks]
  );

  const myHours = useMemo(() => {
    if (isTeacherOnly) {
      // ledger auto-scoped server-side for teacher → single row
      return ledger.reduce((s, r) => s + r.approved_hours, 0);
    }
    return ledger.reduce((s, r) => s + r.approved_hours, 0);
  }, [ledger, isTeacherOnly]);

  const upcomingEvents = useMemo(
    () => events
      .filter((e) => new Date(e.start_date) >= new Date())
      .sort((a, b) => a.start_date.localeCompare(b.start_date))
      .slice(0, 3),
    [events]
  );

  const quickActions = useMemo(() => {
    const items = [
      { href: "/plugins/kru/mission-control", icon: Radar, label: "Mission Control", desc: "ปฏิทิน/งาน/pacing", color: "text-rose-600 bg-rose-50", show: !isReadOnly || isManager },
      { href: "/plugins/kru/timetable", icon: Table2, label: "ตารางสอน", desc: "จัดตาราง + สอนแทน", color: "text-emerald-600 bg-emerald-50", show: isManager },
      { href: "/plugins/kru/govdoc", icon: FileText, label: "GovDoc", desc: "สกัดคำสั่ง/หนังสือเวียน", color: "text-amber-600 bg-amber-50", show: isManager },
      { href: "/plugins/kru/gradebook", icon: GraduationCap, label: "สมุดคะแนน", desc: "คะแนนตามตัวชี้วัด", color: "text-teal-600 bg-teal-50", show: !isReadOnly },
      { href: "/plugins/kru/analytics", icon: Sparkles, label: "วิเคราะห์", desc: "ผลการเรียนรู้", color: "text-violet-600 bg-violet-50", show: !isReadOnly },
    ];
    return items.filter((i) => i.show);
  }, [isManager, isReadOnly]);

  if (loading) {
    return (
      <div className="flex min-h-[60vh] items-center justify-center text-muted-foreground">
        <Loader2 className="mr-2 h-5 w-5 animate-spin" /> กำลังโหลดภาพรวมวันนี้...
      </div>
    );
  }

  return (
    <div className="min-h-full space-y-8">
      {/* Header */}
      <div>
        <div className="mb-1 flex items-center gap-2">
          <Sparkles className="h-5 w-5 text-primary" />
          <span className="text-sm font-medium text-primary">SRO Platform V2</span>
        </div>
        <h1 className="text-3xl font-bold tracking-tight">
          สวัสดี, {user?.full_name || "ครู"}
        </h1>
        <p className="text-muted-foreground">
          {todayThai()} ·{" "}
          <span className="rounded bg-primary/10 px-1.5 py-0.5 text-xs font-medium text-primary">
            {ROLE_LABELS[role] ?? role}
          </span>
          {isReadOnly && <span className="ml-2 text-xs text-amber-600">(ดูอย่างเดียว)</span>}
        </p>
        {errors.length > 0 && (
          <p className="mt-2 text-xs text-amber-600">
            โหลดไม่ได้: {errors.join(", ")} — รีเฟรชอีกครั้ง
          </p>
        )}
      </div>

      {/* Row 1 — สรุปวันนี้ */}
      <section>
        <h2 className="mb-3 text-xs font-semibold uppercase tracking-widest text-muted-foreground">
          ภาพรวมวันนี้ <span className="normal-case tracking-normal text-muted-foreground/70">/ Today</span>
        </h2>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {/* ตารางวันนี้ */}
          <Link href="/plugins/kru/mission-control" className="group">
            <div className="h-full rounded-xl border bg-background p-4 transition-all hover:border-primary/40 hover:shadow-sm">
              <div className="mb-3 flex items-center justify-between">
                <div className="rounded-lg bg-blue-50 p-2.5 dark:bg-blue-950/60">
                  <CalendarRange className="h-5 w-5 text-blue-600 dark:text-blue-400" />
                </div>
                <ChevronRight className="h-4 w-4 text-muted-foreground opacity-0 transition-opacity group-hover:opacity-100" />
              </div>
              <p className="text-2xl font-bold">{slots.length}</p>
              <p className="text-sm font-medium">คาบวันนี้</p>
              {slots.slice(0, 3).map((s) => (
                <div key={s.id} className={cn("mt-1 rounded px-1.5 py-0.5 text-[11px]", STATUS_CLS[s.operational_status] ?? "bg-slate-100")}>
                  คาบ {s.period} · {s.subject_id ?? "—"}
                </div>
              ))}
            </div>
          </Link>

          {/* งานด่วน */}
          <Link href="/plugins/kru/mission-control" className="group">
            <div className="h-full rounded-xl border bg-background p-4 transition-all hover:border-primary/40 hover:shadow-sm">
              <div className="mb-3 flex items-center justify-between">
                <div className="rounded-lg bg-amber-50 p-2.5 dark:bg-amber-950/60">
                  <ClipboardList className="h-5 w-5 text-amber-600 dark:text-amber-400" />
                </div>
                <ChevronRight className="h-4 w-4 text-muted-foreground opacity-0 transition-opacity group-hover:opacity-100" />
              </div>
              <p className="text-2xl font-bold">{tasks.length}</p>
              <p className="text-sm font-medium">งานค้าง</p>
              {dueSoonCount > 0 && (
                <p className="mt-1 text-[11px] text-red-600">⚠ {dueSoonCount} รายการใกล้ครบกำหนด (≤3 วัน)</p>
              )}
              {tasks.slice(0, 2).map((t) => (
                <p key={t.id} className="mt-0.5 truncate text-[11px] text-slate-500">{t.title}</p>
              ))}
            </div>
          </Link>

          {/* สอนแทนสะสม */}
          <Link href="/plugins/kru/timetable" className="group">
            <div className="h-full rounded-xl border bg-background p-4 transition-all hover:border-primary/40 hover:shadow-sm">
              <div className="mb-3 flex items-center justify-between">
                <div className="rounded-lg bg-emerald-50 p-2.5 dark:bg-emerald-950/60">
                  <UserCheck className="h-5 w-5 text-emerald-600 dark:text-emerald-400" />
                </div>
                <ChevronRight className="h-4 w-4 text-muted-foreground opacity-0 transition-opacity group-hover:opacity-100" />
              </div>
              <p className="text-2xl font-bold">{myHours}</p>
              <p className="text-sm font-medium">{isTeacherOnly ? "ชั่วโมงสอนแทนสะสม (ฉัน)" : "ชั่วโมงสอนแทนสะสม (โรงเรียน)"}</p>
              {!isTeacherOnly && ledger.length > 0 && (
                <p className="mt-1 truncate text-[11px] text-slate-500">
                  {ledger[0]!.teacher_name} {ledger[0]!.approved_hours} คาบ
                </p>
              )}
            </div>
          </Link>

          {/* กิจกรรมถัดไป */}
          <Link href="/plugins/kru/mission-control" className="group">
            <div className="h-full rounded-xl border bg-background p-4 transition-all hover:border-primary/40 hover:shadow-sm">
              <div className="mb-3 flex items-center justify-between">
                <div className="rounded-lg bg-violet-50 p-2.5 dark:bg-violet-950/60">
                  <CalendarDays className="h-5 w-5 text-violet-600 dark:text-violet-400" />
                </div>
                <ChevronRight className="h-4 w-4 text-muted-foreground opacity-0 transition-opacity group-hover:opacity-100" />
              </div>
              <p className="text-2xl font-bold">{upcomingEvents.length}</p>
              <p className="text-sm font-medium">กิจกรรมถัดไป</p>
              {upcomingEvents.map((e) => (
                <p key={e.id} className="mt-0.5 truncate text-[11px] text-slate-500">
                  {e.start_date.slice(5)} · {e.title}
                </p>
              ))}
            </div>
          </Link>
        </div>
      </section>

      {/* Row 2 — Quick actions V2 */}
      <section>
        <h2 className="mb-3 text-xs font-semibold uppercase tracking-widest text-muted-foreground">
          ทางลัด <span className="normal-case tracking-normal text-muted-foreground/70">/ Quick Actions</span>
        </h2>
        <div className="grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-5">
          {quickActions.map(({ href, icon: Icon, label, desc, color }) => (
            <Link key={href} href={href} className="group">
              <div className="flex h-full flex-col gap-2 rounded-xl border bg-background p-4 transition-all hover:border-primary/40 hover:shadow-sm">
                <div className={cn("w-fit rounded-lg p-2.5", color.split(" ")[1])}>
                  <Icon className={cn("h-5 w-5", color.split(" ")[0])} />
                </div>
                <div>
                  <p className="text-sm font-medium leading-tight">{label}</p>
                  <p className="mt-0.5 text-xs text-muted-foreground leading-tight">{desc}</p>
                </div>
              </div>
            </Link>
          ))}
        </div>
      </section>

      {/* Notification hint */}
      <p className="flex items-center gap-1.5 text-xs text-muted-foreground">
        <Bell className="h-3.5 w-3.5" />
        การแจ้งเตือนอยู่ที่กระดิ่งมุมขวาบน (ตารางใหม่ / อนุมัติสอนแทน / งานใกล้ครบกำหนด)
      </p>
    </div>
  );
}
