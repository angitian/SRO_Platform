"use client";

import React, { useRef } from "react";
import { Upload, FileText, Loader2, Trash2 } from "lucide-react";
import { EXAM_TYPES } from "@/lib/constants/exam-types";

interface UploadedFile {
  id: string;
  filename: string;
  [key: string]: any;
}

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

export interface TabPerformanceProps {
  course: Course;
  prefilledAssessmentId: string | null;
  setPrefilledAssessmentId: (v: string | null) => void;
  examDocs: UploadedFile[];
  scoreFileInputRef: React.RefObject<HTMLInputElement>;
  handleScoreFileSelect: (e: React.ChangeEvent<HTMLInputElement>) => void;
  scoreUploading: boolean;
  scoreFile: File | null;
  scoreUploadError: string | null;
  scoreUploadSuccess: string | null;
  scoreTitle: string;
  setScoreTitle: (v: string) => void;
  assessmentType: string;
  setAssessmentType: (v: string) => void;
  examDate: string;
  setExamDate: (v: string) => void;
  selectedExamBatchId: string;
  setSelectedExamBatchId: (v: string) => void;
  examBatchList: any[];
  selectedClassroomId: string;
  setSelectedClassroomId: (v: string) => void;
  classroomList: any[];
  handleScoreUpload: () => void;
  scorePreviewLoading: boolean;
  reportCardLoading: boolean;
  reportCardList: any[];
  handleReportCardClick: (reportId: string) => void;
  handleDeleteReportCard: (e: React.MouseEvent, reportId: string, title: string) => void;
}

export function TabPerformance(props: TabPerformanceProps) {
  const {
    course,
    prefilledAssessmentId,
    setPrefilledAssessmentId,
    examDocs,
    scoreFileInputRef,
    handleScoreFileSelect,
    scoreUploading,
    scoreFile,
    scoreUploadError,
    scoreUploadSuccess,
    scoreTitle,
    setScoreTitle,
    assessmentType,
    setAssessmentType,
    examDate,
    setExamDate,
    selectedExamBatchId,
    setSelectedExamBatchId,
    examBatchList,
    selectedClassroomId,
    setSelectedClassroomId,
    classroomList,
    handleScoreUpload,
    scorePreviewLoading,
    reportCardLoading,
    reportCardList,
    handleReportCardClick,
    handleDeleteReportCard,
  } = props;

  return (
    <>
      {prefilledAssessmentId && (
        <div className="mb-4 flex items-center justify-between bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 rounded-xl px-4 py-3">
          <div className="flex items-center gap-2 text-sm text-emerald-700 dark:text-emerald-300">
            <span className="font-medium">📊 กำลังนำเข้าคะแนนสอบสำหรับ:</span>
            <span className="font-bold">
              {examDocs.find(e => e.id === prefilledAssessmentId)?.filename || "ข้อสอบที่เลือก"}
            </span>
          </div>
          <button
            onClick={() => setPrefilledAssessmentId(null)}
            className="text-emerald-600 dark:text-emerald-400 hover:text-emerald-800 dark:hover:text-emerald-300 text-xs font-medium"
          >
            ยกเลิกการเชื่อมโยง
          </button>
        </div>
      )}
      <div className="grid grid-cols-12 gap-6 items-start">
        {/* ══════ Left Column (col-span-7): Merged Upload Form ══════ */}
        <div className="col-span-12 lg:col-span-7">
          <div className="bg-card border border-border rounded-2xl p-5 shadow-sm">
            <p className="text-xs font-bold text-muted-foreground uppercase tracking-wider mb-4">📤 อัพโหลดคะแนนสอบ</p>
            <input
              type="file"
              ref={scoreFileInputRef}
              onChange={handleScoreFileSelect}
              accept=".csv,.xlsx"
              className="hidden"
            />
            {/* 1. Dropzone */}
            <div
              onClick={() => scoreFileInputRef.current?.click()}
              className="border-2 border-dashed border-input hover:border-emerald-400 dark:hover:border-emerald-500 hover:bg-emerald-50/30 dark:hover:bg-emerald-950/20 rounded-2xl p-8 text-center cursor-pointer transition-all duration-300 group hover:shadow-lg mb-4"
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
                  <div className="w-14 h-14 bg-emerald-50 dark:bg-emerald-950/40 group-hover:bg-emerald-100 dark:group-hover:bg-emerald-900/40 rounded-2xl flex items-center justify-center mx-auto mb-3 transition-all group-hover:scale-110">
                    <Upload className="w-6 h-6 text-emerald-400" />
                  </div>
                  <p className="font-semibold text-gray-700 dark:text-foreground text-sm">ลากวางหรือคลิกอัพโหลด</p>
                  <p className="text-xs text-gray-400 dark:text-muted-foreground mt-1">.csv, .xlsx — สูงสุด 50 MB</p>
                </>
              )}
            </div>
            {/* Error / Success messages */}
            {scoreUploadError && (
              <div className="text-xs text-red-600 dark:text-red-400 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 rounded-lg px-3 py-2 mb-3">
                ⚠️ {scoreUploadError}
              </div>
            )}
            {scoreUploadSuccess && (
              <div className="text-xs text-emerald-600 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 rounded-lg px-3 py-2 mb-3">
                {scoreUploadSuccess}
              </div>
            )}
            {/* 2. ชื่อชุดคะแนน */}
            <div className="mb-3">
              <label className="block text-xs font-medium text-gray-600 dark:text-muted-foreground mb-1">ชื่อชุดคะแนน</label>
              <input
                type="text"
                value={scoreTitle}
                onChange={(e) => setScoreTitle(e.target.value)}
                placeholder={`เช่น คะแนนสอบ ${course.name} ${course.grade}/${course.semester}`}
                className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-400"
              />
            </div>
            {/* 3+4. ประเภทการสอบ | วันที่สอบ — same row */}
            <div className="flex flex-row gap-3 mb-3">
              <div className="flex-1">
                <label className="block text-xs font-medium text-gray-600 dark:text-muted-foreground mb-1">ประเภทการสอบ</label>
                <select
                  value={assessmentType}
                  onChange={(e) => setAssessmentType(e.target.value)}
                  className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-400"
                >
                  <option value="">-- เลือกประเภทการสอบ --</option>
                  {EXAM_TYPES.map(t => <option key={t} value={t}>{t}</option>)}
                </select>
              </div>
              <div className="flex-1">
                <label className="block text-xs font-medium text-gray-600 dark:text-muted-foreground mb-1">วันที่สอบ</label>
                <input
                  type="date"
                  value={examDate}
                  onChange={(e) => setExamDate(e.target.value)}
                  className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-400"
                />
              </div>
            </div>
            {/* 5. เลือกชุดข้อสอบ */}
            <div className="mb-3">
              <label className="block text-xs font-medium text-gray-600 dark:text-muted-foreground mb-1">เลือกชุดข้อสอบ (ตัวชี้วัด/Bloom)</label>
              <select
                value={selectedExamBatchId}
                onChange={(e) => setSelectedExamBatchId(e.target.value)}
                className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-400"
              >
                <option value="">-- ไม่เลือก (ไม่วิเคราะห์รายข้อ) --</option>
                {examBatchList.map((b) => (
                  <option key={b.id} value={b.id}>
                    {b.source_filename} ({b.total_items_extracted || (b.items?.length || 0)} ข้อ)
                  </option>
                ))}
              </select>
            </div>
            {/* 4. เลือกห้องเรียน */}
            <div className="mb-4">
              <label className="block text-xs font-medium text-gray-600 dark:text-muted-foreground mb-1">เลือกห้องเรียน</label>
              <select
                value={selectedClassroomId}
                onChange={(e) => setSelectedClassroomId(e.target.value)}
                className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-400"
              >
                <option value="">-- เลือกห้องเรียน --</option>
                {classroomList.map((cls) => (
                  <option key={cls.id} value={cls.id}>
                    {cls.name} ({cls.class_size || 0} คน)
                  </option>
                ))}
              </select>
            </div>
            {/* 6. ปุ่มอัปโหลดเพื่อตรวจสอบและสั่งวิเคราะห์ผลสัมฤทธิ์ */}
            <button
              onClick={handleScoreUpload}
              disabled={scoreUploading || scorePreviewLoading || !selectedClassroomId}
              className="w-full bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 disabled:cursor-not-allowed text-white font-semibold text-sm py-2.5 rounded-xl transition-all hover:scale-105 active:scale-95 shadow-md"
            >
              {scoreUploading || scorePreviewLoading ? "⏳ กำลังประมวลผล..." : "📤 อัปโหลดเพื่อตรวจสอบและสั่งวิเคราะห์ผลสัมฤทธิ์"}
            </button>
          </div>
        </div>

        {/* ══════ Right Column (col-span-5): Compact Report Cards ══════ */}
        <div className="col-span-12 lg:col-span-5">
          <div className="bg-card rounded-2xl border border-border p-4 space-y-3">
            <h3 className="text-sm font-bold text-foreground">📊 ผลวิเคราะห์และประสิทธิภาพชุดสอบประจำห้องเรียน</h3>

            {/* ── Historical Cards List ── */}
            <div className="pt-1">
              {reportCardLoading ? (
                <div className="text-center py-6 text-xs text-muted-foreground">กำลังโหลด...</div>
              ) : reportCardList.length === 0 ? (
                <div className="text-center py-6 text-xs text-muted-foreground">
                  ยังไม่มีรายงาน อัปโหลดคะแนนเพื่อสร้างรายงาน
                </div>
              ) : (
                <div className="space-y-2 max-h-[300px] overflow-y-auto">
                  {reportCardList.map((rc) => (
                    <div
                      key={rc.id}
                      className="border border-gray-200 dark:border-border rounded-xl p-2.5 hover:border-purple-300 dark:hover:border-purple-700 hover:bg-purple-50/20 dark:hover:bg-purple-950/20 transition-all cursor-pointer"
                      onClick={() => handleReportCardClick(rc.id)}
                    >
                      <div className="flex items-start justify-between mb-1">
                        <p className="text-xs font-semibold text-gray-700 dark:text-foreground truncate flex-1">{rc.title}</p>
                        <div className="flex items-center gap-1.5 shrink-0 ml-2">
                          <span className="text-xxs text-muted-foreground">
                            {rc.created_at ? new Date(rc.created_at).toLocaleDateString("th-TH", { day: "2-digit", month: "short" }) : ""}
                          </span>
                          <button
                            onClick={(e) => handleDeleteReportCard(e, rc.id, rc.title)}
                            className="p-1 rounded-lg text-gray-400 dark:text-muted-foreground hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-950/40 transition-colors"
                            title="ลบรายงาน"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                        </div>
                      </div>
                      <div className="flex items-center gap-2 text-xxs text-muted-foreground">
                        <span>👥 {rc.saved_count || 0}</span>
                        <span>📊 {typeof rc.mean === "number" ? rc.mean.toFixed(1) : "-"}</span>
                        <span>✅ {typeof rc.pass_rate === "number" ? rc.pass_rate.toFixed(0) : 0}%</span>
                        {rc.assessment_type && (
                          <span className="bg-indigo-50 dark:bg-indigo-950/40 text-indigo-600 dark:text-indigo-400 px-1.5 rounded font-medium">{rc.assessment_type}</span>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </>
  );
}
