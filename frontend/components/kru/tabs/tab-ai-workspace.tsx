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
import { RefreshCw, FileText, Save, AlertTriangle } from "lucide-react";
import { FilterContext } from "../analytics-dashboard";
import { kruApi } from "@/lib/kru-api";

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

// ── Helpers ────────────────────────────────────────────────────────────────
function SrcBadge({ type }: { type: "db" | "ai" | "edit" }) {
  const cfg = { db: "bg-blue-100 text-blue-700", ai: "bg-purple-100 text-purple-700", edit: "bg-teal-100 text-teal-700" };
  const label = { db: "🗄️ DB ทันที", ai: "🤖 AI วิเคราะห์", edit: "✍️ แก้ไขได้" };
  return <span className={cn("inline-flex items-center gap-1 text-xs px-2 py-0.5 rounded-full font-medium shrink-0", cfg[type])}>{label[type]}</span>;
}

function StatusBadge({ status }: { status: "pass" | "warn" | "fail" }) {
  if (status === "pass") return <span className="bg-green-100 text-green-700 px-2 py-0.5 rounded-full text-xs font-bold">✓ ผ่าน</span>;
  if (status === "warn") return <span className="bg-yellow-100 text-yellow-700 px-2 py-0.5 rounded-full text-xs font-bold">⚠️ ต่ำ</span>;
  return <span className="bg-red-100 text-red-700 px-2 py-0.5 rounded-full text-xs font-bold">✗ ไม่ผ่าน</span>;
}

// ── Main Component ─────────────────────────────────────────────────────────
export function TabAiWorkspace({ filter }: { filter?: FilterContext | null }) {
  const [summaryText, setSummaryText] = useState("");
  const [gradeText, setGradeText] = useState("");
  const [summaryEditable, setSummaryEditable] = useState(false);
  const [gradeEditable, setGradeEditable] = useState(false);
  const [generatingSummary, setGeneratingSummary] = useState(false);
  const [generatingGrade, setGeneratingGrade] = useState(false);
  const [saved, setSaved] = useState(false);
  const [gradeData, setGradeData] = useState<GradeRow[]>([]);
  const [curriculumStandards, setCurriculumStandards] = useState<CurriculumStandard[]>([]);
  const [loading, setLoading] = useState(false);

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
      } catch {
        // Fail silently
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

  const simulateAI = (
    setter: (v: string) => void,
    text: string,
    loadSetter: (v: boolean) => void
  ) => {
    loadSetter(true);
    setTimeout(() => {
      setter((text || "[AI วิเคราะห์]") + " [AI Updated — " + new Date().toLocaleTimeString("th-TH") + "]");
      loadSetter(false);
    }, 1500);
  };

  const handleSave = () => {
    setSaved(true);
    setTimeout(() => setSaved(false), 2500);
  };

  const hasDiscrepancy = curriculumStandards.some((s: CurriculumStandard) => s.status === "fail");

  return (
    <div className="space-y-5">

      {/* BLOCK 1: AI Classroom Summary */}
      <div className="bg-white border rounded-2xl p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
          <div>
            <p className="text-sm font-bold text-gray-800">🏫 Block 1: AI Classroom Summary (Short-term + Long-term)</p>
            <p className="text-xs text-gray-400 mt-0.5">performance_analysis prompt · 3 พิสัย + curriculum standard</p>
          </div>
          <div className="flex items-center gap-2 flex-wrap">
            <SrcBadge type="ai" />
            <SrcBadge type="edit" />
            <button
              onClick={() => simulateAI(setSummaryText, summaryText, setGeneratingSummary)}
              disabled={generatingSummary}
              className="bg-indigo-600 hover:bg-indigo-700 disabled:opacity-60 text-white text-xs font-bold px-3 py-1.5 rounded-lg flex items-center gap-1.5 transition-all"
            >
              {generatingSummary ? <RefreshCw className="w-3 h-3 animate-spin" /> : "▶"} Run AI
            </button>
            <button
              onClick={() => setSummaryEditable(!summaryEditable)}
              className="bg-gray-100 hover:bg-gray-200 text-gray-700 text-xs font-bold px-3 py-1.5 rounded-lg transition-all"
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
            "w-full border rounded-xl p-4 text-sm text-gray-700 resize-none outline-none transition-all",
            summaryEditable ? "bg-white focus:ring-2 focus:ring-indigo-300 border-indigo-300" : "bg-gray-50"
          )}
        />
      </div>

      {/* BLOCK 2: AI Grade Analysis & Discrepancy Alert */}
      <div className="bg-white border rounded-2xl p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
          <div>
            <p className="text-sm font-bold text-gray-800">📚 Block 2: AI Grade Analysis & Discrepancy Alert</p>
            <p className="text-xs text-gray-400 mt-0.5">discrepancy_check + curriculum_alignment · standard_code</p>
          </div>
          <div className="flex items-center gap-2 flex-wrap">
            <SrcBadge type="ai" />
            <SrcBadge type="edit" />
            <button
              onClick={() => simulateAI(setGradeText, gradeText, setGeneratingGrade)}
              disabled={generatingGrade}
              className="bg-indigo-600 hover:bg-indigo-700 disabled:opacity-60 text-white text-xs font-bold px-3 py-1.5 rounded-lg flex items-center gap-1.5 transition-all"
            >
              {generatingGrade ? <RefreshCw className="w-3 h-3 animate-spin" /> : "▶"} Run AI
            </button>
            <button
              onClick={() => setGradeEditable(!gradeEditable)}
              className="bg-gray-100 hover:bg-gray-200 text-gray-700 text-xs font-bold px-3 py-1.5 rounded-lg transition-all"
            >
              ✍️ {gradeEditable ? "ปิดแก้ไข" : "Edit"}
            </button>
          </div>
        </div>
        {/* Discrepancy Alert embedded */}
        {hasDiscrepancy && (
          <div className="bg-amber-50 border border-amber-200 rounded-xl p-3 mb-3 flex items-start gap-2.5">
            <AlertTriangle className="w-4 h-4 text-amber-500 shrink-0 mt-0.5" />
            <div>
              <p className="text-sm font-bold text-amber-800">Curriculum Discrepancy Alert</p>
              <p className="text-xs text-amber-700 mt-1">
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
            "w-full border rounded-xl p-4 text-sm text-gray-700 resize-none outline-none transition-all",
            gradeEditable ? "bg-white focus:ring-2 focus:ring-indigo-300 border-indigo-300" : "bg-gray-50"
          )}
        />
      </div>

      {/* BLOCK 3: Grade Comparison Chart */}
      <div className="bg-white border rounded-2xl p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
          <div>
            <p className="text-sm font-bold text-gray-800">📈 Block 3: Grade Comparison Chart (Cross-class)</p>
            <p className="text-xs text-gray-400 mt-0.5">student_performances + curriculum_standards per classroom</p>
          </div>
          <div className="flex items-center gap-1.5 flex-wrap">
            <SrcBadge type="db" />
            <SrcBadge type="ai" />
          </div>
        </div>
        {chartData.length === 0 ? (
          <p className="text-xs text-gray-400 text-center py-8">ยังไม่มีข้อมูลคะแนน</p>
        ) : (
        <ResponsiveContainer width="100%" height={220}>
          <BarChart data={chartData} barGap={4} barCategoryGap="30%">
            <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
            <XAxis dataKey="name" tick={{ fontSize: 12, fill: "#64748b" }} />
            <YAxis tick={{ fontSize: 11, fill: "#64748b" }} domain={[0, 100]} />
            <Tooltip
              contentStyle={{ borderRadius: 12, border: "1px solid #e2e8f0", fontSize: 12 }}
            />
            <Legend wrapperStyle={{ fontSize: 12 }} />
            <Bar dataKey="ค่าเฉลี่ย" fill="#6366f1" radius={[4, 4, 0, 0]} />
            <Bar dataKey="Alignment%" fill="#10b981" radius={[4, 4, 0, 0]} />
            <Bar dataKey="ผ่านเกณฑ์%" fill="#f59e0b" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
        )}
      </div>

      {/* Curriculum Standards Table */}
      <div className="bg-white border rounded-2xl p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
          <div>
            <p className="text-sm font-bold text-gray-800">📑 Curriculum Standards Table</p>
            <p className="text-xs text-gray-400 mt-0.5">OBEC/MOE standard_code per class</p>
          </div>
          <SrcBadge type="db" />
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-slate-50">
                <th className="text-left px-3 py-2.5 font-semibold text-gray-600 text-xs rounded-tl-xl">รหัสมาตรฐาน</th>
                <th className="text-left px-3 py-2.5 font-semibold text-gray-600 text-xs">ชื่อมาตรฐาน</th>
                <th className="text-center px-3 py-2.5 font-semibold text-gray-600 text-xs">หน่วยงาน</th>
                <th className="text-center px-3 py-2.5 font-semibold text-gray-600 text-xs">LO ครอบคลุม</th>
                <th className="text-center px-3 py-2.5 font-semibold text-gray-600 text-xs">Score%</th>
                <th className="text-center px-3 py-2.5 font-semibold text-gray-600 text-xs rounded-tr-xl">สถานะ</th>
              </tr>
            </thead>
            <tbody>
              {curriculumStandards.length === 0 ? (
                <tr><td colSpan={6} className="px-3 py-4 text-center text-xs text-gray-400">ยังไม่มีข้อมูลมาตรฐาน</td></tr>
              ) : (
                curriculumStandards.map((s: CurriculumStandard, i: number) => (
                  <tr key={s.code} className={cn("border-t border-gray-100", i % 2 === 1 && "bg-slate-50/50")}>
                    <td className="px-3 py-2.5 font-bold text-indigo-700">{s.code}</td>
                    <td className="px-3 py-2.5 text-gray-700">{s.name}</td>
                    <td className="px-3 py-2.5 text-center text-gray-500">{s.body}</td>
                    <td className="px-3 py-2.5 text-center text-gray-600">{s.covered}/{s.total}</td>
                    <td className={cn(
                      "px-3 py-2.5 text-center font-bold",
                      s.score >= 80 ? "text-green-700" : s.score >= 65 ? "text-yellow-600" : "text-red-600"
                    )}>
                      {s.score}%
                      <div className="w-full bg-gray-100 rounded-full h-1 mt-1">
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
          className="flex items-center gap-2 text-sm font-bold px-4 py-2.5 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-700 transition-all"
        >
          <FileText className="w-4 h-4" /> 📄 Export PDF
        </button>
      </div>

    </div>
  );
}
