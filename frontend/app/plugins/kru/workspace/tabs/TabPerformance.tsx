"use client";

import React, { useRef, useState, useEffect } from "react";
import { Upload, FileText, Loader2, Trash2, FileSpreadsheet, ChevronDown, ChevronRight, Info, Table } from "lucide-react";
import { EXAM_TYPES } from "@/lib/constants/exam-types";
import { ScorePasteGrid, type GridStudent, type GridItem } from "@/components/kru/upload/ScorePasteGrid";
import { kruApi } from "@/lib/kru-api";
import { keyring } from "@/lib/keyring";
import { importAesKey, aesGcmDecrypt } from "@/lib/encryption";
import { resolveStudentNumber, numericStudentNoComparator } from "@/lib/decryption-helper";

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
  /** P14-followup: teacher user id — used to look up the versioned keyring
   * for decrypting student names in the paste-grid roster. */
  teacherId?: string | null;
  /** P14-followup: callback to save scores from the paste grid.
   * `totalOnly` is true when the grid is in "คะแนนรวม" mode — the caller
   * should omit exam_batch_id so the backend doesn't map a single total
   * value onto question 1. */
  onSaveGridScores?: (scoresJson: string, totalOnly?: boolean) => Promise<void>;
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
    teacherId,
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
  // P14-followup v2: per-item vs total score entry mode for the grid.
  const [gridScoreMode, setGridScoreMode] = useState<"per_item" | "total">("per_item");

  // P14-followup v2: when the teacher clicks "กรอกคะแนน" on an exam card
  // (TabAssessment), prefilledAssessmentId is the exam *document* id.
  // Match it against examBatchList[].document_id to pre-select the
  // corresponding batch and auto-switch to grid mode so the teacher
  // lands directly in the per-question score table.
  useEffect(() => {
    if (!prefilledAssessmentId) return;
    const match = examBatchList.find((b: any) => b.document_id === prefilledAssessmentId);
    if (match) {
      setSelectedExamBatchId(match.id);
      setGridScoreMode("per_item");
      setEntryMode("grid");
    }
  }, [prefilledAssessmentId, examBatchList, setSelectedExamBatchId]);

  // Load classroom roster + exam batch items when grid mode is selected
  useEffect(() => {
    if (entryMode !== "grid") return;
    if (!selectedClassroomId || !encryptionKey) return;
    setGridLoading(true);
    setGridError(null);
    (async () => {
      try {
        // Fetch students for the selected classroom. The backend returns
        // { items: [...] } with encrypted_name only — decrypt client-side
        // using the versioned keyring so the grid shows real names.
        const studentsRes = await kruApi.getStudentsByClassroom(selectedClassroomId);
        const rawStudents: any[] = (studentsRes as any)?.data?.items || [];
        // Resolve the teacher's encryption key once (fallback to legacy).
        const tid = teacherId || "";
        const mapped: GridStudent[] = [];
        for (const s of rawStudents) {
          let name = "";
          if (s.encrypted_name) {
            try {
              const keyData = keyring.getKeyWithFallback(tid, s.encryption_key_version || 1);
              if (keyData?.key) {
                const cryptoKey = await importAesKey(keyData.key);
                const decrypted = await aesGcmDecrypt(s.encrypted_name, cryptoKey);
                if (decrypted) name = decrypted;
              }
            } catch {}
          }
          if (!name) {
            name = `นักเรียน (${s.anonymized_id || (s.id || "").slice(0, 8)})`;
          }
          // Decrypt the real student number (e.g. "10001") so the grid
          // can be sorted in the teacher's natural roster order and the
          // "เลขที่" column matches the template xlsx.
          const studentNo = await resolveStudentNumber(s, tid);
          mapped.push({
            id: s.id,
            anonymized_id: s.anonymized_id || "",
            student_no: studentNo,
            name,
          });
        }
        // Sort by real student number (1, 2, ..., 10, 11) — matches the
        // template xlsx and the students table.
        mapped.sort((a, b) => numericStudentNoComparator(a.student_no || "", b.student_no || ""));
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
  }, [entryMode, selectedClassroomId, selectedExamBatchId, encryptionKey, examBatchList, teacherId]);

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

      {/* ══════ Unified 7/5 grid: Left card (entry switcher + form/grid)
          | Right card (report cards). items-stretch keeps both cards the
          same height; in grid mode the ScorePasteGrid renders as a
          fixed full-screen overlay that covers both columns. */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-stretch">
        {/* ══════ Left Column (col-span-7): Entry card with in-header
            Tab Switcher (อัปโหลดไฟล์ / กรอกในตาราง) ══════ */}
        <div className="col-span-12 lg:col-span-7">
          <div className="bg-card border border-border rounded-2xl p-5 shadow-sm h-full flex flex-col">
            {/* Header: title + Tab Switcher */}
            <div className="flex items-center justify-between gap-2 mb-4 flex-wrap">
              <p className="text-xs font-bold text-muted-foreground uppercase tracking-wider">📤 นำเข้าคะแนน</p>
              <div className="flex gap-1 bg-muted/30 rounded-lg p-1" role="tablist" aria-label="โหมดนำเข้าคะแนน">
                <button
                  type="button"
                  role="tab"
                  aria-pressed={entryMode === "file"}
                  onClick={() => setEntryMode("file")}
                  className={`flex items-center justify-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-md transition-all ${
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
                  role="tab"
                  aria-pressed={entryMode === "grid"}
                  onClick={() => setEntryMode("grid")}
                  className={`flex items-center justify-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-md transition-all ${
                    entryMode === "grid"
                      ? "bg-card text-foreground shadow-sm"
                      : "text-muted-foreground hover:text-foreground"
                  }`}
                >
                  <Table className="w-3.5 h-3.5" />
                  กรอกในตาราง
                </button>
              </div>
            </div>

            <div className="flex-1 min-h-0">
        {entryMode === "grid" ? (
        /* ══════ Grid mode — full-screen modal overlay (ScorePasteGrid) ══════
            Report cards remain accessible in file mode (right column) so
            they are not duplicated here — the overlay would hide them. */
        <ScorePasteGrid
          classroomList={classroomList}
          examBatchList={examBatchList}
          selectedClassroomId={selectedClassroomId}
          onSelectClassroom={setSelectedClassroomId}
          selectedExamBatchId={selectedExamBatchId}
          onSelectExamBatch={setSelectedExamBatchId}
          scoreMode={gridScoreMode}
          onScoreModeChange={setGridScoreMode}
          students={gridStudents}
          items={gridItems}
          loading={gridLoading}
          error={gridError}
          hasKey={!!encryptionKey}
          onSave={(json) => onSaveGridScores?.(json, gridScoreMode === "total")}
          saving={gridSaving}
          onClose={() => {
            setEntryMode("file");
            setPrefilledAssessmentId(null);
          }}
        />
        ) : (
        <>
            {/* Classroom selector — file mode only (grid mode has its own
                dropdown inside ScorePasteGrid). */}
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
                    {cls.name} ({cls.student_count ?? cls.class_size ?? 0} คน)
                  </option>
                ))}
              </select>
            </div>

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

            {/* P14-followup: the general template download button was moved
                into "ตั้งค่าขั้นสูง" below (only useful when there is no
                linked exam batch). The recommended flow is the per-exam
                "แบบฟอร์มคะแนน" button on each exam card in the คลังข้อสอบ
                tab, which emits per-question columns + embedded metadata.
                This short pointer keeps teachers oriented without duplicating
                the button in the main flow. */}
            <div className="mb-4 flex items-center gap-1.5 text-xxs text-muted-foreground bg-muted/30 border border-border rounded-lg px-3 py-2">
              <span>💡 ดาวน์โหลดแบบฟอร์มที่ตรงตามชุดข้อสอบได้ที่แท็บ คลังข้อสอบ</span>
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

                    {/* General template download — only useful when there is
                        no linked exam batch (e.g. plain score/assignment
                        recording). Emits a single คะแนนรวม column with the
                        classroom roster. For per-question columns, use the
                        "แบบฟอร์มคะแนน" button on the exam card instead. */}
                    <div className="pt-2 border-t border-border">
                      <button
                        type="button"
                        onClick={handleDownloadTemplate}
                        disabled={templateDownloading || !selectedClassroomId}
                        aria-busy={templateDownloading}
                        className="w-full inline-flex items-center justify-center gap-2 bg-white dark:bg-card border border-emerald-300 dark:border-emerald-700 hover:bg-emerald-50 dark:hover:bg-emerald-950/30 disabled:opacity-50 disabled:cursor-not-allowed text-emerald-700 dark:text-emerald-400 font-medium text-xs py-2 rounded-lg transition-all"
                      >
                        {templateDownloading ? (
                          <>
                            <Loader2 className="w-3.5 h-3.5 animate-spin" />
                            กำลังสร้างแบบฟอร์ม...
                          </>
                        ) : (
                          <>
                            <FileSpreadsheet className="w-3.5 h-3.5" />
                            ดาวน์โหลดแบบฟอร์มทั่วไป (ไม่มีคอลัมน์รายข้อ)
                          </>
                        )}
                      </button>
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
            </div>
          </div>
        </div>

        {/* ══════ Right Column (col-span-5): Report Cards (4-row design) ══════ */}
        <div className="col-span-12 lg:col-span-5">
          <div className="bg-card rounded-2xl border border-border p-4 h-full flex flex-col">
            <h3 className="text-sm font-bold text-foreground mb-3 shrink-0">📊 ผลวิเคราะห์และประสิทธิภาพชุดสอบประจำห้องเรียน</h3>

            {/* ── Historical Cards List ── */}
            <div className="flex-1 min-h-0 overflow-y-auto">
              {reportCardLoading ? (
                <div className="text-center py-6 text-xs text-muted-foreground">กำลังโหลด...</div>
              ) : reportCardList.length === 0 ? (
                <div className="text-center py-6 text-xs text-muted-foreground">
                  ยังไม่มีรายงาน อัปโหลดคะแนนเพื่อสร้างรายงาน
                </div>
              ) : (
                <div className="space-y-2">
                  {reportCardList.map((rc) => {
                    const grp = rc.grouping || {};
                    const hi = grp.high || { count: 0, pct: 0 };
                    const md = grp.medium || { count: 0, pct: 0 };
                    const lo = grp.low || { count: 0, pct: 0 };
                    const cls = classroomList.find((c) => c.id === rc.classroom_id);
                    const size = cls?.student_count ?? cls?.class_size ?? 0;
                    const incomplete = size > 0 && (rc.saved_count || 0) < size;
                    const dateStr = rc.exam_date
                      ? new Date(rc.exam_date).toLocaleDateString("th-TH", { day: "2-digit", month: "short", year: "numeric" })
                      : rc.created_at
                        ? new Date(rc.created_at).toLocaleDateString("th-TH", { day: "2-digit", month: "short", year: "numeric" })
                        : "";
                    const roomYear = [rc.classroom_name, rc.academic_year].filter(Boolean).join(" · ");
                    const hasData = (rc.count ?? 0) > 0;
                    const fmt = (v: any) => (v === null || v === undefined || !hasData ? "-" : v);
                    return (
                    <div
                      key={rc.id}
                      className="border border-gray-200 dark:border-border rounded-xl p-2.5 hover:border-purple-300 dark:hover:border-purple-700 hover:bg-purple-50/20 dark:hover:bg-purple-950/20 transition-all cursor-pointer"
                      onClick={() => handleReportCardClick(rc.id)}
                    >
                      {/* Row 1: title + badges */}
                      <div className="flex items-center gap-1.5 mb-1.5 flex-wrap">
                        <p className="text-xs font-semibold text-gray-700 dark:text-foreground truncate flex-1 min-w-0" title={rc.title}>{rc.title}</p>
                        {roomYear && (
                          <span className="text-xxs bg-slate-100 dark:bg-slate-800/60 text-slate-600 dark:text-slate-300 px-1.5 py-0.5 rounded font-medium shrink-0">{roomYear}</span>
                        )}
                        {rc.assessment_type && (
                          <span className="text-xxs bg-indigo-50 dark:bg-indigo-950/40 text-indigo-600 dark:text-indigo-400 px-1.5 py-0.5 rounded font-medium shrink-0">{rc.assessment_type}</span>
                        )}
                      </div>

                      {/* Row 2: date + source filename */}
                      {(dateStr || rc.source_filename) && (
                        <div className="flex items-center gap-2 text-xxs text-muted-foreground mb-1.5 min-w-0">
                          {dateStr && <span className="shrink-0">📅 {dateStr}</span>}
                          {rc.source_filename && (
                            <span className="truncate" title={rc.source_filename}>📄 {rc.source_filename}</span>
                          )}
                        </div>
                      )}

                      {/* Row 3: stats + actions */}
                      <div className="flex items-center gap-1.5 text-xxs text-muted-foreground mb-1.5 flex-wrap">
                        <span className={incomplete ? "text-amber-600 dark:text-amber-400 font-medium" : ""}>
                          👥 {rc.saved_count || 0}{size ? `/${size}` : ""} คน
                        </span>
                        <span>📊 {typeof rc.mean === "number" && hasData ? rc.mean.toFixed(1) : "-"}</span>
                        <span>Max {fmt(rc.max)}</span>
                        <span>Min {fmt(rc.min)}</span>
                        <span>✅ {typeof rc.pass_rate === "number" && hasData ? rc.pass_rate.toFixed(0) : "-"}%</span>
                        <button
                          onClick={(e) => { e.stopPropagation(); handleReportCardClick(rc.id); }}
                          className="ml-auto inline-flex items-center gap-1 px-2 py-0.5 text-xxs font-medium rounded-md border border-emerald-300 dark:border-emerald-700 text-emerald-700 dark:text-emerald-400 hover:bg-emerald-50 dark:hover:bg-emerald-950/30 transition-colors shrink-0"
                          title="ดูผลวิเคราะห์"
                        >
                          📊 ดูผลวิเคราะห์
                        </button>
                        <button
                          onClick={(e) => handleDeleteReportCard(e, rc.id, rc.title)}
                          className="p-1 rounded-lg text-gray-400 dark:text-muted-foreground hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-950/40 transition-colors shrink-0"
                          title="ลบรายงาน"
                          aria-label="ลบรายงาน"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>

                      {/* Row 4: grouping stacked bar + legend */}
                      {hasData && (hi.pct > 0 || md.pct > 0 || lo.pct > 0) && (
                        <div className="space-y-1">
                          <div className="flex h-1.5 rounded overflow-hidden bg-muted/30">
                            {hi.pct > 0 && (
                              <div className="bg-emerald-500 min-w-[4px]" style={{ width: `${hi.pct}%` }} title={`เก่ง ${hi.count} คน (${hi.pct}%)`} />
                            )}
                            {md.pct > 0 && (
                              <div className="bg-amber-500 min-w-[4px]" style={{ width: `${md.pct}%` }} title={`กลาง ${md.count} คน (${md.pct}%)`} />
                            )}
                            {lo.pct > 0 && (
                              <div className="bg-red-500 min-w-[4px]" style={{ width: `${lo.pct}%` }} title={`อ่อน ${lo.count} คน (${lo.pct}%)`} />
                            )}
                          </div>
                          <div className="flex items-center gap-2 text-xxs text-muted-foreground">
                            <span className="text-emerald-600 dark:text-emerald-400">เก่ง {hi.count}</span>
                            <span className="text-amber-600 dark:text-amber-400">กลาง {md.count}</span>
                            <span className="text-red-600 dark:text-red-400">อ่อน {lo.count}</span>
                          </div>
                        </div>
                      )}
                    </div>
                    );
                  })}
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </>
  );
}
