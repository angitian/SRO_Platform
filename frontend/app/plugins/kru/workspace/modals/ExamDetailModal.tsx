"use client";

import React, { useRef } from "react";
import { FileText, X } from "lucide-react";
import { kruApi } from "@/lib/kru-api";
import { EXAM_TYPES } from "@/lib/constants/exam-types";
import { ExamQuestionCard } from "./ExamQuestionCard";
import DatasetConsentToggle from "@/components/kru/dataset/DatasetConsentToggle";
import { CourseMismatchBanner, type CourseMismatch } from "@/components/kru/CourseMismatchBanner";

// P13: centralized required-field list for exam metadata
const REQUIRED_EXAM_FIELDS: { key: string; label: string }[] = [
  { key: "subject_area", label: "สาระ" },
  { key: "grade_label", label: "ระดับชั้น" },
  { key: "exam_title", label: "ชื่อข้อสอบ" },
  { key: "total_items", label: "จำนวนข้อ" },
  { key: "semester", label: "ภาคเรียน" },
  { key: "academic_year", label: "ปีการศึกษา" },
  { key: "exam_type", label: "ประเภทการสอบ" },
  { key: "linkedPlanId", label: "แผนการสอน" },
];

function isEmptyValue(val: any): boolean {
  if (val === null || val === undefined || val === "") return true;
  if (typeof val === "number" && val <= 0) return true;
  return false;
}

interface LessonPlan {
  id: string;
  title: string;
  status: string;
  [key: string]: any;
}

export interface ExamDetailModalProps {
  examDetailId: string | null;
  examDetailData: any;
  setExamDetailId: (v: string | null) => void;
  setExamDetailData: React.Dispatch<React.SetStateAction<any>>;
  editedMetadata: any;
  setEditedMetadata: React.Dispatch<React.SetStateAction<any>>;
  editedItems: any[];
  setEditedItems: React.Dispatch<React.SetStateAction<any[]>>;
  updateItem: (idx: number, field: string, val: any) => void;
  lessonPlans: LessonPlan[];
  linkedPlanId: string | null;
  wave2Loading: boolean;
  wave2Result: any;
  detailCoverage: any;
  detailMicroSkills: string[];
  currentPage: number;
  setCurrentPage: React.Dispatch<React.SetStateAction<number>>;
  itemsPerPage: number;
  setItemsPerPage: React.Dispatch<React.SetStateAction<number>>;
  totalPages: number;
  pageStart: number;
  pagedItems: any[];
  pdfPreviewOpen: number | null;
  setPdfPreviewOpen: (v: number | null) => void;
  examPreviewUrlRef: React.RefObject<string | null>;
  courseId: string | null;
  obecSelection: any;
  setDocuments: React.Dispatch<React.SetStateAction<any[]>>;
  refreshDocuments: () => Promise<void>;
  setAnswerKeyExamId: (v: string | null) => void;
  setAnswerKeyMap: React.Dispatch<React.SetStateAction<Record<number, string>>>;
  setAnswerKeySaved: (v: boolean) => void;
  setActiveMode: React.Dispatch<React.SetStateAction<"assessment" | "answer_key" | "performance" | "upload_lesson" | "analytics">>;
  insertQuestionAfter: (afterIdx: number) => void;
  duplicateQuestion: (idx: number) => void;
  deleteQuestion: (idx: number) => void;
  // P14-followup: dataset consent moved here from the table row (PDPA —
  // teacher can still opt in / revoke at any time from the detail view).
  consentChecked?: boolean;
  onToggleConsent?: (docId: string, next: boolean) => void;
  // P14-followup: exam-vs-course mismatch banner (one-time dismissible).
  mismatches?: CourseMismatch[];
  mismatchDismissed?: boolean;
  onDismissMismatch?: () => void;
}

export function ExamDetailModal(props: ExamDetailModalProps) {
  const {
    examDetailId,
    examDetailData,
    setExamDetailId,
    setExamDetailData,
    editedMetadata,
    setEditedMetadata,
    editedItems,
    setEditedItems,
    updateItem,
    lessonPlans,
    linkedPlanId,
    wave2Loading,
    wave2Result,
    detailCoverage,
    detailMicroSkills,
    currentPage,
    setCurrentPage,
    itemsPerPage,
    setItemsPerPage,
    totalPages,
    pageStart,
    pagedItems,
    pdfPreviewOpen,
    setPdfPreviewOpen,
    examPreviewUrlRef,
    courseId,
    obecSelection,
    setDocuments,
    refreshDocuments,
    setAnswerKeyExamId,
    setAnswerKeyMap,
    setAnswerKeySaved,
    setActiveMode,
    insertQuestionAfter,
    duplicateQuestion,
    deleteQuestion,
    consentChecked,
    onToggleConsent,
    mismatches,
    mismatchDismissed,
    onDismissMismatch,
  } = props;

  if (!examDetailId) return null;

  return (
    <div
      className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4"
      onClick={() => { setExamDetailId(null); setExamDetailData(null); }}
      role="dialog"
      aria-modal="true"
      aria-labelledby="exam-detail-title"
    >
      <div className="bg-card rounded-2xl shadow-2xl w-full max-w-5xl mx-4 max-h-[90vh] overflow-hidden flex flex-col" onClick={e => e.stopPropagation()}>
        <div className="p-6 pb-0 shrink-0">
          <div className="flex items-center justify-between mb-5">
            <h2 id="exam-detail-title" className="text-base font-bold text-foreground flex items-center gap-2">
              <FileText className="w-5 h-5 text-muted-foreground" aria-hidden />
              ตรวจสอบ/แก้ไขข้อสอบ
            </h2>
            <button onClick={() => { setExamDetailId(null); setExamDetailData(null); }} className="text-muted-foreground hover:text-foreground" aria-label="ปิดหน้าต่าง"><X className="w-5 h-5" /></button>
          </div>
        </div>

        <div className="flex-1 overflow-y-auto px-6 pb-4">
          {examDetailData ? (
            <>
              {/* P14-followup: warn when persisted exam metadata disagrees
                  with the bound course card. Course-first metadata hides
                  the disagreement, so this banner is the only signal that
                  the teacher may have uploaded the wrong file. One-time
                  dismissal (session-only). */}
              {mismatches && mismatches.length > 0 && !mismatchDismissed && (
                <CourseMismatchBanner
                  mismatches={mismatches}
                  onDismiss={() => onDismissMismatch?.()}
                />
              )}
              {/* Editable metadata fields */}
              <div className="bg-violet-50 dark:bg-violet-950/40 border border-violet-200 dark:border-violet-800 rounded-xl p-4 mb-5">
                <div className="flex items-start justify-between gap-3 mb-3 flex-wrap">
                  <h3 className="text-xs font-bold text-violet-700 dark:text-violet-300">ข้อมูลชุดข้อสอบ (แก้ไขได้)</h3>
                  {/* P14-followup: dataset consent moved here from the table row.
                      PDPA — teacher can opt in / revoke at any time. */}
                  {onToggleConsent && examDetailId && (
                    <div className="bg-blue-50 dark:bg-blue-950/30 border border-blue-200 dark:border-blue-900/50 rounded-lg px-2.5 py-1.5">
                      <DatasetConsentToggle
                        checked={!!consentChecked}
                        onChange={(next) => onToggleConsent(examDetailId, next)}
                        compact
                      />
                    </div>
                  )}
                </div>
                {(() => {
                  const missing = REQUIRED_EXAM_FIELDS.filter(f => isEmptyValue((editedMetadata as any)[f.key]));
                  if (missing.length === 0) return null;
                  return (
                    <div className="text-xs text-amber-700 dark:text-amber-300 bg-amber-100 dark:bg-amber-950/40 border border-amber-300 dark:border-amber-700 rounded-lg px-3 py-2 mb-3">
                      ⚠️ ยังขาดข้อมูลที่จำเป็น: {missing.map(f => f.label).join(", ")} — สามารถบันทึกเป็นร่างได้
                    </div>
                  );
                })()}
                <div className="grid grid-cols-3 gap-3">
                  <div>
                    <label className="block text-xs text-muted-foreground mb-1">สาระ {isEmptyValue(editedMetadata.subject_area) && <span className="text-amber-600 font-bold">*</span>}</label>
                    <input
                      type="text"
                      value={editedMetadata.subject_area}
                      onChange={(e) => setEditedMetadata((prev: any) => ({ ...prev, subject_area: e.target.value }))}
                      className={`w-full border bg-background text-foreground rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400 ${isEmptyValue(editedMetadata.subject_area) ? "border-amber-400 dark:border-amber-600" : "border-input"}`}
                    />
                  </div>
                  <div>
                    <label className="block text-xs text-muted-foreground mb-1">ระดับชั้น {isEmptyValue(editedMetadata.grade_label) && <span className="text-amber-600 font-bold">*</span>}</label>
                    <input
                      type="text"
                      value={editedMetadata.grade_label}
                      onChange={(e) => setEditedMetadata((prev: any) => ({ ...prev, grade_label: e.target.value }))}
                      className={`w-full border bg-background text-foreground rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400 ${isEmptyValue(editedMetadata.grade_label) ? "border-amber-400 dark:border-amber-600" : "border-input"}`}
                    />
                  </div>
                  <div>
                    <label className="block text-xs text-muted-foreground mb-1">จำนวนข้อ {isEmptyValue(editedMetadata.total_items) && <span className="text-amber-600 font-bold">*</span>}</label>
                    <input
                      type="number"
                      value={editedMetadata.total_items || ""}
                      onChange={(e) => setEditedMetadata((prev: any) => ({ ...prev, total_items: parseFloat(e.target.value) || 0 }))}
                      className={`w-full border bg-background text-foreground rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400 ${isEmptyValue(editedMetadata.total_items) ? "border-amber-400 dark:border-amber-600" : "border-input"}`}
                    />
                  </div>
                  <div>
                    <label className="block text-xs text-muted-foreground mb-1">คะแนนเต็ม</label>
                    <input
                      type="number"
                      step="0.5"
                      value={editedMetadata.total_score ?? ""}
                      onChange={(e) => setEditedMetadata((prev: any) => ({ ...prev, total_score: e.target.value === "" ? null : parseFloat(e.target.value) }))}
                      className="w-full border border-input bg-background text-foreground rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400"
                      placeholder="ไม่ระบุ"
                    />
                  </div>
                  <div className="col-span-3">
                    <label className="block text-xs text-muted-foreground mb-1">ชื่อข้อสอบ {isEmptyValue(editedMetadata.exam_title) && <span className="text-amber-600 font-bold">*</span>}</label>
                    <input
                      type="text"
                      value={editedMetadata.exam_title}
                      onChange={(e) => setEditedMetadata((prev: any) => ({ ...prev, exam_title: e.target.value }))}
                      className={`w-full border bg-background text-foreground rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400 ${isEmptyValue(editedMetadata.exam_title) ? "border-amber-400 dark:border-amber-600" : "border-input"}`}
                    />
                  </div>
                  <div>
                    <label className="block text-xs text-muted-foreground mb-1">ปีการศึกษา {isEmptyValue(editedMetadata.academic_year) && <span className="text-amber-600 font-bold">*</span>}</label>
                    <input
                      type="text"
                      value={editedMetadata.academic_year}
                      onChange={(e) => setEditedMetadata((prev: any) => ({ ...prev, academic_year: e.target.value }))}
                      className={`w-full border bg-background text-foreground rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400 ${isEmptyValue(editedMetadata.academic_year) ? "border-amber-400 dark:border-amber-600" : "border-input"}`}
                    />
                  </div>
                  <div>
                    <label className="block text-xs text-muted-foreground mb-1">ภาคเรียน {isEmptyValue(editedMetadata.semester) && <span className="text-amber-600 font-bold">*</span>}</label>
                    <input
                      type="text"
                      value={editedMetadata.semester}
                      onChange={(e) => setEditedMetadata((prev: any) => ({ ...prev, semester: e.target.value }))}
                      className={`w-full border bg-background text-foreground rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400 ${isEmptyValue(editedMetadata.semester) ? "border-amber-400 dark:border-amber-600" : "border-input"}`}
                    />
                  </div>
                  <div className="col-span-3">
                    <label className="block text-xs text-muted-foreground mb-1">ผูกกับแผนการสอน {isEmptyValue(editedMetadata.linkedPlanId) && <span className="text-amber-600 font-bold">*</span>}</label>
                    <select
                      value={editedMetadata.linkedPlanId || ""}
                      onChange={(e) => {
                        const planId = e.target.value || null;
                        setEditedMetadata((prev: any) => ({ ...prev, linkedPlanId: planId || undefined }));
                        console.log("[DEBUG] Selected lesson plan:", planId);
                      }}
                      className={`w-full border bg-background text-foreground rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400 ${isEmptyValue(editedMetadata.linkedPlanId) ? "border-amber-400 dark:border-amber-600" : "border-input"}`}
                    >
                      <option value="">-- เลือกแผนการสอน --</option>
                      {lessonPlans.map((lp) => (
                        <option key={lp.id} value={lp.id}>
                          {lp.title} ({lp.status})
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="col-span-3">
                    <label className="block text-xs text-muted-foreground mb-1">ประเภทการสอบ {isEmptyValue(editedMetadata.exam_type) && <span className="text-amber-600 font-bold">*</span>}</label>
                    <select
                      value={editedMetadata.exam_type || ""}
                      onChange={(e) => setEditedMetadata((prev: any) => ({ ...prev, exam_type: e.target.value }))}
                      className={`w-full border bg-background text-foreground rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400 ${isEmptyValue(editedMetadata.exam_type) ? "border-amber-400 dark:border-amber-600" : "border-input"}`}
                    >
                      <option value="">-- เลือกประเภท --</option>
                      {EXAM_TYPES.map(t => <option key={t} value={t}>{t}</option>)}
                    </select>
                  </div>
                </div>
              </div>

              {/* OBEC Coverage Analysis */}
              {detailCoverage && (
                <div className="bg-blue-50 dark:bg-blue-950/40 border border-blue-200 dark:border-blue-800 rounded-xl p-4 mb-5">
                  <h3 className="text-xs font-bold text-blue-700 dark:text-blue-300 mb-3">📊 ความครอบคลุมตัวชี้วัด OBEC</h3>
                  <div className="flex gap-4 mb-3 text-xs">
                    <span className="text-emerald-600 font-semibold">✅ ครอบคลุม: {detailCoverage.covered}</span>
                    <span className="text-amber-600 font-semibold">⚠️ บางส่วน: {detailCoverage.partial}</span>
                    <span className="text-red-600 font-semibold">❌ ไม่พบ: {detailCoverage.missing}</span>
                    <span className="text-muted-foreground">รวมตัวชี้วัด: {detailCoverage.total}</span>
                  </div>
                  <div className="space-y-1.5 max-h-48 overflow-y-auto">
                    {detailCoverage.indicators.map((ind: any, idx: number) => (
                      <div key={idx} className="flex items-start gap-2 text-xs">
                        <span className={`shrink-0 px-1.5 py-0.5 rounded font-medium ${
                          ind.status === "covered" ? "bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300" :
                          ind.status === "partial" ? "bg-amber-100 dark:bg-amber-950 text-amber-700 dark:text-amber-300" :
                          "bg-red-100 dark:bg-red-950 text-red-700 dark:text-red-300"
                        }`}>
                          {ind.status === "covered" ? "✅" : ind.status === "partial" ? "⚠️" : "❌"}
                        </span>
                        <div className="flex-1">
                          <span className="font-medium text-foreground">{ind.indicator_number}</span>
                          <span className="text-muted-foreground"> ({ind.standard_code})</span>
                          <span className="text-muted-foreground"> — {ind.indicator_description}</span>
                          {ind.matched_question && (
                            <span className="text-blue-600 ml-1">→ {ind.matched_question}</span>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                  {detailCoverage.ai_suggestion && (
                    <div className="mt-3 text-xs text-blue-700 dark:text-blue-300 bg-blue-100 dark:bg-blue-950 rounded-lg px-3 py-2">
                      💡 {detailCoverage.ai_suggestion}
                    </div>
                  )}
                </div>
              )}

              {/* Exam questions (if available) */}
              {editedItems.length > 0 ? (
                <div className="space-y-4 mb-5">
                  <h3 className="text-xs font-bold text-muted-foreground uppercase tracking-wider">📝 รายโจทย์ข้อสอบ (แก้ไขได้)</h3>

                  {/* Items Per Page Selector — Always visible when there are items */}
                  <div className="flex items-center justify-between py-2 px-1 bg-muted/30 rounded-lg">
                    <div className="flex items-center gap-1.5">
                      <span className="text-xs text-muted-foreground">ข้อต่อหน้า:</span>
                      {[5, 10, 20].map(n => (
                        <button key={n}
                          onClick={() => {
                            setItemsPerPage(n);
                            setCurrentPage(1);
                            try {
                              localStorage.setItem('kru_itemsPerPage', n.toString());
                            } catch {}
                          }}
                          className={`px-2 py-1 rounded text-xs font-medium transition-all ${itemsPerPage === n ? "bg-blue-600 text-white" : "bg-muted hover:bg-accent text-muted-foreground"}`}
                        >{n}</button>
                      ))}
                      <span className="text-xs text-muted-foreground ml-2">รวม {editedItems.length} ข้อ · หน้า {currentPage}/{totalPages}</span>
                    </div>
                    {/* Page Navigation — Only visible when totalPages > 1 */}
                    {totalPages > 1 && (
                      <div className="flex items-center gap-1">
                        <button disabled={currentPage === 1}
                          onClick={() => setCurrentPage(p => Math.max(1, p - 1))}
                          className="px-2.5 py-1.5 rounded-lg text-xs font-medium bg-muted hover:bg-accent disabled:opacity-40 disabled:cursor-not-allowed transition-all"
                        >◀</button>
                        {Array.from({ length: totalPages }, (_, i) => i + 1).map(p => (
                          <button key={p} onClick={() => setCurrentPage(p)}
                            className={`w-8 h-8 rounded-lg text-xs font-bold transition-all ${currentPage === p ? "bg-blue-600 text-white shadow" : "bg-muted hover:bg-accent text-muted-foreground"}`}
                          >{p}</button>
                        ))}
                        <button disabled={currentPage === totalPages}
                          onClick={() => setCurrentPage(p => Math.min(totalPages, p + 1))}
                          className="px-2.5 py-1.5 rounded-lg text-xs font-medium bg-muted hover:bg-accent disabled:opacity-40 disabled:cursor-not-allowed transition-all"
                        >▶</button>
                      </div>
                    )}
                  </div>

                  {pagedItems.map((item: any, pageIdx: number) => {
                    const idx = pageStart + pageIdx;
                    return (
                      <ExamQuestionCard
                        key={idx}
                        item={item}
                        idx={idx}
                        documentId={examDetailId || undefined}
                        updateItem={updateItem}
                        setEditedItems={setEditedItems}
                        duplicateQuestion={duplicateQuestion}
                        deleteQuestion={deleteQuestion}
                        insertQuestionAfter={insertQuestionAfter}
                        detailMicroSkills={detailMicroSkills}
                        detailCoverage={detailCoverage}
                      />
                    );
                  })}

                  {/* Append Question Button — at bottom of list */}
                  <div className="flex justify-center py-2">
                    <button
                      onClick={() => insertQuestionAfter(editedItems.length - 1)}
                      className="w-full max-w-md py-2 border border-dashed border-muted-foreground/30 hover:border-emerald-400 dark:hover:border-emerald-500 text-muted-foreground hover:text-emerald-600 dark:hover:text-emerald-400 rounded-xl text-sm font-medium transition-all hover:bg-emerald-50/50 dark:hover:bg-emerald-950/30 flex items-center justify-center gap-2 opacity-70 hover:opacity-100"
                    >
                      <span>➕</span>
                      เพิ่มข้อสอบต่อท้ายสุด
                    </button>
                  </div>

                  {/* Pagination Controls — Bottom */}
                  {totalPages > 1 && (
                    <div className="flex items-center justify-between py-2 px-1 bg-muted/30 rounded-lg">
                      <span className="text-xs text-muted-foreground">รวม {editedItems.length} ข้อ · หน้า {currentPage}/{totalPages}</span>
                      <div className="flex items-center gap-1">
                        <button disabled={currentPage === 1}
                          onClick={() => setCurrentPage(p => Math.max(1, p - 1))}
                          className="px-2.5 py-1.5 rounded-lg text-xs font-medium bg-muted hover:bg-accent disabled:opacity-40 disabled:cursor-not-allowed transition-all"
                        >◀ ย้อนกลับ</button>
                        {Array.from({ length: totalPages }, (_, i) => i + 1).map(p => (
                          <button key={p} onClick={() => setCurrentPage(p)}
                            className={`w-8 h-8 rounded-lg text-xs font-bold transition-all ${currentPage === p ? "bg-blue-600 text-white shadow" : "bg-muted hover:bg-accent text-muted-foreground"}`}
                          >{p}</button>
                        ))}
                        <button disabled={currentPage === totalPages}
                          onClick={() => setCurrentPage(p => Math.min(totalPages, p + 1))}
                          className="px-2.5 py-1.5 rounded-lg text-xs font-medium bg-muted hover:bg-accent disabled:opacity-40 disabled:cursor-not-allowed transition-all"
                        >ถัดไป ▶</button>
                      </div>
                    </div>
                  )}
                </div>
              ) : wave2Loading ? (
                <div className="text-center py-8 text-violet-600 dark:text-violet-400 text-sm bg-violet-50 dark:bg-violet-950/40 rounded-xl border border-violet-100 dark:border-violet-900 mb-5 flex items-center justify-center gap-2">
                  <span className="inline-block w-4 h-4 border-2 border-violet-500 border-t-transparent rounded-full animate-spin" />
                  กำลังวิเคราะห์รายข้อสอบ...
                </div>
              ) : (
                <div className="text-center py-8 text-muted-foreground text-sm bg-muted/30 rounded-xl border border-border mb-5">
                  📋 ยังไม่มีข้อมูลรายข้อสอบ — ผูกแผนการสอนเพื่อเริ่มวิเคราะห์
                </div>
              )}

              {/* PDF Preview Popover */}
              {pdfPreviewOpen !== null && examPreviewUrlRef.current && (
                <div className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center p-4" onClick={() => setPdfPreviewOpen(null)}>
                  <div className="bg-card rounded-2xl shadow-2xl w-full max-w-2xl mx-4 max-h-[85vh] overflow-hidden" onClick={e => e.stopPropagation()}>
                    <div className="p-4 border-b flex items-center justify-between">
                      <h3 className="text-sm font-bold text-foreground">🖼️ ภาพต้นฉบับ PDF</h3>
                      <button onClick={() => setPdfPreviewOpen(null)} className="text-muted-foreground hover:text-foreground"><X className="w-5 h-5" /></button>
                    </div>
                    <div className="p-4">
                      <embed src={examPreviewUrlRef.current} type="application/pdf" width="100%" height="600px" className="border rounded-lg" />
                    </div>
                  </div>
                </div>
              )}
            </>
          ) : (
            <div className="text-center py-12 text-muted-foreground text-sm">
              ไม่พบข้อมูลสแกนสำหรับข้อสอบนี้
            </div>
          )}
        </div>

        {/* Sticky Footer — Action Buttons */}
        {examDetailData && (
          <div className="bg-card/95 backdrop-blur border-t border-border p-4 shadow-lg shrink-0">
            {/* P13: missing required fields summary */}
            {(() => {
              const missing = REQUIRED_EXAM_FIELDS.filter(f => isEmptyValue((editedMetadata as any)[f.key]));
              if (missing.length === 0) return null;
              return (
                <div className="text-xs text-amber-700 dark:text-amber-300 bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 rounded-lg px-3 py-2 mb-3">
                  ⚠️ ยังขาดข้อมูลที่จำเป็น: {missing.map(f => f.label).join(", ")} — บันทึกเป็นร่างได้ แต่ต้องกรอกครบเพื่อยืนยัน
                </div>
              );
            })()}

              {/* Action buttons */}
              <div className="flex gap-3 flex-wrap">
                <button
                  onClick={() => { setExamDetailId(null); setExamDetailData(null); }}
                  className="flex-1 bg-muted hover:bg-accent text-muted-foreground font-semibold text-sm py-2.5 rounded-xl transition-all hover:scale-[1.02] active:scale-[0.98]"
                >
                  ปิด
                </button>
                <button
                  onClick={() => {
                    setAnswerKeyExamId(examDetailId);
                    setAnswerKeyMap({});
                    setAnswerKeySaved(false);
                    setExamDetailId(null);
                    setExamDetailData(null);
                    setActiveMode("answer_key");
                  }}
                  className="flex-1 bg-amber-500 hover:bg-amber-600 text-white font-semibold text-sm py-2.5 rounded-xl transition-all hover:scale-[1.02] active:scale-[0.98] shadow-md"
                >
                  🔑 ไปบันทึกเฉลย
                </button>
                {/* P13: Save as draft — allows incomplete metadata */}
                <button
                  onClick={async () => {
                    const planId = examDetailData?.linkedPlanId || linkedPlanId || editedMetadata.linkedPlanId;
                    if (!planId) {
                      alert("กรุณาเลือกแผนการสอนก่อนบันทึกเป็นร่าง");
                      return;
                    }
                    try {
                      if (editedItems.length > 0) {
                        await kruApi.bulkCreateAssessmentItems({
                          lesson_plan_id: planId,
                          academic_context_id: courseId || undefined,
                          // P16-audit (W2.7): send classroom_id too so the
                          // backend can match when courseId is a classroom.id.
                          classroom_id: courseId || undefined,
                          document_id: examDetailId || undefined,
                          source_type: "exam",
                          items: editedItems.map((it: any, idx: number) => ({
                            id: it.id || undefined,
                            extraction_batch_id: it.extraction_batch_id || undefined,
                            title: it.title || `Question ${idx + 1}`,
                            question_text: it.question_text || it.question || "",
                            question_type: it.question_type || it.type || "multiple_choice",
                            options: it.options || it.choices || [],
                            correct_answer: it.correct_answer || it.answer || "",
                            assessment_type: it.assessment_type || "summative",
                            max_points: it.max_points || it.max_score || it.points || 1.0,
                            difficulty_level: it.difficulty_level || "medium",
                            bloom_level: it.bloom_level || it.cognitive_demand || "understand",
                            cognitive_demand: it.cognitive_demand || it.bloom_level || "understand",
                            assessed_skills: it.assessed_skills || it.language_skills || [],
                            curriculum_standards: it.suggested_indicators || it.curriculum_standards || it.obec_indicators || obecSelection.indicatorIds || [],
                            position_in_lesson: idx + 1,
                          })),
                        });
                      }
                      const customExamName = editedMetadata.exam_title || examDetailData?.examName || examDetailData?.exam_title || examDetailData?.exam_name || "";
                      if (examDetailId) {
                        try {
                          await kruApi.updateDocument(examDetailId, {
                            processing_status: "completed",
                            metadata: {
                              exam_name: customExamName,
                              exam_type: editedMetadata.exam_type || "อื่นๆ",
                              total_items: editedItems.length,
                              linked_plan_id: planId,
                              subject_area: editedMetadata.subject_area || "",
                              grade_label: editedMetadata.grade_label || "",
                              exam_title: customExamName,
                              academic_year: editedMetadata.academic_year || "",
                              semester: editedMetadata.semester || "",
                              obec_coverage: wave2Result?.obec_coverage || examDetailData?.wave2Result?.obec_coverage || null,
                            }
                          });
                          setDocuments(prev => prev.map(d =>
                            d.id === examDetailId
                              ? { ...d, examName: customExamName, examType: editedMetadata.exam_type || "", totalItems: editedItems.length, status: "completed" }
                              : d
                          ));
                        } catch (err) {
                          console.warn("Failed to update document metadata (draft):", err);
                        }
                      }
                      await refreshDocuments();
                      setExamDetailId(null);
                      setExamDetailData(null);
                    } catch (err: any) {
                      console.error("Failed to save draft:", err);
                      alert(err?.response?.data?.detail || "บันทึกร่างไม่สำเร็จ");
                    }
                  }}
                  className="flex-1 bg-violet-500 hover:bg-violet-600 text-white font-semibold text-sm py-2.5 rounded-xl transition-all hover:scale-[1.02] active:scale-[0.98] shadow-md"
                >
                  💾 บันทึกเป็นร่าง
                </button>
                {/* P13: Finalize — requires all required fields + plan + items */}
                <button
                  disabled={(() => {
                    const planId = examDetailData?.linkedPlanId || linkedPlanId || editedMetadata.linkedPlanId;
                    if (!planId) return true;
                    if (editedItems.length === 0) return true;
                    return REQUIRED_EXAM_FIELDS.some(f => isEmptyValue((editedMetadata as any)[f.key]));
                  })()}
                  onClick={async () => {
                    const planId = examDetailData?.linkedPlanId || linkedPlanId || editedMetadata.linkedPlanId;
                    if (!planId) return;
                    if (editedItems.length === 0) {
                      alert("ยังไม่มีข้อสอบ — กรุณารอการสกัดหรือเพิ่มข้อสอบก่อนยืนยัน");
                      return;
                    }
                    const missing = REQUIRED_EXAM_FIELDS.filter(f => isEmptyValue((editedMetadata as any)[f.key]));
                    if (missing.length > 0) {
                      alert(`กรุณากรอกข้อมูลให้ครบ: ${missing.map(f => f.label).join(", ")}`);
                      return;
                    }

                    try {
                      console.log("[DEBUG] Finalizing assessment items with OBEC indicators:", obecSelection.indicatorIds);
                      const response = await kruApi.bulkCreateAssessmentItems({
                        lesson_plan_id: planId,
                        academic_context_id: courseId || undefined,
                        // P16-audit (W2.7): send classroom_id too.
                        classroom_id: courseId || undefined,
                        document_id: examDetailId || undefined,
                        source_type: "exam",
                        items: editedItems.map((it: any, idx: number) => {
                          const itemData = {
                            id: it.id || undefined,
                            extraction_batch_id: it.extraction_batch_id || undefined,
                            title: it.title || `Question ${idx + 1}`,
                            question_text: it.question_text || it.question || "",
                            question_type: it.question_type || it.type || "multiple_choice",
                            options: it.options || it.choices || [],
                            correct_answer: it.correct_answer || it.answer || "",
                            assessment_type: it.assessment_type || "summative",
                            max_points: it.max_points || it.max_score || it.points || 1.0,
                            difficulty_level: it.difficulty_level || "medium",
                            bloom_level: it.bloom_level || it.cognitive_demand || "understand",
                            cognitive_demand: it.cognitive_demand || it.bloom_level || "understand",
                            assessed_skills: it.assessed_skills || it.language_skills || [],
                            curriculum_standards: it.suggested_indicators || it.curriculum_standards || it.obec_indicators || obecSelection.indicatorIds || [],
                            position_in_lesson: idx + 1,
                          };
                          console.log(`[DEBUG] Item ${idx} curriculum_standards:`, itemData.curriculum_standards);
                          return itemData;
                        }),
                      });

                      const savedCount = response?.data?.saved || 0;
                      const totalCount = response?.data?.total || editedItems.length;
                      const errors = response?.data?.errors || [];

                      if (savedCount < totalCount) {
                        console.error(`[ERROR] Only ${savedCount}/${totalCount} items saved. Errors:`, errors);
                        alert(`บันทึกข้อสอบไม่สำเร็จบางส่วน: ${savedCount}/${totalCount} ข้อ\n\nรายละเอียด:\n${errors.map((e: any) => `ข้อที่ ${e.index + 1}: ${e.message}`).join('\n')}`);
                        return;
                      }

                      console.log(`[DEBUG] Successfully saved ${savedCount}/${totalCount} assessment items`);

                      const customExamName = editedMetadata.exam_title || examDetailData?.examName || examDetailData?.exam_title || examDetailData?.exam_name || "";
                      if (examDetailId) {
                        try {
                          await kruApi.updateDocument(examDetailId, {
                            processing_status: "completed",
                            metadata: {
                              exam_name: customExamName,
                              exam_type: editedMetadata.exam_type || "อื่นๆ",
                              total_items: editedItems.length,
                              linked_plan_id: planId,
                              subject_area: editedMetadata.subject_area || "",
                              grade_label: editedMetadata.grade_label || "",
                              exam_title: customExamName,
                              academic_year: editedMetadata.academic_year || "",
                              semester: editedMetadata.semester || "",
                              obec_coverage: wave2Result?.obec_coverage || examDetailData?.wave2Result?.obec_coverage || null,
                            }
                          });
                          setDocuments(prev => prev.map(d =>
                            d.id === examDetailId
                              ? { ...d, examName: customExamName, examType: editedMetadata.exam_type || "", totalItems: editedItems.length, status: "verified" }
                              : d
                          ));
                        } catch (err) {
                          console.warn("Failed to update document metadata (finalize):", err);
                        }
                      }

                      if (examDetailId) {
                        localStorage.removeItem(`examScan_${examDetailId}`);
                      }

                      await refreshDocuments();
                      setExamDetailId(null);
                      setExamDetailData(null);
                    } catch (err: any) {
                      console.error("Failed to finalize assessment items:", err);
                      alert(err?.response?.data?.detail || "บันทึกข้อสอบไม่สำเร็จ");
                    }
                  }}
                  className={`flex-1 font-semibold text-sm py-2.5 rounded-xl transition-all ${
                    (() => {
                      const planId = examDetailData?.linkedPlanId || linkedPlanId || editedMetadata.linkedPlanId;
                      const hasItems = editedItems.length > 0;
                      const allFilled = !REQUIRED_EXAM_FIELDS.some(f => isEmptyValue((editedMetadata as any)[f.key]));
                      return (planId && hasItems && allFilled)
                        ? "bg-blue-600 hover:bg-blue-700 text-white hover:scale-[1.02] active:scale-[0.98] shadow-md"
                        : "bg-muted text-muted-foreground cursor-not-allowed";
                    })()
                  }`}
                >
                  ✅ ยืนยันชุดข้อสอบ (ครบถ้วน)
                </button>
              </div>
          </div>
        )}
      </div>
    </div>
  );
}
