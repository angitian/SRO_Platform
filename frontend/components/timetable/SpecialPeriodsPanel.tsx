"use client";

// SpecialPeriodsPanel — ขั้นตอน [3] คาบพิเศษ: โฮมรูม / ลูกเสือ-เนตรนารี / รด. /
// ประชุม / กิจกรรมช่วงชั้น — บล็อกที่ตรึงวัน-คาบตายตัว (fixed slot) solver เคารพเสมอ.
// สร้างผ่าน createTimetableBlock ด้วย fixed_day/fixed_period/is_homeroom/grade_group.

import { useCallback, useEffect, useMemo, useState } from "react";
import { CalendarClock, FileSpreadsheet, Loader2, Plus, Trash2 } from "lucide-react";
import { cn } from "@/lib/utils";
import { kruApi } from "@/lib/kru-api";
import type { LessonBlock, Room, ScheduleImportResult } from "@/types/timetable";
import { GRADE_GROUP_LABELS } from "@/types/timetable";

interface SpecialPeriodsPanelProps {
  year: string;
  semester: string;
  onNotice: (msg: string) => void;
  onError: (msg: string) => void;
  scheduleId?: string | null;
  periodsPerDay?: number;
}

const ACTIVITY_PRESETS = [
  "โฮมรูม",
  "ลูกเสือ-เนตรนารี",
  "รด.",
  "ประชุมชั้น",
  "กิจกรรมพัฒนาผู้เรียน",
  "ดนตรี/ศิลปะ (ชมรม)",
  "กีฬาสี",
];

const DAYS = ["จันทร์", "อังคาร", "พุธ", "พฤหัส", "ศุกร์"];

export function SpecialPeriodsPanel({ year, semester, onNotice, onError, scheduleId, periodsPerDay = 8 }: SpecialPeriodsPanelProps) {
  const [blocks, setBlocks] = useState<LessonBlock[]>([]);
  const [rooms, setRooms] = useState<Room[]>([]);
  const [teachers, setTeachers] = useState<{ id: string; name: string }[]>([]);
  const [classrooms, setClassrooms] = useState<{ id: string; name: string }[]>([]);
  const [loading, setLoading] = useState(true);
  const [creating, setCreating] = useState(false);
  const [showForm, setShowForm] = useState(false);
  const [importing, setImporting] = useState(false);
  const [lastImport, setLastImport] = useState<ScheduleImportResult | null>(null);

  // form
  const [activity, setActivity] = useState("โฮมรูม");
  const [customActivity, setCustomActivity] = useState("");
  const [day, setDay] = useState("1");
  const [pickedPeriods, setPickedPeriods] = useState<number[]>([1]);
  const [gradeGroup, setGradeGroup] = useState("");
  const [teacherId, setTeacherId] = useState("");
  const [classTeacherIds, setClassTeacherIds] = useState<string[]>([]);
  const [classroomId, setClassroomId] = useState("");
  const [isDouble, setIsDouble] = useState(false);
  const [isHomeroom, setIsHomeroom] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [bRes, tRes, cRes, rRes] = await Promise.all([
        kruApi.getTimetableBlocks(undefined, scheduleId ?? undefined),
        kruApi.getStaffTeachers({}),
        kruApi.getClassrooms(),
        kruApi.getTimetableRooms(),
      ]);
      setBlocks(bRes.data ?? []);
      setRooms(rRes.data ?? []);
      const tList: any[] = tRes?.data?.items ?? tRes?.data ?? [];
      setTeachers(tList.map((t) => ({ id: t.id, name: t.full_name || t.name || t.id })));
      const cList: any[] = cRes?.data?.items ?? cRes?.data ?? [];
      setClassrooms(cList.map((c) => ({ id: c.id, name: c.name })));
    } catch (e: any) {
      onError(e?.response?.data?.detail ?? e?.message ?? "โหลดข้อมูลไม่สำเร็จ");
    } finally {
      setLoading(false);
    }
  }, [onError, scheduleId]);

  useEffect(() => {
    load();
  }, [load]);

  const specialBlocks = useMemo(
    () =>
      blocks.filter(
        (b) =>
          b.is_homeroom ||
          (b.fixed_day != null && b.fixed_period != null) ||
          (b.fixed_slots?.length ?? 0) > 0
      ),
    [blocks]
  );

  const activityValue = customActivity.trim() || activity;

  const togglePeriod = (p: number) =>
    setPickedPeriods((prev) =>
      prev.includes(p) ? (prev.length > 1 ? prev.filter((x) => x !== p) : prev) : [...prev, p].sort((a, b) => a - b)
    );

  const createSpecial = async () => {
    if (!activityValue || !teacherId || !classroomId) {
      onError("กรอกให้ครบ: ชื่อกิจกรรม, ครู, ห้องเรียน");
      return;
    }
    setCreating(true);
    try {
      const d = Number(day);
      const sorted = [...pickedPeriods].sort((a, b) => a - b);
      await kruApi.createTimetableBlock({
        teacher_id: teacherId,
        class_teachers: classTeacherIds.length ? classTeacherIds : undefined,
        classroom_id: classroomId,
        subject_area: activityValue,
        periods_per_week: sorted.length,
        is_double_period: isDouble,
        // single slot → legacy fields; multi-slot → fixed_slots (P2 sync)
        fixed_day: sorted.length === 1 ? d : undefined,
        fixed_period: sorted.length === 1 ? sorted[0] : undefined,
        fixed_slots: sorted.length > 1 ? sorted.map((p) => ({ day: d, period: p })) : undefined,
        is_homeroom: isHomeroom,
        grade_group: gradeGroup || undefined,
        ...(scheduleId ? { schedule_id: scheduleId } : {}),
      });
      onNotice(
        `เพิ่มคาบพิเศษ '${activityValue}' ตรึง ${DAYS[d - 1]} คาบ ${sorted.join(",")} แล้ว — solver จะไม่ย้ายคาบนี้`
      );
      setShowForm(false);
      setCustomActivity("");
      setClassTeacherIds([]);
      setTeacherId("");
      setClassroomId("");
      setPickedPeriods([1]);
      await load();
    } catch (e: any) {
      onError(e?.response?.data?.detail ?? e?.message ?? "สร้างคาบพิเศษไม่สำเร็จ");
    } finally {
      setCreating(false);
    }
  };

  // ไฟล์คาบพิเศษ (คาบ.xlsx / Fixed_Slots) — ชื่อกิจกรรม+ช่วงชั้น+วัน+คาบ+ครูผู้สอน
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
        onNotice(`นำเข้าคาบพิเศษสำเร็จ ${data.parsed} แถว${data.merged ? ` · รวมซ้ำ ${data.merged}` : ""}`);
      }
      await load();
    } catch (e: any) {
      onError(e?.response?.data?.detail ?? e?.message ?? "นำเข้าไฟล์คาบพิเศษไม่สำเร็จ");
    } finally {
      setImporting(false);
    }
  };

  const deleteSpecial = async (b: LessonBlock) => {
    if (!window.confirm(`ลบคาบพิเศษ '${b.subject_area}'? (จะกลับเป็นตารางปกติ — solver จัดใหม่ได้)`)) return;
    try {
      await kruApi.deleteTimetableBlock(b.id);
      onNotice(`ลบคาบพิเศษ '${b.subject_area}' แล้ว`);
      await load();
    } catch (e: any) {
      onError(e?.response?.data?.detail ?? e?.message ?? "ลบไม่สำเร็จ");
    }
  };

  const toggleClassTeacher = (id: string) =>
    setClassTeacherIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));

  const teacherName = (id: string) => teachers.find((t) => t.id === id)?.name ?? id;
  const classroomName = (id: string) => classrooms.find((c) => c.id === id)?.name ?? id;

  return (
    <div className="w-full space-y-4 p-2">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="flex items-center gap-2 text-xl font-bold text-slate-800">
            <CalendarClock className="h-5 w-5 text-violet-600" /> ขั้นตอน 3 — คาบพิเศษ
          </h2>
          <p className="text-base text-slate-500">
            กิจกรรมที่ตรึงวัน-คาบตายตัว: โฮมรูม/ลูกเสือ/รด./ประชุม — solver จะไม่ย้ายคาบเหล่านี้
          </p>
        </div>
        <div className="flex gap-2">
          <label className="flex cursor-pointer items-center gap-1.5 rounded-md border border-violet-300 px-3 py-1.5 text-base text-violet-700 hover:bg-violet-50">
            {importing ? <Loader2 className="h-4 w-4 animate-spin" /> : <FileSpreadsheet className="h-4 w-4" />}
            {importing ? "กำลังนำเข้า..." : "อัปโหลด Excel (คาบพิเศษ)"}
            <input
              type="file"
              accept=".xlsx,.xls,.csv"
              className="hidden"
              disabled={importing}
              onChange={(e) => handleImport(e.target.files?.[0])}
            />
          </label>
          <button
            onClick={() => setShowForm((s) => !s)}
            className="flex items-center gap-1.5 rounded-md bg-violet-600 px-3 py-1.5 text-base text-white hover:bg-violet-700"
          >
            <Plus className="h-4 w-4" /> เพิ่มคาบพิเศษ
          </button>
        </div>
      </div>

      {showForm && (
        <div className="space-y-3 rounded-xl border border-violet-200 bg-violet-50/60 p-4">
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-sm font-medium text-slate-600">กิจกรรม *</label>
              <select
                value={activity}
                onChange={(e) => setActivity(e.target.value)}
                className="w-full rounded border bg-white px-2 py-1.5 text-base"
              >
                {ACTIVITY_PRESETS.map((a) => (
                  <option key={a} value={a}>{a}</option>
                ))}
              </select>
              <input
                value={customActivity}
                onChange={(e) => setCustomActivity(e.target.value)}
                placeholder="หรือพิมพ์กิจกรรมเอง"
                className="mt-1 w-full rounded border bg-white px-2 py-1.5 text-base"
              />
            </div>
            <div>
              <label className="mb-1 block text-sm font-medium text-slate-600">ครูผู้รับผิดชอบ *</label>
              <select
                value={teacherId}
                onChange={(e) => setTeacherId(e.target.value)}
                className="w-full rounded border bg-white px-2 py-1.5 text-base"
              >
                <option value="">— เลือกครู —</option>
                {teachers.map((t) => (
                  <option key={t.id} value={t.id}>{t.name}</option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid gap-3 sm:grid-cols-3">
            <div>
              <label className="mb-1 block text-sm font-medium text-slate-600">ตรึงวัน *</label>
              <select value={day} onChange={(e) => setDay(e.target.value)} className="w-full rounded border bg-white px-2 py-1.5 text-base">
                {DAYS.map((d, i) => (
                  <option key={d} value={i + 1}>{d}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-sm font-medium text-slate-600">
                ตรึงคาบ * <span className="text-slate-400">(เลือกได้หลายคาบ — เช่น คาบ 6,7)</span>
              </label>
              <div className="flex flex-wrap gap-1 rounded border bg-white p-1.5">
                {Array.from({ length: periodsPerDay }, (_, i) => i + 1).map((p) => (
                  <button
                    key={p}
                    type="button"
                    onClick={() => togglePeriod(p)}
                    className={cn(
                      "rounded px-2 py-0.5 text-sm",
                      pickedPeriods.includes(p)
                        ? "bg-violet-600 text-white"
                        : "bg-slate-100 text-slate-600 hover:bg-slate-200"
                    )}
                  >
                    คาบ {p}
                  </button>
                ))}
              </div>
            </div>
            <div>
              <label className="mb-1 block text-sm font-medium text-slate-600">ช่วงชั้น (กิจกรรมพร้อมกัน)</label>
              <select value={gradeGroup} onChange={(e) => setGradeGroup(e.target.value)} className="w-full rounded border bg-white px-2 py-1.5 text-base">
                <option value="">— ไม่ระบุ —</option>
                {Object.entries(GRADE_GROUP_LABELS).map(([v, l]) => (
                  <option key={v} value={v}>{l}</option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-sm font-medium text-slate-600">ห้องเรียน *</label>
              <select
                value={classroomId}
                onChange={(e) => setClassroomId(e.target.value)}
                className="w-full rounded border bg-white px-2 py-1.5 text-base"
              >
                <option value="">— เลือกห้อง —</option>
                {classrooms.map((c) => (
                  <option key={c.id} value={c.id}>{c.name}</option>
                ))}
              </select>
            </div>
            <div className="space-y-1.5 rounded border bg-white p-2">
              <label className="flex items-center gap-2 text-sm text-slate-700">
                <input type="checkbox" checked={isHomeroom} onChange={(e) => setIsHomeroom(e.target.checked)} />
                เป็นโฮมรูม (ครูประจำชั้น)
              </label>
              <label className="flex items-center gap-2 text-sm text-slate-700">
                <input type="checkbox" checked={isDouble} onChange={(e) => setIsDouble(e.target.checked)} />
                คาบคู่ (×2 ติดกัน)
              </label>
            </div>
          </div>

          {/* N-teacher activity (class_teachers) */}
          <div>
            <label className="mb-1 block text-sm font-medium text-slate-600">
              ครูร่วมดูแลเพิ่ม (กิจกรรมช่วงชั้น — solver ล็อกให้ว่างพร้อมกัน)
            </label>
            <div className="flex max-h-20 flex-wrap gap-1.5 overflow-y-auto rounded border bg-white p-2">
              {teachers.filter((t) => t.id !== teacherId).map((t) => (
                <button
                  key={t.id}
                  onClick={() => toggleClassTeacher(t.id)}
                  className={cn(
                    "rounded-full border px-2 py-0.5 text-sm",
                    classTeacherIds.includes(t.id)
                      ? "border-violet-400 bg-violet-100 text-violet-700"
                      : "border-slate-200 text-slate-600 hover:bg-slate-50"
                  )}
                >
                  {t.name}
                </button>
              ))}
            </div>
          </div>

          <div className="flex gap-2">
            <button
              onClick={createSpecial}
              disabled={creating}
              className="flex items-center gap-1 rounded-md bg-violet-600 px-3 py-1.5 text-base text-white hover:bg-violet-700 disabled:opacity-50"
            >
              {creating ? <Loader2 className="h-4 w-4 animate-spin" /> : <Plus className="h-4 w-4" />}
              เพิ่มคาบพิเศษ
            </button>
            <button onClick={() => setShowForm(false)} className="rounded-md px-3 py-1.5 text-base text-slate-500">
              ยกเลิก
            </button>
          </div>
        </div>
      )}

      {/* สรุปผลการนำเข้าไฟล์คาบพิเศษ — ทุกแถวถูกนับครบ (P1) */}
      {lastImport && (
        <div className="overflow-hidden rounded-xl border bg-white">
          <div className="flex items-center justify-between border-b bg-slate-50 px-3 py-2 text-base font-semibold text-slate-700">
            <span>สรุปผลการนำเข้า — {lastImport.total_rows} แถว</span>
            <button onClick={() => setLastImport(null)} className="text-sm text-slate-400 hover:text-slate-600">✕</button>
          </div>
          <div className="grid grid-cols-2 gap-px bg-slate-100 text-center sm:grid-cols-5">
            {[
              ["แถวทั้งหมด", lastImport.total_rows],
              ["นำเข้าสำเร็จ", lastImport.imported ?? lastImport.parsed],
              ["รวมแถวซ้ำ", lastImport.merged],
              ["ข้าม", lastImport.skipped],
              ["ข้อผิดพลาด", lastImport.errors?.length ?? 0],
            ].map(([label, v]) => (
              <div key={label as string} className="bg-white p-2">
                <div className="text-xl font-bold text-slate-800">{v ?? 0}</div>
                <div className="text-xs text-slate-500">{label}</div>
              </div>
            ))}
          </div>
          {(lastImport.errors?.length ?? 0) > 0 && (
            <div className="max-h-40 overflow-y-auto border-t">
              {lastImport.errors.map((err, i) => (
                <div key={i} className="border-b px-3 py-1.5 text-sm text-red-600 last:border-0">{err}</div>
              ))}
            </div>
          )}
        </div>
      )}

      {loading ? (
        <div className="py-10 text-center text-base text-muted-foreground">กำลังโหลด...</div>
      ) : specialBlocks.length === 0 ? (
        <div className="rounded-xl border border-dashed p-8 text-center text-base text-slate-400">
          ยังไม่มีคาบพิเศษ — กด "เพิ่มคาบพิเศษ" เพื่อตรึงโฮมรูม/ลูกเสือ/รด. ไว้ในตาราง
        </div>
      ) : (
        <div className="overflow-hidden rounded-xl border bg-white">
          <div className="border-b bg-slate-50 px-3 py-2 text-base font-semibold text-slate-700">
            คาบพิเศษที่ตรึงไว้ ({specialBlocks.length})
          </div>
          <table className="w-full border-collapse text-base">
            <tbody>
              {specialBlocks.map((b) => (
                <tr key={b.id} className="border-b last:border-0 hover:bg-slate-50/60">
                  <td className="p-2.5">
                    <div className="font-medium text-slate-800">{b.subject_area}</div>
                    <div className="text-sm text-slate-500">
                      {classroomName(b.classroom_id)} · {teacherName(b.teacher_id)}
                      {b.class_teachers?.length ? ` +${b.class_teachers.length} ครู` : ""}
                    </div>
                  </td>
                  <td className="p-2.5 text-center">
                    <span className="rounded bg-violet-100 px-2 py-0.5 text-sm font-medium text-violet-700">
                      {b.fixed_slots?.length
                        ? `${DAYS[(b.fixed_slots[0]?.day ?? 1) - 1] ?? "—"} คาบ ${b.fixed_slots
                            .map((s) => s.period)
                            .sort((a, b2) => a - b2)
                            .join(",")}`
                        : b.fixed_day && b.fixed_period
                        ? `${DAYS[b.fixed_day - 1]} คาบ ${b.fixed_period}${b.is_double_period ? "-" + (b.fixed_period + 1) : ""}`
                        : "ตรึง"}
                    </span>
                  </td>
                  <td className="p-2.5 text-center text-sm text-slate-500">
                    {b.grade_group ? GRADE_GROUP_LABELS[b.grade_group] ?? b.grade_group : "—"}
                  </td>
                  <td className="p-2.5 text-right">
                    <button
                      onClick={() => deleteSpecial(b)}
                      className="inline-flex items-center gap-1 rounded border border-red-200 px-2 py-1 text-sm text-red-600 hover:bg-red-50"
                    >
                      <Trash2 className="h-3.5 w-3.5" /> ลบ
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}