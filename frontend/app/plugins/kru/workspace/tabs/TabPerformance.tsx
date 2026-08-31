"use client";

import React, { useRef, useState, useEffect } from "react";
import { Upload, FileText, Loader2, Trash2, FileSpreadsheet, Download, ChevronDown, ChevronRight, Info, Table } from "lucide-react";
import { EXAM_TYPES } from "@/lib/constants/exam-types";
import { ScorePasteGrid, type GridStudent, type GridItem } from "@/components/kru/upload/ScorePasteGrid";
import { kruApi } from "@/lib/kru-api";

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
  handleDownloadTemplate: () => void;
  templateDownloading: boolean;
  templateError: string | null;
  templateSuccess: string | null;
  /** P14-followup: metadata parsed from the uploaded template file's
   * "ข้อมูลแบบฟอร์ม" sheet. When present, the 5 manual fields are
   * auto-filled and shown as read-only chips instead of forcing the
   * teacher to re-enter them. */
  fileMetadata?: {
    classroom_id?: string;
    exam_batch_id?: string;
    title?: string;
    assessment_type?: string;
    exam_date?: string;
    exam_name?: string;
    total_items?: number | string;
    is_template_file?: boolean;
  } | null;
  /** P14-followup: encryption key for the paste-grid save call. */
  encryptionKey?: string;
  /** P14-followup: callback to save scores from the paste grid. */
  onSaveGridScores?: (scoresJson: string) => Promise<void>;
  /** P14-followup: saving state for the paste grid. */
  gridSaving?: boolean;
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
    handleDownloadTemplate,
    templateDownloading,
    templateError,
    templateSuccess,
    fileMetadata,
    encryptionKey,
    onSaveGridScores,
    gridSaving,
  } = props;

  // P14-followup: the 5 manual fields (ชื่อชุดคะแนน, ประเภทการสอบ,
  // วันที่สอบ, ชุดข้อสอบ, ห้องเรียน) are only shown when the uploaded
  // file is NOT a template file (i.e. no metadata was embedded). For
  // template files, the metadata is auto-filled by the parent and shown
  // as read-only chips above the upload button.
  const [showAdvancedFields, setShowAdvancedFields] = useState(false);
  const hasTemplateMetadata = !!(fileMetadata?.is_template_file);

  // P14-followup: paste-grid mode toggle + state
  const [entryMode, setEntryMode] = useState<"file" | "grid">("file");
  const [gridStudents, setGridStudents] = useState<GridStudent[]>([]);
  const [gridItems, setGridItems] = useState<GridItem[]>([]);
  const [gridLoading, setGridLoading] = useState(false);
  const [gridError, setGridError] = useState<string | null>(null);

  // Load classroom roster + exam batch items when grid mode is selected
  useEffect(() => {
    if (entryMode !== "grid") return;
    if (!selectedClassroomId || !encryptionKey) return;
    setGridLoading(true);
    setGridError(null);
    (async () => {
      try {
        // Fetch students for the selected classroom
        const studentsRes = await kruApi.getStudentsByClassroom(selectedClassroomId);
        const rawStudents = (studentsRes as any)?.data?.students || (studentsRes as any)?.data || [];
        const mapped: GridStudent[] = (Array.isArray(rawStudents) ? rawStudents : []).map((s: any) => ({
          id: s.id,
          anonymized_id: s.anonymized_id || "",
          name: s.name || s.display_name || `นักเรียน (${s.anonymized_id || s.id?.slice(0, 8)})`,
        }));
        setGridStudents(mapped);

        // Fetch exam batch items if an exam batch is selected
        if (selectedExamBatchId) {
          // The preview endpoint returns assessment_items, but we can
          // also get them from the exam-batch detail. Use the batch list
          // to find the batch and its items.
          const batch = examBatchList.find((b: any) => b.id === selectedExamBatchId);
          if (batch?.items && Array.isArray(batch.items)) {
            setGridItems(batch.items.map((it: any) => ({
              id: it.id,
              question_no: it.question_no || 0,
              title: it.title || `ข้อ ${it.question_no}`,
              max_points: it.max_points || 1.0,
            })));
          } else {
            setGridItems([]);
          }
        } else {
          setGridItems([]);
        }
      } catch (err: any) {
        setGridError(err?.response?.data?.detail || err.message || "โหลดรายชื่อนักเรียนไม่สำเร็จ");
      } finally {
        setGridLoading(false);
      }
    })();
  }, [entryMode, selectedClassroomId, selectedExamBatchId, encryptionKey, examBatchList]);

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

            {/* P14-followup: entry mode toggle — file upload vs paste grid */}
            <div className="flex gap-1 mb-4 bg-muted/30 rounded-lg p-1">
              <button
                type="button"
                onClick={() => setEntryMode("file")}
                className={`flex-1 flex items-center justify-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-md transition-all ${
                  entryMode === "file"
                    ? "bg-card text-foreground shadow-sm"
                    : "text-muted-foreground hover:text-foreground"
                }`}
              >
                <Upload className="w-3.5 h-3.5" />
                อัปโหลดไฟล์
              </button>
              <button
                type="button"
                onClick={() => setEntryMode("grid")}
                className={`flex-1 flex items-center justify-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-md transition-all ${
                  entryMode === "grid"
                    ? "bg-card text-foreground shadow-sm"
                    : "text-muted-foreground hover:text-foreground"
                }`}
              >
                <Table className="w-3.5 h-3.5" />
                กรอกในตาราง
              </button>
            </div>
            {entryMode === "file" && (
            <>
            <input
              id="score-file-input"
              type="file"
              ref={scoreFileInputRef}
              onChange={handleScoreFileSelect}
              accept=".csv,.xlsx"
              className="sr-only"
              aria-label="เลือกไฟล์คะแนนสอบ (.csv หรือ .xlsx)"
            />
            {/* 1. Dropzone — label wraps the hidden input so keyboard focus + Enter triggers the picker natively */}
            <label
              htmlFor="score-file-input"
              className="block border-2 border-dashed border-input hover:border-emerald-400 dark:hover:border-emerald-500 hover:bg-emerald-50/30 dark:hover:bg-emerald-950/20 rounded-2xl p-8 text-center cursor-pointer transition-all duration-300 group hover:shadow-lg mb-4 focus-within:ring-2 focus-within:ring-emerald-400 focus-within:border-emerald-400"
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
            </label>
            {/* Error / Success messages */}
            {scoreUploadError && (
              <div role="alert" className="text-xs text-red-600 dark:text-red-400 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 rounded-lg px-3 py-2 mb-3">
                ⚠️ {scoreUploadError}
              </div>
            )}
            {scoreUploadSuccess && (
              <div role="status" aria-live="polite" className="text-xs text-emerald-600 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 rounded-lg px-3 py-2 mb-3">
                {scoreUploadSuccess}
              </div>
            )}

            {/* P14-followup: when the uploaded file is a template file,
                metadata was parsed from the "ข้อมูลแบบฟอร์ม" sheet and
                auto-filled by the parent. Show it as read-only chips so
                the teacher sees what was recovered without re-entering. */}
            {hasTemplateMetadata && fileMetadata && (
              <div className="mb-4 bg-sky-50 dark:bg-sky-950/30 border border-sky-200 dark:border-sky-800 rounded-xl p-3">
                <div className="flex items-center gap-1.5 text-xs font-bold text-sky-700 dark:text-sky-300 mb-2">
                  <Info className="w-3.5 h-3.5" />
                  ข้อมูลจากไฟล์แบบฟอร์ม (อัตโนมัติ)
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {fileMetadata.exam_name && (
                    <span className="text-xxs bg-white dark:bg-card border border-sky-200 dark:border-sky-800 text-sky-700 dark:text-sky-300 rounded-full px-2 py-0.5">
                      ข้อสอบ: {fileMetadata.exam_name}
                    </span>
                  )}
                  {fileMetadata.total_items != null && fileMetadata.total_items !== "" && (
                    <span className="text-xxs bg-white dark:bg-card border border-sky-200 dark:border-sky-800 text-sky-700 dark:text-sky-300 rounded-full px-2 py-0.5">
                      {fileMetadata.total_items} ข้อ
                    </span>
                  )}
                  {fileMetadata.title && (
                    <span className="text-xxs bg-white dark:bg-card border border-sky-200 dark:border-sky-800 text-sky-700 dark:text-sky-300 rounded-full px-2 py-0.5">
                      ชื่อชุด: {fileMetadata.title}
                    </span>
                  )}
                  {fileMetadata.assessment_type && (
                    <span className="text-xxs bg-white dark:bg-card border border-sky-200 dark:border-sky-800 text-sky-700 dark:text-sky-300 rounded-full px-2 py-0.5">
                      ประเภท: {fileMetadata.assessment_type}
                    </span>
                  )}
                  {fileMetadata.exam_date && (
                    <span className="text-xxs bg-white dark:bg-card border border-sky-200 dark:border-sky-800 text-sky-700 dark:text-sky-300 rounded-full px-2 py-0.5">
                      วันที่: {fileMetadata.exam_date}
                    </span>
                  )}
                  {fileMetadata.classroom_id && classroomList.find(c => c.id === fileMetadata.classroom_id) && (
                    <span className="text-xxs bg-white dark:bg-card border border-sky-200 dark:border-sky-800 text-sky-700 dark:text-sky-300 rounded-full px-2 py-0.5">
                      ห้อง: {classroomList.find(c => c.id === fileMetadata.classroom_id)?.name}
                    </span>
                  )}
                </div>
              </div>
            )}

            {/* P14-followup: link to the exam card for per-exam template
                download. The main template download button stays here for
                backward compatibility but the recommended flow is to use
                the per-exam button in the คลังข้อสอบ tab. */}
            <div className="mb-4">
              <button
                type="button"
                onClick={handleDownloadTemplate}
                disabled={templateDownloading || !selectedClassroomId}
                aria-busy={templateDownloading}
                className="w-full inline-flex items-center justify-center gap-2 bg-white dark:bg-card border border-emerald-300 dark:border-emerald-700 hover:bg-emerald-50 dark:hover:bg-emerald-950/30 disabled:opacity-50 disabled:cursor-not-allowed text-emerald-700 dark:text-emerald-400 font-semibold text-sm py-2.5 rounded-xl transition-all"
              >
                {templateDownloading ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" />
                    กำลังสร้างแบบฟอร์ม...
                  </>
                ) : (
                  <>
                    <FileSpreadsheet className="w-4 h-4" />
                    ดาวน์โหลดแบบฟอร์ม (Excel)
                    <Download className="w-3.5 h-3.5 opacity-70" />
                  </>
                )}
              </button>
              <p className="text-xxs text-muted-foreground mt-1.5 leading-relaxed">
                💡 แนะนำ: ดาวน์โหลดแบบฟอร์มจากหน้าคลังข้อสอบ (ปุ่ม "แบบฟอร์มคะแนน" ในการ์ดข้อสอบ) เพื่อให้ได้ชื่อนักเรียนและจำนวนข้อที่ตรงกับชุดข้อสอบนั้นโดยอัตโนมัติ
              </p>
              {templateError && (
                <p role="alert" className="text-xs text-red-600 dark:text-red-400 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 rounded-lg px-3 py-2 mt-2">
                  ⚠️ {templateError}
                </p>
              )}
              {templateSuccess && (
                <p role="status" className="text-xs text-emerald-600 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 rounded-lg px-3 py-2 mt-2">
                  ✅ {templateSuccess}
                </p>
              )}
            </div>

            {/* P14-followup: classroom select stays in the main flow because
                it's needed for non-template files and for the template
                download button above. For template files it's auto-filled. */}
            <div className="mb-4">
              <label htmlFor="classroom-select" className="block text-xs font-medium text-gray-600 dark:text-muted-foreground mb-1">เลือกห้องเรียน</label>
              <select
                id="classroom-select"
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

            {/* P14-followup: the 5 manual fields are collapsed under
                "ตั้งค่าขั้นสูง" and only needed for non-template files
                (e.g. plain CSV). For template files, metadata is
                auto-filled from the Excel "ข้อมูลแบบฟอร์ม" sheet. */}
            {!hasTemplateMetadata && (
              <div className="mb-4">
                <button
                  type="button"
                  onClick={() => setShowAdvancedFields(s => !s)}
                  className="w-full flex items-center gap-1.5 text-xs font-medium text-muted-foreground hover:text-foreground transition-colors py-1"
                >
                  {showAdvancedFields ? <ChevronDown className="w-3.5 h-3.5" /> : <ChevronRight className="w-3.5 h-3.5" />}
                  ตั้งค่าขั้นสูง (สำหรับไฟล์ที่ไม่ใช่แบบฟอร์ม)
                </button>
                {showAdvancedFields && (
                  <div className="mt-2 space-y-3 pt-2 border-t border-border">
                    {/* ชื่อชุดคะแนน */}
                    <div>
                      <label htmlFor="score-title" className="block text-xs font-medium text-gray-600 dark:text-muted-foreground mb-1">ชื่อชุดคะแนน</label>
                      <input
                        id="score-title"
                        type="text"
                        value={scoreTitle}
                        onChange={(e) => setScoreTitle(e.target.value)}
                        placeholder={`เช่น คะแนนสอบ ${course.name} ${course.grade}/${course.semester}`}
                        className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-400"
                      />
                    </div>
                    {/* ประเภทการสอบ | วันที่สอบ — same row */}
                    <div className="flex flex-row gap-3">
                      <div className="flex-1">
                        <label htmlFor="assessment-type" className="block text-xs font-medium text-gray-600 dark:text-muted-foreground mb-1">ประเภทการสอบ</label>
                        <select
                          id="assessment-type"
                          value={assessmentType}
                          onChange={(e) => setAssessmentType(e.target.value)}
                          className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-400"
                        >
                          <option value="">-- เลือกประเภทการสอบ --</option>
                          {EXAM_TYPES.map(t => <option key={t} value={t}>{t}</option>)}
                        </select>
                      </div>
                      <div className="flex-1">
                        <label htmlFor="exam-date" className="block text-xs font-medium text-gray-600 dark:text-muted-foreground mb-1">วันที่สอบ</label>
                        <input
                          id="exam-date"
                          type="date"
                          value={examDate}
                          onChange={(e) => setExamDate(e.target.value)}
                          className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-400"
                        />
                      </div>
                    </div>
                    {/* เลือกชุดข้อสอบ */}
                    <div>
                      <label htmlFor="exam-batch" className="block text-xs font-medium text-gray-600 dark:text-muted-foreground mb-1">เลือกชุดข้อสอบ (ตัวชี้วัด/Bloom)</label>
                      <select
                        id="exam-batch"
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
                  </div>
                )}
              </div>
            )}

            {/* 6. ปุ่มอัปโหลดเพื่อตรวจสอบและสั่งวิเคราะห์ผลสัมฤทธิ์ */}
            <button
              onClick={handleScoreUpload}
              disabled={scoreUploading || scorePreviewLoading || !selectedClassroomId}
              className="w-full bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 disabled:cursor-not-allowed text-white font-semibold text-sm py-2.5 rounded-xl transition-all hover:scale-105 active:scale-95 shadow-md"
            >
              {scoreUploading || scorePreviewLoading ? "⏳ กำลังประมวลผล..." : "📤 อัปโหลดเพื่อตรวจสอบและสั่งวิเคราะห์ผลสัมฤทธิ์"}
            </button>
            </>
            )}

            {/* P14-followup: paste-grid mode — spreadsheet-like score entry */}
            {entryMode === "grid" && (
              <>
                {!selectedClassroomId ? (
                  <div className="text-center py-8 text-xs text-muted-foreground">
                    <Table className="w-8 h-8 mx-auto mb-2 opacity-40" />
                    เลือกห้องเรียนด้านล่างเพื่อเริ่มกรอกคะแนนในตาราง
                  </div>
                ) : !encryptionKey ? (
                  <div className="text-center py-8 text-xs text-muted-foreground">
                    <Info className="w-8 h-8 mx-auto mb-2 opacity-40" />
                    กรุณานำเข้า encryption key ก่อนใช้ตารางกรอกคะแนน
                  </div>
                ) : gridLoading ? (
                  <div className="flex items-center justify-center py-8 gap-2 text-xs text-muted-foreground">
                    <Loader2 className="w-4 h-4 animate-spin" />
                    กำลังโหลดรายชื่อนักเรียน...
                  </div>
                ) : gridError ? (
                  <div className="text-xs text-red-600 dark:text-red-400 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 rounded-lg px-3 py-2">
                    ⚠️ {gridError}
                  </div>
                ) : gridStudents.length === 0 ? (
                  <div className="text-center py-8 text-xs text-muted-foreground">
                    ห้องเรียนนี้ยังไม่มีนักเรียนในระบบ
                  </div>
                ) : (
                  <ScorePasteGrid
                    students={gridStudents}
                    items={gridItems}
                    onSave={onSaveGridScores || (() => {})}
                    saving={gridSaving}
                    classroomName={classroomList.find(c => c.id === selectedClassroomId)?.name}
                    examName={examBatchList.find((b: any) => b.id === selectedExamBatchId)?.source_filename}
                  />
                )}
              </>
            )}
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
