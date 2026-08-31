"use client";

import React from "react";
import { Upload, FileText, Loader2, X, Key, BarChart2, Eye, Trash2, ListChecks, FileSpreadsheet } from "lucide-react";
import { kruApi } from "@/lib/kru-api";
import { getExamTitle } from "@/lib/constants/exam-types";
import { SUBJECT_TH } from "@/lib/constants/kru-education";
import DatasetConsentToggle from "@/components/kru/dataset/DatasetConsentToggle";
import { CourseMismatchBanner, type CourseMismatch } from "@/components/kru/CourseMismatchBanner";

interface LessonPlan {
  id: string;
  title: string;
  objectives: string;
  status: "pending" | "processing" | "completed" | "extracted" | "verified";
}

interface UploadedFile {
  id: string;
  filename: string;
  examName?: string;
  totalItems?: number;
  totalScore?: number | null;
  linkedPlanId?: string;
  uploadTime: string;
  status: "uploaded" | "pending_extract" | "extracted" | "verified" | "completed" | "failed";
  examType?: string;
  exam_title?: string;
  subject_area?: string;
  grade_label?: string;
  academic_year?: string;
  semester?: string;
  obec_coverage?: any;
  [key: string]: any;
}

export interface TabAssessmentProps {
  examFile: File | null;
  examUploading: boolean;
  examUploadError: string | null;
  examUploadSuccess: string | null;
  examScanning: boolean;
  examScanResult: any | null;
  examScanError: string | null;
  dragOverExam: boolean;
  handleExamDragOver: (e: React.DragEvent) => void;
  handleExamDragLeave: (e: React.DragEvent) => void;
  handleExamDrop: (e: React.DragEvent) => void;
  handleExamFileSelect: (e: React.ChangeEvent<HTMLInputElement>) => void;
  handleExamUpload: () => void;
  examFileInputRef: React.RefObject<HTMLInputElement>;
  wave2Loading: boolean;
  wave2Result: { exam_items: any[]; obec_coverage: any; saved_to_db?: number; total_items_extracted?: number } | null;
  wave2Error: string | null;
  linkedPlanId: string | null;
  setLinkedPlanId: (v: string | null) => void;
  lessonPlans: LessonPlan[];
  examDocs: any[];
  setDocuments: React.Dispatch<React.SetStateAction<any[]>>;
  getStatusBadge: (status: any) => React.ReactNode;
  setShowPlanSelectorModal: (v: boolean) => void;
  setModalSelectedPlan: (v: string | null) => void;
  setExamDetailId: (v: string | null) => void;
  setExamDetailData: React.Dispatch<React.SetStateAction<any>>;
  setWave2Result: React.Dispatch<React.SetStateAction<any>>;
  setAnswerKeyExamId: (v: string | null) => void;
  setAnswerKeyMap: React.Dispatch<React.SetStateAction<Record<number, string>>>;
  setAnswerKeySaved: (v: boolean) => void;
  setActiveMode: (v: "assessment" | "answer_key" | "performance" | "upload_lesson" | "analytics") => void;
  setPrefilledAssessmentId: (v: string | null) => void;
  setSelectedExamCheckboxes: React.Dispatch<React.SetStateAction<string[]>>;
  setPreviewQuestions: React.Dispatch<React.SetStateAction<any[]>>;
  setEditedMetadata: React.Dispatch<React.SetStateAction<any>>;
  setIsPreviewOpen: (v: boolean) => void;
  // P13-followup: document id for the previewed exam (image URL building)
  setPreviewDocumentId?: (v: string | null) => void;
  // P9: dataset consent
  onToggleConsent?: (docId: string, next: boolean) => void;
  examDatasetConsent?: boolean;
  setExamDatasetConsent?: (v: boolean) => void;
  // Course context — used as a fallback when exam metadata is missing
  // (same pattern as LpHitlPopup's "บริบทห้องเรียน (อ้างอิง)" block).
  courseSubject?: string;
  courseGrade?: string;
  courseYear?: string;
  courseSemester?: string;
  // P14-followup: scan-vs-course mismatch banner (one-time dismissible).
  scanMismatches?: CourseMismatch[];
  scanMismatchDismissed?: boolean;
  onDismissScanMismatch?: () => void;
  // P14-followup: per-exam template download (button in the exam card).
  // Opens a classroom picker modal in the parent so the backend can
  // resolve the exam batch via document_id and emit per-question columns.
  onDownloadExamTemplate?: (docId: string, docName: string) => void;
}

export function TabAssessment(props: TabAssessmentProps) {
  const {
    examFile,
    examUploading,
    examUploadError,
    examUploadSuccess,
    examScanning,
    examScanResult,
    examScanError,
    dragOverExam,
    handleExamDragOver,
    handleExamDragLeave,
    handleExamDrop,
    handleExamFileSelect,
    handleExamUpload,
    examFileInputRef,
    wave2Loading,
    wave2Result,
    wave2Error,
    linkedPlanId,
    setLinkedPlanId,
    lessonPlans,
    examDocs,
    setDocuments,
    getStatusBadge,
    setShowPlanSelectorModal,
    setModalSelectedPlan,
    setExamDetailId,
    setExamDetailData,
    setWave2Result,
    setAnswerKeyExamId,
    setAnswerKeyMap,
    setAnswerKeySaved,
    setActiveMode,
    setPrefilledAssessmentId,
    setSelectedExamCheckboxes,
    setPreviewQuestions,
    setEditedMetadata,
    setIsPreviewOpen,
    setPreviewDocumentId,
    onToggleConsent,
    examDatasetConsent = false,
    setExamDatasetConsent,
    courseSubject,
    courseGrade,
    courseYear,
    courseSemester,
    scanMismatches,
    scanMismatchDismissed,
    onDismissScanMismatch,
    onDownloadExamTemplate,
  } = props;

  return (
    <div className="grid lg:grid-cols-12 gap-5">
      {/* ── Left Column (lg:col-span-5): Dropzone + Form + Smart Linking ── */}
      <div className="lg:col-span-5 bg-card border border-border rounded-2xl p-5 shadow-sm">
        <p className="text-xs font-bold text-muted-foreground uppercase tracking-wider mb-4">📝 อัพโหลดข้อสอบ</p>
        <input
          type="file"
          ref={examFileInputRef}
          onChange={handleExamFileSelect}
          accept=".pdf,.docx"
          className="hidden"
        />
        {/* Dropzone with drag-and-drop */}
        <div
          onClick={() => examFileInputRef.current?.click()}
          onDragOver={handleExamDragOver}
          onDragLeave={handleExamDragLeave}
          onDrop={handleExamDrop}
          className={`border-2 border-dashed rounded-2xl p-8 text-center cursor-pointer transition-all duration-300 group hover:shadow-lg mb-4 ${
            dragOverExam
              ? "border-blue-500 bg-blue-50 dark:bg-blue-950/40 scale-[1.02]"
              : "border-border hover:border-blue-400 dark:hover:border-blue-600 hover:bg-blue-50/30 dark:hover:bg-blue-950/20"
          }`}
        >
          {examUploading ? (
            <div className="flex items-center justify-center gap-2 text-blue-600">
              <Loader2 className="w-5 h-5 animate-spin" />
              <span className="font-medium text-sm">กำลังอัปโหลด...</span>
            </div>
          ) : examScanning ? (
            <div className="flex items-center justify-center gap-2 text-violet-600">
              <Loader2 className="w-5 h-5 animate-spin" />
              <span className="font-medium text-sm">กำลังสกัดข้อมูลเบื้องต้น...</span>
            </div>
          ) : examFile ? (
            <div className="flex items-center justify-center gap-2 text-blue-600">
              <FileText className="w-5 h-5" />
              <span className="text-sm font-medium truncate max-w-[200px]">{examFile.name}</span>
            </div>
          ) : (
            <>
              <div className="w-14 h-14 bg-blue-50 dark:bg-blue-950/40 group-hover:bg-blue-100 dark:group-hover:bg-blue-900/40 rounded-2xl flex items-center justify-center mx-auto mb-3 transition-all group-hover:scale-110">
                <Upload className="w-6 h-6 text-blue-400" />
              </div>
              <p className="font-semibold text-gray-700 dark:text-foreground text-sm">ลากวางหรือคลิกอัพโหลด</p>
              <p className="text-xs text-gray-400 dark:text-muted-foreground mt-1">.pdf, .docx — สูงสุด 50 MB</p>
              {linkedPlanId && (
                <p className="text-xs text-blue-500 mt-2 font-medium">📌 ผูกกับแผนการสอนหลักแล้ว</p>
              )}
            </>
          )}
        </div>

        {/* Wave 1 scan status (non-editable — metadata edited later in exam card) */}
        {examScanning && (
          <div className="flex items-center gap-2 text-blue-600 dark:text-blue-400 bg-blue-50 dark:bg-blue-950/40 border border-blue-200 dark:border-blue-800 rounded-lg px-3 py-2.5 mb-3">
            <Loader2 className="w-4 h-4 animate-spin" />
            <span className="text-sm font-medium">กำลังสกัดข้อมูลเบื้องต้น...</span>
          </div>
        )}
        {examScanError && !examScanning && (
          <div className="text-xs text-amber-700 dark:text-amber-300 bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 rounded-lg px-3 py-2 mb-3">
            ⚠️ สกัดข้อมูลเบื้องต้นไม่สำเร็จ: {examScanError} — สามารถอัปโหลดได้ แล้วแก้ไข metadata ในการ์ดข้อสอบ
          </div>
        )}
        {examScanResult && !examScanning && examScanResult.is_exam_file === false && (
          <div className="bg-amber-50 dark:bg-amber-950/40 border border-amber-300 dark:border-amber-700 rounded-lg px-3 py-2 text-xs text-amber-800 dark:text-amber-300 flex items-start gap-2 mb-2">
            <span className="shrink-0">⚠️</span>
            <span>ระบบตรวจพบว่าไฟล์นี้อาจ<strong>ไม่ใช่ข้อสอบ</strong> — กรุณาตรวจสอบก่อนอัปโหลด</span>
          </div>
        )}
        {examScanResult && !examScanning && (
          <div className="text-xs text-violet-700 dark:text-violet-300 bg-violet-50 dark:bg-violet-950/40 border border-violet-200 dark:border-violet-800 rounded-lg px-3 py-2 mb-3 flex items-center gap-2">
            <span>✅ สกัดข้อมูลเบื้องต้นแล้ว — กดอัปโหลด แล้วแก้ไข metadata ได้ในการ์ดข้อสอบ</span>
          </div>
        )}
        {/* P14-followup: warn when extracted fields disagree with the course
            card. Course-first metadata hides the disagreement, so this banner
            is the only signal that the teacher may have uploaded the wrong
            file. One-time dismissal (session-only). */}
        {examScanResult && !examScanning && scanMismatches && scanMismatches.length > 0 && !scanMismatchDismissed && (
          <CourseMismatchBanner
            mismatches={scanMismatches}
            onDismiss={() => onDismissScanMismatch?.()}
          />
        )}

        {/* Wave 2 analysis status */}
        {wave2Loading && (
          <div className="text-xs text-violet-700 dark:text-violet-300 bg-violet-50 dark:bg-violet-950/40 border border-violet-200 dark:border-violet-800 rounded-lg px-3 py-2 flex items-center gap-2">
            <span className="inline-block w-3 h-3 border-2 border-violet-500 border-t-transparent rounded-full animate-spin" />
            กำลังวิเคราะห์: สกัดรายข้อสอบ + วิเคราะห์ความครอบคลุม OBEC...
          </div>
        )}
        {wave2Error && (
          <div className="text-xs text-red-600 dark:text-red-400 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 rounded-lg px-3 py-2">
            ⚠️ การวิเคราะห์: {wave2Error}
          </div>
        )}
        {wave2Result && !wave2Loading && wave2Result.exam_items !== undefined && (
          <div className="text-xs text-emerald-700 dark:text-emerald-300 bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 rounded-lg px-3 py-2 space-y-1">
            <div>
              ✅ วิเคราะห์สำเร็จ: สกัดได้ {wave2Result.exam_items?.length ?? 0} ข้อ
              {typeof wave2Result.saved_to_db === "number" && (
                <span className="ml-1">(บันทึกลงคลัง {wave2Result.saved_to_db} ข้อ)</span>
              )}
            </div>
            {wave2Result.obec_coverage && (
              <div>
                📊 ความครอบคลุม OBEC: {wave2Result.obec_coverage.covered} ครอบคลุม, {wave2Result.obec_coverage.partial} บางส่วน, {wave2Result.obec_coverage.missing} ไม่พบ (จาก {wave2Result.obec_coverage.total} ตัวชี้วัด)
              </div>
            )}
          </div>
        )}

        {/* Error / Success messages */}
        <div className="space-y-3">
          {examUploadError && (
            <div className="text-xs text-red-600 dark:text-red-400 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 rounded-lg px-3 py-2">
              ⚠️ {examUploadError}
            </div>
          )}
          {examUploadSuccess && (
            <div className="text-xs text-emerald-600 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 rounded-lg px-3 py-2">
              {examUploadSuccess}
            </div>
          )}

          {/* Smart Linking — Button or Smart Tag */}
          {linkedPlanId ? (
            <div className="flex items-center gap-2 flex-wrap">
              {(() => {
                const plan = lessonPlans.find(p => p.id === linkedPlanId);
                return plan ? (
                  <span className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-blue-100 dark:bg-blue-950 text-blue-700 dark:text-blue-300 text-xs font-medium rounded-full border border-blue-200 dark:border-blue-800">
                    📌 {plan.title}
                    <button
                      onClick={() => setLinkedPlanId(null)}
                      className="hover:text-red-500 transition-colors"
                    >
                      <X className="w-3 h-3" />
                    </button>
                  </span>
                ) : null;
              })()}
            </div>
          ) : (
            <button
              onClick={() => {
                setModalSelectedPlan(linkedPlanId);
                setShowPlanSelectorModal(true);
              }}
              className="w-full border-2 border-dashed border-blue-300 dark:border-blue-700 hover:border-blue-400 dark:hover:border-blue-500 hover:bg-blue-50/50 dark:hover:bg-blue-950/20 rounded-xl px-4 py-3 text-sm text-blue-600 dark:text-blue-400 font-medium transition-all flex items-center justify-center gap-2"
            >
              📌 ผูกเชื่อมโยงแผนการสอนหลัก (คลิกเพื่อเลือกแผน...)
            </button>
          )}

          {/* P9: dataset consent opt-in (PDPA) for exam documents */}
          {setExamDatasetConsent && (
            <div className="border border-blue-200 dark:border-blue-900/50 rounded-lg px-3 py-2 bg-blue-50/50 dark:bg-blue-950/30">
              <DatasetConsentToggle
                checked={examDatasetConsent}
                onChange={setExamDatasetConsent}
              />
            </div>
          )}

          {/* Upload button — unified upload + extract (like lesson-plan flow) */}
          <button
            onClick={handleExamUpload}
            disabled={examUploading || !examFile || !linkedPlanId}
            className="w-full bg-blue-600 hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed text-white font-semibold text-sm py-2.5 rounded-xl transition-all hover:scale-105 active:scale-95 shadow-md"
          >
            {examUploading ? "⏳ กำลังอัปโหลดและสกัด..." : "📤 อัพโหลดและสกัดข้อสอบ"}
          </button>
          {!linkedPlanId && (
            <p className="text-xs text-amber-600 dark:text-amber-400 text-center">
              ⚠️ กรุณาเลือกแผนการสอนก่อนอัปโหลดและสกัดข้อสอบ
            </p>
          )}
          {linkedPlanId && examFile && (
            <p className="text-xs text-muted-foreground text-center">
              ระบบจะอัปโหลดและสกัดครั้งเดียว — การ์ดข้อสอบจะแสดง "กำลังวิเคราะห์" จนกว่าข้อมูลครบ
            </p>
          )}
        </div>
      </div>

      {/* ── Right Column (lg:col-span-7): Smart Datatable ── */}
      <div className="lg:col-span-7 bg-card border border-border rounded-xl p-5 shadow-sm text-card-foreground">
        <div className="flex items-center justify-between mb-5 flex-wrap gap-2">
          <p className="text-xs font-bold text-muted-foreground uppercase tracking-wider">📊 คลังข้อสอบ ({examDocs.length} ชุด)</p>
        </div>
        {examDocs.length === 0 ? (
          <div className="text-center py-12 text-muted-foreground text-sm">
            <FileText className="w-10 h-10 mx-auto mb-2 opacity-40" />
            ยังไม่มีข้อสอบในคลัง
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <tbody className="divide-y divide-border">
                {examDocs.map((item) => {
                  const scanData = (() => {
                    try { return JSON.parse(localStorage.getItem(`examScan_${item.id}`) || "null"); }
                    catch { return null; }
                  })();
                  return (
                    <React.Fragment key={item.id}>
                      <tr className="hover:bg-muted/30 transition-colors">
                      <td className="py-3 px-3">
                        <div className="flex items-center gap-2">
                          <FileText className="w-4 h-4 text-muted-foreground shrink-0" />
                          <div className="min-w-0">
                            <p className="text-sm font-medium text-foreground truncate">{getExamTitle(item, scanData?.exam_title || scanData?.examName) || item.filename}</p>
                            <div className="flex items-center gap-1.5 text-xs text-muted-foreground mt-0.5">
                              {(scanData?.examType || item.examType) && <span>{scanData?.examType || item.examType}</span>}
                              {(scanData?.examType || item.examType) && <span>·</span>}
                              <span>
                                {/* P13-followup: prefer the real extracted item
                                    count over the Wave-1 scan total_items
                                    (scan may report 30 while 34 questions were
                                    actually extracted). */}
                                {(scanData?.exam_items?.length ?? (item.totalItems && item.totalItems > 0 ? item.totalItems : null) ?? scanData?.total_items ?? "—")} ข้อ
                              </span>
                              {/* P14: show declared total_score if present */}
                              {(scanData?.total_score != null || item.totalScore != null) && (
                                <>
                                  <span>·</span>
                                  <span>เต็ม {scanData?.total_score ?? item.totalScore} คะแนน</span>
                                </>
                              )}
                            </div>
                            {Array.isArray(item.parts) && item.parts.length > 0 && (
                              <div className="mt-1 flex flex-col gap-0.5">
                                {item.parts.map((p: any, pi: number) => (
                                  <span key={pi} className="text-xxs text-muted-foreground truncate" title={p.instructions || undefined}>
                                    {p.part_title || `Part ${p.part_no || pi + 1}`}{p.instructions ? ` : ${p.instructions}` : ""}
                                  </span>
                                ))}
                              </div>
                            )}
                          </div>
                        </div>
                      </td>
                      <td className="py-3 px-3 text-xs text-muted-foreground whitespace-nowrap">{item.uploadTime}</td>
                      <td className="text-center py-3 px-3">{getStatusBadge(item.status)}</td>
                    </tr>
                    {/* Action Bar row — buttons span all 3 columns.
                        Consent toggle moved to ExamDetailModal (PDPA: still
                        revocable from the detail view; upload form keeps its
                        own opt-in). */}
                    <tr className="hover:bg-muted/30 transition-colors">
                      <td colSpan={3} className="py-2 px-3 border-t border-border/50">
                        <div className="flex flex-wrap items-center justify-between gap-1.5">
                          <div className="flex flex-wrap items-center gap-1.5">
                          <button
                            onClick={async () => {
                              const planId = item.linkedPlanId || undefined;
                              const docId = item.id;
                              // Read the localStorage scan draft so we can fall
                              // back to it when doc_metadata is sparse (same
                              // source the "ตรวจสอบรายข้อ" path uses).
                              const scanData = (() => {
                                try { return JSON.parse(localStorage.getItem(`examScan_${item.id}`) || "null"); }
                                catch { return null; }
                              })();
                              try {
                                const assRes = await kruApi.getAssessmentItems(planId, docId);
                                const dbItems = (assRes as any)?.data?.items || [];
                                setPreviewQuestions(dbItems);
                                if (setPreviewDocumentId) setPreviewDocumentId(docId);
                                // Populate the full metadata for the preview
                                // header with priority course context →
                                // doc_metadata → scan draft. Course-first is
                                // consistent with subject_area and the scan
                                // merge in page.tsx handleExamScan. No `prev`
                                // fallback to avoid cross-exam contamination.
                                setEditedMetadata((prev: any) => ({
                                  ...prev,
                                  exam_title: getExamTitle(item, scanData?.exam_title || scanData?.examName) || item.filename || "",
                                  subject_area: SUBJECT_TH[courseSubject || ""] || courseSubject || item.subject_area || scanData?.subject_area || "",
                                  grade_label: courseGrade || item.grade_label || scanData?.grade_label || "",
                                  academic_year: courseYear || item.academic_year || scanData?.academic_year || "",
                                  semester: courseSemester || item.semester || scanData?.semester || "",
                                  exam_type: item.examType || scanData?.exam_type || "",
                                  total_score: item.totalScore ?? scanData?.total_score ?? null,
                                }));
                                setIsPreviewOpen(true);
                              } catch (err) {
                                console.warn("Failed to load preview items:", err);
                              }
                            }}
                            className="px-2 py-1.5 bg-blue-50 dark:bg-blue-950/40 hover:bg-blue-100 dark:hover:bg-blue-900/40 text-blue-700 dark:text-blue-300 text-xs-minus font-bold rounded-lg transition-all border border-blue-200 dark:border-blue-800 flex items-center gap-1 shrink-0 whitespace-nowrap"
                            title="พรีวิวข้อสอบ"
                          >
                            <FileText className="w-3.5 h-3.5" />
                            <span>พรีวิวข้อสอบ</span>
                          </button>
                          <button
                            onClick={async () => {
                              setExamDetailId(item.id);

                              // Try database first, then fall back to localStorage draft
                              const draftData = (() => {
                                try { return JSON.parse(localStorage.getItem(`examScan_${item.id}`) || "null"); }
                                catch { return null; }
                              })();

                              try {
                                // Prioritize document-specific linked plan only; never fall back to
                                // global linkedPlanId to avoid cross-document contamination.
                                const docId = item.id;
                                const planId = item.linkedPlanId || undefined;
                                const assRes = await kruApi.getAssessmentItems(planId, docId);
                                const dbItems = (assRes as any)?.data?.items || [];
                                const dbObecCoverage = (assRes as any)?.data?.obec_coverage || null;
                                
                                // Diagnostic: Log DB load
                                console.log("[KRU] Loaded from DB:", {
                                  docId,
                                  planId,
                                  dbItems_count: dbItems.length,
                                  dbObecCoverage,
                                  sample_item: dbItems[0] || null
                                });
                                
                                if (dbItems.length > 0) {
                                    setExamDetailData({
                                      ...scanData,
                                      examName: getExamTitle(item, scanData?.exam_title || scanData?.examName) || item.filename,
                                      examType: item.examType || scanData?.examType || "",
                                      subject_area: item.subject_area || scanData?.subject_area || "",
                                      grade_label: item.grade_label || scanData?.grade_label || "",
                                      exam_title: item.exam_title || scanData?.exam_title || "",
                                      academic_year: item.academic_year || scanData?.academic_year || "",
                                      semester: item.semester || scanData?.semester || "",
                                      linkedPlanId: planId,
                                      wave2Result: { obec_coverage: dbObecCoverage || item.obec_coverage || null },
                                      exam_items: dbItems.map((it: any) => ({
                                        title: it.title,
                                        question_text: it.question_text,
                                        question_type: it.question_type,
                                        options: it.options || {},
                                        choices: it.choices || it.options || {},
                                        correct_answer: it.correct_answer,
                                        assessment_type: it.assessment_type,
                                        max_points: it.max_points,
                                        difficulty_level: it.difficulty_level,
                                        cognitive_demand: it.cognitive_demand,
                                        bloom_level: it.bloom_level || it.cognitive_demand,
                                        assessed_skills: it.assessed_skills || [],
                                        language_skills: it.assessed_skills || [],
                                        curriculum_standards: it.curriculum_standards || [],
                                        obec_indicators: it.curriculum_standards || [],
                                        suggested_indicators: it.curriculum_standards || [],
                                        // P13-followup: image provenance from backend
                                        images: it.images || [],
                                        parent_image_url: it.parent_image_url || null,
                                        // Part/section info — shown as violet
                                        // "Part N" chip on each card so the
                                        // teacher knows which section each
                                        // question belongs to.
                                        part_no: it.part_no ?? null,
                                        part_title: it.part_title ?? null,
                                        part_instruction: it.part_instruction ?? null,
                                      })),
                                      total_items: dbItems.length,
                                    });
                                    setWave2Result({ obec_coverage: dbObecCoverage || item.obec_coverage || null });
                                    return;
                                  }
                              } catch (err: any) {
                                if (err?.response?.status === 401) {
                                  console.error("[KRU] Auth error (401) fetching assessment items — token may be expired");
                                } else {
                                  console.warn("[KRU] Failed to fetch assessment items from DB:", err);
                                }
                              }

                              // Fallback to localStorage draft when DB is empty or API failed
                              if (draftData?.exam_items?.length > 0 || draftData?.wave2Result?.exam_items?.length > 0) {
                                console.log("[KRU] Falling back to localStorage draft, items_count:",
                                  draftData?.exam_items?.length || draftData?.wave2Result?.exam_items?.length || 0);
                                setExamDetailData(draftData);
                                setWave2Result(draftData?.wave2Result || null);
                                return;
                              }

                              // Nothing in DB or localStorage — use minimal scan metadata
                              setExamDetailData(scanData);
                              setWave2Result(scanData?.wave2Result || null);
                            }}
                            className="px-2 py-1.5 bg-violet-50 dark:bg-violet-950/40 hover:bg-violet-100 dark:hover:bg-violet-900/40 text-violet-700 dark:text-violet-300 text-xs-minus font-bold rounded-lg transition-all border border-violet-200 dark:border-violet-800 flex items-center gap-1 shrink-0 whitespace-nowrap"
                            title="ตรวจสอบรายข้อ"
                          >
                            <ListChecks className="w-3.5 h-3.5" />
                            <span>ตรวจสอบรายข้อ</span>
                          </button>
                          <button
                            onClick={() => {
                              setAnswerKeyExamId(item.id);
                              setAnswerKeyMap({});
                              setAnswerKeySaved(false);
                              setActiveMode("answer_key");
                            }}
                            className="px-2 py-1.5 bg-amber-100 dark:bg-amber-950/40 hover:bg-amber-200 dark:hover:bg-amber-900/40 text-amber-700 dark:text-amber-300 text-xs-minus font-bold rounded-lg transition-all flex items-center gap-1 shrink-0 whitespace-nowrap"
                            title="เฉลย"
                          >
                            <Key className="w-3.5 h-3.5" />
                            <span>เฉลย</span>
                          </button>
                          {/* P14-followup: per-exam template download — between
                              เฉลย and กรอกคะแนน. Emits a pre-filled Excel
                              with the classroom roster + per-question columns
                              matching this exam set. */}
                          {onDownloadExamTemplate && (
                            <button
                              onClick={() => onDownloadExamTemplate(
                                item.id,
                                getExamTitle(item, scanData?.exam_title || scanData?.examName) || item.filename,
                              )}
                              className="px-2 py-1.5 bg-sky-100 dark:bg-sky-950/40 hover:bg-sky-200 dark:hover:bg-sky-900/40 text-sky-700 dark:text-sky-300 text-xs-minus font-bold rounded-lg transition-all flex items-center gap-1 shrink-0 whitespace-nowrap"
                              title="ดาวน์โหลดแบบฟอร์มคะแนน (พร้อมชื่อนักเรียนและจำนวนข้อตามชุดข้อสอบ)"
                            >
                              <FileSpreadsheet className="w-3.5 h-3.5" />
                              <span>แบบฟอร์มคะแนน</span>
                            </button>
                          )}
                          <button
                            onClick={() => {
                              setPrefilledAssessmentId(item.id);
                              setSelectedExamCheckboxes([item.id]);
                              setActiveMode("performance");
                            }}
                            className="px-2 py-1.5 bg-emerald-100 dark:bg-emerald-950/40 hover:bg-emerald-200 dark:hover:bg-emerald-900/40 text-emerald-700 dark:text-emerald-300 text-xs-minus font-bold rounded-lg transition-all flex items-center gap-1 shrink-0 whitespace-nowrap"
                            title="กรอกคะแนน"
                          >
                            <BarChart2 className="w-3.5 h-3.5" />
                            <span>กรอกคะแนน</span>
                          </button>
                          </div>
                          <button
                            onClick={async () => {
                              if (!confirm(`ลบข้อสอบ "${getExamTitle(item, scanData?.exam_title || scanData?.examName) || item.filename}" ออกจากคลัง?`)) return;
                              try {
                                await kruApi.deleteDocument(item.id);
                                localStorage.removeItem(`examScan_${item.id}`);
                                setDocuments(prev => prev.filter(d => d.id !== item.id));
                              } catch {
                                alert("ไม่สามารถลบข้อสอบได้");
                              }
                            }}
                            className="p-2 bg-red-50 dark:bg-red-950/40 hover:bg-red-100 dark:hover:bg-red-900/40 text-red-600 dark:text-red-400 rounded-lg transition-all shrink-0 ml-auto"
                            title="ลบ"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </div>
                      </td>
                    </tr>
                    </React.Fragment>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
