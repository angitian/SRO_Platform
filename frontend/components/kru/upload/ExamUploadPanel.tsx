"use client";

import React from "react";
import { Upload, FileText, Loader2, X, AlertTriangle } from "lucide-react";
import { type AssessmentScanResponse } from "@/lib/kru-api";
import { OBEC_CANONICAL_SUBJECT_LIST } from "@/lib/constants/obec";
import { ExamItemReviewEditor } from "@/components/kru/upload/ExamItemReviewEditor";

interface ExamUploadPanelProps {
  examFileInputRef: React.RefObject<HTMLInputElement | null>;
  examFile: File | null;
  examUploading: boolean;
  examUploadError: string | null;
  examUploadSuccess: string | null;
  examScanning: boolean;
  examScanResult: AssessmentScanResponse | null;
  examScanError: string | null;
  editedScanFields: Partial<AssessmentScanResponse>;
  setEditedScanFields: React.Dispatch<React.SetStateAction<Partial<AssessmentScanResponse>>>;
  fieldSources: Record<string, "exam" | "plan" | "course" | "manual">;
  setFieldSources: React.Dispatch<React.SetStateAction<Record<string, "exam" | "plan" | "course" | "manual">>>;
  wave2Loading: boolean;
  wave2Result: any;
  wave2Error: string | null;
  linkedPlanId: string | null;
  setLinkedPlanId: (id: string | null) => void;
  showPlanSelectorModal: boolean;
  setShowPlanSelectorModal: (show: boolean) => void;
  setModalSelectedPlan: (id: string | null) => void;
  examName: string;
  setExamName: (name: string) => void;
  examType: string;
  setExamType: (type: string) => void;
  dragOverExam: boolean;
  handleExamDragOver: (e: React.DragEvent) => void;
  handleExamDragLeave: (e: React.DragEvent) => void;
  handleExamDrop: (e: React.DragEvent) => void;
  handleExamFileSelect: (e: React.ChangeEvent<HTMLInputElement>) => void;
  handleExamUpload: () => void;
  lessonPlans: { id: string; title: string }[];
  course: any;
  // HITL review (P4)
  editedItemsSaving?: boolean;
  editedItemsError?: string | null;
  editedItemsSuccess?: string | null;
  handleSaveEditedItems?: (items: any[]) => Promise<void>;
  handleFinalizeReview?: () => Promise<void>;
}

export const ExamUploadPanel: React.FC<ExamUploadPanelProps> = ({
  examFileInputRef,
  examFile,
  examUploading,
  examUploadError,
  examUploadSuccess,
  examScanning,
  examScanResult,
  examScanError,
  editedScanFields,
  setEditedScanFields,
  fieldSources,
  setFieldSources,
  wave2Loading,
  wave2Result,
  wave2Error,
  linkedPlanId,
  setLinkedPlanId,
  showPlanSelectorModal,
  setShowPlanSelectorModal,
  setModalSelectedPlan,
  examName,
  setExamName,
  examType,
  setExamType,
  dragOverExam,
  handleExamDragOver,
  handleExamDragLeave,
  handleExamDrop,
  handleExamFileSelect,
  handleExamUpload,
  lessonPlans,
  course,
  editedItemsSaving,
  editedItemsError,
  editedItemsSuccess,
  handleSaveEditedItems,
  handleFinalizeReview,
}) => {
  const SUBJECT_OPTIONS = OBEC_CANONICAL_SUBJECT_LIST;
  const GRADE_OPTIONS = ["ป.1", "ป.2", "ป.3", "ป.4", "ป.5", "ป.6", "ม.1", "ม.2", "ม.3", "ม.4", "ม.5", "ม.6"];
  const EXAM_SCAN_FIELDS = ["subject_area", "grade_label", "academic_year", "semester", "exam_title", "total_items"];

  const renderSourceBadge = (field: string, value: any) => {
    const src = fieldSources[field];
    if (!value || value === "" || value === 0 || value === null) {
      return <span className="text-xxs px-1.5 py-0.5 rounded-full bg-amber-100 dark:bg-amber-950/60 text-amber-700 dark:text-amber-400">กรอกเอง</span>;
    }
    if (src === "exam") return <span className="text-xxs px-1.5 py-0.5 rounded-full bg-emerald-100 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-400">จากข้อสอบ</span>;
    if (src === "plan") return <span className="text-xxs px-1.5 py-0.5 rounded-full bg-blue-100 dark:bg-blue-950/60 text-blue-700 dark:text-blue-400">จากแผน</span>;
    if (src === "course") return <span className="text-xxs px-1.5 py-0.5 rounded-full bg-muted text-muted-foreground">จากการ์ดวิชา</span>;
    return <span className="text-xxs px-1.5 py-0.5 rounded-full bg-amber-100 dark:bg-amber-950/60 text-amber-700 dark:text-amber-400">กรอกเอง</span>;
  };

  return (
    <div className="bg-card border border-border rounded-xl p-5 shadow-sm text-card-foreground">
      <p className="text-xs font-bold text-muted-foreground uppercase tracking-wider mb-4">📝 อัพโหลดข้อสอบ</p>
      <input
        type="file"
        ref={examFileInputRef as any}
        onChange={handleExamFileSelect}
        accept=".pdf,.docx"
        className="hidden"
      />
      <div
        onClick={() => examFileInputRef.current?.click()}
        onDragOver={handleExamDragOver}
        onDragLeave={handleExamDragLeave}
        onDrop={handleExamDrop}
        className={`border-2 border-dashed rounded-2xl p-8 text-center cursor-pointer transition-all duration-300 group hover:shadow-lg mb-4 ${
          dragOverExam
            ? "border-blue-500 bg-blue-50 dark:bg-blue-950/40 scale-[1.02]"
            : "border-border hover:border-blue-400 hover:bg-accent/40"
        }`}
      >
        {examUploading ? (
          <div className="flex items-center justify-center gap-2 text-blue-600 dark:text-blue-400">
            <Loader2 className="w-5 h-5 animate-spin" />
            <span className="font-medium text-sm">กำลังอัปโหลด...</span>
          </div>
        ) : examScanning ? (
          <div className="flex items-center justify-center gap-2 text-violet-600 dark:text-violet-400">
            <Loader2 className="w-5 h-5 animate-spin" />
            <span className="font-medium text-sm">กำลังสกัดข้อมูลเบื้องต้น...</span>
          </div>
        ) : examFile ? (
          <div className="flex items-center justify-center gap-2 text-blue-600 dark:text-blue-400">
            <FileText className="w-5 h-5" />
            <span className="text-sm font-medium truncate max-w-[200px]">{examFile.name}</span>
          </div>
        ) : (
          <>
            <div className="w-14 h-14 bg-muted group-hover:bg-blue-50 dark:group-hover:bg-blue-950/50 rounded-2xl flex items-center justify-center mx-auto mb-3 transition-all group-hover:scale-110">
              <Upload className="w-6 h-6 text-blue-500 dark:text-blue-400" />
            </div>
            <p className="font-semibold text-foreground text-sm">ลากวางหรือคลิกอัพโหลด</p>
            <p className="text-xs text-muted-foreground mt-1">.pdf, .docx — สูงสุด 50 MB</p>
            {linkedPlanId && (
              <p className="text-xs text-blue-600 dark:text-blue-400 mt-2 font-medium">📌 ผูกกับแผนการสอนหลักแล้ว</p>
            )}
          </>
        )}
      </div>

      {examScanning && (
        <div className="flex items-center gap-2 text-blue-600 dark:text-blue-400 bg-blue-50 dark:bg-blue-950/40 border border-blue-200 dark:border-blue-800 rounded-lg px-3 py-2.5 mb-3">
          <Loader2 className="w-4 h-4 animate-spin" />
          <span className="text-sm font-medium">กำลังสกัดข้อมูลเบื้องต้น (Wave 1)...</span>
        </div>
      )}

      {examScanError && !examScanning && (
        <div className="text-xs text-amber-700 dark:text-amber-400 bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 rounded-lg px-3 py-2 mb-3">
          ⚠️ สกัดข้อมูลเบื้องต้นไม่สำเร็จ: {examScanError}
        </div>
      )}

      {examScanResult && !examScanning && examScanResult.is_exam_file === false && (
        <div className="bg-amber-50 dark:bg-amber-950/40 border border-amber-300 dark:border-amber-800 rounded-lg px-3 py-2 text-xs text-amber-800 dark:text-amber-300 flex items-start gap-2 mb-2">
          <span className="shrink-0">⚠️</span>
          <span>ระบบตรวจพบว่าไฟล์นี้อาจ<strong>ไม่ใช่ข้อสอบ</strong> — กรุณาตรวจสอบก่อนอัปโหลด</span>
        </div>
      )}

      {examScanResult && !examScanning && (
        <div className="bg-violet-50 dark:bg-violet-950/30 border border-violet-200 dark:border-violet-800 rounded-xl p-4 mb-3 space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-violet-700 dark:text-violet-400">ข้อมูลที่สกัดได้เบื้องต้น (แก้ไขได้)</span>
            <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${
              examScanResult.wave_used === 2 ? "bg-blue-100 dark:bg-blue-950/60 text-blue-600 dark:text-blue-400" : "bg-muted text-muted-foreground"
            }`}>
              {examScanResult.wave_used === 2 ? "Regex + LLM" : "Regex"}
            </span>
          </div>
          <div className="grid grid-cols-2 gap-2">
            <div>
              <div className="flex items-center justify-between mb-0.5">
                <label className="block text-xs text-muted-foreground">สาระ</label>
                {renderSourceBadge("subject_area", editedScanFields.subject_area)}
              </div>
              <select
                value={editedScanFields.subject_area || ""}
                onChange={(e) => {
                  setEditedScanFields(prev => ({ ...prev, subject_area: e.target.value }));
                  setFieldSources(prev => ({ ...prev, subject_area: "manual" }));
                }}
                className="w-full border border-input rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400 bg-background text-foreground"
              >
                <option value="">-- เลือก --</option>
                {SUBJECT_OPTIONS.map(s => <option key={s} value={s}>{s}</option>)}
              </select>
            </div>
            <div>
              <div className="flex items-center justify-between mb-0.5">
                <label className="block text-xs text-muted-foreground">ระดับชั้น</label>
                {renderSourceBadge("grade_label", editedScanFields.grade_label)}
              </div>
              <select
                value={editedScanFields.grade_label || ""}
                onChange={(e) => {
                  setEditedScanFields(prev => ({ ...prev, grade_label: e.target.value }));
                  setFieldSources(prev => ({ ...prev, grade_label: "manual" }));
                }}
                className="w-full border border-input rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400 bg-background text-foreground"
              >
                <option value="">-- เลือก --</option>
                {GRADE_OPTIONS.map(g => <option key={g} value={g}>{g}</option>)}
              </select>
            </div>
            <div className="col-span-2">
              <div className="flex items-center justify-between mb-0.5">
                <label className="block text-xs text-muted-foreground">ชื่อข้อสอบ</label>
                {renderSourceBadge("exam_title", editedScanFields.exam_title)}
              </div>
              <input
                type="text"
                value={editedScanFields.exam_title || ""}
                onChange={(e) => {
                  setEditedScanFields(prev => ({ ...prev, exam_title: e.target.value }));
                  setFieldSources(prev => ({ ...prev, exam_title: "manual" }));
                }}
                placeholder="ชื่อข้อสอบ"
                className="w-full border border-input rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400 bg-background text-foreground"
              />
            </div>
            <div>
              <div className="flex items-center justify-between mb-0.5">
                <label className="block text-xs text-muted-foreground">จำนวนข้อ</label>
                {renderSourceBadge("total_items", editedScanFields.total_items)}
              </div>
              <input
                type="number"
                value={editedScanFields.total_items ?? ""}
                onChange={(e) => {
                  setEditedScanFields(prev => ({ ...prev, total_items: parseInt(e.target.value) || 0 }));
                  setFieldSources(prev => ({ ...prev, total_items: "manual" }));
                }}
                className="w-full border border-input rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400 bg-background text-foreground"
              />
            </div>
            <div>
              <div className="flex items-center justify-between mb-0.5">
                <label className="block text-xs text-muted-foreground">ภาคเรียน</label>
                {renderSourceBadge("semester", editedScanFields.semester)}
              </div>
              <select
                value={editedScanFields.semester || ""}
                onChange={(e) => {
                  setEditedScanFields(prev => ({ ...prev, semester: e.target.value }));
                  setFieldSources(prev => ({ ...prev, semester: "manual" }));
                }}
                className="w-full border border-input rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400 bg-background text-foreground"
              >
                <option value="">-- เลือก --</option>
                <option value="1">ภาคเรียนที่ 1</option>
                <option value="2">ภาคเรียนที่ 2</option>
              </select>
            </div>
            <div className="col-span-2">
              <div className="flex items-center justify-between mb-0.5">
                <label className="block text-xs text-muted-foreground">ปีการศึกษา</label>
                {renderSourceBadge("academic_year", editedScanFields.academic_year)}
              </div>
              <input
                type="text"
                value={editedScanFields.academic_year || ""}
                onChange={(e) => {
                  setEditedScanFields(prev => ({ ...prev, academic_year: e.target.value }));
                  setFieldSources(prev => ({ ...prev, academic_year: "manual" }));
                }}
                placeholder="เช่น 2567"
                className="w-full border border-input rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400 bg-background text-foreground"
              />
            </div>
          </div>
          <div className="flex items-center justify-between text-xs">
            <span className="text-muted-foreground">
              ความมั่นใจ: {Math.round(examScanResult.overall_confidence * 100)}%
            </span>
          </div>
        </div>
      )}

      {wave2Loading && (
        <div className="text-xs text-violet-700 dark:text-violet-400 bg-violet-50 dark:bg-violet-950/40 border border-violet-200 dark:border-violet-800 rounded-lg px-3 py-2 flex items-center gap-2 mb-3">
          <span className="inline-block w-3 h-3 border-2 border-violet-500 border-t-transparent rounded-full animate-spin" />
          กำลังวิเคราะห์ Wave 2: สกัดรายข้อสอบ + วิเคราะห์ความครอบคลุม OBEC...
        </div>
      )}

      {wave2Error && (
        <div className="text-xs text-red-600 dark:text-red-400 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 rounded-lg px-3 py-2 mb-3">
          ⚠️ Wave 2: {wave2Error}
        </div>
      )}

      {wave2Result && !wave2Loading && wave2Result.exam_items !== undefined && (
        <div className="space-y-3 mb-3">
          {wave2Result.count_mismatch ? (
            <div className="text-xs text-amber-800 dark:text-amber-300 bg-amber-50 dark:bg-amber-950/40 border border-amber-300 dark:border-amber-700 rounded-lg px-3 py-2">
              ⚠️ ตรวจพบ {wave2Result.declared_total_items ?? "?"} ข้อในเอกสาร
              {" "}แต่สกัดได้ {wave2Result.exam_items?.length ?? 0} ข้อ —
              อาจมีข้อที่หายหรือเลขข้อซ้ำ กรุณาตรวจสอบรายข้อด้านล่างก่อนยืนยัน
              {wave2Result.count_source === "regex" && (
                <span className="block mt-1 text-amber-700 dark:text-amber-400">
                  (ตรวจจากเลขข้อในเอกสาร — ไม่พบจำนวนที่ระบุในหัวข้อสอบ)
                </span>
              )}
            </div>
          ) : (
            <div className="text-xs text-emerald-700 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 rounded-lg px-3 py-2">
              ✅ Wave 2 สำเร็จ: สกัดได้ {wave2Result.exam_items?.length ?? 0} ข้อ — ตรวจทาน/แก้ไขได้ตามกล่องด้านล่างก่อนบันทึก
            </div>
          )}

          {editedItemsError && (
            <div className="text-xs text-red-600 dark:text-red-400 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 rounded-lg px-3 py-2">
              ⚠️ {editedItemsError}
            </div>
          )}
          {editedItemsSuccess && (
            <div className="text-xs text-emerald-600 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 rounded-lg px-3 py-2">
              ✅ {editedItemsSuccess}
            </div>
          )}

          <ExamItemReviewEditor
            items={wave2Result.exam_items}
            batchInfo={{
              title: editedScanFields.exam_title || "",
              instructions: "",
              parts: [],
            }}
            saving={!!editedItemsSaving}
            onSaveItems={handleSaveEditedItems || (async () => {})}
            onFinalize={handleFinalizeReview || (async () => {})}
          />
        </div>
      )}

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

        <div>
          <label className="block text-xs font-medium text-muted-foreground mb-1">ชื่อชุดข้อสอบ</label>
          <input
            type="text"
            value={examName}
            onChange={(e) => setExamName(e.target.value)}
            placeholder="เช่น สอบปลายภาค 2567/1"
            className="w-full border border-input rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400 bg-background text-foreground"
          />
        </div>
        <div>
          <label className="block text-xs font-medium text-muted-foreground mb-1">ประเภทการสอบ</label>
          <select
            value={examType}
            onChange={(e) => setExamType(e.target.value)}
            className="w-full border border-input rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400 bg-background text-foreground"
          >
            <option value="">-- เลือกประเภท --</option>
            <option>สอบปลายภาค</option>
            <option>สอบกลางภาค</option>
            <option>สอบย่อย</option>
            <option>แบบฝึกหัด</option>
            <option>อื่นๆ</option>
          </select>
        </div>

        {linkedPlanId ? (
          <div className="flex items-center gap-2 flex-wrap">
            {(() => {
              const plan = lessonPlans.find(p => p.id === linkedPlanId);
              return plan ? (
                <span className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-blue-100 dark:bg-blue-950/60 text-blue-700 dark:text-blue-300 text-xs font-medium rounded-full border border-blue-200 dark:border-blue-800">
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
            className="w-full border-2 border-dashed border-blue-300 dark:border-blue-800 hover:border-blue-400 dark:hover:border-blue-600 hover:bg-blue-50/50 dark:hover:bg-blue-950/30 rounded-xl px-4 py-3 text-sm text-blue-600 dark:text-blue-400 font-medium transition-all flex items-center justify-center gap-2"
          >
            📌 ผูกเชื่อมโยงแผนการสอนหลัก (คลิกเพื่อเลือกแผน...)
          </button>
        )}

        <button
          onClick={handleExamUpload}
          disabled={examUploading || !examFile}
          className="w-full bg-blue-600 hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed text-white font-semibold text-sm py-2.5 rounded-xl transition-all hover:scale-105 active:scale-95 shadow-md mt-4"
        >
          {examUploading ? "⏳ กำลังบันทึก..." : "📤 อัพโหลดและบันทึกข้อสอบ"}
        </button>
      </div>
    </div>
  );
};
