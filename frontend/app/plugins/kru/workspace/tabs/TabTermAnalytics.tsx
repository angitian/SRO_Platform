"use client";

import React, { useEffect, useState } from "react";
import { Loader2, Sparkles, FileText, Clock, RefreshCw, AlertCircle } from "lucide-react";
import { kruApi, type TermSummaryPayload } from "@/lib/kru-api";

interface Course {
  id: string;
  name: string;
  subject: string;
  grade: string;
  year: string;
  semester: string;
  studentCount: number;
  projectId?: string;
  color: string;
}

export interface TabTermAnalyticsProps {
  course: Course;
  classroomList: any[];
  selectedClassroomId: string;
  setSelectedClassroomId: (v: string) => void;
  onOpenSummary: (payload: TermSummaryPayload) => void;
}

export function TabTermAnalytics(props: TabTermAnalyticsProps) {
  const { course, classroomList, selectedClassroomId, setSelectedClassroomId, onOpenSummary } = props;

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [cached, setCached] = useState<TermSummaryPayload | null>(null);
  const [cachedLoading, setCachedLoading] = useState(false);

  // Load cached summary on mount / when filters change
  useEffect(() => {
    if (!course.id) return;
    let cancelled = false;
    setCachedLoading(true);
    (async () => {
      try {
        const res = await kruApi.getCachedTermSummary({
          course_id: course.id,
          academic_year: course.year || undefined,
          semester: course.semester || undefined,
          class_id: selectedClassroomId || undefined,
        });
        const data = (res as any)?.data as TermSummaryPayload | undefined;
        if (!cancelled && data && data.summary) {
          setCached(data);
        } else if (!cancelled) {
          setCached(null);
        }
      } catch {
        if (!cancelled) setCached(null);
      } finally {
        if (!cancelled) setCachedLoading(false);
      }
    })();
    return () => { cancelled = true; };
  }, [course.id, course.year, course.semester, selectedClassroomId]);

  const handleGenerate = async () => {
    if (!course.id) return;
    setLoading(true);
    setError(null);
    try {
      const res = await kruApi.generateTermSummary({
        course_id: course.id,
        academic_year: course.year || undefined,
        semester: course.semester || undefined,
        class_id: selectedClassroomId || undefined,
      });
      const data = (res as any)?.data as TermSummaryPayload;
      if (data?.summary) {
        setCached(data);
        onOpenSummary(data);
      } else {
        setError("ไม่สามารถประมวลผลสรุปภาพรวมรายเทอมได้ กรุณาลองใหม่อีกครั้ง");
      }
    } catch (err: any) {
      const msg = err?.response?.data?.detail || err?.message || "เกิดข้อผิดพลาดในการวิเคราะห์ AI";
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  const fmtDate = (iso?: string | null) => {
    if (!iso) return "-";
    try {
      return new Date(iso).toLocaleString("th-TH", {
        dateStyle: "long",
        timeStyle: "short",
      });
    } catch {
      return iso;
    }
  };

  return (
    <div className="space-y-4">
      {/* ── Header / context card ── */}
      <div className="bg-card border border-border rounded-xl p-4 shadow-sm">
        <div className="flex items-start justify-between gap-4 flex-wrap">
          <div>
            <h3 className="text-base font-bold text-foreground flex items-center gap-2">
              <Sparkles className="w-5 h-5 text-purple-600 dark:text-purple-400" />
              วิเคราะห์สรุปผลรายเทอมด้วย AI
            </h3>
            <p className="text-xs text-muted-foreground mt-1">
              รวมข้อมูลคะแนนสอบทั้งเทอมของรายวิชา {course.name || "-"} (
              ภาคเรียนที่ {course.semester || "-"} ปีการศึกษา {course.year || "-"})
              แล้วสร้างรายงานภาพรวม + ข้อตกลง วPA อัตโนมัติ
            </p>
          </div>

          {/* Classroom selector */}
          <div className="flex items-center gap-2">
            <label className="text-xs font-medium text-muted-foreground">ห้องเรียน:</label>
            <select
              value={selectedClassroomId}
              onChange={(e) => setSelectedClassroomId(e.target.value)}
              className="border border-input bg-background text-foreground rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400"
            >
              <option value="">ทุกห้องเรียน</option>
              {classroomList.map((c: any) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {/* ── Primary CTA ── */}
      <div className="bg-gradient-to-br from-purple-50/80 to-indigo-50/60 dark:from-purple-950/40 dark:to-indigo-950/40 border border-purple-200 dark:border-purple-800 rounded-2xl p-6 flex flex-col items-center justify-center text-center">
        <button
          onClick={handleGenerate}
          disabled={loading || !course.id}
          className="bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-700 hover:to-indigo-700 text-white font-medium px-4 py-2 rounded-xl shadow-sm flex items-center gap-2 disabled:opacity-60 disabled:cursor-not-allowed transition-all"
        >
          {loading ? (
            <>
              <Loader2 className="animate-spin w-4 h-4" />
              กำลังประมวลผลสรุปภาพรวมรายเทอม...
            </>
          ) : (
            <>
              <Sparkles className="w-4 h-4" />
              ✨ วิเคราะห์สรุปผลรายเทอมด้วย AI
            </>
          )}
        </button>
        <p className="text-xs text-purple-600 dark:text-purple-400 mt-3">
          ระบบจะรวบรวมคะแนนสอบทุกครั้งในเทอม วิเคราะห์ตัวชี้วัด OBEC / Bloom และเรียก LLM สร้างรายงาน
          (อาจใช้เวลา 30-60 วินาที)
        </p>

        {error && (
          <div className="mt-4 flex items-start gap-2 text-xs text-red-700 dark:text-red-300 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 rounded-lg p-3 max-w-md">
            <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
            <span>{error}</span>
          </div>
        )}
      </div>

      {/* ── Cached summary card ── */}
      {cachedLoading && (
        <div className="bg-card border border-border rounded-xl p-4 flex items-center gap-2 text-xs text-muted-foreground">
          <Loader2 className="w-4 h-4 animate-spin" />
          กำลังตรวจสอบรายงานล่าสุด...
        </div>
      )}

      {!cachedLoading && cached && (
        <div className="bg-card border border-purple-200 dark:border-purple-800 rounded-xl p-4 shadow-sm">
          <div className="flex items-start justify-between gap-3 flex-wrap">
            <div className="flex items-center gap-2">
              <FileText className="w-4 h-4 text-purple-600 dark:text-purple-400" />
              <div>
                <p className="text-sm font-semibold text-foreground">รายงานล่าสุด</p>
                <p className="text-xxs text-muted-foreground flex items-center gap-1 mt-0.5">
                  <Clock className="w-3 h-3" />
                  ประมวลผลเมื่อ {fmtDate(cached.meta?.generated_at || cached.meta?.last_evaluated_at)}
                </p>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <button
                onClick={() => onOpenSummary(cached)}
                className="text-xs font-semibold text-white bg-purple-600 hover:bg-purple-700 dark:bg-purple-600 dark:hover:bg-purple-500 rounded-lg px-3 py-1.5 transition-all"
              >
                เปิดรายงาน
              </button>
              <button
                onClick={handleGenerate}
                disabled={loading}
                className="text-xs font-semibold text-purple-700 dark:text-purple-300 bg-purple-50 dark:bg-purple-950/40 hover:bg-purple-100 dark:hover:bg-purple-900/40 border border-purple-200 dark:border-purple-800 rounded-lg px-3 py-1.5 flex items-center gap-1 transition-all disabled:opacity-50"
              >
                <RefreshCw className="w-3 h-3" />
                วิเคราะห์ใหม่
              </button>
            </div>
          </div>

          {/* Mini stats */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 mt-3">
            <Stat label="นักเรียน" value={String(cached.meta?.total_students ?? 0)} />
            <Stat label="ค่าเฉลี่ย" value={(cached.meta?.class_mean ?? 0).toFixed(2)} />
            <Stat label="อัตราสอบผ่าน" value={`${(cached.meta?.pass_rate ?? 0).toFixed(1)}%`} />
            <Stat label="Red zone" value={String(cached.meta?.red_zone_count ?? 0)} accent="red" />
          </div>
        </div>
      )}
    </div>
  );
}

function Stat({ label, value, accent }: { label: string; value: string; accent?: "red" }) {
  return (
    <div className="bg-muted/50 dark:bg-muted/20 rounded-lg p-2 text-center">
      <p className={`text-sm font-bold ${accent === "red" ? "text-red-600 dark:text-red-400" : "text-foreground"}`}>
        {value}
      </p>
      <p className="text-xxs text-muted-foreground">{label}</p>
    </div>
  );
}
