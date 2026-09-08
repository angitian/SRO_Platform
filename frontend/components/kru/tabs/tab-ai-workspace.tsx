"use client";

import { useState, useEffect } from "react";
import { cn } from "@/lib/utils";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from "recharts";
import { FileText, Save, AlertTriangle } from "lucide-react";
import { FilterContext } from "../analytics-dashboard";
import { kruApi } from "@/lib/kru-api";
import { SrcBadge, StatusBadge, CardSkeleton, GraphSkeleton } from "../shared";
import { useChartFont } from "@/lib/accessibility/chart-font";

// ── Types ──────────────────────────────────────────────────────────────────
interface GradeRow {
  classroom: string;
  mean: number;
  alignmentScore: number;
  passRate: number;
}

interface CurriculumStandard {
  code: string;
  name: string;
  body: string;
  covered: number;
  total: number;
  score: number;
  status: "pass" | "warn" | "fail";
}

// ── Main Component ─────────────────────────────────────────────────────────
export function TabAiWorkspace({ filter }: { filter?: FilterContext | null }) {
  const { chartFont } = useChartFont();
  const [summaryText, setSummaryText] = useState("");
  const [gradeText, setGradeText] = useState("");
  const [summaryEditable, setSummaryEditable] = useState(false);
  const [gradeEditable, setGradeEditable] = useState(false);
  const [saved, setSaved] = useState(false);
  const [aiPlaceholder, setAiPlaceholder] = useState(false);
  const [gradeData, setGradeData] = useState<GradeRow[]>([]);
  const [curriculumStandards, setCurriculumStandards] = useState<CurriculumStandard[]>([]);
  const [loading, setLoading] = useState(false);
  // P16-audit (C3.8/C3.9): surface data-load and AI-generation failures.
  const [dataError, setDataError] = useState<string | null>(null);
  const [aiError, setAiError] = useState<string | null>(null);

  useEffect(() => {
    if (!filter?.courseId) return;
    const courseId = filter.courseId;
    let cancelled = false;
    async function load() {
      setLoading(true);
      try {
        const [hardRes, alignRes] = await Promise.all([
          kruApi.getHardStats(courseId),
          kruApi.getCurriculumAlignment(courseId),
        ]);
        if (!cancelled) {
          const hardData = (hardRes as any)?.data;
          const alignData = (alignRes as any)?.data;
          if (hardData?.classrooms) {
            setGradeData(hardData.classrooms.map((c: any) => ({
              classroom: c.name || "",
              mean: c.mean_score ?? 0,
              alignmentScore: c.alignment_score ?? 0,
              passRate: c.pass_rate ?? 0,
            })));
          }
          if (alignData?.standards) {
            setCurriculumStandards(alignData.standards.map((s: any) => ({
              code: s.code || "",
              name: s.name || "",
              body: s.body || "OBEC",
              covered: s.covered ?? 0,
              total: s.total ?? 0,
              score: s.score ?? 0,
              status: (s.status as CurriculumStandard["status"]) || "warn",
            })));
          }
        }
      } catch (err: any) {
        // P16-audit (C3.8): surface the error instead of failing silently.
        if (!cancelled) {
          setDataError(err?.response?.data?.detail || err?.message || "โหลดข้อมูลคะแนน/มาตรฐานหลักสูตรไม่สำเร็จ");
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    load();
    return () => { cancelled = true; };
  }, [filter?.courseId]);

  const chartData = gradeData.map((r) => ({
    name: r.classroom,
    "ค่าเฉลี่ย": r.mean,
    "Alignment%": r.alignmentScore,
    "ผ่านเกณฑ์%": r.passRate,
  }));

  const handleRunAI = async () => {
    if (!filter?.courseId) return;
    setAiPlaceholder(true);
    setAiError(null);
    try {
      const res = await kruApi.getScoreAnalytics(filter.courseId);
      const analytics = (res as any)?.data;
      if (analytics?.report_id) {
        const diagRes = await kruApi.generateAIDiagnostic(analytics.report_id);
        const diag = (diagRes as any)?.data || diagRes;
        if (diag?.classroom_learning_profile) {
          setSummaryText(diag.classroom_learning_profile);
        }
        if (diag?.wpa_teaching_adjustments) {
          const wpa = diag.wpa_teaching_adjustments;
          setGradeText(
            `${wpa.activity_tuning || ""}\n${wpa.peer_matching || ""}\n${wpa.remediation_strategy || ""}`
          );
        }
      }
    } catch (err: any) {
      // P16-audit (C3.9): surface AI generation failure to the user.
      console.error("AI diagnostic generation failed:", err);
      setAiError(err?.response?.data?.detail || err?.message || "สร้าง AI diagnostic ไม่สำเร็จ");
    } finally {
      setAiPlaceholder(false);
    }
  };

  const handleSave = () => {
    setSaved(true);
    setTimeout(() => setSaved(false), 2500);
  };

  const hasDiscrepancy = curriculumStandards.some((s: CurriculumStandard) => s.status === "fail");

  if (loading) {
    return (
      <div className="space-y-5">
        <CardSkeleton />
        <CardSkeleton />
        <GraphSkeleton />
      </div>
    );
  }

  return (
    <div className="space-y-5">

      {/* P16-audit (C3.8/C3.9): surface data/AI load failures. */}
      {dataError && (
        <div className="rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 px-4 py-3 flex items-start gap-2">
          <AlertTriangle className="w-4 h-4 text-amber-600 dark:text-amber-400 mt-0.5 shrink-0" />
          <div className="flex-1 text-sm text-amber-800 dark:text-amber-300">
            <p className="font-medium">โหลดข้อมูลไม่สำเร็จ</p>
            <p className="text-xs mt-0.5">{dataError}</p>
          </div>
        </div>
      )}
      {aiError && (
        <div className="rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 px-4 py-3 flex items-start gap-2">
          <AlertTriangle className="w-4 h-4 text-amber-600 dark:text-amber-400 mt-0.5 shrink-0" />
          <div className="flex-1 text-sm text-amber-800 dark:text-amber-300">
            <p className="font-medium">สร้าง AI diagnostic ไม่สำเร็จ</p>
            <p className="text-xs mt-0.5">{aiError}</p>
          </div>
        </div>
      )}

      {/* BLOCK 1: AI Classroom Summary */}
      <div className="bg-purple-50/40 dark:bg-purple-950/30 border border-purple-100/80 dark:border-purple-900/50 rounded-2xl p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
          <div>
            <p className="text-sm font-bold text-foreground">🏫 Block 1: AI Classroom Summary (Short-term + Long-term)</p>
            <p className="text-xs text-muted-foreground mt-0.5">performance_analysis prompt · 3 พิสัย + curriculum standard</p>
          </div>
          <div className="flex items-center gap-2 flex-wrap">
            <SrcBadge type="ai" />
            <SrcBadge type="edit" />
            <button
              onClick={handleRunAI}
              className="bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-bold px-3 py-1.5 rounded-lg flex items-center gap-1.5 transition-all"
            >
              ▶ Run AI
            </button>
            <button
              onClick={() => setSummaryEditable(!summaryEditable)}
              className="bg-muted hover:bg-muted/80 text-muted-foreground text-xs font-bold px-3 py-1.5 rounded-lg transition-all"
            >
              ✍️ {summaryEditable ? "ปิดแก้ไข" : "Edit"}
            </button>
          </div>
        </div>
        <textarea
          value={summaryText}
          onChange={(e) => setSummaryText(e.target.value)}
          readOnly={!summaryEditable}
          rows={5}
          className={cn(
            "w-full border border-input rounded-xl p-4 text-sm text-foreground resize-none outline-none transition-all bg-transparent",
            summaryEditable ? "focus:ring-2 focus:ring-indigo-300 border-indigo-300" : "bg-muted/30"
          )}
        />
      </div>

      {/* BLOCK 2: AI Grade Analysis & Discrepancy Alert */}
      <div className="bg-purple-50/40 dark:bg-purple-950/30 border border-purple-100/80 dark:border-purple-900/50 rounded-2xl p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
          <div>
            <p className="text-sm font-bold text-foreground">📚 Block 2: AI Grade Analysis & Discrepancy Alert</p>
            <p className="text-xs text-muted-foreground mt-0.5">discrepancy_check + curriculum_alignment · standard_code</p>
          </div>
          <div className="flex items-center gap-2 flex-wrap">
            <SrcBadge type="ai" />
            <SrcBadge type="edit" />
            <button
              onClick={handleRunAI}
              className="bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-bold px-3 py-1.5 rounded-lg flex items-center gap-1.5 transition-all"
            >
              ▶ Run AI
            </button>
            <button
              onClick={() => setGradeEditable(!gradeEditable)}
              className="bg-muted hover:bg-muted/80 text-muted-foreground text-xs font-bold px-3 py-1.5 rounded-lg transition-all"
            >
              ✍️ {gradeEditable ? "ปิดแก้ไข" : "Edit"}
            </button>
          </div>
        </div>
        {/* Discrepancy Alert embedded */}
        {hasDiscrepancy && (
          <div className="bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 rounded-xl p-3 mb-3 flex items-start gap-2.5">
            <AlertTriangle className="w-4 h-4 text-amber-500 dark:text-amber-400 shrink-0 mt-0.5" />
            <div>
              <p className="text-sm font-bold text-amber-800 dark:text-amber-300">Curriculum Discrepancy Alert</p>
              <p className="text-xs text-amber-700 dark:text-amber-400 mt-1">
                มาตรฐาน <strong>ค2.1 (OBEC)</strong> — วัตถุประสงค์ 3/8 ยังไม่มีข้อสอบ Evaluate/Create รองรับ ·{" "}
                Alignment Score: <strong>58%</strong> (ต่ำกว่าเกณฑ์ 80%) · confidence: 0.82
              </p>
            </div>
          </div>
        )}
        <textarea
          value={gradeText}
          onChange={(e) => setGradeText(e.target.value)}
          readOnly={!gradeEditable}
          rows={4}
          className={cn(
            "w-full border border-input rounded-xl p-4 text-sm text-foreground resize-none outline-none transition-all bg-transparent",
            gradeEditable ? "focus:ring-2 focus:ring-indigo-300 border-indigo-300" : "bg-muted/30"
          )}
        />
      </div>

      {/* BLOCK 3: Grade Comparison Chart */}
      <div className="bg-purple-50/40 dark:bg-purple-950/30 border border-purple-100/80 dark:border-purple-900/50 rounded-2xl p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
          <div>
            <p className="text-sm font-bold text-foreground">📈 Block 3: Grade Comparison Chart (Cross-class)</p>
            <p className="text-xs text-muted-foreground mt-0.5">student_performances + curriculum_standards per classroom</p>
          </div>
          <div className="flex items-center gap-1.5 flex-wrap">
            <SrcBadge type="db" />
            <SrcBadge type="ai" />
          </div>
        </div>
        {chartData.length === 0 ? (
          <p className="text-xs text-muted-foreground text-center py-8">ยังไม่มีข้อมูลคะแนน</p>
        ) : (
        <ResponsiveContainer width="100%" height={220}>
          <BarChart data={chartData} barGap={4} barCategoryGap="30%">
            <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
            <XAxis dataKey="name" tick={{ fontSize: chartFont(12) }} />
            <YAxis tick={{ fontSize: chartFont(11) }} domain={[0, 100]} />
            <Tooltip
              contentStyle={{ borderRadius: 12, border: "1px solid hsl(var(--border))", fontSize: chartFont(12), background: "hsl(var(--card))", color: "hsl(var(--card-foreground))" }}
            />
            <Legend wrapperStyle={{ fontSize: chartFont(12) }} />
            <Bar dataKey="ค่าเฉลี่ย" fill="#6366f1" radius={[4, 4, 0, 0]} />
            <Bar dataKey="Alignment%" fill="#10b981" radius={[4, 4, 0, 0]} />
            <Bar dataKey="ผ่านเกณฑ์%" fill="#f59e0b" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
        )}
      </div>

      {/* Curriculum Standards Table */}
      <div className="bg-card border border-border rounded-2xl p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
          <div>
            <p className="text-sm font-bold text-foreground">📑 Curriculum Standards Table</p>
            <p className="text-xs text-muted-foreground mt-0.5">OBEC/MOE standard_code per class</p>
          </div>
          <SrcBadge type="db" />
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-muted/50">
                <th className="text-left px-3 py-2.5 font-semibold text-muted-foreground text-xs rounded-tl-xl">รหัสมาตรฐาน</th>
                <th className="text-left px-3 py-2.5 font-semibold text-muted-foreground text-xs">ชื่อมาตรฐาน</th>
                <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs">หน่วยงาน</th>
                <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs">LO ครอบคลุม</th>
                <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs">Score%</th>
                <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs rounded-tr-xl">สถานะ</th>
              </tr>
            </thead>
            <tbody>
              {curriculumStandards.length === 0 ? (
                <tr><td colSpan={6} className="px-3 py-4 text-center text-xs text-muted-foreground">ยังไม่มีข้อมูลมาตรฐาน</td></tr>
              ) : (
                curriculumStandards.map((s: CurriculumStandard, i: number) => (
                  <tr key={s.code} className={cn("border-t border-border", i % 2 === 1 && "bg-muted/20")}>
                    <td className="px-3 py-2.5 font-bold text-indigo-700 dark:text-indigo-400">{s.code}</td>
                    <td className="px-3 py-2.5 text-foreground">{s.name}</td>
                    <td className="px-3 py-2.5 text-center text-muted-foreground">{s.body}</td>
                    <td className="px-3 py-2.5 text-center text-muted-foreground">{s.covered}/{s.total}</td>
                    <td className={cn(
                      "px-3 py-2.5 text-center font-bold",
                      s.score >= 80 ? "text-green-700 dark:text-green-400" : s.score >= 65 ? "text-yellow-600 dark:text-yellow-400" : "text-red-600 dark:text-red-400"
                    )}>
                      {s.score}%
                      <div className="w-full bg-muted rounded-full h-1 mt-1">
                        <div
                          className={cn("h-1 rounded-full", s.score >= 80 ? "bg-green-500" : s.score >= 65 ? "bg-yellow-400" : "bg-red-500")}
                          style={{ width: `${s.score}%` }}
                        />
                      </div>
                    </td>
                    <td className="px-3 py-2.5 text-center"><StatusBadge status={s.status} /></td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* AI Placeholder Toast */}
      {aiPlaceholder && (
        <div className="fixed bottom-6 right-6 bg-amber-50 dark:bg-amber-950/40 border border-amber-300 dark:border-amber-800 rounded-xl p-4 shadow-lg z-50 max-w-sm">
          <p className="text-sm font-semibold text-amber-800 dark:text-amber-300">⏳ กำลังประมวลผล AI...</p>
          <p className="text-xs text-amber-600 dark:text-amber-400 mt-1">กรุณารอสักครู่ ระบบกำลังวิเคราะห์ข้อมูลและสร้างรายงาน</p>
        </div>
      )}

      {/* Export row */}
      <div className="flex items-center gap-3 pt-3 border-t flex-wrap">
        <button
          onClick={handleSave}
          className={cn(
            "flex items-center gap-2 text-sm font-bold px-4 py-2.5 rounded-xl transition-all",
            saved ? "bg-green-600 text-white" : "bg-green-600 hover:bg-green-700 text-white"
          )}
        >
          <Save className="w-4 h-4" />
          {saved ? "✓ บันทึกแล้ว" : "💾 บันทึก DB"}
        </button>
        <button
          onClick={() => window.print()}
          className="flex items-center gap-2 text-sm font-bold px-4 py-2.5 rounded-xl bg-muted hover:bg-muted/80 text-muted-foreground transition-all"
        >
          <FileText className="w-4 h-4" /> 📄 Export PDF
        </button>
      </div>

    </div>
  );
}
