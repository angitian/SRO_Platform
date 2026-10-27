"use client";

/**
 * PacingRadarZone — Zone 3 ของ Today Cockpit (สลับตาม role):
 * - admin/academic_head: pacing radar จริง (AT_RISK_HOURS ≤82% = วิกฤตชั่วโมง)
 * - teacher/mep_head: ชั่วโมงสอนแทนสะสม + แถบ 5 วันข้างหน้า (กิจกรรม/คาบถูกงด)
 */
import { AlertTriangle, CalendarRange, Radar, UserCheck } from "lucide-react";
import { cn } from "@/lib/utils";
import { PACING_STATUS_LABELS, type CoursePacingSummary, type DayHorizonStatus } from "@/types/cockpit";

const PACING_BADGE: Record<string, string> = {
  ON_TRACK: "bg-emerald-100 text-emerald-700",
  BEHIND: "bg-amber-100 text-amber-700",
  AT_RISK_HOURS: "bg-red-100 text-red-700",
};

function PacingRows({ pacing }: { pacing: CoursePacingSummary[] }) {
  if (pacing.length === 0) {
    return (
      <div className="px-4 py-8 text-center text-sm text-muted-foreground">
        ไม่มีรายวิชาที่เสี่ยงชั่วโมงสอน — ทุกห้องตามแผน ✅
      </div>
    );
  }
  return (
    <div className="space-y-2 p-4">
      {pacing.map((p) => {
        const pct = Math.min(100, Math.round(p.attendance_pct));
        const critical = p.pacing_status === "AT_RISK_HOURS";
        return (
          <div key={p.tracker_id} className="rounded-lg border border-slate-200 p-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="min-w-0">
                <p className="text-sm font-medium">
                  {p.subject_name} <span className="text-muted-foreground">· {p.classroom_name}</span>
                </p>
                <p className="text-[11px] text-muted-foreground">
                  สอนแล้ว {p.taught}/{p.mandated} คาบ · สูญ {p.lost} · ชดเชย {p.made_up}
                </p>
              </div>
              <span className={cn("rounded-full px-2 py-0.5 text-[10px] font-semibold", PACING_BADGE[p.pacing_status] ?? "bg-slate-100")}>
                {PACING_STATUS_LABELS[p.pacing_status] ?? p.pacing_status}
              </span>
            </div>
            <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-slate-100">
              <div
                className={cn("h-full rounded-full", critical ? "bg-red-500" : pct < 90 ? "bg-amber-400" : "bg-emerald-500")}
                style={{ width: `${pct}%` }}
              />
            </div>
            <p className="mt-1 text-right text-[11px] font-medium text-muted-foreground">
              {pct}% {critical && <span className="text-red-600">— ต้องเร่งชั่วโมง / หาเวลาชดเชย</span>}
            </p>
          </div>
        );
      })}
    </div>
  );
}

function HorizonStrip({ horizon }: { horizon: DayHorizonStatus[] }) {
  return (
    <div className="grid grid-cols-5 gap-2 p-4">
      {horizon.map((d) => (
        <div
          key={d.date}
          className={cn(
            "flex flex-col items-center gap-1 rounded-lg border p-2 text-center",
            d.is_today
              ? "border-indigo-400 bg-indigo-50 dark:bg-indigo-950/40"
              : d.is_holiday
                ? "border-red-200 bg-red-50"
                : "border-slate-200 bg-card"
          )}
          title={
            d.event_title
              ? `${d.event_title}${d.suppressed_periods.length ? ` — งดคาบ ${d.suppressed_periods.join(", ")}` : ""}`
              : d.date
          }
        >
          <span className={cn("text-xs font-bold", d.is_holiday ? "text-red-600" : d.is_today ? "text-indigo-700" : "text-muted-foreground")}>
            {d.day_label}
          </span>
          <span className="text-lg font-bold leading-none">{Number(d.date.slice(8, 10))}</span>
          {d.is_holiday && <span className="text-[9px] font-medium text-red-600">หยุด/กิจกรรม</span>}
          {!d.is_holiday && d.suppressed_periods.length > 0 && (
            <span className="rounded bg-amber-100 px-1 text-[9px] font-medium text-amber-700">
              งด {d.suppressed_periods.length} คาบ
            </span>
          )}
          {!d.is_holiday && d.suppressed_periods.length === 0 && d.event_title && (
            <span className="truncate max-w-full text-[9px] text-slate-500">{d.event_title}</span>
          )}
          {!d.is_holiday && !d.event_title && <span className="text-[9px] text-slate-300">—</span>}
        </div>
      ))}
    </div>
  );
}

export function PacingRadarZone({
  variant,
  pacing = [],
  horizon = [],
  substituteHours = 0,
}: {
  variant: "pacing" | "teacher";
  pacing?: CoursePacingSummary[];
  horizon?: DayHorizonStatus[];
  substituteHours?: number;
}) {
  const isTeacher = variant === "teacher";
  return (
    <section className="rounded-xl border bg-card shadow-sm">
      <header className="flex items-center gap-2 border-b px-4 py-3">
        <Radar className={cn("h-4 w-4", isTeacher ? "text-emerald-600 dark:text-emerald-400" : "text-rose-600 dark:text-rose-400")} />
        <h2 className="text-sm font-semibold">
          {isTeacher ? "สอนแทน & สัปดาห์ข้างหน้า" : "Pacing Telemetry — ชั่วโมงสอน"}
        </h2>
        {isTeacher && (
          <span className="ml-auto flex items-center gap-1 rounded-full bg-emerald-100 px-2 py-0.5 text-xs font-semibold text-emerald-700">
            <UserCheck className="h-3.5 w-3.5" /> สอนแทนสะสม {substituteHours} คาบ
          </span>
        )}
        {!isTeacher && (
          <span className="ml-auto flex items-center gap-1 text-[11px] text-muted-foreground">
            <AlertTriangle className="h-3.5 w-3.5 text-amber-500" /> เสี่ยง ≤82%
          </span>
        )}
      </header>

      {isTeacher ? (
        <>
          <HorizonStrip horizon={horizon} />
          <p className="flex items-center gap-1.5 border-t px-4 py-2 text-[11px] text-muted-foreground">
            <CalendarRange className="h-3 w-3" /> 5 วันถัดไป — กิจกรรม/วันหยุด และคาบที่ถูกงด
          </p>
        </>
      ) : (
        <PacingRows pacing={pacing} />
      )}
    </section>
  );
}
