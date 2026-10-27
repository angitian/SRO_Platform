"use client";

/**
 * DailyTimelineZone — Zone 1 ของ Today Cockpit: ตารางสอนวันนี้ (chronological)
 * - badge สอนแทน amber (SUBSTITUTED / actual != assigned)
 * - คาบที่ถูกกิจกรรมงด (SUPPRESSED_BY_EVENT) ขึ้นเหตุการณ์
 * - แสดงห้องเรียน + ครู (enriched จาก backend GET /kru/calendar/daily)
 */
import { CalendarDays, MapPin, UserCheck, UserRound } from "lucide-react";
import { cn } from "@/lib/utils";
import { SUBJECT_ICON, SUBJECT_TH } from "@/lib/constants/kru-education";
import { PERIOD_LABELS } from "@/types/timetable";
import { STATUS_LABELS, type CalendarEvent } from "@/types/mission-control";
import type { DailyScheduleSlot } from "@/types/cockpit";

const SLOT_CARD_STYLE: Record<string, string> = {
  SCHEDULED: "border-slate-200 bg-white",
  SUPPRESSED_BY_EVENT: "border-red-200 bg-red-50/70",
  SUBSTITUTED: "border-amber-300 bg-amber-50",
  COMPLETED: "border-emerald-200 bg-emerald-50/60",
  CANCELLED: "border-slate-200 bg-slate-100 opacity-60",
};

const STATUS_BADGE: Record<string, string> = {
  SCHEDULED: "bg-slate-100 text-slate-600",
  SUPPRESSED_BY_EVENT: "bg-red-100 text-red-700",
  SUBSTITUTED: "bg-amber-100 text-amber-700",
  COMPLETED: "bg-emerald-100 text-emerald-700",
  CANCELLED: "bg-slate-200 text-slate-500 line-through",
};

export function DailyTimelineZone({
  slots,
  events,
  date,
}: {
  slots: DailyScheduleSlot[];
  events: CalendarEvent[];
  date: string; // ISO yyyy-mm-dd
}) {
  const dayEvents = events.filter(
    (e) => date >= e.start_date.slice(0, 10) && date <= e.end_date.slice(0, 10)
  );
  const sorted = [...slots].sort((a, b) => a.period - b.period);

  if (sorted.length === 0) {
    return (
      <section className="rounded-xl border bg-card shadow-sm">
        <header className="flex items-center gap-2 border-b px-4 py-3">
          <CalendarDays className="h-4 w-4 text-blue-600 dark:text-blue-400" />
          <h2 className="text-sm font-semibold">ตารางวันนี้</h2>
          <span className="ml-auto text-xs text-muted-foreground">{date}</span>
        </header>
        <div className="px-4 py-10 text-center text-sm text-muted-foreground">
          วันนี้ไม่มีคาบสอน 🎉
        </div>
      </section>
    );
  }

  return (
    <section className="rounded-xl border bg-card shadow-sm">
      <header className="flex items-center gap-2 border-b px-4 py-3">
        <CalendarDays className="h-4 w-4 text-blue-600 dark:text-blue-400" />
        <h2 className="text-sm font-semibold">ตารางวันนี้</h2>
        <span className="ml-auto text-xs text-muted-foreground">{date}</span>
      </header>

      {/* เหตุการณ์วันนี้ */}
      {dayEvents.length > 0 && (
        <div className="mx-4 mt-3 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
          {dayEvents.map((e) => (
            <p key={e.id} className="flex items-center gap-1.5">
              <span className="font-medium">กิจกรรมวันนี้:</span> {e.title}
              {e.start_period_num ? ` (คาบ ${e.start_period_num}–${e.end_period_num ?? e.start_period_num})` : " (ทั้งวัน)"}
            </p>
          ))}
        </div>
      )}

      <div className="space-y-2 p-4">
        {sorted.map((slot) => {
          const isSubstitute =
            slot.operational_status === "SUBSTITUTED" ||
            (!!slot.actual_teacher_id && slot.actual_teacher_id !== slot.assigned_teacher_id);
          const subjectLabel = slot.subject_id ? SUBJECT_TH[slot.subject_id] ?? slot.subject_id : "—";
          const subjectIcon = slot.subject_id ? SUBJECT_ICON[slot.subject_id] ?? "📚" : "📚";
          return (
            <div
              key={slot.id}
              className={cn(
                "flex items-start gap-3 rounded-lg border p-3 transition-shadow hover:shadow-sm",
                SLOT_CARD_STYLE[slot.operational_status] ?? SLOT_CARD_STYLE.SCHEDULED
              )}
            >
              {/* period badge */}
              <div className="flex h-11 w-11 flex-shrink-0 flex-col items-center justify-center rounded-lg bg-slate-100 dark:bg-slate-800">
                <span className="text-[10px] leading-none text-muted-foreground">คาบ</span>
                <span className="text-lg font-bold leading-tight">{slot.period}</span>
              </div>

              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-1.5">
                  <span className="text-base leading-none">{subjectIcon}</span>
                  <span className="font-medium">{subjectLabel}</span>
                  {isSubstitute && (
                    <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-semibold text-amber-700">
                      <UserCheck className="h-3 w-3" /> สอนแทน
                    </span>
                  )}
                  <span className={cn("rounded-full px-2 py-0.5 text-[10px] font-medium", STATUS_BADGE[slot.operational_status] ?? "bg-slate-100")}>
                    {STATUS_LABELS[slot.operational_status] ?? slot.operational_status}
                  </span>
                </div>
                <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-0.5 text-xs text-muted-foreground">
                  <span className="inline-flex items-center gap-1">
                    <MapPin className="h-3 w-3" /> {slot.classroom_name || "—"}
                    {slot.room_id ? ` · ห้อง ${slot.room_id}` : ""}
                  </span>
                  <span className="inline-flex items-center gap-1">
                    <UserRound className="h-3 w-3" /> {slot.assigned_teacher_name || "ครู"}
                  </span>
                  {isSubstitute && slot.actual_teacher_name && (
                    <span className="inline-flex items-center gap-1 text-amber-700">
                      <UserCheck className="h-3 w-3" /> แทนโดย {slot.actual_teacher_name}
                    </span>
                  )}
                </div>
                {slot.operational_status === "SUPPRESSED_BY_EVENT" && dayEvents.length > 0 && (
                  <p className="mt-1 text-[11px] text-red-600">
                    ⛔ ถูกงดเนื่องจาก: {dayEvents[0]!.title}
                  </p>
                )}
              </div>

              <div className="text-right text-[11px] text-muted-foreground">
                {PERIOD_LABELS[slot.period - 1] ?? `คาบ ${slot.period}`}
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
