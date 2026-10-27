"use client";

// Public schedule viewer (time_table.md §6.3) — offline-first:
//   1. Read cached schedule from IndexedDB (dexie) instantly.
//   2. Fetch /meta for the version hash in the background.
//   3. If version mismatches (or nothing cached) → refetch full entries.
// No auth, no student names — only classroom / subject / teacher / period.

import { useCallback, useEffect, useMemo, useState } from "react";
import { CalendarDays, Loader2, RefreshCw, School } from "lucide-react";
import Dexie, { type Table } from "dexie";
import { cn } from "@/lib/utils";
import { kruApi } from "@/lib/kru-api";
import type { PublicSchedule, PublicScheduleMeta, TimetableSlot } from "@/types/timetable";
import { PublicGrid } from "@/components/timetable/PublicGrid";

class ScheduleCache extends Dexie {
  schedules!: Table<{ token: string; version: string; entries: TimetableSlot[] }, string>;

  constructor() {
    super("sro-public-schedules");
    this.version(1).stores({
      schedules: "token, version",
    });
  }
}

const cache = typeof window !== "undefined" ? new ScheduleCache() : null;

export default function PublicScheduleViewer({ token }: { token: string }) {
  const [schoolName, setSchoolName] = useState("");
  const [year, setYear] = useState("");
  const [semester, setSemester] = useState("");
  const [entries, setEntries] = useState<TimetableSlot[]>([]);
  const [classrooms, setClassrooms] = useState<string[]>([]);
  const [teachers, setTeachers] = useState<string[]>([]);
  const [viewBy, setViewBy] = useState<"classroom" | "teacher">("classroom");
  const [filterValue, setFilterValue] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [stale, setStale] = useState(false); // showed cache, refetching in bg

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      // 1. cached version first (offline-first)
      let version = "";
      if (cache) {
        const cached = await cache.schedules.get(token);
        if (cached) {
          setEntries(cached.entries);
          setLoading(false);
          version = cached.version;
        }
      }

      // 2. meta for version + filters
      const metaRes = await kruApi.getPublicScheduleMeta(token);
      const meta = metaRes.data as PublicScheduleMeta;
      setSchoolName(meta.school_name);
      setYear(meta.academic_year);
      setSemester(meta.semester);
      setClassrooms(meta.classrooms ?? []);
      setTeachers(meta.teachers ?? []);
      if (meta.classrooms?.[0] && !filterValue) setFilterValue(meta.classrooms[0]);

      // 3. refetch full schedule only if version changed or nothing cached
      if (version !== meta.version) {
        const res = await kruApi.getPublicSchedule(token);
        const data = res.data as PublicSchedule;
        setEntries(data.entries);
        if (cache) await cache.schedules.put({ token, version: data.version, entries: data.entries });
        setStale(false);
      } else if (version) {
        setStale(true);
      }
    } catch (e: any) {
      // offline + no cache → show the error
      if (entries.length === 0) {
        setError(e?.response?.data?.detail ?? e?.message ?? "ไม่สามารถโหลดตารางได้ — ลิงก์อาจถูกปิด");
      }
    } finally {
      setLoading(false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  useEffect(() => {
    load();
  }, [load]);

  const filteredEntries = useMemo(() => {
    if (!filterValue) return entries;
    return entries.filter((e) =>
      viewBy === "classroom" ? e.classroom_name === filterValue : e.teacher_name === filterValue
    );
  }, [entries, filterValue, viewBy]);

  const availableClassrooms = useMemo(
    () => (classrooms.length ? classrooms : Array.from(new Set(entries.map((e) => e.classroom_name)))),
    [classrooms, entries]
  );
  const availableTeachers = useMemo(
    () => (teachers.length ? teachers : Array.from(new Set(entries.map((e) => e.teacher_name)))),
    [teachers, entries]
  );

  return (
    <div className="min-h-screen bg-slate-50">
      <div className="mx-auto max-w-7xl px-4 py-5">
        {/* header */}
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="flex items-center gap-2 text-2xl font-bold text-slate-800">
              <School className="h-5 w-5 text-violet-600" />
              {schoolName || "ตารางสอน"}
            </h1>
            <p className="mt-0.5 flex items-center gap-2 text-base text-slate-500">
              <CalendarDays className="h-3.5 w-3.5" />
              ปีการศึกษา {year || "—"} · เทอม {semester || "—"}
              {stale && (
                <span className="rounded-full bg-amber-100 px-2 py-0.5 text-xs font-medium text-amber-700">
                  แสดงข้อมูลล่าสุดที่โหลดไว้
                </span>
              )}
            </p>
          </div>
          <button
            onClick={load}
            className="flex items-center gap-1.5 rounded-md border bg-white px-3 py-1.5 text-base text-slate-600 hover:bg-slate-50"
          >
            <RefreshCw className="h-3.5 w-3.5" /> รีโหลด
          </button>
        </div>

        {/* view switch */}
        <div className="mb-3 inline-flex overflow-hidden rounded-lg border bg-white text-sm font-medium">
          <button
            onClick={() => {
              setViewBy("classroom");
              setFilterValue(availableClassrooms[0] ?? "");
            }}
            className={cn("px-4 py-2", viewBy === "classroom" ? "bg-violet-600 text-white" : "text-slate-600 hover:bg-slate-50")}
          >
            🏫 ดูตามห้อง
          </button>
          <button
            onClick={() => {
              setViewBy("teacher");
              setFilterValue(availableTeachers[0] ?? "");
            }}
            className={cn("px-4 py-2", viewBy === "teacher" ? "bg-violet-600 text-white" : "text-slate-600 hover:bg-slate-50")}
          >
            👨‍🏫 ดูตามครู
          </button>
        </div>

        {loading && entries.length === 0 ? (
          <div className="flex items-center justify-center py-16 text-base text-slate-400">
            <Loader2 className="mr-2 h-5 w-5 animate-spin" /> กำลังโหลดตาราง...
          </div>
        ) : error ? (
          <div className="rounded-xl border border-red-200 bg-red-50 p-6 text-center text-base text-red-600">
            {error}
            <p className="mt-1 text-sm text-red-400">ติดต่อโรงเรียนเพื่อขอรับลิงก์ใหม่</p>
          </div>
        ) : (
          <PublicGrid
            entries={filteredEntries}
            viewBy={viewBy}
            filterValue={filterValue}
            classrooms={availableClassrooms}
            teachers={availableTeachers}
            onFilterChange={setFilterValue}
          />
        )}

        {/* soft CTA footer (time_table.md §6.4) */}
        <footer className="mt-6 border-t pt-3 text-center text-sm text-slate-400">
          ⚡ จัดตารางโดย SRO Platform — อยากปรับตาราง/ดูภาระงานครู?{" "}
          <a href="/login" className="text-violet-600 hover:underline">
            เข้าสู่ระบบโรงเรียน
          </a>
        </footer>
      </div>
    </div>
  );
}