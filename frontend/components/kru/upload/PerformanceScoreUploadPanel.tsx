"use client";

import React, { useState } from "react";
import { Upload, FileText, Loader2, CheckCircle } from "lucide-react";

interface PerformanceScoreUploadPanelProps {
  scoreFileInputRef: React.RefObject<HTMLInputElement | null>;
  scoreFile: File | null;
  scoreUploading: boolean;
  scoreUploadError: string | null;
  scoreUploadSuccess: string | null;
  dragOverScore?: boolean;
  handleScoreDragOver?: (e: React.DragEvent) => void;
  handleScoreDragLeave?: (e: React.DragEvent) => void;
  handleScoreDrop?: (e: React.DragEvent) => void;
  handleScoreFileSelect: (e: React.ChangeEvent<HTMLInputElement>) => void;
  handleScoreUpload: () => void;
  examDocs: { id: string; filename: string; examType?: string; status: string }[];
  selectedExamCheckboxes: string[];
  toggleExamCheckbox: (id: string) => void;
  course: any;
  prefilledAssessmentId?: string | null;
  setPrefilledAssessmentId?: (id: string | null) => void;
}

export const PerformanceScoreUploadPanel: React.FC<PerformanceScoreUploadPanelProps> = ({
  scoreFileInputRef,
  scoreFile,
  scoreUploading,
  scoreUploadError,
  scoreUploadSuccess,
  dragOverScore,
  handleScoreDragOver,
  handleScoreDragLeave,
  handleScoreDrop,
  handleScoreFileSelect,
  handleScoreUpload,
  examDocs,
  selectedExamCheckboxes,
  toggleExamCheckbox,
  course,
  prefilledAssessmentId,
  setPrefilledAssessmentId,
}) => {
  const getStatusBadge = (status: string) => {
    if (status === "completed" || status === "verified") return <span className="text-xxs px-1.5 py-0.5 rounded-full bg-emerald-100 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-400 font-semibold">เสร็จสมบูรณ์</span>;
    return <span className="text-xxs px-1.5 py-0.5 rounded-full bg-muted text-muted-foreground font-medium">รอวิเคราะห์</span>;
  };

  return (
    <>
      {prefilledAssessmentId && setPrefilledAssessmentId && (
        <div className="mb-4 flex items-center justify-between bg-emerald-50 dark:bg-emerald-950/30 border border-emerald-200 dark:border-emerald-800 rounded-xl px-4 py-3">
          <div className="flex items-center gap-2 text-sm text-emerald-700 dark:text-emerald-400">
            <span className="font-medium">📊 กำลังนำเข้าคะแนนสอบสำหรับ:</span>
            <span className="font-bold">
              {examDocs.find(e => e.id === prefilledAssessmentId)?.filename || "ข้อสอบที่เลือก"}
            </span>
          </div>
          <button
            onClick={() => setPrefilledAssessmentId(null)}
            className="text-emerald-600 hover:text-emerald-800 text-xs font-medium"
          >
            ยกเลิกการเชื่อมโยง
          </button>
        </div>
      )}
      <div className="grid grid-cols-[260px_1fr_280px] gap-5">
        {/* Left: Exams Checkboxes */}
        <div className="bg-card border border-border rounded-xl p-5 shadow-sm text-card-foreground">
          <p className="text-xs font-bold text-muted-foreground uppercase tracking-wider mb-2">📝 เลือกข้อสอบ</p>
          <p className="text-xs text-muted-foreground mb-3">เลือกข้อสอบที่ไฟล์คะแนนนี้เชื่อมโยง</p>
          <div className="space-y-2">
            {examDocs.map((exam) => {
              const checked = selectedExamCheckboxes.includes(exam.id);
              return (
                <div key={exam.id} onClick={() => toggleExamCheckbox(exam.id)}
                  className={`flex items-start gap-3 p-3 rounded-xl border cursor-pointer transition-all ${checked ? "border-emerald-400 bg-emerald-50 dark:bg-emerald-950/50 ring-2 ring-emerald-200 dark:ring-emerald-800" : "border-border hover:border-emerald-300 hover:bg-accent/50"}`}>
                  <div className={`w-4 h-4 mt-0.5 rounded border-2 flex items-center justify-center shrink-0 transition-all ${checked ? "bg-emerald-600 border-emerald-600" : "border-border"}`}>
                    {checked && <CheckCircle className="w-3 h-3 text-white" />}
                  </div>
                  <div className="min-w-0">
                    <p className="text-sm font-medium text-foreground truncate">{exam.filename}</p>
                    {exam.examType && <p className="text-xs text-muted-foreground mt-0.5">{exam.examType}</p>}
                    <div className="mt-1">{getStatusBadge(exam.status)}</div>
                  </div>
                </div>
              );
            })}
          </div>
          {selectedExamCheckboxes.length > 0 && (
            <p className="text-xs font-medium text-emerald-600 dark:text-emerald-400 mt-3">เลือกแล้ว {selectedExamCheckboxes.length} ชุดข้อสอบ</p>
          )}
        </div>

        {/* Center: Upload Zone */}
        <div className="bg-card border border-border rounded-xl p-5 shadow-sm text-card-foreground">
          <p className="text-xs font-bold text-muted-foreground uppercase tracking-wider mb-4">📤 อัพโหลดคะแนนสอบ</p>
          <input
            type="file"
            ref={scoreFileInputRef as any}
            onChange={handleScoreFileSelect}
            accept=".csv,.xlsx"
            className="hidden"
          />
          <div
            onClick={() => scoreFileInputRef.current?.click()}
            onDragOver={handleScoreDragOver}
            onDragLeave={handleScoreDragLeave}
            onDrop={handleScoreDrop}
            className="border-2 border-dashed border-gray-300 dark:border-border hover:border-emerald-400 dark:hover:border-emerald-600 hover:bg-emerald-50/30 dark:hover:bg-emerald-950/20 rounded-2xl p-8 text-center cursor-pointer transition-all duration-300 group hover:shadow-lg mb-4"
          >
            {scoreUploading ? (
              <div className="flex items-center justify-center gap-2 text-emerald-600 dark:text-emerald-400">
                <Loader2 className="w-5 h-5 animate-spin" />
                <span className="font-medium text-sm">กำลังอัปโหลด...</span>
              </div>
            ) : scoreFile ? (
              <div className="flex items-center justify-center gap-2 text-emerald-600 dark:text-emerald-400">
                <FileText className="w-5 h-5" />
                <span className="text-sm font-medium truncate max-w-[200px]">{scoreFile.name}</span>
              </div>
            ) : (
              <>
                <div className="w-14 h-14 bg-emerald-50 dark:bg-emerald-950/40 group-hover:bg-emerald-100 dark:group-hover:bg-emerald-900/50 rounded-2xl flex items-center justify-center mx-auto mb-3 transition-all group-hover:scale-110">
                  <Upload className="w-6 h-6 text-emerald-400 dark:text-emerald-500" />
                </div>
                <p className="font-semibold text-foreground text-sm">ลากวางหรือคลิกอัพโหลด</p>
                <p className="text-xs text-muted-foreground mt-1">.csv, .xlsx — สูงสุด 50 MB</p>
                {selectedExamCheckboxes.length > 0 && (
                  <p className="text-xs text-emerald-500 dark:text-emerald-400 mt-2 font-medium">ผูกกับ {selectedExamCheckboxes.length} ชุดข้อสอบ</p>
                )}
              </>
            )}
          </div>
          <div className="space-y-3">
            {scoreUploadError && (
              <div className="text-xs text-red-600 dark:text-red-400 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 rounded-lg px-3 py-2">
                ⚠️ {scoreUploadError}
              </div>
            )}
            {scoreUploadSuccess && (
              <div className="text-xs text-emerald-600 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 rounded-lg px-3 py-2">
                {scoreUploadSuccess}
              </div>
            )}
            <div>
              <label className="block text-xs font-medium text-muted-foreground mb-1">ชื่อชุดคะแนน</label>
              <input type="text" placeholder="เช่น คะแนนสอบกลางภาค ม.1/1" className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-400" />
            </div>
            <div>
              <label className="block text-xs font-medium text-muted-foreground mb-1">เลือกห้องเรียน</label>
              <select className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-400">
                <option value="">-- เลือกห้องเรียน --</option>
                <option>{course.grade}/1 ({course.studentCount} คน)</option>
              </select>
            </div>
            <button
              onClick={handleScoreUpload}
              disabled={scoreUploading || !scoreFile}
              className="w-full bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 disabled:cursor-not-allowed text-white font-semibold text-sm py-2.5 rounded-xl transition-all hover:scale-105 active:scale-95 shadow-md"
            >
              {scoreUploading ? "⏳ กำลังอัปโหลด..." : "📤 อัพโหลด"}
            </button>
          </div>
        </div>
      </div>
    </>
  );
};
