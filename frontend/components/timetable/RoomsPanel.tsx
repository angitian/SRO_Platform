"use client";

// RoomsPanel — ขั้นตอน [2] ห้องเรียน & ห้องพิเศษ (2 tabs):
//   Tab A: ห้องเรียน (classrooms CRUD — reuse API เดิม)
//   Tab B: ห้องพิเศษ/สิ่งอำนวยความสะดวก (rooms: lab/คอม/ยิม + ความจุ)
// ห้องพิเศษ = ทรัพยากร capacity-aware ที่ solver บังคับไม่ให้ชนกัน (logic.md §2.1)

import { useCallback, useEffect, useState } from "react";
import { Building2, GraduationCap, Loader2, Plus, Trash2 } from "lucide-react";
import { cn } from "@/lib/utils";
import { kruApi } from "@/lib/kru-api";
import type { Room } from "@/types/timetable";

const FACILITY_TYPES = [
  { value: "", label: "ห้องเรียนทั่วไป" },
  { value: "lab", label: "ห้องแล็บ" },
  { value: "computer_room", label: "ห้องคอมพิวเตอร์" },
  { value: "gym", label: "โรงยิม" },
  { value: "outdoor_field", label: "สนามกลางแจ้ง" },
  { value: "music_room", label: "ห้องดนตรี" },
  { value: "art_room", label: "ห้องศิลปะ" },
  { value: "library", label: "ห้องสมุด" },
];

interface Classroom {
  id: string;
  name: string;
  grade_level: number;
  semester: string;
  academic_year: string;
  class_size?: number | null;
}

interface RoomsPanelProps {
  year: string;
  semester: string;
  onNotice: (msg: string) => void;
  onError: (msg: string) => void;
}

function gradeLabel(g: number): string {
  if (g <= 6) return `ป.${g}`;
  return `ม.${g - 6}`;
}

export function RoomsPanel({ year, semester, onNotice, onError }: RoomsPanelProps) {
  const [tab, setTab] = useState<"classrooms" | "rooms">("classrooms");

  return (
    <div className="w-full space-y-4 p-2">
      <div>
        <h2 className="flex items-center gap-2 text-xl font-bold text-slate-800">
          <Building2 className="h-5 w-5 text-violet-600" /> ขั้นตอน 2 — ห้องเรียน & ห้องพิเศษ
        </h2>
        <p className="text-base text-slate-500">
          เพิ่มห้องเรียน (ม.1/1, ป.5/2...) และห้องพิเศษ (แล็บ/คอม/ยิม) ก่อนสร้างบล็อกวิชา
        </p>
      </div>

      {/* tabs */}
      <div className="inline-flex overflow-hidden rounded-lg border bg-white text-base font-medium">
        <button
          onClick={() => setTab("classrooms")}
          className={cn("flex items-center gap-1.5 px-4 py-2", tab === "classrooms" ? "bg-violet-600 text-white" : "text-slate-600 hover:bg-slate-50")}
        >
          <GraduationCap className="h-4 w-4" /> ห้องเรียน
        </button>
        <button
          onClick={() => setTab("rooms")}
          className={cn("flex items-center gap-1.5 px-4 py-2", tab === "rooms" ? "bg-violet-600 text-white" : "text-slate-600 hover:bg-slate-50")}
        >
          <Building2 className="h-4 w-4" /> ห้องพิเศษ
        </button>
      </div>

      {tab === "classrooms" ? (
        <ClassroomsTab year={year} semester={semester} onNotice={onNotice} onError={onError} />
      ) : (
        <RoomsTab onNotice={onNotice} onError={onError} />
      )}
    </div>
  );
}

// ── Tab A: ห้องเรียน (classrooms CRUD) ─────────────────────────────────────
function ClassroomsTab({ year, semester, onNotice, onError }: RoomsPanelProps) {
  const [items, setItems] = useState<Classroom[]>([]);
  const [loading, setLoading] = useState(true);
  const [creating, setCreating] = useState(false);
  const [showForm, setShowForm] = useState(false);
  const [name, setName] = useState("");
  const [gradeLevel, setGradeLevel] = useState("7");

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await kruApi.getClassrooms({ academic_year: year, semester });
      const list: any[] = res?.data?.items ?? res?.data ?? [];
      setItems(list);
    } catch (e: any) {
      onError(e?.response?.data?.detail ?? e?.message ?? "โหลดห้องเรียนไม่สำเร็จ");
    } finally {
      setLoading(false);
    }
  }, [year, semester, onError]);

  useEffect(() => {
    load();
  }, [load]);

  const createClassroom = async () => {
    if (!name.trim()) {
      onError("กรุณากรอกชื่อห้องเรียน");
      return;
    }
    setCreating(true);
    try {
      const res = await kruApi.createClassroom({
        name: name.trim(),
        grade_level: Number(gradeLevel),
        semester,
        academic_year: year,
      });
      onNotice(`เพิ่มห้องเรียน '${res.data.name}' แล้ว`);
      setName("");
      setShowForm(false);
      await load();
    } catch (e: any) {
      onError(e?.response?.data?.detail ?? e?.message ?? "เพิ่มห้องเรียนไม่สำเร็จ");
    } finally {
      setCreating(false);
    }
  };

  const deleteClassroom = async (c: Classroom) => {
    if (!window.confirm(`ลบห้องเรียน '${c.name}'? (บล็อกที่ผูกห้องนี้จะไม่มีห้อง)`)) return;
    try {
      await kruApi.deleteClassroom(c.id);
      onNotice(`ลบห้องเรียน '${c.name}' แล้ว`);
      await load();
    } catch (e: any) {
      onError(e?.response?.data?.detail ?? e?.message ?? "ลบห้องเรียนไม่สำเร็จ");
    }
  };

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <p className="text-base text-slate-500">ห้องเรียนของโรงเรียน ({items.length} ห้อง)</p>
        <button
          onClick={() => setShowForm((s) => !s)}
          className="flex items-center gap-1.5 rounded-md bg-violet-600 px-3 py-1.5 text-base text-white hover:bg-violet-700"
        >
          <Plus className="h-4 w-4" /> เพิ่มห้องเรียน
        </button>
      </div>

      {showForm && (
        <div className="flex flex-wrap items-end gap-2 rounded-xl border border-violet-200 bg-violet-50/60 p-3">
          <div className="min-w-[160px] flex-1">
            <label className="mb-1 block text-sm font-medium text-slate-600">ชื่อห้องเรียน *</label>
            <input
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="เช่น ม.1/1, ป.5/2"
              className="w-full rounded border bg-white px-2 py-1.5 text-base"
            />
          </div>
          <div>
            <label className="mb-1 block text-sm font-medium text-slate-600">ระดับชั้น</label>
            <select
              value={gradeLevel}
              onChange={(e) => setGradeLevel(e.target.value)}
              className="rounded border bg-white px-2 py-1.5 text-base"
            >
              {Array.from({ length: 12 }, (_, i) => i + 1).map((g) => (
                <option key={g} value={g}>{gradeLabel(g)}</option>
              ))}
            </select>
          </div>
          <button
            onClick={createClassroom}
            disabled={creating}
            className="flex items-center gap-1 rounded-md bg-violet-600 px-3 py-1.5 text-base text-white hover:bg-violet-700 disabled:opacity-50"
          >
            {creating ? <Loader2 className="h-4 w-4 animate-spin" /> : <Plus className="h-4 w-4" />}
            สร้าง
          </button>
          <button onClick={() => setShowForm(false)} className="rounded-md px-2 py-1.5 text-base text-slate-500">
            ยกเลิก
          </button>
        </div>
      )}

      {loading ? (
        <div className="py-8 text-center text-base text-muted-foreground">กำลังโหลด...</div>
      ) : items.length === 0 ? (
        <div className="rounded-xl border border-dashed p-8 text-center text-base text-slate-400">
          ยังไม่มีห้องเรียน — กด "เพิ่มห้องเรียน" เพื่อเริ่ม (หรือสร้างจากโหมดสร้างบล็อก)
        </div>
      ) : (
        <div className="overflow-hidden rounded-xl border bg-white">
          <table className="w-full border-collapse text-base">
            <thead className="bg-slate-50 text-left text-sm text-slate-500">
              <tr>
                <th className="border-b border-r p-2.5">ห้องเรียน</th>
                <th className="border-b border-r p-2.5">ระดับชั้น</th>
                <th className="border-b p-2.5 text-right">จัดการ</th>
              </tr>
            </thead>
            <tbody>
              {items.map((c) => (
                <tr key={c.id} className="border-b last:border-0 hover:bg-slate-50/60">
                  <td className="p-2.5 font-medium text-slate-800">{c.name}</td>
                  <td className="p-2.5 text-slate-600">{gradeLabel(c.grade_level)}</td>
                  <td className="p-2.5 text-right">
                    <button
                      onClick={() => deleteClassroom(c)}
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

// ── Tab B: ห้องพิเศษ (rooms CRUD) ──────────────────────────────────────────
function RoomsTab({ onNotice, onError }: { onNotice: (m: string) => void; onError: (m: string) => void }) {
  const [rooms, setRooms] = useState<Room[]>([]);
  const [loading, setLoading] = useState(true);
  const [creating, setCreating] = useState(false);
  const [showForm, setShowForm] = useState(false);
  const [name, setName] = useState("");
  const [capacity, setCapacity] = useState("40");
  const [facilityType, setFacilityType] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await kruApi.getTimetableRooms();
      setRooms(res.data ?? []);
    } catch (e: any) {
      onError(e?.response?.data?.detail ?? e?.message ?? "โหลดห้องไม่สำเร็จ");
    } finally {
      setLoading(false);
    }
  }, [onError]);

  useEffect(() => {
    load();
  }, [load]);

  const createRoom = async () => {
    if (!name.trim()) {
      onError("กรุณากรอกชื่อห้อง");
      return;
    }
    setCreating(true);
    try {
      const res = await kruApi.createTimetableRoom({
        name: name.trim(),
        capacity: Number(capacity) || 40,
        facility_type: facilityType || undefined,
      });
      onNotice(`เพิ่มห้อง '${res.data.name}' แล้ว`);
      setName("");
      setCapacity("40");
      setFacilityType("");
      setShowForm(false);
      await load();
    } catch (e: any) {
      onError(e?.response?.data?.detail ?? e?.message ?? "เพิ่มห้องไม่สำเร็จ");
    } finally {
      setCreating(false);
    }
  };

  const deleteRoom = async (room: Room) => {
    if (!window.confirm(`ลบห้อง '${room.name}'? (บล็อกที่ใช้ห้องนี้จะไม่ถูกบังคับห้องอีก)`)) return;
    try {
      await kruApi.deleteTimetableRoom(room.id);
      onNotice(`ลบห้อง '${room.name}' แล้ว`);
      await load();
    } catch (e: any) {
      onError(e?.response?.data?.detail ?? e?.message ?? "ลบห้องไม่สำเร็จ");
    }
  };

  const facilityLabel = (v?: string | null) =>
    FACILITY_TYPES.find((f) => f.value === v)?.label ?? v ?? "ห้องเรียนทั่วไป";

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <p className="text-base text-slate-500">ห้องพิเศษ/สิ่งอำนวยความสะดวก ({rooms.length} ห้อง) — solver บังคับไม่ให้ห้องชนกัน</p>
        <button
          onClick={() => setShowForm((s) => !s)}
          className="flex items-center gap-1.5 rounded-md bg-violet-600 px-3 py-1.5 text-base text-white hover:bg-violet-700"
        >
          <Plus className="h-4 w-4" /> เพิ่มห้อง
        </button>
      </div>

      {showForm && (
        <div className="grid gap-3 rounded-xl border border-violet-200 bg-violet-50/60 p-4 sm:grid-cols-4">
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="ชื่อห้อง เช่น ห้องแล็บเคมี / ห้อง 301"
            className="rounded border bg-white px-2 py-1.5 text-base sm:col-span-2"
            aria-label="ชื่อห้อง"
          />
          <input
            value={capacity}
            onChange={(e) => setCapacity(e.target.value)}
            type="number"
            min={1}
            max={1000}
            placeholder="ความจุ (คน)"
            className="rounded border bg-white px-2 py-1.5 text-base"
            aria-label="ความจุ"
          />
          <select
            value={facilityType}
            onChange={(e) => setFacilityType(e.target.value)}
            className="rounded border bg-white px-2 py-1.5 text-base"
            aria-label="ประเภทห้อง"
          >
            {FACILITY_TYPES.map((f) => (
              <option key={f.value} value={f.value}>{f.label}</option>
            ))}
          </select>
          <div className="flex gap-2 sm:col-span-4">
            <button
              onClick={createRoom}
              disabled={creating}
              className="flex items-center gap-1 rounded-md bg-violet-600 px-3 py-1.5 text-base text-white hover:bg-violet-700 disabled:opacity-50"
            >
              {creating ? <Loader2 className="h-4 w-4 animate-spin" /> : <Plus className="h-4 w-4" />}
              สร้างห้อง
            </button>
            <button onClick={() => setShowForm(false)} className="rounded-md px-3 py-1.5 text-base text-slate-500">
              ยกเลิก
            </button>
          </div>
        </div>
      )}

      {loading ? (
        <div className="py-8 text-center text-base text-muted-foreground">กำลังโหลดห้อง...</div>
      ) : rooms.length === 0 ? (
        <div className="rounded-xl border border-dashed p-8 text-center text-base text-slate-400">
          ยังไม่มีห้องพิเศษ — กด "เพิ่มห้อง" เพื่อเพิ่มแล็บ/คอม/ยิม
        </div>
      ) : (
        <div className="overflow-hidden rounded-xl border bg-white">
          <table className="w-full border-collapse text-base">
            <thead className="bg-slate-50 text-left text-sm text-slate-500">
              <tr>
                <th className="border-b border-r p-2.5">ชื่อห้อง</th>
                <th className="border-b border-r p-2.5">ประเภท</th>
                <th className="border-b border-r p-2.5 text-center">ความจุ</th>
                <th className="border-b p-2.5 text-right">จัดการ</th>
              </tr>
            </thead>
            <tbody>
              {rooms.map((r) => (
                <tr key={r.id} className="border-b last:border-0 hover:bg-slate-50/60">
                  <td className="p-2.5 font-medium text-slate-800">{r.name}</td>
                  <td className="p-2.5 text-slate-600">{facilityLabel(r.facility_type)}</td>
                  <td className="p-2.5 text-center text-slate-600">{r.capacity} คน</td>
                  <td className="p-2.5 text-right">
                    <button
                      onClick={() => deleteRoom(r)}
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