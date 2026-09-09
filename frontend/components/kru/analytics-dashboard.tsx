"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { Filter, Loader2 } from "lucide-react";
import { kruApi } from "@/lib/kru-api";
import { loadCoursesWithFallback } from "@/lib/course-source";
import { SidebarFilter } from "./sidebar-filter";
import { OverviewDashboard } from "./overview-dashboard";
import { SingleFactorAnalysis } from "./single-factor-analysis";
import { MultiFactorAnalysis } from "./multi-factor-analysis";
import { AIAnalysis } from "./ai-analysis";
import { TabDataBrowser } from "./tabs/tab-data-browser";

export type AnalyticsTab = "overview" | "data-browser" | "single-factor" | "multi-factor" | "ai-analysis";

export type DataBrowserView = "classrooms" | "students" | "lesson-plans" | "assessment-items" | "report-cards";

// ── Shared filter context ──
export interface FilterContext {
  courseId: string;
  year: string;
  semester: string;
  subject: string;
  dimension: string;
  classrooms: string[];
  exams: string[];
  refreshKey: number;
}

// ── Main Component ────────────────────────────────────────────────────────
interface AnalyticsDashboardProps {
  courseId: string;
  activeTab?: AnalyticsTab;
  activeSub?: string;
  initialClassroomId?: string;
}

export function AnalyticsDashboard({ courseId, activeTab: initialTab = "overview", activeSub, initialClassroomId }: AnalyticsDashboardProps) {
  const router = useRouter();
  const [tab, setTab] = useState<AnalyticsTab>(initialTab);
  const [subTab, setSubTab] = useState<string>(activeSub || "");
  const [isSidebarOpen, setIsSidebarOpen] = useState(false);

  // Sync tab state with URL changes
  useEffect(() => {
    setTab(initialTab);
  }, [initialTab]);

  useEffect(() => {
    setSubTab(activeSub || "");
  }, [activeSub]);

  const [selClassrooms, setSelClassrooms] = useState<string[]>([]);
  const [selExams, setSelExams]           = useState<string[]>([]);
  const [clsOpen, setClsOpen]             = useState(false);
  const [examOpen, setExamOpen]           = useState(false);
  const [year, setYear]                   = useState("2567");
  const [semester, setSemester]           = useState("1");
  const [subject, setSubject]             = useState("");
  const [dimension, setDimension]         = useState("classroom");
  const [filterError, setFilterError]     = useState(false);
  const [contextLocked, setContextLocked] = useState(false);

  // Applied filter snapshot (sent to tabs)
  const [appliedCourseId, setAppliedCourseId] = useState<string>("");
  const [appliedFilter, setAppliedFilter]     = useState<FilterContext | null>(null);
  const [procLoading, setProcLoading]         = useState(false);
  const [procError, setProcError]             = useState<string | null>(null);
  const [refreshKey, setRefreshKey]           = useState(0);

  // Context options from API (year/subject lists)
  const [contextOptions, setContextOptions]   = useState<{ academic_years: string[]; semesters: string[]; subject_areas: string[] }>({ academic_years: [], semesters: [], subject_areas: [] });
  const [optionsLoading, setOptionsLoading]   = useState(true);

  // Local states for Classrooms API loading
  const [classroomsRes, setClassroomsRes] = useState<any>(null);
  const [clsLoading, setClsLoading] = useState(true);

  // Local states for Exams API loading (ExamBatches, not individual items)
  const [examsRes, setExamsRes] = useState<any>(null);
  const [exLoading, setExLoading] = useState(false);

  // Course/Lesson Plan selector (cascading from year+semester+subject)
  const [selectedCourseId, setSelectedCourseId] = useState<string>(courseId || "");
  const [courseOptions, setCourseOptions] = useState<Array<{ id: string; name: string }>>([]);
  const [coursesLoading, setCoursesLoading] = useState(false);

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

  // Load courses when year/semester/subject changes — classrooms first,
  // academic_contexts fallback (audit C2.11). The primary student-creation
  // flow writes to `classrooms`, so reading only academic_contexts left the
  // analytics dashboard unable to select any course in production.
  useEffect(() => {
    if (!year || !semester) { setCourseOptions([]); setSelectedCourseId(""); return; }
    let cancelled = false;
    setCoursesLoading(true);
    loadCoursesWithFallback({ academic_year: year, semester, subject_area: subject || undefined })
      .then((items) => {
        if (!cancelled) {
          const courseOpts: Array<{ id: string; name: string }> = items.map((c) => ({
            id: c.id,
            name: c.name,
          }));
          setCourseOptions(courseOpts);
          if (courseOpts.length > 0) {
            const currentInList = courseOpts.find(item => item.id === selectedCourseId);
            if (!currentInList) {
              setSelectedCourseId(courseOpts[0]?.id || "");
            }
          } else {
            setSelectedCourseId("");
          }
        }
      })
      .catch(() => { if (!cancelled) setCourseOptions([]); })
      .finally(() => { if (!cancelled) setCoursesLoading(false); });
    return () => { cancelled = true; };
  }, [year, semester, subject]);

  // Load exam batches when selectedCourseId changes
  useEffect(() => {
    let cancelled = false;
    setExLoading(true);
    kruApi.getExamBatches(selectedCourseId || undefined)
      .then((res) => {
        if (!cancelled) setExamsRes(res);
      })
      .catch((err) => {
        console.error("Error loading exam batches:", err);
      })
      .finally(() => {
        if (!cancelled) setExLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [selectedCourseId]);

  // BUG-16/17 fix: Reset exam selection when subject or course changes
  useEffect(() => {
    setSelExams([]);
  }, [subject, selectedCourseId]);

  const classrooms: string[] = ((classroomsRes as any)?.data?.items || []).map((c: any) => c.name);
  const exams: Array<{ id: string; name: string }> = ((examsRes as any)?.data?.items || []).map((b: any) => ({
    id: b.id,
    name: `${b.source_filename || "ชุดข้อสอบ"} (${b.total_items_extracted || 0} ข้อ)`,
  }));

  // Load cascading options on mount — classrooms first, academic_contexts
  // fallback (audit C2.11). Derive options from whichever source returns data.
  useEffect(() => {
    async function loadOptions() {
      try {
        // Try classrooms first; derive options from items if backend doesn't
        // return an `options` block for classrooms.
        let opts: any = null;
        try {
          const res = await kruApi.getClassrooms();
          const items = (res as any)?.data?.items || [];
          if (items.length > 0) {
            const years = Array.from(new Set(items.map((c: any) => c.academic_year).filter(Boolean))) as string[];
            const sems = Array.from(new Set(items.map((c: any) => c.semester).filter(Boolean))) as string[];
            const subs = Array.from(new Set(items.map((c: any) => c.subject_area).filter(Boolean))) as string[];
            opts = {
              academic_years: years,
              semesters: sems.length > 0 ? sems : ["1", "2"],
              subject_areas: subs,
            };
          }
        } catch {
          // fall through to academic_contexts
        }
        if (!opts) {
          const acRes = await kruApi.getAcademicContexts();
          opts = (acRes as any)?.data?.options || {};
        }
        setContextOptions({
          academic_years: opts.academic_years ?? [],
          semesters: opts.semesters ?? [],
          subject_areas: opts.subject_areas ?? [],
        });
        if (opts.academic_years?.[0]) setYear(opts.academic_years[0]);
        if (opts.semesters?.[0]) setSemester(opts.semesters[0]);
      } catch (err) {
        console.error("[Analytics] Failed to load context options:", err);
        setContextOptions({ academic_years: [], semesters: [], subject_areas: [] });
      } finally {
        setOptionsLoading(false);
      }
    }
    loadOptions();
  }, []);

  // ── Reactive Refresh & Auto-initialization of Course Context ──
  // Auto-apply filter when a course is selected but not yet applied.
  // For overview/data-browser, always auto-apply (they don't need explicit "process").
  // For analysis tabs, auto-apply only if no filter has been applied yet (e.g. direct URL navigation).
  useEffect(() => {
    if (selectedCourseId && (!appliedCourseId || tab === "overview" || tab === "data-browser")) {
      setAppliedCourseId(selectedCourseId);
      setAppliedFilter({
        courseId: selectedCourseId,
        year,
        semester,
        subject,
        dimension,
        classrooms: selClassrooms,
        exams: selExams,
        refreshKey,
      });
    }
  }, [tab, selectedCourseId, year, semester, subject, dimension, selClassrooms, selExams, appliedCourseId, refreshKey]);

  const handleTabChange = (newTab: AnalyticsTab, newSub?: string) => {
    setTab(newTab);
    let defaultSub = "";
    if (newTab === "single-factor") defaultSub = "lesson";
    else if (newTab === "multi-factor") defaultSub = "overview";
    else if (newTab === "ai-analysis") defaultSub = "summary";
    else if (newTab === "data-browser") defaultSub = "classrooms";

    const finalSub = newSub !== undefined ? newSub : defaultSub;
    setSubTab(finalSub);

    // Sync URL search parameters
    const params = new URLSearchParams(window.location.search);
    params.set("tab", newTab);
    if (finalSub) {
      params.set("sub", finalSub);
    } else {
      params.delete("sub");
    }
    router.push(`/plugins/kru/analytics?${params.toString()}`);
    setIsSidebarOpen(false); // Close sidebar on mobile selection click
  };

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
    if (!selectedCourseId) {
      setProcError("กรุณาเลือกวิชา/แผนการสอนก่อนประมวลผล");
      return;
    }
    setFilterError(false);
    setProcLoading(true);
    setProcError(null);

    try {
      const newKey = refreshKey + 1;
      setRefreshKey(newKey);
      setAppliedCourseId(selectedCourseId);
      setAppliedFilter({
        courseId: selectedCourseId,
        year,
        semester,
        subject,
        dimension,
        classrooms: selClassrooms,
        exams: selExams,
        refreshKey: newKey,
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
    <div className="min-h-screen bg-muted/30">
      <div className="w-full px-4 py-6">

        {/* ── Body: Sidebar + Content ─────────────────────────── */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 w-full items-start">

          {/* ── LEFT SIDEBAR ──────────────────────────────────── */}
          <SidebarFilter
            tab={tab}
            year={year}
            semester={semester}
            subject={subject}
            dimension={dimension}
            selClassrooms={selClassrooms}
            selExams={selExams}
            clsOpen={clsOpen}
            examOpen={examOpen}
            filterError={filterError}
            contextLocked={contextLocked}
            selectedCourseId={selectedCourseId}
            onYearChange={setYear}
            onSemesterChange={setSemester}
            onSubjectChange={setSubject}
            onCourseChange={setSelectedCourseId}
            onDimensionChange={setDimension}
            onToggleCls={toggleCls}
            onToggleExam={toggleExam}
            onClsOpenChange={setClsOpen}
            onExamOpenChange={setExamOpen}
            contextOptions={contextOptions}
            optionsLoading={optionsLoading}
            classrooms={classrooms}
            clsLoading={clsLoading}
            classroomsRes={classroomsRes}
            exams={exams}
            exLoading={exLoading}
            examsRes={examsRes}
            courseOptions={courseOptions}
            coursesLoading={coursesLoading}
            procLoading={procLoading}
            procError={procError}
            appliedFilter={appliedFilter}
            onProcess={handleProcess}
            isMobileOpen={isSidebarOpen}
            onMobileClose={() => setIsSidebarOpen(false)}
          />

          {/* ── MAIN CONTENT ──────────────────────────────────── */}
          <div className="lg:col-span-9">
            {/* Mobile Header Toggle */}
            <div className="lg:hidden flex items-center justify-between bg-card border border-border p-4 rounded-2xl mb-4 shadow-sm">
              <span className="font-bold text-foreground text-sm">📊 แดชบอร์ดวิเคราะห์สถิติ</span>
              <button
                onClick={() => setIsSidebarOpen(true)}
                className="p-2 border border-indigo-200 dark:border-indigo-800 rounded-xl hover:bg-indigo-50 dark:hover:bg-indigo-950/40 transition-colors flex items-center gap-1.5 text-xs text-indigo-700 dark:text-indigo-400 font-bold"
              >
                <Filter className="w-3.5 h-3.5" />
                ตัวกรองสถิติ
              </button>
            </div>

            {/* Overview — always visible, no filter required */}
            {tab === "overview" && (
              <OverviewDashboard
                courseId={appliedCourseId || courseId || selectedCourseId}
                filter={appliedFilter}
                onNavigate={(view) => handleTabChange(view as AnalyticsTab)}
              />
            )}

            {/* Data Browser — always visible, respects active course context */}
            {tab === "data-browser" && (
              <TabDataBrowser
                courseId={appliedCourseId || courseId || selectedCourseId}
                filter={appliedFilter}
                view={(subTab as DataBrowserView) || "classrooms"}
                initialClassroomId={initialClassroomId}
              />
            )}

            {/* Analysis tabs — require applied filter */}
            {tab !== "overview" && tab !== "data-browser" && !appliedCourseId && !procLoading && (
              <div className="flex flex-col items-center justify-center py-20 text-muted-foreground bg-card border border-border rounded-2xl shadow-sm">
                <Filter className="w-12 h-12 mb-3 opacity-30 text-indigo-500" />
                <p className="text-sm font-medium">กรุณาเลือกวิชาและห้องเรียนในตัวกรองด้านซ้าย แล้วกดปุ่ม "▶ ประมวลผล"</p>
              </div>
            )}
            {appliedCourseId && tab === "single-factor" && (
              <SingleFactorAnalysis key={`sf-${appliedFilter?.refreshKey ?? 0}`} courseId={appliedCourseId} filter={appliedFilter} subTab={subTab} />
            )}
            {appliedCourseId && tab === "multi-factor" && (
              <MultiFactorAnalysis courseId={appliedCourseId} filter={appliedFilter} subTab={subTab} />
            )}
            {appliedCourseId && tab === "ai-analysis" && (
              <AIAnalysis courseId={appliedCourseId} filter={appliedFilter} subTab={subTab} />
            )}
          </div>

        </div>
      </div>
    </div>
  );
}
