"use client";

import React, { useState } from "react";
import { Modal, ModalContent, ModalHeader, ModalTitle } from "@/components/ui/modal";
import { FileText, Loader2, X } from "lucide-react";
import { useFontSize } from "@/lib/accessibility/font-size-provider";
import { normalizeSubjectName } from "@/lib/constants/obec";
import { LessonPlanSectionEditor } from "@/components/kru/modals/LessonPlanSectionEditor";

const BLOOM_LEVELS: Record<string, string> = {
  remember: "Remember (จดจำ)",
  understand: "Understand (ความเข้าใจ)",
  apply: "Apply (การประยุกต์ใช้)",
  analyze: "Analyze (การวิเคราะห์)",
  evaluate: "Evaluate (การประเมิน)",
  create: "Create (การสร้างสรรค์)",
};

const ASSESSMENT_TYPES: Record<string, string> = {
  formative: "Formative (ระหว่างเรียน)",
  summative: "Summative (สรุปผล)",
  diagnostic: "Diagnostic (วินิจฉัย)",
};

const TOOL_TYPES: Record<string, string> = {
  observation_rubric: "Observation Rubric (แบบสังเกตทักษะ)",
  assignment: "Assignment (การตรวจภาระงาน)",
  observation: "Observation (การสังเกตพฤติกรรม)",
  performance: "Performance (การแสดงผล)",
  multiple_choice: "Multiple Choice (ปรนัย)",
  short_answer: "Short Answer (สั้น)",
  essay: "Essay (อัตนัย)",
  portfolio: "Portfolio (ผลงานรวม)",
  project: "Project (โครงงาน)",
};

// Unified OBEC canonical mapping — uses normalizeSubjectName() from @/lib/constants/obec
const SUBJECT_TH: Record<string, string> = {
  mathematics: normalizeSubjectName("mathematics"),
  science: normalizeSubjectName("science"),
  science_additional: normalizeSubjectName("วิทยาศาสตร์เพิ่มเติม"),
  thai: normalizeSubjectName("ภาษาไทย"),
  social_studies: normalizeSubjectName("social_studies"),
  geography: normalizeSubjectName("ภูมิศาสตร์"),
  foreign_language: normalizeSubjectName("foreign_language"),
  art: normalizeSubjectName("arts"),
  arts: normalizeSubjectName("arts"),
  music: normalizeSubjectName("music"),
  technology: normalizeSubjectName("technology"),
  health: normalizeSubjectName("สุขศึกษา"),
  physical_education: normalizeSubjectName("physical_education"),
  health_physical: normalizeSubjectName("health_physical"),
  career: normalizeSubjectName("career"),
  career_technology: normalizeSubjectName("career_technology"),
};

interface LessonPlanDetailModalProps {
  isOpen: boolean;
  onClose: () => void;
  planId: string | null;
  planData: any;
  objectives: any[];
  assessments: any[];
  loading: boolean;
  verifying: boolean;
  reExtracting: boolean;
  onVerify: () => void;
  onReExtract: () => void;
  // HITL section editing (P4.3)
  sectionSaving?: boolean;
  onSaveSections?: (sections: any[]) => Promise<void>;
  onFinalizeReview?: () => Promise<void>;
}

export const LessonPlanDetailModal: React.FC<LessonPlanDetailModalProps> = ({
  isOpen,
  onClose,
  planId,
  planData,
  objectives,
  assessments,
  loading,
  verifying,
  reExtracting,
  onVerify,
  onReExtract,
  sectionSaving,
  onSaveSections,
  onFinalizeReview,
}) => {
  const { contentScaleValue } = useFontSize();
  const [showSectionEditor, setShowSectionEditor] = useState(false);

  if (!isOpen || !planData) return null;

  return (
    <Modal open={isOpen} onOpenChange={onClose}>
      <ModalContent 
        className="max-w-2xl bg-card rounded-2xl shadow-xl overflow-hidden border border-border text-card-foreground"
        style={{ "--text-scale": contentScaleValue } as React.CSSProperties}
      >
        <ModalHeader className="bg-muted/50 border-b border-border p-4 flex items-center justify-between">
          <ModalTitle className="text-sm font-bold text-foreground flex items-center gap-2">
            <FileText className="w-5 h-5 text-muted-foreground" />
            {planData.title}
          </ModalTitle>
        </ModalHeader>
        
        <div className="p-6 space-y-5 max-h-[70vh] overflow-y-auto">
          {/* Status badge */}
          <div>
            <span className={`inline-flex items-center gap-1 px-3 py-1 rounded-full text-xs font-medium border ${
              planData.processing_status === "verified"
                ? "bg-emerald-100 text-emerald-700 border-emerald-200"
                : planData.processing_status === "completed" || planData.processing_status === "extracted"
                ? "bg-blue-100 text-blue-700 border-blue-200"
                : "bg-amber-100 text-amber-700 border-amber-200"
            }`}>
              {planData.processing_status === "verified" ? "✅ ยืนยันแล้ว"
                : planData.processing_status === "completed" || planData.processing_status === "extracted"
                ? "🔍 รอยืนยัน"
                : "⏳ รอสกัดข้อมูล"}
            </span>
          </div>

          {loading ? (
            <div className="flex items-center justify-center py-12">
              <Loader2 className="w-6 h-6 text-purple-500 animate-spin" />
              <span className="ml-2 text-sm text-muted-foreground">กำลังโหลดข้อมูล...</span>
            </div>
          ) : (
            <>
              {/* Unit Info */}
              {(planData.unit_number || planData.unit_title) && (
                <div>
                  <h3 className="text-xs font-bold text-muted-foreground uppercase tracking-wider mb-2 flex items-center gap-1">📖 ข้อมูลหน่วย</h3>
                  <div className="bg-muted/50 rounded-lg p-3 border border-border space-y-1">
                    <p className="text-sm text-foreground">
                      {planData.unit_number ? `หน่วยที่ ${planData.unit_number}` : ""}
                      {planData.unit_title ? ` — ${planData.unit_title}` : ""}
                      {planData.lesson_number ? ` / แผนที่ ${planData.lesson_number}` : ""}
                    </p>
                  </div>
                </div>
              )}

              {/* OBEC Curriculum */}
              {(planData.obec_strand_name || (planData.obec_indicator_ids && planData.obec_indicator_ids.length > 0)) && (
                <div>
                  <h3 className="text-xs font-bold text-muted-foreground uppercase tracking-wider mb-2 flex items-center gap-1">📌 หลักสูตร OBEC</h3>
                  <div className="bg-muted/50 rounded-lg p-3 border border-border space-y-1">
                    {planData.subject_area && (
                      <div className="flex items-center gap-2">
                        <span className="text-xs text-muted-foreground w-16 shrink-0">สาระ</span>
                        <span className="text-sm text-foreground">{SUBJECT_TH[planData.subject_area] || planData.subject_area}</span>
                      </div>
                    )}
                    {planData.obec_strand_name && (
                      <div className="flex items-center gap-2">
                        <span className="text-xs text-muted-foreground w-16 shrink-0">สาขา</span>
                        <span className="text-sm text-foreground">{planData.obec_strand_name}</span>
                      </div>
                    )}
                    {planData.obec_standard_codes && planData.obec_standard_codes.length > 0 && (
                      <div className="flex items-center gap-2">
                        <span className="text-xs text-muted-foreground w-16 shrink-0">มาตรฐาน</span>
                        <span className="text-sm text-foreground">{planData.obec_standard_codes.join(", ")}</span>
                      </div>
                    )}
                    {planData.obec_indicator_ids && planData.obec_indicator_ids.length > 0 && (
                      <div className="flex items-center gap-2">
                        <span className="text-xs text-muted-foreground w-16 shrink-0">ตัวชี้วัด</span>
                        <span className="text-sm text-foreground">{planData.obec_indicator_ids.length} ข้อ</span>
                      </div>
                    )}
                  </div>
                </div>
              )}

              {/* Learning Objectives */}
              {objectives.length > 0 && (
                <div>
                  <h3 className="text-xs font-bold text-muted-foreground uppercase tracking-wider mb-2 flex items-center gap-1">🎯 วัตถุประสงค์การเรียนรู้</h3>
                  <div className="space-y-2">
                    {objectives.map((obj: any, idx: number) => (
                      <div key={obj.id || idx} className="bg-muted/50 rounded-lg p-3 border border-border">
                        <p className="text-sm font-medium text-foreground">{obj.title || obj.description || "ไม่มีชื่อ"}</p>
                        <div className="flex items-center gap-2 mt-1">
                          {obj.bloom_taxonomy_level && (
                            <span className="px-1.5 py-0.5 bg-purple-100 text-purple-700 text-xs rounded">{BLOOM_LEVELS[obj.bloom_taxonomy_level] || obj.bloom_taxonomy_level}</span>
                          )}
                          {obj.difficulty_level && (
                            <span className="px-1.5 py-0.5 bg-muted text-muted-foreground text-xs rounded">ระดับ {obj.difficulty_level}</span>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {objectives.length === 0 &&
                (planData.processing_status === "completed" || planData.processing_status === "extracted") && (
                <div className="p-3 bg-amber-50 border border-amber-200 rounded-lg text-xs text-amber-700">
                  ⚠️ ไม่พบวัตถุประสงค์การเรียนรู้ — กด "สกัดข้อมูลใหม่" เพื่อสกัดข้อมูลชุดใหม่
                </div>
              )}

              {/* Assessment Items */}
              {assessments.length > 0 && (
                <div>
                  <h3 className="text-xs font-bold text-muted-foreground uppercase tracking-wider mb-2 flex items-center gap-1">📝 รายการประเมิน</h3>
                  <div className="space-y-2">
                    {assessments.map((ass: any, idx: number) => (
                      <div key={ass.id || idx} className="bg-muted/50 rounded-lg p-3 border border-border">
                        <p className="text-sm font-medium text-foreground">{ass.title || ass.question_text || "ไม่มีชื่อ"}</p>
                        <div className="flex items-center gap-2 mt-1">
                          {ass.assessment_type && (
                            <span className="px-1.5 py-0.5 bg-blue-100 text-blue-700 text-xs rounded">{ASSESSMENT_TYPES[ass.assessment_type] || ass.assessment_type}</span>
                          )}
                          {ass.question_type && (
                            <span className="px-1.5 py-0.5 bg-muted text-muted-foreground text-xs rounded">{TOOL_TYPES[ass.question_type] || ass.question_type}</span>
                          )}
                          {ass.max_points !== undefined && (
                            <span className="px-1.5 py-0.5 bg-muted text-muted-foreground text-xs rounded">{ass.max_points} คะแนน</span>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Teaching Methods */}
              {planData.teaching_methods && planData.teaching_methods.length > 0 && (
                <div>
                  <h3 className="text-xs font-bold text-muted-foreground uppercase tracking-wider mb-2 flex items-center gap-1">📖 วิธีการสอน</h3>
                  <div className="flex flex-wrap gap-1.5">
                    {planData.teaching_methods.map((m: string, i: number) => (
                      <span key={i} className="px-2 py-0.5 bg-blue-100 text-blue-700 text-xs rounded-full">{m}</span>
                    ))}
                  </div>
                </div>
              )}

              {/* Activities */}
              {planData.teaching_materials && planData.teaching_materials.length > 0 && (
                <div>
                  <h3 className="text-xs font-bold text-muted-foreground uppercase tracking-wider mb-2 flex items-center gap-1">🎬 กิจกรรมการเรียนรู้</h3>
                  <div className="flex flex-wrap gap-1.5">
                    {planData.teaching_materials.map((m: string, i: number) => (
                      <span key={i} className="px-2 py-0.5 bg-purple-100 text-purple-700 text-xs rounded-full">{m}</span>
                    ))}
                  </div>
                </div>
              )}

              {/* Resources */}
              {planData.resources_needed && planData.resources_needed.length > 0 && (
                <div>
                  <h3 className="text-xs font-bold text-muted-foreground uppercase tracking-wider mb-2 flex items-center gap-1">📚 แหล่งเรียนรู้/สื่อการสอน</h3>
                  <div className="flex flex-wrap gap-1.5">
                    {planData.resources_needed.map((r: string, i: number) => (
                      <span key={i} className="px-2 py-0.5 bg-emerald-100 text-emerald-700 text-xs rounded-full">{r}</span>
                    ))}
                  </div>
                </div>
              )}

              {/* Homework */}
              {planData.homework_assignment && (
                <div>
                  <h3 className="text-xs font-bold text-muted-foreground uppercase tracking-wider mb-2 flex items-center gap-1">📝 การบ้าน</h3>
                  <p className="text-sm text-foreground bg-muted/50 rounded-lg p-3 border border-border">{planData.homework_assignment}</p>
                </div>
              )}

              {/* Duration */}
              {planData.duration_minutes && (
                <div>
                  <h3 className="text-xs font-bold text-muted-foreground uppercase tracking-wider mb-2 flex items-center gap-1">⏱️ ระยะเวลาการสอน</h3>
                  <p className="text-sm text-foreground">{planData.duration_minutes} นาที</p>
                </div>
              )}

              {/* HITL: structured section editing (P4.3) */}
              <div>
                {!showSectionEditor ? (
                  <button
                    onClick={() => setShowSectionEditor(true)}
                    className="w-full border border-dashed border-purple-300 dark:border-purple-700 hover:border-purple-400 hover:bg-purple-50/40 dark:hover:bg-purple-950/20 rounded-xl px-4 py-2.5 text-xs font-semibold text-purple-600 dark:text-purple-400 transition-all"
                  >
                    🧱 แก้ไขแผนทีละส่วน (sections) {planData.sections ? "" : "(ยังไม่มี sections — สกัดใหม่ก่อน)"}
                  </button>
                ) : (
                  <LessonPlanSectionEditor
                    sections={planData.sections || []}
                    saving={!!sectionSaving}
                    onSaveSections={onSaveSections || (async () => {})}
                    onFinalize={onFinalizeReview || (async () => {})}
                  />
                )}
              </div>
            </>
          )}
        </div>

        <div className="p-4 border-t border-border bg-muted/50 flex gap-2 justify-end">
          <button
            onClick={onReExtract}
            disabled={reExtracting}
            className="px-4 py-2 border border-border rounded-xl text-xs font-semibold text-muted-foreground hover:bg-muted transition-all disabled:opacity-50"
          >
            {reExtracting ? "⏳ กำลังสกัดใหม่..." : "🔄 สกัดข้อมูลใหม่"}
          </button>
          
          <button
            onClick={onClose}
            className="px-4 py-2 bg-muted hover:bg-muted/80 text-foreground font-semibold text-xs rounded-xl transition-all"
          >
            ปิด
          </button>
          
          {planData.processing_status !== "verified" && (
            <button
              onClick={onVerify}
              disabled={verifying}
              className="px-4 py-2 bg-purple-600 hover:bg-purple-700 text-white rounded-xl text-xs font-semibold shadow-md transition-all disabled:opacity-50"
            >
              {verifying ? "⏳ กำลังบันทึก..." : "✅ ยืนยันแผนการสอน"}
            </button>
          )}
        </div>
      </ModalContent>
    </Modal>
  );
};
