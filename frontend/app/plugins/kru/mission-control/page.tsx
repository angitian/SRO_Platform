"use client";

import { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle,
  CalendarDays,
  CheckCircle2,
  ClipboardList,
  RefreshCw,
  Sparkles,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { kruApi } from "@/lib/kru-api";
import { useAdminSchool } from "@/lib/context/admin-school-context";
import { AdminSchoolGate, AdminSchoolSelector } from "@/components/admin/AdminSchoolSelector";
import {
  ActionTask,
  CalendarEvent,
  DailySlot,
  EVENT_TYPE_LABELS,
  MakeupSuggestion,
  RiskTracker,
  STATUS_LABELS,
} from "@/types/mission-control";

export default function MissionControlPage() {
  const { adminSchoolId, needsSchoolSelection } = useAdminSchool();
  const [year, setYear] = useState("2569");
  const [term, setTerm] = useState("1");
  const [events, setEvents] = useState<CalendarEvent[]>([]);
  const [tasks, setTasks] = useState<ActionTask[]>([]);
  const [risk, setRisk] = useState<RiskTracker[]>([]);
  const [makeups, setMakeups] = useState<MakeupSuggestion[]>([]);
  const [daily, setDaily] = useState<DailySlot[]>([]);
  const [dailyDate, setDailyDate] = useState(new Date().toISOString().slice(0, 10));
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  // new-event form
  const [evTitle, setEvTitle] = useState("");
  const [evType, setEvType] = useState<CalendarEvent["event_type"]>("ACTIVITY");
  const [evDate, setEvDate] = useState(new Date().toISOString().slice(0, 10));

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [evRes, taskRes, paceRes, mkRes] = await Promise.all([
        kruApi.getCalendarEvents(),
        kruApi.getCalendarTasks(false),
        kruApi.getPacing({ academic_year: year, term }),
        kruApi.makeupSuggest(14),
      ]);
      setEvents(evRes.data ?? []);
      setTasks(taskRes.data ?? []);
      setRisk(paceRes.data?.risk_radar ?? []);
      setMakeups(mkRes.data?.suggestions ?? []);
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? e?.message ?? "โหลดข้อมูลไม่สำเร็จ");
    } finally {
      setLoading(false);
    }
  }, [year, term]);

  useEffect(() => {
    if (needsSchoolSelection) return;
    load();
  }, [load, adminSchoolId, needsSchoolSelection]);

  const loadDaily = useCallback(async () => {
    try {
      const res = await kruApi.getDailySchedule({ date: dailyDate });
      setDaily(res.data ?? []);
    } catch {
      setDaily([]);
    }
  }, [dailyDate]);

  useEffect(() => {
    if (needsSchoolSelection) return;
    loadDaily();
  }, [loadDaily, adminSchoolId, needsSchoolSelection]);

  const addEvent = async () => {
    setError(null);
    try {
      const res = await kruApi.createCalendarEvent({
        title: evTitle,
        event_type: evType,
        academic_year: year,
        term,
        start_date: evDate,
        end_date: evDate,
        affects_teaching: true,
      });
      setNotice(`เพิ่มกิจกรรมแล้ว — งด ${res.data?.suppressed_slots ?? 0} คาบ`);
      setEvTitle("");
      await load();
      await loadDaily();
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? e?.message ?? "เพิ่มกิจกรรมไม่สำเร็จ");
    }
  };

  const completeTask = async (taskId: string) => {
    try {
      await kruApi.completeCalendarTask(taskId);
      await load();
    } catch (e: any) {
      setError(e?.message ?? "ติ๊กเสร็จไม่สำเร็จ");
    }
  };

  const confirmMakeup = async (s: MakeupSuggestion, date: string, period: number) => {
    setError(null);
    try {
      await kruApi.makeupConfirm({ lost_period_id: s.lost_period_id, make_up_date: date, make_up_slot_index: period });
      setNotice("บันทึกคาบชดเชยแล้ว");
      await load();
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? e?.message ?? "ยืนยันคาบชดเชยไม่สำเร็จ");
    }
  };

  const statusCls: Record<string, string> = {
    SCHEDULED: "bg-slate-100 text-slate-600",
    SUPPRESSED_BY_EVENT: "bg-red-100 text-red-700",
    SUBSTITUTED: "bg-amber-100 text-amber-700",
    COMPLETED: "bg-emerald-100 text-emerald-700",
    CANCELLED: "bg-slate-200 text-slate-500 line-through",
  };

  return (
    <div className="space-y-4 p-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-800">Mission Control วิชาการ</h1>
          <p className="text-sm text-slate-500">
            ปฏิทินกิจกรรม · ตารางรายวัน (rolling horizon) · งานครู · pacing 80%
          </p>
        </div>
        <div className="flex items-center gap-2">
          <AdminSchoolSelector />
          <input className="w-20 rounded border px-2 py-1 text-sm" value={year} onChange={(e) => setYear(e.target.value)} aria-label="ปีการศึกษา" />
          <select className="rounded border px-2 py-1 text-sm" value={term} onChange={(e) => setTerm(e.target.value)}>
            <option value="1">เทอม 1</option>
            <option value="2">เทอม 2</option>
          </select>
          <button className="rounded border px-2 py-1 text-sm text-slate-600 hover:bg-slate-50" onClick={load}>
            <RefreshCw className="mr-1 inline h-4 w-4" /> รีโหลด
          </button>
        </div>
      </div>

      {/* admin must pick a school before the school-bound content loads */}
      <AdminSchoolGate>

      {notice && (
        <div className="flex items-center justify-between rounded border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-700">
          <span>{notice}</span>
          <button onClick={() => setNotice(null)} aria-label="ปิด">×</button>
        </div>
      )}
      {error && (
        <div className="rounded border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
          <AlertTriangle className="mr-1 inline h-4 w-4" /> {error}
        </div>
      )}

      <div className="grid gap-4 lg:grid-cols-3">
        {/* Events + add */}
        <div className="rounded-lg border bg-white p-3">
          <div className="mb-2 flex items-center gap-2 text-sm font-medium text-slate-700">
            <CalendarDays className="h-4 w-4" /> กิจกรรม/วันปิด (Layer 2)
          </div>
          <div className="mb-2 flex flex-wrap gap-1.5">
            <input className="flex-1 rounded border px-2 py-1 text-sm" placeholder="ชื่อกิจกรรม (เช่น ไหว้ครู)" value={evTitle} onChange={(e) => setEvTitle(e.target.value)} />
            <select className="rounded border px-2 py-1 text-sm" value={evType} onChange={(e) => setEvType(e.target.value as any)}>
              {Object.entries(EVENT_TYPE_LABELS).map(([k, v]) => (
                <option key={k} value={k}>{v}</option>
              ))}
            </select>
            <input type="date" className="rounded border px-2 py-1 text-sm" value={evDate} onChange={(e) => setEvDate(e.target.value)} />
            <button className="rounded bg-blue-600 px-2 py-1 text-sm text-white" onClick={addEvent}>เพิ่ม</button>
          </div>
          <ul className="max-h-72 space-y-1 overflow-y-auto">
            {events.length === 0 && <li className="text-sm text-slate-400">ยังไม่มีกิจกรรม</li>}
            {events.map((e) => (
              <li key={e.id} className="flex items-center justify-between rounded border px-2 py-1 text-sm">
                <span>
                  {e.title}{" "}
                  <span className="text-[10px] text-slate-400">
                    {e.start_date} · {EVENT_TYPE_LABELS[e.event_type]}
                  </span>
                </span>
                <button
                  className="text-xs text-red-500 hover:underline"
                  onClick={async () => {
                    await kruApi.deleteCalendarEvent(e.id);
                    await load();
                  }}
                >
                  ลบ
                </button>
              </li>
            ))}
          </ul>
        </div>

        {/* Tasks */}
        <div className="rounded-lg border bg-white p-3">
          <div className="mb-2 flex items-center gap-2 text-sm font-medium text-slate-700">
            <ClipboardList className="h-4 w-4" /> งาน/เส้นตาย (Layer 3)
          </div>
          <ul className="space-y-1">
            {tasks.length === 0 && <li className="text-sm text-slate-400">ไม่มีงานค้าง</li>}
            {tasks.map((t) => (
              <li key={t.id} className="flex items-center justify-between rounded border px-2 py-1 text-sm">
                <span>
                  {t.title}
                  <span className="ml-1 text-[10px] text-slate-400">
                    ครบกำหนด {new Date(t.due_datetime).toLocaleDateString("th-TH")}
                  </span>
                </span>
                <button className="text-xs text-emerald-600 hover:underline" onClick={() => completeTask(t.id)}>
                  <CheckCircle2 className="mr-0.5 inline h-3.5 w-3.5" /> เสร็จแล้ว
                </button>
              </li>
            ))}
          </ul>
        </div>

        {/* Pacing risk radar */}
        <div className="rounded-lg border bg-white p-3">
          <div className="mb-2 flex items-center gap-2 text-sm font-medium text-slate-700">
            <Sparkles className="h-4 w-4" /> Pacing / 80% Risk Radar
          </div>
          {risk.length === 0 ? (
            <p className="text-sm text-emerald-600">ทุกวิชา ON_TRACK</p>
          ) : (
            <ul className="space-y-1">
              {risk.map((r) => (
                <li key={r.tracker_id} className="flex items-center justify-between rounded border border-amber-200 bg-amber-50 px-2 py-1 text-sm">
                  <span>
                    {r.subject_id} · {r.class_id}
                  </span>
                  <span className={cn("rounded px-1.5 text-[10px]", r.pacing_status === "AT_RISK_HOURS" ? "bg-red-100 text-red-700" : "bg-amber-100 text-amber-700")}>
                    {r.pacing_status} ({r.taught + r.made_up}/{r.mandated} คาบ)
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      {/* Daily schedule */}
      <div className="rounded-lg border bg-white p-3">
        <div className="mb-2 flex items-center gap-2 text-sm font-medium text-slate-700">
          ตารางรายวัน (materialized)
          <input type="date" className="ml-2 rounded border px-2 py-1 text-sm" value={dailyDate} onChange={(e) => setDailyDate(e.target.value)} />
          <button className="rounded border px-2 py-1 text-xs text-slate-500" onClick={loadDaily}>โหลด</button>
        </div>
        {daily.length === 0 ? (
          <p className="text-sm text-slate-400">ยังไม่มีคาบในวันนี้ (ลองกด generate horizon)</p>
        ) : (
          <div className="grid grid-cols-2 gap-1.5 sm:grid-cols-4">
            {daily.map((s) => (
              <div key={s.id} className={cn("rounded border px-2 py-1 text-xs", statusCls[s.operational_status])}>
                <div className="font-medium">คาบ {s.period} · {s.subject_id ?? "—"}</div>
                <div className="truncate opacity-70">{STATUS_LABELS[s.operational_status]}</div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Make-up suggestions */}
      <div className="rounded-lg border bg-white p-3">
        <div className="mb-2 text-sm font-medium text-slate-700">
          คาบชดเชยที่แนะนำ (Common Free Windows)
        </div>
        {makeups.length === 0 ? (
          <p className="text-sm text-slate-400">ไม่มีคาบที่ต้องชดเชย</p>
        ) : (
          <ul className="space-y-2">
            {makeups.slice(0, 5).map((s) => (
              <li key={s.lost_period_id} className="rounded border border-slate-200 px-2 py-1.5 text-sm">
                <div className="flex items-center justify-between">
                  <span>
                    {s.subject_id} · {s.class_id} — งดเมื่อ {s.disrupted_date} (คาบ {s.slot_index})
                  </span>
                  <span className="text-[10px] text-slate-400">{s.candidates.length} ช่องว่างที่พอดี</span>
                </div>
                <div className="mt-1 flex flex-wrap gap-1.5">
                  {s.candidates.slice(0, 3).map((c) => (
                    <button
                      key={`${c.date}-${c.period}`}
                      className="rounded border border-emerald-300 bg-emerald-50 px-2 py-0.5 text-xs text-emerald-700 hover:bg-emerald-100"
                      onClick={() => confirmMakeup(s, c.date, c.period)}
                    >
                      ชดเชย {c.date} คาบ {c.period}
                    </button>
                  ))}
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>

      {loading && <div className="text-sm text-slate-400">กำลังโหลด...</div>}

      </AdminSchoolGate>
    </div>
  );
}
