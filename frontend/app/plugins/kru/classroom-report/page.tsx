"use client";

import { useState, Suspense, useEffect } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import { ArrowLeft, Printer, RefreshCw, Zap, ChevronDown, ChevronUp, AlertTriangle, BarChart2, FileText, Filter } from "lucide-react";
import { cn } from "@/lib/utils";


const PERF_LABEL: Record<string, string> = {
  excellent: "ดีเยี่ยม", good: "ดี", satisfactory: "พอใช้",
  needs_improvement: "ต้องปรับปรุง", unsatisfactory: "ไม่ผ่าน",
};
const PERF_CLS: Record<string, string> = {
  excellent: "bg-emerald-100 text-emerald-700 border-emerald-200",
  good: "bg-blue-100 text-blue-700 border-blue-200",
  satisfactory: "bg-amber-100 text-amber-700 border-amber-200",
  needs_improvement: "bg-red-100 text-red-700 border-red-200",
  unsatisfactory: "bg-red-200 text-red-800 border-red-300",
};

type CacheState = "none" | "fresh" | "stale";

// ── Component ──────────────────────────────────────────────────
function ClassroomReportPageContent({ classroom }: { classroom: string }) {
  const router = useRouter();

  const [cacheState, setCacheState] = useState<CacheState>("fresh");
  const [generating, setGenerating] = useState(false);
  const [notes, setNotes] = useState<Record<string, string>>({});
  const [savedNotes, setSavedNotes] = useState<Record<string, boolean>>({});

  // Filter states
  const [selClassrooms, setSelClassrooms] = useState<string[]>([]);
  const [selExams, setSelExams]           = useState<string[]>([]);
  const [clsOpen, setClsOpen]             = useState(false);
  const [examOpen, setExamOpen]           = useState(false);
  const [reportCls, setReportCls]         = useState("ม.1/1");
  const [year, setYear]                   = useState("2567");
  const [semester, setSemester]           = useState("1");
  const [filterError, setFilterError]     = useState(false);
  const [contextLocked, setContextLocked] = useState(false);

  const [classrooms, setClassrooms] = useState<string[]>([]);
  const [exams, setExams] = useState<{id: string; name: string}[]>([]);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [classroomData, setClassroomData] = useState<any>(null);

  const avgScore = classroomData ? Math.round(classroomData.students?.reduce((s: number, x: any) => s + x.percentage, 0) / classroomData.students?.length || 0) : 0;
  const passCount = classroomData ? classroomData.students?.filter((s: any) => s.percentage >= 60).length || 0 : 0;
  const riskCount = classroomData ? classroomData.students?.filter((s: any) => s.level === "needs_improvement" || s.level === "unsatisfactory").length || 0 : 0;

  // Fetch classroom data from backend API
  useEffect(() => {
    async function fetchClassroomData() {
      try {
        setLoading(true);
        setError(null);
        
        const token = localStorage.getItem("access_token");
        if (!token) {
          throw new Error("No JWT token found");
        }

        const response = await fetch(
          `/api/v1/student-performances/stats?classroom_token=${classroom}&academic_year=${year}`,
          {
            headers: {
              "Authorization": `Bearer ${token}`,
              "Content-Type": "application/json",
            },
          }
        );

        if (!response.ok) {
          throw new Error(`Failed to fetch data: ${response.status}`);
        }

        const data = await response.json();
        setClassroomData(data);
        
        // Set classrooms and exams from API response if available
        if (data.available_classrooms) {
          setClassrooms(data.available_classrooms);
        }
        if (data.available_exams) {
          setExams(data.available_exams);
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load data");
        console.error("Error fetching classroom data:", err);
      } finally {
        setLoading(false);
      }
    }

    fetchClassroomData();
  }, [classroom, year]);

  function handleGenerate() {
    setGenerating(true);
    setTimeout(() => { setGenerating(false); setCacheState("fresh"); }, 2000);
  }

  function saveNote(id: string) {
    setSavedNotes((p) => ({ ...p, [id]: true }));
    setTimeout(() => setSavedNotes((p) => ({ ...p, [id]: false })), 1800);
  }

  function toggleCls(v: string) {
    setSelClassrooms((p) => p.includes(v) ? p.filter((x) => x !== v) : [...p, v]);
  }
  function toggleExam(v: string) {
    setSelExams((p) => p.includes(v) ? p.filter((x) => x !== v) : [...p, v]);
  }

  function handleProcess() {
    if (!year || !semester) {
      setFilterError(true);
      setTimeout(() => setFilterError(false), 3000);
      return;
    }
    setFilterError(false);
    setContextLocked(true);
    setTimeout(() => setContextLocked(false), 4000);
  }

  function Tag({ label, onRemove }: { label: string; onRemove: () => void }) {
    return (
      <span className="inline-flex items-center gap-1 bg-blue-50 text-blue-700 text-xs px-2 py-1 rounded-md border border-blue-200">
        {label}
        <button onClick={onRemove} className="hover:text-blue-900 leading-none">×</button>
      </span>
    );
  }

  // ── AI Cache Banner ──────────────────────────────────────────
  const bannerConfig = {
    none:  { bg: "bg-blue-50 border-blue-200",     iconBg: "bg-blue-500",   title: "ยังไม่มีรายงาน AI สำหรับห้องเรียนนี้",        titleCls: "text-blue-800",   desc: "กด \"สร้างรายงาน AI\" เพื่อให้ AI วิเคราะห์ข้อมูล SRO",  descCls: "text-blue-600",   btnCls: "bg-blue-600 hover:bg-blue-700",    btnLabel: "สร้างรายงาน AI" },
    fresh: { bg: "bg-emerald-50 border-emerald-200", iconBg: "bg-emerald-500", title: "รายงาน AI (ข้อมูลล่าสุด)",                    titleCls: "text-emerald-800", desc: "สร้างเมื่อ 2 วันที่แล้ว — ข้อมูลยังไม่เปลี่ยนแปลง",     descCls: "text-emerald-600", btnCls: "bg-emerald-600 hover:bg-emerald-700", btnLabel: "Re-generate" },
    stale: { bg: "bg-amber-50 border-amber-300",    iconBg: "bg-amber-500",  title: "⚠️ ข้อมูลเปลี่ยนแปลงหลังจากสร้างรายงาน",   titleCls: "text-amber-800",  desc: "คะแนนหรือบันทึกครูถูกแก้ไข — แนะนำให้ Re-generate", descCls: "text-amber-600",  btnCls: "bg-amber-600 hover:bg-amber-700",   btnLabel: "สร้างใหม่ (Re-generate)" },
  }[cacheState];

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
                <select className="w-full border border-gray-200 rounded-xl px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-300 outline-none bg-white">
                  <option>ทั้งหมด</option>
                  {classroomData?.available_subjects?.map((subj: string) => (
                    <option key={subj}>{subj}</option>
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
                    className={cn(
                      "w-full border rounded-xl px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-300 outline-none bg-white",
                      filterError ? "border-red-400" : "border-gray-200"
                    )}
                  >
                    {classroomData?.available_years?.map((y: string) => (
                      <option key={y} value={y}>{y}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="text-xs font-semibold text-gray-700 mb-1.5 flex items-center gap-1">
                    <span className="w-1.5 h-1.5 rounded-full bg-red-500 inline-block" /> ภาคเรียน *
                  </label>
                  <select
                    value={semester}
                    onChange={(e) => setSemester(e.target.value)}
                    className={cn(
                      "w-full border rounded-xl px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-300 outline-none bg-white",
                      filterError ? "border-red-400" : "border-gray-200"
                    )}
                  >
                    <option value="1">ภาค 1</option>
                    <option value="2">ภาค 2</option>
                  </select>
                </div>
              </div>

              {/* Dimension */}
              <div className="mb-3">
                <label className="text-xs font-semibold text-gray-700 mb-1.5 block">มิติการวิเคราะห์</label>
                <select className="w-full border border-gray-200 rounded-xl px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-300 outline-none bg-white">
                  <option>รายห้องเรียน</option>
                  <option>รายบุคคล</option>
                  <option>รายระดับชั้น</option>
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
                    {classrooms.map((c: string) => (
                      <label key={c} className="flex items-center gap-2 cursor-pointer hover:bg-gray-50 px-2 py-1 rounded transition-colors">
                        <input type="checkbox" checked={selClassrooms.includes(c)} onChange={() => toggleCls(c)} className="w-3.5 h-3.5 accent-indigo-600 rounded" />
                        <span className="text-sm text-gray-700">{c}</span>
                      </label>
                    ))}
                  </div>
                )}
              </div>

              {/* Exam Accordion */}
              <div className="mb-4 border border-gray-200 rounded-xl overflow-hidden">
                <button
                  onClick={() => setExamOpen((v) => !v)}
                  className="w-full flex items-center justify-between px-3 py-2.5 bg-muted hover:bg-muted/80 transition-colors text-left"
                >
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-semibold text-foreground">ชุดข้อสอบ</span>
                    <span className="bg-primary/10 text-primary text-xs px-2 py-0.5 rounded-full font-medium">{selExams.length} เลือก</span>
                  </div>
                  {examOpen ? <ChevronUp className="w-3.5 h-3.5 text-muted-foreground" /> : <ChevronDown className="w-3.5 h-3.5 text-muted-foreground" />}
                </button>
                <div className="px-3 py-2 bg-background border-t border-input flex flex-wrap gap-1">
                  {selExams.map((id) => {
                    const ex = exams.find((e: any) => e.id === id);
                    return ex ? <Tag key={id} label={ex.name} onRemove={() => toggleExam(id)} /> : null;
                  })}
                  {selExams.length === 0 && <span className="text-xs text-muted-foreground italic">ยังไม่เลือก</span>}
                </div>
                {examOpen && (
                  <div className="px-3 py-2 bg-background border-t border-input space-y-1 max-h-36 overflow-y-auto">
                    {exams.map((ex: any) => (
                      <label key={ex.id} className="flex items-center gap-2 cursor-pointer hover:bg-accent px-2 py-1 rounded transition-colors">
                        <input type="checkbox" checked={selExams.includes(ex.id)} onChange={() => toggleExam(ex.id)} className="w-3.5 h-3.5 accent-primary rounded" />
                        <span className="text-sm text-foreground truncate">{ex.name}</span>
                      </label>
                    ))}
                  </div>
                )}
              </div>

              {/* Process Button */}
              <button
                onClick={handleProcess}
                className="w-full bg-primary hover:bg-primary/90 text-primary-foreground font-bold text-sm py-3 rounded-xl flex items-center justify-center gap-2 transition-all shadow-sm"
              >
                <BarChart2 className="w-4 h-4" /> ▶ ประมวลผล
              </button>

              <hr className="my-4 border-border" />

            </div>
          </div>

          {/* ── MAIN CONTENT ──────────────────────────────────── */}
          <div className="lg:col-span-9">
            <div className="max-w-4xl mx-auto">

        {/* ── Loading State ── */}
        {loading && (
          <div className="space-y-6">
            <div className="bg-card border border-border rounded-xl p-5">
              <div className="h-6 bg-muted rounded w-1/3 mb-4 animate-pulse"></div>
              <div className="grid grid-cols-4 gap-4">
                {[1, 2, 3, 4].map((i) => (
                  <div key={i} className="text-center">
                    <div className="h-4 bg-muted rounded w-16 mx-auto mb-2 animate-pulse"></div>
                    <div className="h-8 bg-muted rounded w-12 mx-auto animate-pulse"></div>
                  </div>
                ))}
              </div>
            </div>
            <div className="bg-card border border-border rounded-xl p-5">
              <div className="h-4 bg-muted rounded w-1/4 mb-3 animate-pulse"></div>
              <div className="flex gap-2">
                {[1, 2, 3, 4, 5, 6].map((i) => (
                  <div key={i} className="h-8 bg-muted rounded w-24 animate-pulse"></div>
                ))}
              </div>
            </div>
            {[1, 2, 3].map((i) => (
              <div key={i} className="bg-card border border-border rounded-xl p-5">
                <div className="h-6 bg-muted rounded w-1/2 mb-4 animate-pulse"></div>
                <div className="h-4 bg-muted rounded w-full mb-2 animate-pulse"></div>
                <div className="h-4 bg-muted rounded w-3/4 animate-pulse"></div>
              </div>
            ))}
          </div>
        )}

        {/* ── Error State ── */}
        {error && (
          <div className="bg-destructive/10 border border-destructive/20 rounded-xl p-6 text-center">
            <AlertTriangle className="w-12 h-12 text-destructive mx-auto mb-3" />
            <p className="text-lg font-semibold text-destructive mb-2">ไม่สามารถโหลดข้อมูลได้</p>
            <p className="text-sm text-destructive/80">{error}</p>
            <button 
              onClick={() => window.location.reload()}
              className="mt-4 bg-destructive text-destructive-foreground px-4 py-2 rounded-lg text-sm font-semibold"
            >
              ลองใหม่
            </button>
          </div>
        )}

        {/* ── Data State ── */}
        {!loading && !error && classroomData && (
          <>
        {/* ── AI Cache Banner (no-print) ── */}
        <div className={cn("print:hidden mb-6 rounded-xl p-4 border flex items-start gap-3", bannerConfig.bg)}>
          <div className={cn("w-8 h-8 rounded-lg flex items-center justify-center shrink-0", bannerConfig.iconBg)}>
            <Zap className="w-4 h-4 text-white" />
          </div>
          <div className="flex-1 min-w-0">
            <p className={cn("text-sm font-semibold", bannerConfig.titleCls)}>{bannerConfig.title}</p>
            <p className={cn("text-xs mt-0.5", bannerConfig.descCls)}>{bannerConfig.desc}</p>
          </div>
          <button onClick={handleGenerate} disabled={generating}
            className={cn("shrink-0 flex items-center gap-2 text-white text-xs font-semibold px-4 py-2 rounded-lg transition-colors disabled:opacity-60", bannerConfig.btnCls)}>
            {generating
              ? <><RefreshCw className="w-3.5 h-3.5 animate-spin" /> กำลังวิเคราะห์...</>
              : <><Zap className="w-3.5 h-3.5" /> {bannerConfig.btnLabel}</>
            }
          </button>
        </div>

        {/* ── Report Header ── */}
        <div className="flex items-center justify-between mb-8">
          <div>
            <div className="inline-flex items-center gap-2 bg-primary text-primary-foreground px-6 py-2 rounded-full text-sm font-semibold mb-4">
              รายงานวิเคราะห์ผลสัมฤทธิ์รายบุคคล (AI SRO Report)
            </div>
            <h1 className="text-3xl font-bold text-foreground mb-1">ห้องเรียน {classroom}</h1>
            <p className="text-muted-foreground text-sm">{classroomData?.subject || 'คณิตศาสตร์'} · ปีการศึกษา {year} · ภาคเรียนที่ {semester} · จำนวนนักเรียน {classroomData?.students?.length || 0} คน</p>
          </div>
          <button
            onClick={() => router.push("/plugins/kru")}
            className="flex items-center gap-2 text-sm font-semibold text-foreground bg-card border border-border hover:bg-accent px-4 py-2.5 rounded-xl shadow-sm transition-all"
          >
            <ArrowLeft className="w-4 h-4" />
            กลับสู่หน้าหลัก
          </button>
        </div>

        {/* ── Classroom Summary Box ── */}
        <div className="bg-muted/30 border border-border rounded-xl p-5 mb-8">
          <p className="text-xs font-semibold text-muted-foreground uppercase mb-3">📊 สรุปภาพรวมห้องเรียน</p>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
            {[
              { label: "จำนวนนักเรียน", value: `${classroomData?.students?.length || 0} คน`, color: "text-foreground" },
              { label: "คะแนนเฉลี่ย", value: `${avgScore}%`, color: "text-indigo-600 dark:text-indigo-400" },
              { label: "ผ่านเกณฑ์", value: `${passCount} คน (${classroomData?.students?.length ? Math.round(passCount / classroomData.students.length * 100) : 0}%)`, color: "text-emerald-600 dark:text-emerald-400" },
              { label: "กลุ่มเสี่ยง", value: `${riskCount} คน`, color: "text-red-600 dark:text-red-400" },
            ].map((s) => (
              <div key={s.label} className="text-center">
                <p className="text-xs text-muted-foreground mb-1">{s.label}</p>
                <p className={cn("text-lg font-bold", s.color)}>{s.value}</p>
              </div>
            ))}
          </div>
        </div>

        {/* ── Bloom Summary Badges ── */}
        <div className="bg-card border border-border rounded-xl p-5 mb-8">
          <p className="text-xs font-semibold text-muted-foreground uppercase mb-3">🧠 อัตราผ่านเกณฑ์ Bloom{"'"}s Taxonomy ของห้อง</p>
          <div className="flex flex-wrap gap-2">
            {classroomData?.bloom_levels?.map((b: any) => (
              <span key={b.label} className={cn(
                "px-3 py-1.5 rounded-lg text-xs font-semibold border",
                b.pct >= 80 ? "bg-emerald-100 text-emerald-700 border-emerald-200"
                : b.pct >= 60 ? "bg-amber-100 text-amber-700 border-amber-200"
                : "bg-red-100 text-red-700 border-red-200"
              )}>
                {b.label} — {b.pct}%
              </span>
            )) || <span className="text-xs text-gray-400">ไม่มีข้อมูล</span>}
          </div>
        </div>

        {/* ── Student Report Cards ── */}
        <div className="space-y-6">
          {classroomData?.students?.map((s: any, idx: number) => {
            const isRisk = s.level === "needs_improvement" || s.level === "unsatisfactory";
            const barColor = s.pct >= 80 ? "bg-emerald-500" : s.pct >= 60 ? "bg-amber-400" : "bg-red-500";
            const scoreColor = s.pct >= 80 ? "text-emerald-600" : s.pct >= 60 ? "text-amber-600" : "text-red-600";

            return (
              <div key={s.id} className={cn(
                "bg-white border-2 rounded-2xl overflow-hidden shadow-sm",
                idx > 0 && idx % 4 === 0 ? "break-before-page" : "",
                isRisk ? "border-red-200" : "border-gray-100"
              )}>
                {/* Student Header */}
                <div className="flex items-center justify-between px-5 py-3 bg-gradient-to-r from-gray-50 to-white border-b">
                  <div className="flex items-center gap-3">
                    <div className="w-8 h-8 rounded-full bg-indigo-100 flex items-center justify-center shrink-0">
                      <span className="text-xs font-bold text-indigo-700">{idx + 1}</span>
                    </div>
                    <div>
                      <span className="text-sm font-bold text-gray-800 font-mono">{s.anon}</span>
                      <span className="text-xs text-gray-400 ml-2">(รหัสนิรนาม)</span>
                    </div>
                    <span className={cn("px-2 py-0.5 rounded-full text-xs font-semibold border", PERF_CLS[s.level])}>
                      {PERF_LABEL[s.level]}
                    </span>
                  </div>
                  <div className="text-right">
                    <p className={cn("text-xl font-bold", scoreColor)}>{s.pct}%</p>
                    <p className="text-xs text-gray-400">{s.score}/{s.max} คะแนน</p>
                  </div>
                </div>

                {/* Score Bar */}
                <div className="px-5 pt-3">
                  <div className="w-full bg-gray-100 rounded-full h-2">
                    <div className={cn(barColor, "h-2 rounded-full transition-all")}
                      style={{ width: `${s.pct}%` }} />
                  </div>
                </div>

                {/* AI Narrative */}
                <div className="px-5 py-4">
                  <div className="bg-gradient-to-r from-indigo-50 to-purple-50 border border-indigo-200 rounded-xl p-4">
                    <div className="flex items-center gap-2 mb-2">
                      <div className="w-5 h-5 bg-indigo-600 rounded flex items-center justify-center shrink-0">
                        <span className="text-xxs text-white font-bold">AI</span>
                      </div>
                      <p className="text-xs font-semibold text-indigo-700">🤖 AI Narrative Report — วิเคราะห์เชิงบรรยาย (SRO-Linked)</p>
                    </div>
                    <p className="text-sm text-gray-800 leading-relaxed">{s.narrative}</p>
                  </div>

                  {/* AI 4-block */}
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 mt-3">
                    {[
                      { icon: "💪", title: "จุดแข็ง",        items: s.strengths,    bg: "bg-emerald-50", border: "border-emerald-200", text: "text-emerald-700" },
                      { icon: "⚠️", title: "จุดอ่อน",        items: s.weaknesses,   bg: "bg-red-50",     border: "border-red-200",     text: "text-red-700" },
                      { icon: "💡", title: "ข้อเสนอแนะ",     items: s.suggestions,  bg: "bg-blue-50",    border: "border-blue-200",    text: "text-blue-700" },
                      { icon: "🗺️", title: "ขั้นตอนถัดไป",   items: s.next_steps,   bg: "bg-purple-50",  border: "border-purple-200",  text: "text-purple-700" },
                    ].map((block) => (
                      <div key={block.title} className={cn("border rounded-lg p-3", block.bg, block.border)}>
                        <p className={cn("text-xs font-semibold mb-1.5", block.text)}>{block.icon} {block.title}</p>
                        <ul className="space-y-0.5">
                          {block.items.map((item: string, i: number) => (
                            <li key={i} className="text-xs text-gray-700 flex gap-1">
                              <span className={block.text}>•</span>{item}
                            </li>
                          ))}
                        </ul>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Teacher Note */}
                <div className="px-5 pb-4">
                  <div className="border border-dashed border-gray-300 rounded-xl p-3">
                    <p className="text-xs font-semibold text-gray-600 mb-2">✍️ บันทึกความเห็นครู (Teacher{"'"}s Note)</p>
                    <textarea
                      value={notes[s.id] ?? ""}
                      onChange={(e) => setNotes((p) => ({ ...p, [s.id]: e.target.value }))}
                      rows={2}
                      placeholder="เขียนบันทึกเพิ่มเติม..."
                      className="print:hidden w-full border rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-400 bg-white resize-none"
                    />
                    {/* Print-only display */}
                    <div className="hidden print:block text-sm text-gray-700">
                      {notes[s.id] || "(ยังไม่มีบันทึก)"}
                    </div>
                    <div className="print:hidden flex gap-2 mt-2">
                      <button onClick={() => saveNote(s.id)}
                        className={cn(
                          "text-xs font-semibold px-3 py-1.5 rounded-lg flex items-center gap-1 transition-colors",
                          savedNotes[s.id]
                            ? "bg-emerald-700 text-white"
                            : "bg-emerald-600 hover:bg-emerald-700 text-white"
                        )}>
                        {savedNotes[s.id] ? "✅ บันทึกแล้ว" : "บันทึก"}
                      </button>
                    </div>
                  </div>
                </div>
              </div>
            );
          })}
        </div>

        {/* ── Footer ── */}
        <div className="mt-10 pt-6 border-t text-center text-xs text-gray-400">
          <p>รายงานนี้สร้างโดย KRU Plugin – AI Analytics Engine · วันที่พิมพ์: {new Date().toLocaleDateString("th-TH", { year: "numeric", month: "long", day: "numeric" })}</p>
          <p className="mt-1">* รหัสนักเรียนถูกเข้ารหัสนิรนาม (Anonymized) เพื่อความปลอดภัยของข้อมูล (PDPA)</p>
        </div>
          </>
        )}
            </div>
          </div>
        </div>
      </div>

      {/* Print styles */}
      <style>{`
        @media print {
          .print\\:hidden { display: none !important; }
          body { background: white !important; }
          .break-before-page { break-before: page; }
        }
      `}</style>
    </div>
  );
}

function ClassroomReportPage() {
  const searchParams = useSearchParams();
  const classroom = searchParams.get("classroom") || "ม.1/1";
  return <ClassroomReportPageContent classroom={classroom} />;
}

export default function Page() {
  return (
    <Suspense fallback={<div className="p-6 text-center">Loading report...</div>}>
      <ClassroomReportPage />
    </Suspense>
  );
}
