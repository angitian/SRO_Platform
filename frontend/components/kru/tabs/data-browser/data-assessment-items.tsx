"use client";

import { useState, useEffect } from "react";
import { HelpCircle } from "lucide-react";
import { kruApi } from "@/lib/kru-api";
import { LoadingState, SectionHeader } from "../../shared";
import { postgresApi } from "@/lib/api";
import type { FilterContext } from "../../analytics-dashboard";

interface DataAssessmentItemsProps {
  courseId?: string;
  filter?: FilterContext | null;
}

export function DataAssessmentItems({ courseId, filter }: DataAssessmentItemsProps) {
  const [batches, setBatches] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [expandedBatchId, setExpandedBatchId] = useState<string | null>(null);
  const [teacherInfo, setTeacherInfo] = useState<any>(null);

  useEffect(() => {
    let cancelled = false;
    postgresApi.post("/kru/teacher-profile")
      .then((res) => {
        if (!cancelled) setTeacherInfo(res.data);
      })
      .catch((err) => console.error("Failed to load teacher profile:", err));
    return () => { cancelled = true; };
  }, []);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);

    kruApi.getExamBatches(courseId || undefined)
      .then((res) => {
        if (cancelled) return;
        setBatches((res as any)?.data?.items || (res as any)?.items || []);
      })
      .catch((err) => {
        console.error("Failed to load exam batches:", err);
        if (!cancelled) {
          setBatches([]);
        }
      })
      .finally(() => { if (!cancelled) setLoading(false); });

    return () => { cancelled = true; };
  }, [courseId]);

  return (
    <div className="bg-card border border-border rounded-2xl p-5 shadow-sm">
      <SectionHeader icon={HelpCircle} title="ข้อสอบ/แบบประเมิน" subtitle="รายการชุดข้อสอบทั้งหมดในระบบ" />

      {loading ? (
        <LoadingState label="กำลังโหลดชุดข้อสอบ..." />
      ) : batches.length === 0 ? (
        <div className="text-center py-10 bg-muted/50 rounded-2xl border border-dashed border-border p-6">
          <p className="text-sm font-semibold text-muted-foreground">ไม่มีชุดข้อสอบที่เชื่อมโยงกับวิชานี้สำหรับบัญชีผู้สอนของท่าน</p>
          <p className="text-xs text-muted-foreground/70 mt-2 max-w-lg mx-auto leading-relaxed">
            ระบบทำการกรองชุดข้อสอบแยกตามบัญชีผู้ใช้งานเพื่อความปลอดภัย ข้อมูลจะแสดงเฉพาะชุดข้อสอบที่นำเข้าโดยบัญชีผู้สอนที่กำลังใช้งานและตรงกับรายวิชาที่เลือกเท่านั้น
          </p>
        </div>
      ) : (
        <div className="space-y-3">
          {batches.map((b) => {
            const isExpanded = expandedBatchId === b.id;
            return (
              <div key={b.id} className="border border-border/50 rounded-xl overflow-hidden hover:border-indigo-200 dark:hover:border-indigo-700 transition-colors">
                <div
                  onClick={() => setExpandedBatchId(isExpanded ? null : b.id)}
                  className="flex items-center justify-between p-4 bg-muted/30 hover:bg-muted/50 cursor-pointer transition-colors"
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <span className="text-lg">📁</span>
                    <div className="min-w-0">
                      <p className="text-sm font-bold text-foreground truncate">{b.source_filename || "ชุดข้อสอบไม่มีชื่อ"}</p>
                      <p className="text-xs text-muted-foreground mt-0.5">
                        นำเข้าเมื่อ: {b.created_at ? new Date(b.created_at).toLocaleDateString("th-TH") : "-"}
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-3 shrink-0">
                    <span className="text-xs bg-indigo-50 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300 font-bold px-2.5 py-1 rounded-full">
                      {b.total_items_extracted || b.items?.length || 0} ข้อ
                    </span>
                    <span className="text-xs text-muted-foreground font-semibold">
                      {isExpanded ? "▲ ซ่อน" : "▼ ดูข้อสอบย่อย"}
                    </span>
                  </div>
                </div>
                {isExpanded && (
                  <div className="border-t border-border/50 bg-card p-4">
                    {(!b.items || b.items.length === 0) ? (
                      <p className="text-xs text-muted-foreground py-2 text-center">ไม่มีข้อสอบย่อยในชุดนี้</p>
                    ) : (
                      <div className="overflow-x-auto">
                        <table className="w-full text-xs text-left">
                          <thead>
                            <tr className="bg-muted/50 text-muted-foreground font-semibold border-b border-border/50">
                              <th className="px-3 py-2">ข้อที่</th>
                              <th className="px-3 py-2">คำถาม</th>
                              <th className="px-3 py-2">ประเภท</th>
                              <th className="px-3 py-2 text-center">คะแนนเต็ม</th>
                              <th className="px-3 py-2">Bloom</th>
                            </tr>
                          </thead>
                          <tbody>
                            {b.items.map((item: any, idx: number) => (
                              <tr key={item.id || idx} className="border-b border-border/30 hover:bg-muted/30">
                                <td className="px-3 py-2 font-mono text-muted-foreground">{item.question_no || idx + 1}</td>
                                <td className="px-3 py-2 text-foreground font-medium max-w-sm truncate">{item.question_text || item.title || "-"}</td>
                                <td className="px-3 py-2 text-muted-foreground">{item.item_type || "-"}</td>
                                <td className="px-3 py-2 text-center text-muted-foreground">{item.max_points ?? "-"}</td>
                                <td className="px-3 py-2 text-indigo-600 dark:text-indigo-400 font-semibold">{item.bloom_level || "-"}</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    )}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
