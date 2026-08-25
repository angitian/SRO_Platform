"use client";

import React, { useRef } from "react";
import { Upload, FileText, Loader2, X, Key, BarChart2, Eye, Trash2 } from "lucide-react";
import { kruApi, type AssessmentScanResponse } from "@/lib/kru-api";
import { EXAM_TYPES, getExamTitle } from "@/lib/constants/exam-types";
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
}

interface UploadedFile {
  id: string;
  filename: string;
  examName?: string;
  totalItems?: number;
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

type FieldSource = "exam" | "plan" | "course" | "manual";

export interface TabAssessmentProps {
  course: Course;
  examFile: File | null;
  examUploading: boolean;
  examUploadError: string | null;
  examUploadSuccess: string | null;
  examScanning: boolean;
  examScanResult: AssessmentScanResponse | null;
  examScanError: string | null;
  examType: string;
  setExamType: (v: string) => void;
  editedScanFields: Partial<AssessmentScanResponse>;
  setEditedScanFields: React.Dispatch<React.SetStateAction<Partial<AssessmentScanResponse>>>;
  fieldSources: Record<string, FieldSource>;
  setFieldSources: React.Dispatch<React.SetStateAction<Record<string, FieldSource>>>;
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
  documents: any[];
  examDocs: any[];
  setDocuments: React.Dispatch<React.SetStateAction<any[]>>;
  SUBJECT_OPTIONS: string[];
  GRADE_OPTIONS: string[];
  EXAM_SCAN_FIELDS: string[];
  renderSourceBadge: (field: string, value: any) => React.ReactNode;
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
  // P9: dataset consent
  onToggleConsent?: (docId: string, next: boolean) => void;
  examDatasetConsent?: boolean;
  setExamDatasetConsent?: (v: boolean) => void;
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
    examType,
    setExamType,
    editedScanFields,
    setEditedScanFields,
    fieldSources,
    setFieldSources,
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
    SUBJECT_OPTIONS,
    GRADE_OPTIONS,
    EXAM_SCAN_FIELDS,
    renderSourceBadge,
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
    onToggleConsent,
    examDatasetConsent = false,
    setExamDatasetConsent,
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

        {/* Wave 1 Scan Results — Editable SmartPreview */}
        {examScanning && (
          <div className="flex items-center gap-2 text-blue-600 dark:text-blue-400 bg-blue-50 dark:bg-blue-950/40 border border-blue-200 dark:border-blue-800 rounded-lg px-3 py-2.5 mb-3">
            <Loader2 className="w-4 h-4 animate-spin" />
            <span className="text-sm font-medium">กำลังสกัดข้อมูลเบื้องต้น (Wave 1)...</span>
          </div>
        )}
        {examScanError && !examScanning && (
          <div className="text-xs text-amber-700 dark:text-amber-300 bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 rounded-lg px-3 py-2 mb-3">
            ⚠️ สกัดข้อมูลเบื้องต้นไม่สำเร็จ: {examScanError}
          </div>
        )}
        {examScanResult && !examScanning && examScanResult.is_exam_file === false && (
          <div className="bg-amber-50 dark:bg-amber-950/40 border border-amber-300 dark:border-amber-700 rounded-lg px-3 py-2 text-xs text-amber-800 dark:text-amber-300 flex items-start gap-2 mb-2">
            <span className="shrink-0">⚠️</span>
            <span>ระบบตรวจพบว่าไฟล์นี้อาจ<strong>ไม่ใช่ข้อสอบ</strong> — กรุณาตรวจสอบก่อนอัปโหลด</span>
          </div>
        )}
        {examScanResult && !examScanning && (
          <div className="bg-violet-50 dark:bg-violet-950/40 border border-violet-200 dark:border-violet-800 rounded-xl p-4 mb-3 space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-violet-700 dark:text-violet-300">ข้อมูลที่สกัดได้เบื้องต้น (แก้ไขได้)</span>
              <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${
                examScanResult.wave_used === 2
                  ? "bg-blue-100 dark:bg-blue-950 text-blue-600 dark:text-blue-300"
                  : "bg-muted text-muted-foreground"
              }`}>
                {examScanResult.wave_used === 2 ? "Regex + LLM" : "Regex"}
              </span>
            </div>
            <div className="grid grid-cols-2 gap-2">
              <div>
                <div className="flex items-center justify-between mb-0.5">
                  <label className="block text-xs text-gray-500 dark:text-muted-foreground">สาระ</label>
                  {renderSourceBadge("subject_area", editedScanFields.subject_area)}
                </div>
                <select
                  value={editedScanFields.subject_area || ""}
                  onChange={(e) => { setEditedScanFields(prev => ({ ...prev, subject_area: e.target.value })); setFieldSources(prev => ({ ...prev, subject_area: "manual" })); }}
                  className="w-full border border-input bg-background text-foreground rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400"
                >
                  <option value="">-- เลือก --</option>
                  {SUBJECT_OPTIONS.map(s => <option key={s} value={s}>{s}</option>)}
                </select>
              </div>
              <div>
                <div className="flex items-center justify-between mb-0.5">
                  <label className="block text-xs text-gray-500 dark:text-muted-foreground">ระดับชั้น</label>
                  {renderSourceBadge("grade_label", editedScanFields.grade_label)}
                </div>
                <select
                  value={editedScanFields.grade_label || ""}
                  onChange={(e) => { setEditedScanFields(prev => ({ ...prev, grade_label: e.target.value })); setFieldSources(prev => ({ ...prev, grade_label: "manual" })); }}
                  className="w-full border border-input bg-background text-foreground rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400"
                >
                  <option value="">-- เลือก --</option>
                  {GRADE_OPTIONS.map(g => <option key={g} value={g}>{g}</option>)}
                </select>
              </div>
              <div className="col-span-2">
                <div className="flex items-center justify-between mb-0.5">
                  <label className="block text-xs text-gray-500 dark:text-muted-foreground">ชื่อข้อสอบ</label>
                  {renderSourceBadge("exam_title", editedScanFields.exam_title)}
                </div>
                <input
                  type="text"
                  value={editedScanFields.exam_title || ""}
                  onChange={(e) => { setEditedScanFields(prev => ({ ...prev, exam_title: e.target.value })); setFieldSources(prev => ({ ...prev, exam_title: "manual" })); }}
                  placeholder="ชื่อข้อสอบ"
                  className="w-full border border-input bg-background text-foreground rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400"
                />
              </div>
              <div>
                <div className="flex items-center justify-between mb-0.5">
                  <label className="block text-xs text-gray-500 dark:text-muted-foreground">จำนวนข้อ</label>
                  {renderSourceBadge("total_items", editedScanFields.total_items)}
                </div>
                <input
                  type="number"
                  value={editedScanFields.total_items ?? ""}
                  onChange={(e) => { setEditedScanFields(prev => ({ ...prev, total_items: parseInt(e.target.value) || 0 })); setFieldSources(prev => ({ ...prev, total_items: "manual" })); }}
                  className="w-full border border-input bg-background text-foreground rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400"
                />
              </div>
              <div>
                <div className="flex items-center justify-between mb-0.5">
                  <label className="block text-xs text-gray-500 dark:text-muted-foreground">ภาคเรียน</label>
                  {renderSourceBadge("semester", editedScanFields.semester)}
                </div>
                <select
                  value={editedScanFields.semester || ""}
                  onChange={(e) => { setEditedScanFields(prev => ({ ...prev, semester: e.target.value })); setFieldSources(prev => ({ ...prev, semester: "manual" })); }}
                  className="w-full border border-input bg-background text-foreground rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400"
                >
                  <option value="">-- เลือก --</option>
                  <option value="1">ภาคเรียนที่ 1</option>
                  <option value="2">ภาคเรียนที่ 2</option>
                </select>
              </div>
              <div className="col-span-2">
                <div className="flex items-center justify-between mb-0.5">
                  <label className="block text-xs text-gray-500 dark:text-muted-foreground">ปีการศึกษา</label>
                  {renderSourceBadge("academic_year", editedScanFields.academic_year)}
                </div>
                <input
                  type="text"
                  value={editedScanFields.academic_year || ""}
                  onChange={(e) => { setEditedScanFields(prev => ({ ...prev, academic_year: e.target.value })); setFieldSources(prev => ({ ...prev, academic_year: "manual" })); }}
                  placeholder="เช่น 2567"
                  className="w-full border border-input bg-background text-foreground rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400"
                />
              </div>
            </div>
            <div className="flex items-center justify-between text-xs">
              <span className="text-gray-500 dark:text-muted-foreground">
                ความมั่นใจ: {Math.round(examScanResult.overall_confidence * 100)}%
              </span>
              {(() => {
                const stillMissing = examScanResult.missing_fields
                  .filter((field: string) => EXAM_SCAN_FIELDS.includes(field))
                  .filter((field: string) => {
                    const val = (editedScanFields as any)[field];
                    return !val || val === "" || val === null;
                  });
                return stillMissing.length > 0 ? (
                  <span className="text-amber-600">ขาด: {stillMissing.join(", ")}</span>
                ) : null;
              })()}
            </div>
          </div>
        )}

        {/* Wave 2 analysis status */}
        {wave2Loading && (
          <div className="text-xs text-violet-700 dark:text-violet-300 bg-violet-50 dark:bg-violet-950/40 border border-violet-200 dark:border-violet-800 rounded-lg px-3 py-2 flex items-center gap-2">
            <span className="inline-block w-3 h-3 border-2 border-violet-500 border-t-transparent rounded-full animate-spin" />
            กำลังวิเคราะห์ Wave 2: สกัดรายข้อสอบ + วิเคราะห์ความครอบคลุม OBEC...
          </div>
        )}
        {wave2Error && (
          <div className="text-xs text-red-600 dark:text-red-400 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 rounded-lg px-3 py-2">
            ⚠️ Wave 2: {wave2Error}
          </div>
        )}
        {wave2Result && !wave2Loading && wave2Result.exam_items !== undefined && (
          <div className="text-xs text-emerald-700 dark:text-emerald-300 bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 rounded-lg px-3 py-2 space-y-1">
            <div>
              ✅ Wave 2 สำเร็จ: สกัดได้ {wave2Result.exam_items?.length ?? 0} ข้อ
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

          {/* Form inputs */}
          <div>
            <label className="block text-xs font-medium text-gray-600 dark:text-muted-foreground mb-1">ประเภทการสอบ</label>
            <select
              value={examType}
              onChange={(e) => setExamType(e.target.value)}
              className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400"
            >
              <option value="">-- เลือกประเภท --</option>
              {EXAM_TYPES.map(t => <option key={t} value={t}>{t}</option>)}
            </select>
          </div>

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

          {/* Upload button */}
          <button
            onClick={handleExamUpload}
            disabled={examUploading || !examFile || !linkedPlanId}
            className="w-full bg-blue-600 hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed text-white font-semibold text-sm py-2.5 rounded-xl transition-all hover:scale-105 active:scale-95 shadow-md"
          >
            {examUploading ? "⏳ กำลังอัปโหลด..." : "📤 อัพโหลด"}
          </button>
          {!linkedPlanId && (
            <p className="text-xs text-amber-600 dark:text-amber-400 text-center">
              ⚠️ กรุณาเลือกแผนการสอนก่อนอัปโหลดและสกัดข้อสอบ
            </p>
          )}
        </div>
      </div>

      {/* ── Right Column (lg:col-span-7): Smart Datatable ── */}
      <div className="lg:col-span-7 bg-card border border-border rounded-xl p-5 shadow-sm text-card-foreground">
        <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
          <p className="text-xs font-bold text-muted-foreground uppercase tracking-wider">📊 คลังข้อสอบ</p>
          <div className="flex items-center gap-3 text-xs-minus text-muted-foreground font-medium">
            <span className="flex items-center gap-1"><Eye className="w-3.5 h-3.5" /> ตรวจ/ดูข้อมูล</span>
            <span className="flex items-center gap-1"><Key className="w-3.5 h-3.5" /> บันทึกเฉลย</span>
            <span className="flex items-center gap-1"><BarChart2 className="w-3.5 h-3.5" /> นำเข้าคะแนน</span>
            <span className="flex items-center gap-1"><Trash2 className="w-3.5 h-3.5" /> ลบ</span>
          </div>
        </div>
        {examDocs.length === 0 ? (
          <div className="text-center py-12 text-muted-foreground text-sm">
            <FileText className="w-10 h-10 mx-auto mb-2 opacity-40" />
            ยังไม่มีข้อสอบในคลัง
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-border bg-muted/40">
                  <th className="text-left py-2 px-3 text-xs font-bold text-muted-foreground">ชื่อชุดข้อสอบ</th>
                  <th className="text-left py-2 px-3 text-xs font-bold text-muted-foreground whitespace-nowrap">วันที่บันทึก</th>
                  <th className="text-center py-2 px-3 text-xs font-bold text-muted-foreground">สถานะ</th>
                  <th className="text-center py-2 px-3 text-xs font-bold text-muted-foreground whitespace-nowrap">AI Dataset</th>
                  <th className="text-right py-2 px-3 text-xs font-bold text-muted-foreground">การจัดการ</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {examDocs.map((item) => {
                  const scanData = (() => {
                    try { return JSON.parse(localStorage.getItem(`examScan_${item.id}`) || "null"); }
                    catch { return null; }
                  })();
                  return (
                    <tr key={item.id} className="hover:bg-muted/30 transition-colors">
                      <td className="py-3 px-3">
                        <div className="flex items-center gap-2">
                          <FileText className="w-4 h-4 text-muted-foreground shrink-0" />
                          <div className="min-w-0">
                            <p className="text-sm font-medium text-foreground truncate">{getExamTitle(item, scanData?.exam_title || scanData?.examName) || item.filename}</p>
                            <div className="flex items-center gap-1.5 text-xs text-muted-foreground mt-0.5">
                              {(scanData?.examType || item.examType) && <span>{scanData?.examType || item.examType}</span>}
                              {(scanData?.examType || item.examType) && <span>·</span>}
                              <span>
                                {((item.totalItems && item.totalItems > 0 ? item.totalItems : null) ?? scanData?.total_items ?? "—")} ข้อ
                              </span>
                            </div>
                          </div>
                        </div>
                      </td>
                      <td className="py-3 px-3 text-xs text-muted-foreground whitespace-nowrap">{item.uploadTime}</td>
                      <td className="text-center py-3 px-3">{getStatusBadge(item.status)}</td>
                      <td className="text-center py-3 px-3">
                        {/* P9: per-exam dataset consent toggle */}
                        {onToggleConsent ? (
                          <DatasetConsentToggle
                            checked={!!item.consent_for_training}
                            onChange={(next) => onToggleConsent(item.id, next)}
                            compact
                          />
                        ) : (
                          <span className="text-xs text-muted-foreground">—</span>
                        )}
                      </td>
                      <td className="py-3 px-3">
                        <div className="flex items-center justify-end gap-1.5">
                          <button
                            onClick={async () => {
                              const planId = item.linkedPlanId || undefined;
                              const docId = item.id;
                              try {
                                const assRes = await kruApi.getAssessmentItems(planId, docId);
                                const dbItems = (assRes as any)?.data?.items || [];
                                setPreviewQuestions(dbItems);
                                setEditedMetadata((prev: any) => ({
                                  ...prev,
                                  exam_title: getExamTitle(item) || item.filename || ""
                                }));
                                setIsPreviewOpen(true);
                              } catch (err) {
                                console.warn("Failed to load preview items:", err);
                              }
                            }}
                            className="px-2 py-1.5 bg-blue-50 dark:bg-blue-950/40 hover:bg-blue-100 dark:hover:bg-blue-900/40 text-blue-700 dark:text-blue-300 text-xs-minus font-bold rounded-lg transition-all border border-blue-200 dark:border-blue-800 flex items-center gap-1 shrink-0 whitespace-nowrap"
                            title="พรีวิวข้อสอบ"
                          >
                            <Eye className="w-3.5 h-3.5" />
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
                            className="p-2 bg-muted hover:bg-accent text-muted-foreground rounded-lg transition-all"
                            title="ตรวจ/ดูข้อมูล"
                          >
                            <Eye className="w-4 h-4" />
                          </button>
                          <button
                            onClick={() => {
                              setAnswerKeyExamId(item.id);
                              setAnswerKeyMap({});
                              setAnswerKeySaved(false);
                              setActiveMode("answer_key");
                            }}
                            className="p-2 bg-amber-100 dark:bg-amber-950/40 hover:bg-amber-200 dark:hover:bg-amber-900/40 text-amber-700 dark:text-amber-300 rounded-lg transition-all"
                            title="บันทึกเฉลย"
                          >
                            <Key className="w-4 h-4" />
                          </button>
                          <button
                            onClick={() => {
                              setPrefilledAssessmentId(item.id);
                              setSelectedExamCheckboxes([item.id]);
                              setActiveMode("performance");
                            }}
                            className="p-2 bg-emerald-100 dark:bg-emerald-950/40 hover:bg-emerald-200 dark:hover:bg-emerald-900/40 text-emerald-700 dark:text-emerald-300 rounded-lg transition-all"
                            title="นำเข้าคะแนน"
                          >
                            <BarChart2 className="w-4 h-4" />
                          </button>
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
                            className="p-2 bg-red-50 dark:bg-red-950/40 hover:bg-red-100 dark:hover:bg-red-900/40 text-red-600 dark:text-red-400 rounded-lg transition-all"
                            title="ลบ"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </div>
                      </td>
                    </tr>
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
