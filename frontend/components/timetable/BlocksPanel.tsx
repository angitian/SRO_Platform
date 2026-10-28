"use client";

// BlocksPanel — สร้าง/จัดการ lesson blocks ของ Timetable Studio.
// ฟอร์มครบตาม SRO_Timetable logic.md: ครู/ครูคู่/ครูกลุ่ม, ห้องเรียน, วิชา,
// คาบ/สัปดาห์, คาบคู่, ตรึงวัน-คาบ (fixed slot), โฮมรูม, ช่วงชั้น (grade_group),
// ห้องพิเศษ, กลางแจ้ง (PE heat rule), วิชาหนัก (cognitive load).

import { useCallback, useEffect, useMemo, useState } from "react";
import { GraduationCap, Loader2, Plus, Trash2, Users } from "lucide-react";
import { cn } from "@/lib/utils";
import { kruApi } from "@/lib/kru-api";
import type { LessonBlock, Room } from "@/types/timetable";
import { GRADE_GROUP_LABELS } from "@/types/timetable";

interface TeacherOption {
  id: string;
  name: string;
  code?: string | null;
}

interface ClassroomOption {
  id: string;
  name: string;
}

interface BlocksPanelProps {
  year: string;
  semester: string;
  onNotice: (msg: string) => void;
  onError: (msg: string) => void;
  scheduleId?: string | null;
  periodsPerDay?: number;
  peHotPeriods?: number[];
  /** Step-1 teacher pool — empty/absent = all teachers */
  teacherFilter?: Set<string>;
}

const SUBJECT_PRESETS = [
  "คณิตศาสตร์", "วิทยาศาสตร์", "ภาษาไทย", "ภาษาอังกฤษ", "สังคมศึกษา",
  "ประวัติศาสตร์", "พลศึกษา", "ศิลปะ", "ดนตรี", "เทคโนโลยี", "สุขศึกษา",
  "ลูกเสือ", "โฮมรูม", "กิจกรรมพัฒนาผู้เรียน", "วิชาเลือก",
];

const GRADE_GROUPS = Object.entries(GRADE_GROUP_LABELS).map(([v, l]) => ({ value: v, label: l }));

export function BlocksPanel({ onNotice, onError, scheduleId, periodsPerDay = 8, peHotPeriods = [4, 5, 6], teacherFilter, year, semester }: BlocksPanelProps) {
  const [blocks, setBlocks] = useState<LessonBlock[]>([]);
  const [rooms, setRooms] = useState<Room[]>([]);
  const [teachers, setTeachers] = useState<TeacherOption[]>([]);
  const [classrooms, setClassrooms] = useState<ClassroomOption[]>([]);
  const [loading, setLoading] = useState(true);
  const [creating, setCreating] = useState(false);
  const [showForm, setShowForm] = useState(false);

  // form state
  const [teacherId, setTeacherId] = useState("");
  const [secondaryTeacherId, setSecondaryTeacherId] = useState("");
  const [classTeacherIds, setClassTeacherIds] = useState<string[]>([]);
  const [classroomId, setClassroomId] = useState("");
  const [subject, setSubject] = useState("");
  const [customSubject, setCustomSubject] = useState("");
  const [periodsPerWeek, setPeriodsPerWeek] = useState("2");
  const [isDoublePeriod, setIsDoublePeriod] = useState(false);
  const [fixedDay, setFixedDay] = useState("");
  const [fixedPeriod, setFixedPeriod] = useState("");
  const [isHomeroom, setIsHomeroom] = useState(false);
  const [gradeGroup, setGradeGroup] = useState("");
  const [roomId, setRoomId] = useState("");
  const [isOutdoorPe, setIsOutdoorPe] = useState(false);
  const [isHeavySubject, setIsHeavySubject] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [bRes, rRes, tRes, cRes] = await Promise.all([
        kruApi.getTimetableBlocks(undefined, scheduleId ?? undefined),
        kruApi.getTimetableRooms(),
        kruApi.getStaffTeachers({}),
        kruApi.getClassrooms(),
      ]);
      setBlocks(bRes.data ?? []);
      setRooms(rRes.data ?? []);
      const tList: any[] = tRes?.data?.items ?? tRes?.data ?? [];
      setTeachers(
        tList
          .map((t) => ({ id: t.id, name: t.full_name || t.name || t.id, code: t.teacher_code }))
          .sort((a, b) => a.name.localeCompare(b.name, "th"))
      );
      const cList: any[] = cRes?.data?.items ?? cRes?.data ?? [];
      setClassrooms(cList.map((c) => ({ id: c.id, name: c.name })));
    } catch (e: any) {
      onError(e?.response?.data?.detail ?? e?.message ?? "โหลดข้อมูลบล็อกไม่สำเร็จ");
    } finally {
      setLoading(false);
    }
  }, [onError, scheduleId]);

  useEffect(() => {
    load();
  }, [load]);

  const subjectValue = customSubject.trim() || subject;

  const createBlock = async () => {
    if (!teacherId || !classroomId || !subjectValue) {
      onError("กรอกข้อมูลให้ครบ: ครูผู้สอน, ห้องเรียน, วิชา");
      return;
    }
    if (Number(periodsPerWeek) < 1 || Number(periodsPerWeek) > 40) {
      onError("คาบ/สัปดาห์ ต้องอยู่ระหว่าง 1–40");
      return;
    }
    setCreating(true);
    try {
      await kruApi.createTimetableBlock({
        teacher_id: teacherId,
        secondary_teacher_id: secondaryTeacherId || undefined,
        class_teachers: classTeacherIds.length ? classTeacherIds : undefined,
        classroom_id: classroomId,
        subject_area: subjectValue,
        periods_per_week: Number(periodsPerWeek),
        is_double_period: isDoublePeriod,
        fixed_day: fixedDay ? Number(fixedDay) : undefined,
        fixed_period: fixedPeriod ? Number(fixedPeriod) : undefined,
        is_homeroom: isHomeroom,
        grade_group: gradeGroup || undefined,
        room_id: roomId || undefined,
        is_outdoor_pe: isOutdoorPe,
        is_heavy_subject: isHeavySubject,
        ...(scheduleId ? { schedule_id: scheduleId } : {}),
      });
      onNotice(`สร้างบล็อก '${subjectValue}' (${periodsPerWeek} คาบ/สัปดาห์) แล้ว`);
      // reset form
      setTeacherId("");
      setSecondaryTeacherId("");
      setClassTeacherIds([]);
      setClassroomId("");
      setSubject("");
      setCustomSubject("");
      setPeriodsPerWeek("2");
      setIsDoublePeriod(false);
      setFixedDay("");
      setFixedPeriod("");
      setIsHomeroom(false);
      setGradeGroup("");
      setRoomId("");
      setIsOutdoorPe(false);
      setIsHeavySubject(false);
      setShowForm(false);
      await load();
    } catch (e: any) {
      onError(e?.response?.data?.detail ?? e?.message ?? "สร้างบล็อกไม่สำเร็จ");
    } finally {
      setCreating(false);
    }
  };

  const deleteBlock = async (b: LessonBlock) => {
    if (!window.confirm(`ลบบล็อก '${b.subject_area}'? (ถ้าถูกวางในตารางที่เผยแพร่แล้ว จะหายจากตาราง)`)) return;
    try {
      await kruApi.deleteTimetableBlock(b.id);
      onNotice(`ลบบล็อก '${b.subject_area}' แล้ว`);
      await load();
    } catch (e: any) {
      onError(e?.response?.data?.detail ?? e?.message ?? "ลบบล็อกไม่สำเร็จ");
    }
  };

  const clearAll = async () => {
    if (!window.confirm("ล้างบล็อกตารางสอนทั้งหมดของปี/เทอมนี้? (ลบแล้วต้องนำเข้าหรือสร้างใหม่)")) return;
    try {
      const res = await kruApi.clearTimetableBlocks({ academic_year: year, semester });
      onNotice(`เคลียร์ข้อมูลแล้ว ${res.data?.removed ?? 0} รายการ`);
      await load();
    } catch (e: any) {
      onError(e?.response?.data?.detail ?? e?.message ?? "เคลียร์ข้อมูลไม่สำเร็จ");
    }
  };

  const teacherLabel = (t: TeacherOption) => (t.code ? `${t.code} · ${t.name}` : t.name);
  const teacherName = (id: string) => {
    const t = teachers.find((x) => x.id === id);
    return t ? teacherLabel(t) : id;
  };
  const classroomName = (id: string) => classrooms.find((c) => c.id === id)?.name ?? id;
  const roomName = (id?: string | null) => rooms.find((r) => r.id === id)?.name ?? id ?? "—";

  const toggleClassTeacher = (id: string) =>
    setClassTeacherIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));

  const visibleBlocks = useMemo(() => {
    if (!teacherFilter?.size) return blocks;
    return blocks.filter((b) =>
      [b.teacher_id, b.secondary_teacher_id, ...(b.class_teachers ?? [])]
        .filter(Boolean)
        .some((id) => teacherFilter.has(id as string))
    );
  }, [blocks, teacherFilter]);

  const groupedBlocks = useMemo(() => {
    const byClass = new Map<string, LessonBlock[]>();
    for (const b of visibleBlocks) {
      const list = byClass.get(b.classroom_id) ?? [];
      list.push(b);
      byClass.set(b.classroom_id, list);
    }
    return Array.from(byClass.entries()).sort((a, b) =>
      (classroomName(a[0]) || "").localeCompare(classroomName(b[0]) || "", "th")
    );
  }, [blocks, classrooms]);

  return (
    <div className="w-full space-y-4 p-2">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="flex items-center gap-2 text-xl font-bold text-slate-800">
            <GraduationCap className="h-5 w-5 text-violet-600" /> สร้าง & จัดการบล็อกตารางสอน
          </h2>
          <p className="text-base text-slate-500">
            หนึ่งบล็อก = วิชา+ครู+ห้อง ต่อสัปดาห์ (เช่น "คณิตศาสตร์ ม.1/1 4 คาบ/สัปดาห์") — ยังมี "นำเข้า Excel" ในโหมดตารางหลัก
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={clearAll}
            className="flex items-center gap-1.5 rounded-md border border-red-200 px-3 py-1.5 text-base text-red-600 hover:bg-red-50"
          >
            <Trash2 className="h-4 w-4" /> เคลียร์ข้อมูล
          </button>
          <button
            onClick={() => setShowForm((s) => !s)}
            className="flex items-center gap-1.5 rounded-md bg-violet-600 px-3 py-1.5 text-base text-white hover:bg-violet-700"
          >
            <Plus className="h-4 w-4" /> สร้างบล็อก
          </button>
        </div>
      </div>

      {showForm && (
        <div className="space-y-4 rounded-xl border border-violet-200 bg-violet-50/60 p-4">
          {/* teacher(s) */}
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-sm font-medium text-slate-600">ครูผู้สอน *</label>
              <select
                value={teacherId}
                onChange={(e) => setTeacherId(e.target.value)}
                className="w-full rounded border bg-white px-2 py-1.5 text-base"
              >
                <option value="">— เลือกครู —</option>
                {teachers.map((t) => (
                  <option key={t.id} value={t.id}>{teacherLabel(t)}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-sm font-medium text-slate-600">ครูคู่ (co-teaching — ไม่บังคับ)</label>
              <select
                value={secondaryTeacherId}
                onChange={(e) => setSecondaryTeacherId(e.target.value)}
                className="w-full rounded border bg-white px-2 py-1.5 text-base"
              >
                <option value="">— ไม่มี —</option>
                {teachers.filter((t) => t.id !== teacherId).map((t) => (
                  <option key={t.id} value={t.id}>{teacherLabel(t)}</option>
                ))}
              </select>
            </div>
          </div>

          {/* N-teacher activity (class_teachers) */}
          <div>
            <label className="mb-1 block text-sm font-medium text-slate-600">
              <Users className="mr-1 inline h-3 w-3" />
              ครูกลุ่มเพิ่มเติม (กิจกรรมช่วงชั้น เช่น ลูกเสือ/ชุมนุม — solver ล็อกให้ว่างพร้อมกัน)
            </label>
            <div className="flex max-h-24 flex-wrap gap-1.5 overflow-y-auto rounded border bg-white p-2">
              {teachers.filter((t) => t.id !== teacherId && t.id !== secondaryTeacherId).map((t) => (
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
                  {teacherLabel(t)}
                </button>
              ))}
              {teachers.length === 0 && <span className="text-sm text-slate-400">ยังไม่มีครูในระบบ</span>}
            </div>
          </div>

          {/* classroom + subject */}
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
            <div>
              <label className="mb-1 block text-sm font-medium text-slate-600">วิชา *</label>
              <div className="flex flex-wrap gap-1">
                <select
                  value={subject}
                  onChange={(e) => setSubject(e.target.value)}
                  className="min-w-0 flex-1 rounded border bg-white px-2 py-1.5 text-base"
                >
                  <option value="">— เลือก/พิมพ์ —</option>
                  {SUBJECT_PRESETS.map((s) => (
                    <option key={s} value={s}>{s}</option>
                  ))}
                </select>
              </div>
              <input
                value={customSubject}
                onChange={(e) => setCustomSubject(e.target.value)}
                placeholder="หรือพิมพ์วิชาเอง (ทับรายการด้านบน)"
                className="mt-1 w-full rounded border bg-white px-2 py-1.5 text-base"
              />
            </div>
          </div>

          {/* periods + flags */}
          <div className="grid gap-3 sm:grid-cols-3">
            <div>
              <label className="mb-1 block text-sm font-medium text-slate-600">คาบ/สัปดาห์ *</label>
              <input
                value={periodsPerWeek}
                onChange={(e) => setPeriodsPerWeek(e.target.value)}
                type="number"
                min={1}
                max={40}
                className="w-full rounded border bg-white px-2 py-1.5 text-base"
              />
            </div>
            <div>
              <label className="mb-1 block text-sm font-medium text-slate-600">ตรึงวัน (fixed — ไม่บังคับ)</label>
              <select
                value={fixedDay}
                onChange={(e) => setFixedDay(e.target.value)}
                className="w-full rounded border bg-white px-2 py-1.5 text-base"
              >
                <option value="">— ไม่ตรึง —</option>
                {["จันทร์", "อังคาร", "พุธ", "พฤหัส", "ศุกร์"].map((d, i) => (
                  <option key={d} value={i + 1}>{d}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-sm font-medium text-slate-600">ตรึงคาบ (fixed — ไม่บังคับ)</label>
              <select
                value={fixedPeriod}
                onChange={(e) => setFixedPeriod(e.target.value)}
                className="w-full rounded border bg-white px-2 py-1.5 text-base"
              >
                <option value="">— ไม่ตรึง —</option>
                {Array.from({ length: periodsPerDay }, (_, i) => (
                  <option key={i} value={i + 1}>คาบ {i + 1}</option>
                ))}
              </select>
            </div>
          </div>

          {/* toggles + room + grade group */}
          <div className="grid gap-3 sm:grid-cols-3">
            <div className="space-y-1.5 rounded border bg-white p-2">
              <label className="flex items-center gap-2 text-sm text-slate-700">
                <input type="checkbox" checked={isDoublePeriod} onChange={(e) => setIsDoublePeriod(e.target.checked)} />
                คาบคู่ (×2 ติดกัน)
              </label>
              <label className="flex items-center gap-2 text-sm text-slate-700">
                <input type="checkbox" checked={isHomeroom} onChange={(e) => setIsHomeroom(e.target.checked)} />
                โฮมรูม/กิจกรรม
              </label>
              <label className="flex items-center gap-2 text-sm text-slate-700">
                <input type="checkbox" checked={isOutdoorPe} onChange={(e) => setIsOutdoorPe(e.target.checked)} />
                พละกลางแจ้ง (ห้ามคาบ {peHotPeriods.join("–")})
              </label>
              <label className="flex items-center gap-2 text-sm text-slate-700">
                <input type="checkbox" checked={isHeavySubject} onChange={(e) => setIsHeavySubject(e.target.checked)} />
                วิชาหนัก (ควรช่วงเช้า)
              </label>
            </div>
            <div>
              <label className="mb-1 block text-sm font-medium text-slate-600">ช่วงชั้น (กิจกรรม)</label>
              <select
                value={gradeGroup}
                onChange={(e) => setGradeGroup(e.target.value)}
                className="w-full rounded border bg-white px-2 py-1.5 text-base"
              >
                <option value="">— ไม่ระบุ —</option>
                {GRADE_GROUPS.map((g) => (
                  <option key={g.value} value={g.value}>{g.label}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-sm font-medium text-slate-600">ห้อง/ห้องพิเศษ</label>
              <select
                value={roomId}
                onChange={(e) => setRoomId(e.target.value)}
                className="w-full rounded border bg-white px-2 py-1.5 text-base"
              >
                <option value="">— ห้องประจำห้องเรียน —</option>
                {rooms.map((r) => (
                  <option key={r.id} value={r.id}>{r.name} ({r.capacity} คน)</option>
                ))}
              </select>
            </div>
          </div>

          <div className="flex gap-2">
            <button
              onClick={createBlock}
              disabled={creating}
              className="flex items-center gap-1 rounded-md bg-violet-600 px-3 py-1.5 text-base text-white hover:bg-violet-700 disabled:opacity-50"
            >
              {creating ? <Loader2 className="h-4 w-4 animate-spin" /> : <Plus className="h-4 w-4" />}
              สร้างบล็อก
            </button>
            <button onClick={() => setShowForm(false)} className="rounded-md px-3 py-1.5 text-base text-slate-500">
              ยกเลิก
            </button>
          </div>
        </div>
      )}

      {loading ? (
        <div className="py-10 text-center text-base text-muted-foreground">กำลังโหลดบล็อก...</div>
      ) : blocks.length === 0 ? (
        <div className="rounded-xl border border-dashed p-8 text-center text-base text-slate-400">
          ยังไม่มีบล็อก — กด "สร้างบล็อก" หรือนำเข้า Excel ในโหมดตารางหลัก
        </div>
      ) : (
        <div className="space-y-3">
          {groupedBlocks.map(([cid, list]) => (
            <div key={cid} className="overflow-hidden rounded-xl border bg-white">
              <div className="border-b bg-slate-50 px-3 py-1.5 text-base font-semibold text-slate-700">
                {classroomName(cid)}
              </div>
              <table className="w-full border-collapse text-base">
                <tbody>
                  {list.map((b) => (
                    <tr key={b.id} className="border-b last:border-0 hover:bg-slate-50/60">
                      <td className="p-2.5">
                        <div className="font-medium text-slate-800">{b.subject_area}</div>
                        <div className="text-sm text-slate-500">
                          {teacherName(b.teacher_id)}
                          {b.secondary_teacher_id ? ` + ${teacherName(b.secondary_teacher_id)}` : ""}
                          {b.class_teachers?.length ? ` + ${b.class_teachers.length} ครูกลุ่ม` : ""}
                        </div>
                      </td>
                      <td className="p-2.5 text-center text-slate-600">
                        {b.periods_per_week} คาบ/สัปดาห์
                        {b.is_double_period ? " · คู่" : ""}
                      </td>
                      <td className="p-2.5 text-center text-slate-600">
                        {b.fixed_slots?.length
                          ? `ตรึง ${b.fixed_slots.map((s) => `${["จ", "อ", "พ", "พฤ", "ศ", "ส", "อา"][s.day - 1] ?? s.day}ค${s.period}`).join(", ")}`
                          : b.fixed_day && b.fixed_period
                          ? `ตรึง ${["จันทร์", "อังคาร", "พุธ", "พฤหัส", "ศุกร์"][b.fixed_day - 1]} คาบ ${b.fixed_period}`
                          : "—"}
                      </td>
                      <td className="p-2.5 text-center">
                        {roomName(b.room_id) !== "—" ? (
                          <span className="rounded bg-slate-100 px-1.5 py-0.5 text-sm text-slate-600">{roomName(b.room_id)}</span>
                        ) : (
                          <span className="text-sm text-slate-300">—</span>
                        )}
                      </td>
                      <td className="p-2.5 text-right">
                        <button
                          onClick={() => deleteBlock(b)}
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
          ))}
        </div>
      )}
    </div>
  );
}