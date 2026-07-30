"use client";

import { useState, useEffect } from "react";
import { Loader2, HelpCircle } from "lucide-react";
import { kruApi } from "@/lib/kru-api";
import { FilterContext } from "../analytics-dashboard";
import { SrcBadge } from "../shared";

interface ItemAnalysisRow {
  item_id: string;
  question_no: string;
  question: string;
  bloom_level: string;
  p_value: number | null;
  r_value: number | null;
  sample_size: number;
  quality: string;
}

interface SfItemAnalysisProps {
  courseId?: string;
  filter?: FilterContext | null;
}

function PValueBadge({ val }: { val: number | null | undefined }) {
  if (val === null || val === undefined) return <span className="text-muted-foreground font-mono text-xs">-</span>;
  if (val >= 0.8) return <span className="text-emerald-700 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 px-2 py-0.5 rounded font-mono font-bold text-xs">{val} (ง่าย)</span>;
  if (val >= 0.4) return <span className="text-indigo-700 dark:text-indigo-400 bg-indigo-50 dark:bg-indigo-950/40 border border-indigo-200 dark:border-indigo-800 px-2 py-0.5 rounded font-mono font-bold text-xs">{val} (พอเหมาะ)</span>;
  return <span className="text-rose-700 dark:text-rose-400 bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800 px-2 py-0.5 rounded font-mono font-bold text-xs">{val} (ยาก)</span>;
}

function RValueBadge({ val }: { val: number | null | undefined }) {
  if (val === null || val === undefined) return <span className="text-muted-foreground font-mono text-xs">-</span>;
  if (val >= 0.4) return <span className="text-emerald-700 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 px-2 py-0.5 rounded font-mono font-bold text-xs">{val} (สูงมาก)</span>;
  if (val >= 0.2) return <span className="text-amber-700 dark:text-amber-400 bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 px-2 py-0.5 rounded font-mono font-bold text-xs">{val} (ปานกลาง)</span>;
  return <span className="text-red-700 dark:text-red-400 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 px-2 py-0.5 rounded font-mono font-bold text-xs">{val} (ควรปรับปรุง)</span>;
}

function QualityBadge({ quality }: { quality?: string | null }) {
  const q = quality || "";
  if (q.includes("ดีมาก")) {
    return <span className="bg-emerald-100 text-emerald-800 px-2.5 py-1 rounded-full text-xs font-bold">🟢 ดีมาก</span>;
  }
  if (q.includes("ค่อนข้างยาก") || q.includes("ยาก")) {
    return <span className="bg-amber-100 text-amber-800 px-2.5 py-1 rounded-full text-xs font-bold">🟡 ค่อนข้างยาก</span>;
  }
  if (q.includes("ค่อนข้างง่าย") || q.includes("ง่าย")) {
    return <span className="bg-blue-100 text-blue-800 px-2.5 py-1 rounded-full text-xs font-bold">🔵 ค่อนข้างง่าย</span>;
  }
  return <span className="bg-muted text-muted-foreground px-2.5 py-1 rounded-full text-xs font-bold">⚪ {q || "ยังไม่มีข้อมูล"}</span>;
}

export function SfItemAnalysis({ courseId = "", filter }: SfItemAnalysisProps) {
  const [items, setItems] = useState<ItemAnalysisRow[]>([]);
  const [loading, setLoading] = useState(() => !!courseId);
  const [hasResponses, setHasResponses] = useState(true);

  useEffect(() => {
    if (!courseId) return;
    let cancelled = false;
    setLoading(true);
    kruApi.getItemAnalysis(courseId, filter?.exams)
      .then((res) => {
        if (!cancelled) {
          const list = (res as any)?.data?.items || [];
          setItems(list);
          setHasResponses((res as any)?.data?.has_student_responses !== false);
        }
      })
      .catch((err) => {
        console.error("Error loading item analysis:", err);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => { cancelled = true; };
  }, [courseId, filter?.exams, filter?.refreshKey]);

  const validPItems = items.filter((i) => typeof i.p_value === "number" && i.p_value !== null);
  const avgP = validPItems.length > 0 ? (validPItems.reduce((acc, i) => acc + (i.p_value ?? 0), 0) / validPItems.length).toFixed(2) : "-";
  const validRItems = items.filter((i) => typeof i.r_value === "number" && i.r_value !== null);
  const avgR = validRItems.length > 0 ? (validRItems.reduce((acc, i) => acc + (i.r_value ?? 0), 0) / validRItems.length).toFixed(2) : "-";
  const excellentCount = items.filter((i) => i.quality?.includes("ดีมาก")).length;

  const isMockData = items.length === 0 && !loading;

  return (
    <div className="bg-card border border-border rounded-2xl p-5 shadow-sm space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between flex-wrap gap-2">
        <div>
          <p className="text-sm font-bold text-foreground">📊 วิเคราะห์คุณภาพข้อสอบรายข้อ (Item Analysis — p/r-value)</p>
          <p className="text-xs text-muted-foreground mt-0.5">ดัชนีความยาก (p-value: 0.2-0.8) และดัชนีอำนาจจำแนก (r-value: ≥0.20)</p>
        </div>
        <SrcBadge type="db" />
      </div>

      {isMockData ? (
        <div className="bg-muted/30 border border-dashed border-border rounded-2xl p-6 text-center space-y-2.5">
          <p className="text-sm font-bold text-foreground">📋 ยังไม่พบข้อมูลสแกนชุดข้อสอบวิชานี้</p>
          <p className="text-xs text-muted-foreground leading-relaxed max-w-md mx-auto">
            กรุณาทำการอัปโหลดสแกนชุดข้อสอบรายข้อในระบบเพื่อเริ่มใช้งานการวิเคราะห์ระดับความยาก (p-value), อำนาจจำแนก (r-value) และการวิเคราะห์รายข้อมิติต่าง ๆ
          </p>
        </div>
      ) : (
        <>
          {!hasResponses && (
            <div className="bg-muted/30 border border-border rounded-xl p-3 text-xs text-muted-foreground mb-2">
              📋 <strong>แสดงรายการข้อสอบจากชุดที่สกัดแล้ว:</strong> ขณะนี้ยังไม่มีข้อมูลคะแนนสอบตอบรายข้อของนักเรียน (ระบบจึงยังไม่แสดงผลสถิติความยาก p และอำนาจจำแนก r)
            </div>
          )}
          {/* Summary KPI row */}
          {items.length > 0 && (
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              <div className="bg-muted/30 border border-border rounded-xl p-3 text-center">
                <p className="text-xxs text-muted-foreground font-medium">จำนวนข้อสอบ</p>
                <p className="text-base font-bold text-foreground">{items.length} ข้อ</p>
              </div>
              <div className="bg-indigo-50 border border-indigo-100 rounded-xl p-3 text-center">
                <p className="text-xxs text-indigo-600 font-medium">ค่าความยากเฉลี่ย (p)</p>
                <p className="text-base font-bold text-indigo-700">{avgP}</p>
              </div>
              <div className="bg-emerald-50 border border-emerald-100 rounded-xl p-3 text-center">
                <p className="text-xxs text-emerald-600 font-medium">อำนาจจำแนกเฉลี่ย (r)</p>
                <p className="text-base font-bold text-emerald-700">{avgR}</p>
              </div>
              <div className="bg-green-50 border border-green-100 rounded-xl p-3 text-center">
                <p className="text-xxs text-green-600 font-medium">ข้อสอบคุณภาพดีมาก</p>
                <p className="text-base font-bold text-green-700">{excellentCount} / {items.length}</p>
              </div>
            </div>
          )}

          {/* Table */}
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="bg-muted/50">
                  <th className="text-left px-3 py-2.5 font-semibold text-muted-foreground text-xs rounded-tl-xl">ข้อสอบ</th>
                  <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs">Bloom Level</th>
                  <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs">
                    <div className="inline-flex items-center gap-1 group relative cursor-help">
                      <span>ความยาก (p)</span>
                      <HelpCircle className="w-3 h-3 text-muted-foreground" />
                      <div className="absolute top-full mt-1 hidden group-hover:block w-48 p-2 bg-popover text-popover-foreground text-xxs rounded shadow-xl z-50 text-left font-normal border border-border">
                        ค่า p อยู่ระหว่าง 0.20-0.80 แสดงว่าความยากพอเหมาะสม ไม่ยากหรือซาบซึ้งเกินไป
                      </div>
                    </div>
                  </th>
                  <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs">
                    <div className="inline-flex items-center gap-1 group relative cursor-help">
                      <span>อำนาจจำแนก (r)</span>
                      <HelpCircle className="w-3 h-3 text-muted-foreground" />
                      <div className="absolute top-full mt-1 hidden group-hover:block w-48 p-2 bg-popover text-popover-foreground text-xxs rounded shadow-xl z-50 text-left font-normal border border-border">
                        ค่า r ≥ 0.20 แสดงว่าข้อสอบสามารถจำแนกกลุ่มเก่งและกลุ่มอ่อนได้ดี
                      </div>
                    </div>
                  </th>
                  <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs">กลุ่มตัวอย่าง</th>
                  <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs rounded-tr-xl">สรุปคุณภาพ</th>
                </tr>
              </thead>
              <tbody>
                {loading && (
                  <tr>
                    <td colSpan={6} className="p-4">
                      <div className="space-y-2 animate-pulse">
                        <div className="h-4 bg-muted rounded w-full" />
                        <div className="h-4 bg-muted/50 rounded w-full" />
                        <div className="h-4 bg-muted/50 rounded w-full" />
                      </div>
                    </td>
                  </tr>
                )}
                {!loading && items.length === 0 && (
                  <tr>
                    <td colSpan={6} className="text-center py-8 text-muted-foreground text-sm">
                      ไม่มีข้อมูลการวิเคราะห์คุณภาพข้อสอบรายข้อ
                    </td>
                  </tr>
                )}
                {!loading && items.map((row) => (
                  <tr key={row.item_id} className="border-t border-border hover:bg-muted/30 transition-colors">
                    <td className="px-3 py-2.5">
                      <span className="font-bold text-indigo-700 dark:text-indigo-400 mr-2">{row.question_no}</span>
                      <span className="text-foreground">{row.question || (row as any).question_text || "ไม่มีข้อความโจทย์"}</span>
                    </td>
                    <td className="px-3 py-2.5 text-center text-xs text-muted-foreground font-medium">
                      {row.bloom_level}
                    </td>
                    <td className="px-3 py-2.5 text-center">
                      <PValueBadge val={row.p_value} />
                    </td>
                    <td className="px-3 py-2.5 text-center">
                      <RValueBadge val={row.r_value} />
                    </td>
                    <td className="px-3 py-2.5 text-center text-xs text-muted-foreground font-mono">
                      {row.sample_size} คน
                    </td>
                    <td className="px-3 py-2.5 text-center">
                      <QualityBadge quality={row.quality} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}
