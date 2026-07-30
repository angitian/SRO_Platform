"use client";

import { useState, useEffect } from "react";
import { AlertCircle, AlertTriangle, CheckCircle, Loader2 } from "lucide-react";
import { kruApi } from "@/lib/kru-api";
import { SrcBadge } from "../shared";
import { SfAssessmentGap } from "../sub/sf-assessment-gap";
import { SfItemAnalysis } from "../sub/sf-item-analysis";
import { SfDistractorAnalysis } from "../sub/sf-distractor-analysis";
import { FilterContext } from "../analytics-dashboard";

interface BloomMismatchItem {
  item_id: string;
  question_no: string;
  question_text: string;
  objective_title: string;
  expected_bloom: string;
  actual_cognitive: string;
  type: string | null;
  severity: "high" | "medium" | "low" | null;
  matched: boolean;
}

interface BloomMismatchRes {
  total_items: number;
  mismatched_count: number;
  mismatch_rate: number;
  mismatches: BloomMismatchItem[];
  items: BloomMismatchItem[];
  has_objective_link?: boolean;
}

function SfBloomMismatch({ courseId, filter }: { courseId: string; filter?: FilterContext | null }) {
  const [data, setData] = useState<BloomMismatchRes | null>(null);
  const [loading, setLoading] = useState(() => !!courseId);

  useEffect(() => {
    if (!courseId) return;
    let cancelled = false;
    setLoading(true);
    kruApi.getBloomMismatch(courseId, filter?.exams)
      .then((res) => {
        if (!cancelled) {
          setData((res as any)?.data ?? null);
        }
      })
      .catch((err) => {
        console.error("Error loading bloom mismatch:", err);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => { cancelled = true; };
  }, [courseId, filter?.exams, filter?.refreshKey]);

  const allItems = data?.items || data?.mismatches || [];
  const count = data?.mismatched_count ?? allItems.filter((i: BloomMismatchItem) => !i.matched).length;
  const totalItems = data?.total_items || allItems.length || 15;
  const rate = data?.mismatch_rate ?? ((count / totalItems) * 100).toFixed(1);
  const isMockOrUnlinked = !loading && data?.has_objective_link === false;

  return (
    <div className="bg-card border border-border rounded-2xl p-5 shadow-sm space-y-4">
      <div className="flex items-center justify-between flex-wrap gap-2">
        <div>
          <p className="text-sm font-bold text-foreground flex items-center gap-2">
            🔬 ตรวจสอบความสอดคล้อง Bloom Level (Over-testing Alert)
          </p>
          <p className="text-xs text-muted-foreground mt-0.5">
            เปรียบเทียบระดับความต้องการทางปัญญาของข้อสอบ (cognitive_demand) กับระดับ Bloom Taxonomy ของวัตถุประสงค์
          </p>
        </div>
        <div className="flex items-center gap-2">
          {isMockOrUnlinked ? (
            <span className="text-xs font-medium text-muted-foreground bg-muted px-2.5 py-1 rounded-full">
              ยังไม่ได้เชื่อมโยงข้อมูล
            </span>
          ) : count > 0 ? (
            <span className="text-xs font-bold text-amber-700 dark:text-amber-400 bg-amber-100 dark:bg-amber-950/60 px-2.5 py-1 rounded-full flex items-center gap-1">
              <AlertTriangle className="w-3.5 h-3.5" /> พบ {count} ข้อไม่สอดคล้อง จากข้อสอบ {totalItems} ข้อ ({rate}%)
            </span>
          ) : (
            <span className="text-xs font-bold text-emerald-700 dark:text-emerald-400 bg-emerald-100 dark:bg-emerald-950/60 px-2.5 py-1 rounded-full flex items-center gap-1">
              <CheckCircle className="w-3.5 h-3.5" /> สอดคล้อง 100% (จากข้อสอบ {totalItems} ข้อ)
            </span>
          )}
          <SrcBadge type="db" />
        </div>
      </div>

      {loading && (
        <div className="py-8 flex flex-col items-center justify-center text-muted-foreground gap-2">
          <Loader2 className="w-6 h-6 animate-spin text-indigo-500" />
          <p className="text-xs">กำลังตรวจสอบระดับความสอดคล้อง Bloom Taxonomy...</p>
        </div>
      )}

      {!loading && isMockOrUnlinked ? (
        <div className="bg-muted/30 border border-dashed border-border rounded-2xl p-6 text-center space-y-2.5">
          <p className="text-sm font-bold text-foreground">🔬 ยังไม่พบการวิเคราะห์ความสอดคล้อง Bloom Level</p>
          <p className="text-xs text-muted-foreground leading-relaxed max-w-md mx-auto">
            กรุณาทำการเชื่อมโยง/ผูกข้อสอบกับวัตถุประสงค์การเรียนรู้ (Learning Objectives) ในระบบ เพื่อเริ่มใช้งานการตรวจสอบความสอดคล้องทางพุทธิพิสัยและระบบแจ้งเตือน Over-testing / Under-testing
          </p>
        </div>
      ) : (
        <>
          {!loading && allItems.length === 0 && (
            <div className="py-6 text-center text-muted-foreground text-sm">
              ไม่พบข้อมูลข้อสอบในระบบ
            </div>
          )}

          {!loading && allItems.length > 0 && (
            <div className="space-y-3">
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="bg-muted/50">
                      <th className="text-left px-3 py-2 font-semibold text-muted-foreground text-xs rounded-tl-xl">ข้อสอบ</th>
                      <th className="text-left px-3 py-2 font-semibold text-muted-foreground text-xs">วัตถุประสงค์การเรียนรู้เป้าหมาย</th>
                      <th className="text-center px-3 py-2 font-semibold text-muted-foreground text-xs">Bloom เป้าหมาย</th>
                      <th className="text-center px-3 py-2 font-semibold text-muted-foreground text-xs">ระดับข้อสอบจริง</th>
                      <th className="text-center px-3 py-2 font-semibold text-muted-foreground text-xs rounded-tr-xl">สถานะ</th>
                    </tr>
                  </thead>
                  <tbody>
                    {allItems.map((row) => (
                      <tr key={row.item_id} className={`border-t border-border hover:bg-muted/30 transition-colors ${!row.matched ? "bg-amber-50/30 dark:bg-amber-950/20" : ""}`}>
                        <td className="px-3 py-2.5">
                          <span className="font-bold text-indigo-700 dark:text-indigo-400 mr-2">{row.question_no}</span>
                          <span className="text-foreground text-xs">{row.question_text}</span>
                        </td>
                        <td className="px-3 py-2.5 text-xs text-muted-foreground">{row.objective_title}</td>
                        <td className="px-3 py-2.5 text-center text-xs font-semibold text-indigo-600 dark:text-indigo-400 bg-indigo-50/50 dark:bg-indigo-950/30 rounded">
                          {row.expected_bloom}
                        </td>
                        <td className="px-3 py-2.5 text-center text-xs font-semibold text-purple-600 dark:text-purple-400 bg-purple-50/50 dark:bg-purple-950/30 rounded">
                          {row.actual_cognitive}
                        </td>
                        <td className="px-3 py-2.5 text-center">
                          {row.matched ? (
                            <span className="px-2 py-0.5 rounded-full text-xs font-bold bg-emerald-100 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300">
                              ✓ สอดคล้อง
                            </span>
                          ) : row.type && row.type.includes("Over-testing") ? (
                            <span className="px-2 py-0.5 rounded-full text-xs font-bold bg-rose-100 dark:bg-rose-950/60 text-rose-800 dark:text-rose-300">
                              ⚠️ Over-testing
                            </span>
                          ) : row.type && row.type.includes("Under-testing") ? (
                            <span className="px-2 py-0.5 rounded-full text-xs font-bold bg-amber-100 dark:bg-amber-950/60 text-amber-800 dark:text-amber-300">
                              📉 Under-testing
                            </span>
                          ) : (
                            <span className="px-2 py-0.5 rounded-full text-xs font-bold bg-muted text-muted-foreground">
                              {row.type || "ไม่ตรง"}
                            </span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {count > 0 && (
                <div className="bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 rounded-xl p-3 flex items-start gap-2.5">
                  <AlertCircle className="w-4 h-4 text-amber-600 dark:text-amber-400 shrink-0 mt-0.5" />
                  <div className="text-xs text-amber-800 dark:text-amber-300 leading-relaxed">
                    <strong>ข้อแนะนำทางวิชาการ:</strong> การเกิด <strong>Over-testing</strong> แสดงว่าข้อสอบวัดระดับทางปัญญาสูงกว่าที่กำหนดไว้ในแผนการสอน ทำให้อัตราการสอบผ่านต่ำลงโดยไม่จำเป็น ส่วน <strong>Under-testing</strong> แสดงว่าข้อสอบไม่ได้ท้าทายความคิดระดับสูงตามวัตถุประสงค์
                  </div>
                </div>
              )}
            </div>
          )}
        </>
      )}
    </div>
  );
}

// ── Main Component ─────────────────────────────────────────────────────────
interface TabAssessmentProps {
  courseId?: string;
  filter?: FilterContext | null;
}

export function TabAssessment({ courseId = "", filter }: TabAssessmentProps) {
  return (
    <div className="space-y-5">
      <SfAssessmentGap courseId={courseId} filter={filter} />
      <SfBloomMismatch courseId={courseId} filter={filter} />
      <SfItemAnalysis courseId={courseId} filter={filter} />
      <SfDistractorAnalysis courseId={courseId} filter={filter} />
    </div>
  );
}
