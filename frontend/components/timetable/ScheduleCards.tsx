"use client";

// Timetable landing — card grid of every named timetable for the selected
// term (mirrors the staff "ประวัติเทอม" card UI). Create via 3 paths:
// โคลนจากตารางเดิม / นำเข้า Excel / เริ่มเปล่า. Selecting a card wires
// scheduleId into the whole workspace.

import { useCallback, useEffect, useRef, useState } from "react";
import {
  CalendarDays,
  Clock3,
  Copy,
  FileSpreadsheet,
  Loader2,
  Plus,
  Settings2,
  Table2,
  Trash2,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { kruApi } from "@/lib/kru-api";
import type { TimetableSchedule } from "@/types/timetable";

interface Props {
  year: string;
  semester: string;
  scheduleId: string | null;
  onSelect: (id: string | null) => void;
  onEditConfig: (schedule: TimetableSchedule) => void;
  onNotice: (m: string) => void;
  onError: (m: string) => void;
  reloadKey?: number;
  onCreated?: () => void;
}

type CreatePath = "empty" | "clone" | "excel";

const MODE_LABEL: Record<string, string> = {
  off: "ปิด",
  soft: "นุ่มนวล",
  hard: "เข้มงวด",
};

export function ScheduleCards({
  year,
  semester,
  scheduleId,
  onSelect,
  onEditConfig,
  onNotice,
  onError,
  reloadKey = 0,
  onCreated,
}: Props) {
  const [schedules, setSchedules] = useState<TimetableSchedule[]>([]);
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [creating, setCreating] = useState(false);
  const [cloneSource, setCloneSource] = useState<string>("");
  const fileRef = useRef<HTMLInputElement>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await kruApi.getTimetableSchedules({ academic_year: year, semester });
      setSchedules(res.data ?? []);
    } catch {
      setSchedules([]);
    } finally {
      setLoading(false);
    }
  }, [year, semester]);

  useEffect(() => {
    load();
  }, [load, reloadKey]);

  const defaultName = `ตารางสอน ${semester}/${year}`;

  const handleCreate = async (path: CreatePath) => {
    setCreating(true);
    try {
      let newId: string | null = null;
      if (path === "clone") {
        if (!cloneSource) {
          onError("เลือกตารางต้นทางที่จะโคลน");
          return;
        }
        const res = await kruApi.cloneTimetableSchedule(cloneSource, {
          name: defaultName,
          academic_year: year,
          semester,
        });
        newId = res.data?.id ?? null;
        onNotice("โคลนตารางสำเร็จ — คัดลอกโครงสร้างคาบ + ห้อง + บล็อกมาแล้ว");
      } else if (path === "empty") {
        const res = await kruApi.createTimetableSchedule({
          name: defaultName,
          academic_year: year,
          semester,
          periods_per_day: 8,
        });
        newId = res.data?.id ?? null;
        onNotice("สร้างตารางใหม่แล้ว — เริ่มเพิ่มบล็อกได้เลย");
      } else {
        // excel — create first, then import file
        const res = await kruApi.createTimetableSchedule({
          name: defaultName,
          academic_year: year,
          semester,
          periods_per_day: 8,
        });
        newId = res.data?.id ?? null;
        if (newId) {
          fileRef.current?.click();
          // stash pending import target for the file change handler
          pendingImportRef.current = newId;
          onNotice("สร้างตารางแล้ว — เลือกไฟล์ Excel เพื่อนำเข้าห้องเรียน/บล็อก");
        }
      }
      setShowCreate(false);
      await load();
      if (newId) {
        onSelect(newId);
        onCreated?.();
      }
    } catch (e: any) {
      onError(e?.response?.data?.detail ?? e?.message ?? "สร้างตารางไม่สำเร็จ");
    } finally {
      setCreating(false);
    }
  };

  const pendingImportRef = useRef<string | null>(null);
  const handleImportFile = async (f: File) => {
    const sid = pendingImportRef.current;
    if (!sid) return;
    try {
      const res = await kruApi.importScheduleExcel(sid, f);
      const r = res.data;
      const errs = (r.errors ?? []).slice(0, 3).join(" · ");
      onNotice(
        `นำเข้าแล้ว: ${r.parsed} บล็อก · ${r.classrooms_created} ห้อง · ${r.rooms_created} ห้องพิเศษ` +
          (errs ? ` — เตือน: ${errs}` : "")
      );
      await load();
    } catch (e: any) {
      onError(e?.response?.data?.detail ?? e?.message ?? "นำเข้าไฟล์ไม่สำเร็จ");
    } finally {
      pendingImportRef.current = null;
      if (fileRef.current) fileRef.current.value = "";
    }
  };

  const handleDelete = async (s: TimetableSchedule) => {
    if (!window.confirm(`ลบตาราง '${s.name}'? (บล็อก/entries ของตารางนี้จะไม่ถูกลบ แต่จะไม่ผูกกับตาราง)`)) return;
    try {
      await kruApi.deleteTimetableSchedule(s.id);
      if (scheduleId === s.id) onSelect(null);
      onNotice("ลบตารางแล้ว");
      await load();
    } catch (e: any) {
      onError(e?.response?.data?.detail ?? "ลบไม่สำเร็จ");
    }
  };

  if (loading) {
    return (
      <div className="flex h-full items-center justify-center text-base text-muted-foreground">
        กำลังโหลดตารางสอน...
      </div>
    );
  }

  return (
    <div className="w-full space-y-4 p-2">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="flex items-center gap-2 text-xl font-bold">
            <Table2 className="h-5 w-5 text-violet-600" />
            ตารางสอนเทอม {semester}/{year}
          </h2>
          <p className="text-sm text-muted-foreground">
            สร้างได้หลายตารางต่อเทอม — เลือกการ์ดเพื่อทำงานกับตารางนั้น
          </p>
        </div>
        <button
          onClick={() => setShowCreate((v) => !v)}
          className="flex items-center gap-1.5 rounded-md bg-violet-600 px-3 py-2 text-base font-medium text-white hover:bg-violet-700"
        >
          <Plus className="h-4 w-4" /> สร้างตารางสอน
        </button>
      </div>

      {/* create panel — 3 paths (clone / excel / empty) */}
      {showCreate && (
        <div className="rounded-lg border bg-card p-4">
          <div className="mb-3 text-base font-semibold">เลือกวิธีสร้างตาราง</div>
          <div className="grid gap-3 md:grid-cols-3">
            <button
              onClick={() => void handleCreate("clone")}
              disabled={creating || schedules.length === 0}
              className="rounded-md border p-3 text-left hover:border-violet-300 hover:bg-violet-50 disabled:opacity-50"
            >
              <Copy className="mb-1 h-5 w-5 text-violet-600" />
              <div className="text-base font-semibold">โคลนจากตารางเดิม</div>
              <div className="text-xs text-muted-foreground">
                คัดลอกโครงสร้างคาบ + ห้อง + บล็อกทั้งหมด
              </div>
            </button>
            <button
              onClick={() => void handleCreate("excel")}
              disabled={creating}
              className="rounded-md border p-3 text-left hover:border-violet-300 hover:bg-violet-50 disabled:opacity-50"
            >
              <FileSpreadsheet className="mb-1 h-5 w-5 text-emerald-600" />
              <div className="text-base font-semibold">นำเข้า Excel</div>
              <div className="text-xs text-muted-foreground">
                ห้องเรียน/ห้องพิเศษ/คาบพิเศษ/บล็อก จากไฟล์
              </div>
            </button>
            <button
              onClick={() => void handleCreate("empty")}
              disabled={creating}
              className="rounded-md border p-3 text-left hover:border-violet-300 hover:bg-violet-50 disabled:opacity-50"
            >
              <Plus className="mb-1 h-5 w-5 text-slate-600" />
              <div className="text-base font-semibold">เริ่มเปล่า</div>
              <div className="text-xs text-muted-foreground">
                ตารางว่าง — ตั้งค่าแล้วเพิ่มบล็อกเอง
              </div>
            </button>
          </div>

          {schedules.length > 0 && (
            <div className="mt-3 flex items-center gap-2 text-sm">
              <span className="text-muted-foreground">ต้นทางโคลน:</span>
              <select
                value={cloneSource}
                onChange={(e) => setCloneSource(e.target.value)}
                className="flex-1 rounded border px-2 py-1"
              >
                <option value="">— เลือกตารางต้นทาง —</option>
                {schedules.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name} ({s.academic_year}/{s.semester})
                  </option>
                ))}
              </select>
            </div>
          )}
          {creating && (
            <div className="mt-2 flex items-center gap-1.5 text-sm text-muted-foreground">
              <Loader2 className="h-3.5 w-3.5 animate-spin" /> กำลังสร้าง...
            </div>
          )}
        </div>
      )}

      {/* cards */}
      {schedules.length === 0 ? (
        <div className="rounded-lg border border-dashed bg-card p-10 text-center">
          <CalendarDays className="mx-auto mb-2 h-8 w-8 text-slate-300" />
          <div className="text-base font-medium">ยังไม่มีตารางสอนสำหรับเทอมนี้</div>
          <div className="mt-1 text-sm text-muted-foreground">
            กด "สร้างตารางสอน" เพื่อเริ่ม — หรือทำงานกับข้อมูลเดิม (ไม่ผูกตาราง) ต่อได้เลย
          </div>
        </div>
      ) : (
        <div className="grid gap-3 md:grid-cols-2">
          {schedules.map((s) => {
            const active = s.id === scheduleId;
            return (
              <div
                key={s.id}
                className={cn(
                  "rounded-lg border bg-card p-4 transition-colors",
                  active ? "border-violet-500 ring-1 ring-violet-300" : "hover:border-violet-200"
                )}
              >
                <div className="mb-2 flex items-start justify-between gap-2">
                  <div>
                    <div className="text-base font-bold">{s.name}</div>
                    <div className="text-xs text-muted-foreground">
                      {s.academic_year}/{s.semester} ·{" "}
                      {s.source === "clone" ? "โคลนมา" : s.source === "excel" ? "นำเข้า" : "สร้างเอง"}
                    </div>
                  </div>
                  {active && (
                    <span className="rounded-full bg-violet-100 px-2 py-0.5 text-xs font-bold text-violet-700">
                      กำลังใช้งาน
                    </span>
                  )}
                </div>

                <div className="mb-3 space-y-1 text-xs text-slate-600">
                  <div className="flex items-center gap-1.5">
                    <Clock3 className="h-3 w-3" />
                    {s.days_per_week} วัน × {s.periods_per_day} คาบ
                    {s.lunch_periods?.length ? ` · พักคาบ ${s.lunch_periods.join(",")}` : ""}
                  </div>
                  <div className="text-muted-foreground">
                    ติดกันสูงสุด {s.max_consecutive_limit} คาบ ({MODE_LABEL[s.max_consecutive_mode]})
                    {" · "}วิชาหนักเช้า ({MODE_LABEL[s.heavy_morning_mode]})
                  </div>
                  <div className="text-muted-foreground">
                    {s.classrooms?.length ?? 0} ห้องเรียน · {s.periods?.length ?? s.periods_per_day} คาบนิยาม
                  </div>
                </div>

                <div className="flex items-center gap-1.5">
                  <button
                    onClick={() => onSelect(active ? null : s.id)}
                    className={cn(
                      "flex-1 rounded-md px-2 py-1.5 text-sm font-medium",
                      active
                        ? "bg-violet-100 text-violet-800"
                        : "bg-violet-600 text-white hover:bg-violet-700"
                    )}
                  >
                    {active ? "เลิกใช้ตารางนี้" : "ใช้ตารางนี้"}
                  </button>
                  <button
                    onClick={() => onEditConfig(s)}
                    title="ตั้งค่าตาราง (คาบ/เวลา/เงื่อนไข)"
                    className="rounded-md border p-1.5 text-slate-500 hover:bg-accent"
                  >
                    <Settings2 className="h-3.5 w-3.5" />
                  </button>
                  <button
                    onClick={() => void handleDelete(s)}
                    title="ลบตาราง"
                    className="rounded-md border p-1.5 text-red-400 hover:bg-red-50"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}

      <input
        ref={fileRef}
        type="file"
        accept=".xlsx,.xls,.csv"
        className="hidden"
        onChange={(e) => {
          const f = e.target.files?.[0];
          if (f) void handleImportFile(f);
        }}
      />
    </div>
  );
}
