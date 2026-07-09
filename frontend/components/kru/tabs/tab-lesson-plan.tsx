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
import { AlertTriangle, Loader2 } from "lucide-react";
import { kruApi } from "@/lib/kru-api";
import { FilterContext } from "../analytics-dashboard";

// ── Types ──────────────────────────────────────────────────────────────────
interface CurriculumStandard {
  code: string;
  name: string;
  body: string;
  covered: number;
  total: number;
  score: number;
  status: "pass" | "warn" | "fail";
}

interface CrossClassRow {
  classroom: string;
  mean: number;
  sd: number;
  alignmentScore: number;
  passRate: number;
}

// ── Mock Data (kept for chart fallback) ──────────────────────────────────
const CROSS_CLASS_DATA: CrossClassRow[] = [
  { classroom: "ม.1/1", mean: 76.4, sd: 11.2, alignmentScore: 72, passRate: 74 },
  { classroom: "ม.1/2", mean: 74.1, sd: 13.5, alignmentScore: 68, passRate: 69 },
  { classroom: "ม.1/3", mean: 71.8, sd: 14.8, alignmentScore: 55, passRate: 63 },
];

const CHART_DATA = CROSS_CLASS_DATA.map((r) => ({
  name: r.classroom,
  "ค่าเฉลี่ย": r.mean,
  "Alignment%": r.alignmentScore,
  "ผ่านเกณฑ์%": r.passRate,
}));

// ── Helpers ────────────────────────────────────────────────────────────────
function SrcBadge({ type }: { type: "db" | "ai" | "edit" }) {
  const cfg = {
    db: "bg-blue-100 text-blue-700",
    ai: "bg-purple-100 text-purple-700",
    edit: "bg-teal-100 text-teal-700",
  };
  const label = { db: "🗄️ DB ทันที", ai: "🤖 AI วิเคราะห์", edit: "✍️ แก้ไขได้" };
  return (
    <span className={cn("inline-flex items-center gap-1 text-xs px-2 py-0.5 rounded-full font-medium", cfg[type])}>
      {label[type]}
    </span>
  );
}

function StatusBadge({ status }: { status: "pass" | "warn" | "fail" }) {
  if (status === "pass") return <span className="bg-green-100 text-green-700 px-2 py-0.5 rounded-full text-xs font-bold">✓ ผ่าน</span>;
  if (status === "warn") return <span className="bg-yellow-100 text-yellow-700 px-2 py-0.5 rounded-full text-xs font-bold">⚠️ ต่ำ</span>;
  return <span className="bg-red-100 text-red-700 px-2 py-0.5 rounded-full text-xs font-bold">✗ ไม่ผ่าน</span>;
}

// ── Main Component ─────────────────────────────────────────────────────────
interface TabLessonPlanProps {
  courseId?: string;
  filter?: FilterContext | null;
}

export function TabLessonPlan({ courseId = "", filter }: TabLessonPlanProps) {
  const [hasTriedLoad, setHasTriedLoad] = useState(false);
  const [alignRes, setAlignRes] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!courseId) {
      setAlignRes(null);
      return;
    }
    let cancelled = false;
    setLoading(true);
    setHasTriedLoad(true);
    kruApi.getCurriculumAlignment(courseId)
      .then((res) => {
        if (!cancelled) setAlignRes(res);
      })
      .catch((err) => {
        console.error("Error loading alignment:", err);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [courseId]);

  const standards: CurriculumStandard[] = ((alignRes as any)?.data?.standards || []);

  const [mounted, setMounted] = useState(false);
  useEffect(() => {
    setMounted(true);
  }, []);

  const hasDiscrepancy = standards.some((s) => s.status === "fail");
  const failedStandards = standards.filter((s) => s.status === "fail");

  return (
    <div className="space-y-5">

      {/* Discrepancy Alert */}
      {hasDiscrepancy && (
        <div className="bg-gradient-to-r from-amber-50 to-orange-50 border border-amber-300 rounded-2xl p-4">
          <div className="flex items-start gap-3">
            <div className="w-8 h-8 bg-gradient-to-r from-amber-500 to-orange-500 rounded-lg flex items-center justify-center shrink-0">
              <AlertTriangle className="w-4 h-4 text-white" />
            </div>
            <div>
              <div className="flex items-center gap-2 mb-1 flex-wrap">
                <p className="text-sm font-semibold text-amber-800">⚠️ AI Discrepancy Alert — พบมาตรฐานที่ไม่ผ่านเกณฑ์</p>
                <SrcBadge type="ai" />
              </div>
              <p className="text-sm text-amber-700">
                มาตรฐาน{" "}
                <strong>{failedStandards.map((s) => s.code).join(", ")}</strong>{" "}
                มี Alignment Score ต่ำกว่า 60% แสดงว่าแผนการสอนไม่ครอบคลุมวัตถุประสงค์หลักสูตรบางข้อ
                แนะนำให้ครูตรวจสอบและปรับแผนการสอนให้สอดคล้องมากขึ้น
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Curriculum Alignment Score Table */}
      <div className="bg-white border rounded-2xl p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
          <div>
            <p className="text-sm font-bold text-gray-800">📋 คะแนน Curriculum Alignment Score</p>
            <p className="text-xs text-gray-400 mt-0.5">curriculum_standards + learning_objectives</p>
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
              {loading && !hasTriedLoad && (
                <tr><td colSpan={6} className="text-center py-6 text-gray-400 text-sm">
                  <Loader2 className="w-4 h-4 animate-spin inline mr-2" /> กำลังโหลดข้อมูล...
                </td></tr>
              )}
              {!loading && standards.length === 0 && (
                <tr><td colSpan={6} className="text-center py-6 text-gray-400 text-sm">ไม่มีข้อมูลมาตรฐานหลักสูตร</td></tr>
              )}
              {standards.map((s, i) => (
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
              ))}
            </tbody>
          </table>
        </div>
        <p className="text-xs text-gray-400 mt-3">* ≥80% = ผ่าน · 65–79% = ต้องปรับปรุง · &lt;65% = ไม่ผ่าน</p>
      </div>

      {/* Cross-Class Grade Comparison Chart */}
      <div className="bg-white border rounded-2xl p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
          <div>
            <p className="text-sm font-bold text-gray-800">📊 เปรียบเทียบห้องเรียนในสายชั้น</p>
            <p className="text-xs text-gray-400 mt-0.5">student_performances + curriculum_standards per classroom</p>
          </div>
          <div className="flex items-center gap-1.5 flex-wrap">
            <SrcBadge type="db" />
            <SrcBadge type="ai" />
          </div>
        </div>
        <div className="w-full h-[220px] min-h-[220px] flex items-center justify-center">
          {!mounted ? (
            <div className="text-xs text-gray-400">กำลังโหลดแผนภูมิ...</div>
          ) : (
            <ResponsiveContainer width="99%" height="100%">
              <BarChart data={CHART_DATA} barGap={4} barCategoryGap="30%">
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
      </div>

      {/* Cross-Class Standards Detail Table */}
      <div className="bg-white border rounded-2xl p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
          <p className="text-sm font-bold text-gray-800">📑 รายละเอียดสถิติรายห้องเรียน</p>
          <SrcBadge type="db" />
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-slate-50">
                <th className="text-left px-3 py-2.5 font-semibold text-gray-600 text-xs">ห้องเรียน</th>
                <th className="text-center px-3 py-2.5 font-semibold text-gray-600 text-xs">ค่าเฉลี่ย</th>
                <th className="text-center px-3 py-2.5 font-semibold text-gray-600 text-xs">SD</th>
                <th className="text-center px-3 py-2.5 font-semibold text-gray-600 text-xs">Alignment%</th>
                <th className="text-center px-3 py-2.5 font-semibold text-gray-600 text-xs">ผ่านเกณฑ์%</th>
              </tr>
            </thead>
            <tbody>
              {CROSS_CLASS_DATA.map((row) => (
                <tr key={row.classroom} className="border-t border-gray-100 hover:bg-slate-50 transition-colors">
                  <td className="px-3 py-2.5 font-semibold text-gray-800">{row.classroom}</td>
                  <td className="px-3 py-2.5 text-center font-bold text-indigo-700">{row.mean}%</td>
                  <td className="px-3 py-2.5 text-center text-gray-600">{row.sd}</td>
                  <td className={cn(
                    "px-3 py-2.5 text-center font-semibold",
                    row.alignmentScore >= 80 ? "text-green-600" : row.alignmentScore >= 65 ? "text-yellow-600" : "text-red-600"
                  )}>
                    {row.alignmentScore}%
                  </td>
                  <td className="px-3 py-2.5 text-center text-gray-600">{row.passRate}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

    </div>
  );
}
