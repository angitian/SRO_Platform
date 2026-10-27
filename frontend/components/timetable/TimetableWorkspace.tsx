"use client";

// Timetable Studio — full-screen timetable workspace.
// Global sidebar/header are hidden for this route (AppShell fullscreen
// opt-out); the left rail is timetable-specific with a single back button.

import { useCallback, useEffect, useMemo, useState } from "react";
import { AlertTriangle, CheckCircle2, X } from "lucide-react";
import { cn } from "@/lib/utils";
import { kruApi } from "@/lib/kru-api";
import { useAdminSchool } from "@/lib/context/admin-school-context";
import { AdminSchoolGate, AdminSchoolSelector } from "@/components/admin/AdminSchoolSelector";
import type { GenerateResponse, LessonBlock, PreflightOut, TimetableSchedule, TimetableSlot } from "@/types/timetable";
import { DAY_LABELS } from "@/types/timetable";
import { BlocksPanel } from "./BlocksPanel";
import { DayVariantView } from "./DayVariantView";
import { DocumentsPanel } from "./DocumentsPanel";
import { ImportPanel } from "./ImportPanel";
import { RoomsPanel } from "./RoomsPanel";
import { ScheduleCards } from "./ScheduleCards";
import { ScheduleConfigEditor } from "./ScheduleConfigEditor";
import { SharePanel } from "./SharePanel";
import { SpecialPeriodsPanel } from "./SpecialPeriodsPanel";
import { SubstitutePanel } from "./SubstitutePanel";
import { TimetableRail, inferGradeBand, type StudioMode } from "./TimetableRail";
import { WeeklyGrid } from "./WeeklyGrid";
import { WorkloadPanel } from "./WorkloadPanel";
import { useTimetableDraft } from "./useTimetableDraft";

interface Toast {
  kind: "notice" | "error";
  text: string;
}

export function TimetableWorkspace() {
  // Super admin must pick the school they are operating on (?school_id=);
  // changing it reloads every school-scoped query below.
  const { adminSchoolId, needsSchoolSelection } = useAdminSchool();
  const [year, setYear] = useState("2569");
  const [semester, setSemester] = useState("1");
  const [mode, setMode] = useState<StudioMode>("schedules");
  const [schedules, setSchedules] = useState<TimetableSchedule[]>([]);
  const [scheduleId, setScheduleId] = useState<string | null>(null);
  const [editingSchedule, setEditingSchedule] = useState<TimetableSchedule | null>(null);
  const [schedulesReloadKey, setSchedulesReloadKey] = useState(0);
  const [viewBy, setViewBy] = useState<"classroom" | "teacher">("classroom");
  const [blocks, setBlocks] = useState<LessonBlock[]>([]);
  const [selectedClassroom, setSelectedClassroom] = useState("");
  const [selectedTeacher, setSelectedTeacher] = useState("");
  const [dragBlockId, setDragBlockId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [publishing, setPublishing] = useState(false);
  const [lastGen, setLastGen] = useState<GenerateResponse | null>(null);
  // POC verification panel — deterministic checks shown BEFORE solving.
  const [preflight, setPreflight] = useState<PreflightOut | null>(null);
  const [checking, setChecking] = useState(false);
  const [toast, setToast] = useState<Toast | null>(null);
  // Step-1 teacher pool — empty = all teachers (no filter)
  const [teacherPool, setTeacherPool] = useState<Set<string>>(new Set());

  const draft = useTimetableDraft([]);

  const notify = useCallback((text: string, kind: Toast["kind"] = "notice") => {
    setToast({ text, kind });
  }, []);
  const dismissToast = useCallback(() => setToast(null), []);

  // Auto-dismiss toast after 6s.
  useEffect(() => {
    if (!toast) return;
    const t = setTimeout(dismissToast, 6000);
    return () => clearTimeout(t);
  }, [toast, dismissToast]);

  const schedule = useMemo(
    () => schedules.find((s) => s.id === scheduleId) ?? null,
    [schedules, scheduleId]
  );
  const periodsPerDay = schedule?.periods_per_day ?? 8;

  const loadSchedules = useCallback(async () => {
    try {
      const res = await kruApi.getTimetableSchedules({ academic_year: year, semester });
      setSchedules(res.data ?? []);
    } catch {
      setSchedules([]);
    }
  }, [year, semester]);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [bRes, tRes] = await Promise.all([
        kruApi.getTimetableBlocks(undefined, scheduleId ?? undefined),
        kruApi.getTimetable({
          academic_year: year,
          semester,
          ...(scheduleId ? { schedule_id: scheduleId } : {}),
        }),
      ]);
      const nextBlocks = bRes.data ?? [];
      const nextEntries = tRes.data ?? [];
      setBlocks(nextBlocks);
      setSelectedClassroom((prev) => prev || nextBlocks[0]?.classroom_id || nextEntries[0]?.classroom_id || "");
      draft.reset(nextEntries);
    } catch (e: any) {
      notify(e?.response?.data?.detail ?? e?.message ?? "โหลดข้อมูลไม่สำเร็จ", "error");
    } finally {
      setLoading(false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [year, semester, scheduleId, notify]);

  useEffect(() => {
    if (needsSchoolSelection) return;
    void loadSchedules();
  }, [loadSchedules, schedulesReloadKey, adminSchoolId, needsSchoolSelection]);

  useEffect(() => {
    if (needsSchoolSelection) return;
    load();
  }, [load, adminSchoolId, needsSchoolSelection]);

  // ── derived lists ──────────────────────────────────────────────────────────
  const classrooms = useMemo(() => {
    const map = new Map<string, string>();
    for (const b of blocks) map.set(b.classroom_id, b.classroom_id);
    for (const e of draft.entries) map.set(e.classroom_id, e.classroom_name);
    return Array.from(map.entries()).map(([id, name]) => ({ id, name, band: inferGradeBand(name) }));
  }, [blocks, draft.entries]);

  const classroomsById = useMemo(() => new Map(classrooms.map((c) => [c.id, c.name])), [classrooms]);

  const teachers = useMemo(() => {
    const map = new Map<string, string>();
    for (const e of draft.entries) {
      map.set(e.teacher_id, e.teacher_name || e.teacher_id);
      if (e.secondary_teacher_id && e.secondary_teacher_name) {
        map.set(e.secondary_teacher_id, e.secondary_teacher_name);
      }
    }
    return Array.from(map.entries()).map(([id, name]) => ({ id, name })).sort((a, b) => a.name.localeCompare(b.name, "th"));
  }, [draft.entries]);

  const unplaced = useMemo(() => {
    const placed = new Set(draft.entries.map((e) => e.block_id));
    return blocks.filter((b) => {
      if (placed.has(b.id)) return false;
      if (teacherPool.size === 0) return true;
      const ids = [b.teacher_id, b.secondary_teacher_id, ...(b.class_teachers ?? [])].filter(Boolean) as string[];
      return ids.some((id) => teacherPool.has(id));
    });
  }, [blocks, draft.entries, teacherPool]);

  // ── actions ────────────────────────────────────────────────────────────────
  const handlePreflight = async () => {
    setChecking(true);
    try {
      const res = await kruApi.runPreflight({
        academic_year: year,
        semester,
        schedule_id: scheduleId,
      });
      const data = res.data as PreflightOut;
      setPreflight(data);
      notify(
        data.ok
          ? "ตรวจสอบผ่าน — พร้อมจัดตาราง"
          : `พบปัญหา ${data.errors.length} จุดที่ต้องแก้ก่อนจัด`,
        data.ok ? "notice" : "error"
      );
    } catch (e: any) {
      notify(e?.response?.data?.detail ?? e?.message ?? "ตรวจสอบก่อนจัดไม่สำเร็จ", "error");
    } finally {
      setChecking(false);
    }
  };

  const handleGenerate = async () => {
    setGenerating(true);
    try {
      const res = await kruApi.generateTimetable({
        academic_year: year,
        semester,
        schedule_id: scheduleId,
        time_limit_seconds: 30,
      });
      const data = res.data as GenerateResponse;
      setLastGen(data);
      if (data.status === "INFEASIBLE") {
        notify(data.conflicts.join(" · ") || "ไม่สามารถจัดตารางได้", "error");
        return;
      }
      const blockById = new Map(blocks.map((b) => [b.id, b]));
      const rebuilt: TimetableSlot[] = data.assignments
        .map((a) => {
          const b = blockById.get(a.block_id);
          if (!b) return null;
          const existing = draft.entries.find((e) => e.block_id === a.block_id);
          return {
            entry_id: `gen-${a.block_id}-${a.day}-${a.period}`,
            day: a.day,
            period: a.period,
            block_id: b.id,
            classroom_id: b.classroom_id,
            classroom_name: classroomsById.get(b.classroom_id) ?? b.classroom_id,
            teacher_id: b.teacher_id,
            teacher_name: existing?.teacher_name ?? b.teacher_id,
            subject_area: b.subject_area,
            is_double_period: b.is_double_period,
            is_homeroom: b.is_homeroom,
            grade_group: b.grade_group,
            room_name: null,
            is_outdoor_pe: b.is_outdoor_pe,
            is_heavy_subject: b.is_heavy_subject,
          } as TimetableSlot;
        })
        .filter(Boolean) as TimetableSlot[];
      draft.reset(rebuilt);
      if (data.status === "PARTIAL") {
        // P3 — partial timetable + missing-block report (never bare INFEASIBLE)
        notify(data.note ?? `จัดได้บางส่วน — ขาด ${data.missing_blocks?.length ?? 0} บล็อก`, "error");
      } else {
        notify(`จัดตารางสำเร็จ (${data.status}) — ${rebuilt.length} คาบ`);
      }
    } catch (e: any) {
      notify(e?.response?.data?.detail ?? e?.message ?? "จัดตารางไม่สำเร็จ", "error");
    } finally {
      setGenerating(false);
    }
  };

  const handlePublish = async () => {
    if (!lastGen && !draft.entries.length) {
      notify("กรุณากด 'จัดตารางอัตโนมัติ' หรือปรับตารางก่อนเผยแพร่", "error");
      return;
    }
    setPublishing(true);
    try {
      const assignments = draft.entries.map((e) => ({ block_id: e.block_id, day: e.day, period: e.period }));
      const res = await kruApi.publishTimetable({
        academic_year: year,
        semester,
        schedule_id: scheduleId,
        result_status: lastGen?.status ?? "FEASIBLE",
        assignments,
      });
      const data = res.data as any;
      notify(`เผยแพร่แล้ว: ${data.entries_count} คาบ · auto-assign +${data.auto_assign?.added ?? 0}`);
      await load();
    } catch (e: any) {
      notify(e?.response?.data?.detail ?? e?.message ?? "เผยแพร่ไม่สำเร็จ", "error");
    } finally {
      setPublishing(false);
    }
  };

  const handleDrop = async (day: number, period: number) => {
    if (!dragBlockId) return;
    const block = blocks.find((b) => b.id === dragBlockId);
    if (!block) return;
    try {
      const res = await kruApi.validateTimetableMove({ block_id: dragBlockId, day, period });
      const data = res.data as { allowed: boolean; conflicts: string[] };
      if (!data.allowed) {
        notify(data.conflicts.join(" · ") || "คาบนี้ไม่ว่าง", "error");
        return;
      }
      draft.commit(
        draft.entries
          .filter((e) => e.block_id !== dragBlockId)
          .concat({
            entry_id: `mv-${dragBlockId}-${day}-${period}`,
            day,
            period,
            block_id: block.id,
            classroom_id: block.classroom_id,
            classroom_name: classroomsById.get(block.classroom_id) ?? block.classroom_id,
            teacher_id: block.teacher_id,
            teacher_name: block.teacher_id,
            subject_area: block.subject_area,
            is_double_period: block.is_double_period,
            is_homeroom: block.is_homeroom,
            grade_group: block.grade_group,
            room_name: null,
            is_outdoor_pe: block.is_outdoor_pe,
            is_heavy_subject: block.is_heavy_subject,
          } as TimetableSlot)
      );
      notify(`ย้าย '${block.subject_area}' ไป คาบ ${period} วัน ${DAY_LABELS[day - 1]} แล้ว`);
      setDragBlockId(null);
    } catch (e: any) {
      notify(e?.response?.data?.detail ?? e?.message ?? "ตรวจสอบคาบไม่สำเร็จ", "error");
    }
  };

  // ── render ─────────────────────────────────────────────────────────────────
  return (
    <div className="flex h-screen overflow-hidden bg-muted/30">
      <TimetableRail
        mode={mode}
        setMode={setMode}
        year={year}
        setYear={setYear}
        semester={semester}
        setSemester={setSemester}
        schedules={schedules}
        scheduleId={scheduleId}
        setScheduleId={setScheduleId}
        viewBy={viewBy}
        setViewBy={setViewBy}
        classrooms={classrooms}
        selectedClassroom={selectedClassroom}
        setSelectedClassroom={setSelectedClassroom}
        teachers={teachers}
        selectedTeacher={selectedTeacher}
        setSelectedTeacher={setSelectedTeacher}
        unplaced={unplaced}
        dragBlockId={dragBlockId}
        setDragBlockId={setDragBlockId}
        onGenerate={handleGenerate}
        onPublish={handlePublish}
        onPreflight={handlePreflight}
        checking={checking}
        generateBlocked={preflight !== null && !preflight.ok}
        generating={generating}
        publishing={publishing}
        canUndo={draft.canUndo}
        onUndo={draft.undo}
      />

      <main className="min-w-0 flex-1 overflow-y-auto p-3 md:p-4">
        {/* admin school switcher — super admin picks which school to manage */}
        <AdminSchoolSelector className="mb-3" />
        <AdminSchoolGate>
        {/* Verification panel — preflight errors block Generate until fixed */}
        {preflight && (
          <div className={cn(
            "mb-3 overflow-hidden rounded-xl border",
            preflight.ok ? "border-emerald-300 bg-emerald-50" : "border-rose-300 bg-rose-50"
          )}>
            <div className={cn(
              "flex items-center justify-between border-b px-3 py-2",
              preflight.ok ? "border-emerald-200 bg-emerald-100/60" : "border-rose-200 bg-rose-100/60"
            )}>
              <span className={cn(
                "text-base font-semibold",
                preflight.ok ? "text-emerald-800" : "text-rose-800"
              )}>
                {preflight.ok
                  ? "ตรวจสอบก่อนจัด: ผ่าน — พร้อมจัดตาราง"
                  : `ตรวจสอบก่อนจัด: พบปัญหา ${preflight.errors.length} จุดที่ต้องแก้ก่อน`}
              </span>
              <button
                onClick={() => setPreflight(null)}
                className={cn(
                  "rounded px-2 py-0.5 text-sm",
                  preflight.ok ? "text-emerald-700 hover:bg-emerald-100" : "text-rose-700 hover:bg-rose-100"
                )}
              >
                ปิด
              </button>
            </div>
            <div className="max-h-40 overflow-y-auto">
              {preflight.errors.map((e, i) => (
                <div key={`err-${i}`} className="border-b border-rose-100 px-3 py-1.5 text-sm text-rose-700 last:border-0">
                  • {e}
                </div>
              ))}
              {preflight.warnings.map((w, i) => (
                <div key={`warn-${i}`} className="border-b border-amber-100 bg-amber-50/60 px-3 py-1.5 text-sm text-amber-700 last:border-0">
                  คำเตือน: {w}
                </div>
              ))}
            </div>
          </div>
        )}
        {/* P3 — partial-solve report: unplaced blocks (never bare INFEASIBLE) */}
        {lastGen?.status === "PARTIAL" && (lastGen.missing_blocks?.length ?? 0) > 0 && (
          <div className="mb-3 overflow-hidden rounded-xl border border-amber-300 bg-amber-50">
            <div className="flex items-center justify-between border-b border-amber-200 bg-amber-100/60 px-3 py-2">
              <span className="text-base font-semibold text-amber-800">
                {lastGen.note ?? `จัดได้บางส่วน — ขาด ${lastGen.missing_blocks!.length} บล็อก`}
              </span>
              <button
                onClick={() => setLastGen(null)}
                className="rounded px-2 py-0.5 text-sm text-amber-700 hover:bg-amber-100"
              >
                ปิด
              </button>
            </div>
            <div className="max-h-40 overflow-y-auto">
              {lastGen.missing_blocks!.map((m, i) => (
                <div key={`${m.block_id}-${i}`} className="flex gap-3 border-b border-amber-100 px-3 py-1.5 text-sm last:border-0">
                  <span className="font-medium text-slate-800">{m.subject_area}</span>
                  <span className="text-slate-500">
                    {m.classroom_name ?? m.classroom_id ?? "—"}
                  </span>
                  <span className="text-slate-500">
                    {m.teacher_name ?? m.teacher_id ?? "—"}
                  </span>
                  <span className="ml-auto text-amber-700">ขาด {m.periods_missing} คาบ</span>
                </div>
              ))}
            </div>
          </div>
        )}
        {mode === "schedules" ? (
          <ScheduleCards
            year={year}
            semester={semester}
            scheduleId={scheduleId}
            onSelect={(id) => {
              setScheduleId(id);
              if (id) setMode("import");
            }}
            onEditConfig={(s) => {
              setEditingSchedule(s);
              setMode("config");
            }}
            onNotice={notify}
            onError={(m) => notify(m, "error")}
            reloadKey={schedulesReloadKey}
            onCreated={() => void loadSchedules()}
          />
        ) : mode === "import" ? (
          <ImportPanel year={year} semester={semester} onNotice={notify} onError={(m) => notify(m, "error")} onNavigate={setMode} scheduleId={scheduleId} selectedTeachers={teacherPool} onSelectedTeachersChange={setTeacherPool} />
        ) : mode === "rooms" ? (
          <RoomsPanel year={year} semester={semester} onNotice={notify} onError={(m) => notify(m, "error")} />
        ) : mode === "special" ? (
          <SpecialPeriodsPanel year={year} semester={semester} onNotice={notify} onError={(m) => notify(m, "error")} scheduleId={scheduleId} periodsPerDay={periodsPerDay} />
        ) : mode === "blocks" ? (
          <BlocksPanel year={year} semester={semester} onNotice={notify} onError={(m) => notify(m, "error")} scheduleId={scheduleId} periodsPerDay={periodsPerDay} peHotPeriods={schedule?.pe_hot_periods ?? undefined} teacherFilter={teacherPool} />
        ) : mode === "workload" ? (
          <WorkloadPanel year={year} semester={semester} onNotice={notify} onError={(m) => notify(m, "error")} scheduleId={scheduleId} teacherFilter={teacherPool} />
        ) : mode === "documents" ? (
          <DocumentsPanel year={year} semester={semester} entries={draft.entries} onNotice={notify} onError={(m) => notify(m, "error")} onNavigate={setMode} periodsPerDay={periodsPerDay} />
        ) : mode === "share" ? (
          <SharePanel year={year} semester={semester} onNotice={notify} onError={(m) => notify(m, "error")} />
        ) : mode === "substitute" ? (
          <SubstitutePanel year={year} semester={semester} onNotice={notify} onError={(m) => notify(m, "error")} periodsPerDay={periodsPerDay} />
        ) : loading ? (
          <div className="flex h-full items-center justify-center text-base text-muted-foreground">
            กำลังโหลดตารางสอน...
          </div>
        ) : mode === "master" ? (
          <WeeklyGrid
            entries={draft.entries}
            blocks={blocks}
            classroomsById={classroomsById}
            viewBy={viewBy}
            selectedClassroom={selectedClassroom}
            selectedTeacher={selectedTeacher}
            dragBlockId={dragBlockId}
            setDragBlockId={setDragBlockId}
            onDrop={handleDrop}
            onUndo={draft.undo}
            canUndo={draft.canUndo}
            periodsPerDay={periodsPerDay}
            peHotPeriods={schedule?.pe_hot_periods ?? undefined}
          />
        ) : (
          <DayVariantView
            year={year}
            semester={semester}
            blocks={blocks}
            entries={draft.entries}
            onNotice={(m) => notify(m)}
            onError={(m) => notify(m, "error")}
            periodsPerDay={periodsPerDay}
            scheduleId={scheduleId}
          />
        )}
        </AdminSchoolGate>
      </main>

      {/* schedule config modal (mode "config" keeps last panel underneath) */}
      {editingSchedule && (
        <ScheduleConfigEditor
          schedule={editingSchedule}
          onClose={() => {
            setEditingSchedule(null);
            setMode("schedules");
          }}
          onSaved={(s) => {
            setEditingSchedule(null);
            setSchedules((prev) => prev.map((x) => (x.id === s.id ? s : x)));
            setSchedulesReloadKey((k) => k + 1);
            setMode("schedules");
            notify(`บันทึกการตั้งค่า '${s.name}' แล้ว — ${s.periods_per_day} คาบ/วัน`);
          }}
          onError={(m) => notify(m, "error")}
        />
      )}

      {/* toast */}
      {toast && (
        <div
          className={cn(
            "fixed left-1/2 top-4 z-50 flex max-w-[80vw] -translate-x-1/2 items-start gap-2 rounded-lg border px-3 py-2 text-base shadow-lg",
            toast.kind === "error"
              ? "border-red-200 bg-red-50 text-red-700"
              : "border-emerald-200 bg-emerald-50 text-emerald-700"
          )}
        >
          {toast.kind === "error" ? (
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
          ) : (
            <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
          )}
          <span className="whitespace-pre-wrap">{toast.text}</span>
          <button onClick={dismissToast} aria-label="ปิด">
            <X className="h-4 w-4 shrink-0 opacity-60 hover:opacity-100" />
          </button>
        </div>
      )}
    </div>
  );
}
