"use client";

/**
 * CalendarFocusView — หน้า "กิจกรรมและแจ้งเตือน" (/plugins/kru/mission-control/calendar)
 * เน้น: ปฏิทินกิจกรรมโรงเรียน + ตารางรายวันตามวันที่เลือก
 * (Mission Control เต็มรูปแบบอยู่ที่ /plugins/kru/mission-control)
 */
import { useCallback, useEffect, useMemo, useState } from "react";
import { CalendarDays, Loader2, RefreshCw } from "lucide-react";
import { cn } from "@/lib/utils";
import { kruApi } from "@/lib/kru-api";
import { useAdminSchool } from "@/lib/context/admin-school-context";
import { AdminSchoolGate, AdminSchoolSelector } from "@/components/admin/AdminSchoolSelector";
import { SUBJECT_TH } from "@/lib/constants/kru-education";
import { EVENT_TYPE_LABELS, STATUS_LABELS, type CalendarEvent, type DailySlot } from "@/types/mission-control";

const EVENT_TYPE_STYLE: Record<string, string> = {
  HOLIDAY: "bg-red-100 text-red-700",
  CEREMONY: "bg-violet-100 text-violet-700",
  EXAM_PERIOD: "bg-blue-100 text-blue-700",
  ACTIVITY: "bg-emerald-100 text-emerald-700",
};

const STATUS_STYLE: Record<string, string> = {
  SCHEDULED: "bg-slate-100 text-slate-600",
  SUPPRESSED_BY_EVENT: "bg-red-100 text-red-700",
  SUBSTITUTED: "bg-amber-100 text-amber-700",
  COMPLETED: "bg-emerald-100 text-emerald-700",
  CANCELLED: "bg-slate-200 text-slate-500",
};

export function CalendarFocusView() {
  const { adminSchoolId, needsSchoolSelection } = useAdminSchool();
  const [events, setEvents] = useState<CalendarEvent[]>([]);
  const [daily, setDaily] = useState<DailySlot[]>([]);
  const [date, setDate] = useState(new Date().toISOString().slice(0, 10));
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [evRes, dayRes] = await Promise.all([
        kruApi.getCalendarEvents(),
        kruApi.getDailySchedule({ date }),
      ]);
      setEvents(evRes.data ?? []);
      setDaily(dayRes.data ?? []);
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? e?.message ?? "โหลดข้อมูลไม่สำเร็จ");
    } finally {
      setLoading(false);
    }
  }, [date]);

  useEffect(() => {
    if (needsSchoolSelection) return;
    load();
  }, [load, adminSchoolId, needsSchoolSelection]);

  const todayEvents = useMemo(
    () =>
      events.filter(
        (e) => date >= e.start_date.slice(0, 10) && date <= e.end_date.slice(0, 10)
      ),
    [events, date]
  );

  const sortedDaily = useMemo(() => [...daily].sort((a, b) => a.period - b.period), [daily]);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold">กิจกรรมและแจ้งเตือน</h1>
          <p className="text-sm text-muted-foreground">ปฏิทินโรงเรียน · ตารางรายวัน · งานครบกำหนด</p>
        </div>
        <div className="flex items-center gap-2">
          <AdminSchoolSelector />
          <input
            type="date"
            value={date}
            onChange={(e) => setDate(e.target.value)}
            className="rounded border px-2 py-1 text-sm"
            aria-label="เลือกวันที่"
          />
          <button
            onClick={load}
            className="rounded border px-2 py-1 text-sm text-muted-foreground hover:bg-accent"
            aria-label="รีโหลด"
          >
            <RefreshCw className="h-4 w-4" />
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">{error}</div>
      )}

      {/* admin must pick a school before the school-bound content loads */}
      <AdminSchoolGate>
      {loading ? (
        <div className="flex items-center justify-center py-16 text-muted-foreground">
          <Loader2 className="mr-2 h-5 w-5 animate-spin" /> กำลังโหลด...
        </div>
      ) : (
        <div className="grid gap-4 lg:grid-cols-2">
          {/* กิจกรรม */}
          <section className="rounded-xl border bg-card shadow-sm">
            <header className="flex items-center gap-2 border-b px-4 py-3">
              <CalendarDays className="h-4 w-4 text-violet-600" />
              <h2 className="text-sm font-semibold">กิจกรรมโรงเรียน</h2>
              <span className="ml-auto text-xs text-muted-foreground">{events.length} รายการ</span>
            </header>
            <div className="max-h-[420px] space-y-1.5 overflow-y-auto p-3">
              {events.length === 0 && (
                <p className="py-8 text-center text-sm text-muted-foreground">ยังไม่มีกิจกรรม</p>
              )}
              {events.map((e) => (
                <div
                  key={e.id}
                  className={cn(
                    "rounded-lg border px-3 py-2",
                    todayEvents.some((t) => t.id === e.id)
                      ? "border-violet-300 bg-violet-50/60"
                      : "border-slate-200"
                  )}
                >
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="text-sm font-medium">{e.title}</span>
                    <span className={cn("rounded-full px-1.5 py-0.5 text-[10px] font-medium", EVENT_TYPE_STYLE[e.event_type] ?? "bg-slate-100")}>
                      {EVENT_TYPE_LABELS[e.event_type] ?? e.event_type}
                    </span>
                  </div>
                  <p className="mt-0.5 text-[11px] text-muted-foreground">
                    {e.start_date} → {e.end_date}
                    {e.start_period_num ? ` · คาบ ${e.start_period_num}–${e.end_period_num ?? e.start_period_num}` : " · ทั้งวัน"}
                    {e.affects_teaching && <span className="text-amber-600"> · กระทบการสอน</span>}
                  </p>
                </div>
              ))}
            </div>
          </section>

          {/* ตารางรายวัน */}
          <section className="rounded-xl border bg-card shadow-sm">
            <header className="flex items-center gap-2 border-b px-4 py-3">
              <CalendarDays className="h-4 w-4 text-blue-600" />
              <h2 className="text-sm font-semibold">ตารางวัน {date}</h2>
              <span className="ml-auto text-xs text-muted-foreground">{sortedDaily.length} คาบ</span>
            </header>
            {todayEvents.length > 0 && (
              <div className="mx-3 mt-3 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
                กิจกรรมวันนี้: {todayEvents.map((e) => e.title).join(", ")}
              </div>
            )}
            <div className="space-y-1.5 p-3">
              {sortedDaily.length === 0 && (
                <p className="py-8 text-center text-sm text-muted-foreground">ยังไม่มีคาบสอนในวันนี้</p>
              )}
              {sortedDaily.map((s) => (
                <div key={s.id} className="flex items-center gap-3 rounded-lg border border-slate-200 px-3 py-2">
                  <div className="flex h-9 w-9 flex-shrink-0 flex-col items-center justify-center rounded-lg bg-slate-100 dark:bg-slate-800">
                    <span className="text-[9px] leading-none text-muted-foreground">คาบ</span>
                    <span className="text-sm font-bold leading-tight">{s.period}</span>
                  </div>
                  <div className="min-w-0 flex-1">
                    <p className="text-sm font-medium">
                      {s.subject_id ? SUBJECT_TH[s.subject_id] ?? s.subject_id : "—"}
                    </p>
                    <p className="text-[11px] text-muted-foreground">
                      {s.class_id ? `ห้อง ${s.class_id.slice(0, 8)}` : ""}
                    </p>
                  </div>
                  <span className={cn("rounded-full px-2 py-0.5 text-[10px] font-medium", STATUS_STYLE[s.operational_status] ?? "bg-slate-100")}>
                    {STATUS_LABELS[s.operational_status] ?? s.operational_status}
                  </span>
                </div>
              ))}
            </div>
          </section>
        </div>
      )}
      </AdminSchoolGate>
    </div>
  );
}
