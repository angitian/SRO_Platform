"use client";

/**
 * PacingTelemetryPage — /academic/pacing-telemetry (RBAC: academic_head/school_admin/admin)
 * เรดาร์ชั่วโมงสอน 80% + คาบชดเชยแนะนำ (Common Free Windows)
 */
import { useCallback, useEffect, useMemo, useState } from "react";
import { AlertTriangle, Loader2, Radar, RefreshCw, ShieldAlert } from "lucide-react";
import { cn } from "@/lib/utils";
import { selectEffectiveRole, useAuthStore } from "@/lib/store/auth-store";
import { useAppMode } from "@/lib/context/app-mode-context";
import { kruApi } from "@/lib/kru-api";
import { SUBJECT_TH } from "@/lib/constants/kru-education";
import { PACING_STATUS_LABELS, type CoursePacingSummary } from "@/types/cockpit";
import type { MakeupSuggestion, RiskTracker } from "@/types/mission-control";

const PACING_ROLES = ["academic_head", "school_admin", "admin"];

const STATUS_BADGE: Record<string, string> = {
  ON_TRACK: "bg-emerald-100 text-emerald-700",
  BEHIND: "bg-amber-100 text-amber-700",
  AT_RISK_HOURS: "bg-red-100 text-red-700",
};

export function PacingTelemetryPage() {
  const userRole = useAuthStore(selectEffectiveRole);
  const { academicYear, term, setMode, currentMode } = useAppMode();
  const allowed = PACING_ROLES.includes(userRole ?? "");

  const [year, setYear] = useState(academicYear);
  const [termState, setTermState] = useState(term);
  const [risk, setRisk] = useState<RiskTracker[]>([]);
  const [makeups, setMakeups] = useState<MakeupSuggestion[]>([]);
  const [classroomNames, setClassroomNames] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [paceRes, mkRes, clsRes] = await Promise.all([
        kruApi.getPacing({ academic_year: year, term: termState }),
        kruApi.makeupSuggest(14),
        kruApi.getClassrooms({}),
      ]);
      setRisk(paceRes.data?.risk_radar ?? []);
      setMakeups(mkRes.data?.suggestions ?? []);
      const items: any[] = clsRes.data?.items ?? [];
      setClassroomNames(Object.fromEntries(items.map((c) => [c.id, c.name])));
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? e?.message ?? "โหลดข้อมูลไม่สำเร็จ");
    } finally {
      setLoading(false);
    }
  }, [year, termState]);

  useEffect(() => {
    if (allowed) load();
  }, [allowed, load]);

  const summaries: CoursePacingSummary[] = useMemo(
    () =>
      risk.map((r) => ({
        tracker_id: r.tracker_id,
        class_id: r.class_id,
        classroom_name: classroomNames[r.class_id] ?? "—",
        subject_id: r.subject_id,
        subject_name: SUBJECT_TH[r.subject_id] ?? r.subject_id,
        scheduled: r.scheduled,
        lost: r.lost,
        taught: r.taught,
        made_up: r.made_up,
        mandated: r.mandated,
        pacing_status: r.pacing_status,
        attendance_pct: r.mandated ? Math.round((r.taught / r.mandated) * 100) : 100,
      })),
    [risk, classroomNames]
  );

  // ── ไม่มีสิทธิ์ ──
  if (!allowed) {
    return (
      <div className="mx-auto max-w-lg rounded-xl border bg-card p-8 text-center">
        <ShieldAlert className="mx-auto mb-3 h-10 w-10 text-amber-500" />
        <h1 className="text-lg font-bold">Pacing Telemetry — ต้องมีสิทธิ์</h1>
        <p className="mt-2 text-sm text-muted-foreground">
          เฉพาะหัวหน้าฝ่ายวิชาการ / ผู้ดูแลโรงเรียนเท่านั้นที่ดูข้อมูลนี้ได้
        </p>
        {currentMode !== "SCHOOL" && (
          <button
            onClick={() => setMode("SCHOOL")}
            className="mt-4 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700"
          >
            สลับไปโหมดโรงเรียน
          </button>
        )}
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold">Pacing Telemetry — ชั่วโมงสอน 80%</h1>
          <p className="text-sm text-muted-foreground">
            เรดาร์วิชาที่เสี่ยงชั่วโมงสอน · คาบที่ต้องชดเชย (Andon Hours Alert)
          </p>
        </div>
        <div className="flex items-center gap-2">
          <input
            className="w-20 rounded border px-2 py-1 text-sm"
            value={year}
            onChange={(e) => setYear(e.target.value)}
            aria-label="ปีการศึกษา"
          />
          <select
            className="rounded border px-2 py-1 text-sm"
            value={termState}
            onChange={(e) => setTermState(e.target.value)}
            aria-label="เทอม"
          >
            <option value="1">เทอม 1</option>
            <option value="2">เทอม 2</option>
          </select>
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
        <div className="rounded border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
          <AlertTriangle className="mr-1 inline h-4 w-4" /> {error}
        </div>
      )}

      {loading ? (
        <div className="flex items-center justify-center py-16 text-muted-foreground">
          <Loader2 className="mr-2 h-5 w-5 animate-spin" /> กำลังคำนวณ pacing...
        </div>
      ) : (
        <>
          {/* Risk radar */}
          <section className="rounded-xl border bg-card shadow-sm">
            <header className="flex items-center gap-2 border-b px-4 py-3">
              <Radar className="h-4 w-4 text-rose-600" />
              <h2 className="text-sm font-semibold">วิชาที่เสี่ยงชั่วโมงสอน</h2>
              <span className="ml-auto text-xs text-muted-foreground">{summaries.length} รายการ</span>
            </header>
            {summaries.length === 0 ? (
              <p className="px-4 py-8 text-center text-sm text-muted-foreground">
                ไม่มีวิชาที่เสี่ยง — ทุกห้องตามแผน ✅
              </p>
            ) : (
              <div className="grid gap-3 p-4 md:grid-cols-2">
                {summaries.map((p) => {
                  const pct = Math.min(100, p.attendance_pct);
                  const critical = p.pacing_status === "AT_RISK_HOURS";
                  return (
                    <div key={p.tracker_id} className="rounded-lg border border-slate-200 p-3">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <p className="text-sm font-medium">
                          {p.subject_name} <span className="text-muted-foreground">· {p.classroom_name}</span>
                        </p>
                        <span className={cn("rounded-full px-2 py-0.5 text-[10px] font-semibold", STATUS_BADGE[p.pacing_status] ?? "bg-slate-100")}>
                          {PACING_STATUS_LABELS[p.pacing_status] ?? p.pacing_status}
                        </span>
                      </div>
                      <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-slate-100">
                        <div
                          className={cn("h-full rounded-full", critical ? "bg-red-500" : pct < 90 ? "bg-amber-400" : "bg-emerald-500")}
                          style={{ width: `${pct}%` }}
                        />
                      </div>
                      <p className="mt-1.5 text-[11px] text-muted-foreground">
                        สอนแล้ว {p.taught}/{p.mandated} คาบ ({pct}%) · สูญ {p.lost} · ชดเชย {p.made_up}
                        {critical && (
                          <span className="ml-1 text-red-600">— ต้องหาเวลาชดเชย</span>
                        )}
                      </p>
                    </div>
                  );
                })}
              </div>
            )}
          </section>

          {/* Make-up suggestions */}
          <section className="rounded-xl border bg-card shadow-sm">
            <header className="flex items-center gap-2 border-b px-4 py-3">
              <RefreshCw className="h-4 w-4 text-emerald-600" />
              <h2 className="text-sm font-semibold">คาบชดเชยแนะนำ (Common Free Windows)</h2>
              <span className="ml-auto text-xs text-muted-foreground">{makeups.length} รายการ</span>
            </header>
            {makeups.length === 0 ? (
              <p className="px-4 py-8 text-center text-sm text-muted-foreground">
                ไม่มีคาบที่ต้องชดเชย หรือยังไม่มีเวลาว่างร่วม
              </p>
            ) : (
              <div className="space-y-2 p-4">
                {makeups.map((m) => (
                  <div key={m.lost_period_id} className="rounded-lg border border-slate-200 px-3 py-2 text-sm">
                    <p className="font-medium">
                      {SUBJECT_TH[m.subject_id] ?? m.subject_id} · ห้อง {classroomNames[m.class_id] ?? m.class_id.slice(0, 8)}
                    </p>
                    <p className="text-[11px] text-muted-foreground">
                      เสียคาบ {m.disrupted_date} (คาบ {m.slot_index}){m.reason ? ` — ${m.reason}` : ""}
                    </p>
                    {m.candidates.length > 0 && (
                      <p className="mt-1 text-[11px] text-emerald-700">
                        แนะนำ: {m.candidates.slice(0, 3).map((c) => `${c.date} คาบ ${c.period}`).join(" · ")}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
}
