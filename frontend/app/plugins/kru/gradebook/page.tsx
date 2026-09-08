"use client";

import { useState, useMemo, useEffect } from "react";
import { useRouter } from "next/navigation";
import {
  Users, TrendingUp, TrendingDown, Award,
  GraduationCap, ChevronDown, BarChart3,
  ArrowLeft, Upload, FileSpreadsheet, AlertCircle,
  Save,
} from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { kruApi } from "@/lib/kru-api";
import {
  parseScoreExcel,
  buildQuestionIndicatorMap,
  mapScoresToIndicators,
  ParsedScoreRow,
} from "@/lib/excel-parser";
import { findMappingByName } from "@/lib/lookup-matrix";
import { InDevelopmentBanner } from "@/components/kru/in-development-banner";

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

interface StudentScore {
  student_id: string;
  name: string;
  scores: Record<string, number | null>;  // indicator_number → score (0–100 | null)
}

interface StandardGroup {
  standard_code: string;
  strand_name: string;
  indicators: { number: string; short_desc: string }[];
}

// ---------------------------------------------------------------------------
// Mock data  (สแตนด์บายรอ API → /kru/student-performances)
// ---------------------------------------------------------------------------

const STANDARDS: StandardGroup[] = [
  {
    standard_code: "ค1.1",
    strand_name: "จำนวนและพีชคณิต",
    indicators: [
      { number: "ป.4/1", short_desc: "อ่าน-เขียนจำนวน" },
      { number: "ป.4/2", short_desc: "บวก-ลบ-คูณ-หาร" },
      { number: "ป.4/3", short_desc: "โจทย์ปัญหา" },
    ],
  },
  {
    standard_code: "ค2.1",
    strand_name: "การวัดและเรขาคณิต",
    indicators: [
      { number: "ป.4/4", short_desc: "วัดความยาว-น้ำหนัก" },
      { number: "ป.4/5", short_desc: "โจทย์การวัด" },
    ],
  },
  {
    standard_code: "ค3.1",
    strand_name: "สถิติและความน่าจะเป็น",
    indicators: [
      { number: "ป.4/6", short_desc: "แผนภูมิและตาราง" },
    ],
  },
];

const ALL_INDICATORS = STANDARDS.flatMap(s => s.indicators.map(i => i.number));

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function scoreColor(score: number | null | undefined): string {
  if (score == null) return "bg-gray-100 text-gray-400";
  if (score >= 80)   return "bg-emerald-100 text-emerald-700 font-semibold";
  if (score >= 60)   return "bg-amber-100  text-amber-700  font-semibold";
  return "bg-red-100 text-red-600 font-semibold";
}

function avg(scores: (number | null | undefined)[]): number {
  const valid = scores.filter((s): s is number => s !== null && s !== undefined);
  return valid.length === 0 ? 0 : Math.round(valid.reduce((a, b) => a + b, 0) / valid.length);
}

function PerformanceBadge({ score }: { score: number }) {
  if (score >= 80) return <Badge className="bg-emerald-100 text-emerald-700 border-0 text-xs">ดีมาก</Badge>;
  if (score >= 60) return <Badge className="bg-amber-100  text-amber-700  border-0 text-xs">พอใช้</Badge>;
  return <Badge className="bg-red-100 text-red-600 border-0 text-xs">ต้องพัฒนา</Badge>;
}

type TabType = "matrix" | "summary" | "indicator";

// ---------------------------------------------------------------------------
// Page
// ---------------------------------------------------------------------------

interface ApiPerf {
  student_id: string;
  score: number | null;
  performance_level?: string;
  assessment_date?: string;
}

export default function GradebookPage() {
  const [activeTab, setActiveTab]   = useState<TabType>("matrix");
  const [sortBy, setSortBy]         = useState<"name" | "avg">("name");
  const [filterStd, setFilterStd]   = useState("all");

  // API integration
  const [apiItems, setApiItems]     = useState<ApiPerf[] | null>(null);
  const [loading, setLoading]       = useState(false);
  const [error, setError]           = useState<string | null>(null);

  // Excel upload state
  const [uploadedStudents, setUploadedStudents] = useState<StudentScore[] | null>(null);
  const [unmatchedNames, setUnmatchedNames] = useState<string[]>([]);
  const [examAnalysis, setExamAnalysis] = useState<any>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [isSaving, setIsSaving] = useState(false);

  // Classroom context — replaces the previous hardcoded "ม.1/1" / "2569"
  // values in handleSave. The teacher must pick a classroom before saving
  // so scores are bound to the right room + academic year on the backend
  // (StudentPerformance.classroom_token + academic_year are indexed and
  // used by every downstream report/analytics query).
  const [classroomList, setClassroomList] = useState<Array<{
    id: string;
    name: string;
    academic_year?: string;
    grade_level?: number;
    semester?: string;
    class_size?: number;
  }>>([]);
  const [selectedClassroomId, setSelectedClassroomId] = useState<string>("");
  const [classroomLoading, setClassroomLoading] = useState(false);
  const [classroomError, setClassroomError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    async function loadClassrooms() {
      setClassroomLoading(true);
      setClassroomError(null);
      try {
        const res = await kruApi.getClassrooms();
        if (cancelled) return;
        const items = (res as any)?.data?.items || (res as any)?.items || [];
        setClassroomList(items);
        if (items.length > 0) setSelectedClassroomId(items[0].id);
      } catch (err: any) {
        if (cancelled) return;
        setClassroomError(err?.message || "โหลดรายการห้องเรียนไม่สำเร็จ");
      } finally {
        if (!cancelled) setClassroomLoading(false);
      }
    }
    loadClassrooms();
    return () => { cancelled = true; };
  }, []);

  const selectedClassroom = classroomList.find((c) => c.id === selectedClassroomId) || null;

  // Load last exam analysis on mount
  useEffect(() => {
    try {
      const raw = localStorage.getItem("lastExamAnalysis");
      if (raw) setExamAnalysis(JSON.parse(raw));
    } catch { /* ignore */ }
  }, []);

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setIsUploading(true);
    setUploadError(null);
    setUnmatchedNames([]);

    try {
      const buffer = await file.arrayBuffer();
      const rows = parseScoreExcel(buffer);

      // Load exam analysis for question→indicator mapping
      let analysis = examAnalysis;
      if (!analysis) {
        try {
          const raw = localStorage.getItem("lastExamAnalysis");
          if (raw) {
            analysis = JSON.parse(raw);
            setExamAnalysis(analysis);
          }
        } catch { /* ignore */ }
      }

      const qMap = analysis?.indicators
        ? buildQuestionIndicatorMap(analysis.indicators)
        : new Map<string, string>();

      const matchedStudents: StudentScore[] = [];
      const unmatched: string[] = [];

      for (const row of rows) {
        const mapping = await findMappingByName(row.name);
        if (!mapping) {
          unmatched.push(row.name);
          continue;
        }

        // Map per-question scores to indicator scores
        const indicatorAgg = mapScoresToIndicators(row.scores, qMap, 1);

        // Convert to StudentScore format (indicator_number → score)
        const scores: Record<string, number | null> = {};
        for (const [ind, data] of Object.entries(indicatorAgg)) {
          // Calculate percentage for the indicator
          scores[ind] = data.max > 0 ? Math.round((data.score / data.max) * 100) : null;
        }

        matchedStudents.push({
          student_id: mapping.compositeToken,
          name: mapping.realName, // shown only on this device
          scores,
        });
      }

      if (matchedStudents.length === 0) {
        setUploadError("ไม่พบนักเรียนที่จับคู่ได้ กรุณาอัปโหลดรายชื่อนักเรียนก่อน");
      } else {
        setUploadedStudents(matchedStudents);
      }
      setUnmatchedNames(unmatched);
    } catch (err: any) {
      setUploadError(err?.message || "อ่านไฟล์ไม่สำเร็จ");
    } finally {
      setIsUploading(false);
    }
  };

  const handleSave = async () => {
    if (!uploadedStudents || uploadedStudents.length === 0) return;
    if (!selectedClassroom) {
      setUploadError("กรุณาเลือกห้องเรียนก่อนบันทึกคะแนน");
      return;
    }
    setIsSaving(true);
    setUploadError(null);
    try {
      const items = uploadedStudents.map(s => ({
        composite_token: s.student_id,
        score: avg(Object.values(s.scores)),
        max_score: 100,
        subject_code: examAnalysis?.subject || "MATH",
        classroom_token: selectedClassroom.name,
        academic_year: selectedClassroom.academic_year || "",
        assessment_date: new Date().toISOString().slice(0, 10),
      }));
      await kruApi.bulkCreatePerformances({ items });
      alert("บันทึกคะแนนสำเร็จ");
    } catch (err: any) {
      setUploadError(err?.response?.data?.detail || err.message || "บันทึกไม่สำเร็จ");
    } finally {
      setIsSaving(false);
    }
  };

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const res = await kruApi.getStudentPerformances();
        if (!cancelled) {
          const items = res.data?.items as ApiPerf[] | undefined;
          if (items && items.length > 0) {
            setApiItems(items);
          } else {
            setApiItems(null);
          }
        }
      } catch (err: any) {
        if (!cancelled) {
          setApiItems(null);
          setError(err?.message || "โหลดข้อมูลไม่สำเร็จ");
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    load();
    return () => { cancelled = true; };
  }, []);

  const visibleIndicators = useMemo(() => {
    if (filterStd === "all") return ALL_INDICATORS;
    const std = STANDARDS.find(s => s.standard_code === filterStd);
    return std ? std.indicators.map(i => i.number) : ALL_INDICATORS;
  }, [filterStd]);

  const dataSource = uploadedStudents ?? [];

  const sortedStudents = useMemo(() => {
    return [...dataSource].sort((a, b) => {
      if (sortBy === "avg") {
        return avg(Object.values(b.scores)) - avg(Object.values(a.scores));
      }
      return a.name.localeCompare(b.name, "th");
    });
  }, [sortBy, dataSource]);

  const classAvg = useMemo(
    () => Object.fromEntries(
      ALL_INDICATORS.map(ind => [
        ind,
        avg(dataSource.map((s: StudentScore) => s.scores[ind] ?? null)),
      ])
    ),
    [dataSource]
  );

  const classOverallAvg = avg(dataSource.map((s: StudentScore) => avg(Object.values(s.scores))));

  const router = useRouter();

  return (
    <div className="min-h-screen bg-slate-50">
      <div className="max-w-6xl mx-auto px-5 py-6">

        {/* Back button */}
        <button
          onClick={() => router.push("/plugins/kru")}
          className="flex items-center gap-1 text-sm text-slate-500 hover:text-slate-800 mb-3 transition-colors"
        >
          <ArrowLeft className="w-4 h-4" />
          กลับ
        </button>

        {/* Header */}
        <div className="flex items-center justify-between mb-6 flex-wrap gap-3">
          <div>
            <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
              <GraduationCap className="w-6 h-6 text-teal-600" />
              สมุดคะแนนตามตัวชี้วัด
            </h1>
            <p className="text-sm text-gray-500 mt-1">
              {selectedClassroom
                ? `${selectedClassroom.name} · ปีการศึกษา ${selectedClassroom.academic_year || "-"}${selectedClassroom.semester ? ` · ภาค ${selectedClassroom.semester}` : ""}`
                : classroomLoading
                  ? "กำลังโหลดรายการห้องเรียน…"
                  : "ยังไม่ได้เลือกห้องเรียน"}
              {uploadedStudents && (
                <span className="ml-2 inline-flex items-center gap-1 text-xxs bg-emerald-100 text-emerald-700 px-1.5 py-0.5 rounded">
                  ข้อมูลจาก Excel
                </span>
              )}
              {!uploadedStudents && apiItems && (
                <span className="ml-2 inline-flex items-center gap-1 text-xxs bg-teal-100 text-teal-700 px-1.5 py-0.5 rounded">ข้อมูลจริง</span>
              )}
              {!uploadedStudents && !apiItems && !loading && (
                <span className="ml-2 inline-flex items-center gap-1 text-xxs bg-gray-100 text-gray-500 px-1.5 py-0.5 rounded">ยังไม่มีข้อมูล</span>
              )}
            </p>
          </div>
          <div className="flex items-center gap-2">
            <span className="text-xs text-gray-500">เฉลี่ยทั้งห้อง</span>
            <span className="text-2xl font-bold text-teal-600">{classOverallAvg}</span>
            <PerformanceBadge score={classOverallAvg} />
          </div>
        </div>

        {/* Top Notice Box: In Development Banner */}
        <InDevelopmentBanner
          title="ประกาศแจ้งสถานะระบบ (Development Preview)"
          message="หน้านี้อยู่ในช่วงระหว่างการเชื่อมโยงระบบประมวลผล (Development Preview) ท่านสามารถเข้าชมตารางคะแนนและโครงสร้างข้อมูลได้ แต่ฟังก์ชันการบันทึกและประมวลผลสรุปคะแนนจริงจะเปิดใช้งานเต็มรูปแบบในเวอร์ชันถัดไป"
        />

        {/* Upload zone */}
        <Card className="border shadow-sm mb-5">
          <CardContent className="p-5">
            <div className="flex items-center gap-3 mb-3">
              <FileSpreadsheet className="w-5 h-5 text-teal-600" />
              <h2 className="text-sm font-semibold text-gray-800">อัปโหลดคะแนนสอบจาก Excel</h2>
            </div>
            <p className="text-xs text-gray-500 mb-3">
              รองรับไฟล์ .xlsx / .xls / .csv (คอลัมน์: เลขที่, ชื่อ, ข้อ1, ข้อ2, ..., รวม)
              {" "}
              <span className="text-teal-600">
                ต้องอัปโหลดรายชื่อนักเรียนก่อนเพื่อให้ระบบจับคู่ชื่อได้
              </span>
            </p>
            <div className="flex items-center gap-3 flex-wrap mb-3">
              <div className="flex flex-col gap-1">
                <label htmlFor="gradebook-classroom" className="text-xs font-medium text-gray-600">
                  ห้องเรียน
                </label>
                <select
                  id="gradebook-classroom"
                  value={selectedClassroomId}
                  onChange={(e) => setSelectedClassroomId(e.target.value)}
                  disabled={classroomLoading || classroomList.length === 0}
                  className="border border-gray-300 rounded-lg px-3 py-2 text-sm bg-white focus:ring-2 focus:ring-teal-400 focus:outline-none disabled:bg-gray-100 disabled:cursor-not-allowed"
                >
                  {classroomLoading && <option value="">กำลังโหลด…</option>}
                  {!classroomLoading && classroomList.length === 0 && (
                    <option value="">— ยังไม่มีห้องเรียน —</option>
                  )}
                  {!classroomLoading && classroomList.length > 0 && (
                    <option value="">— เลือกห้องเรียน —</option>
                  )}
                  {classroomList.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name} · ปี {c.academic_year || "-"}{c.semester ? ` ภาค ${c.semester}` : ""}
                    </option>
                  ))}
                </select>
              </div>
            </div>
            {classroomError && (
              <div className="mb-3 bg-amber-50 border border-amber-200 rounded-lg p-2 text-xs text-amber-700 flex items-center gap-2">
                <AlertCircle className="w-4 h-4 shrink-0" />
                {classroomError}
              </div>
            )}
            <div className="flex items-center gap-3 flex-wrap">
              <label className="flex items-center gap-2 px-4 py-2 bg-teal-600 text-white rounded-lg text-sm font-medium cursor-pointer hover:bg-teal-700 transition-colors">
                <Upload className="w-4 h-4" />
                {isUploading ? "กำลังอ่านไฟล์…" : "เลือกไฟล์ Excel"}
                <input
                  type="file"
                  accept=".xlsx,.xls,.csv"
                  className="hidden"
                  onChange={handleFileUpload}
                  disabled={isUploading}
                />
              </label>
              {uploadedStudents && (
                <Button
                  onClick={handleSave}
                  disabled={isSaving || !selectedClassroom}
                  className="bg-emerald-600 hover:bg-emerald-700 text-white disabled:opacity-50 disabled:cursor-not-allowed"
                  title={!selectedClassroom ? "กรุณาเลือกห้องเรียนก่อนบันทึก" : undefined}
                >
                  <Save className="w-4 h-4 mr-1.5" />
                  {isSaving ? "กำลังบันทึก…" : "บันทึกลงระบบ"}
                </Button>
              )}
            </div>
            {uploadError && (
              <div className="mt-3 bg-red-50 border border-red-200 rounded-lg p-3 text-xs text-red-600 flex items-start gap-2">
                <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
                <div>
                  <p className="font-medium">{uploadError}</p>
                  {unmatchedNames.length > 0 && (
                    <p className="mt-1">ไม่พบในระบบ: {unmatchedNames.join(", ")}</p>
                  )}
                </div>
              </div>
            )}
            {unmatchedNames.length > 0 && !uploadError && (
              <div className="mt-3 bg-amber-50 border border-amber-200 rounded-lg p-3 text-xs text-amber-700 flex items-start gap-2">
                <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
                <p>ไม่พบในระบบ: {unmatchedNames.join(", ")}</p>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Loading */}
        {loading && (
          <div className="flex items-center justify-center py-8 text-gray-400">
            <span className="w-5 h-5 border-2 border-gray-300 border-t-teal-500 rounded-full animate-spin mr-2" />
            กำลังโหลดข้อมูล…
          </div>
        )}

        {/* Error */}
        {error && (
          <div className="bg-red-50 border border-red-200 rounded-lg p-4 text-sm text-red-600 mb-4">
            <p className="font-medium">เกิดข้อผิดพลาด</p>
            <p>{error}</p>
          </div>
        )}

        {/* Summary stats */}
        <div className="grid grid-cols-3 gap-4 mb-5">
          <Card className="border shadow-sm">
            <CardContent className="p-4 flex items-center gap-3">
              <div className="w-10 h-10 bg-teal-50 rounded-xl flex items-center justify-center">
                <Users className="w-5 h-5 text-teal-600" />
              </div>
              <div>
                <p className="text-xl font-bold text-gray-900">{dataSource.length}</p>
                <p className="text-xs text-gray-500">นักเรียน</p>
              </div>
            </CardContent>
          </Card>
          <Card className="border shadow-sm">
            <CardContent className="p-4 flex items-center gap-3">
              <div className="w-10 h-10 bg-emerald-50 rounded-xl flex items-center justify-center">
                <TrendingUp className="w-5 h-5 text-emerald-600" />
              </div>
              <div>
                <p className="text-xl font-bold text-emerald-600">
                  {dataSource.filter((s: StudentScore) => avg(Object.values(s.scores)) >= 80).length}
                </p>
                <p className="text-xs text-gray-500">ผ่านดีมาก (≥80%)</p>
              </div>
            </CardContent>
          </Card>
          <Card className="border shadow-sm">
            <CardContent className="p-4 flex items-center gap-3">
              <div className="w-10 h-10 bg-red-50 rounded-xl flex items-center justify-center">
                <TrendingDown className="w-5 h-5 text-red-500" />
              </div>
              <div>
                <p className="text-xl font-bold text-red-500">
                  {dataSource.filter((s: StudentScore) => avg(Object.values(s.scores)) < 60).length}
                </p>
                <p className="text-xs text-gray-500">ต้องพัฒนา (&lt;60%)</p>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Tabs */}
        <div className="flex gap-1 bg-gray-100 rounded-xl p-1 mb-5 w-fit">
          {(["matrix", "summary", "indicator"] as const).map(tab => (
            <button
              key={tab}
              onClick={() => setActiveTab(tab)}
              className={`px-4 py-2 rounded-lg text-sm font-medium transition-all
                ${activeTab === tab ? "bg-white shadow text-teal-600" : "text-gray-500 hover:text-gray-700"}`}
            >
              {tab === "matrix" ? "ตารางคะแนน" : tab === "summary" ? "สรุปรายคน" : "สรุปตัวชี้วัด"}
            </button>
          ))}
        </div>

        {/* ─── TAB: Matrix ─────────────────────────────────────────────────── */}
        {activeTab === "matrix" && (
          <Card className="border shadow-sm overflow-hidden">
            <div className="flex items-center justify-between px-4 py-3 border-b bg-gray-50 flex-wrap gap-2">
              <div className="flex items-center gap-2">
                <label className="text-xs text-gray-500">กรองมาตรฐาน:</label>
                <select
                  value={filterStd}
                  onChange={e => setFilterStd(e.target.value)}
                  className="text-xs border rounded-lg px-2 py-1 bg-white focus:ring-1 focus:ring-teal-400"
                >
                  <option value="all">ทั้งหมด</option>
                  {STANDARDS.map(s => (
                    <option key={s.standard_code} value={s.standard_code}>
                      {s.standard_code} — {s.strand_name}
                    </option>
                  ))}
                </select>
              </div>
              <div className="flex items-center gap-2">
                <label className="text-xs text-gray-500">เรียงโดย:</label>
                <button
                  onClick={() => setSortBy(sortBy === "name" ? "avg" : "name")}
                  className="text-xs flex items-center gap-1 text-teal-600 hover:underline"
                >
                  {sortBy === "name" ? "ชื่อ" : "คะแนนเฉลี่ย"}
                  <ChevronDown className="w-3 h-3" />
                </button>
              </div>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  {/* Standard group row */}
                  <tr className="bg-teal-600 text-white text-xs">
                    <th className="text-left px-4 py-2 min-w-[160px]">นักเรียน</th>
                    {STANDARDS.filter(s => filterStd === "all" || s.standard_code === filterStd).map(std => (
                      <th
                        key={std.standard_code}
                        colSpan={std.indicators.filter(i => visibleIndicators.includes(i.number)).length}
                        className="px-2 py-2 text-center border-l border-teal-500"
                      >
                        {std.standard_code}
                      </th>
                    ))}
                    <th className="px-3 py-2 text-center border-l border-teal-500 whitespace-nowrap">เฉลี่ย</th>
                  </tr>
                  {/* Indicator row */}
                  <tr className="bg-teal-50 text-xs text-teal-800 border-b">
                    <th className="text-left px-4 py-2 font-medium text-gray-600"></th>
                    {visibleIndicators.map(ind => {
                      const info = STANDARDS.flatMap(s => s.indicators).find(i => i.number === ind);
                      return (
                        <th key={ind} className="px-2 py-2 text-center font-medium min-w-[80px]">
                          <div className="font-mono text-xxs text-teal-600">{ind}</div>
                          <div className="text-3xs text-gray-500 font-normal truncate max-w-[72px]">{info?.short_desc}</div>
                        </th>
                      );
                    })}
                    <th className="px-3 py-2 text-center font-semibold text-gray-700"></th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {sortedStudents.map(student => {
                    const studentAvg = avg(visibleIndicators.map(ind => student.scores[ind] ?? null));
                    return (
                      <tr key={student.student_id} className="hover:bg-teal-50/30 transition-colors">
                        <td className="px-4 py-2.5">
                          <div className="flex items-center gap-2">
                            <div className="w-6 h-6 rounded-full bg-teal-100 flex items-center justify-center text-xxs font-bold text-teal-700 shrink-0">
                              {student.student_id.startsWith("STD-") ? "●" : student.name[2]}
                            </div>
                            <span className="text-xs text-gray-800 font-medium truncate max-w-[120px]">
                              {student.student_id.startsWith("STD-") ? student.student_id : student.name}
                            </span>
                          </div>
                        </td>
                        {visibleIndicators.map(ind => {
                          const score = student.scores[ind];
                          return (
                            <td key={ind} className="px-1 py-2 text-center">
                              <span className={`inline-block w-10 h-7 rounded text-xs flex items-center justify-center ${scoreColor(score)}`}>
                                {score ?? "—"}
                              </span>
                            </td>
                          );
                        })}
                        <td className="px-3 py-2 text-center">
                          <span className={`text-sm font-bold px-2 py-0.5 rounded ${scoreColor(studentAvg)}`}>
                            {studentAvg}
                          </span>
                        </td>
                      </tr>
                    );
                  })}

                  {/* Class average row */}
                  <tr className="bg-gray-50 border-t-2 border-gray-300 font-medium">
                    <td className="px-4 py-2.5 text-xs text-gray-600 flex items-center gap-1">
                      <BarChart3 className="w-3.5 h-3.5" /> เฉลี่ยทั้งห้อง
                    </td>
                    {visibleIndicators.map(ind => (
                      <td key={ind} className="px-1 py-2 text-center">
                        <span className={`inline-block w-10 h-7 rounded text-xs flex items-center justify-center ${scoreColor(classAvg[ind])}`}>
                          {classAvg[ind]}
                        </span>
                      </td>
                    ))}
                    <td className="px-3 py-2 text-center">
                      <span className={`text-sm font-bold px-2 py-0.5 rounded ${scoreColor(classOverallAvg)}`}>
                        {classOverallAvg}
                      </span>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>

            {/* Legend */}
            <div className="flex items-center gap-4 px-4 py-3 border-t bg-gray-50 text-xs text-gray-500">
              <span className="font-medium">สี:</span>
              <span className="flex items-center gap-1"><span className="w-3 h-3 rounded bg-emerald-100" /> ≥80 ดีมาก</span>
              <span className="flex items-center gap-1"><span className="w-3 h-3 rounded bg-amber-100" /> 60–79 พอใช้</span>
              <span className="flex items-center gap-1"><span className="w-3 h-3 rounded bg-red-100" /> &lt;60 ต้องพัฒนา</span>
              <span className="flex items-center gap-1"><span className="w-3 h-3 rounded bg-gray-100" /> — ยังไม่มีคะแนน</span>
            </div>
          </Card>
        )}

        {/* ─── TAB: Summary by student ─────────────────────────────────── */}
        {activeTab === "summary" && (
          <div className="space-y-3">
            {sortedStudents.map(student => {
              const studentAvg = avg(Object.values(student.scores));
              return (
                <Card key={student.student_id} className="border shadow-sm">
                  <CardContent className="p-4">
                    <div className="flex items-center justify-between mb-3 flex-wrap gap-2">
                      <div className="flex items-center gap-2">
                        <div className="w-8 h-8 rounded-full bg-teal-100 flex items-center justify-center text-sm font-bold text-teal-700">
                          {student.student_id.startsWith("STD-") ? "●" : student.name[2]}
                        </div>
                        <div>
                          <p className="text-sm font-semibold text-gray-900">
                            {student.student_id.startsWith("STD-") ? student.student_id : student.name}
                          </p>
                          <p className="text-xs text-gray-500">{student.student_id}</p>
                        </div>
                      </div>
                      <div className="flex items-center gap-2">
                        <span className={`text-lg font-bold ${studentAvg >= 80 ? "text-emerald-600" : studentAvg >= 60 ? "text-amber-600" : "text-red-500"}`}>
                          {studentAvg}
                        </span>
                        <PerformanceBadge score={studentAvg} />
                      </div>
                    </div>
                    <div className="grid grid-cols-3 sm:grid-cols-6 gap-2">
                      {ALL_INDICATORS.map(ind => {
                        const score = student.scores[ind];
                        return (
                          <div key={ind} className={`rounded-lg p-2 text-center ${scoreColor(score)}`}>
                            <p className="text-xxs font-mono mb-0.5 opacity-70">{ind}</p>
                            <p className="text-sm font-bold">{score ?? "—"}</p>
                          </div>
                        );
                      })}
                    </div>
                  </CardContent>
                </Card>
              );
            })}
          </div>
        )}

        {/* ─── TAB: Summary by indicator ───────────────────────────────── */}
        {activeTab === "indicator" && (
          <div className="space-y-4">
            {STANDARDS.map(std => (
              <Card key={std.standard_code} className="border shadow-sm overflow-hidden">
                <div className="bg-gradient-to-r from-teal-600 to-teal-500 px-4 py-2.5 flex items-center gap-2">
                  <Award className="w-4 h-4 text-white" />
                  <span className="font-mono text-sm font-bold text-white">{std.standard_code}</span>
                  <span className="text-teal-100 text-sm">{std.strand_name}</span>
                </div>
                <CardContent className="p-3 space-y-3">
                  {std.indicators.map(ind => {
                    const scores = dataSource.map((s: StudentScore) => s.scores[ind.number] ?? null);
                    const indAvg = avg(scores);
                    const passCount = scores.filter(s => s !== null && s >= 60).length;
                    return (
                      <div key={ind.number} className="flex items-center gap-3 flex-wrap">
                        <span className="font-mono text-xs font-semibold text-teal-600 bg-teal-50 px-2 py-0.5 rounded w-16 text-center shrink-0">
                          {ind.number}
                        </span>
                        <span className="text-xs text-gray-700 flex-1 min-w-[140px]">{ind.short_desc}</span>
                        <div className="flex items-center gap-2 ml-auto">
                          <div className="text-right min-w-[48px]">
                            <span className={`text-sm font-bold ${indAvg >= 80 ? "text-emerald-600" : indAvg >= 60 ? "text-amber-600" : "text-red-500"}`}>
                              {indAvg}
                            </span>
                            <p className="text-xxs text-gray-400">เฉลี่ย</p>
                          </div>
                          <div className="w-24">
                            <div className="h-1.5 bg-gray-200 rounded-full overflow-hidden">
                              <div
                                className={`h-full rounded-full ${indAvg >= 80 ? "bg-emerald-400" : indAvg >= 60 ? "bg-amber-400" : "bg-red-400"}`}
                                style={{ width: `${indAvg}%` }}
                              />
                            </div>
                            <p className="text-xxs text-gray-400 mt-0.5 text-right">ผ่าน {passCount}/{scores.length}</p>
                          </div>
                        </div>
                      </div>
                    );
                  })}
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
