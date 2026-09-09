"use client";

import { useState, useEffect } from "react";
import { FileText, AlertTriangle, Download, X, Loader2 } from "lucide-react";
import { kruApi } from "@/lib/kru-api";
import { LoadingState, EmptyState, SectionHeader } from "../../shared";
import type { FilterContext } from "../../analytics-dashboard";

interface DataLessonPlansProps {
  courseId?: string;
  filter?: FilterContext | null;
}

export function DataLessonPlans({ courseId, filter }: DataLessonPlansProps) {
  const [data, setData] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedPlan, setSelectedPlan] = useState<any | null>(null);
  const [downloadingId, setDownloadingId] = useState<string | null>(null);
  const [downloadError, setDownloadError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    kruApi.getLessonPlans(courseId || undefined)
      .then((res) => { if (!cancelled) setData((res as any)?.data?.items || []); })
      .catch((err) => { if (!cancelled) { setData([]); setError(err?.message || "โหลดข้อมูลแผนการสอนไม่สำเร็จ"); } })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [courseId]);

  const handleDownloadOriginal = async (plan: any) => {
    if (!plan.document_id) return;
    setDownloadingId(plan.id);
    setDownloadError(null);
    try {
      const res = await kruApi.getOriginalDocument(plan.document_id);
      const blob = new Blob([res.data as any]);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      const disp = (res as any)?.headers?.["content-disposition"] || "";
      const m = /filename\*=UTF-8''([^";]+)/.exec(disp) || /filename="?([^";]+)"?/.exec(disp);
      a.download = (m && m[1]) ? decodeURIComponent(m[1]) : `${plan.title || "lesson_plan"}.docx`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } catch (err: any) {
      setDownloadError(err?.response?.data?.detail || err?.message || "โหลดไฟล์ต้นฉบับไม่สำเร็จ");
    } finally {
      setDownloadingId(null);
    }
  };

  return (
    <div className="bg-card border border-border rounded-2xl p-5 shadow-sm">
      <SectionHeader icon={FileText} title="แผนการสอน" subtitle="รายการแผนการสอนทั้งหมด — คลิกเพื่อดูเนื้อหาที่สกัดได้ หรือโหลดไฟล์ต้นฉบับ" />

      {error && (
        <div className="mb-4 rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 px-4 py-3 flex items-start gap-2">
          <AlertTriangle className="w-4 h-4 text-amber-600 dark:text-amber-400 mt-0.5 shrink-0" />
          <div className="flex-1 text-sm text-amber-800 dark:text-amber-300">
            <p className="font-medium">โหลดข้อมูลไม่สำเร็จ</p>
            <p className="text-xs mt-0.5">{error}</p>
          </div>
        </div>
      )}

      {downloadError && (
        <div className="mb-4 rounded-xl bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 px-4 py-3 flex items-start gap-2">
          <AlertTriangle className="w-4 h-4 text-red-600 dark:text-red-400 mt-0.5 shrink-0" />
          <div className="flex-1 text-sm text-red-800 dark:text-red-300">
            <p className="font-medium">โหลดไฟล์ต้นฉบับไม่สำเร็จ</p>
            <p className="text-xs mt-0.5">{downloadError}</p>
          </div>
        </div>
      )}

      {loading ? <LoadingState label="กำลังโหลดแผนการสอน..." /> :
        data.length === 0 ? <EmptyState label="ไม่มีข้อมูลแผนการสอน" /> : (
          <div className="space-y-2">
            {data.map((lp: any, i: number) => (
              <div key={lp.id || i} className="border border-border/50 rounded-xl p-3 hover:border-indigo-200 dark:hover:border-indigo-700 transition-colors">
                <div className="flex items-start justify-between flex-wrap gap-2">
                  <button
                    onClick={() => setSelectedPlan(lp)}
                    className="text-left flex-1 min-w-0"
                  >
                    <p className="text-sm font-semibold text-foreground hover:text-indigo-600 dark:hover:text-indigo-400 transition-colors">
                      {lp.title || lp.name || "ไม่มีชื่อ"}
                    </p>
                    <p className="text-xs text-muted-foreground mt-0.5">{lp.description || lp.subject_area || ""}</p>
                  </button>
                  <div className="flex items-center gap-2 shrink-0">
                    {lp.grade_level && <span className="text-xs bg-muted text-muted-foreground px-2 py-0.5 rounded-full">{lp.grade_level}</span>}
                    {lp.academic_year && <span className="text-xs bg-blue-50 dark:bg-blue-950/60 text-blue-700 dark:text-blue-300 px-2 py-0.5 rounded-full">{lp.academic_year}</span>}
                    {lp.document_id && (
                      <button
                        onClick={() => handleDownloadOriginal(lp)}
                        disabled={downloadingId === lp.id}
                        title="โหลดไฟล์ต้นฉบับ"
                        className="text-xs bg-emerald-50 dark:bg-emerald-950/40 hover:bg-emerald-100 dark:hover:bg-emerald-900/40 text-emerald-700 dark:text-emerald-300 px-2 py-1 rounded-lg border border-emerald-200 dark:border-emerald-800 flex items-center gap-1 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                      >
                        {downloadingId === lp.id ? (
                          <Loader2 className="w-3 h-3 animate-spin" />
                        ) : (
                          <Download className="w-3 h-3" />
                        )}
                        <span>ไฟล์ต้นฉบับ</span>
                      </button>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )
      }

      {/* ── Read-only lesson plan detail modal ── */}
      {selectedPlan && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-sm" onClick={() => setSelectedPlan(null)}>
          <div
            className="bg-card border border-border rounded-2xl shadow-2xl max-w-3xl w-full max-h-[85vh] overflow-hidden flex flex-col"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between p-5 border-b border-border bg-muted/30">
              <div className="min-w-0">
                <h3 className="text-base font-bold text-foreground truncate">{selectedPlan.title || selectedPlan.name || "ไม่มีชื่อ"}</h3>
                <p className="text-xs text-muted-foreground mt-0.5">
                  {[
                    selectedPlan.subject_area,
                    selectedPlan.academic_level && `ระดับ ${selectedPlan.academic_level}`,
                    selectedPlan.grade_level && `ชั้น ${selectedPlan.grade_level}`,
                    selectedPlan.academic_year,
                    selectedPlan.semester && `เทอม ${selectedPlan.semester}`,
                  ].filter(Boolean).join(" · ")}
                </p>
              </div>
              <button onClick={() => setSelectedPlan(null)} className="p-2 hover:bg-muted rounded-lg transition-colors shrink-0">
                <X className="w-5 h-5 text-muted-foreground" />
              </button>
            </div>

            <div className="flex-1 overflow-y-auto p-5 space-y-4">
              {selectedPlan.description && (
                <Section title="คำอธิบาย" content={selectedPlan.description} />
              )}
              {selectedPlan.unit_title && (
                <Section title="หน่วยที่" content={`${selectedPlan.unit_number || ""} ${selectedPlan.unit_title}`.trim()} />
              )}
              {selectedPlan.lesson_number && (
                <Section title="คาบที่" content={String(selectedPlan.lesson_number)} />
              )}
              {selectedPlan.duration_minutes && (
                <Section title="ระยะเวลา" content={`${selectedPlan.duration_minutes} นาที`} />
              )}
              {selectedPlan.learning_objectives_text && (
                <Section title="วัตถุประสงค์การเรียนรู้" content={selectedPlan.learning_objectives_text} />
              )}
              {selectedPlan.teaching_materials && (
                <Section title="สื่อการสอน" content={selectedPlan.teaching_materials} />
              )}
              {selectedPlan.teaching_methods && (
                <Section title="วิธีการสอน" content={selectedPlan.teaching_methods} />
              )}
              {selectedPlan.assessment_methods && (
                <Section title="วิธีการประเมิน" content={selectedPlan.assessment_methods} />
              )}
              {selectedPlan.homework_assignment && (
                <Section title="การบ้าน" content={selectedPlan.homework_assignment} />
              )}
              {selectedPlan.vocabulary_terms && (
                <Section title="คำศัพท์" content={Array.isArray(selectedPlan.vocabulary_terms) ? selectedPlan.vocabulary_terms.join(", ") : String(selectedPlan.vocabulary_terms)} />
              )}
              {selectedPlan.prerequisite_knowledge && (
                <Section title="ความรู้พื้นฐาน" content={selectedPlan.prerequisite_knowledge} />
              )}
              {selectedPlan.resources_needed && (
                <Section title="ทรัพยากรที่ต้องการ" content={selectedPlan.resources_needed} />
              )}
              {selectedPlan.obec_strand_name && (
                <Section title="สายการเรียนรู้ (OBEC)" content={selectedPlan.obec_strand_name} />
              )}
              {Array.isArray(selectedPlan.obec_standard_codes) && selectedPlan.obec_standard_codes.length > 0 && (
                <Section title="มาตรฐาน (OBEC)" content={selectedPlan.obec_standard_codes.join(", ")} />
              )}
              {Array.isArray(selectedPlan.obec_indicator_ids) && selectedPlan.obec_indicator_ids.length > 0 && (
                <Section title="ตัวชี้วัด (OBEC)" content={selectedPlan.obec_indicator_ids.join(", ")} />
              )}

              {/* Structured sections (extracted teaching/learning content) */}
              {Array.isArray(selectedPlan.sections) && selectedPlan.sections.length > 0 && (
                <div>
                  <h4 className="text-sm font-bold text-foreground mb-2">เนื้อหาแผนการสอน (สกัดได้)</h4>
                  <div className="space-y-2">
                    {selectedPlan.sections.map((sec: any, idx: number) => (
                      <div key={idx} className="border border-border/50 rounded-lg p-3 bg-muted/20">
                        <p className="text-xs font-bold text-indigo-600 dark:text-indigo-400 mb-1">
                          {sec.title || sec.section_title || `ส่วน ${idx + 1}`}
                        </p>
                        <p className="text-xs text-foreground whitespace-pre-wrap leading-relaxed">
                          {sec.content || sec.body || sec.text || JSON.stringify(sec, null, 2)}
                        </p>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Summary counts */}
              <div className="flex flex-wrap gap-2 pt-2 border-t border-border">
                <span className="text-xs bg-blue-50 dark:bg-blue-950/40 text-blue-700 dark:text-blue-300 px-2.5 py-1 rounded-full">
                  วัตถุประสงค์: {selectedPlan.objective_count ?? 0}
                </span>
                <span className="text-xs bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 px-2.5 py-1 rounded-full">
                  การประเมิน: {selectedPlan.assessment_count ?? 0}
                </span>
                {selectedPlan.processing_status && (
                  <span className="text-xs bg-muted text-muted-foreground px-2.5 py-1 rounded-full">
                    สถานะ: {selectedPlan.processing_status}
                  </span>
                )}
              </div>
            </div>

            {selectedPlan.document_id && (
              <div className="p-4 border-t border-border bg-muted/30 flex justify-end gap-2">
                <button
                  onClick={() => handleDownloadOriginal(selectedPlan)}
                  disabled={downloadingId === selectedPlan.id}
                  className="px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white text-sm font-bold rounded-xl flex items-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                >
                  {downloadingId === selectedPlan.id ? (
                    <Loader2 className="w-4 h-4 animate-spin" />
                  ) : (
                    <Download className="w-4 h-4" />
                  )}
                  โหลดไฟล์ต้นฉบับ
                </button>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

function Section({ title, content }: { title: string; content: string }) {
  if (!content) return null;
  return (
    <div>
      <h4 className="text-xs font-bold text-muted-foreground uppercase tracking-wide mb-1">{title}</h4>
      <p className="text-sm text-foreground whitespace-pre-wrap leading-relaxed">{content}</p>
    </div>
  );
}
