"use client";

import { useState, useEffect, useCallback } from "react";
import {
  X,
  Loader2,
  Download,
  FileSpreadsheet,
  FileText,
  FileType,
  AlertTriangle,
  TrendingUp,
  TrendingDown,
  Activity,
  Award,
  Users,
  BarChart3,
  Sparkles,
  Copy,
  Check,
  ChevronDown,
  Target,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { kruApi } from "@/lib/kru-api";
import { useFontSize } from "@/lib/accessibility/font-size-provider";

export interface StudentDiagnostic {
  student_index: number;
  anonymized_id: string;
  strengths?: string[];
  weaknesses?: string[];
  remediation_plan?: string;
  behavioral_strength?: string;
  behavioral_weakness?: string;
  wpa_individual_plan?: string;
}

export interface AIDiagnostic {
  classroom_overview_insight?: string;
  classroom_learning_profile?: string;
  wpa_teaching_adjustments?: {
    activity_tuning?: string;
    peer_matching?: string;
    remediation_strategy?: string;
  };
  student_diagnostics: StudentDiagnostic[];
  usage_metadata?: {
    promptTokenCount?: number;
    candidatesTokenCount?: number;
    totalTokenCount?: number;
  };
  _error?: string;
}

export interface ReportCardDetail {
  id: string;
  title: string;
  source_filename?: string;
  classroom_name?: string;
  academic_year?: string;
  saved_count?: number;
  statistics?: {
    mean: number;
    sd: number;
    max: number;
    min: number;
    pass_rate: number;
    count: number;
  };
  grouping?: {
    high: { count: number; pct: number };
    medium: { count: number; pct: number };
    low: { count: number; pct: number };
    total: number;
  };
  item_analysis?: Array<{
    item_no: number;
    difficulty_p: number;
    discrimination_r: number;
    mean_score: number;
    flag: string | null;
    bloom_level?: string;
    obec_indicator_code?: string;
    obec_indicator_text?: string;
    obec_indicators?: string[];
    max_points?: number;
    title?: string;
  }>;
  records?: Array<{
    student_name: string;
    anonymized_id: string;
    total_score: number;
    max_score: number;
    scores: number[];
    classroom: string;
  }>;
  assessment_type?: string;
  exam_date?: string;
  created_at?: string;
}

export interface DetailedReportModalProps {
  open: boolean;
  onClose: () => void;
  data: ReportCardDetail | null;
  loading: boolean;
  onDownload: (format: "excel" | "pdf" | "docx", sections?: string[]) => void;
  downloading: boolean;
}

// Helper to parse DB indicator ID like "ป2_ต1.1_G01" into "ต 1.1 ป.2/1"
function parseObecId(id: string): string | null {
  if (!id) return null;
  // Match pattern: grade(ป/ม)+number + optional subject name + standard code (e.g. ต1.1) + G+number
  const match = id.match(/^(ป|ม)(\d+)_(?:[ก-๙]+_)?([ก-๙])(\d+\.\d+)_G(\d+)$/i);
  if (match) {
    const gradeType = match[1] || "";
    const gradeNum = match[2] || "";
    const subjChar = match[3] || "";
    const stdNum = match[4] || "";
    const indicatorNum = parseInt(match[5] || "0", 10);
    return `${subjChar} ${stdNum} ${gradeType}.${gradeNum}/${indicatorNum}`;
  }
  return null;
}

// ── Helper: Resolve proper OBEC indicator code from item analysis ──
function resolveObecCode(ia: {
  obec_indicator_code?: string;
  obec_indicators?: string[];
  obec_indicator_text?: string;
  title?: string;
}): string | null {
  const raw = ia.obec_indicator_code;
  
  // 1. If raw code looks like a proper OBEC code, return it
  if (raw && !/^\d+$/.test(raw)) {
    const parsed = parseObecId(raw);
    if (parsed) return parsed;
    return raw;
  }
  
  // 2. Try to find a proper code from obec_indicators array
  if (ia.obec_indicators?.length) {
    for (const c of ia.obec_indicators) {
      if (c) {
        const parsed = parseObecId(c);
        if (parsed) return parsed;
        if (!/^\d+$/.test(c)) return c;
      }
    }
  }

  // 3. Try to extract from text description (e.g. "ต 1.1 ป.2/1 เข้าใจ...")
  if (ia.obec_indicator_text) {
    const match = ia.obec_indicator_text.match(/([ก-๙]\s*\d+\.\d+\s*[ปม]\.?\s*\d+\/\d+)/);
    if (match && match[1]) {
      return match[1].replace(/\s+/g, ' ').replace(/([ปม])\s*([^.])/g, '$1.$2');
    }
  }

  // 4. Try to extract from title
  if (ia.title) {
    const match = ia.title.match(/([ก-๙]\s*\d+\.\d+\s*[ปม]\.?\s*\d+\/\d+)/);
    if (match && match[1]) {
      return match[1].replace(/\s+/g, ' ').replace(/([ปม])\s*([^.])/g, '$1.$2');
    }
  }

  // Fall back to raw code even if it's just a number
  return raw || null;
}

// ── Helper: Compute per-student OBEC indicator mastery ──
function computeObecMastery(
  studentScores: number[],
  itemAnalysis: Array<{
    obec_indicator_code?: string;
    obec_indicators?: string[];
    obec_indicator_text?: string;
    max_points?: number;
    item_no: number;
    title?: string;
  }>
): Record<string, { pct: number; total: number; correct: number }> {
  const mastery: Record<string, { pct: number; total: number; correct: number }> = {};
  for (const ia of itemAnalysis) {
    const code = resolveObecCode(ia);
    if (!code) continue;
    const idx = ia.item_no - 1;
    const score = studentScores[idx];
    if (score === undefined) continue;
    const maxPts = ia.max_points || 1;
    if (!mastery[code]) mastery[code] = { pct: 0, total: 0, correct: 0 };
    mastery[code].total += 1;
    if (score / maxPts >= 0.5) mastery[code].correct += 1;
  }
  for (const code of Object.keys(mastery)) {
    const m = mastery[code];
    if (m) m.pct = m.total > 0 ? Math.round((m.correct / m.total) * 100) : 0;
  }
  return mastery;
}

// ── Helper: Compute per-student Bloom's cognitive domain pass/fail ──
function computeBloomMastery(
  studentScores: number[],
  itemAnalysis: Array<{ bloom_level?: string; max_points?: number; item_no: number }>
): Record<string, { passed: boolean; pct: number }> {
  const mastery: Record<string, { total: number; correct: number; pct: number; passed: boolean }> = {};
  for (const ia of itemAnalysis) {
    const level = ia.bloom_level;
    if (!level) continue;
    const idx = ia.item_no - 1;
    const score = studentScores[idx];
    if (score === undefined) continue;
    const maxPts = ia.max_points || 1;
    if (!mastery[level]) mastery[level] = { total: 0, correct: 0, pct: 0, passed: false };
    mastery[level].total += 1;
    if (score / maxPts >= 0.5) mastery[level].correct += 1;
  }
  for (const level of Object.keys(mastery)) {
    const m = mastery[level];
    if (m) {
      m.pct = m.total > 0 ? Math.round((m.correct / m.total) * 100) : 0;
      m.passed = m.pct >= 50;
    }
  }
  return mastery;
}

// ── Helper: Clean AI text by stripping parenthetical score/percentage data ──
function cleanAiText(text: string): string {
  if (!text) return "";
  return text
    .replace(/\s*\([^)]*\d[^)]*%[^)]*\)\s*/g, " ")
    .replace(/\s*\([^)]*\d+\/\d+[^)]*\)\s*/g, " ")
    .replace(/\s*\(\s*\d+\s*%\s*\)\s*/g, " ")
    .replace(/\s{2,}/g, " ")
    .trim();
}

export function DetailedReportModal({
  open,
  onClose,
  data,
  loading,
  onDownload,
  downloading,
}: DetailedReportModalProps) {
  const { contentScaleValue } = useFontSize();
  const [aiDiagnostic, setAiDiagnostic] = useState<AIDiagnostic | null>(null);
  const [aiLoading, setAiLoading] = useState(false);
  const [aiError, setAiError] = useState<string | null>(null);
  const [copiedCards, setCopiedCards] = useState<Set<number>>(new Set());
  const [activeTab, setActiveTab] = useState<0 | 1 | 2>(0);
  const [showExportDialog, setShowExportDialog] = useState(false);
  const [exportFormat, setExportFormat] = useState<"excel" | "pdf" | "docx">("docx");
  const [exportSections, setExportSections] = useState({
    stats: true,
    ai: true,
    raw: false,
  });

  useEffect(() => {
    if (!open || !data?.id) return;
    setAiDiagnostic(null);
    setAiError(null);
    setCopiedCards(new Set());
    (async () => {
      try {
        const res = await kruApi.getCachedAIDiagnostic(data.id);
        const cached = (res as any)?.data;
        if (cached?.classroom_overview_insight || cached?.classroom_learning_profile) {
          setAiDiagnostic(cached);
        }
      } catch {
        // No cached diagnostic yet
      }
    })();
  }, [open, data?.id]);

  const handleGenerateAI = useCallback(async () => {
    if (!data?.id) return;
    setAiLoading(true);
    setAiError(null);
    try {
      const res = await kruApi.generateAIDiagnostic(data.id);
      const result = (res as any)?.data;
      if (result?._error) {
        setAiError(result._error);
      }
      setAiDiagnostic(result);
    } catch (err: any) {
      const msg = err?.response?.data?.detail || err?.message || "เกิดข้อผิดพลาดในการวิเคราะห์ AI";
      setAiError(msg);
    } finally {
      setAiLoading(false);
    }
  }, [data?.id]);

  const handleCopyDiagnostic = (studentIdx: number, text: string) => {
    navigator.clipboard.writeText(text);
    setCopiedCards((prev) => new Set(prev).add(studentIdx));
    setTimeout(() => {
      setCopiedCards((prev) => {
        const next = new Set(prev);
        next.delete(studentIdx);
        return next;
      });
    }, 2000);
  };

  if (!open) return null;

  const stats = data?.statistics;
  const grouping = data?.grouping;
  const itemAnalysis = data?.item_analysis || [];
  const records = data?.records || [];

  const hasValidItemData = itemAnalysis.length > 0 && itemAnalysis.some(ia =>
    (ia.difficulty_p !== undefined && ia.difficulty_p !== null && ia.difficulty_p > 0) ||
    (ia.mean_score !== undefined && ia.mean_score !== null && ia.mean_score > 0)
  );

  // Build OBEC indicator code → text lookup for hover tooltips
  // Also build display name map (raw code → proper OBEC code)
  const obecTextMap: Record<string, string> = {};
  const obecDisplayMap: Record<string, string> = {};
  for (const ia of itemAnalysis) {
    const resolvedCode = resolveObecCode(ia);
    if (!resolvedCode) continue;
    // Map raw code → resolved code for display
    const rawCode = ia.obec_indicator_code || "";
    if (rawCode && rawCode !== resolvedCode) {
      obecDisplayMap[rawCode] = resolvedCode;
    }
    // Build tooltip text: prefer obec_indicator_text, fall back to title or indicators list
    const text = ia.obec_indicator_text
      || (ia.obec_indicators?.length ? ia.obec_indicators.join(", ") : "")
      || ia.title
      || "";
    if (text && text !== resolvedCode) {
      obecTextMap[resolvedCode] = text;
    }
  }

  const fmt = (v: number | undefined, digits = 1) =>
    typeof v === "number" ? v.toFixed(digits) : "-";

  const getPerformanceLevel = (pct: number) => {
    if (pct >= 80) return { label: "เก่ง", color: "text-emerald-600 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-950/40" };
    if (pct >= 60) return { label: "ปานกลาง", color: "text-amber-600 dark:text-amber-400 bg-amber-50 dark:bg-amber-950/40" };
    if (pct >= 50) return { label: "ต้องปรับปรุง", color: "text-orange-600 dark:text-orange-400 bg-orange-50 dark:bg-orange-950/40" };
    return { label: "อ่อน", color: "text-red-600 dark:text-red-400 bg-red-50 dark:bg-red-950/40" };
  };

  const getStudentDiagnostic = (idx: number): StudentDiagnostic | null => {
    if (!aiDiagnostic?.student_diagnostics) return null;
    return (
      aiDiagnostic.student_diagnostics.find(
        (d) => d.student_index === idx + 1 || d.anonymized_id === records[idx]?.anonymized_id
      ) || null
    );
  };

  return (
    <div className="fixed inset-0 bg-black/70 backdrop-blur-sm z-50 flex items-center justify-center p-4">
      <div
        className="bg-card text-card-foreground border border-border rounded-2xl shadow-2xl w-full max-w-6xl mx-4 max-h-[95vh] overflow-y-auto transition-colors"
        onClick={(e) => e.stopPropagation()}
        style={{ "--text-scale": contentScaleValue } as React.CSSProperties}
      >
        {/* Header */}
        <div className="sticky top-0 bg-card border-b border-border px-6 py-4 flex items-center justify-between z-10">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-purple-50 dark:bg-purple-950/50 rounded-xl flex items-center justify-center border border-purple-200 dark:border-purple-800">
              <BarChart3 className="w-5 h-5 text-purple-600 dark:text-purple-400" />
            </div>
            <div>
              <h2 className="text-base font-bold text-foreground">รายงานและบทวิเคราะห์คุณภาพข้อสอบฉบับเต็ม</h2>
              <p className="text-xs text-muted-foreground">วิเคราะห์ผลสัมฤทธิ์และคุณภาพข้อสอบประจำชุดสอบ</p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <div className="relative">
              <button
                onClick={() => setShowExportDialog(!showExportDialog)}
                disabled={downloading}
                className="flex items-center gap-1.5 px-3 py-2 text-xs font-semibold text-white bg-purple-600 hover:bg-purple-700 dark:bg-purple-600 dark:hover:bg-purple-500 border border-purple-700 rounded-xl disabled:opacity-50 transition-all shadow-sm"
              >
                {downloading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Download className="w-3.5 h-3.5" />}
                ส่งออกรายงานวิชาการ
                <ChevronDown className="w-3 h-3" />
              </button>

              {showExportDialog && (
                <>
                  <div className="fixed inset-0 z-40" onClick={() => setShowExportDialog(false)} />
                  <div className="absolute right-0 top-full mt-2 w-80 bg-card text-card-foreground rounded-2xl shadow-2xl border border-border z-50 overflow-hidden">
                    {/* Format Selection */}
                    <div className="px-4 py-3 border-b border-border">
                      <p className="text-xs font-bold text-foreground mb-2">เลือกฟอร์แมตไฟล์</p>
                      <div className="grid grid-cols-3 gap-2">
                        {[
                          { key: "docx", label: "Word", icon: FileType, color: "text-blue-600 dark:text-blue-400" },
                          { key: "pdf", label: "PDF", icon: FileText, color: "text-red-600 dark:text-red-400" },
                          { key: "excel", label: "Excel", icon: FileSpreadsheet, color: "text-emerald-600 dark:text-emerald-400" },
                        ].map((f) => {
                          const Icon = f.icon;
                          const isActive = exportFormat === f.key;
                          return (
                            <button
                              key={f.key}
                              onClick={() => setExportFormat(f.key as any)}
                              className={cn(
                                "flex flex-col items-center gap-1 py-2.5 rounded-xl border transition-all",
                                isActive
                                  ? "border-purple-400 bg-purple-50 dark:bg-purple-950/50 ring-1 ring-purple-200 dark:ring-purple-800"
                                  : "border-border hover:border-muted-foreground/30"
                              )}
                            >
                              <Icon className={cn("w-5 h-5", f.color)} />
                              <span className={cn("text-xxs font-semibold", isActive ? "text-purple-700 dark:text-purple-300" : "text-muted-foreground")}>
                                {f.label}
                              </span>
                            </button>
                          );
                        })}
                      </div>
                    </div>

                    {/* Section Selection */}
                    <div className="px-4 py-3 border-b border-border">
                      <p className="text-xs font-bold text-foreground mb-2">เลือกส่วนประกอบที่ต้องการส่งออก</p>
                      <div className="space-y-2">
                        {[
                          { key: "stats", label: "ส่วนที่ 1: สรุปเมทริกซ์สถิติและตารางคุณภาพข้อสอบ (p, r)", defaultChecked: true },
                          { key: "ai", label: "ส่วนที่ 2: บทวิเคราะห์ AI เชิงลึกและแผนซ่อมเสริมรายบุคคล", defaultChecked: true },
                          { key: "raw", label: "ส่วนที่ 3: ตารางคะแนนดิบรายบุคคล (Raw Data Matrix)", defaultChecked: false },
                        ].map((s) => (
                          <label
                            key={s.key}
                            className="flex items-start gap-2 cursor-pointer hover:bg-accent/50 rounded-lg px-2 py-1.5 transition-colors"
                          >
                            <input
                              type="checkbox"
                              checked={exportSections[s.key as keyof typeof exportSections]}
                              onChange={(e) =>
                                setExportSections((prev) => ({ ...prev, [s.key]: e.target.checked }))
                              }
                              className="mt-0.5 w-4 h-4 rounded border-input bg-background text-purple-600 focus:ring-purple-400"
                            />
                            <span className="text-xs-minus text-muted-foreground leading-relaxed">{s.label}</span>
                          </label>
                        ))}
                      </div>
                    </div>

                    {/* Download Button */}
                    <div className="px-4 py-3">
                      <button
                        onClick={() => {
                          const sections = Object.entries(exportSections)
                            .filter(([_, v]) => v)
                            .map(([k]) => k);
                          onDownload(exportFormat, sections);
                          setShowExportDialog(false);
                        }}
                        disabled={downloading}
                        className="w-full bg-purple-600 hover:bg-purple-700 disabled:opacity-50 text-white text-xs font-bold py-2.5 rounded-xl transition-all flex items-center justify-center gap-2"
                      >
                        {downloading ? (
                          <>
                            <Loader2 className="w-3.5 h-3.5 animate-spin" />
                            กำลังดาวน์โหลด...
                          </>
                        ) : (
                          <>
                            <Download className="w-3.5 h-3.5" />
                            ดาวน์โหลดรายงาน
                          </>
                        )}
                      </button>
                    </div>
                  </div>
                </>
              )}
            </div>
            <button onClick={onClose} className="text-muted-foreground hover:text-foreground p-1 ml-1 transition-colors">
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>

        {loading ? (
          <div className="flex flex-col items-center justify-center py-24">
            <Loader2 className="w-10 h-10 text-purple-500 animate-spin mb-4" />
            <p className="text-sm font-medium text-muted-foreground">กำลังโหลดรายงาน...</p>
          </div>
        ) : !data ? (
          <div className="py-20 text-center text-muted-foreground text-sm">ไม่พบข้อมูลรายงาน</div>
        ) : (
          <div className="px-6 py-5 space-y-6">
            {/* Report Info Bar */}
            <div className="bg-muted/40 border border-border rounded-2xl p-5 mb-6 flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
              {/* Left Side: Clean Context & Title */}
              <div className="flex flex-col space-y-1">
                <span className="text-xl font-bold text-foreground">
                  {(() => {
                    let titleStr = data.title || "";
                    let typeStr = data.assessment_type || "";
                      
                      // Clean up "ป.2/1" and "2569" patterns (along with parentheses if any)
                      const cleanNoise = (s: string) =>
                        s.replace(/\(\s*ป\.2\/1\s*\)/g, "")
                         .replace(/ป\.2\/1/g, "")
                         .replace(/\(\s*2569\s*\)/g, "")
                         .replace(/2569/g, "")
                         .trim();
                         
                      titleStr = cleanNoise(titleStr);
                      typeStr = cleanNoise(typeStr);

                      // Extract exam name if it contains "Score Report" (case-insensitive)
                      const scoreReportPattern = /Score\s*Report/i;
                      if (scoreReportPattern.test(titleStr)) {
                        // Remove "Score Report" and typical separator chars (- or :)
                        let examName = titleStr
                          .replace(scoreReportPattern, "")
                          .replace(/^\s*[-:]\s*/, "")
                          .replace(/\s*[-:]\s*$/, "")
                          .replace(/\s+/g, " ")
                          .trim();
                        
                        // If titleStr only contained "Score Report" without the exam name, use typeStr
                        if (!examName && typeStr) {
                          examName = typeStr;
                        }
                        
                        return examName ? `Score Report: ${examName}` : "Score Report";
                      }
                      
                      // Fallback: If "Score Report" isn't in title at all, format as "Score Report: [Title]"
                      return titleStr ? `Score Report: ${titleStr}` : "Score Report";
                    })()}
                  </span>
                <p className="text-sm font-medium text-muted-foreground">
                  {data.source_filename
                    ? data.source_filename.replace(/\.[^/.]+$/, "")
                    : "ระบบวิเคราะห์ผลสัมฤทธิ์และศูนย์วินิจฉัยการเรียนรู้เชิงลึกด้วย AI"}
                </p>
              </div>

              {/* Right Side: Grid Data Badges */}
              <div className="md:w-auto w-full text-right">
                <div className="bg-card border border-border p-3 rounded-xl shadow-sm inline-block text-left w-full md:w-auto text-card-foreground">
                  <div className="grid grid-cols-2 gap-x-6 gap-y-2 text-xs text-muted-foreground">
                    <div className="flex items-center gap-1.5">
                      <span className="shrink-0">🏫 ห้องเรียน:</span>
                      <span className="font-semibold text-foreground">{data.classroom_name || "-"}</span>
                    </div>
                    <div className="flex items-center gap-1.5">
                      <span className="shrink-0">👥 นักเรียน:</span>
                      <span className="font-semibold text-foreground">{data.saved_count || 0} คน</span>
                    </div>
                    <div className="flex items-center gap-1.5">
                      <span className="shrink-0">📅 วันที่สอบ:</span>
                      <span className="font-semibold text-foreground">
                        {data.exam_date
                          ? new Date(data.exam_date).toLocaleDateString("th-TH", {
                              day: "2-digit",
                              month: "short",
                              year: "numeric",
                            })
                          : "-"}
                      </span>
                    </div>
                    <div className="flex items-center gap-1.5">
                      <span className="shrink-0">🎓 ปีการศึกษา:</span>
                      <span className="font-semibold text-foreground">{data.academic_year || "-"}</span>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            {/* ════════════════ Tab Navigation ════════════════ */}
            <div className="flex gap-1 border-b border-border">
              {[
                { idx: 0, label: "📊 ผลสัมฤทธิ์และสถิติห้องเรียน" },
                { idx: 1, label: "🤖 ศูนย์วินิจฉัยการเรียนรู้เชิงลึกด้วย AI" },
                { idx: 2, label: "📋 คะแนนดิบรายบุคคล" },
              ].map((tab) => (
                <button
                  key={tab.idx}
                  onClick={() => setActiveTab(tab.idx as 0 | 1 | 2)}
                  className={cn(
                    "px-4 py-2.5 text-xs font-bold transition-all border-b-2 -mb-px",
                    activeTab === tab.idx
                      ? "border-purple-600 dark:border-purple-400 text-purple-700 dark:text-purple-300 bg-purple-50/50 dark:bg-purple-950/40 rounded-t-lg"
                      : "border-transparent text-muted-foreground hover:text-foreground hover:bg-accent/50"
                  )}
                >
                  {tab.label}
                </button>
              ))}
            </div>

            {/* ════════════════ Tab 1: Academic & Test Quality ════════════════ */}
            {activeTab === 0 && (
              <div className="space-y-6">
                {/* Stat Cards */}
                <div className="space-y-3">
                  <div className="flex items-center gap-2">
                    <Activity className="w-4 h-4 text-purple-600 dark:text-purple-400" />
                    <h3 className="text-sm font-bold text-foreground">สถิติขั้นสูงและการกระจายคะแนน</h3>
                  </div>
                  <div className="grid grid-cols-5 gap-3">
                    {[
                      { label: "ค่าเฉลี่ย (Mean)", value: fmt(stats?.mean), icon: TrendingUp, color: "emerald" },
                      { label: "ส่วนเบี่ยงเบน (SD)", value: fmt(stats?.sd), icon: Activity, color: "blue" },
                      { label: "คะแนนสูงสุด (Max)", value: fmt(stats?.max, 0), icon: Award, color: "purple" },
                      { label: "คะแนนต่ำสุด (Min)", value: fmt(stats?.min, 0), icon: TrendingDown, color: "orange" },
                      { label: "อัตราสอบผ่าน (Pass Rate)", value: `${fmt(stats?.pass_rate, 0)}%`, icon: Users, color: "teal" },
                    ].map((s) => {
                      const Icon = s.icon;
                      return (
                        <div
                          key={s.label}
                          className={cn(
                            "rounded-xl border p-3 text-center transition-colors",
                            s.color === "emerald" && "bg-emerald-50 dark:bg-emerald-950/40 border-emerald-100 dark:border-emerald-800/50",
                            s.color === "blue" && "bg-blue-50 dark:bg-blue-950/40 border-blue-100 dark:border-blue-800/50",
                            s.color === "purple" && "bg-purple-50 dark:bg-purple-950/40 border-purple-100 dark:border-purple-800/50",
                            s.color === "orange" && "bg-orange-50 dark:bg-orange-950/40 border-orange-100 dark:border-orange-800/50",
                            s.color === "teal" && "bg-teal-50 dark:bg-teal-950/40 border-teal-100 dark:border-teal-800/50"
                          )}
                        >
                          <Icon className={cn(
                            "w-4 h-4 mx-auto mb-1.5",
                            s.color === "emerald" && "text-emerald-500 dark:text-emerald-400",
                            s.color === "blue" && "text-blue-500 dark:text-blue-400",
                            s.color === "purple" && "text-purple-500 dark:text-purple-400",
                            s.color === "orange" && "text-orange-500 dark:text-orange-400",
                            s.color === "teal" && "text-teal-500 dark:text-teal-400"
                          )} />
                          <p className="text-lg font-bold text-foreground">{s.value}</p>
                          <p className="text-xxs text-muted-foreground mt-0.5">{s.label}</p>
                        </div>
                      );
                    })}
                  </div>

                  {/* Grouping Distribution Bar */}
                  {grouping && (
                    <div className="bg-card border border-border rounded-xl p-4 text-card-foreground">
                      <p className="text-xs font-semibold text-muted-foreground mb-3">การกระจายผลสัมฤทธิ์</p>
                      <div className="space-y-2">
                        {[
                          { label: "เก่ง (≥80%)", data: grouping.high, color: "bg-emerald-500", textColor: "text-emerald-700 dark:text-emerald-300" },
                          { label: "ปานกลาง (60-79%)", data: grouping.medium, color: "bg-amber-500", textColor: "text-amber-700 dark:text-amber-300" },
                          { label: "ต้องปรับปรุง (<60%)", data: grouping.low, color: "bg-red-500", textColor: "text-red-700 dark:text-red-300" },
                        ].map((g) => (
                          <div key={g.label} className="flex items-center gap-3">
                            <span className="text-xs text-muted-foreground w-40 shrink-0">{g.label}</span>
                            <div className="flex-1 h-6 bg-muted rounded-lg overflow-hidden relative">
                              <div
                                className={cn("h-full rounded-lg transition-all duration-700", g.color)}
                                style={{ width: `${g.data?.pct || 0}%` }}
                              />
                            </div>
                            <span className={cn("text-xs font-bold w-20 text-right", g.textColor)}>
                              {g.data?.count || 0} คน ({fmt(g.data?.pct, 0)}%)
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>

                {/* Item Analysis Table */}
                {itemAnalysis.length > 0 ? (
                  hasValidItemData ? (
                    <div className="space-y-3">
                      <div className="flex items-center gap-2">
                        <AlertTriangle className="w-4 h-4 text-amber-600 dark:text-amber-400" />
                        <h3 className="text-sm font-bold text-foreground">วิเคราะห์คุณภาพข้อสอบรายข้อ (p & r)</h3>
                      </div>
                      <div className="overflow-x-auto border border-border rounded-xl">
                        <table className="w-full text-sm">
                          <thead>
                            <tr className="bg-muted/60 border-b border-border">
                              <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs w-12">ข้อที่</th>
                              <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs w-20">ความยาก (p)</th>
                              <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs w-20">อำนาจจำแนก (r)</th>
                              <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs w-16">คะแนนเต็ม</th>
                              <th className="text-left px-3 py-2.5 font-semibold text-muted-foreground text-xs">Bloom</th>
                              <th className="text-left px-3 py-2.5 font-semibold text-muted-foreground text-xs">ตัวชี้วัด OBEC</th>
                              <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs w-32">สถานะ</th>
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-border">
                            {itemAnalysis.map((ia, i) => {
                              const p = ia.difficulty_p;
                              const r = ia.discrimination_r;
                              const flags: { text: string; color: string }[] = [];
                              if (p < 0.3) flags.push({ text: "ยากเกินเกณฑ์", color: "bg-orange-100 dark:bg-orange-950/60 text-orange-700 dark:text-orange-300" });
                              if (p > 0.8) flags.push({ text: "ง่ายเกินเกณฑ์", color: "bg-blue-100 dark:bg-blue-950/60 text-blue-700 dark:text-blue-300" });
                              if (r < 0.2) flags.push({ text: "อำนาจจำแนกต่ำ", color: "bg-red-100 dark:bg-red-950/60 text-red-700 dark:text-red-300" });

                              return (
                                <tr key={i} className="hover:bg-accent/50 transition-colors">
                                  <td className="text-center px-3 py-2 text-xs font-bold text-foreground">{ia.item_no}</td>
                                  <td className="text-center px-3 py-2 text-xs">
                                    <span className={cn(
                                      "font-bold",
                                      p < 0.3 ? "text-orange-600 dark:text-orange-400" : p > 0.8 ? "text-blue-600 dark:text-blue-400" : "text-foreground"
                                    )}>
                                      {fmt(p, 3)}
                                    </span>
                                  </td>
                                  <td className="text-center px-3 py-2 text-xs">
                                    <span className={cn(
                                      "font-bold",
                                      r < 0.2 ? "text-red-600 dark:text-red-400" : "text-foreground"
                                    )}>
                                      {fmt(r, 3)}
                                    </span>
                                  </td>
                                  <td className="text-center px-3 py-2 text-xs text-muted-foreground">{fmt(ia.max_points, 0)}</td>
                                  <td className="px-3 py-2 text-xs">
                                    {ia.bloom_level && (
                                      <span className="bg-purple-100 dark:bg-purple-950/60 text-purple-700 dark:text-purple-300 px-1.5 py-0.5 rounded font-medium">
                                        {ia.bloom_level}
                                      </span>
                                    )}
                                  </td>
                                  <td className="px-3 py-2 text-xs">
                                    {ia.obec_indicator_code && (
                                      <span className="bg-teal-100 dark:bg-teal-950/60 text-teal-700 dark:text-teal-300 px-1.5 py-0.5 rounded font-medium">
                                        {ia.obec_indicator_code}
                                      </span>
                                    )}
                                    {ia.obec_indicator_text && (
                                      <span className="text-muted-foreground ml-1 text-xxs">{ia.obec_indicator_text}</span>
                                    )}
                                  </td>
                                  <td className="text-center px-3 py-2">
                                    {flags.length > 0 ? (
                                      <div className="flex flex-col gap-0.5 items-center">
                                        {flags.map((f, j) => (
                                          <span key={j} className={cn("text-xs px-1.5 py-0.5 rounded-full font-medium inline-flex items-center gap-0.5", f.color)}>
                                            ⚠️ {f.text}
                                          </span>
                                        ))}
                                      </div>
                                    ) : (
                                      <span className="text-xs text-emerald-600 dark:text-emerald-400 font-medium">✓ ปกติ</span>
                                    )}
                                  </td>
                                </tr>
                              );
                            })}
                          </tbody>
                        </table>
                      </div>
                    </div>
                  ) : (
                    <div className="bg-muted/40 border border-border rounded-2xl p-5 text-center space-y-2">
                      <p className="text-sm font-bold text-foreground">📊 ผลการวิเคราะห์รายข้อสอบ</p>
                      <p className="text-xs text-muted-foreground leading-relaxed max-w-lg mx-auto">
                        รายงานนี้อัปโหลดในรูปแบบคะแนนสอบรวม (Total Score Sheet) ระบบจึงประมวลผลและนำเสนอข้อมูลสถิติภาพรวมและการกระจายผลสัมฤทธิ์ของสายชั้นได้สมบูรณ์ แต่ไม่สามารถวิเคราะห์รายละเอียดค่าความยากง่าย (p), อำนาจจำแนก (r) หรือตัวชี้วัดแยกรายข้อได้
                      </p>
                    </div>
                  )
                ) : null}
              </div>
            )}

            {/* ════════════════ Tab 1: AI Diagnostic Center ════════════════ */}
            {activeTab === 1 && (
              <div className="space-y-6">
                {/* ── Top Zone: AI Classroom Insight ── */}
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <Sparkles className="w-4 h-4 text-purple-600 dark:text-purple-400" />
                      <h3 className="text-sm font-bold text-foreground">🤖 บทวิเคราะห์เชิงลึกประจำชุดสอบด้วย AI (AI Classroom Insight)</h3>
                    </div>
                    {!aiDiagnostic?.classroom_learning_profile && !aiDiagnostic?.classroom_overview_insight && !aiLoading && (
                      <button
                        onClick={handleGenerateAI}
                        disabled={aiLoading}
                        className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-bold text-white bg-purple-600 hover:bg-purple-700 rounded-xl transition-all disabled:opacity-50"
                      >
                        <Sparkles className="w-3.5 h-3.5" />
                        🔄 สั่งประมวลผลบทวิเคราะห์ห้องเรียนด้วย Gemini AI
                      </button>
                    )}
                  </div>

                  {aiLoading ? (
                    <div className="bg-gradient-to-br from-purple-50/80 to-indigo-50/60 dark:from-purple-950/40 dark:to-indigo-950/40 border border-purple-200 dark:border-purple-800 rounded-2xl p-6 flex flex-col items-center justify-center">
                      <Loader2 className="w-8 h-8 text-purple-500 dark:text-purple-400 animate-spin mb-3" />
                      <p className="text-sm font-medium text-purple-700 dark:text-purple-300">กำลังวิเคราะห์ด้วย AI...</p>
                      <p className="text-xs text-purple-400 dark:text-purple-500 mt-1">อาจใช้เวลา 10-30 วินาที</p>
                    </div>
                  ) : aiError ? (
                    <div className="bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 rounded-2xl p-4">
                      <p className="text-xs text-red-600 dark:text-red-400 font-medium">⚠️ {aiError}</p>
                      <button
                        onClick={handleGenerateAI}
                        className="mt-2 text-xs text-red-700 dark:text-red-400 underline hover:text-red-800 dark:hover:text-red-300"
                      >
                        ลองใหม่
                      </button>
                    </div>
                  ) : (aiDiagnostic?.classroom_learning_profile || aiDiagnostic?.classroom_overview_insight) ? (
                    <div className="bg-gradient-to-br from-purple-50/80 to-indigo-50/60 dark:from-purple-950/40 dark:to-indigo-950/40 border border-purple-200 dark:border-purple-800 rounded-2xl p-5 space-y-4">
                      <div className="flex items-start gap-2">
                        <div className="w-8 h-8 bg-purple-200 dark:bg-purple-900 rounded-lg flex items-center justify-center shrink-0">
                          <Sparkles className="w-4 h-4 text-purple-700 dark:text-purple-300" />
                        </div>
                        <div className="flex-1 min-w-0">
                          <p className="text-xs font-bold text-purple-800 dark:text-purple-300 mb-1.5">AI Classroom Insight (พฤติกรรมภาพรวม)</p>
                          <p className="text-sm text-foreground leading-relaxed whitespace-pre-wrap">
                            {aiDiagnostic.classroom_learning_profile || aiDiagnostic.classroom_overview_insight}
                          </p>
                        </div>
                      </div>

                      {aiDiagnostic.wpa_teaching_adjustments && (
                        <div className="bg-white/60 dark:bg-card/60 rounded-xl p-3 border border-purple-100/50 dark:border-purple-900/50 space-y-2">
                          <p className="text-xs font-bold text-purple-900 dark:text-purple-300">📝 ข้อเสนอแนะการปรับการสอนสำหรับ วPA</p>
                          <ul className="text-xs text-foreground space-y-2 list-none pl-0">
                            {aiDiagnostic.wpa_teaching_adjustments.activity_tuning && (
                              <li className="flex items-start gap-2">
                                <span className="flex items-center justify-center w-5 h-5 rounded-full bg-purple-100 dark:bg-purple-900 text-purple-700 dark:text-purple-300 font-bold shrink-0 text-xxs">1</span>
                                <span className="leading-relaxed">{aiDiagnostic.wpa_teaching_adjustments.activity_tuning}</span>
                              </li>
                            )}
                            {aiDiagnostic.wpa_teaching_adjustments.peer_matching && (
                              <li className="flex items-start gap-2">
                                <span className="flex items-center justify-center w-5 h-5 rounded-full bg-purple-100 dark:bg-purple-900 text-purple-700 dark:text-purple-300 font-bold shrink-0 text-xxs">2</span>
                                <span className="leading-relaxed">{aiDiagnostic.wpa_teaching_adjustments.peer_matching}</span>
                              </li>
                            )}
                            {aiDiagnostic.wpa_teaching_adjustments.remediation_strategy && (
                              <li className="flex items-start gap-2">
                                <span className="flex items-center justify-center w-5 h-5 rounded-full bg-purple-100 dark:bg-purple-900 text-purple-700 dark:text-purple-300 font-bold shrink-0 text-xxs">3</span>
                                <span className="leading-relaxed">{aiDiagnostic.wpa_teaching_adjustments.remediation_strategy}</span>
                              </li>
                            )}
                          </ul>
                        </div>
                      )}
                      <div className="flex items-center justify-between pt-2 border-t border-purple-100 dark:border-purple-900/50 flex-wrap gap-2">
                        <div className="flex flex-col gap-0.5">
                          <span className="text-xxs text-purple-400 dark:text-purple-500">
                            ✨ วิเคราะห์โดย Gemini AI · {aiDiagnostic.student_diagnostics?.length || 0} รายงานรายบุคคล
                          </span>
                          {aiDiagnostic.usage_metadata && (
                            <span className="text-xxs text-muted-foreground">
                              (Tokens: In: {aiDiagnostic.usage_metadata.promptTokenCount?.toLocaleString() || 0} | Out: {aiDiagnostic.usage_metadata.candidatesTokenCount?.toLocaleString() || 0} | Total: {aiDiagnostic.usage_metadata.totalTokenCount?.toLocaleString() || 0})
                            </span>
                          )}
                        </div>
                        <button
                          onClick={handleGenerateAI}
                          disabled={aiLoading}
                          className="text-xxs text-purple-600 dark:text-purple-400 hover:text-purple-800 dark:hover:text-purple-300 font-medium"
                        >
                          🔄 วิเคราะห์ใหม่
                        </button>
                      </div>
                    </div>
                  ) : (
                    <div className="bg-purple-50/40 dark:bg-purple-950/30 border border-dashed border-purple-200 dark:border-purple-800 rounded-2xl p-4 text-center">
                      <p className="text-xs text-purple-500 dark:text-purple-400">
                        กดปุ่ม &quot;🔄 สั่งประมวลผลบทวิเคราะห์ห้องเรียนด้วย Gemini AI&quot; เพื่อให้ AI วิเคราะห์ภาพรวมและรายบุคคล
                      </p>
                    </div>
                  )}
                </div>

                {/* ── Bottom Zone: Bulk Student Diagnosis Cards ── */}
                {records.length > 0 && (
                  <div className="space-y-3">
                    <div className="flex items-center gap-2">
                      <Users className="w-4 h-4 text-purple-600 dark:text-purple-400" />
                      <h3 className="text-sm font-bold text-foreground">ศูนย์วินิจฉัยรายบุคคล (Bulk Student Diagnosis)</h3>
                      <span className="text-xxs text-muted-foreground">({records.length} คน)</span>
                    </div>

                    <div className="space-y-2.5 max-h-[600px] overflow-y-auto pr-1">
                      {records.map((r, i) => {
                        const pct = r.max_score > 0 ? (r.total_score / r.max_score * 100) : 0;
                        const level = getPerformanceLevel(pct);
                        const diag = getStudentDiagnostic(i);
                        const studentNo = diag?.student_index || (i + 1);
                        const obecMastery = computeObecMastery(r.scores || [], itemAnalysis);
                        const bloomMastery = computeBloomMastery(r.scores || [], itemAnalysis);
                        const crisisEntries = Object.entries(obecMastery)
                          .filter(([, v]) => v.pct < 50)
                          .sort(([, a], [, b]) => a.pct - b.pct);
                        const crisisCodes = crisisEntries.map(([k]) => k);
                        const isCopied = copiedCards.has(i);
                        const isHighPerformer = pct >= 80;
                         const displayStrength = cleanAiText(
                           diag?.behavioral_strength || (diag?.strengths || []).join(", ")
                         );
                         const displayWeakness = cleanAiText(
                           diag?.behavioral_weakness || (diag?.weaknesses || []).join(", ")
                         );
                         const displayWpaPlan = diag?.wpa_individual_plan || diag?.remediation_plan || "";
                        const copyText = diag
                          ? `🟢 จุดแข็ง: ${displayStrength || "-"}\n🔴 จุดวิกฤต: ${displayWeakness || "-"}\n📝 วPA Plan: ${displayWpaPlan || "-"}`
                          : `นักเรียน ${r.student_name || "รหัส " + r.anonymized_id} — ยังไม่มีข้อมูลวินิจฉัย AI`;

                        return (
                          <div key={i} className="bg-card border border-border rounded-xl overflow-hidden shadow-sm hover:shadow-md transition-shadow">
                            {/* ── Level 1: Header & Badges ── */}
                            <div className="flex items-center gap-2 px-3 py-2 bg-muted/50 border-b border-border flex-wrap">
                              <span className="text-xs font-bold text-muted-foreground">👤 เลขที่ {studentNo}</span>
                              <span className="text-xs font-bold text-foreground flex-1 min-w-0 truncate">{r.student_name || "ไม่ระบุชื่อ"}</span>
                              <span className={cn("text-xxs px-2 py-0.5 rounded-full font-bold", level.color)}>
                                {level.label === "เก่ง" ? "🟢 เก่ง" : level.label === "ปานกลาง" ? "🟡 ปานกลาง" : level.label === "ต้องปรับปรุง" ? "🟠 ต้องปรับปรุง" : "🔴 อ่อน"}
                              </span>
                              <span className="text-xxs px-2 py-0.5 rounded-full font-medium bg-muted text-muted-foreground">g: N/A</span>
                              {crisisCodes.length > 0 && (
                                <span className="text-xxs px-2 py-0.5 rounded-full font-bold bg-orange-100 text-orange-700 inline-flex items-center gap-0.5">
                                  🚨 จุดพร่องวิกฤต: {crisisCodes.join(", ")}
                                </span>
                              )}
                            </div>

                            {/* ── Level 2: Side-by-side AI + Stats ── */}
                            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 px-3 py-3">
                              {/* ⬅️ Left: AI Diagnostic (Gemini Room) */}
                              <div className="bg-purple-50/50 dark:bg-purple-950/30 p-3 rounded-xl relative min-w-0 overflow-hidden">
                                <div className="flex items-center justify-between mb-2">
                                  <p className="text-xs font-bold text-purple-800 dark:text-purple-300">🤖 ผลการวินิจฉัยโดย AI (Gemini Room)</p>
                                  <button
                                    onClick={() => handleCopyDiagnostic(i, copyText)}
                                    className="text-xxs text-purple-600 dark:text-purple-400 hover:text-purple-800 dark:hover:text-purple-300 flex items-center gap-0.5 font-medium bg-white/70 dark:bg-card/70 px-1.5 py-0.5 rounded-md transition-all"
                                  >
                                    {isCopied ? <Check className="w-3 h-3" /> : <Copy className="w-3 h-3" />}
                                    {isCopied ? "คัดลอกแล้ว" : "📋 คัดลอก"}
                                  </button>
                                </div>
                                {diag ? (
                                  <div className="space-y-1.5">
                                    {displayStrength && (
                                      <p className="text-xs text-foreground leading-relaxed break-words">
                                        <span className="font-bold text-emerald-700 dark:text-emerald-400">🟢 จุดแข็ง:</span>{" "}
                                        {displayStrength}
                                      </p>
                                    )}
                                    {displayWeakness && (
                                      <p className="text-xs text-foreground leading-relaxed break-words">
                                        <span className="font-bold text-red-700 dark:text-red-400">🔴 จุดวิกฤต:</span>{" "}
                                        {displayWeakness}
                                      </p>
                                    )}
                                    {displayWpaPlan && (
                                      <p className="text-xs text-foreground leading-relaxed break-words">
                                        <span className="font-bold text-amber-700 dark:text-amber-400">📝 วPA Plan:</span>{" "}
                                        {displayWpaPlan}
                                      </p>
                                    )}
                                  </div>
                                ) : (
                                  <p className="text-xs text-muted-foreground">
                                    {aiDiagnostic?.student_diagnostics?.length
                                      ? "ไม่พบข้อมูลวินิจฉัยสำหรับนักเรียนคนนี้"
                                      : "กดปุ่ม \"🔄 สั่งประมวลผล\" ด้านบนเพื่อให้ AI วิเคราะห์รายบุคคล"}
                                  </p>
                                )}
                              </div>

                              {/* ➡️ Right: Stats & Visual Mastery Grid */}
                              <div className="w-full grid grid-cols-2 gap-4">
                                {/* Sub-column 1: OBEC Indicators Mastery */}
                                <div className="space-y-1.5 min-w-0 w-full">
                                  <p className="text-xs font-bold text-teal-700 flex items-center gap-1 mb-1">
                                    <Target className="w-3 h-3" /> 📊 ความเชี่ยวชาญตัวชี้วัด
                                  </p>
                                  {Object.keys(obecMastery).length > 0 ? (
                                    <div className="space-y-2 w-full">
                                      {Object.entries(obecMastery).slice(0, 5).map(([code, m]) => (
                                        <div key={code} className="flex items-center justify-between gap-2 w-full">
                                          <span
                                            className="text-xxs text-teal-700 hover:text-teal-900 w-28 shrink-0 truncate underline decoration-dotted underline-offset-2 cursor-help transition-colors font-medium"
                                            title={obecTextMap[code] || `ตัวชี้วัด ${code}`}
                                          >
                                            {obecDisplayMap[code] || code}
                                          </span>
                                          <div className="flex-1 h-2 bg-muted rounded-full overflow-hidden min-w-[50px]">
                                            <div
                                              className={cn(
                                                "h-full rounded-full transition-all",
                                                m.pct >= 60 ? "bg-emerald-500" : "bg-rose-500"
                                              )}
                                              style={{ width: `${m.pct}%` }}
                                            />
                                          </div>
                                          <span className="text-xxs font-bold text-muted-foreground w-8 text-right shrink-0">{m.pct}%</span>
                                        </div>
                                      ))}
                                    </div>
                                  ) : (
                                    <p className="text-xxs text-muted-foreground">ไม่มีข้อมูลตัวชี้วัด</p>
                                  )}
                                </div>

                                {/* Sub-column 2: Bloom's Cognitive Domain */}
                                <div className="space-y-1.5 min-w-0 w-full">
                                  <p className="text-xs font-bold text-purple-700 flex items-center gap-1 mb-1">
                                    🧠 ระดับความคิด Bloom
                                  </p>
                                  {Object.keys(bloomMastery).length > 0 ? (
                                    <div className="flex flex-col gap-1.5 w-full">
                                      {Object.entries(bloomMastery).map(([bloomLevel, m]) => (
                                        <div
                                          key={bloomLevel}
                                          className="flex items-center justify-between gap-2 w-full"
                                        >
                                          <span className="px-1.5 py-0.5 bg-purple-100 text-purple-700 text-xxs font-bold rounded capitalize truncate">
                                            {bloomLevel}
                                          </span>
                                          <span
                                            className={cn(
                                              "text-xxs px-2 py-0.5 rounded-full font-bold shrink-0 text-center min-w-[55px]",
                                              m.passed
                                                ? "bg-emerald-50 text-emerald-700 border border-emerald-200"
                                                : "bg-red-50 text-red-600 border border-red-200"
                                            )}
                                          >
                                            {m.passed ? "🟢 ผ่าน" : "🔴 ปรับปรุง"}
                                          </span>
                                        </div>
                                      ))}
                                    </div>
                                  ) : (
                                    <p className="text-xxs text-muted-foreground">ไม่มีข้อมูล Bloom</p>
                                  )}
                                </div>
                              </div>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* ════════════════ Tab 2: Raw Data Spreadsheet Matrix ════════════════ */}
            {activeTab === 2 && records.length > 0 && (
              <div className="space-y-3">
                <div className="flex items-center gap-2 flex-wrap">
                  <Users className="w-4 h-4 text-muted-foreground" />
                  <h3 className="text-sm font-bold text-foreground">ตารางคะแนนดิบรายบุคคล (Raw Data Matrix)</h3>
                </div>
                <div className="overflow-x-auto border border-border rounded-xl max-h-[600px] overflow-y-auto">
                  <table className="w-full text-sm">
                    <thead className="sticky top-0 bg-muted/90 backdrop-blur-sm z-10">
                      <tr>
                        <th className="text-center px-2 py-2.5 font-semibold text-muted-foreground text-xs w-10">#</th>
                        <th className="text-left px-3 py-2.5 font-semibold text-muted-foreground text-xs">ชื่อ-นามสกุล</th>
                        <th className="text-center px-2 py-2.5 font-semibold text-muted-foreground text-xs w-20">รหัส</th>
                        {records[0]?.scores && records[0].scores.map((_, si) => (
                          <th key={si} className="text-center px-2 py-2.5 font-semibold text-muted-foreground text-xs w-12">ข้อ{si + 1}</th>
                        ))}
                        <th className="text-center px-2 py-2.5 font-semibold text-muted-foreground text-xs w-16">รวม</th>
                        <th className="text-center px-2 py-2.5 font-semibold text-muted-foreground text-xs w-16">%</th>
                        <th className="text-center px-2 py-2.5 font-semibold text-muted-foreground text-xs w-20">ระดับ</th>
                      </tr>
                    </thead>
                    <tbody>
                      {records.map((r, i) => {
                        const pct = r.max_score > 0 ? (r.total_score / r.max_score * 100) : 0;
                        const level = getPerformanceLevel(pct);
                        return (
                          <tr
                            key={i}
                            className={cn(
                              "border-t border-border hover:bg-muted/30 transition-colors",
                              pct < 50 && "bg-red-50/30 dark:bg-red-950/20"
                            )}
                          >
                            <td className="text-center px-2 py-2 text-xs text-muted-foreground">{i + 1}</td>
                            <td className="px-3 py-2 text-xs font-medium text-foreground">{r.student_name || "-"}</td>
                            <td className="text-center px-2 py-2 text-xxs text-muted-foreground">{r.anonymized_id || "-"}</td>
                            {r.scores?.map((sc, si) => (
                              <td key={si} className="text-center px-2 py-2 text-xs text-muted-foreground">{sc}</td>
                            ))}
                            <td className="text-center px-2 py-2 text-xs font-bold text-foreground">{r.total_score}</td>
                            <td className="text-center px-2 py-2 text-xs font-bold text-foreground">{fmt(pct, 0)}%</td>
                            <td className="text-center px-2 py-2">
                              <span className={cn("text-xxs px-1.5 py-0.5 rounded-full font-medium", level.color)}>
                                {level.label}
                              </span>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
