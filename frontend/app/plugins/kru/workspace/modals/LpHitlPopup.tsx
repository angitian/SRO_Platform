"use client";

import React, { useState } from "react";
import { FileText, X, Loader2, Plus, Trash2 } from "lucide-react";
import { TextRenderer } from "@/components/kru/viewers/TextRenderer";
import { SUBJECT_TH, GRADE_MAP } from "@/lib/constants/kru-education";
import { kruApi } from "@/lib/kru-api";
import { LessonPlanSectionEditor } from "@/components/kru/modals/LessonPlanSectionEditor";
import OBECSelector, { type OBECSelection } from "@/components/kru/upload/OBECSelector";

export interface LpHitlPopupProps {
  lpPopupId: string | null;
  lpPopupData: any;
  lpObjectives: any[];
  lpAssessments: any[];
  lpIndicatorDetails?: any[];
  lpLoading: boolean;
  lpVerifying: boolean;
  lpReExtracting: boolean;
  lpActiveTab: "metadata" | "content" | "original";
  lpExtractedText: string | null;
  lpExtractedFilename: string | null;
  lpExtractedTextLoading: boolean;
  lpTokenIn: number | null;
  lpTokenOut: number | null;
  lpCostThb: number | null;
  // P12f F7/F8: surface structured-fetch errors and per-section fallback
  // so the popup can show a retry banner instead of an infinite spinner.
  lpLoadError?: boolean;
  lpSectionFallback?: { objectives: boolean; assessments: boolean };
  onLpReload?: () => void;
  courseYear?: string;
  courseSemester?: string;
  courseSubject?: string;
  courseGrade?: string;
  closeLpPopup: () => void;
  handleLpTabSwitch: (tab: "metadata" | "content" | "original") => void;
  handleVerifyLessonPlan: () => void;
  handleReExtract: () => void;
  BLOOM_LEVELS: Record<string, string>;
  ASSESSMENT_TYPES: Record<string, string>;
  TOOL_TYPES: Record<string, string>;
  onLessonPlanUpdated?: () => void;
}

/** Reverse lookup: grade_level (int) → Thai grade label (e.g., 5 → "ป.5", 10 → "ม.4"). */
const GRADE_LEVEL_TO_LABEL: Record<number, string> = (() => {
  const m: Record<number, string> = {};
  for (const [label, info] of Object.entries(GRADE_MAP)) {
    m[info.grade_level] = label;
  }
  return m;
})();

export function LpHitlPopup(props: LpHitlPopupProps) {
  if (!props.lpPopupId || !props.lpPopupData) return null;
  return <LpHitlPopupContent {...props} />;
}

function LpHitlPopupContent(props: LpHitlPopupProps) {
  const {
    lpPopupId,
    lpPopupData,
    lpObjectives,
    lpAssessments,
    lpIndicatorDetails,
    lpLoading,
    lpVerifying,
    lpReExtracting,
    lpActiveTab,
    lpExtractedText,
    lpExtractedFilename,
    lpExtractedTextLoading,
    lpTokenIn,
    lpTokenOut,
    lpCostThb,
    lpLoadError,
    lpSectionFallback,
    onLpReload,
    courseYear,
    courseSemester,
    courseSubject,
    courseGrade,
    closeLpPopup,
    handleLpTabSwitch,
    handleVerifyLessonPlan,
    handleReExtract,
    BLOOM_LEVELS,
    ASSESSMENT_TYPES,
    TOOL_TYPES,
    onLessonPlanUpdated,
  } = props;

  // ── Helpers ──
  const safeEnumValue = (val: any, fallback: string): string => {
    if (val === null || val === undefined) return fallback;
    if (typeof val === "object") {
      return String(val.value || val.name || fallback).toLowerCase().trim();
    }
    return String(val).toLowerCase().trim();
  };

  // ── Edit Mode State ──
  const [isEditing, setIsEditing] = useState(false);
  const [saving, setSaving] = useState(false);
  const [editData, setEditData] = useState<any>({});
  const [editObjectives, setEditObjectives] = useState<any[]>([]);
  const [editAssessments, setEditAssessments] = useState<any[]>([]);
  const [editSections, setEditSections] = useState<any[]>([]);
  const [finalizing, setFinalizing] = useState(false);
  const [newTagInput, setNewTagInput] = useState<Record<string, string>>({});
  // P11: OBEC edit selection synced to/from editData.obec_* fields
  const [obecEditSelection, setObecEditSelection] = useState<OBECSelection>({
    strandName: "", curriculumYear: 2560, standardCode: "", indicatorIds: [],
  });

  const handleStartEdit = () => {
    // P11: stay on the current tab — no forced switch to "summary".
    setEditData({
      title: lpPopupData.title || "",
      description: lpPopupData.description || "",
      unit_number: lpPopupData.unit_number ?? null,
      unit_title: lpPopupData.unit_title || "",
      lesson_number: lpPopupData.lesson_number ?? null,
      duration_minutes: lpPopupData.duration_minutes ?? null,
      teaching_methods: [...(lpPopupData.teaching_methods || [])],
      teaching_materials: [...(lpPopupData.teaching_materials || [])],
      resources_needed: [...(lpPopupData.resources_needed || [])],
      homework_assignment: lpPopupData.homework_assignment || "",
      subject_area: lpPopupData.subject_area || "",
      grade_level: lpPopupData.grade_level ?? null,
      obec_strand_name: lpPopupData.obec_strand_name || "",
      obec_standard_codes: [...(lpPopupData.obec_standard_codes || [])],
      obec_indicator_ids: [...(lpPopupData.obec_indicator_ids || [])],
      obec_curriculum_year: lpPopupData.obec_curriculum_year ?? 2560,
    });
    setEditObjectives(
      lpObjectives.map((o: any) => ({
        id: o.id || undefined,
        title: o.title || o.description || "",
        description: o.description || "",
        bloom_taxonomy_level: safeEnumValue(o.bloom_taxonomy_level, "understand"),
        difficulty_level: o.difficulty_level ?? null,
      }))
    );
    setEditAssessments(
      lpAssessments.map((a: any) => ({
        id: a.id || undefined,
        title: a.title || a.question_text || "",
        assessment_type: safeEnumValue(a.assessment_type, "formative"),
        question_type: a.question_type || undefined,
        max_points: a.max_points ?? 1.0,
      }))
    );
    setEditSections(Array.isArray(lpPopupData.sections) ? lpPopupData.sections : []);
    setNewTagInput({});
    // Sync OBEC edit selection from lpPopupData
    setObecEditSelection({
      strandName: lpPopupData.obec_strand_name || "",
      curriculumYear: lpPopupData.obec_curriculum_year ?? 2560,
      standardCode: lpPopupData.obec_standard_codes?.[0] || "",
      indicatorIds: [...(lpPopupData.obec_indicator_ids || [])],
    });
    setIsEditing(true);
  };

  const handleCancelEdit = () => {
    setIsEditing(false);
    setEditData({});
    setEditObjectives([]);
    setEditAssessments([]);
    setEditSections([]);
    setNewTagInput({});
  };

  const handleSaveSections = async (sections: any[]) => {
    if (!lpPopupId) return;
    await kruApi.updateLessonPlan(lpPopupId, { sections });
    setEditSections(sections);
    if (onLessonPlanUpdated) onLessonPlanUpdated();
  };

  const handleFinalizeReview = async () => {
    if (!lpPopupId) return;
    setFinalizing(true);
    try {
      await kruApi.finalizeLessonPlan(lpPopupId, "verified");
      if (onLessonPlanUpdated) onLessonPlanUpdated();
      setIsEditing(false);
    } catch (err: any) {
      console.error("Failed to finalize lesson plan review:", err);
      alert(err?.response?.data?.detail || "ยืนยันการตรวจสอบไม่สำเร็จ");
    } finally {
      setFinalizing(false);
    }
  };

  const handleSave = async () => {
    if (!lpPopupId) return;
    setSaving(true);
    try {
      // P11: sync OBEC selection back to editData before save
      const mergedEditData = {
        ...editData,
        obec_strand_name: obecEditSelection.strandName,
        obec_standard_codes: obecEditSelection.standardCode ? [obecEditSelection.standardCode] : [],
        obec_indicator_ids: obecEditSelection.indicatorIds,
        obec_curriculum_year: obecEditSelection.curriculumYear,
      };
      await kruApi.updateLessonPlan(lpPopupId, {
        ...mergedEditData,
        objectives: editObjectives,
        assessments: editAssessments,
        sections: editSections,
      });
      setIsEditing(false);
      setEditData({});
      setEditObjectives([]);
      setEditAssessments([]);
      setEditSections([]);
      setNewTagInput({});
      // Trigger parent refresh
      if (onLessonPlanUpdated) {
        onLessonPlanUpdated();
      }
    } catch (err: any) {
      console.error("Failed to save lesson plan:", err);
      alert(err?.response?.data?.detail || "บันทึกการแก้ไขไม่สำเร็จ");
    } finally {
      setSaving(false);
    }
  };

  // ── Tag helpers ──
  const addTag = (field: "teaching_methods" | "teaching_materials" | "resources_needed") => {
    const val = (newTagInput[field] || "").trim();
    if (!val) return;
    setEditData((prev: any) => ({
      ...prev,
      [field]: [...(prev[field] || []), val],
    }));
    setNewTagInput((prev) => ({ ...prev, [field]: "" }));
  };

  const removeTag = (field: "teaching_methods" | "teaching_materials" | "resources_needed", idx: number) => {
    setEditData((prev: any) => ({
      ...prev,
      [field]: (prev[field] || []).filter((_: any, i: number) => i !== idx),
    }));
  };

  // ── Objective helpers ──
  const addObjective = () => {
    setEditObjectives((prev) => [
      ...prev,
      { title: "", description: "", bloom_taxonomy_level: "understand", difficulty_level: null },
    ]);
  };

  const removeObjective = (idx: number) => {
    setEditObjectives((prev) => prev.filter((_: any, i: number) => i !== idx));
  };

  const updateObjective = (idx: number, field: string, value: any) => {
    setEditObjectives((prev) =>
      prev.map((o: any, i: number) => (i === idx ? { ...o, [field]: value } : o))
    );
  };

  // ── Assessment helpers ──
  const addAssessment = () => {
    setEditAssessments((prev) => [
      ...prev,
      { title: "", assessment_type: "formative", question_type: undefined, max_points: 1.0 },
    ]);
  };

  const removeAssessment = (idx: number) => {
    setEditAssessments((prev) => prev.filter((_: any, i: number) => i !== idx));
  };

  const updateAssessment = (idx: number, field: string, value: any) => {
    setEditAssessments((prev) =>
      prev.map((a: any, i: number) => (i === idx ? { ...a, [field]: value } : a))
    );
  };

  const inputCls = "w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-purple-400";
  const labelCls = "block text-xs font-medium text-muted-foreground mb-1";

  // ── Derived: grade label for OBECSelector (reverse from grade_level int) ──
  const editGradeLabel = editData.grade_level ? GRADE_LEVEL_TO_LABEL[editData.grade_level] || courseGrade || "" : courseGrade || "";
  const editSubjectThai = editData.subject_area ? (SUBJECT_TH[editData.subject_area] || editData.subject_area) : (courseSubject ? (SUBJECT_TH[courseSubject] || courseSubject) : "");

  // P11: error states — extraction completed but missing key fields
  const isCompleted = lpPopupData.processing_status === "completed" || lpPopupData.processing_status === "extracted";
  // P12: processing/pending — show "กำลังวิเคราะห์" state, disable edit/verify
  const isProcessing = lpPopupData.processing_status === "pending" || lpPopupData.processing_status === "processing";
  const extractionError = lpPopupData.extraction_error;

  // P12d: gate "รอยืนยัน" on actual data presence (counts from list response),
  // not just status/error — prevents showing "รอยืนยัน" before both
  // objectives and assessments are persisted.
  const objCount = lpPopupData?.objective_count ?? 0;
  const assessCount = lpPopupData?.assessment_count ?? 0;
  const hasFullData = objCount > 0 && assessCount > 0;
  const isReviewReady = isCompleted && hasFullData && !extractionError;

  // "ยังไม่มี" = DB truly empty (count=0). "กำลังโหลด" = DB has rows but
  // structured fetch hasn't populated state yet (race during auto-refresh).
  // "โหลดไม่สำเร็จ" = DB has rows (count>0) but the structured fetch
  // retried N times and kept coming back empty (lpSectionFallback) — show
  // a retry button instead of an infinite spinner (P12f F7/F8).
  const objFallback = !!lpSectionFallback?.objectives;
  const assessFallback = !!lpSectionFallback?.assessments;
  const hasNoObjectives = !lpLoading && lpObjectives.length === 0 && objCount === 0 && !lpPopupData.learning_objectives_text && !lpPopupData.description;
  const hasNoAssessments = lpAssessments.length === 0 && assessCount === 0;
  const objectivesPending = !lpLoading && lpObjectives.length === 0 && objCount > 0 && !objFallback;
  const assessmentsPending = !lpLoading && lpAssessments.length === 0 && assessCount > 0 && !assessFallback;
  const hasNoLessonDetails = !lpPopupData.teaching_methods?.length && !lpPopupData.teaching_materials?.length && !lpPopupData.resources_needed?.length;
  const hasNoObec = !lpPopupData.obec_strand_name && (!lpPopupData.obec_indicator_ids || lpPopupData.obec_indicator_ids.length === 0);

  return (
    <div
      className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4"
      onClick={closeLpPopup}
      role="dialog"
      aria-modal="true"
      aria-labelledby="lp-hitl-title"
    >
      <div className="bg-card rounded-2xl shadow-2xl w-full max-w-2xl mx-4 max-h-[90vh] overflow-hidden flex flex-col" onClick={e => e.stopPropagation()}>
        <div className="p-6 pb-0 shrink-0">
          <div className="flex items-center justify-between mb-5">
            <h2 id="lp-hitl-title" className="text-base font-bold text-foreground flex items-center gap-2">
              <FileText className="w-5 h-5 text-muted-foreground" aria-hidden />
              {isEditing ? (
                <input
                  type="text"
                  value={editData.title || ""}
                  onChange={(e) => setEditData((prev: any) => ({ ...prev, title: e.target.value }))}
                  className="text-base font-bold text-foreground bg-transparent border-b border-border focus:outline-none focus:border-purple-500 flex-1"
                  aria-label="ชื่อแผนการสอน"
                />
              ) : (
                lpPopupData.title
              )}
            </h2>
            <button onClick={closeLpPopup} className="text-muted-foreground hover:text-foreground" aria-label="ปิดหน้าต่าง"><X className="w-5 h-5" /></button>
          </div>

          {/* Status badge */}
          <div className="mb-4 flex flex-wrap items-center gap-2">
            <span className={`inline-flex items-center gap-1 px-3 py-1 rounded-full text-xs font-medium border ${
              lpPopupData.processing_status === "verified"
                ? "bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300 border-emerald-200 dark:border-emerald-800"
                : isReviewReady
                ? "bg-blue-100 dark:bg-blue-950 text-blue-700 dark:text-blue-300 border-blue-200 dark:border-blue-800"
                : isCompleted
                ? "bg-amber-100 dark:bg-amber-950 text-amber-700 dark:text-amber-300 border-amber-200 dark:border-amber-800"
                : "bg-amber-100 dark:bg-amber-950 text-amber-700 dark:text-amber-300 border-amber-200 dark:border-amber-800 animate-pulse"
            }`}>
              {lpPopupData.processing_status === "verified" ? "✅ ยืนยันแล้ว"
                : isReviewReady ? "🔍 รอยืนยัน"
                : isCompleted ? "⚠️ สกัดไม่ครบ"
                : "⏳ กำลังวิเคราะห์"}
            </span>
            {/* Provenance badge — P12: single full extraction (no wave-1 preview). */}
            {lpPopupData.processing_status === "completed" && (
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-purple-50 dark:bg-purple-950/40 text-purple-600 dark:text-purple-300 border border-purple-200 dark:border-purple-800">
                🤖 สกัดด้วย AI ครั้งเดียว
              </span>
            )}
          </div>

          {/* P11: 3-tab bar — metadata / content / original */}
          <div className="flex gap-1 mb-4 border-b border-border">
            <button
              onClick={() => handleLpTabSwitch("metadata")}
              className={`px-4 py-2 text-sm font-medium rounded-t-lg transition-all ${
                lpActiveTab === "metadata"
                  ? "bg-purple-50 dark:bg-purple-950/40 text-purple-700 dark:text-purple-300 border-b-2 border-purple-500"
                  : "text-muted-foreground hover:text-foreground hover:bg-muted/30"
              }`}
            >
              📋 เมทาดาทา
            </button>
            <button
              onClick={() => handleLpTabSwitch("content")}
              className={`px-4 py-2 text-sm font-medium rounded-t-lg transition-all ${
                lpActiveTab === "content"
                  ? "bg-purple-50 dark:bg-purple-950/40 text-purple-700 dark:text-purple-300 border-b-2 border-purple-500"
                  : "text-muted-foreground hover:text-foreground hover:bg-muted/30"
              }`}
            >
              📚 เนื้อหาแผน
            </button>
            <button
              onClick={() => handleLpTabSwitch("original")}
              className={`px-4 py-2 text-sm font-medium rounded-t-lg transition-all ${
                lpActiveTab === "original"
                  ? "bg-purple-50 dark:bg-purple-950/40 text-purple-700 dark:text-purple-300 border-b-2 border-purple-500"
                  : "text-muted-foreground hover:text-foreground hover:bg-muted/30"
              }`}
            >
              📄 เอกสารต้นฉบับ
            </button>
          </div>
        </div>

        <div className="flex-1 overflow-y-auto px-6 pb-4">
          {/* P12f F8: HTTP error banner — the structured fetch threw (not
              just an empty race). Show a red banner with a retry button
              instead of leaving the popup looking permanently hung. */}
          {lpLoadError && !lpLoading && (
            <div className="mb-4 p-3 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 rounded-lg text-xs text-red-700 dark:text-red-300 flex items-center justify-between gap-3">
              <span>⚠️ ไม่สามารถโหลดข้อมูลได้ — ตรวจสอบการเชื่อมต่อแล้วลองอีกครั้ง</span>
              <button
                type="button"
                onClick={() => onLpReload?.()}
                className="shrink-0 px-2.5 py-1 rounded-md bg-red-600 hover:bg-red-700 text-white text-xs font-medium transition-colors"
              >
                ลองอีกครั้ง
              </button>
            </div>
          )}
          {lpLoading ? (
            <div className="flex items-center justify-center py-12">
              <Loader2 className="w-6 h-6 text-purple-500 animate-spin" />
              <span className="ml-2 text-sm text-muted-foreground">กำลังเตรียมข้อมูล...</span>
            </div>
          ) : isProcessing && lpActiveTab !== "original" ? (
            /* ── P12: ANALYZING STATE — show while extraction is running,
                  prevents user from seeing empty "no data" sections that
                  look like a failure. Edit/verify disabled in footer. ── */
            <div className="flex flex-col items-center justify-center py-16 text-center">
              <Loader2 className="w-10 h-10 text-purple-500 animate-spin mb-4" />
              <p className="text-sm font-medium text-foreground">⏳ กำลังวิเคราะห์เอกสาร...</p>
              <p className="text-xs text-muted-foreground mt-2 max-w-sm">
                ระบบกำลังสกัดข้อมูลด้วย AI — วัตถุประสงค์ รายการประเมิน วิธีการสอน และ OBEC
                จะปรากฏเมื่อสกัดเสร็จ การ์ดจะเปลี่ยนเป็น &quot;รอยืนยัน&quot; อัตโนมัติ
              </p>
            </div>
          ) : lpActiveTab === "original" ? (
            /* ── ORIGINAL TAB (no edit) ── */
            <TextRenderer
              text={lpExtractedText}
              loading={lpExtractedTextLoading}
              filename={lpExtractedFilename}
              tokenIn={lpTokenIn}
              tokenOut={lpTokenOut}
              costThb={lpCostThb}
            />
          ) : lpActiveTab === "metadata" ? (
            /* ══════════ METADATA TAB ══════════ */
            isEditing ? (
              <>
                {/* ── EDIT METADATA ── */}
                {/* Unit Info */}
                <div className="mb-4 rounded-xl bg-slate-50 dark:bg-slate-900/40 border border-slate-200 dark:border-slate-800 p-4">
                  <h3 className="text-sm font-bold text-slate-700 dark:text-slate-300 mb-3">📖 ข้อมูลหน่วย</h3>
                  <div className="grid grid-cols-3 gap-3">
                    <div>
                      <label className={labelCls}>หน่วยที่</label>
                      <input type="number" value={editData.unit_number ?? ""} onChange={(e) => setEditData((prev: any) => ({ ...prev, unit_number: e.target.value ? parseInt(e.target.value) : null }))} className={inputCls} placeholder="เช่น 3" />
                    </div>
                    <div>
                      <label className={labelCls}>แผนที่</label>
                      <input type="number" value={editData.lesson_number ?? ""} onChange={(e) => setEditData((prev: any) => ({ ...prev, lesson_number: e.target.value ? parseInt(e.target.value) : null }))} className={inputCls} placeholder="เช่น 7" />
                    </div>
                    <div>
                      <label className={labelCls}>ระยะเวลา (นาที)</label>
                      <input type="number" value={editData.duration_minutes ?? ""} onChange={(e) => setEditData((prev: any) => ({ ...prev, duration_minutes: e.target.value ? parseInt(e.target.value) : null }))} className={inputCls} placeholder="เช่น 50" />
                    </div>
                  </div>
                  <div className="mt-2">
                    <label className={labelCls}>ชื่อหน่วย</label>
                    <input type="text" value={editData.unit_title || ""} onChange={(e) => setEditData((prev: any) => ({ ...prev, unit_title: e.target.value }))} className={inputCls} placeholder="ชื่อหน่วย" />
                  </div>
                </div>

                {/* P11: OBEC via OBECSelector embed */}
                <div className="mb-5">
                  <h3 className="text-xs font-bold text-muted-foreground uppercase tracking-wider mb-2">📌 หลักสูตร OBEC — กลุ่มสาระ / สาระ / มาตรฐาน / ตัวชี้วัด</h3>
                  <OBECSelector
                    subject={editSubjectThai}
                    grade={editGradeLabel}
                    value={obecEditSelection}
                    onChange={setObecEditSelection}
                    disabled={saving}
                    suggestedStandardCode={editData.obec_standard_codes?.[0]}
                    suggestedIndicatorIds={editData.obec_indicator_ids}
                  />
                </div>

                {/* Course context (read-only fallback) */}
                <div className="mb-4 rounded-xl bg-muted/30 border border-border p-4">
                  <h3 className="text-xs font-bold text-muted-foreground uppercase tracking-wider mb-2">🏫 บริบทห้องเรียน (อ้างอิง)</h3>
                  <div className="grid grid-cols-2 gap-3 text-sm">
                    <div><span className="text-xs text-muted-foreground">วิชา:</span> <span className="text-foreground">{SUBJECT_TH[courseSubject || ""] || courseSubject || "—"}</span></div>
                    <div><span className="text-xs text-muted-foreground">ระดับชั้น:</span> <span className="text-foreground">{courseGrade || "—"}</span></div>
                    <div><span className="text-xs text-muted-foreground">ปีการศึกษา:</span> <span className="text-foreground">{courseYear || "—"}</span></div>
                    <div><span className="text-xs text-muted-foreground">ภาคเรียน:</span> <span className="text-foreground">{courseSemester || "—"}</span></div>
                  </div>
                </div>
              </>
            ) : (
              <>
                {/* ── VIEW METADATA ── */}
                {/* Unit Info */}
                {(lpPopupData.unit_number || lpPopupData.unit_title || lpPopupData.lesson_number || lpPopupData.duration_minutes) && (
                  <div className="mb-5">
                    <h3 className="text-xs font-bold text-muted-foreground uppercase tracking-wider mb-2 flex items-center gap-1">📖 ข้อมูลหน่วย</h3>
                    <div className="bg-muted/30 rounded-lg p-3 border border-border space-y-1">
                      <p className="text-sm text-foreground">
                        {lpPopupData.unit_number ? `หน่วยที่ ${lpPopupData.unit_number}` : ""}
                        {lpPopupData.unit_title ? ` — ${lpPopupData.unit_title}` : ""}
                        {lpPopupData.lesson_number ? ` / แผนที่ ${lpPopupData.lesson_number}` : ""}
                      </p>
                      {lpPopupData.duration_minutes && (
                        <p className="text-sm text-muted-foreground">⏱️ ระยะเวลา {lpPopupData.duration_minutes} นาที</p>
                      )}
                    </div>
                  </div>
                )}

                {/* OBEC Curriculum */}
                <div className="mb-5">
                  <h3 className="text-xs font-bold text-muted-foreground uppercase tracking-wider mb-2 flex items-center gap-1">📌 หลักสูตร OBEC — กลุ่มสาระ / สาระ / มาตรฐาน / ตัวชี้วัด</h3>
                  <div className="bg-muted/30 rounded-lg p-3 border border-border space-y-1">
                    {lpPopupData.subject_area && (
                      <div className="flex items-center gap-2">
                        <span className="text-xs text-muted-foreground w-20 shrink-0">กลุ่มสาระ</span>
                        <span className="text-sm text-foreground">{SUBJECT_TH[lpPopupData.subject_area] || lpPopupData.subject_area}</span>
                      </div>
                    )}
                    {lpPopupData.obec_strand_name && (
                      <div className="flex items-center gap-2">
                        <span className="text-xs text-muted-foreground w-20 shrink-0">สาระ</span>
                        <span className="text-sm text-foreground">{lpPopupData.obec_strand_name}</span>
                      </div>
                    )}
                    {lpPopupData.obec_standard_codes && lpPopupData.obec_standard_codes.length > 0 && (
                      <div className="flex items-center gap-2">
                        <span className="text-xs text-muted-foreground w-20 shrink-0">มาตรฐาน</span>
                        <span className="text-sm text-foreground">{lpPopupData.obec_standard_codes.join(", ")}</span>
                      </div>
                    )}
                    {lpPopupData.obec_indicator_ids && lpPopupData.obec_indicator_ids.length > 0 && (
                      <div className="flex items-start gap-2">
                        <span className="text-xs text-muted-foreground w-20 shrink-0">ตัวชี้วัด</span>
                        <div className="flex-1 space-y-1">
                          {lpIndicatorDetails && lpIndicatorDetails.length > 0 ? (
                            lpIndicatorDetails.map((ind: any, i: number) => (
                              <div key={ind.indicator_group_id || i} className="text-sm text-foreground">
                                <span className="font-medium">{ind.indicator_number}:</span> {ind.indicator_description}
                              </div>
                            ))
                          ) : (
                            <span className="text-sm text-foreground">{lpPopupData.obec_indicator_ids.length} ข้อ</span>
                          )}
                        </div>
                      </div>
                    )}
                    {/* P11: OBEC unmatched warning */}
                    {hasNoObec && isCompleted && (
                      <p className="text-xs text-amber-600 dark:text-amber-400 pt-1 border-t border-border mt-2">
                        ⚠️ ยังไม่ผูกตัวชี้วัด OBEC — กด &quot;แก้ไข&quot; เพื่อเลือกกลุ่มสาระ/สาระ/ตัวชี้วัด (บันทึก draft ได้โดยไม่ต้องผูก)
                      </p>
                    )}
                  </div>
                </div>

                {/* Course context (read-only) */}
                <div className="mb-5">
                  <h3 className="text-xs font-bold text-muted-foreground uppercase tracking-wider mb-2 flex items-center gap-1">🏫 บริบทห้องเรียน</h3>
                  <div className="bg-muted/30 rounded-lg p-3 border border-border grid grid-cols-2 gap-3 text-sm">
                    <div><span className="text-xs text-muted-foreground">วิชา:</span> <span className="text-foreground">{SUBJECT_TH[courseSubject || ""] || courseSubject || "—"}</span></div>
                    <div><span className="text-xs text-muted-foreground">ระดับชั้น:</span> <span className="text-foreground">{courseGrade || "—"}</span></div>
                    <div><span className="text-xs text-muted-foreground">ปีการศึกษา:</span> <span className="text-foreground">{courseYear || "—"}</span></div>
                    <div><span className="text-xs text-muted-foreground">ภาคเรียน:</span> <span className="text-foreground">{courseSemester || "—"}</span></div>
                  </div>
                </div>

                {/* P11: extraction error from backend */}
                {extractionError && isCompleted && (
                  <div className="mb-4 p-3 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 rounded-lg text-xs text-red-700 dark:text-red-300">
                    ⚠️ สกัดได้ไม่ครบ: {extractionError}
                  </div>
                )}
              </>
            )
          ) : (
            /* ══════════ CONTENT TAB ══════════ */
            isEditing ? (
              <>
                {/* ── EDIT CONTENT ── */}
                {/* Learning Objectives */}
                <div className="mb-4 rounded-xl bg-purple-50 dark:bg-purple-950/30 border border-purple-200 dark:border-purple-900 p-4">
                  <div className="flex items-center justify-between mb-3">
                    <h3 className="text-sm font-bold text-purple-700 dark:text-purple-300">🎯 วัตถุประสงค์การเรียนรู้</h3>
                    <button onClick={addObjective} className="flex items-center gap-1 text-xs text-purple-600 dark:text-purple-400 hover:text-purple-700 font-medium">
                      <Plus className="w-3.5 h-3.5" /> เพิ่มข้อ
                    </button>
                  </div>
                  <div className="space-y-2">
                    {editObjectives.map((obj: any, idx: number) => (
                      <div key={idx} className="bg-white dark:bg-purple-950/40 rounded-lg p-3 border border-purple-100 dark:border-purple-900/60 space-y-2">
                        <div className="flex items-start gap-2">
                          <textarea
                            value={obj.title}
                            onChange={(e) => updateObjective(idx, "title", e.target.value)}
                            className={inputCls + " flex-1 resize-none"} rows={2} placeholder="คำอธิบายวัตถุประสงค์"
                          />
                          <button onClick={() => removeObjective(idx)} className="text-red-500 hover:text-red-600 mt-1 shrink-0">
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </div>
                        <div className="flex gap-2 items-center">
                          <select
                            key={`bloom-${idx}-${isEditing}`}
                            value={obj.bloom_taxonomy_level}
                            onChange={(e) => updateObjective(idx, "bloom_taxonomy_level", e.target.value)}
                            className={inputCls + " flex-1"}
                          >
                            {Object.entries(BLOOM_LEVELS).map(([key, label]) => (
                              <option key={key} value={key}>{label}</option>
                            ))}
                          </select>
                        </div>
                      </div>
                    ))}
                    {editObjectives.length === 0 && (
                      <p className="text-xs text-muted-foreground italic py-2">ยังไม่มีวัตถุประสงค์ — กด &quot;เพิ่มข้อ&quot;</p>
                    )}
                  </div>
                </div>

                {/* Assessment Items */}
                <div className="mb-4 rounded-xl bg-emerald-50 dark:bg-emerald-950/30 border border-emerald-200 dark:border-emerald-900 p-4">
                  <div className="flex items-center justify-between mb-3">
                    <h3 className="text-sm font-bold text-emerald-700 dark:text-emerald-300">📝 รายการประเมิน</h3>
                    <button onClick={addAssessment} className="flex items-center gap-1 text-xs text-emerald-600 dark:text-emerald-400 hover:text-emerald-700 font-medium">
                      <Plus className="w-3.5 h-3.5" /> เพิ่ม
                    </button>
                  </div>
                  <div className="space-y-2">
                    {editAssessments.map((ass: any, idx: number) => (
                      <div key={idx} className="bg-white dark:bg-emerald-950/40 rounded-lg p-3 border border-emerald-100 dark:border-emerald-900/60 space-y-2">
                        <div className="flex items-start gap-2">
                          <input
                            type="text" value={ass.title}
                            onChange={(e) => updateAssessment(idx, "title", e.target.value)}
                            className={inputCls + " flex-1"} placeholder="ชื่อรายการประเมิน"
                          />
                          <button onClick={() => removeAssessment(idx)} className="text-red-500 hover:text-red-600 mt-1 shrink-0">
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </div>
                        <div className="flex gap-2 items-center">
                          <select
                            key={`assess-${idx}-${isEditing}`}
                            value={ass.assessment_type}
                            onChange={(e) => updateAssessment(idx, "assessment_type", e.target.value)}
                            className={inputCls + " flex-1"}
                          >
                            <option value="formative">Formative (ระหว่างเรียน)</option>
                            <option value="summative">Summative (สรุปผล)</option>
                            <option value="diagnostic">Diagnostic (วินิจฉัย)</option>
                            <option value="peer_assessment">Peer Assessment (ประเมินเพื่อน)</option>
                            <option value="self_assessment">Self Assessment (ประเมินตนเอง)</option>
                            <option value="performance_task">Performance Task (การแสดงผล)</option>
                          </select>
                          <input
                            type="number" value={ass.max_points}
                            onChange={(e) => updateAssessment(idx, "max_points", parseFloat(e.target.value) || 0)}
                            className={inputCls + " w-24"} placeholder="คะแนน" min={0} step={0.5}
                          />
                        </div>
                      </div>
                    ))}
                    {editAssessments.length === 0 && (
                      <p className="text-xs text-muted-foreground italic py-2">ยังไม่มีรายการประเมิน — กด &quot;เพิ่ม&quot;</p>
                    )}
                  </div>
                </div>

                {/* Teaching Methods */}
                <div className="mb-4 rounded-xl bg-blue-50 dark:bg-blue-950/30 border border-blue-200 dark:border-blue-900 p-4">
                  <h3 className="text-sm font-bold text-blue-700 dark:text-blue-300 mb-3">📖 วิธีการสอน</h3>
                  <div className="flex flex-wrap gap-1.5 mb-2">
                    {(editData.teaching_methods || []).map((m: string, i: number) => (
                      <span key={i} className="inline-flex items-center gap-1 px-2 py-0.5 bg-blue-100 dark:bg-blue-950 text-blue-700 dark:text-blue-300 text-xs rounded-full">
                        {m}
                        <button onClick={() => removeTag("teaching_methods", i)} className="hover:text-red-500">×</button>
                      </span>
                    ))}
                  </div>
                  <div className="flex gap-2">
                    <input
                      type="text" value={newTagInput.teaching_methods || ""}
                      onChange={(e) => setNewTagInput((prev) => ({ ...prev, teaching_methods: e.target.value }))}
                      onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); addTag("teaching_methods"); } }}
                      className={inputCls + " flex-1"} placeholder="เพิ่มวิธีการสอน + Enter"
                    />
                    <button onClick={() => addTag("teaching_methods")} className="px-3 py-2 bg-blue-600 hover:bg-blue-700 text-white text-sm rounded-lg shrink-0">เพิ่ม</button>
                  </div>
                </div>

                {/* Teaching Materials / Activities */}
                <div className="mb-4 rounded-xl bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-900 p-4">
                  <h3 className="text-sm font-bold text-amber-700 dark:text-amber-300 mb-3">🎬 กิจกรรมการเรียนรู้</h3>
                  <div className="flex flex-wrap gap-1.5 mb-2">
                    {(editData.teaching_materials || []).map((m: string, i: number) => (
                      <span key={i} className="inline-flex items-center gap-1 px-2 py-0.5 bg-purple-100 dark:bg-purple-950 text-purple-700 dark:text-purple-300 text-xs rounded-full">
                        {m}
                        <button onClick={() => removeTag("teaching_materials", i)} className="hover:text-red-500">×</button>
                      </span>
                    ))}
                  </div>
                  <div className="flex gap-2">
                    <input
                      type="text" value={newTagInput.teaching_materials || ""}
                      onChange={(e) => setNewTagInput((prev) => ({ ...prev, teaching_materials: e.target.value }))}
                      onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); addTag("teaching_materials"); } }}
                      className={inputCls + " flex-1"} placeholder="เพิ่มกิจกรรม + Enter"
                    />
                    <button onClick={() => addTag("teaching_materials")} className="px-3 py-2 bg-purple-600 hover:bg-purple-700 text-white text-sm rounded-lg shrink-0">เพิ่ม</button>
                  </div>
                </div>

                {/* Resources Needed */}
                <div className="mb-4 rounded-xl bg-teal-50 dark:bg-teal-950/30 border border-teal-200 dark:border-teal-900 p-4">
                  <h3 className="text-sm font-bold text-teal-700 dark:text-teal-300 mb-3">📚 แหล่งเรียนรู้/สื่อการสอน</h3>
                  <div className="flex flex-wrap gap-1.5 mb-2">
                    {(editData.resources_needed || []).map((r: string, i: number) => (
                      <span key={i} className="inline-flex items-center gap-1 px-2 py-0.5 bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300 text-xs rounded-full">
                        {r}
                        <button onClick={() => removeTag("resources_needed", i)} className="hover:text-red-500">×</button>
                      </span>
                    ))}
                  </div>
                  <div className="flex gap-2">
                    <input
                      type="text" value={newTagInput.resources_needed || ""}
                      onChange={(e) => setNewTagInput((prev) => ({ ...prev, resources_needed: e.target.value }))}
                      onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); addTag("resources_needed"); } }}
                      className={inputCls + " flex-1"} placeholder="เพิ่มสื่อ/แหล่งเรียนรู้ + Enter"
                    />
                    <button onClick={() => addTag("resources_needed")} className="px-3 py-2 bg-emerald-600 hover:bg-emerald-700 text-white text-sm rounded-lg shrink-0">เพิ่ม</button>
                  </div>
                </div>

                {/* Homework Assignment */}
                <div className="mb-4 rounded-xl bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-900 p-4">
                  <label className="block text-sm font-bold text-rose-700 dark:text-rose-300 mb-3">📝 การบ้าน</label>
                  <textarea
                    value={editData.homework_assignment || ""}
                    onChange={(e) => setEditData((prev: any) => ({ ...prev, homework_assignment: e.target.value }))}
                    className={inputCls + " resize-none"} rows={3} placeholder="รายละเอียดการบ้าน"
                  />
                </div>

                {/* HITL: structured sections (Decision B1) */}
                {editSections.length > 0 && (
                  <div className="mb-4">
                    <LessonPlanSectionEditor
                      sections={editSections}
                      saving={saving}
                      onSaveSections={handleSaveSections}
                      onFinalize={handleFinalizeReview}
                    />
                  </div>
                )}
              </>
            ) : (
              <>
                {/* ── VIEW CONTENT ── */}
                {/* Learning Objectives */}
                {lpObjectives.length > 0 ? (
                  <div className="mb-5">
                    <h3 className="text-xs font-bold text-muted-foreground uppercase tracking-wider mb-2 flex items-center gap-1">🎯 วัตถุประสงค์การเรียนรู้</h3>
                    <div className="space-y-2">
                      {lpObjectives.map((obj: any, idx: number) => (
                        <div key={obj.id || idx} className="bg-muted/30 rounded-lg p-3 border border-border">
                          <p className="text-sm font-medium text-foreground">{obj.title || obj.description || "ไม่มีชื่อ"}</p>
                          <div className="flex items-center gap-2 mt-1">
                            {obj.bloom_taxonomy_level && (
                              <span className="px-1.5 py-0.5 bg-purple-100 dark:bg-purple-950 text-purple-700 dark:text-purple-300 text-xs rounded">{BLOOM_LEVELS[obj.bloom_taxonomy_level] || obj.bloom_taxonomy_level}</span>
                            )}
                            {obj.difficulty_level && (
                              <span className="px-1.5 py-0.5 bg-muted text-muted-foreground text-xs rounded">ระดับ {obj.difficulty_level}</span>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                ) : !objectivesPending && (lpPopupData.learning_objectives_text || lpPopupData.description) ? (
                  <div className="mb-5">
                    <h3 className="text-xs font-bold text-muted-foreground uppercase tracking-wider mb-2 flex items-center gap-1">🎯 วัตถุประสงค์การเรียนรู้ (สรุป)</h3>
                    <div className="bg-muted/30 rounded-lg p-3 border border-border">
                      <p className="text-sm text-foreground whitespace-pre-wrap">{lpPopupData.learning_objectives_text || lpPopupData.description}</p>
                    </div>
                  </div>
                ) : null}

                {/* P11: Missing objectives warning */}
                {hasNoObjectives && isCompleted && (
                  <div className="mb-4 p-3 bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 rounded-lg text-xs text-amber-700 dark:text-amber-300">
                    ⚠️ ยังไม่มีวัตถุประสงค์การเรียนรู้ — กด &quot;แก้ไข&quot; เพื่อเพิ่มเอง หรือ &quot;สกัดข้อมูลใหม่&quot;
                  </div>
                )}

                {/* P12d: DB has objectives but structured fetch hasn't populated
                    state yet (race during auto-refresh) — show loading, not
                    the empty "ยังไม่มี" warning or the stale (สรุป) fallback. */}
                {objectivesPending && (
                  <div className="mb-5 flex items-center gap-2 text-xs text-muted-foreground py-3">
                    <Loader2 className="w-4 h-4 animate-spin" />
                    <span>กำลังเตรียมข้อมูลวัตถุประสงค์การเรียนรู้…</span>
                  </div>
                )}

                {/* P12f F8: objectives fetch retried N times and kept coming
                    back empty despite DB counts>0 — show a retry button
                    instead of an infinite spinner. */}
                {objFallback && lpObjectives.length === 0 && (
                  <div className="mb-5 p-3 bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 rounded-lg text-xs text-amber-700 dark:text-amber-300 flex items-center justify-between gap-3">
                    <span>⚠️ ยังเตรียมข้อมูลวัตถุประสงค์ไม่สำเร็จ</span>
                    <button
                      type="button"
                      onClick={() => onLpReload?.()}
                      className="shrink-0 px-2.5 py-1 rounded-md bg-amber-600 hover:bg-amber-700 text-white text-xs font-medium transition-colors"
                    >
                      ลองอีกครั้ง
                    </button>
                  </div>
                )}

                {/* Assessment Items */}
                {lpAssessments.length > 0 && (
                  <div className="mb-5">
                    <h3 className="text-xs font-bold text-muted-foreground uppercase tracking-wider mb-2 flex items-center gap-1">📝 รายการประเมิน</h3>
                    <div className="space-y-2">
                      {lpAssessments.map((ass: any, idx: number) => (
                        <div key={ass.id || idx} className="bg-muted/30 rounded-lg p-3 border border-border">
                          <p className="text-sm font-medium text-foreground">{ass.title || ass.question_text || "ไม่มีชื่อ"}</p>
                          <div className="flex items-center gap-2 mt-1">
                            {ass.assessment_type && (
                              <span className="px-1.5 py-0.5 bg-blue-100 dark:bg-blue-950 text-blue-700 dark:text-blue-300 text-xs rounded">{ASSESSMENT_TYPES[ass.assessment_type] || ass.assessment_type}</span>
                            )}
                            {ass.question_type && (
                              <span className="px-1.5 py-0.5 bg-muted text-muted-foreground text-xs rounded">{TOOL_TYPES[ass.question_type] || ass.question_type}</span>
                            )}
                            {ass.max_points !== undefined && (
                              <span className="px-1.5 py-0.5 bg-muted text-muted-foreground text-xs rounded">{ass.max_points} คะแนน</span>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
                {/* P12d: DB has assessments but structured fetch hasn't populated
                    state yet (race during auto-refresh) — show loading, not
                    the empty "ยังไม่มีรายการประเมิน" warning. */}
                {assessmentsPending && (
                  <div className="mb-5 flex items-center gap-2 text-xs text-muted-foreground py-3">
                    <Loader2 className="w-4 h-4 animate-spin" />
                    <span>กำลังเตรียมข้อมูลรายการประเมิน…</span>
                  </div>
                )}
                {/* P12f F8: assessments fetch retried N times and kept coming
                    back empty despite DB counts>0 — show a retry button
                    instead of an infinite spinner. */}
                {assessFallback && lpAssessments.length === 0 && (
                  <div className="mb-5 p-3 bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 rounded-lg text-xs text-amber-700 dark:text-amber-300 flex items-center justify-between gap-3">
                    <span>⚠️ ยังเตรียมข้อมูลรายการประเมินไม่สำเร็จ</span>
                    <button
                      type="button"
                      onClick={() => onLpReload?.()}
                      className="shrink-0 px-2.5 py-1 rounded-md bg-amber-600 hover:bg-amber-700 text-white text-xs font-medium transition-colors"
                    >
                      ลองอีกครั้ง
                    </button>
                  </div>
                )}
                {/* P11: Missing assessments warning */}
                {hasNoAssessments && isCompleted && (
                  <div className="mb-5 rounded-lg bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800 p-3">
                    <p className="text-xs text-amber-700 dark:text-amber-300">
                      ⚠️ ยังไม่มีรายการประเมิน — กด &quot;แก้ไข&quot; เพื่อเพิ่มเอง หรือ &quot;สกัดข้อมูลใหม่&quot;
                    </p>
                  </div>
                )}

                {/* Teaching Methods */}
                {lpPopupData.teaching_methods && lpPopupData.teaching_methods.length > 0 && (
                  <div className="mb-5">
                    <h3 className="text-xs font-bold text-muted-foreground uppercase tracking-wider mb-2 flex items-center gap-1">📖 วิธีการสอน</h3>
                    <div className="flex flex-wrap gap-1.5">
                      {lpPopupData.teaching_methods.map((m: string, i: number) => (
                        <span key={i} className="px-2 py-0.5 bg-blue-100 dark:bg-blue-950 text-blue-700 dark:text-blue-300 text-xs rounded-full">{m}</span>
                      ))}
                    </div>
                  </div>
                )}

                {/* Activities / Teaching Materials */}
                {lpPopupData.teaching_materials && lpPopupData.teaching_materials.length > 0 && (
                  <div className="mb-5">
                    <h3 className="text-xs font-bold text-muted-foreground uppercase tracking-wider mb-2 flex items-center gap-1">🎬 กิจกรรมการเรียนรู้</h3>
                    <div className="flex flex-wrap gap-1.5">
                      {lpPopupData.teaching_materials.map((m: string, i: number) => (
                        <span key={i} className="px-2 py-0.5 bg-purple-100 dark:bg-purple-950 text-purple-700 dark:text-purple-300 text-xs rounded-full">{m}</span>
                      ))}
                    </div>
                  </div>
                )}

                {/* Resources Needed */}
                {lpPopupData.resources_needed && lpPopupData.resources_needed.length > 0 && (
                  <div className="mb-5">
                    <h3 className="text-xs font-bold text-muted-foreground uppercase tracking-wider mb-2 flex items-center gap-1">📚 แหล่งเรียนรู้/สื่อการสอน</h3>
                    <div className="flex flex-wrap gap-1.5">
                      {lpPopupData.resources_needed.map((r: string, i: number) => (
                        <span key={i} className="px-2 py-0.5 bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300 text-xs rounded-full">{r}</span>
                      ))}
                    </div>
                  </div>
                )}

                {/* Homework Assignment */}
                {lpPopupData.homework_assignment && (
                  <div className="mb-5">
                    <h3 className="text-xs font-bold text-muted-foreground uppercase tracking-wider mb-2 flex items-center gap-1">📝 การบ้าน</h3>
                    <p className="text-sm text-foreground bg-muted/30 rounded-lg p-3 border border-border">{lpPopupData.homework_assignment}</p>
                  </div>
                )}

                {/* Assessment Methods (from lesson plan, not assessment items) */}
                {lpPopupData.assessment_methods && lpPopupData.assessment_methods.length > 0 && (
                  <div className="mb-5">
                    <h3 className="text-xs font-bold text-muted-foreground uppercase tracking-wider mb-2 flex items-center gap-1">📝 วิธีการประเมิน</h3>
                    <div className="flex flex-wrap gap-1.5">
                      {lpPopupData.assessment_methods.map((m: string, i: number) => (
                        <span key={i} className="px-2 py-0.5 bg-purple-100 dark:bg-purple-950 text-purple-700 dark:text-purple-300 text-xs rounded-full">{m}</span>
                      ))}
                    </div>
                  </div>
                )}

                {/* P11: Missing lesson details warning */}
                {hasNoLessonDetails && isCompleted && (
                  <div className="mb-4 p-3 bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 rounded-lg text-xs text-amber-700 dark:text-amber-300">
                    ⚠️ ยังไม่มีวิธีการสอน กิจกรรม และสื่อการสอน — กด &quot;แก้ไข&quot; เพื่อเพิ่มเอง หรือ &quot;สกัดข้อมูลใหม่&quot;
                  </div>
                )}

                {/* P11: extraction error from backend */}
                {extractionError && isCompleted && (
                  <div className="mb-4 p-3 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 rounded-lg text-xs text-red-700 dark:text-red-300">
                    ⚠️ สกัดได้ไม่ครบ: {extractionError}
                  </div>
                )}

                {/* No data at all warning */}
                {lpObjectives.length === 0 && lpAssessments.length === 0 &&
                !lpPopupData.learning_objectives_text && !lpPopupData.teaching_methods?.length &&
                !lpPopupData.teaching_materials?.length && !lpPopupData.resources_needed?.length &&
                !lpPopupData.assessment_methods?.length && isCompleted && (
                <div className="text-center py-8 text-muted-foreground text-sm bg-muted/30 rounded-lg border border-border">
                  ⚠️ ไม่พบข้อมูลที่สกัดได้ (LLM ไม่ส่งคืน JSON ที่ถูกต้อง)<br/>
                  <span className="text-xs text-muted-foreground/60 mt-1 block">ลองอัพโหลดไฟล์ใหม่หรือเปลี่ยน model LLM</span>
                </div>
                )}
              </>
            )
          )}
        </div>

        {/* ── Footer ── P11: merged 2 verify buttons into 1 (✅ ยืนยันข้อมูล) */}
        {isEditing ? (
          <div className="bg-card/95 backdrop-blur border-t border-border p-4 shadow-lg shrink-0">
            <div className="flex gap-3">
              <button
                onClick={handleCancelEdit}
                className="flex-1 bg-muted hover:bg-accent text-muted-foreground font-semibold text-sm py-2.5 rounded-xl transition-all hover:scale-[1.02] active:scale-[0.98]"
              >
                ❌ ยกเลิก
              </button>
              <button
                onClick={handleSave}
                disabled={saving}
                className="flex-1 bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white font-semibold text-sm py-2.5 rounded-xl transition-all hover:scale-[1.02] active:scale-[0.98] shadow-md"
              >
                {saving ? "⏳ กำลังบันทึก..." : "💾 บันทึก (draft)"}
              </button>
            </div>
          </div>
        ) : (
          <div className="bg-card/95 backdrop-blur border-t border-border p-4 shadow-lg shrink-0">
            <div className="flex gap-3">
              <button onClick={closeLpPopup} className="flex-1 bg-muted hover:bg-accent text-muted-foreground font-semibold text-sm py-2.5 rounded-xl transition-all hover:scale-[1.02] active:scale-[0.98]">
                ปิด
              </button>
              {/* P12: hide edit/verify while processing — Phase 3 full-replaces
                  objectives/assessments, so editing during extraction would
                  be overwritten. Shown only when extraction is done. */}
              {!isProcessing && (
                <button
                  onClick={handleStartEdit}
                  className="flex-1 bg-violet-600 hover:bg-violet-700 text-white font-semibold text-sm py-2.5 rounded-xl transition-all hover:scale-[1.02] active:scale-[0.98] shadow-md"
                >
                  ✏️ แก้ไข
                </button>
              )}
              {/* P11: single verify/finalize button (merged ✅ ยืนยันข้อมูล + 🔖 ผ่านการตรวจสอบ) */}
              {(lpPopupData.processing_status === "completed" || lpPopupData.processing_status === "extracted") && (
                <button
                  onClick={handleVerifyLessonPlan}
                  disabled={lpVerifying}
                  className="flex-1 bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white font-semibold text-sm py-2.5 rounded-xl transition-all hover:scale-[1.02] active:scale-[0.98] shadow-md"
                >
                  {lpVerifying ? "⏳ กำลังยืนยัน..." : "✅ ยืนยันข้อมูล"}
                </button>
              )}
              {/* Re-extract: shown when key content is missing after completion.
                  P12: hidden during processing (already running). */}
              {lpPopupData.processing_status !== "pending" &&
                lpPopupData.processing_status !== "processing" &&
                (hasNoObjectives || hasNoAssessments || hasNoLessonDetails) && (
                <button
                  onClick={handleReExtract}
                  disabled={lpReExtracting}
                  className="flex-1 bg-amber-500 hover:bg-amber-600 disabled:opacity-50 text-white font-semibold text-sm py-2.5 rounded-xl transition-all hover:scale-[1.02] active:scale-[0.98] shadow-md"
                >
                  {lpReExtracting ? "⏳ กำลังสั่งสกัด..." : "🔄 สกัดข้อมูลใหม่"}
                </button>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
