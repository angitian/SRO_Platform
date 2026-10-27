"use client";

// ImportPanel — ขั้นตอน [1] เลือกแหล่งข้อมูลครู & นำเข้า
// 3 แหล่ง (การ์ดกดเลือก): 🗂 ทะเบียนบุคลากร · 🕘 บทบาทจากประวัติเทอม · 📥 อัปโหลด Excel
// ครูที่ติ๊กเลือกขึ้นเป็น teacher pool ของ workspace → กรองขั้นตอนถัดไป
// Import summary บังคับสมการ P1: แถวทั้งหมด = parsed + merged + upserted + errors

import { useCallback, useEffect, useMemo, useState } from "react";
import {
  ArrowRight, CheckCircle2, Clock, FileSpreadsheet, GraduationCap,
  Loader2, Upload, Users, XCircle,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { kruApi } from "@/lib/kru-api";
import type { ScheduleImportResult } from "@/types/timetable";
import type { StudioMode } from "./TimetableRail";

interface ImportPanelProps {
  year: string;
  semester: string;
  onNotice: (msg: string) => void;
  onError: (msg: string) => void;
  onNavigate: (m: StudioMode) => void;
  scheduleId?: string | null;
  selectedTeachers: Set<string>;
  onSelectedTeachersChange: (ids: Set<string>) => void;
}

interface RosterTeacher {
  id: string;
  full_name: string;
  department?: string | null;
  program_type?: string | null;
  teacher_code?: string | null;
}

interface TermOption {
  id: string;
  academic_year: string;
  term: string;
  revision_no: number;
  teacher_count: number;
  created_by_name?: string | null;
}

interface TermAssignment {
  teacher_id: string;
  teacher_name: string;
  teacher_code?: string | null;
  department?: string | null;
  homeroom_assignments: { classroom_name?: string | null; is_primary: boolean }[];
  subject_assignments: { subject_name?: string | null; classroom_name?: string | null; periods_per_week: number }[];
  total_periods_assigned: number;
  workload_status?: string;
}

type SourceKey = "roster" | "term" | "excel";

const SOURCES: { key: SourceKey; icon: React.ReactNode; title: string; desc: string }[] = [
  {
    key: "roster",
    icon: <Users className="h-5 w-5" />,
    title: "ทะเบียนบุคลากร",
    desc: "เลือกครูจากระบบบุคลากร — ติ๊กรายคนหรือทั้งหมด",
  },
  {
    key: "term",
    icon: <Clock className="h-5 w-5" />,
    title: "บทบาทจากประวัติเทอม",
    desc: "ดึงครูพร้อมบทบาท (ประจำชั้น/วิชา/คาบ) จาก snapshot เทอมก่อน",
  },
  {
    key: "excel",
    icon: <Upload className="h-5 w-5" />,
    title: "อัปโหลด Excel",
    desc: "ไฟล์ Course_Mapping ของโรงเรียน → ครู/ห้อง/บล็อกครบในครั้งเดียว",
  },
];

export function ImportPanel({
  year, semester, onNotice, onError, onNavigate, scheduleId,
  selectedTeachers, onSelectedTeachersChange,
}: ImportPanelProps) {
  const [source, setSource] = useState<SourceKey>("roster");
  const [importing, setImporting] = useState(false);
  const [lastImport, setLastImport] = useState<ScheduleImportResult | null>(null);
  const [teachers, setTeachers] = useState<RosterTeacher[]>([]);
  const [classroomCount, setClassroomCount] = useState(0);
  const [roomCount, setRoomCount] = useState(0);
  const [blockCount, setBlockCount] = useState(0);
  const [loading, setLoading] = useState(true);

  // term-history state
  const [terms, setTerms] = useState<TermOption[]>([]);
  const [termPick, setTermPick] = useState("");
  const [assignments, setAssignments] = useState<TermAssignment[]>([]);
  const [termLoading, setTermLoading] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [tRes, cRes, rRes, bRes] = await Promise.all([
        kruApi.getStaffTeachers({}),
        kruApi.getClassrooms(),
        kruApi.getTimetableRooms(),
        kruApi.getTimetableBlocks(undefined, scheduleId ?? undefined),
      ]);
      const tList: any[] = tRes?.data?.items ?? tRes?.data ?? [];
      setTeachers(tList);
      const cList: any[] = cRes?.data?.items ?? cRes?.data ?? [];
      setClassroomCount(cList.length);
      setRoomCount((rRes.data ?? []).length);
      setBlockCount((bRes.data ?? []).length);
    } catch (e: any) {
      onError(e?.response?.data?.detail ?? e?.message ?? "โหลดข้อมูลไม่สำเร็จ");
    } finally {
      setLoading(false);
    }
  }, [onError, scheduleId]);

  useEffect(() => {
    load();
  }, [load]);

  // load term snapshots lazily when the card opens
  useEffect(() => {
    if (source !== "term" || terms.length) return;
    (async () => {
      try {
        const res = await kruApi.getStaffTerms();
        const items: TermOption[] = res?.data?.items ?? [];
        setTerms(items);
        if (items.length && !termPick) setTermPick(items[0]!.id);
      } catch {
        setTerms([]);
      }
    })();
  }, [source, terms.length, termPick]);

  // load assignments of the picked term
  useEffect(() => {
    if (source !== "term" || !termPick) return;
    const t = terms.find((x) => x.id === termPick);
    if (!t) return;
    setTermLoading(true);
    (async () => {
      try {
        const res = await kruApi.getStaffAssignments({
          academic_year: t.academic_year,
          term: t.term,
          revision_no: t.revision_no,
        });
        setAssignments(res?.data?.items ?? []);
      } catch (e: any) {
        onError(e?.response?.data?.detail ?? e?.message ?? "โหลดบทบาทเทอมไม่สำเร็จ");
        setAssignments([]);
      } finally {
        setTermLoading(false);
      }
    })();
  }, [source, termPick, terms, onError]);

  const toggleTeacher = (id: string) => {
    const next = new Set(selectedTeachers);
    if (next.has(id)) next.delete(id);
    else next.add(id);
    onSelectedTeachersChange(next);
  };

  const selectAll = (ids: string[]) =>
    onSelectedTeachersChange(new Set([...selectedTeachers, ...ids]));

  const handleImport = async (file: File | undefined) => {
    if (!file) return;
    setImporting(true);
    setLastImport(null);
    try {
      const res = scheduleId
        ? await kruApi.importScheduleExcel(scheduleId, file)
        : await kruApi.importTimetableBlocks(file, year, semester);
      const data = res.data as ScheduleImportResult;
      setLastImport(data);
      const errCount = data?.errors?.length ?? 0;
      if (errCount) {
        onError(`นำเข้า ${data.parsed} แถว — มีข้อผิดพลาด ${errCount} แถว (ดูรายละเอียดด้านล่าง)`);
      } else {
        onNotice(
          `นำเข้าสำเร็จครบ ${data.total_rows ?? data.parsed} แถว: ` +
          `${data.parsed} รายการ` +
          (data.merged ? ` · รวมซ้ำ ${data.merged}` : "") +
          (data.skipped ? ` · ข้าม ${data.skipped}` : "") +
          (data.upserted_teachers ? ` · ครูใหม่ ${data.upserted_teachers}` : "")
        );
      }
      await load();
    } catch (e: any) {
      onError(e?.response?.data?.detail ?? e?.message ?? "นำเข้าไม่สำเร็จ");
    } finally {
      setImporting(false);
    }
  };

  const byDepartment = useMemo(() => {
    const map = new Map<string, number>();
    for (const t of teachers) {
      const d = t.department || "ไม่ระบุหมวด";
      map.set(d, (map.get(d) ?? 0) + 1);
    }
    return Array.from(map.entries()).sort((a, b) => a[0].localeCompare(b[0], "th"));
  }, [teachers]);

  return (
    <div className="w-full space-y-4 p-2">
      <div>
        <h2 className="flex items-center gap-2 text-xl font-bold text-slate-800">
          <FileSpreadsheet className="h-5 w-5 text-violet-600" /> ขั้นตอน 1 — เลือกข้อมูลครู &amp; นำเข้า
        </h2>
        <p className="text-base text-slate-500">
          เลือกแหล่งข้อมูลครู: ทะเบียนบุคลากร / บทบาทจากประวัติเทอม / อัปโหลด Excel
          {selectedTeachers.size > 0 && (
            <span className="ml-2 rounded-full bg-violet-100 px-2 py-0.5 text-sm text-violet-700">
              เลือกครู {selectedTeachers.size} คน
              <button
                className="ml-1 opacity-60 hover:opacity-100"
                onClick={() => onSelectedTeachersChange(new Set())}
                title="ล้างการเลือก"
              >
                ✕
              </button>
            </span>
          )}
        </p>
      </div>

      {/* ── source cards ── */}
      <div className="grid gap-3 sm:grid-cols-3">
        {SOURCES.map((s) => (
          <button
            key={s.key}
            onClick={() => setSource(s.key)}
            className={cn(
              "rounded-xl border p-3 text-left transition",
              source === s.key
                ? "border-violet-400 bg-violet-50 ring-2 ring-violet-200"
                : "border-slate-200 bg-white hover:border-violet-200 hover:bg-violet-50/40"
            )}
          >
            <div className={cn("mb-1", source === s.key ? "text-violet-600" : "text-slate-400")}>
              {s.icon}
            </div>
            <div className="text-base font-semibold text-slate-800">{s.title}</div>
            <div className="text-sm text-slate-500">{s.desc}</div>
          </button>
        ))}
      </div>

      {/* ── summary strip ── */}
      <div className="grid grid-cols-3 gap-3">
        <SummaryCard icon={<Users className="h-5 w-5 text-violet-600" />} label="ครูในระบบ" value={teachers.length} />
        <SummaryCard icon={<GraduationCap className="h-5 w-5 text-sky-600" />} label="ห้องเรียน" value={classroomCount} />
        <SummaryCard icon={<FileSpreadsheet className="h-5 w-5 text-emerald-600" />} label="ห้องพิเศษ" value={roomCount} />
      </div>

      {loading ? (
        <div className="py-8 text-center text-base text-muted-foreground">กำลังโหลดข้อมูล...</div>
      ) : source === "roster" ? (
        /* ── roster: teacher checkboxes ── */
        <div className="overflow-hidden rounded-xl border bg-white">
          <div className="flex items-center justify-between border-b bg-slate-50 px-3 py-2">
            <span className="text-base font-semibold text-slate-700">
              ทะเบียนบุคลากร — {teachers.length} คน
            </span>
            <button
              onClick={() => selectAll(teachers.map((t) => t.id))}
              className="rounded border px-2 py-0.5 text-sm text-violet-600 hover:bg-violet-50"
            >
              เลือกทั้งหมด
            </button>
          </div>
          {teachers.length === 0 ? (
            <div className="p-4 text-base text-slate-400">
              ยังไม่มีครูในทะเบียน — เพิ่มครูที่เมนู "บุคลากร" หรืออัปโหลด Excel
            </div>
          ) : (
            <div className="max-h-[38vh] overflow-y-auto">
              <table className="w-full border-collapse text-base">
                <thead className="sticky top-0 bg-slate-50 text-left text-sm text-slate-500">
                  <tr>
                    <th className="w-8 border-b border-r p-2"></th>
                    <th className="border-b border-r p-2">ชื่อ-นามสกุล</th>
                    <th className="border-b border-r p-2">รหัสครู</th>
                    <th className="border-b border-r p-2">หมวด</th>
                    <th className="border-b p-2">โปรแกรม</th>
                  </tr>
                </thead>
                <tbody>
                  {teachers.map((t) => (
                    <tr
                      key={t.id}
                      className={cn(
                        "cursor-pointer border-b last:border-0 hover:bg-violet-50/50",
                        selectedTeachers.has(t.id) && "bg-violet-50"
                      )}
                      onClick={() => toggleTeacher(t.id)}
                    >
                      <td className="p-2 text-center">
                        <input type="checkbox" checked={selectedTeachers.has(t.id)} readOnly />
                      </td>
                      <td className="p-2 font-medium text-slate-800">{t.full_name}</td>
                      <td className="p-2 text-slate-500">{t.teacher_code ?? "—"}</td>
                      <td className="p-2 text-slate-600">{t.department ?? "—"}</td>
                      <td className="p-2 text-slate-600">
                        {t.program_type ? { regular: "ปกติ", mep: "MEP", ep: "EP" }[t.program_type] ?? t.program_type : "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {byDepartment.length > 0 && (
            <div className="flex flex-wrap gap-1.5 border-t bg-slate-50/60 px-3 py-2">
              {byDepartment.map(([d, n]) => (
                <span key={d} className="rounded-full bg-white px-2 py-0.5 text-xs text-slate-600 ring-1 ring-slate-200">
                  {d}: {n}
                </span>
              ))}
            </div>
          )}
        </div>
      ) : source === "term" ? (
        /* ── term history: roles from previous snapshots ── */
        <div className="overflow-hidden rounded-xl border bg-white">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b bg-slate-50 px-3 py-2">
            <span className="text-base font-semibold text-slate-700">บทบาทจากประวัติเทอม</span>
            <div className="flex items-center gap-2">
              <select
                value={termPick}
                onChange={(e) => setTermPick(e.target.value)}
                className="rounded border bg-white px-2 py-1 text-sm"
              >
                {terms.length === 0 && <option value="">— ไม่มีประวัติเทอม —</option>}
                {terms.map((t) => (
                  <option key={t.id} value={t.id}>
                    ปี {t.academic_year} เทอม {t.term} (v{t.revision_no} · {t.teacher_count} คน)
                  </option>
                ))}
              </select>
              {assignments.length > 0 && (
                <button
                  onClick={() => selectAll(assignments.map((a) => a.teacher_id))}
                  className="rounded border px-2 py-0.5 text-sm text-violet-600 hover:bg-violet-50"
                >
                  เลือกทั้งหมด
                </button>
              )}
            </div>
          </div>
          {termLoading ? (
            <div className="p-6 text-center text-base text-slate-400">กำลังโหลดบทบาท...</div>
          ) : assignments.length === 0 ? (
            <div className="p-4 text-base text-slate-400">
              ไม่มีข้อมูลบทบาทในเทอมนี้ — เลือกเทอมอื่น หรือใช้ทะเบียนบุคลากร/Excel
            </div>
          ) : (
            <div className="max-h-[38vh] overflow-y-auto">
              <table className="w-full border-collapse text-base">
                <thead className="sticky top-0 bg-slate-50 text-left text-sm text-slate-500">
                  <tr>
                    <th className="w-8 border-b border-r p-2"></th>
                    <th className="border-b border-r p-2">ครู</th>
                    <th className="border-b border-r p-2">ประจำชั้น</th>
                    <th className="border-b border-r p-2">วิชาที่สอน</th>
                    <th className="border-b p-2">คาบ/สัปดาห์</th>
                  </tr>
                </thead>
                <tbody>
                  {assignments.map((a) => (
                    <tr
                      key={a.teacher_id}
                      className={cn(
                        "cursor-pointer border-b last:border-0 hover:bg-violet-50/50",
                        selectedTeachers.has(a.teacher_id) && "bg-violet-50"
                      )}
                      onClick={() => toggleTeacher(a.teacher_id)}
                    >
                      <td className="p-2 text-center">
                        <input type="checkbox" checked={selectedTeachers.has(a.teacher_id)} readOnly />
                      </td>
                      <td className="p-2 font-medium text-slate-800">
                        {a.teacher_name}
                        <div className="text-xs text-slate-400">{a.department ?? a.teacher_code ?? ""}</div>
                      </td>
                      <td className="p-2">
                        {(a.homeroom_assignments ?? []).map((h, i) => (
                          <span
                            key={i}
                            className={cn(
                              "mr-1 rounded px-1.5 py-0.5 text-xs",
                              h.is_primary ? "bg-sky-100 text-sky-700" : "bg-slate-100 text-slate-600"
                            )}
                          >
                            {h.classroom_name ?? "?"}
                          </span>
                        ))}
                      </td>
                      <td className="max-w-[240px] p-2 text-sm text-slate-600">
                        {(a.subject_assignments ?? [])
                          .map((s) => `${s.subject_name ?? "?"}${s.classroom_name ? ` ${s.classroom_name}` : ""}`)
                          .slice(0, 4)
                          .join(", ")}
                        {(a.subject_assignments?.length ?? 0) > 4 && " …"}
                      </td>
                      <td className="p-2 text-center font-medium text-slate-700">
                        {a.total_periods_assigned}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      ) : (
        /* ── excel upload + P1 summary ── */
        <div className="space-y-3">
          <div className="rounded-xl border border-violet-200 bg-violet-50/50 p-4">
            <div className="mb-1 text-base font-semibold text-slate-800">อัปโหลด Excel</div>
            <p className="mb-3 text-sm text-slate-500">
              {scheduleId
                ? "รองรับไฟล์โรงเรียน: Course_Mapping + Fixed_Slots + ห้องเรียน/ห้องพิเศษ + Teacher_Constraints — ครู/ห้องที่ขาดสร้างให้อัตโนมัติ (ใช้คอลัมน์ รหัสครู หรือออกรหัส T### ให้เอง) (.xlsx/.xls/.csv)"
                : "รูปแบบ: หนึ่งแถว = วิชา+ครู+ห้อง+คาบ/สัปดาห์ (รองรับ .xlsx/.xls/.csv)"}
            </p>
            <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-md bg-violet-600 px-3 py-1.5 text-base text-white hover:bg-violet-700">
              {importing ? <Loader2 className="h-4 w-4 animate-spin" /> : <FileSpreadsheet className="h-4 w-4" />}
              {importing ? "กำลังนำเข้า..." : "เลือกไฟล์ Excel"}
              <input
                type="file"
                accept=".xlsx,.xls,.csv"
                className="hidden"
                disabled={importing}
                onChange={(e) => handleImport(e.target.files?.[0])}
              />
            </label>
            {blockCount > 0 && (
              <span className="ml-2 text-sm text-slate-500">ปัจจุบันมี {blockCount} บล็อกในระบบ</span>
            )}
          </div>

          {/* P1 — zero silent drops: full import accounting */}
          {lastImport && (
            <div className="overflow-hidden rounded-xl border bg-white">
              <div className="flex items-center gap-2 border-b bg-slate-50 px-3 py-2 text-base font-semibold text-slate-700">
                {(lastImport.errors?.length ?? 0) === 0 ? (
                  <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                ) : (
                  <XCircle className="h-4 w-4 text-red-500" />
                )}
                สรุปผลการนำเข้า — ทุกแถวถูกนับครบ
              </div>
              <div className="grid grid-cols-2 gap-px bg-slate-100 text-center sm:grid-cols-6">
                {[
                  ["แถวทั้งหมด", lastImport.total_rows],
                  ["นำเข้าสำเร็จ", lastImport.imported ?? lastImport.parsed],
                  ["รวมแถวซ้ำ", lastImport.merged],
                  ["สร้างใหม่", (lastImport.upserted_teachers ?? 0) + (lastImport.upserted_classrooms ?? 0) + (lastImport.upserted_rooms ?? 0)],
                  ["ข้าม", lastImport.skipped],
                  ["ข้อผิดพลาด", lastImport.errors?.length ?? 0],
                ].map(([label, v]) => (
                  <div key={label as string} className="bg-white p-2">
                    <div className="text-xl font-bold text-slate-800">{v ?? 0}</div>
                    <div className="text-xs text-slate-500">{label}</div>
                  </div>
                ))}
              </div>
              {/* per-sheet breakdown (multi-sheet workbook) */}
              {(lastImport.sheets?.length ?? 0) > 1 && (
                <div className="border-t">
                  {lastImport.sheets!.map((s) => (
                    <div
                      key={s.sheet}
                      className="flex flex-wrap items-center gap-x-3 gap-y-0.5 border-b px-3 py-1.5 text-sm last:border-0"
                    >
                      <span className="font-medium text-slate-700">{s.sheet}</span>
                      <span className="text-slate-500">
                        {s.total_rows} แถว → สำเร็จ {s.imported}
                        {s.merged ? ` · รวมซ้ำ ${s.merged}` : ""}
                        {s.upserted ? ` · สร้างใหม่ ${s.upserted}` : ""}
                        {s.skipped ? ` · ข้าม ${s.skipped}` : ""}
                      </span>
                      {s.errors.length > 0 && (
                        <span className="text-red-600">ผิดพลาด {s.errors.length}</span>
                      )}
                    </div>
                  ))}
                </div>
              )}
              {(lastImport.errors?.length ?? 0) > 0 && (
                <div className="max-h-48 overflow-y-auto border-t">
                  {lastImport.errors.map((err, i) => (
                    <div key={i} className="border-b px-3 py-1.5 text-sm text-red-600 last:border-0">
                      {err}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* next step CTA */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border bg-white p-3">
        <p className="text-base text-slate-500">
          ข้อมูลพร้อมแล้ว? ไปสร้างบล็อกวิชา (ขั้นตอน 4) หรือเพิ่มห้อง/คาบพิเศษก่อน
        </p>
        <div className="flex gap-2">
          <button
            onClick={() => onNavigate("rooms")}
            className="rounded-md border px-3 py-1.5 text-base text-slate-600 hover:bg-slate-50"
          >
            เพิ่มห้องก่อน
          </button>
          <button
            onClick={() => onNavigate("blocks")}
            className="flex items-center gap-1.5 rounded-md bg-violet-600 px-3 py-1.5 text-base text-white hover:bg-violet-700"
          >
            ถัดไป <ArrowRight className="h-4 w-4" /> สร้างบล็อก
          </button>
        </div>
      </div>
    </div>
  );
}

function SummaryCard({ icon, label, value }: { icon: React.ReactNode; label: string; value: number }) {
  return (
    <div className="rounded-xl border bg-white p-3 text-center">
      <div className="mb-1 flex justify-center">{icon}</div>
      <div className="text-3xl font-bold text-slate-800">{value}</div>
      <div className="text-sm text-slate-500">{label}</div>
    </div>
  );
}
