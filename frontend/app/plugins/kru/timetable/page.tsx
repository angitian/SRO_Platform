"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import {
  AlertTriangle,
  CalendarRange,
  CheckCircle2,
  Download,
  FileSpreadsheet,
  RefreshCw,
  Sparkles,
  UserCheck,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { kruApi } from "@/lib/kru-api";
import { useAdminSchool } from "@/lib/context/admin-school-context";
import { AdminSchoolGate, AdminSchoolSelector } from "@/components/admin/AdminSchoolSelector";
import {
  DAY_LABELS,
  GenerateResponse,
  GRADE_GROUP_LABELS,
  LessonBlock,
  PERIOD_LABELS,
  SubstituteCandidate,
  TimetableSlot,
} from "@/types/timetable";

// ── helpers ────────────────────────────────────────────────────────────────
const STATUS_CLS: Record<string, string> = {
  OPTIMAL: "bg-emerald-100 text-emerald-700 border-emerald-200",
  FEASIBLE: "bg-blue-100 text-blue-700 border-blue-200",
  INFEASIBLE: "bg-red-100 text-red-700 border-red-200",
};

function gradeGroupBadge(b: LessonBlock) {
  if (!b.grade_group) return null;
  return (
    <span className="ml-1 rounded bg-violet-100 px-1 text-xs text-violet-600">
      {GRADE_GROUP_LABELS[b.grade_group] ?? b.grade_group}
    </span>
  );
}

// ── page ────────────────────────────────────────────────────────────────────
export default function TimetablePage() {
  // Super admin must pick the school they are operating on (?school_id=);
  // changing it reloads every school-scoped query below.
  const { adminSchoolId, needsSchoolSelection } = useAdminSchool();
  const [year, setYear] = useState("2569");
  const [semester, setSemester] = useState("1");
  const [blocks, setBlocks] = useState<LessonBlock[]>([]);
  const [entries, setEntries] = useState<TimetableSlot[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [generating, setGenerating] = useState(false);
  const [publishing, setPublishing] = useState(false);
  const [lastGen, setLastGen] = useState<GenerateResponse | null>(null);
  const [dragBlockId, setDragBlockId] = useState<string | null>(null);
  const [selectedClassroom, setSelectedClassroom] = useState<string>("");
  const [importing, setImporting] = useState(false);

  // substitute panel
  const [subDate, setSubDate] = useState(new Date().toISOString().slice(0, 10));
  const [subPeriod, setSubPeriod] = useState(1);
  const [subCandidates, setSubCandidates] = useState<SubstituteCandidate[]>([]);
  const [ledger, setLedger] = useState<{ teacher_id: string; teacher_name: string; approved_hours: number }[]>([]);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [bRes, tRes] = await Promise.all([
        kruApi.getTimetableBlocks(),
        kruApi.getTimetable({ academic_year: year, semester }),
      ]);
      setBlocks(bRes.data ?? []);
      setEntries(tRes.data ?? []);
      setSelectedClassroom((prev) => prev || (bRes.data?.[0]?.classroom_id ?? ""));
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? e?.message ?? "โหลดข้อมูลไม่สำเร็จ");
    } finally {
      setLoading(false);
    }
  }, [year, semester]);

  useEffect(() => {
    if (needsSchoolSelection) return;
    load();
  }, [load, adminSchoolId, needsSchoolSelection]);

  const classrooms = useMemo(() => {
    const map = new Map<string, string>();
    for (const b of blocks) map.set(b.classroom_id, b.classroom_id);
    for (const e of entries) map.set(e.classroom_id, e.classroom_name);
    return Array.from(map.entries()).map(([id, name]) => ({ id, name }));
  }, [blocks, entries]);

  const classroomName = useMemo(() => {
    const e = entries.find((x) => x.classroom_id === selectedClassroom);
    if (e) return e.classroom_name;
    const b = blocks.find((x) => x.classroom_id === selectedClassroom);
    return b ? b.classroom_id : "—";
  }, [entries, blocks, selectedClassroom]);

  // grid: cells of the selected classroom
  const cellMap = useMemo(() => {
    const map: Record<string, TimetableSlot[]> = {};
    for (const e of entries) {
      if (e.classroom_id !== selectedClassroom) continue;
      const key = `${e.day}-${e.period}`;
      (map[key] = map[key] ?? []).push(e);
    }
    return map;
  }, [entries, selectedClassroom]);

  const unplacedBlocks = useMemo(
    () =>
      blocks.filter((b) => {
        if (b.classroom_id !== selectedClassroom) return false;
        return !entries.some((e) => e.block_id === b.id);
      }),
    [blocks, entries, selectedClassroom]
  );

  // ── actions ───────────────────────────────────────────────────────────────
  const handleGenerate = async () => {
    setGenerating(true);
    setError(null);
    try {
      const res = await kruApi.generateTimetable({
        academic_year: year,
        semester,
        time_limit_seconds: 30,
      });
      const data = res.data as GenerateResponse;
      setLastGen(data);
      if (data.status === "INFEASIBLE") {
        setError(data.conflicts.join(" · ") || "ไม่สามารถจัดตารางได้");
        return;
      }
      // Rebuild entries from assignments (block metadata from blocks list).
      const blockById = new Map(blocks.map((b) => [b.id, b]));
      const rebuilt: TimetableSlot[] = data.assignments
        .map((a) => {
          const b = blockById.get(a.block_id);
          if (!b) return null;
          const teacherEntry = entries.find((e) => e.block_id === a.block_id);
          return {
            entry_id: `gen-${a.block_id}-${a.day}-${a.period}`,
            day: a.day,
            period: a.period,
            block_id: b.id,
            classroom_id: b.classroom_id,
            classroom_name: teacherEntry?.classroom_name ?? b.classroom_id,
            teacher_id: b.teacher_id,
            teacher_name: teacherEntry?.teacher_name ?? b.teacher_id,
            subject_area: b.subject_area,
            is_double_period: b.is_double_period,
            is_homeroom: b.is_homeroom,
            grade_group: b.grade_group,
          } as TimetableSlot;
        })
        .filter(Boolean) as TimetableSlot[];
      setEntries(rebuilt);
      setNotice(`จัดตารางสำเร็จ (${data.status}) — ${rebuilt.length} คาบ`);
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? e?.message ?? "จัดตารางไม่สำเร็จ");
    } finally {
      setGenerating(false);
    }
  };

  const handlePublish = async () => {
    if (!lastGen) {
      setError("กรุณากด 'จัดตารางอัตโนมัติ' หรือปรับตารางก่อนเผยแพร่");
      return;
    }
    setPublishing(true);
    setError(null);
    try {
      const assignments = entries.map((e) => ({ block_id: e.block_id, day: e.day, period: e.period }));
      const res = await kruApi.publishTimetable({
        academic_year: year,
        semester,
        result_status: lastGen.status,
        assignments,
      });
      const data = res.data as any;
      setNotice(
        `เผยแพร่แล้ว: ${data.entries_count} คาบ · auto-assign +${data.auto_assign?.added ?? 0}`
      );
      await load();
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? e?.message ?? "เผยแพร่ไม่สำเร็จ");
    } finally {
      setPublishing(false);
    }
  };

  const handleImport = async (file: File | undefined) => {
    if (!file) return;
    setImporting(true);
    setError(null);
    try {
      const res = await kruApi.importTimetableBlocks(file, year, semester);
      const data = res.data as any;
      if (data?.errors?.length) {
        setError(`นำเข้า ${data.parsed} บล็อก แต่มีข้อผิดพลาด ${data.errors.length} รายการ:\n${data.errors.slice(0, 8).join("\n")}`);
      } else {
        setNotice(`นำเข้า ${data?.parsed ?? 0} บล็อกสำเร็จ`);
      }
      await load();
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? e?.message ?? "นำเข้าไม่สำเร็จ");
    } finally {
      setImporting(false);
    }
  };

  const handleDrop = async (day: number, period: number) => {
    if (!dragBlockId) return;
    const block = blocks.find((b) => b.id === dragBlockId);
    if (!block) return;
    try {
      const res = await kruApi.validateTimetableMove({
        block_id: dragBlockId,
        day,
        period,
      });
      const data = res.data as { allowed: boolean; conflicts: string[] };
      if (!data.allowed) {
        setError(data.conflicts.join(" · ") || "คาบนี้ไม่ว่าง");
        return;
      }
      setEntries((prev) => {
        const rest = prev.filter((e) => e.block_id !== dragBlockId);
        return [
          ...rest,
          {
            entry_id: `mv-${dragBlockId}-${day}-${period}`,
            day,
            period,
            block_id: block.id,
            classroom_id: block.classroom_id,
            classroom_name: classroomName,
            teacher_id: block.teacher_id,
            teacher_name: block.teacher_id,
            subject_area: block.subject_area,
            is_double_period: block.is_double_period,
            is_homeroom: block.is_homeroom,
            grade_group: block.grade_group,
          } as TimetableSlot,
        ];
      });
      setNotice(`ย้าย '${block.subject_area}' ไป คาบ ${period} วัน ${DAY_LABELS[day - 1]} แล้ว`);
      setDragBlockId(null);
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? e?.message ?? "ตรวจสอบคาบไม่สำเร็จ");
    }
  };

  const findSubs = async () => {
    setError(null);
    try {
      const res = await kruApi.findSubstitutes({ date: subDate, period: subPeriod });
      setSubCandidates(res.data?.candidates ?? []);
    } catch (e: any) {
      setError(e?.message ?? "ค้นหาครูแทนไม่สำเร็จ");
    }
  };

  const loadLedger = async () => {
    try {
      const res = await kruApi.getSubstituteLedger({ academic_year: year, semester });
      setLedger(res.data ?? []);
    } catch {
      /* non-fatal */
    }
  };

  useEffect(() => {
    if (needsSchoolSelection) return;
    loadLedger();
  }, [year, semester, adminSchoolId, needsSchoolSelection]);

  // ── render ────────────────────────────────────────────────────────────────
  return (
    <div className="space-y-4 p-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-800">ตารางสอน (Timetable)</h1>
          <p className="text-base text-slate-500">
            จัดตารางอัตโนมัติด้วย OR-Tools CP-SAT · ลาก-วางเพื่อปรับคาบ · เผยแพร่เพื่อ auto-assign
          </p>
        </div>
        <div className="flex items-center gap-2">
          <AdminSchoolSelector />
          <input
            className="rounded border px-2 py-1 text-base"
            value={year}
            onChange={(e) => setYear(e.target.value)}
            aria-label="ปีการศึกษา"
            placeholder="ปีการศึกษา"
          />
          <select
            className="rounded border px-2 py-1 text-base"
            value={semester}
            onChange={(e) => setSemester(e.target.value)}
            aria-label="ภาคเรียน"
          >
            <option value="1">ภาคเรียนที่ 1</option>
            <option value="2">ภาคเรียนที่ 2</option>
          </select>
          <label className="cursor-pointer rounded border px-2 py-1 text-base text-slate-600 hover:bg-slate-50">
            <FileSpreadsheet className="mr-1 inline h-4 w-4" />
            นำเข้า Excel
            <input
              type="file"
              accept=".xlsx,.xls,.csv"
              className="hidden"
              disabled={importing}
              onChange={(e) => handleImport(e.target.files?.[0])}
            />
          </label>
          <button
            className="rounded bg-blue-600 px-3 py-1.5 text-base text-white hover:bg-blue-700 disabled:opacity-50"
            onClick={handleGenerate}
            disabled={generating}
          >
            <Sparkles className="mr-1 inline h-4 w-4" />
            {generating ? "กำลังจัด..." : "จัดตารางอัตโนมัติ"}
          </button>
          <button
            className="rounded bg-emerald-600 px-3 py-1.5 text-base text-white hover:bg-emerald-700 disabled:opacity-50"
            onClick={handlePublish}
            disabled={publishing}
          >
            <CheckCircle2 className="mr-1 inline h-4 w-4" />
            {publishing ? "กำลังเผยแพร่..." : "เผยแพร่"}
          </button>
        </div>
      </div>

      {/* admin must pick a school before the school-bound content loads */}
      <AdminSchoolGate>

      {notice && (
        <div className="flex items-center justify-between rounded border border-emerald-200 bg-emerald-50 px-3 py-2 text-base text-emerald-700">
          <span>{notice}</span>
          <button onClick={() => setNotice(null)} aria-label="ปิด">×</button>
        </div>
      )}
      {error && (
        <div className="whitespace-pre-wrap rounded border border-red-200 bg-red-50 px-3 py-2 text-base text-red-700">
          <AlertTriangle className="mr-1 inline h-4 w-4" />
          {error}
        </div>
      )}

      {lastGen && (
        <div className={cn("rounded border px-3 py-2 text-base", STATUS_CLS[lastGen.status])}>
          สถานะ solver: <b>{lastGen.status}</b> · objective {lastGen.objective} ·{" "}
          {lastGen.assignments.length} คาบ
        </div>
      )}

      <div className="flex flex-wrap items-center gap-3">
        <label className="text-base text-slate-600">ห้องเรียน:</label>
        <select
          className="rounded border px-2 py-1 text-base"
          value={selectedClassroom}
          onChange={(e) => setSelectedClassroom(e.target.value)}
        >
          {classrooms.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}
            </option>
          ))}
        </select>
        <button className="text-base text-blue-600 hover:underline" onClick={load}>
          <RefreshCw className="mr-1 inline h-3.5 w-3.5" /> รีโหลด
        </button>
      </div>

      {/* 5×8 grid */}
      <div className="overflow-x-auto rounded-lg border bg-white">
        <table className="w-full border-collapse text-base">
          <thead>
            <tr>
              <th className="border-b border-r bg-slate-50 p-2 text-left text-slate-500">คาบ</th>
              {DAY_LABELS.map((d) => (
                <th key={d} className="border-b border-r bg-slate-50 p-2 text-center text-slate-600">
                  {d}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {PERIOD_LABELS.map((pl, pi) => (
              <tr key={pl}>
                <td className="border-b border-r bg-slate-50 p-2 text-center font-medium text-slate-500">
                  {pl}
                </td>
                {DAY_LABELS.map((_, di) => {
                  const cells = cellMap[`${di + 1}-${pi + 1}`] ?? [];
                  return (
                    <td
                      key={di}
                      className="h-14 border-b border-r p-1 align-top"
                      onDragOver={(e) => e.preventDefault()}
                      onDrop={() => handleDrop(di + 1, pi + 1)}
                    >
                      {cells.length === 0 ? (
                        <div className="h-full w-full rounded bg-slate-50/60" />
                      ) : (
                        cells.map((c) => (
                          <div
                            key={c.entry_id}
                            draggable
                            onDragStart={() => setDragBlockId(c.block_id)}
                            className={cn(
                              "cursor-grab rounded border px-1.5 py-1 text-sm",
                              c.is_homeroom
                                ? "border-violet-200 bg-violet-50 text-violet-700"
                                : "border-blue-200 bg-blue-50 text-blue-800"
                            )}
                            title={`${c.subject_area} · ${c.teacher_name}`}
                          >
                            <div className="font-medium">{c.subject_area}</div>
                            <div className="truncate text-xs opacity-70">{c.teacher_name}</div>
                          </div>
                        ))
                      )}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* unplaced blocks for this classroom */}
      {unplacedBlocks.length > 0 && (
        <div className="rounded-lg border border-amber-200 bg-amber-50 p-3">
          <div className="mb-2 text-base font-medium text-amber-700">
            บล็อกที่ยังไม่ได้วาง ({classroomName}):
          </div>
          <div className="flex flex-wrap gap-2">
            {unplacedBlocks.map((b) => (
              <div
                key={b.id}
                draggable
                onDragStart={() => setDragBlockId(b.id)}
                className="cursor-grab rounded border border-amber-300 bg-white px-2 py-1 text-sm text-slate-700"
              >
                {b.subject_area} · {b.periods_per_week} คาบ/สัปดาห์
                {gradeGroupBadge(b)}
              </div>
            ))}
          </div>
          <p className="mt-1 text-xs text-amber-600">
            ลากบล็อกไปวางในช่องว่างของตาราง (ตรวจสอบการชนกับตารางทั้งโรงเรียนอัตโนมัติ)
          </p>
        </div>
      )}

      {/* substitutes + ledger */}
      <div className="grid gap-4 lg:grid-cols-2">
        <div className="rounded-lg border bg-white p-3">
          <div className="mb-2 flex items-center gap-2 text-base font-medium text-slate-700">
            <UserCheck className="h-4 w-4" /> หาครูสอนแทน
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <input
              type="date"
              className="rounded border px-2 py-1 text-base"
              value={subDate}
              onChange={(e) => setSubDate(e.target.value)}
            />
            <select
              className="rounded border px-2 py-1 text-base"
              value={subPeriod}
              onChange={(e) => setSubPeriod(Number(e.target.value))}
            >
              {PERIOD_LABELS.map((p, i) => (
                <option key={p} value={i + 1}>{p}</option>
              ))}
            </select>
            <button className="rounded bg-slate-700 px-3 py-1 text-base text-white" onClick={findSubs}>
              ค้นหา
            </button>
          </div>
          {subCandidates.length > 0 && (
            <ul className="mt-2 space-y-1">
              {subCandidates.map((c) => (
                <li key={c.teacher_id} className="flex items-center justify-between rounded border px-2 py-1 text-base">
                  <span>
                    {c.teacher_name}{" "}
                    <span className="text-xs text-slate-400">
                      {c.subject_areas.join(", ")} · สะสม {c.ledger_hours} คาบ
                    </span>
                  </span>
                  <span className={cn("rounded px-1.5 text-xs", c.free ? "bg-emerald-100 text-emerald-700" : "bg-red-100 text-red-600")}>
                    {c.free ? "ว่าง" : "ไม่ว่าง"}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="rounded-lg border bg-white p-3">
          <div className="mb-2 flex items-center gap-2 text-base font-medium text-slate-700">
            <CalendarRange className="h-4 w-4" /> Ledger สอนแทนสะสม (เทอมนี้)
          </div>
          {ledger.length === 0 ? (
            <p className="text-base text-slate-400">ยังไม่มีชั่วโมงสอนแทนที่อนุมัติ</p>
          ) : (
            <ul className="space-y-1">
              {ledger.slice(0, 10).map((r) => (
                <li key={r.teacher_id} className="flex items-center justify-between rounded border px-2 py-1 text-base">
                  <span>{r.teacher_name}</span>
                  <span className="font-medium text-emerald-700">{r.approved_hours} คาบ</span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      {loading && <div className="text-base text-slate-400">กำลังโหลด...</div>}

      </AdminSchoolGate>
    </div>
  );
}
