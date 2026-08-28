"use client";

import React, { useRef } from "react";
import { Upload, FileText, Loader2, Trash2 } from "lucide-react";
import DatasetConsentToggle from "@/components/kru/dataset/DatasetConsentToggle";

interface Course {
  id: string;
  name: string;
  subject: string;
  grade: string;
  year: string;
  semester: string;
  studentCount: number;
  projectId?: string;
  color: string;
}

interface LessonPlan {
  id: string;
  title: string;
  objectives: string;
  status: "pending" | "processing" | "completed" | "extracted" | "verified";
  document_id?: string | null;
  // P12: latest extraction-run error message (null when no run / no error)
  extraction_error?: string | null;
  // P12c: active objective/assessment counts for data-presence gating
  objective_count?: number;
  assessment_count?: number;
}

interface UploadedFile {
  id: string;
  filename: string;
  status: "uploaded" | "pending_extract" | "extracted" | "verified" | "completed" | "failed";
  [key: string]: any;
}

export interface TabUploadLessonProps {
  course: Course;
  uploading: boolean;
  uploadError: string | null;
  uploadSuccess: string | null;
  fileInputRef: React.RefObject<HTMLInputElement>;
  selectedFile: File | null;
  handleFileSelect: (e: React.ChangeEvent<HTMLInputElement>) => void;
  handleUpload: () => void;
  lessonPlans: LessonPlan[];
  documents: UploadedFile[];
  openLpPopup: (id: string) => void;
  handleDeleteLessonPlan: (e: React.MouseEvent, id: string, title: string) => void;
  // P9: dataset consent
  onToggleConsent?: (docId: string, next: boolean) => void;
  datasetConsent?: boolean;
  setDatasetConsent?: (v: boolean) => void;
}

export function TabUploadLesson(props: TabUploadLessonProps) {
  const {
    course,
    uploading,
    uploadError,
    uploadSuccess,
    fileInputRef,
    selectedFile,
    handleFileSelect,
    handleUpload,
    lessonPlans,
    documents,
    openLpPopup,
    handleDeleteLessonPlan,
    onToggleConsent,
    datasetConsent = false,
    setDatasetConsent,
  } = props;

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
      {/* Left: Upload Zone — P11 simplified to drop zone + consent + 1 button.
          Metadata/OBEC/plan name moved to LpHitlPopup (review before save). */}
      <div className="bg-card border border-border rounded-xl p-5 shadow-sm text-card-foreground">
        <p className="text-xs font-bold text-muted-foreground uppercase tracking-wider mb-4">📤 อัพโหลดแผนการสอน</p>
        <input
          type="file"
          ref={fileInputRef}
          onChange={handleFileSelect}
          accept=".pdf,.docx,.txt"
          className="hidden"
        />
        <div
          onClick={() => fileInputRef.current?.click()}
          className="border-2 border-dashed border-input hover:border-purple-400 dark:hover:border-purple-500 hover:bg-purple-50/30 dark:hover:bg-purple-950/20 rounded-2xl p-8 text-center cursor-pointer transition-all duration-300 group hover:shadow-lg mb-4"
        >
          {uploading ? (
            <div className="flex items-center justify-center gap-2 text-purple-600">
              <Loader2 className="w-5 h-5 animate-spin" />
              <span className="font-medium text-sm">กำลังประมวลผล...</span>
            </div>
          ) : (
            <>
              <div className="w-14 h-14 bg-purple-50 dark:bg-purple-950/40 group-hover:bg-purple-100 dark:group-hover:bg-purple-900/40 rounded-2xl flex items-center justify-center mx-auto mb-3 transition-all group-hover:scale-110">
                <Upload className="w-6 h-6 text-purple-400" />
              </div>
              <p className="font-semibold text-gray-700 dark:text-foreground text-sm">ลากวางหรือคลิกอัพโหลด</p>
              <p className="text-xs text-gray-400 dark:text-muted-foreground mt-1">.pdf, .docx, .txt — สูงสุด 50 MB</p>
            </>
          )}
        </div>
        <div className="space-y-3">
          {selectedFile && (
            <div className="bg-purple-50 dark:bg-purple-950/40 border border-purple-200 dark:border-purple-800 rounded-lg px-3 py-2 flex items-center gap-2">
              <FileText className="w-4 h-4 text-purple-500 shrink-0" />
              <span className="text-xs text-purple-700 dark:text-purple-300 truncate">{selectedFile.name}</span>
            </div>
          )}

          {uploadError && (
            <div className="text-xs text-red-600 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 rounded-lg px-3 py-2">
              ⚠️ {uploadError}
            </div>
          )}
          {uploadSuccess && (
            <div className="text-xs text-emerald-600 bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 rounded-lg px-3 py-2">
              {uploadSuccess}
            </div>
          )}
          {/* P9: dataset consent opt-in (PDPA). Default off; sent after upload. */}
          {setDatasetConsent && (
            <div className="border border-purple-200 dark:border-purple-900/50 rounded-lg px-3 py-2 bg-purple-50/50 dark:bg-purple-950/30">
              <DatasetConsentToggle
                checked={datasetConsent}
                onChange={setDatasetConsent}
              />
            </div>
          )}
          <button
            onClick={handleUpload}
            disabled={uploading || !selectedFile}
            className="w-full bg-purple-600 hover:bg-purple-700 disabled:opacity-50 disabled:cursor-not-allowed text-white font-semibold text-sm py-2.5 rounded-xl transition-all hover:scale-105 active:scale-95 shadow-md"
          >
            {uploading ? "⏳ กำลังประมวลผล..." : "📤 อัพโหลดและสกัด"}
          </button>
          <p className="text-xs text-muted-foreground text-center">
            ระบบจะอัพโหลดและสกัดให้ครั้งเดียว — การ์ดแสดง "กำลังวิเคราะห์" จนกว่าข้อมูลครบ
          </p>
        </div>
      </div>

      {/* Right: Status Board */}
      <div className="bg-card border border-border rounded-xl p-5 shadow-sm text-card-foreground">
        <p className="text-xs font-bold text-muted-foreground uppercase tracking-wider mb-4 flex items-center gap-2">
          📋 สถานะแผนการสอน
          {documents.some(d => d.status === "pending_extract") && (
            <span className="inline-flex w-2 h-2 rounded-full bg-amber-400 animate-pulse" title="กำลังโหลดสถานะ..." />
          )}
        </p>
        <div className="space-y-2">
          {lessonPlans.map((plan) => {
            // P12c: data-presence gate — "รอยืนยัน" only when both
            // objectives and assessments were actually extracted.
            const objCount = plan.objective_count ?? 0;
            const assessCount = plan.assessment_count ?? 0;
            const hasFullData = objCount > 0 && assessCount > 0;
            const isDoneStatus = plan.status === "completed" || plan.status === "extracted";
            // Partial = done but missing data or has an extraction error
            const isPartial = isDoneStatus && (!hasFullData || !!plan.extraction_error);
            // Compute badge class + text. Use direct plan.status comparisons
            // (not aliased isDone) so TS narrowing keeps "failed" reachable.
            const badgeClass =
              plan.status === "verified"
                ? "bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300 border-emerald-200 dark:border-emerald-800"
                : plan.status === "completed" || plan.status === "extracted"
                ? (isPartial
                  ? "bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300 border-amber-200 dark:border-amber-800"
                  : "bg-blue-100 text-blue-700 dark:bg-blue-950 dark:text-blue-300 border-blue-200 dark:border-blue-800")
                : plan.status === "processing"
                ? "bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300 border-amber-200 dark:border-amber-800 animate-pulse"
                : plan.status === "pending"
                ? "bg-amber-50 text-amber-600 dark:bg-amber-950 dark:text-amber-300 border-amber-200 dark:border-amber-800 animate-pulse"
                : plan.status === "failed"
                ? "bg-red-100 text-red-700 dark:bg-red-950 dark:text-red-300 border-red-200 dark:border-red-800"
                : "bg-muted text-muted-foreground border-border";
            const badgeText =
              plan.status === "verified" ? "✅ ยืนยันแล้ว"
                : plan.status === "completed" || plan.status === "extracted"
                ? (isPartial ? "⚠️ สกัดไม่ครบ" : "🔍 รอยืนยัน")
                : plan.status === "processing" ? "⏳ กำลังวิเคราะห์"
                : plan.status === "pending" ? "⏳ รอวิเคราะห์"
                : plan.status === "failed" ? "⚠️ สกัดไม่สำเร็จ"
                : "📤 อัพโหลดแล้ว";
            return (
            <div key={plan.id} className="rounded-xl border border-border hover:border-purple-300 dark:hover:border-purple-600 hover:bg-purple-50/30 dark:hover:bg-purple-950/30 transition-all overflow-hidden">
            <div
              className="flex items-center justify-between p-3 cursor-pointer"
              onClick={() => openLpPopup(plan.id)}>
              <div className="flex items-center gap-3 min-w-0 flex-1">
                <FileText className="w-4 h-4 text-muted-foreground shrink-0" />
                <div className="min-w-0">
                  <p className="text-sm font-medium text-foreground truncate">{plan.title}</p>
                  <p className="text-xs text-muted-foreground">{plan.objectives?.slice(0, 60) || ""}{plan.objectives?.length > 60 ? "..." : ""}</p>
                </div>
              </div>
              <div className="shrink-0 ml-3 flex items-center gap-2">
                <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium border ${badgeClass}`}>
                  {badgeText}
                </span>
                <button
                  onClick={(e) => handleDeleteLessonPlan(e, plan.id, plan.title)}
                  className="p-1.5 rounded-lg text-muted-foreground hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-950/50 transition-colors"
                  title="ลบแผนการสอน"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>
            {/* P9: per-document dataset consent toggle (only for plans linked
                to a raw document — older plans without document_id are hidden). */}
            {plan.document_id && onToggleConsent && (
              <div
                className="px-3 pb-2 -mt-1"
                onClick={(e) => e.stopPropagation()}
              >
                <DatasetConsentToggle
                  checked={!!documents.find(d => d.id === plan.document_id)?.consent_for_training}
                  onChange={(next) => plan.document_id && onToggleConsent(plan.document_id, next)}
                  compact
                />
              </div>
            )}
            </div>
          );
          })}
          {lessonPlans.length === 0 && (
            <p className="text-sm text-muted-foreground text-center py-4">ยังไม่มีแผนการสอน</p>
          )}
        </div>
      </div>
    </div>
  );
}
