"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { ChevronDown, ChevronUp, AlertTriangle, BarChart2, Filter, Loader2, SearchX, CheckCircle2 } from "lucide-react";
import { cn } from "@/lib/utils";
import { kruApi } from "@/lib/kru-api";
import { SUBJECT_TH } from "@/lib/constants/kru-education";
import { useApi } from "@/lib/hooks/useApi";
import { TabLessonPlan } from "./tabs/tab-lesson-plan";
import { TabAssessment } from "./tabs/tab-assessment";
import { TabStudentLearning } from "./tabs/tab-student-learning";
import { TabSROHub } from "./tabs/tab-sro-hub";
import { TabDbDashboard } from "./tabs/tab-db-dashboard";
import { TabAiWorkspace } from "./tabs/tab-ai-workspace";
import { TabAiSroReport } from "./tabs/tab-ai-sro-report";

type AnalyticsTab = "lesson-plan" | "assessment" | "student-learning" | "sro-hub" | "db-dashboard" | "ai-workspace" | "ai-sro-report";

// ── Shared filter context ──
export interface FilterContext {
  courseId: string;
  year: string;
  semester: string;
  subject: string;
  dimension: string;
  classrooms: string[];
  exams: string[];
}

// Real API-driven data replaces previous MOCK_CLASSROOMS / MOCK_EXAMS

// ── Tag Badge ─────────────────────────────────────────────────────────────
function Tag({ label, onRemove }: { label: string; onRemove: () => void }) {
  return (
    <span className="inline-flex items-center gap-1 bg-blue-50 text-blue-700 text-xs px-2 py-1 rounded-md border border-blue-200">
      {label}
      <button onClick={onRemove} className="hover:text-blue-900 leading-none">×</button>
    </span>
  );
}

// ── Main Component ────────────────────────────────────────────────────────
interface AnalyticsDashboardProps {
  courseId: string;
  activeTab?: AnalyticsTab;
}

export function AnalyticsDashboard({ courseId, activeTab: initialTab = "lesson-plan" }: AnalyticsDashboardProps) {
  const router = useRouter();
  const [tab, setTab] = useState<AnalyticsTab>(initialTab);

  // Sync tab state with URL changes
  useEffect(() => {
    setTab(initialTab);
  }, [initialTab]);

  const [selClassrooms, setSelClassrooms] = useState<string[]>([]);
  const [selExams, setSelExams]           = useState<string[]>([]);
  const [clsOpen, setClsOpen]             = useState(false);
  const [examOpen, setExamOpen]           = useState(false);
  const [reportCls, setReportCls]         = useState("ม.1/1");
  const [year, setYear]                   = useState("2567");
  const [semester, setSemester]           = useState("1");
  const [subject, setSubject]             = useState("");
  const [dimension, setDimension]         = useState("รายห้องเรียน");
  const [filterError, setFilterError]     = useState(false);
  const [contextLocked, setContextLocked] = useState(false);

  // Applied filter snapshot (sent to tabs)
  const [appliedCourseId, setAppliedCourseId] = useState<string>("");
  const [appliedFilter, setAppliedFilter]     = useState<FilterContext | null>(null);
  const [procLoading, setProcLoading]         = useState(false);
  const [procError, setProcError]             = useState<string | null>(null);

  // Context options from API (year/subject lists)
  const [contextOptions, setContextOptions]   = useState<{ academic_years: string[]; semesters: string[]; subject_areas: string[] }>({ academic_years: [], semesters: [], subject_areas: [] });
  const [optionsLoading, setOptionsLoading]   = useState(true);

  // Local states for Classrooms API loading (to prevent infinite loops from useApi with inline fns)
  const [classroomsRes, setClassroomsRes] = useState<any>(null);
  const [clsLoading, setClsLoading] = useState(true);

  // Local states for Exams API loading
  const [examsRes, setExamsRes] = useState<any>(null);
  const [exLoading, setExLoading] = useState(false);

  // Load classrooms once on mount
  useEffect(() => {
    let cancelled = false;
    setClsLoading(true);
    kruApi.getClassrooms()
      .then((res) => {
        if (!cancelled) setClassroomsRes(res);
      })
      .catch((err) => {
        console.error("Error loading classrooms:", err);
      })
      .finally(() => {
        if (!cancelled) setClsLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  // Load exams when appliedCourseId or courseId changes
  const targetCourseId = appliedCourseId || courseId;
  useEffect(() => {
    if (!targetCourseId) {
      setExamsRes(null);
      return;
    }
    let cancelled = false;
    setExLoading(true);
    kruApi.getAssessments(targetCourseId)
      .then((res) => {
        if (!cancelled) setExamsRes(res);
      })
      .catch((err) => {
        console.error("Error loading exams:", err);
      })
      .finally(() => {
        if (!cancelled) setExLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [targetCourseId]);

  const classrooms: string[] = ((classroomsRes as any)?.data?.items || []).map((c: any) => c.name);
  const exams: Array<{ id: string; name: string }> = ((examsRes as any)?.data?.items || []).map((a: any) => ({
    id: a.id,
    name: a.name,
  }));

  // Load cascading options on mount
  useEffect(() => {
    async function loadOptions() {
      try {
        const res = await kruApi.getAcademicContexts();
        const opts = (res as any)?.data?.options || {};
        setContextOptions({
          academic_years: opts.academic_years ?? [],
          semesters: opts.semesters ?? [],
          subject_areas: opts.subject_areas ?? [],
        });
        if (opts.academic_years?.[0]) setYear(opts.academic_years[0]);
        if (opts.semesters?.[0]) setSemester(opts.semesters[0]);
      } catch {
        setContextOptions({ academic_years: [], semesters: [], subject_areas: [] });
      } finally {
        setOptionsLoading(false);
      }
    }
    loadOptions();
  }, []);

  function toggleCls(v: string) {
    setSelClassrooms((p) => p.includes(v) ? p.filter((x) => x !== v) : [...p, v]);
  }
  function toggleExam(v: string) {
    setSelExams((p) => p.includes(v) ? p.filter((x) => x !== v) : [...p, v]);
  }

  async function handleProcess() {
    if (!year || !semester) {
      setFilterError(true);
      setTimeout(() => setFilterError(false), 3000);
      return;
    }
    setFilterError(false);
    setProcLoading(true);
    setProcError(null);

    try {
      const res = await kruApi.getAcademicContexts({
        academic_year: year,
        semester,
        subject_area: subject || undefined,
      });
      const items: Array<{ id: string; name: string }> = (res as any)?.data?.items || [];

      if (items.length === 0) {
        setProcError("ไม่พบข้อมูลที่ตรงกับเงื่อนไขที่เลือก");
        setAppliedCourseId("");
        setAppliedFilter(null);
        return;
      }

      // Auto-select if single, or let user pick via dropdown
      const selected = items[0];
      if (!selected) {
        setProcError("ไม่พบข้อมูลที่ตรงกับเงื่อนไขที่เลือก");
        return;
      }
      setAppliedCourseId(selected.id);
      setAppliedFilter({
        courseId: selected.id,
        year,
        semester,
        subject,
        dimension,
        classrooms: selClassrooms,
        exams: selExams,
      });
      setContextLocked(true);
      setTimeout(() => setContextLocked(false), 4000);
    } catch (err: any) {
      setProcError(err?.message || "โหลดข้อมูลไม่สำเร็จ");
      setAppliedCourseId("");
      setAppliedFilter(null);
    } finally {
      setProcLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <div className="w-full px-4 py-6">

        {/* ── Body: Sidebar + Content ─────────────────────────── */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">

          {/* ── LEFT SIDEBAR ──────────────────────────────────── */}
          <div className="lg:col-span-3 space-y-4">
            <div className="bg-white border rounded-2xl p-4 shadow-sm sticky top-20">

              <p className="text-xs font-semibold text-gray-500 uppercase mb-4 flex items-center gap-2">
                <Filter className="w-3.5 h-3.5" /> ตัวเลือกกรองข้อมูล
              </p>

              {/* Filter Validation Alert */}
              {filterError && (
                <div className="mb-3 bg-red-50 border border-red-300 rounded-xl p-3 flex items-start gap-2 animate-pulse">
                  <AlertTriangle className="w-4 h-4 text-red-500 shrink-0 mt-0.5" />
                  <p className="text-xs font-semibold text-red-700">
                    กรุณาเลือก ปีการศึกษา และ ภาคเรียน ก่อนประมวลผล
                  </p>
                </div>
              )}

              {/* Context Lock Badge */}
              {contextLocked && (
                <div className="mb-3 bg-green-50 border border-green-200 rounded-xl p-2 text-center">
                  <div className="text-xs font-semibold text-green-700">✓ ล็อกข้อมูลแล้ว</div>
                  <div className="text-xs text-green-500 mt-0.5">{year} เทอม {semester} · {selClassrooms.length} ห้อง</div>
                </div>
              )}

              {/* Subject */}
              <div className="mb-3">
                <label className="text-xs font-semibold text-gray-700 mb-1.5 block">กลุ่มสาระ</label>
                <select
                  value={subject}
                  onChange={(e) => setSubject(e.target.value)}
                  disabled={optionsLoading || contextOptions.subject_areas.length === 0}
                  className="w-full border border-gray-200 rounded-xl px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-300 outline-none bg-white disabled:bg-gray-100 disabled:text-gray-400"
                >
                  <option value="">ทั้งหมด</option>
                  {contextOptions.subject_areas.map((s) => (
                    <option key={s} value={s}>{SUBJECT_TH[s] || s}</option>
                  ))}
                </select>
              </div>

              {/* Year + Term */}
              <div className="grid grid-cols-2 gap-2 mb-3">
                <div>
                  <label className="text-xs font-semibold text-gray-700 mb-1.5 flex items-center gap-1">
                    <span className="w-1.5 h-1.5 rounded-full bg-red-500 inline-block" /> ปีการศึกษา *
                  </label>
                  <select
                    value={year}
                    onChange={(e) => setYear(e.target.value)}
                    disabled={optionsLoading || contextOptions.academic_years.length === 0}
                    className={cn(
                      "w-full border rounded-xl px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-300 outline-none bg-white disabled:bg-gray-100 disabled:text-gray-400",
                      filterError ? "border-red-400" : "border-gray-200"
                    )}
                  >
                    {optionsLoading ? (
                      <option>กำลังโหลด...</option>
                    ) : contextOptions.academic_years.length === 0 ? (
                      <option disabled>ไม่มีข้อมูลในระบบ</option>
                    ) : (
                      contextOptions.academic_years.map((y) => (
                        <option key={y} value={y}>{y}</option>
                      ))
                    )}
                  </select>
                </div>
                <div>
                  <label className="text-xs font-semibold text-gray-700 mb-1.5 flex items-center gap-1">
                    <span className="w-1.5 h-1.5 rounded-full bg-red-500 inline-block" /> ภาคเรียน *
                  </label>
                  <select
                    value={semester}
                    onChange={(e) => setSemester(e.target.value)}
                    disabled={optionsLoading || contextOptions.semesters.length === 0}
                    className={cn(
                      "w-full border rounded-xl px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-300 outline-none bg-white disabled:bg-gray-100 disabled:text-gray-400",
                      filterError ? "border-red-400" : "border-gray-200"
                    )}
                  >
                    {optionsLoading ? (
                      <option>กำลังโหลด...</option>
                    ) : contextOptions.semesters.length === 0 ? (
                      <option disabled>ไม่มีข้อมูลในระบบ</option>
                    ) : (
                      contextOptions.semesters.map((s) => (
                        <option key={s} value={s}>ภาค {s}</option>
                      ))
                    )}
                  </select>
                </div>
              </div>

              {/* Dimension */}
              <div className="mb-3">
                <label className="text-xs font-semibold text-gray-700 mb-1.5 block">มิติการวิเคราะห์</label>
                <select
                  value={dimension}
                  onChange={(e) => setDimension(e.target.value)}
                  className="w-full border border-gray-200 rounded-xl px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-300 outline-none bg-white"
                >
                  <option value="รายห้องเรียน">รายห้องเรียน</option>
                  <option value="รายบุคคล">รายบุคคล</option>
                  <option value="รายระดับชั้น">รายระดับชั้น</option>
                </select>
              </div>

              {/* Classroom Accordion */}
              <div className="mb-2 border border-gray-200 rounded-xl overflow-hidden">
                <button
                  onClick={() => setClsOpen((v) => !v)}
                  className="w-full flex items-center justify-between px-3 py-2.5 bg-gray-50 hover:bg-gray-100 transition-colors text-left"
                >
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-semibold text-gray-700">ห้องเรียน</span>
                    <span className="bg-blue-100 text-blue-700 text-xs px-2 py-0.5 rounded-full font-medium">{selClassrooms.length} เลือก</span>
                  </div>
                  {clsOpen ? <ChevronUp className="w-3.5 h-3.5 text-gray-400" /> : <ChevronDown className="w-3.5 h-3.5 text-gray-400" />}
                </button>
                <div className="px-3 py-2 bg-white border-t border-gray-100 flex flex-wrap gap-1">
                  {selClassrooms.map((c) => <Tag key={c} label={c} onRemove={() => toggleCls(c)} />)}
                  {selClassrooms.length === 0 && <span className="text-xs text-gray-400 italic">ยังไม่เลือก</span>}
                </div>
                {clsOpen && (
                  <div className="px-3 py-2 bg-white border-t border-gray-100 space-y-1 max-h-36 overflow-y-auto">
                    {clsLoading && !classroomsRes ? (
                      <div className="flex items-center gap-2 text-gray-400 text-sm py-2">
                        <Loader2 className="w-3.5 h-3.5 animate-spin" /> กำลังโหลด...
                      </div>
                    ) : (
                      classrooms.map((c) => (
                        <label key={c} className="flex items-center gap-2 cursor-pointer hover:bg-gray-50 px-2 py-1 rounded transition-colors">
                          <input type="checkbox" checked={selClassrooms.includes(c)} onChange={() => toggleCls(c)} className="w-3.5 h-3.5 accent-indigo-600 rounded" />
                          <span className="text-sm text-gray-700">{c}</span>
                        </label>
                      ))
                    )}
                    {!clsLoading && classrooms.length === 0 && (
                      <span className="text-xs text-gray-400 italic py-2 block">ไม่มีข้อมูลห้องเรียน</span>
                    )}
                  </div>
                )}
              </div>

              {/* Exam Accordion */}
              <div className="mb-4 border border-gray-200 rounded-xl overflow-hidden">
                <button
                  onClick={() => setExamOpen((v) => !v)}
                  className="w-full flex items-center justify-between px-3 py-2.5 bg-gray-50 hover:bg-gray-100 transition-colors text-left"
                >
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-semibold text-gray-700">ชุดข้อสอบ</span>
                    <span className="bg-blue-100 text-blue-700 text-xs px-2 py-0.5 rounded-full font-medium">{selExams.length} เลือก</span>
                  </div>
                  {examOpen ? <ChevronUp className="w-3.5 h-3.5 text-gray-400" /> : <ChevronDown className="w-3.5 h-3.5 text-gray-400" />}
                </button>
                <div className="px-3 py-2 bg-white border-t border-gray-100 flex flex-wrap gap-1">
                  {selExams.map((id) => {
                    const ex = exams.find((e) => e.id === id);
                    return ex ? <Tag key={id} label={ex.name} onRemove={() => toggleExam(id)} /> : null;
                  })}
                  {selExams.length === 0 && <span className="text-xs text-gray-400 italic">ยังไม่เลือก</span>}
                </div>
                {examOpen && (
                  <div className="px-3 py-2 bg-white border-t border-gray-100 space-y-1 max-h-36 overflow-y-auto">
                    {exLoading && !examsRes ? (
                      <div className="flex items-center gap-2 text-gray-400 text-sm py-2">
                        <Loader2 className="w-3.5 h-3.5 animate-spin" /> กำลังโหลด...
                      </div>
                    ) : (
                      exams.map((ex) => (
                        <label key={ex.id} className="flex items-center gap-2 cursor-pointer hover:bg-gray-50 px-2 py-1 rounded transition-colors">
                          <input type="checkbox" checked={selExams.includes(ex.id)} onChange={() => toggleExam(ex.id)} className="w-3.5 h-3.5 accent-indigo-600 rounded" />
                          <span className="text-sm text-gray-700 truncate">{ex.name}</span>
                        </label>
                      ))
                    )}
                    {!exLoading && exams.length === 0 && (
                      <span className="text-xs text-gray-400 italic py-2 block">ไม่มีข้อมูลชุดข้อสอบ</span>
                    )}
                  </div>
                )}
              </div>

              {/* Empty DB banner */}
              {!optionsLoading && contextOptions.academic_years.length === 0 && (
                <div className="mb-3 bg-amber-50 border border-amber-300 rounded-xl p-3 flex items-start gap-2">
                  <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
                  <p className="text-xs text-amber-800 leading-relaxed">
                    ยังไม่มีข้อมูลบริบทการเรียนในระบบ<br />
                    กรุณาสร้างข้อมูลก่อนใช้งาน
                  </p>
                </div>
              )}

              {/* Process Button */}
              <button
                onClick={handleProcess}
                disabled={procLoading || optionsLoading || contextOptions.academic_years.length === 0}
                className="w-full bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-700 hover:to-purple-700 disabled:opacity-60 text-white font-bold text-sm py-3 rounded-xl flex items-center justify-center gap-2 transition-all shadow-md"
              >
                {procLoading ? (
                  <><Loader2 className="w-4 h-4 animate-spin" /> กำลังโหลด…</>
                ) : (
                  <><BarChart2 className="w-4 h-4" /> ▶ ประมวลผล</>
                )}
              </button>

              {/* No data / error */}
              {procError && (
                <div className="mt-3 bg-amber-50 border border-amber-200 rounded-xl p-3 flex items-start gap-2">
                  <SearchX className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
                  <p className="text-xs font-semibold text-amber-700">{procError}</p>
                </div>
              )}

              {/* Applied context summary */}
              {appliedFilter && (
                <div className="mt-3 bg-blue-50 border border-blue-200 rounded-xl p-3">
                  <div className="flex items-center gap-1.5 mb-1">
                    <CheckCircle2 className="w-3.5 h-3.5 text-blue-600" />
                    <span className="text-xs font-semibold text-blue-700">ชุดข้อมูลที่เลือก</span>
                  </div>
                  <p className="text-xs text-blue-600 font-mono truncate">{appliedFilter.courseId}</p>
                </div>
              )}

              <hr className="my-4 border-gray-100" />

              {/* Quick Stats */}
              <p className="text-xs font-semibold text-gray-500 uppercase mb-3">📋 สถิติภาพรวม</p>
              <div className="space-y-2 mb-4">
                {[
                  { label: "วิชาเรียนที่เลือก", value: appliedFilter ? "1" : "0" },
                  { label: "ห้องเรียนที่เลือก",  value: String(selClassrooms.length) },
                  { label: "ชุดข้อสอบที่เลือก",  value: String(selExams.length) },
                  { label: "ปีการศึกษา",         value: `${year} ภาค ${semester}`, hi: true },
                ].map((s) => (
                  <div key={s.label} className="flex items-center justify-between">
                    <span className="text-xs text-gray-500">{s.label}</span>
                    <span className={cn("text-xs font-bold", s.hi ? "text-emerald-600" : "text-gray-700")}>{s.value}</span>
                  </div>
                ))}
              </div>

            </div>
          </div>

          {/* ── MAIN CONTENT ──────────────────────────────────── */}
          <div className="lg:col-span-9">
            {!appliedCourseId && !procLoading && (
              <div className="flex flex-col items-center justify-center py-20 text-gray-400">
                <Filter className="w-12 h-12 mb-3 opacity-30" />
                <p className="text-sm font-medium">เลือกเงื่อนไขแล้วกด "ประมวลผล" เพื่อดูข้อมูล</p>
              </div>
            )}
            {appliedCourseId && tab === "lesson-plan"      && <TabLessonPlan     courseId={appliedCourseId} filter={appliedFilter} />}
            {appliedCourseId && tab === "assessment"       && <TabAssessment      courseId={appliedCourseId} filter={appliedFilter} />}
            {appliedCourseId && tab === "student-learning" && <TabStudentLearning courseId={appliedCourseId} filter={appliedFilter} />}
            {appliedCourseId && tab === "sro-hub"          && <TabSROHub          courseId={appliedCourseId} filter={appliedFilter} />}
            {appliedCourseId && tab === "db-dashboard"     && <TabDbDashboard     courseId={appliedCourseId} filter={appliedFilter} />}
            {appliedCourseId && tab === "ai-workspace"     && <TabAiWorkspace     filter={appliedFilter} />}
            {appliedCourseId && tab === "ai-sro-report"    && <TabAiSroReport     filter={appliedFilter} />}
          </div>

        </div>
      </div>
    </div>
  );
}
