"use client";

// Left rail of Timetable Studio — timetable-specific navigation ONLY.
// Organized as a WORKFLOW (6 stages × 10 steps, numbered) so users see the
// order of operations: เตรียมข้อมูล → สร้างตาราง → จัดตาราง → แจกจ่าย →
// ปรับตามกิจกรรม → ระบบสอนแทน. A single back button returns to the main menu.

import { useRouter } from "next/navigation";
import {
  ArrowLeft,
  BarChart3,
  Building2,
  CheckCircle2,
  FileSpreadsheet,
  FileText,
  GraduationCap,
  LayoutGrid,
  Link2,
  ListChecks,
  Search,
  Sparkles,
  Table2,
  Undo2,
  UserCheck,
  Users,
} from "lucide-react";
import { cn } from "@/lib/utils";
import type { LessonBlock } from "@/types/timetable";
import { GRADE_GROUP_LABELS } from "@/types/timetable";
import { BlockCard } from "./BlockCard";

export type StudioMode =
  | "schedules"   // landing — การ์ดตารางของเทอม (สร้าง/โคลน/เลือก)
  | "config"      // ตั้งค่าตาราง — คาบ/เวลา/เงื่อนไข off-soft-hard
  | "import"      // [1] นำเข้า & ข้อมูลครู
  | "rooms"       // [2] ห้องเรียน & ห้องพิเศษ
  | "special"     // [3] คาบพิเศษ
  | "blocks"      // [4] สร้างบล็อกวิชา
  | "workload"    // [5] ตรวจสอบภาระงานครู
  | "master"      // [6] ตารางหลัก (จัด/เผยแพร่)
  | "documents"   // [7] เอกสารตารางสอน
  | "share"       // [8] QR แจก
  | "variant"     // [9] ปรับรายวัน
  | "substitute"; // [10] ครูสอนแทน & Ledger

interface ClassroomItem {
  id: string;
  name: string;
  band?: string | null;
}

interface RailStep {
  mode: StudioMode;
  step: number; // 1..10
  icon: React.ReactNode;
  label: string;
  hint: string;
}

interface RailStage {
  emoji: string;
  title: string;
  steps: RailStep[];
}

const STAGES: RailStage[] = [
  {
    emoji: "📥",
    title: "เตรียมข้อมูล",
    steps: [
      { mode: "import", step: 1, icon: <FileSpreadsheet className="h-4 w-4" />, label: "นำเข้า & ข้อมูลครู", hint: "Excel / ครูจาก DB" },
      { mode: "rooms", step: 2, icon: <Building2 className="h-4 w-4" />, label: "ห้องเรียน & ห้องพิเศษ", hint: "เพิ่มห้อง/ความจุ" },
      { mode: "special", step: 3, icon: <ListChecks className="h-4 w-4" />, label: "คาบพิเศษ", hint: "โฮมรูม/ลูกเสือ/กิจกรรม" },
    ],
  },
  {
    emoji: "🧱",
    title: "สร้างตาราง",
    steps: [
      { mode: "blocks", step: 4, icon: <GraduationCap className="h-4 w-4" />, label: "สร้างบล็อกวิชา", hint: "วิชา+ครู+ห้อง/สัปดาห์" },
      { mode: "workload", step: 5, icon: <BarChart3 className="h-4 w-4" />, label: "ตรวจสอบภาระงานครู", hint: "คาบ/สัปดาห์ + gap" },
    ],
  },
  {
    emoji: "⚙️",
    title: "จัดตาราง",
    steps: [
      { mode: "master", step: 6, icon: <LayoutGrid className="h-4 w-4" />, label: "ตารางหลัก", hint: "จัดอัตโนมัติ + เผยแพร่" },
    ],
  },
  {
    emoji: "📤",
    title: "แจกจ่าย",
    steps: [
      { mode: "documents", step: 7, icon: <FileText className="h-4 w-4" />, label: "เอกสารตารางสอน", hint: "Excel / พิมพ์ A4" },
      { mode: "share", step: 8, icon: <Link2 className="h-4 w-4" />, label: "QR แจก", hint: "ลิงก์สาธารณะ + QR" },
    ],
  },
  {
    emoji: "📅",
    title: "ปรับตามกิจกรรม",
    steps: [
      { mode: "variant", step: 9, icon: <CheckCircle2 className="h-4 w-4" />, label: "ปรับรายวัน", hint: "วันกีฬาสี/ครูอบรม" },
    ],
  },
  {
    emoji: "🔄",
    title: "ระบบสอนแทน",
    steps: [
      { mode: "substitute", step: 10, icon: <UserCheck className="h-4 w-4" />, label: "ครูสอนแทน & Ledger", hint: "หาครูแทน + สะสมชั่วโมง" },
    ],
  },
];

const STEP_TO_STAGE = new Map<StudioMode, number>();
STAGES.forEach((stage, si) => stage.steps.forEach((s) => STEP_TO_STAGE.set(s.mode, si)));

interface TimetableRailProps {
  mode: StudioMode;
  setMode: (m: StudioMode) => void;
  year: string;
  setYear: (y: string) => void;
  semester: string;
  setSemester: (s: string) => void;
  schedules: { id: string; name: string }[];
  scheduleId: string | null;
  setScheduleId: (id: string | null) => void;
  viewBy: "classroom" | "teacher";
  setViewBy: (v: "classroom" | "teacher") => void;
  classrooms: ClassroomItem[];
  selectedClassroom: string;
  setSelectedClassroom: (id: string) => void;
  teachers: { id: string; name: string }[];
  selectedTeacher: string;
  setSelectedTeacher: (id: string) => void;
  unplaced: LessonBlock[];
  dragBlockId: string | null;
  setDragBlockId: (id: string | null) => void;
  onGenerate: () => void;
  onPublish: () => void;
  /** POC preflight — check before solving (blocking issues disable Generate) */
  onPreflight?: () => void;
  checking?: boolean;
  generateBlocked?: boolean;
  generating: boolean;
  publishing: boolean;
  canUndo: boolean;
  onUndo: () => void;
}

export function inferGradeBand(name: string): string | null {
  const m = name.match(/(ป\.|ม\.)(\d)/);
  if (!m) return null;
  const level = Number(m[2]);
  if (m[1] === "ป.") return level <= 3 ? "primary_low" : "primary_high";
  return level <= 3 ? "lower_secondary" : "upper_secondary";
}

const BAND_ORDER = ["primary_low", "primary_high", "lower_secondary", "upper_secondary"];

export function TimetableRail({
  mode,
  setMode,
  year,
  setYear,
  semester,
  setSemester,
  schedules,
  scheduleId,
  setScheduleId,
  viewBy,
  setViewBy,
  classrooms,
  selectedClassroom,
  setSelectedClassroom,
  teachers,
  selectedTeacher,
  setSelectedTeacher,
  unplaced,
  dragBlockId,
  setDragBlockId,
  onGenerate,
  onPublish,
  onPreflight,
  checking = false,
  generateBlocked = false,
  generating,
  publishing,
  canUndo,
  onUndo,
}: TimetableRailProps) {
  const router = useRouter();
  const activeStage = STEP_TO_STAGE.get(mode) ?? 0;

  const banded = classrooms.reduce<Record<string, ClassroomItem[]>>((acc, c) => {
    const band = c.band ?? "other";
    (acc[band] = acc[band] ?? []).push(c);
    return acc;
  }, {});
  const bands = [...BAND_ORDER.filter((b) => banded[b]), ...(banded.other ? ["other"] : [])];

  return (
    <aside className="flex h-full w-64 shrink-0 flex-col border-r bg-card">
      {/* back to main menu */}
      <div className="border-b p-3">
        <button
          onClick={() => router.push("/")}
          className="flex items-center gap-1.5 rounded-md px-2 py-1 text-base text-muted-foreground hover:bg-accent hover:text-foreground"
        >
          <ArrowLeft className="h-4 w-4" /> เมนูหลัก
        </button>
        <div className="mt-2 flex items-center gap-2 px-2">
          <Table2 className="h-5 w-5 text-violet-600" />
          <div>
            <div className="text-base font-bold">ตารางสอน</div>
            <div className="text-xs text-muted-foreground">Timetable Studio — 10 ขั้นตอน</div>
          </div>
        </div>
      </div>

      {/* term selector */}
      <div className="flex items-center gap-1.5 border-b px-3 py-2">
        <input
          value={year}
          onChange={(e) => setYear(e.target.value)}
          placeholder="ปี พ.ศ."
          className="w-[88px] rounded border px-1.5 py-1 text-sm"
          aria-label="ปีการศึกษา"
        />
        <select
          value={semester}
          onChange={(e) => setSemester(e.target.value)}
          className="flex-1 rounded border px-1.5 py-1 text-sm"
          aria-label="ภาคเรียน"
        >
          <option value="1">เทอม 1</option>
          <option value="2">เทอม 2</option>
        </select>
      </div>

      {/* timetable landing — card grid (สร้าง/โคลน/เลือกตาราง) */}
      <div className="border-b px-2 pb-2">
        <button
          onClick={() => setMode("schedules")}
          className={cn(
            "flex w-full items-center gap-2 rounded-md px-2 py-1.5 text-left text-sm font-semibold",
            mode === "schedules" || mode === "config"
              ? "bg-violet-600 text-white shadow-sm"
              : "bg-violet-50 text-violet-800 hover:bg-violet-100"
          )}
        >
          <LayoutGrid className="h-4 w-4" />
          ตารางสอนของเทอม
          <span className={cn("block text-xs font-normal", mode === "schedules" || mode === "config" ? "text-white/70" : "text-muted-foreground")}>
            สร้าง / โคลน / เลือกตาราง
          </span>
        </button>
      </div>

      {/* schedule selector — which timetable the workflow edits */}
      {schedules.length > 0 && (
        <div className="border-b px-3 py-2">
          <select
            value={scheduleId ?? ""}
            onChange={(e) => setScheduleId(e.target.value || null)}
            className="w-full rounded border px-1.5 py-1 text-sm"
            aria-label="เลือกตารางสอน"
          >
            <option value="">— ตารางเดิม (ไม่ผูกตาราง) —</option>
            {schedules.map((s) => (
              <option key={s.id} value={s.id}>{s.name}</option>
            ))}
          </select>
        </div>
      )}

      {/* workflow stages — accordion (active stage always open) */}
      <nav className="min-h-0 flex-1 overflow-y-auto p-2" aria-label="ขั้นตอนการทำงานตารางสอน">
        {STAGES.map((stage, si) => {
          const isOpen = si === activeStage;
          const first = stage.steps[0];
          const last = stage.steps[stage.steps.length - 1];
          if (!first || !last) return null;
          return (
            <div key={stage.title} className="mb-1.5">
              <button
                onClick={() => setMode(first.mode)}
                className={cn(
                  "flex w-full items-center gap-1.5 rounded-md px-2 py-1.5 text-left text-sm font-semibold",
                  isOpen ? "bg-violet-50 text-violet-800" : "text-slate-500 hover:bg-accent"
                )}
              >
                <span>{stage.emoji}</span>
                <span className="flex-1">
                  {stage.title}
                  <span className="block text-xs font-normal text-muted-foreground">
                    ขั้นตอน {first.step}–{last.step}
                  </span>
                </span>
                <span className="rounded-full bg-violet-100 px-1.5 text-xs font-bold text-violet-700">
                  {si + 1}
                </span>
              </button>

              {isOpen && (
                <div className="mt-1 space-y-0.5 pl-2">
                  {stage.steps.map((s) => {
                    const isActive = mode === s.mode;
                    return (
                      <button
                        key={s.mode}
                        onClick={() => setMode(s.mode)}
                        title={s.hint}
                        className={cn(
                          "flex w-full items-center gap-2 rounded-md px-2 py-1.5 text-left text-sm transition-colors",
                          isActive
                            ? "bg-violet-600 text-white shadow-sm"
                            : "text-slate-600 hover:bg-accent"
                        )}
                      >
                        <span
                          className={cn(
                            "flex h-4 w-4 shrink-0 items-center justify-center rounded-full text-xs font-bold",
                            isActive ? "bg-white/20 text-white" : "bg-slate-100 text-slate-500"
                          )}
                        >
                          {s.step}
                        </span>
                        {s.icon}
                        <span className="min-w-0 flex-1 leading-tight">
                          {s.label}
                          <span className={cn("block text-xs", isActive ? "text-white/70" : "text-muted-foreground")}>
                            {s.hint}
                          </span>
                        </span>
                      </button>
                    );
                  })}
                </div>
              )}
            </div>
          );
        })}
      </nav>

      {/* master-mode actions — ยังอยู่ใน rail เสมอ (Safeguard #1) */}
      {mode === "master" && (
        <div className="space-y-1.5 border-t p-2">
          {onPreflight && (
            <button
              onClick={onPreflight}
              disabled={checking || generating}
              className="flex w-full items-center justify-center gap-1.5 rounded-md border border-sky-600 bg-white px-2 py-1.5 text-sm font-medium text-sky-700 hover:bg-sky-50 disabled:opacity-50"
            >
              <Sparkles className="h-3.5 w-3.5" />
              {checking ? "กำลังตรวจสอบ..." : "ตรวจสอบก่อนจัด"}
            </button>
          )}
          <button
            onClick={onGenerate}
            disabled={generating || checking || generateBlocked}
            title={generateBlocked ? "มีปัญหาจากการตรวจสอบก่อนจัด — แก้ไขแล้วตรวจใหม่" : undefined}
            className="flex w-full items-center justify-center gap-1.5 rounded-md bg-sky-600 px-2 py-1.5 text-sm font-medium text-white hover:bg-sky-700 disabled:opacity-50"
          >
            <Sparkles className="h-3.5 w-3.5" />
            {generating ? "กำลังจัด..." : "จัดตารางอัตโนมัติ"}
          </button>
          <button
            onClick={onPublish}
            disabled={publishing}
            className="flex w-full items-center justify-center gap-1.5 rounded-md bg-emerald-600 px-2 py-1.5 text-sm font-medium text-white hover:bg-emerald-700 disabled:opacity-50"
          >
            <CheckCircle2 className="h-3.5 w-3.5" />
            {publishing ? "กำลังเผยแพร่..." : "เผยแพร่ตารางหลัก"}
          </button>
        </div>
      )}

      {/* view filter (master mode) */}
      {mode === "master" && (
        <div className="border-t p-2">
          <div className="mb-1.5 grid grid-cols-2 gap-1">
            <button
              onClick={() => setViewBy("classroom")}
              className={cn(
                "flex items-center justify-center gap-1 rounded px-1.5 py-1 text-xs font-medium",
                viewBy === "classroom" ? "bg-slate-800 text-white" : "bg-muted text-muted-foreground"
              )}
            >
              <LayoutGrid className="h-3 w-3" /> ห้องเรียน
            </button>
            <button
              onClick={() => setViewBy("teacher")}
              className={cn(
                "flex items-center justify-center gap-1 rounded px-1.5 py-1 text-xs font-medium",
                viewBy === "teacher" ? "bg-slate-800 text-white" : "bg-muted text-muted-foreground"
              )}
            >
              <Users className="h-3 w-3" /> ครู
            </button>
          </div>

          <div className="max-h-[26vh] overflow-y-auto">
            {viewBy === "classroom" ? (
              bands.map((band) => (
                <div key={band} className="mb-1.5">
                  <div className="px-1.5 py-0.5 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                    {GRADE_GROUP_LABELS[band] ?? "อื่นๆ"}
                  </div>
                  {(banded[band] ?? []).map((c) => (
                    <button
                      key={c.id}
                      onClick={() => setSelectedClassroom(c.id)}
                      className={cn(
                        "mb-0.5 flex w-full items-center gap-2 rounded-md px-2 py-1 text-left text-sm",
                        selectedClassroom === c.id
                          ? "bg-violet-100 font-semibold text-violet-800"
                          : "text-slate-600 hover:bg-accent"
                      )}
                    >
                      {c.name}
                    </button>
                  ))}
                </div>
              ))
            ) : (
              <>
                <button
                  onClick={() => setSelectedTeacher("")}
                  className={cn(
                    "mb-0.5 flex w-full items-center gap-2 rounded-md px-2 py-1 text-left text-sm",
                    selectedTeacher === "" ? "bg-violet-100 font-semibold text-violet-800" : "text-slate-600 hover:bg-accent"
                  )}
                >
                  ทุกคน
                </button>
                {teachers.map((t) => (
                  <button
                    key={t.id}
                    onClick={() => setSelectedTeacher(t.id)}
                    className={cn(
                      "mb-0.5 flex w-full items-center gap-2 rounded-md px-2 py-1 text-left text-sm",
                      selectedTeacher === t.id
                        ? "bg-violet-100 font-semibold text-violet-800"
                        : "text-slate-600 hover:bg-accent"
                    )}
                  >
                    {t.name}
                  </button>
                ))}
              </>
            )}
          </div>
        </div>
      )}

      {/* unplaced blocks (master mode) */}
      {mode === "master" && (
        <div className="min-h-0 flex-1 overflow-y-auto border-t p-2">
          <div className="mb-1 flex items-center gap-1 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
            <Search className="h-3 w-3" /> บล็อกที่ยังไม่ได้วาง ({unplaced.length})
          </div>
          {unplaced.length === 0 ? (
            <p className="px-1.5 text-xs text-slate-400">ทุกบล็อกถูกวางครบแล้ว</p>
          ) : (
            <div className="space-y-1">
              {unplaced.map((b) => (
                <BlockCard
                  key={b.id}
                  subject={b.subject_area}
                  teacher={b.teacher_id}
                  isHomeroom={b.is_homeroom}
                  isDoublePeriod={b.is_double_period}
                  isOutdoorPe={b.is_outdoor_pe}
                  isHeavySubject={b.is_heavy_subject}
                  mode={dragBlockId === b.id ? "solved" : "master"}
                  compact
                  draggable
                  onDragStart={() => setDragBlockId(b.id)}
                  className="w-full"
                  title={`${b.subject_area} · ${b.periods_per_week} คาบ/สัปดาห์ — ลากไปวางในตาราง`}
                />
              ))}
            </div>
          )}
        </div>
      )}

      {/* footer */}
      <div className="flex items-center gap-1 border-t p-2">
        <button
          onClick={onUndo}
          disabled={!canUndo}
          className="flex flex-1 items-center justify-center gap-1 rounded-md border px-2 py-1 text-xs text-slate-600 hover:bg-accent disabled:opacity-40"
        >
          <Undo2 className="h-3.5 w-3.5" /> ย้อนกลับ
        </button>
        <span className="text-xs text-muted-foreground">OR-Tools CP-SAT</span>
      </div>
    </aside>
  );
}