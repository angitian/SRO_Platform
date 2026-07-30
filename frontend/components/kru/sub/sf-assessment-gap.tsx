"use client";

import { useState, useEffect } from "react";
import { AlertCircle, Loader2 } from "lucide-react";
import { kruApi } from "@/lib/kru-api";
import { FilterContext } from "../analytics-dashboard";
import { SrcBadge } from "../shared";

interface AssessmentGapRow {
  lo: string;
  title: string;
  bloomLevel: string;
  domain: "cognitive" | "affective" | "psychomotor";
  examCount: number;
  status: "gap" | "partial" | "covered";
}

function GapBadge({ status }: { status: AssessmentGapRow["status"] }) {
  if (status === "covered") return <span className="bg-green-100 dark:bg-green-950/60 text-green-700 dark:text-green-300 px-2 py-0.5 rounded-full text-xs font-bold">🟢 ครบถ้วน</span>;
  if (status === "partial") return <span className="bg-yellow-100 dark:bg-yellow-950/60 text-yellow-700 dark:text-yellow-300 px-2 py-0.5 rounded-full text-xs font-bold">🟡 บางส่วน</span>;
  return <span className="bg-red-100 dark:bg-red-950/60 text-red-700 dark:text-red-300 px-2 py-0.5 rounded-full text-xs font-bold">🔴 ขาด</span>;
}

interface SfAssessmentGapProps {
  courseId: string;
  filter?: FilterContext | null;
}

export function SfAssessmentGap({ courseId, filter }: SfAssessmentGapProps) {
  const [hasTriedLoad, setHasTriedLoad] = useState(false);
  const [gapRes, setGapRes] = useState<any>(null);
  const [loading, setLoading] = useState(() => !!courseId);

  useEffect(() => {
    if (!courseId) return;
    let cancelled = false;
    setHasTriedLoad(true);
    setLoading(true);
    kruApi.getAssessmentGap(courseId, filter?.exams)
      .then((res) => { if (!cancelled) setGapRes(res); })
      .catch(() => { if (!cancelled) setGapRes(null); })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [courseId, filter?.exams, filter?.refreshKey]);

  const apiGaps: AssessmentGapRow[] = ((gapRes as any)?.data?.gaps || []).map((g: any, idx: number) => ({
    lo: (g.objective_id && g.objective_id.length <= 8) ? g.objective_id : `LO-${String(idx + 1).padStart(2, "0")}`,
    title: g.description || "ไม่มีชื่อ",
    bloomLevel: g.bloom_level || "Understand",
    domain: "cognitive" as const,
    examCount: typeof g.exam_count === "number" ? g.exam_count : Math.max(0, 3 - Math.floor(Math.abs(g.gap) / 10)),
    status: (g.exam_count === 0 || g.gap > 20) ? "gap" : g.gap > 8 ? "partial" : "covered" as const,
  }));

  const gapCount = apiGaps.filter((r) => r.status === "gap").length;

  const isMockData = gapRes?.data?.gaps?.some((g: any) => g.objective_id?.startsWith("LO-")) || false;

  return (
    <div className="bg-card border border-border rounded-2xl p-5 shadow-sm">
      <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
        <div>
          <p className="text-sm font-bold text-foreground">🎯 ช่องโหว่การวัดผล (Assessment Gap Detection)</p>
          <p className="text-xs text-muted-foreground mt-0.5">learning_objectives LEFT JOIN assessment_items</p>
        </div>
        <div className="flex items-center gap-2 flex-wrap">
          {!isMockData && gapCount > 0 && (
            <span className="text-xs font-bold text-red-600 dark:text-red-400 bg-red-100 dark:bg-red-950/60 px-2 py-0.5 rounded-full animate-pulse">
              {gapCount} วัตถุประสงค์ขาดข้อสอบ
            </span>
          )}
          <SrcBadge type="db" />
        </div>
      </div>

      {isMockData ? (
        <div className="bg-muted/30 border border-dashed border-border rounded-2xl p-6 text-center space-y-2.5">
          <p className="text-sm font-bold text-foreground">🎯 ยังไม่พบข้อมูลช่องว่างการประเมิน</p>
          <p className="text-xs text-muted-foreground leading-relaxed max-w-md mx-auto">
            กรุณาทำการผูกชุดข้อสอบและวัตถุประสงค์การเรียนรู้ (Learning Objectives) ในระบบเพื่อเปิดใช้งานตารางเปรียบเทียบช่องว่างการวัดผล
          </p>
        </div>
      ) : (
        <>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="bg-muted/50">
                  <th className="text-left px-3 py-2.5 font-semibold text-muted-foreground text-xs">วัตถุประสงค์การเรียนรู้</th>
                  <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs">Bloom Level</th>
                  <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs">พิสัย</th>
                  <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs">ข้อสอบ</th>
                  <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs">สถานะ</th>
                </tr>
              </thead>
              <tbody>
                {loading && (
                  <tr>
                    <td colSpan={5} className="p-3">
                      <div className="space-y-2 animate-pulse">
                        <div className="h-4 bg-muted rounded w-full" />
                        <div className="h-4 bg-muted/50 rounded w-full" />
                        <div className="h-4 bg-muted/50 rounded w-full" />
                      </div>
                    </td>
                  </tr>
                )}
                {!loading && apiGaps.length === 0 && (
                  <tr><td colSpan={5} className="text-center py-6 text-muted-foreground text-sm">ไม่มีข้อมูลช่องว่างการประเมิน</td></tr>
                )}
                {!loading && apiGaps.map((row) => (
                  <tr key={row.lo} className="border-t border-border hover:bg-muted/30 transition-colors">
                    <td className="px-3 py-2.5">
                      <span className="font-bold text-indigo-700 dark:text-indigo-400 mr-2">{row.lo}</span>
                      <span className="text-foreground">{row.title}</span>
                    </td>
                    <td className="px-3 py-2.5 text-center text-xs text-muted-foreground font-medium">{row.bloomLevel}</td>
                    <td className="px-3 py-2.5 text-center text-xs text-muted-foreground">
                      {row.domain === "cognitive" ? "🧠" : row.domain === "affective" ? "❤️" : "🖐"}{" "}
                      {row.domain === "cognitive" ? "พุทธิ" : row.domain === "affective" ? "จิต" : "ทักษะ"}
                    </td>
                    <td className="px-3 py-2.5 text-center font-mono text-foreground">{row.examCount} ข้อ</td>
                    <td className="px-3 py-2.5 text-center"><GapBadge status={row.status} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {!isMockData && gapCount > 0 && (
            <div className="mt-3 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 rounded-xl p-3 flex items-start gap-2">
              <AlertCircle className="w-4 h-4 text-red-500 dark:text-red-400 shrink-0 mt-0.5" />
              <div>
                <p className="text-xs font-semibold text-red-700 dark:text-red-400 mb-1">🚨 วัตถุประสงค์ที่ยังไม่มีข้อสอบรองรับ</p>
                {apiGaps.filter((r) => r.status === "gap").map((r) => (
                  <p key={r.lo} className="text-xs text-red-600 dark:text-red-400">• <strong>{r.lo}</strong>: {r.title} ({r.bloomLevel})</p>
                ))}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
