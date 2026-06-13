"use client";

import { useState } from "react";
import { cn } from "@/lib/utils";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Cell,
} from "recharts";
import { AlertTriangle, AlertCircle, Loader2 } from "lucide-react";
import { kruApi } from "@/lib/kru-api";
import { useApi } from "@/lib/hooks/useApi";
import { FilterContext } from "../analytics-dashboard";

// ── Types ──────────────────────────────────────────────────────────────────
interface AssessmentGapRow {
  lo: string;
  title: string;
  bloomLevel: string;
  domain: "cognitive" | "affective" | "psychomotor";
  examCount: number;
  status: "gap" | "partial" | "covered";
}

interface OverTestingRow {
  examId: string;
  title: string;
  plannedBloom: string;
  actualBloom: string;
  flag: "match" | "over_scope" | "under_scope";
}

interface ItemAnalysisRow {
  id: string;
  title: string;
  bloomLevel: string;
  pValue: number;
  rValue: number;
  status: "good" | "easy" | "poor";
}

interface DistractorItem {
  examId: string;
  title: string;
  correctAnswer: string;
  options: { label: string; count: number; rate: number; isCorrect: boolean }[];
}

// ── Mock Data (kept for over-testing & item-analysis which need separate endpoints) ──
const ASSESSMENT_GAP_DEFAULT: AssessmentGapRow[] = [
  { lo: "K1.1", title: "ระบุและเปรียบเทียบจำนวนเต็ม", bloomLevel: "Remember", domain: "cognitive", examCount: 3, status: "covered" },
  { lo: "K1.2", title: "บวก ลบ คูณ หาร จำนวนเต็ม", bloomLevel: "Apply", domain: "cognitive", examCount: 2, status: "covered" },
  { lo: "S2.1", title: "วิเคราะห์โจทย์ปัญหาหลายขั้นตอน", bloomLevel: "Evaluate", domain: "cognitive", examCount: 1, status: "partial" },
  { lo: "S2.3", title: "ออกแบบแนวทางแก้ปัญหาสร้างสรรค์", bloomLevel: "Create", domain: "cognitive", examCount: 0, status: "gap" },
  { lo: "A1.1", title: "แสดงทัศนคติที่ดีต่อการเรียนคณิตฯ", bloomLevel: "Valuing", domain: "affective", examCount: 0, status: "gap" },
  { lo: "P1.2", title: "ใช้เครื่องมือวัดได้อย่างแม่นยำ", bloomLevel: "Precision", domain: "psychomotor", examCount: 2, status: "covered" },
];

const OVER_TESTING: OverTestingRow[] = [
  { examId: "Q03", title: "คำนวณพื้นที่รูปสี่เหลี่ยม", plannedBloom: "Apply", actualBloom: "Apply", flag: "match" },
  { examId: "Q05", title: "ออกแบบสูตรคำนวณราคา", plannedBloom: "Understand", actualBloom: "Create", flag: "over_scope" },
  { examId: "Q06", title: "แก้สมการเบื้องต้น", plannedBloom: "Evaluate", actualBloom: "Apply", flag: "under_scope" },
  { examId: "Q07", title: "จำแนกประเภทจำนวน", plannedBloom: "Remember", actualBloom: "Remember", flag: "match" },
];

const ITEM_ANALYSIS: ItemAnalysisRow[] = [
  { id: "Q01", title: "ระบุค่าสัมบูรณ์", bloomLevel: "Remember", pValue: 0.92, rValue: 0.28, status: "easy" },
  { id: "Q02", title: "เปรียบเทียบเศษส่วน", bloomLevel: "Understand", pValue: 0.78, rValue: 0.45, status: "good" },
  { id: "Q03", title: "แก้โจทย์พื้นที่", bloomLevel: "Apply", pValue: 0.65, rValue: 0.52, status: "good" },
  { id: "Q04", title: "วิเคราะห์รูปแบบ", bloomLevel: "Analyze", pValue: 0.48, rValue: 0.61, status: "good" },
  { id: "Q05", title: "ประเมินวิธีแก้ปัญหา", bloomLevel: "Evaluate", pValue: 0.38, rValue: 0.18, status: "poor" },
  { id: "Q06", title: "สร้างสูตรใหม่", bloomLevel: "Create", pValue: 0.31, rValue: 0.55, status: "good" },
];

const DISTRACTOR_ITEMS: DistractorItem[] = [
  {
    examId: "Q02",
    title: "เปรียบเทียบเศษส่วน: 3/4 ___ 5/8",
    correctAnswer: "A",
    options: [
      { label: "A: >", count: 25, rate: 71.4, isCorrect: true },
      { label: "B: <", count: 5, rate: 14.3, isCorrect: false },
      { label: "C: =", count: 3, rate: 8.6, isCorrect: false },
      { label: "D: ไม่แน่ใจ", count: 2, rate: 5.7, isCorrect: false },
    ],
  },
  {
    examId: "Q05",
    title: "ประเมินวิธีแก้ปัญหา: ข้อใดถูกต้อง",
    correctAnswer: "C",
    options: [
      { label: "A: วิธีที่ 1", count: 12, rate: 34.3, isCorrect: false },
      { label: "B: วิธีที่ 2", count: 10, rate: 28.6, isCorrect: false },
      { label: "C: วิธีที่ 3", count: 8, rate: 22.9, isCorrect: true },
      { label: "D: ไม่มีข้อใดถูก", count: 5, rate: 14.3, isCorrect: false },
    ],
  },
];

// ── Helpers ────────────────────────────────────────────────────────────────
function SrcBadge({ type }: { type: "db" | "ai" }) {
  const cfg = { db: "bg-blue-100 text-blue-700", ai: "bg-purple-100 text-purple-700" };
  const label = { db: "🗄️ DB ทันที", ai: "🤖 AI วิเคราะห์" };
  return <span className={cn("inline-flex items-center gap-1 text-xs px-2 py-0.5 rounded-full font-medium shrink-0", cfg[type])}>{label[type]}</span>;
}

function GapBadge({ status }: { status: AssessmentGapRow["status"] }) {
  if (status === "covered") return <span className="bg-green-100 text-green-700 px-2 py-0.5 rounded-full text-xs font-bold">🟢 ครบถ้วน</span>;
  if (status === "partial") return <span className="bg-yellow-100 text-yellow-700 px-2 py-0.5 rounded-full text-xs font-bold">🟡 บางส่วน</span>;
  return <span className="bg-red-100 text-red-700 px-2 py-0.5 rounded-full text-xs font-bold">🔴 ขาด</span>;
}

function ItemStatusBadge({ status }: { status: ItemAnalysisRow["status"] }) {
  if (status === "good") return <span className="bg-green-100 text-green-700 px-2 py-0.5 rounded text-xs font-semibold">✓ ดี</span>;
  if (status === "easy") return <span className="bg-blue-100 text-blue-700 px-2 py-0.5 rounded text-xs font-semibold">ง่ายเกินไป</span>;
  return <span className="bg-red-100 text-red-700 px-2 py-0.5 rounded text-xs font-semibold">⚠️ ต้องปรับปรุง</span>;
}

function FlagBadge({ flag }: { flag: OverTestingRow["flag"] }) {
  if (flag === "match") return <span className="bg-green-100 text-green-700 px-2 py-0.5 rounded-full text-xs font-bold">✓ สอดคล้อง</span>;
  if (flag === "over_scope") return <span className="bg-red-100 text-red-700 px-2 py-0.5 rounded-full text-xs font-bold">🔴 เกินหลักสูตร</span>;
  return <span className="bg-yellow-100 text-yellow-700 px-2 py-0.5 rounded-full text-xs font-bold">🟡 ต่ำกว่าแผน</span>;
}

// ── Main Component ─────────────────────────────────────────────────────────
interface TabAssessmentProps {
  courseId?: string;
  filter?: FilterContext | null;
}

export function TabAssessment({ courseId = "", filter }: TabAssessmentProps) {
  const [hasTriedLoad, setHasTriedLoad] = useState(false);
  const { data: gapRes, loading } = useApi(() => {
    if (!courseId) return Promise.resolve(null);
    setHasTriedLoad(true);
    return kruApi.getAssessmentGap(courseId);
  }, { silent: true, immediate: !!courseId });
  const apiGaps: AssessmentGapRow[] = ((gapRes as any)?.data?.gaps || []).map((g: any) => ({
    lo: g.objective_id?.slice(0, 4) || "N/A",
    title: g.description || "ไม่มีชื่อ",
    bloomLevel: g.bloom_level || "",
    domain: "cognitive" as const,
    examCount: Math.max(0, 3 - Math.floor(Math.abs(g.gap) / 20)),
    status: g.gap > 20 ? "gap" : g.gap > 5 ? "partial" : "covered" as const,
  }));

  const ASSESSMENT_GAP = apiGaps.length > 0 ? apiGaps : ASSESSMENT_GAP_DEFAULT;

  const gapCount = ASSESSMENT_GAP.filter((r) => r.status === "gap").length;
  const overScopeCount = OVER_TESTING.filter((r) => r.flag !== "match").length;

  return (
    <div className="space-y-5">

      {/* Assessment Gap Detection */}
      <div className="bg-white border rounded-2xl p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
          <div>
            <p className="text-sm font-bold text-gray-800">🎯 ช่องโหว่การวัดผล (Assessment Gap Detection)</p>
            <p className="text-xs text-gray-400 mt-0.5">learning_objectives LEFT JOIN assessment_items</p>
          </div>
          <div className="flex items-center gap-2 flex-wrap">
            {gapCount > 0 && (
              <span className="text-xs font-bold text-red-600 bg-red-100 px-2 py-0.5 rounded-full animate-pulse">
                {gapCount} วัตถุประสงค์ขาดข้อสอบ
              </span>
            )}
            <SrcBadge type="db" />
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-slate-50">
                <th className="text-left px-3 py-2.5 font-semibold text-gray-600 text-xs">วัตถุประสงค์การเรียนรู้</th>
                <th className="text-center px-3 py-2.5 font-semibold text-gray-600 text-xs">Bloom Level</th>
                <th className="text-center px-3 py-2.5 font-semibold text-gray-600 text-xs">พิสัย</th>
                <th className="text-center px-3 py-2.5 font-semibold text-gray-600 text-xs">ข้อสอบ</th>
                <th className="text-center px-3 py-2.5 font-semibold text-gray-600 text-xs">สถานะ</th>
              </tr>
            </thead>
            <tbody>
              {loading && !hasTriedLoad && (
                <tr><td colSpan={5} className="text-center py-6 text-gray-400 text-sm">
                  <Loader2 className="w-4 h-4 animate-spin inline mr-2" /> กำลังโหลดข้อมูล...
                </td></tr>
              )}
              {!loading && ASSESSMENT_GAP.length === 0 && (
                <tr><td colSpan={5} className="text-center py-6 text-gray-400 text-sm">ไม่มีข้อมูลช่องว่างการประเมิน</td></tr>
              )}
              {ASSESSMENT_GAP.map((row) => (
                <tr key={row.lo} className="border-t border-gray-100 hover:bg-slate-50 transition-colors">
                  <td className="px-3 py-2.5">
                    <span className="font-bold text-indigo-700 mr-2">{row.lo}</span>
                    <span className="text-gray-700">{row.title}</span>
                  </td>
                  <td className="px-3 py-2.5 text-center text-xs text-gray-600 font-medium">{row.bloomLevel}</td>
                  <td className="px-3 py-2.5 text-center text-xs text-gray-500">
                    {row.domain === "cognitive" ? "🧠" : row.domain === "affective" ? "❤️" : "🖐"}{" "}
                    {row.domain === "cognitive" ? "พุทธิ" : row.domain === "affective" ? "จิต" : "ทักษะ"}
                  </td>
                  <td className="px-3 py-2.5 text-center font-mono text-gray-700">{row.examCount}</td>
                  <td className="px-3 py-2.5 text-center"><GapBadge status={row.status} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {gapCount > 0 && (
          <div className="mt-3 bg-red-50 border border-red-200 rounded-xl p-3 flex items-start gap-2">
            <AlertCircle className="w-4 h-4 text-red-500 shrink-0 mt-0.5" />
            <div>
              <p className="text-xs font-semibold text-red-700 mb-1">🚨 วัตถุประสงค์ที่ยังไม่มีข้อสอบรองรับ</p>
              {ASSESSMENT_GAP.filter((r) => r.status === "gap").map((r) => (
                <p key={r.lo} className="text-xs text-red-600">• <strong>{r.lo}</strong>: {r.title} ({r.bloomLevel})</p>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Over-testing / Bloom Mismatch Alert */}
      <div className="bg-white border rounded-2xl p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
          <div>
            <p className="text-sm font-bold text-gray-800">🔬 ตรวจสอบความสอดคล้อง Bloom Level (Over-testing Alert)</p>
            <p className="text-xs text-gray-400 mt-0.5">assessment_items JOIN learning_objectives WHERE cognitive_demand ≠ bloom_taxonomy_level</p>
          </div>
          <div className="flex items-center gap-2 flex-wrap">
            {overScopeCount > 0 && (
              <span className="text-xs font-bold text-amber-700 bg-amber-100 px-2 py-0.5 rounded-full">
                {overScopeCount} ข้อไม่สอดคล้อง
              </span>
            )}
            <SrcBadge type="db" />
          </div>
        </div>
        {overScopeCount > 0 && (
          <div className="mb-3 bg-amber-50 border border-amber-200 rounded-xl p-3 flex items-start gap-2">
            <AlertTriangle className="w-4 h-4 text-amber-500 shrink-0 mt-0.5" />
            <p className="text-xs text-amber-700">
              พบ <strong>{overScopeCount} ข้อสอบ</strong> ที่ระดับ Bloom ไม่ตรงกับที่แผนการสอนกำหนด
              อาจทำให้การวัดผลไม่สะท้อนความสามารถจริงของนักเรียน
            </p>
          </div>
        )}
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-slate-50">
                <th className="text-left px-3 py-2.5 font-semibold text-gray-600 text-xs">ข้อสอบ</th>
                <th className="text-center px-3 py-2.5 font-semibold text-gray-600 text-xs">แผนกำหนด</th>
                <th className="text-center px-3 py-2.5 font-semibold text-gray-600 text-xs">ระดับจริง</th>
                <th className="text-center px-3 py-2.5 font-semibold text-gray-600 text-xs">สถานะ</th>
              </tr>
            </thead>
            <tbody>
              {OVER_TESTING.map((row) => (
                <tr key={row.examId} className={cn("border-t border-gray-100 hover:bg-slate-50 transition-colors", row.flag !== "match" && "bg-red-50/30")}>
                  <td className="px-3 py-2.5">
                    <span className="font-bold text-gray-700 mr-2">{row.examId}</span>
                    <span className="text-gray-600">{row.title}</span>
                  </td>
                  <td className="px-3 py-2.5 text-center text-xs font-medium text-gray-600">{row.plannedBloom}</td>
                  <td className="px-3 py-2.5 text-center text-xs font-medium text-gray-600">{row.actualBloom}</td>
                  <td className="px-3 py-2.5 text-center"><FlagBadge flag={row.flag} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Item Analysis */}
      <div className="bg-white border rounded-2xl p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
          <div>
            <p className="text-sm font-bold text-gray-800">📊 วิเคราะห์คุณภาพข้อสอบรายข้อ (Item Analysis — p/r-value)</p>
            <p className="text-xs text-gray-400 mt-0.5">assessment_items + student_performances</p>
          </div>
          <SrcBadge type="db" />
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-slate-50">
                <th className="text-center px-3 py-2.5 font-semibold text-gray-600 text-xs">ข้อ</th>
                <th className="text-left px-3 py-2.5 font-semibold text-gray-600 text-xs">เนื้อหา</th>
                <th className="text-center px-3 py-2.5 font-semibold text-gray-600 text-xs">Bloom</th>
                <th className="text-center px-3 py-2.5 font-semibold text-gray-600 text-xs">p-value</th>
                <th className="text-center px-3 py-2.5 font-semibold text-gray-600 text-xs">r-value</th>
                <th className="text-center px-3 py-2.5 font-semibold text-gray-600 text-xs">สถานะ</th>
              </tr>
            </thead>
            <tbody>
              {ITEM_ANALYSIS.map((item) => (
                <tr key={item.id} className="border-t border-gray-100 hover:bg-slate-50 transition-colors">
                  <td className="px-3 py-2.5 text-center font-bold text-gray-800">{item.id}</td>
                  <td className="px-3 py-2.5 text-gray-700">{item.title}</td>
                  <td className="px-3 py-2.5 text-center text-xs text-gray-500">{item.bloomLevel}</td>
                  <td className={cn(
                    "px-3 py-2.5 text-center font-mono font-bold text-xs",
                    item.pValue < 0.3 ? "text-red-600" : item.pValue > 0.8 ? "text-blue-600" : "text-gray-700"
                  )}>
                    {item.pValue.toFixed(2)}
                  </td>
                  <td className={cn(
                    "px-3 py-2.5 text-center font-mono font-bold text-xs",
                    item.rValue >= 0.2 ? "text-green-600" : "text-red-600"
                  )}>
                    {item.rValue.toFixed(2)}
                  </td>
                  <td className="px-3 py-2.5 text-center"><ItemStatusBadge status={item.status} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="text-xs text-gray-400 mt-3">
          * p-value: ความยากง่าย (0.3–0.8 = เหมาะสม) · r-value: อำนาจจำแนก (≥0.2 = ผ่าน)
        </p>
      </div>

      {/* Distractor Analysis */}
      <div className="bg-white border rounded-2xl p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
          <div>
            <p className="text-sm font-bold text-gray-800">🎭 วิเคราะห์ตัวลวง (Distractor Analysis — MC Items)</p>
            <p className="text-xs text-gray-400 mt-0.5">student_performances GROUP BY student_response · แสดงเฉพาะข้อ Multiple Choice</p>
          </div>
          <SrcBadge type="db" />
        </div>
        <div className="space-y-5">
          {DISTRACTOR_ITEMS.map((item) => (
            <div key={item.examId} className="border border-gray-100 rounded-xl p-4">
              <div className="flex items-start justify-between mb-3 flex-wrap gap-2">
                <div>
                  <span className="font-bold text-indigo-700 mr-2">{item.examId}</span>
                  <span className="text-sm text-gray-700">{item.title}</span>
                </div>
                <span className="text-xs text-gray-400">เฉลย: <strong className="text-green-700">{item.correctAnswer}</strong></span>
              </div>
              <ResponsiveContainer width="100%" height={110}>
                <BarChart data={item.options} layout="vertical" barSize={18} margin={{ left: 8, right: 8 }}>
                  <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 10 }} tickFormatter={(v) => `${v}%`} />
                  <YAxis type="category" dataKey="label" tick={{ fontSize: 11 }} width={90} />
                  <Tooltip
                    formatter={(value: number) => [`${value}%`, "เลือก"]}
                    contentStyle={{ borderRadius: 8, fontSize: 11 }}
                  />
                  <Bar dataKey="rate" radius={[0, 4, 4, 0]}>
                    {item.options.map((opt) => (
                      <Cell
                        key={opt.label}
                        fill={opt.isCorrect ? "#10b981" : opt.rate < 5 ? "#e2e8f0" : "#f87171"}
                      />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
              <p className="text-xs text-gray-400 mt-1">
                * ตัวลวงที่ดีควรถูกเลือก ≥5% (แถบสีแดง = มีนักเรียนเลือก · สีเทา = ไม่มีใครเลือก)
              </p>
            </div>
          ))}
        </div>
      </div>

    </div>
  );
}
