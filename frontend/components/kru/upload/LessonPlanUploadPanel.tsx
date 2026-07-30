"use client";

import React from "react";
import { Upload, FileText, Loader2 } from "lucide-react";
import OBECSelector, { type OBECSelection } from "@/components/kru/upload/OBECSelector";
import SmartPreviewPanel, { type PreviewFields } from "@/components/kru/upload/SmartPreviewPanel";

interface LessonPlanUploadPanelProps {
  selectedFile: File | null;
  planName: string;
  setPlanName: (name: string) => void;
  weekNo: number;
  setWeekNo: (num: number) => void;
  uploading: boolean;
  uploadError: string | null;
  uploadSuccess: string | null;
  fileInputRef: React.RefObject<HTMLInputElement | null>;
  scanning: boolean;
  scanError: string | null;
  scannedMeta: any;
  showPreview: boolean;
  previewFields: PreviewFields | null;
  setPreviewFields: React.Dispatch<React.SetStateAction<PreviewFields | null>>;
  obecSelection: OBECSelection;
  setObecSelection: React.Dispatch<React.SetStateAction<OBECSelection>>;
  handleFileSelect: (e: React.ChangeEvent<HTMLInputElement>) => void;
  handleUpload: () => void;
  course: any;
}

export const LessonPlanUploadPanel: React.FC<LessonPlanUploadPanelProps> = ({
  selectedFile,
  planName,
  setPlanName,
  weekNo,
  setWeekNo,
  uploading,
  uploadError,
  uploadSuccess,
  fileInputRef,
  scanning,
  scanError,
  scannedMeta,
  showPreview,
  previewFields,
  setPreviewFields,
  obecSelection,
  setObecSelection,
  handleFileSelect,
  handleUpload,
  course,
}) => {
  return (
    <div className="bg-card border border-border rounded-2xl p-5 shadow-sm">
      <p className="text-xs font-bold text-muted-foreground uppercase tracking-wider mb-4">📤 อัพโหลดแผนการสอน</p>
      <input
        type="file"
        ref={fileInputRef as any}
        onChange={handleFileSelect}
        accept=".pdf,.docx,.txt"
        className="hidden"
      />
      <div
        onClick={() => fileInputRef.current?.click()}
        className="border-2 border-dashed border-border hover:border-purple-400 dark:hover:border-purple-600 hover:bg-purple-50/30 dark:hover:bg-purple-950/20 rounded-2xl p-8 text-center cursor-pointer transition-all duration-300 group hover:shadow-lg mb-4"
      >
        {uploading ? (
          <div className="flex items-center justify-center gap-2 text-purple-600 dark:text-purple-400">
            <Loader2 className="w-5 h-5 animate-spin" />
            <span className="font-medium text-sm">กำลังประมวลผล...</span>
          </div>
        ) : (
          <>
            <div className="w-14 h-14 bg-purple-50 dark:bg-purple-950/40 group-hover:bg-purple-100 dark:group-hover:bg-purple-900/50 rounded-2xl flex items-center justify-center mx-auto mb-3 transition-all group-hover:scale-110">
              <Upload className="w-6 h-6 text-purple-400 dark:text-purple-500" />
            </div>
            <p className="font-semibold text-foreground text-sm">ลากวางหรือคลิกอัพโหลด</p>
            <p className="text-xs text-muted-foreground mt-1">.pdf, .docx, .txt — สูงสุด 50 MB</p>
          </>
        )}
      </div>
      <div className="space-y-3">
        {selectedFile && (
          <div className="bg-purple-50 dark:bg-purple-950/40 border border-purple-200 dark:border-purple-800 rounded-lg px-3 py-2 flex items-center gap-2">
            <FileText className="w-4 h-4 text-purple-500 dark:text-purple-400 shrink-0" />
            <span className="text-xs text-purple-700 dark:text-purple-300 truncate">{selectedFile.name}</span>
          </div>
        )}

        {/* Scanning state */}
        {scanning && (
          <div className="flex items-center gap-2 text-purple-600 dark:text-purple-400 bg-purple-50 dark:bg-purple-950/40 border border-purple-200 dark:border-purple-800 rounded-lg px-3 py-2.5">
            <Loader2 className="w-4 h-4 animate-spin" />
            <span className="text-sm font-medium">กำลังสกัดข้อมูล (Wave 1)...</span>
          </div>
        )}

        {scanError && (
          <div className="text-xs text-red-600 dark:text-red-400 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 rounded-lg px-3 py-2">
            ⚠️ {scanError}
          </div>
        )}

        {uploadError && (
          <div className="text-xs text-red-600 dark:text-red-400 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 rounded-lg px-3 py-2">
            ⚠️ {uploadError}
          </div>
        )}

        {uploadSuccess && (
          <div className="text-xs text-emerald-600 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 rounded-lg px-3 py-2">
            {uploadSuccess}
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
              className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-purple-400"
            />
          </div>
        )}

        {/* Smart Preview Form */}
        {showPreview && (
          <SmartPreviewPanel
            scannedMeta={scannedMeta}
            courseFallback={{ subject: course.subject, grade: course.grade, year: course.year, semester: course.semester }}
            onChange={setPreviewFields}
            sourceType="lesson_plan"
          />
        )}

        {/* Fallback if no file selected */}
        {!showPreview && !scanning && !selectedFile && (
          <>
            <div>
              <label className="block text-xs font-medium text-muted-foreground mb-1">สัปดาห์ที่</label>
              <select
                value={weekNo}
                onChange={e => setWeekNo(parseInt(e.target.value))}
                className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-purple-400"
              >
                {[1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20].map(w => (
                  <option key={w} value={w}>สัปดาห์ที่ {w}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-muted-foreground mb-1">ห้องเรียน</label>
              <select className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-purple-400">
                <option>{course.grade}/1</option>
              </select>
            </div>
          </>
        )}

        {/* OBEC Selector Component */}
        <div className="border-t border-border pt-3 mt-3">
          <p className="text-xs font-bold text-muted-foreground uppercase tracking-wider mb-2">📌 ผูกมาตรฐานหลักสูตรแกนกลาง (OBEC)</p>
          <OBECSelector
            subject={previewFields?.subject || course.subject}
            grade={previewFields?.grade || course.grade}
            value={obecSelection}
            onChange={setObecSelection}
            suggestedStandardCode={scannedMeta?.curriculum_alignment?.standard_code}
            suggestedIndicatorNumbers={scannedMeta?.curriculum_alignment?.indicator_ids}
            skipReset={true}
          />
        </div>

        <button
          onClick={handleUpload}
          disabled={uploading || !selectedFile}
          className="w-full bg-purple-600 hover:bg-purple-700 disabled:opacity-50 disabled:cursor-not-allowed text-white font-semibold text-sm py-2.5 rounded-xl transition-all hover:scale-105 active:scale-95 shadow-md mt-4"
        >
          {uploading ? "⏳ กำลังประมวลผล..." : "📤 อัพโหลดแผนและสกัดข้อมูล"}
        </button>
      </div>
    </div>
  );
};
