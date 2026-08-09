"use client";

import React, { useRef } from "react";
import { Upload, FileText, Loader2, Trash2 } from "lucide-react";
import OBECSelector, { type OBECSelection } from "@/components/kru/upload/OBECSelector";
import SmartPreviewPanel, { type PreviewFields } from "@/components/kru/upload/SmartPreviewPanel";
import type { FullScanMetadata } from "@/lib/kru-api";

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
  planName: string;
  setPlanName: (v: string) => void;
  weekNo: number;
  setWeekNo: (v: number) => void;
  fileInputRef: React.RefObject<HTMLInputElement>;
  selectedFile: File | null;
  handleFileSelect: (e: React.ChangeEvent<HTMLInputElement>) => void;
  handleUpload: () => void;
  scanning: boolean;
  scanError: string | null;
  showPreview: boolean;
  scannedMeta: FullScanMetadata | null;
  previewFields: PreviewFields | null;
  setPreviewFields: (v: PreviewFields | null) => void;
  obecSelection: OBECSelection;
  setObecSelection: (v: OBECSelection) => void;
  lessonPlans: LessonPlan[];
  documents: UploadedFile[];
  openLpPopup: (id: string) => void;
  handleDeleteLessonPlan: (e: React.MouseEvent, id: string, title: string) => void;
}

export function TabUploadLesson(props: TabUploadLessonProps) {
  const {
    course,
    uploading,
    uploadError,
    uploadSuccess,
    planName,
    setPlanName,
    weekNo,
    setWeekNo,
    fileInputRef,
    selectedFile,
    handleFileSelect,
    handleUpload,
    scanning,
    scanError,
    showPreview,
    scannedMeta,
    previewFields,
    setPreviewFields,
    obecSelection,
    setObecSelection,
    lessonPlans,
    documents,
    openLpPopup,
    handleDeleteLessonPlan,
  } = props;

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
      {/* Left: Upload Zone */}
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

          {/* Scanning state */}
          {scanning && (
            <div className="flex items-center gap-2 text-purple-600 dark:text-purple-400 bg-purple-50 dark:bg-purple-950/40 border border-purple-200 dark:border-purple-800 rounded-lg px-3 py-2">
              <Loader2 className="w-4 h-4 animate-spin" />
              <span className="text-xs font-medium">🤖 AI กำลังอ่านไฟล์...</span>
            </div>
          )}
          {scanError && (
            <div className="text-xs text-amber-600 dark:text-amber-400 bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 rounded-lg px-3 py-2">
              ⚠️ {scanError}
            </div>
          )}

          {/* ชื่อแผนการสอน - Always visible except during scanning */}
          {!scanning && (
            <div>
              <label className="block text-xs font-medium text-muted-foreground mb-1">ชื่อแผนการสอน</label>
              <input
                type="text"
                value={planName}
                onChange={e => setPlanName(e.target.value)}
                placeholder="เช่น แผนการสอน คณิตศาสตร์ สัปดาห์ที่ 1"
                className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
              />
            </div>
          )}

          {/* Smart Preview Form */}
          {showPreview && (
            <SmartPreviewPanel
              scannedMeta={scannedMeta}
              courseFallback={{ subject: course.subject, grade: course.grade, year: course.year, semester: course.semester }}
              onChange={setPreviewFields}
            />
          )}

          {/* Fallback if no file selected */}
          {!showPreview && !scanning && !selectedFile && (
            <div className="flex flex-row gap-3">
              <div className="flex-1">
                <label className="block text-xs font-medium text-muted-foreground mb-1">สัปดาห์ที่</label>
                <select
                  value={weekNo}
                  onChange={e => setWeekNo(Number(e.target.value))}
                  className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
                >
                  {[1,2,3,4,5,6,7,8,9,10].map(w => <option key={w} value={w}>สัปดาห์ที่ {w}</option>)}
                </select>
              </div>
              <div className="flex-1">
                <label className="block text-xs font-medium text-muted-foreground mb-1">ห้องเรียน</label>
                <select className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring">
                  <option>{course.grade}/1 ({course.studentCount} คน)</option>
                </select>
              </div>
            </div>
          )}

          {/* OBEC Curriculum Binding */}
          <OBECSelector
            subject={previewFields?.subject || course.subject}
            grade={previewFields?.grade || course.grade}
            value={obecSelection}
            onChange={setObecSelection}
            disabled={uploading}
            suggestedStandardCode={scannedMeta?.suggested_standard_codes?.[0]}
            suggestedIndicatorNumbers={scannedMeta?.suggested_indicator_numbers || []}
          />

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
          <button
            onClick={handleUpload}
            disabled={uploading || !selectedFile}
            className="w-full bg-purple-600 hover:bg-purple-700 disabled:opacity-50 disabled:cursor-not-allowed text-white font-semibold text-sm py-2.5 rounded-xl transition-all hover:scale-105 active:scale-95 shadow-md"
          >
            {uploading ? "⏳ กำลังประมวลผล..." : "📤 อัพโหลด"}
          </button>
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
          {lessonPlans.map((plan) => (
            <div key={plan.id}
              className="flex items-center justify-between p-3 rounded-xl border border-border hover:border-purple-300 dark:hover:border-purple-600 hover:bg-purple-50/30 dark:hover:bg-purple-950/30 transition-all cursor-pointer"
              onClick={() => openLpPopup(plan.id)}>
              <div className="flex items-center gap-3 min-w-0 flex-1">
                <FileText className="w-4 h-4 text-muted-foreground shrink-0" />
                <div className="min-w-0">
                  <p className="text-sm font-medium text-foreground truncate">{plan.title}</p>
                  <p className="text-xs text-muted-foreground">{plan.objectives?.slice(0, 60) || ""}{plan.objectives?.length > 60 ? "..." : ""}</p>
                </div>
              </div>
              <div className="shrink-0 ml-3 flex items-center gap-2">
                <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium border ${
                  plan.status === "verified"
                    ? "bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300 border-emerald-200 dark:border-emerald-800"
                    : plan.status === "completed" || plan.status === "extracted"
                    ? "bg-blue-100 text-blue-700 dark:bg-blue-950 dark:text-blue-300 border-blue-200 dark:border-blue-800"
                    : plan.status === "processing"
                    ? "bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300 border-amber-200 dark:border-amber-800 animate-pulse"
                    : plan.status === "pending"
                    ? "bg-amber-50 text-amber-600 dark:bg-amber-950 dark:text-amber-300 border-amber-200 dark:border-amber-800 animate-pulse"
                    : plan.status === "failed"
                    ? "bg-red-100 text-red-700 dark:bg-red-950 dark:text-red-300 border-red-200 dark:border-red-800"
                    : "bg-muted text-muted-foreground border-border"
                }`}>
                  {plan.status === "verified" ? "✅ ยืนยันแล้ว"
                    : plan.status === "completed" || plan.status === "extracted" ? "🔍 รอยืนยัน"
                    : plan.status === "processing" ? "⏳ กำลังสกัด"
                    : plan.status === "pending" ? "⏳ รอสกัด"
                    : plan.status === "failed" ? "⚠️ สกัดไม่สำเร็จ"
                    : "📤 อัพโหลดแล้ว"}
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
          ))}
          {lessonPlans.length === 0 && (
            <p className="text-sm text-muted-foreground text-center py-4">ยังไม่มีแผนการสอน</p>
          )}
        </div>
      </div>
    </div>
  );
}
