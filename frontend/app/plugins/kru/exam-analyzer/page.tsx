"use client";

import { useState, useRef } from "react";
import { useRouter } from "next/navigation";
import {
  Upload, FileText, CheckCircle2, AlertTriangle,
  XCircle, BarChart3, ChevronDown, ChevronUp, Sparkles,
  ArrowLeft,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { kruApi, AssessmentScanResponse } from "@/lib/kru-api";

import { InDevelopmentBanner } from "@/components/kru/in-development-banner";

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

type CoverageStatus = "covered" | "partial" | "missing";

interface IndicatorResult {
  indicator_number: string;
  indicator_description: string;
  standard_code: string;
  status: CoverageStatus;
  confidence: number;
  matched_question: string | null;
}

interface AnalysisResult {
  subject: string;
  grade: string;
  curriculum_year: number;
  total_indicators: number;
  covered: number;
  partial: number;
  missing: number;
  indicators: IndicatorResult[];
  ai_suggestion: string;
}

const SUBJECT_OPTIONS = ["คณิตศาสตร์", "วิทยาศาสตร์", "วิทยาศาสตร์เพิ่มเติม", "ภาษาไทย", "สังคมศึกษา ศาสนา และวัฒนธรรม", "ภูมิศาสตร์", "ภาษาต่างประเทศ", "ศิลปะ", "สุขศึกษาและพลศึกษา", "การงานอาชีพ"];
const GRADE_OPTIONS   = ["ป.1","ป.2","ป.3","ป.4","ป.5","ป.6","ม.1","ม.2","ม.3","ม.4","ม.5","ม.6"];

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

const STATUS_CONFIG: Record<CoverageStatus, { label: string; icon: React.ReactNode; color: string; bg: string; ring: string }> = {
  covered: {
    label: "ครอบคลุม",
    icon: <CheckCircle2 className="w-4 h-4" />,
    color: "text-emerald-600", bg: "bg-emerald-50", ring: "ring-emerald-200",
  },
  partial: {
    label: "บางส่วน",
    icon: <AlertTriangle className="w-4 h-4" />,
    color: "text-amber-600", bg: "bg-amber-50", ring: "ring-amber-200",
  },
  missing: {
    label: "ไม่พบ",
    icon: <XCircle className="w-4 h-4" />,
    color: "text-red-500", bg: "bg-red-50", ring: "ring-red-200",
  },
};

function ConfidenceBar({ value }: { value: number }) {
  const pct = Math.round(value * 100);
  const color = pct >= 80 ? "bg-emerald-400" : pct >= 50 ? "bg-amber-400" : "bg-red-400";
  return (
    <div className="flex items-center gap-2 min-w-[90px]">
      <div className="flex-1 h-1.5 bg-gray-200 rounded-full overflow-hidden">
        <div className={`h-full ${color} rounded-full transition-all`} style={{ width: `${pct}%` }} />
      </div>
      <span className="text-xs text-gray-500 w-8 text-right">{pct > 0 ? `${pct}%` : "—"}</span>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Page
// ---------------------------------------------------------------------------

export default function ExamAnalyzerPage() {
  const fileRef = useRef<HTMLInputElement>(null);
  const [fileName, setFileName]     = useState<string | null>(null);
  const [subject, setSubject]       = useState("คณิตศาสตร์");
  const [grade, setGrade]           = useState("ป.4");
  const [year, setYear]             = useState(2560);
  const [file, setFile]             = useState<File | null>(null);
  const [result, setResult]         = useState<AnalysisResult | null>(null);
  const [analyzing, setAnalyzing]   = useState(false);
  const [error, setError]           = useState<string | null>(null);
  const [scanResult, setScanResult] = useState<AssessmentScanResponse | null>(null);
  const [scanning, setScanning]     = useState(false);
  const [scanError, setScanError]   = useState<string | null>(null);
  const [showSuggestion, setShowSuggestion] = useState(true);
  const [filterStatus, setFilterStatus]     = useState<CoverageStatus | "all">("all");

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0];
    if (f) {
      setFileName(f.name);
      setFile(f);
      setResult(null);
      setError(null);
      setScanResult(null);
      setScanError(null);
      // Auto-trigger Wave 1 scan (regex + LLM fallback)
      handleScanWithFile(f);
    }
  };

  const handleScanWithFile = async (f: File) => {
    setScanning(true);
    setScanError(null);
    setScanResult(null);
    try {
      const res = await kruApi.scanAssessment(f);
      const data = res.data as AssessmentScanResponse;
      setScanResult(data);
      // Auto-fill subject/grade from scan if available
      if (data.subject_area) {
        const subjectMap: Record<string, string> = {
          mathematics: "คณิตศาสตร์", science: "วิทยาศาสตร์", language_arts: "ภาษาไทย",
          social_studies: "สังคมศึกษา", foreign_language: "ภาษาต่างประเทศ", arts: "ศิลปะ",
        };
        const mapped = subjectMap[data.subject_area] || data.subject_area;
        if (SUBJECT_OPTIONS.includes(mapped)) setSubject(mapped);
      }
      if (data.grade_label && GRADE_OPTIONS.includes(data.grade_label)) setGrade(data.grade_label);
    } catch (err: any) {
      setScanError(err?.response?.data?.detail || err.message || "สกัดข้อมูลไม่สำเร็จ");
    } finally {
      setScanning(false);
    }
  };

  const handleScan = async () => {
    if (!file) return;
    handleScanWithFile(file);
  };

  const handleAnalyze = async () => {
    if (!file || !fileName) return;
    setAnalyzing(true);
    setError(null);
    setResult(null);
    try {
      const formData = new FormData();
      formData.append("file", file);
      formData.append("subject", subject);
      formData.append("grade", grade);
      formData.append("curriculum_year", String(year));
      const res = await kruApi.analyzeExam(formData);
      const data = res.data as AnalysisResult;
      setResult(data);
      // Persist analysis for gradebook question→indicator mapping
      try {
        localStorage.setItem("lastExamAnalysis", JSON.stringify(data));
      } catch { /* ignore storage errors */ }
    } catch (err: any) {
      setError(err?.response?.data?.detail || err.message || "วิเคราะห์ไม่สำเร็จ");
    } finally {
      setAnalyzing(false);
    }
  };

  const displayed = result
    ? filterStatus === "all"
      ? result.indicators
      : result.indicators.filter(i => i.status === filterStatus)
    : [];

  const coveragePct = result
    ? Math.round((result.covered / result.total_indicators) * 100)
    : 0;

  const router = useRouter();

  return (
    <div className="min-h-screen bg-slate-50">
      <div className="max-w-5xl mx-auto px-5 py-6">

        {/* Back button */}
        <button
          onClick={() => router.push("/plugins/kru")}
          className="flex items-center gap-1 text-sm text-slate-500 hover:text-slate-800 mb-3 transition-colors"
        >
          <ArrowLeft className="w-4 h-4" />
          กลับ
        </button>

        {/* Header */}
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
            <BarChart3 className="w-6 h-6 text-violet-600" />
            วิเคราะห์ความครอบคลุมข้อสอบ
          </h1>
          <p className="text-sm text-gray-500 mt-1">
            อัปโหลดข้อสอบแล้ว AI จะตรวจว่าครอบคลุมตัวชี้วัด OBEC ครบหรือไม่
          </p>
        </div>

        {/* Top Notice Box: In Development Banner */}
        <InDevelopmentBanner
          title="ประกาศแจ้งสถานะระบบ (Development Preview)"
          message="หน้านี้อยู่ในช่วงระหว่างการเชื่อมโยงระบบประมวลผล (Development Preview) ท่านสามารถเข้าชมและทดลองวางโครงสร้างข้อสอบได้ แต่ฟังก์ชันการวิเคราะห์ผลด้วย AI จริงจะเปิดใช้งานเต็มรูปแบบในเวอร์ชันถัดไป"
        />

        {/* Upload + config panel */}
        <Card className="mb-5 border shadow-sm">
          <CardContent className="p-5">
            <div className="grid sm:grid-cols-3 gap-4 mb-4">
              <div>
                <label className="text-xs font-medium text-gray-600 block mb-1">กลุ่มสาระ</label>
                <select
                  value={subject}
                  onChange={e => setSubject(e.target.value)}
                  className="w-full border rounded-lg px-3 py-2 text-sm bg-white focus:ring-2 focus:ring-violet-400"
                >
                  {SUBJECT_OPTIONS.map(s => <option key={s}>{s}</option>)}
                </select>
              </div>
              <div>
                <label className="text-xs font-medium text-gray-600 block mb-1">ชั้นปี</label>
                <select
                  value={grade}
                  onChange={e => setGrade(e.target.value)}
                  className="w-full border rounded-lg px-3 py-2 text-sm bg-white focus:ring-2 focus:ring-violet-400"
                >
                  {GRADE_OPTIONS.map(g => <option key={g}>{g}</option>)}
                </select>
              </div>
              <div>
                <label className="text-xs font-medium text-gray-600 block mb-1">ปีหลักสูตร</label>
                <select
                  value={year}
                  onChange={e => setYear(Number(e.target.value))}
                  className="w-full border rounded-lg px-3 py-2 text-sm bg-white focus:ring-2 focus:ring-violet-400"
                >
                  <option value={2560}>2560 (ปัจจุบัน)</option>
                  <option value={2551}>2551</option>
                </select>
              </div>
            </div>

            {/* Drop zone */}
            <div
              onClick={() => fileRef.current?.click()}
              className={`border-2 border-dashed rounded-xl p-6 text-center cursor-pointer transition-colors
                ${fileName ? "border-violet-300 bg-violet-50" : "border-gray-200 hover:border-violet-300 hover:bg-violet-50/40"}`}
            >
              <input
                ref={fileRef} type="file"
                accept=".pdf,.docx,.txt"
                className="hidden"
                onChange={handleFileChange}
              />
              {fileName ? (
                <div className="flex items-center justify-center gap-2 text-violet-700">
                  <FileText className="w-5 h-5" />
                  <span className="text-sm font-medium">{fileName}</span>
                </div>
              ) : (
                <>
                  <Upload className="w-8 h-8 text-gray-300 mx-auto mb-2" />
                  <p className="text-sm text-gray-500">คลิกหรือลากไฟล์ข้อสอบมาวาง</p>
                  <p className="text-xs text-gray-400 mt-1">รองรับ PDF, DOCX, TXT</p>
                </>
              )}
            </div>

            {/* Scan button (Smart Preview) */}
            <Button
              onClick={handleScan}
              disabled={!fileName || scanning || analyzing}
              variant="outline"
              className="w-full mt-4 border-violet-300 text-violet-700 hover:bg-violet-50 font-semibold py-2.5 rounded-xl"
            >
              {scanning ? (
                <span className="flex items-center gap-2">
                  <span className="w-4 h-4 border-2 border-violet/40 border-t-violet-600 rounded-full animate-spin" />
                  กำลังสกัดข้อมูลเบื้องต้น…
                </span>
              ) : (
                <span className="flex items-center gap-2">
                  <FileText className="w-4 h-4" /> สกัดข้อมูลเบื้องต้น
                </span>
              )}
            </Button>

            <Button
              onClick={handleAnalyze}
              disabled={!fileName || analyzing || scanning}
              className="w-full mt-3 bg-violet-600 hover:bg-violet-700 text-white font-semibold py-2.5 rounded-xl"
            >
              {analyzing ? (
                <span className="flex items-center gap-2">
                  <span className="w-4 h-4 border-2 border-white/40 border-t-white rounded-full animate-spin" />
                  AI กำลังวิเคราะห์…
                </span>
              ) : (
                <span className="flex items-center gap-2">
                  <Sparkles className="w-4 h-4" /> วิเคราะห์ด้วย AI
                </span>
              )}
            </Button>
          </CardContent>
        </Card>

        {/* Scan error */}
        {scanError && (
          <div className="bg-amber-50 border border-amber-200 rounded-lg p-4 text-sm text-amber-700 mb-4">
            <p className="font-medium">สกัดข้อมูลเบื้องต้นไม่สำเร็จ</p>
            <p>{scanError}</p>
          </div>
        )}

        {/* Smart Preview (scan result) */}
        {scanResult && (
          <Card className="mb-5 border border-violet-200 shadow-sm">
            <CardContent className="p-5">
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-sm font-bold text-gray-800 flex items-center gap-2">
                  <FileText className="w-4 h-4 text-violet-600" />
                  ข้อมูลที่สกัดได้เบื้องต้น
                </h2>
                <div className="flex items-center gap-2">
                  <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${
                    scanResult.wave_used === 2
                      ? "bg-blue-50 text-blue-600 ring-1 ring-blue-200"
                      : "bg-gray-50 text-gray-500 ring-1 ring-gray-200"
                  }`}>
                    {scanResult.wave_used === 2 ? "Regex + LLM" : "Regex"}
                  </span>
                  <span className="text-xs text-gray-400">{scanResult.message}</span>
                </div>
              </div>

              {/* Metadata grid */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-4">
                {[
                  { label: "วิชา", value: scanResult.subject_area, fallback: "—" },
                  { label: "ระดับชั้น", value: scanResult.grade_label, fallback: "—" },
                  { label: "ปีการศึกษา", value: scanResult.academic_year, fallback: "—" },
                  { label: "ภาคเรียน", value: scanResult.semester ? `ที่ ${scanResult.semester}` : null, fallback: "—" },
                  { label: "ชื่อข้อสอบ", value: scanResult.exam_title, fallback: "—" },
                  { label: "จำนวนข้อ", value: scanResult.total_items > 0 ? String(scanResult.total_items) : null, fallback: "—" },
                  { label: "หน่วย", value: scanResult.unit_title, fallback: "—" },
                  { label: "ความเชื่อมั่น", value: `${Math.round(scanResult.overall_confidence * 100)}%`, fallback: "—" },
                ].map(({ label, value, fallback }) => (
                  <div key={label} className="bg-gray-50 rounded-lg px-3 py-2">
                    <p className="text-xs text-gray-400 mb-0.5">{label}</p>
                    <p className="text-sm font-medium text-gray-800 truncate" title={value || ""}>
                      {value || fallback}
                    </p>
                  </div>
                ))}
              </div>

              {/* Confidence bar */}
              {scanResult.overall_confidence > 0 && (
                <div className="mb-4">
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-xs text-gray-500">ความเชื่อมั่นโดยรวม</span>
                    <span className="text-xs font-bold text-violet-600">{Math.round(scanResult.overall_confidence * 100)}%</span>
                  </div>
                  <div className="h-2 bg-gray-200 rounded-full overflow-hidden">
                    <div
                      className="h-full rounded-full bg-gradient-to-r from-violet-500 to-blue-400 transition-all"
                      style={{ width: `${Math.round(scanResult.overall_confidence * 100)}%` }}
                    />
                  </div>
                </div>
              )}

              {/* Missing fields warning */}
              {scanResult.missing_fields.length > 0 && (
                <div className="flex items-start gap-2 text-xs text-amber-600 bg-amber-50 rounded-lg px-3 py-2 mb-4">
                  <AlertTriangle className="w-4 h-4 flex-shrink-0 mt-0.5" />
                  <div>
                    <span className="font-medium">ข้อมูลที่ยังไม่พบ:</span>{" "}
                    {scanResult.missing_fields.join(", ")}
                  </div>
                </div>
              )}

              {/* Curriculum alignment */}
              {scanResult.curriculum_alignment && (
                <div className="bg-blue-50 rounded-lg px-3 py-2 text-xs text-blue-700">
                  <span className="font-medium">OBEC Alignment:</span>{" "}
                  {scanResult.curriculum_alignment.strand || "—"} • {scanResult.curriculum_alignment.standard_code || "—"}
                  {scanResult.curriculum_alignment.indicator_ids.length > 0 && (
                    <span className="text-blue-500"> ({scanResult.curriculum_alignment.indicator_ids.length} ตัวชี้วัด)</span>
                  )}
                </div>
              )}
            </CardContent>
          </Card>
        )}

        {/* Error */}
        {error && (
          <div className="bg-red-50 border border-red-200 rounded-lg p-4 text-sm text-red-600 mb-4">
            <p className="font-medium">เกิดข้อผิดพลาด</p>
            <p>{error}</p>
          </div>
        )}

        {/* Results */}
        {result && (
          <>
            {/* Summary cards */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-5">
              {[
                { label: "ตัวชี้วัดทั้งหมด", value: result.total_indicators, color: "text-gray-800", bg: "bg-white" },
                { label: "ครอบคลุม", value: result.covered, color: "text-emerald-600", bg: "bg-emerald-50" },
                { label: "บางส่วน", value: result.partial, color: "text-amber-600", bg: "bg-amber-50" },
                { label: "ไม่พบ", value: result.missing, color: "text-red-500", bg: "bg-red-50" },
              ].map(({ label, value, color, bg }) => (
                <Card key={label} className={`border shadow-sm ${bg}`}>
                  <CardContent className="p-4 text-center">
                    <p className={`text-3xl font-bold ${color}`}>{value}</p>
                    <p className="text-xs text-gray-500 mt-1">{label}</p>
                  </CardContent>
                </Card>
              ))}
            </div>

            {/* Coverage bar */}
            <div className="mb-5">
              <div className="flex items-center justify-between mb-1.5">
                <span className="text-sm font-medium text-gray-700">ความครอบคลุมโดยรวม</span>
                <span className="text-sm font-bold text-violet-600">{coveragePct}%</span>
              </div>
              <div className="h-3 bg-gray-200 rounded-full overflow-hidden">
                <div
                  className="h-full rounded-full transition-all duration-700 bg-gradient-to-r from-violet-500 to-blue-400"
                  style={{ width: `${coveragePct}%` }}
                />
              </div>
            </div>

            {/* AI suggestion */}
            <div
              className="bg-gradient-to-br from-violet-50 to-blue-50 border border-violet-100 rounded-xl mb-5 overflow-hidden"
            >
              <button
                onClick={() => setShowSuggestion(!showSuggestion)}
                className="w-full flex items-center justify-between px-4 py-3 text-left"
              >
                <span className="flex items-center gap-2 text-sm font-semibold text-violet-700">
                  <Sparkles className="w-4 h-4" /> คำแนะนำจาก AI
                </span>
                {showSuggestion ? <ChevronUp className="w-4 h-4 text-violet-400" /> : <ChevronDown className="w-4 h-4 text-violet-400" />}
              </button>
              {showSuggestion && (
                <p className="px-4 pb-4 text-sm text-gray-700 leading-relaxed">
                  {result.ai_suggestion}
                </p>
              )}
            </div>

            {/* Filter chips */}
            <div className="flex gap-2 mb-4 flex-wrap">
              {(["all", "covered", "partial", "missing"] as const).map(s => (
                <button
                  key={s}
                  onClick={() => setFilterStatus(s)}
                  className={`px-3 py-1.5 rounded-full text-xs font-medium border transition-colors
                    ${filterStatus === s
                      ? "bg-violet-600 text-white border-violet-600"
                      : "bg-white text-gray-600 border-gray-200 hover:border-violet-300"}`}
                >
                  {s === "all" ? "ทั้งหมด" : STATUS_CONFIG[s].label}
                  {s !== "all" && (
                    <span className="ml-1.5 opacity-70">
                      ({s === "covered" ? result.covered : s === "partial" ? result.partial : result.missing})
                    </span>
                  )}
                </button>
              ))}
            </div>

            {/* Indicator table */}
            <Card className="border shadow-sm overflow-hidden">
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="bg-gray-50 border-b text-xs text-gray-500 font-medium">
                      <th className="text-left px-4 py-2.5">ตัวชี้วัด</th>
                      <th className="text-left px-4 py-2.5">คำอธิบาย</th>
                      <th className="text-left px-4 py-2.5 whitespace-nowrap">ข้อสอบที่วัด</th>
                      <th className="text-left px-4 py-2.5">สถานะ</th>
                      <th className="text-left px-4 py-2.5">ความเชื่อมั่น</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-100">
                    {displayed.map(ind => {
                      const cfg = STATUS_CONFIG[ind.status];
                      return (
                        <tr key={ind.indicator_number} className="hover:bg-gray-50 transition-colors">
                          <td className="px-4 py-3 whitespace-nowrap">
                            <span className="font-mono text-xs font-semibold text-blue-600 bg-blue-50 px-2 py-0.5 rounded">
                              {ind.indicator_number}
                            </span>
                          </td>
                          <td className="px-4 py-3 text-gray-700 max-w-[280px]">
                            <p className="line-clamp-2 text-xs leading-snug">{ind.indicator_description}</p>
                          </td>
                          <td className="px-4 py-3 text-xs text-gray-500 whitespace-nowrap">
                            {ind.matched_question ?? <span className="text-red-400">—</span>}
                          </td>
                          <td className="px-4 py-3">
                            <span className={`inline-flex items-center gap-1 text-xs font-medium px-2 py-0.5 rounded-full ring-1 ${cfg.color} ${cfg.bg} ${cfg.ring}`}>
                              {cfg.icon}
                              {cfg.label}
                            </span>
                          </td>
                          <td className="px-4 py-3">
                            <ConfidenceBar value={ind.confidence} />
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </Card>
          </>
        )}
      </div>
    </div>
  );
}
