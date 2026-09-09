"use client";

import { useState, useEffect } from "react";
import { HelpCircle, X, ExternalLink } from "lucide-react";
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
  const [selectedBatch, setSelectedBatch] = useState<any | null>(null);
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

  const openInWorkspace = (batch: any) => {
    if (!batch.document_id || !courseId) return;
    const url = `/plugins/kru/workspace?course=${encodeURIComponent(courseId)}&document=${encodeURIComponent(batch.document_id)}`;
    window.open(url, "_blank");
  };

  return (
    <div className="bg-card border border-border rounded-2xl p-5 shadow-sm">
      <SectionHeader icon={HelpCircle} title="ข้อสอบ/แบบประเมิน" subtitle="รายการชุดข้อสอบทั้งหมดในระบบ — คลิกเพื่อดูรายละเอียด หรือเปิดในหน้างาน" />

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
                    {/* Action bar: open detail modal + open in workspace */}
                    <div className="flex items-center justify-between mb-3 flex-wrap gap-2">
                      <button
                        onClick={(e) => { e.stopPropagation(); setSelectedBatch(b); }}
                        className="px-3 py-1.5 bg-violet-50 dark:bg-violet-950/40 hover:bg-violet-100 dark:hover:bg-violet-900/40 text-violet-700 dark:text-violet-300 text-xs font-bold rounded-lg border border-violet-200 dark:border-violet-800 flex items-center gap-1.5 transition-colors"
                      >
                        <HelpCircle className="w-3.5 h-3.5" />
                        ดูรายละเอียดเต็ม
                      </button>
                      {b.document_id && courseId && (
                        <button
                          onClick={(e) => { e.stopPropagation(); openInWorkspace(b); }}
                          className="px-3 py-1.5 bg-blue-50 dark:bg-blue-950/40 hover:bg-blue-100 dark:hover:bg-blue-900/40 text-blue-700 dark:text-blue-300 text-xs font-bold rounded-lg border border-blue-200 dark:border-blue-800 flex items-center gap-1.5 transition-colors"
                          title="เปิดในหน้างาน (ตรวจสอบรายข้อ / แก้ไข / เอกสารต้นฉบับ)"
                        >
                          <ExternalLink className="w-3.5 h-3.5" />
                          เปิดในหน้างาน
                        </button>
                      )}
                    </div>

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

      {/* ── Full detail modal (read-only) ── */}
      {selectedBatch && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-sm" onClick={() => setSelectedBatch(null)}>
          <div
            className="bg-card border border-border rounded-2xl shadow-2xl max-w-4xl w-full max-h-[85vh] overflow-hidden flex flex-col"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between p-5 border-b border-border bg-muted/30">
              <div className="min-w-0">
                <h3 className="text-base font-bold text-foreground truncate">{selectedBatch.source_filename || "ชุดข้อสอบไม่มีชื่อ"}</h3>
                <p className="text-xs text-muted-foreground mt-0.5">
                  {selectedBatch.total_items_extracted || selectedBatch.items?.length || 0} ข้อ
                  {selectedBatch.created_at && ` · นำเข้าเมื่อ ${new Date(selectedBatch.created_at).toLocaleDateString("th-TH")}`}
                </p>
              </div>
              <div className="flex items-center gap-2 shrink-0">
                {selectedBatch.document_id && courseId && (
                  <button
                    onClick={() => openInWorkspace(selectedBatch)}
                    className="px-3 py-1.5 bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold rounded-lg flex items-center gap-1.5 transition-colors"
                  >
                    <ExternalLink className="w-3.5 h-3.5" />
                    เปิดในหน้างาน
                  </button>
                )}
                <button onClick={() => setSelectedBatch(null)} className="p-2 hover:bg-muted rounded-lg transition-colors">
                  <X className="w-5 h-5 text-muted-foreground" />
                </button>
              </div>
            </div>

            <div className="flex-1 overflow-y-auto p-5">
              {(!selectedBatch.items || selectedBatch.items.length === 0) ? (
                <p className="text-sm text-muted-foreground text-center py-8">ไม่มีข้อสอบย่อยในชุดนี้</p>
              ) : (
                <div className="space-y-3">
                  {selectedBatch.items.map((item: any, idx: number) => (
                    <div key={item.id || idx} className="border border-border/50 rounded-xl p-4 bg-muted/20">
                      <div className="flex items-start justify-between gap-3 mb-2">
                        <div className="flex items-center gap-2">
                          <span className="text-xs font-bold bg-indigo-50 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300 px-2 py-0.5 rounded-full">
                            ข้อ {item.question_no || idx + 1}
                          </span>
                          {item.item_type && item.item_type !== "-" && (
                            <span className="text-xs bg-muted text-muted-foreground px-2 py-0.5 rounded-full">{item.item_type}</span>
                          )}
                          {item.bloom_level && (
                            <span className="text-xs bg-purple-50 dark:bg-purple-950/40 text-purple-700 dark:text-purple-300 px-2 py-0.5 rounded-full">{item.bloom_level}</span>
                          )}
                        </div>
                        <span className="text-xs text-muted-foreground shrink-0">คะแนนเต็ม: {item.max_points ?? "-"}</span>
                      </div>
                      <p className="text-sm text-foreground whitespace-pre-wrap leading-relaxed">
                        {item.question_text || item.title || item.question_body || "-"}
                      </p>
                      {Array.isArray(item.obec_indicators) && item.obec_indicators.length > 0 && (
                        <div className="mt-2 flex flex-wrap gap-1.5 items-center">
                          <span className="text-xxs text-muted-foreground font-semibold">ตัวชี้วัด:</span>
                          {item.obec_indicators.map((ind: any, i: number) => {
                            // Enriched object from backend: {number, standard_code, grade, description}
                            if (ind && typeof ind === "object" && !Array.isArray(ind)) {
                              const num = ind.number || ind.indicator_number || "";
                              const std = ind.standard_code || "";
                              const grade = ind.grade || "";
                              const desc = ind.description || ind.indicator_description || "";
                              const label = [std, grade && `${grade}/${num}`].filter(Boolean).join(" ") || num || "ตัวชี้วัด";
                              const title = desc ? `${std} ${grade}/${num}: ${desc}` : label;
                              return (
                                <span
                                  key={i}
                                  title={title}
                                  className="text-xxs bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 px-2 py-0.5 rounded-full border border-emerald-200 dark:border-emerald-800 cursor-help"
                                >
                                  {label}
                                </span>
                              );
                            }
                            // Fallback: raw string (e.g. legacy ["1"]) — at least label it
                            return (
                              <span
                                key={i}
                                title="ตัวชี้วัด OBEC (ยังไม่ได้เชื่อมแผนการสอน)"
                                className="text-xxs bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 px-2 py-0.5 rounded-full border border-emerald-200 dark:border-emerald-800 cursor-help"
                              >
                                ตัวชี้วัด {String(ind)}
                              </span>
                            );
                          })}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
