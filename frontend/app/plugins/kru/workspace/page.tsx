"use client";

import { useState, useEffect, Suspense, useRef, useCallback, useMemo } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import {
  GraduationCap,
  ArrowLeft,
  Upload,
  Loader2,
  FileText,
  CheckCircle,
  Clock,
  AlertCircle,
  Lock,
  AlertTriangle,
  X,
  Users,
  Trash2,
  Key,
  BarChart2,
  Eye,
  FileSpreadsheet,
  Download,
} from "lucide-react";
import { Card } from "@/components/ui/card";
import { WorkspaceTabs } from "@/components/kru/workspace-tabs";
import { kruApi, type AssessmentScanResponse } from "@/lib/kru-api";
import { postgresApi, clearApiCache } from "@/lib/api";
import { loadCourseByIdWithFallback } from "@/lib/course-source";
import { SUBJECT_TH, GRADE_MAP, MICRO_SKILLS_BY_SUBJECT } from "@/lib/constants/kru-education";
import { OBEC_CANONICAL_SUBJECT_LIST, normalizeSubjectName } from "@/lib/constants/obec";
import { getExamTitle } from "@/lib/constants/exam-types";
import OBECSelector, { type OBECSelection } from "@/components/kru/upload/OBECSelector";
import { Modal, ModalContent, ModalHeader, ModalTitle } from "@/components/ui/modal";
import { ExamSheetRenderer } from "@/components/exam/exam-sheet-renderer";
import { TextRenderer } from "@/components/kru/viewers/TextRenderer";
import { ScoreMappingModal, type ScoreMappingModalProps } from "@/components/kru/upload/ScoreMappingModal";
import { ScoreAnalyticsPanel, type ScoreAnalyticsData } from "@/components/kru/ScoreAnalyticsPanel";
import { DetailedReportModal, type ReportCardDetail } from "@/components/kru/DetailedReportModal";
import { keyring } from "@/lib/keyring";
import { getDecryptionKeyEntry, setDecryptionKey } from "@/lib/pdpa-utils";
import { TabUploadLesson } from "./tabs/TabUploadLesson";
import { TabAssessment } from "./tabs/TabAssessment";
import { TabAnswerKey } from "./tabs/TabAnswerKey";
import { TabPerformance } from "./tabs/TabPerformance";
import { TabTermAnalytics } from "./tabs/TabTermAnalytics";
import { TermSummaryReportModal } from "./modals/TermSummaryReportModal";
import type { TermSummaryPayload } from "@/lib/kru-api";
import { PopupModal } from "./modals/PopupModal";
import { LpHitlPopup } from "./modals/LpHitlPopup";
import { PlanSelectorModal } from "./modals/PlanSelectorModal";
import { ExamDetailModal } from "./modals/ExamDetailModal";
import { CourseMismatchBanner, type CourseMismatch } from "@/components/kru/CourseMismatchBanner";
import { ClassroomPickerModal } from "@/components/kru/upload/ClassroomPickerModal";
import { PDPAKeyModal } from "./modals/PDPAKeyModal";

// ── Bilingual Mappings ───────────────────────────────────────────────────────
const BLOOM_LEVELS: Record<string, string> = {
  remember: "Remember (จดจำ)",
  understand: "Understand (ความเข้าใจ)",
  apply: "Apply (การประยุกต์ใช้)",
  analyze: "Analyze (การวิเคราะห์)",
  evaluate: "Evaluate (การประเมิน)",
  create: "Create (การสร้างสรรค์)",
};

const ASSESSMENT_TYPES: Record<string, string> = {
  formative: "Formative (ระหว่างเรียน)",
  summative: "Summative (สรุปผล)",
  diagnostic: "Diagnostic (วินิจฉัย)",
};

const TOOL_TYPES: Record<string, string> = {
  observation_rubric: "Observation Rubric (แบบสังเกตทักษะ)",
  assignment: "Assignment (การตรวจภาระงาน)",
  observation: "Observation (การสังเกตพฤติกรรม)",
  performance: "Performance (การแสดงผล)",
  multiple_choice: "Multiple Choice (ปรนัย)",
  short_answer: "Short Answer (สั้น)",
  essay: "Essay (อัตนัย)",
  portfolio: "Portfolio (ผลงานรวม)",
  project: "Project (โครงงาน)",
};

// ── Types ───────────────────────────────────────────────────────────────────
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
  /** Source table — "classrooms" or "academic_contexts". Classrooms need
   * find-or-create resolution to an AcademicContext + Project before the
   * lesson-plan pipeline can run. */
  source?: "classrooms" | "academic_contexts";
}

interface LessonPlan {
  id: string;
  title: string;
  objectives: string;
  status: "pending" | "processing" | "completed" | "extracted" | "verified";
  // P9: link to raw source document (for dataset consent toggle)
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
  examName?: string;
  totalItems?: number;
  linkedPlanId?: string;
  uploadTime: string;
  uploader: string;
  fileSize: string;
  status: "uploaded" | "pending_extract" | "extracted" | "verified" | "completed" | "failed";
  linkedPlanIds?: string[];
  linkedExamIds?: string[];
  examType?: string;
  planName?: string;
  className?: string;
  scoreName?: string;
  subject_area?: string;
  grade_label?: string;
  exam_title?: string;
  academic_year?: string;
  semester?: string;
  obec_coverage?: any;
  metadata?: any;
  doc_metadata?: any;
  // P9: dataset consent + provenance
  consent_for_training?: boolean;
  source_type?: string | null;
  document_id?: string; // for lesson plans (linked raw document)
}

// ── Helpers ──────────────────────────────────────────────────────────────────

// ── Main Component ───────────────────────────────────────────────────────────
function WorkspacePageContent({ courseId, initialDocumentId }: { courseId: string | null; initialDocumentId?: string | null }) {
  const router = useRouter();

  const [activeMode, setActiveMode] = useState<"assessment" | "answer_key" | "performance" | "upload_lesson" | "analytics">("upload_lesson");
  const [uploading, setUploading] = useState(false);
  const [showKeyModal, setShowKeyModal] = useState(false);
  const [keyInput, setKeyInput] = useState("");
  const [selectedExamCheckboxes, setSelectedExamCheckboxes] = useState<string[]>([]);

  // ── Smart Plan Linking (Single-Select 1-to-1) ──
  const [linkedPlanId, setLinkedPlanId] = useState<string | null>(null);
  const [showPlanSelectorModal, setShowPlanSelectorModal] = useState(false);
  const [planSortMode, setPlanSortMode] = useState<"date" | "name">("date");
  const [modalSelectedPlan, setModalSelectedPlan] = useState<string | null>(null);
  const [lessonPlansRaw, setLessonPlansRaw] = useState<any[]>([]);

  // ── Exam form state ──
  // examName removed — use editedScanFields.exam_title (AI-extracted, user-editable) instead
  const [examType, setExamType] = useState("");
  const [editedScanFields, setEditedScanFields] = useState<Partial<AssessmentScanResponse>>({});
  type FieldSource = "exam" | "plan" | "course" | "manual";
  const [fieldSources, setFieldSources] = useState<Record<string, FieldSource>>({});
  const [dragOverExam, setDragOverExam] = useState(false);
  // P14-followup: course-vs-exam mismatch warnings. Course-first metadata
  // hides scan disagreements, so we surface them as a one-time dismissible
  // banner in both the upload tab and the exam detail modal. Dismissal is
  // session-only — reset when a new file is selected or a different exam
  // detail is opened.
  const [scanMismatches, setScanMismatches] = useState<CourseMismatch[]>([]);
  const [scanMismatchDismissed, setScanMismatchDismissed] = useState(false);
  const [detailMismatches, setDetailMismatches] = useState<CourseMismatch[]>([]);
  const [detailMismatchDismissed, setDetailMismatchDismissed] = useState(false);

  // ── Wave 2 analysis state ──
  const [wave2Loading, setWave2Loading] = useState(false);
  const [wave2Result, setWave2Result] = useState<{ exam_items: any[]; obec_coverage: any; saved_to_db?: number; total_items_extracted?: number } | null>(null);
  const [wave2Error, setWave2Error] = useState<string | null>(null);
  // P9: dataset consent + document_id reuse (exam upload flow)
  const [wave2DocumentId, setWave2DocumentId] = useState<string | null>(null);
  const [examDatasetConsent, setExamDatasetConsent] = useState(false);

  // ── Exam detail modal ──
  const [examDetailId, setExamDetailId] = useState<string | null>(null);
  const [examDetailData, setExamDetailData] = useState<any>(null);
  const [editedItems, setEditedItems] = useState<any[]>([]);

  // Preview States for Exam Renderer
  const [isPreviewOpen, setIsPreviewOpen] = useState(false);
  const [previewQuestions, setPreviewQuestions] = useState<any[]>([]);
  // P13-followup: document id for the previewed exam so ExamSheetRenderer can
  // build proxied image URLs.
  const [previewDocumentId, setPreviewDocumentId] = useState<string | null>(null);

  const handlePreviewExam = () => {
    setPreviewQuestions(editedItems);
    setPreviewDocumentId(examDetailId);
    setIsPreviewOpen(true);
  };
  const [editedMetadata, setEditedMetadata] = useState<{
    subject_area: string;
    grade_label: string;
    total_items: number;
    total_score: number | null;
    exam_title: string;
    academic_year: string;
    semester: string;
    exam_type: string;
    linkedPlanId?: string;
  }>({
    subject_area: "",
    grade_label: "",
    total_items: 0,
    total_score: null,
    exam_title: "",
    academic_year: "",
    semester: "",
    exam_type: "",
  });
  const [pdfPreviewOpen, setPdfPreviewOpen] = useState<number | null>(null);
  const examPreviewUrlRef = useRef<string | null>(null);
  const [currentPage, setCurrentPage] = useState(1);
  const [itemsPerPage, setItemsPerPage] = useState(() => {
    try {
      const saved = localStorage.getItem('kru_itemsPerPage');
      const value = saved ? parseInt(saved, 10) : 10;
      console.log("[DEBUG] Loaded itemsPerPage from localStorage:", value);
      return value;
    } catch (e) {
      console.log("[DEBUG] Failed to load itemsPerPage from localStorage:", e);
      return 10;
    }
  });

  // ── AI Auto-Mapping helpers ──
  const normalizeDifficulty = (val: any): string => {
    if (val === "easy" || val === "medium" || val === "hard") return val;
    const n = parseInt(val, 10);
    if (isNaN(n)) return "medium";
    if (n <= 2) return "easy";
    if (n === 3) return "medium";
    return "hard";
  };

  const suggestSkills = (bloomLevel: string, microSkills: string[]): string[] => {
    const bloomToTier: Record<string, number> = {
      remember: 1, understand: 2, apply: 3, analyze: 4, evaluate: 5, create: 6,
    };
    const tier = bloomToTier[bloomLevel] || 2;
    if (tier <= 2) return microSkills.slice(0, 2);
    if (tier <= 4) return microSkills.slice(1, 3);
    return microSkills.slice(2, 4);
  };

  // Initialize editedItems when detailItems change — auto-fill from AI Wave 2 output
  useEffect(() => {
    const detailItems = (examDetailData?.exam_items?.length > 0)
      ? examDetailData.exam_items
      : (wave2Result?.exam_items || examDetailData?.wave2Result?.exam_items || []);
    console.log("[DEBUG] Initializing editedItems, detailItems length:", detailItems.length);
    if (detailItems.length > 0) {
      // Resolve subject for micro-skills
      const rawSubject = (
        examDetailData?.subject_area ||
        (editedScanFields as any)?.subject_area ||
        course.subject ||
        ""
      );
      const SUBJECT_THAI_TO_KEY: Record<string, string> = {
        "คณิตศาสตร์": "mathematics", "วิทยาศาสตร์": "science", "ภาษาไทย": "language_arts",
        "สังคมศึกษา": "social_studies", "ภาษาต่างประเทศ": "foreign_language",
        "พลศึกษา": "physical_education", "ศิลปะ": "arts", "ดนตรี": "music", "เทคโนโลยี": "technology",
      };
      const subjectKey = (SUBJECT_THAI_TO_KEY[rawSubject] || rawSubject || "").toLowerCase().replace(/ /g, "_");
      const microSkills = (MICRO_SKILLS_BY_SUBJECT as Record<string, string[]>)[subjectKey] ||
        (MICRO_SKILLS_BY_SUBJECT as Record<string, string[]>)["foreign_language"] || [];

      setEditedItems(detailItems.map((it: any, idx: number) => {
        const qType = (it.question_type || it.type || "multiple_choice").toLowerCase();
        const choices = it.choices || it.options || {};
        console.log(`[DEBUG] Item ${idx} - qType: ${qType}, choices:`, choices);
        // Add default choices for multiple choice if missing
        const effectiveChoices = (qType === "multiple_choice" && (!choices || Object.keys(choices).length === 0))
          ? { A: "", B: "", C: "", D: "" }
          : choices;
        console.log(`[DEBUG] Item ${idx} - effectiveChoices:`, effectiveChoices);

        return {
          ...it,
          question_type: qType, // Normalize question_type to lowercase
          difficulty_level: normalizeDifficulty(it.difficulty_level),
          language_skills: (it.language_skills && it.language_skills.length > 0)
            ? it.language_skills
            : suggestSkills(it.bloom_level || "understand", microSkills),
          choices: effectiveChoices,
        };
      }));
    }
  }, [examDetailData?.exam_items, wave2Result?.exam_items, examDetailData?.wave2Result?.exam_items]);

  // Initialize editedMetadata when examDetailData changes
  useEffect(() => {
    if (!examDetailData) return;
    // P13-followup: subject_area priority is course → plan → scan (normalized).
    // The exam is already bound to a course (subject), so the course's subject
    // wins over a raw scan code like "foreign_language" — the scan value is
    // normalized through normalizeSubjectName so legacy codes map to the OBEC
    // canonical Thai name (e.g. "foreign_language" → "ภาษาต่างประเทศ").
    const courseSubject = SUBJECT_EN_TO_THAI[course.subject] || course.subject || "";
    const normalizedScanSubject = normalizeSubjectName(examDetailData.subject_area || "");
    setEditedMetadata({
      subject_area: courseSubject || normalizedScanSubject || "",
      grade_label: course.grade || examDetailData.grade_label || "",
      // P13-followup: sync total_items with the actual extracted item count
      // (Wave-1 scan may report 30 while Wave-2 extracted 34 real questions).
      total_items: (examDetailData.exam_items?.length || examDetailData?.wave2Result?.exam_items?.length) || examDetailData.total_items || 0,
      // P14: total_score from declared metadata (doc_metadata or wave2 response)
      total_score: examDetailData?.total_score ?? examDetailData?.doc_metadata?.total_score ?? null,
      exam_title: examDetailData.exam_title || "",
      academic_year: course.year || examDetailData.academic_year || "",
      semester: course.semester || examDetailData.semester || "",
      exam_type: examDetailData?.examType || examDetailData?.exam_type || "",
      linkedPlanId: examDetailData?.linkedPlanId || examDetailData?.linked_plan_id || undefined,
    });
    setCurrentPage(1);
    // P14-followup: surface exam-vs-course disagreements in the detail modal
    // too. Persisted metadata may have been saved with the old (extracted)
    // value, so we compare the extracted fields directly (no confidence gate
    // here — the values were already trusted enough to persist).
    setDetailMismatches(detectMismatches(
      {
        subject_area: examDetailData.subject_area,
        grade_label: examDetailData.grade_label,
        academic_year: examDetailData.academic_year,
        semester: examDetailData.semester,
      },
      {
        subject_area: SUBJECT_EN_TO_THAI[course.subject] || course.subject || null,
        grade_label: course.grade || null,
        academic_year: course.year || null,
        semester: course.semester || null,
      }
    ));
    setDetailMismatchDismissed(false);
  }, [examDetailData]); // eslint-disable-line react-hooks/exhaustive-deps

  const updateItem = (idx: number, field: string, val: any) =>
    setEditedItems(prev => prev.map((it, i) => i === idx ? { ...it, [field]: val } : it));

  // ── Question Insert / Duplicate / Delete helpers ──
  const BLANK_QUESTION = {
    title: "",
    question_text: "",
    question_type: "multiple_choice",
    choices: { A: "", B: "", C: "", D: "" },
    correct_answer: "",
    assessment_type: "summative",
    max_score: 1,
    difficulty_level: "medium",
    bloom_level: "understand",
    language_skills: [] as string[],
    suggested_indicators: [] as string[],
  };

  const insertQuestionAfter = (afterIdx: number) => {
    setEditedItems(prev => {
      const next = [...prev];
      next.splice(afterIdx + 1, 0, { ...BLANK_QUESTION });
      return next;
    });
  };

  const duplicateQuestion = (idx: number) => {
    setEditedItems(prev => {
      const clone = JSON.parse(JSON.stringify(prev[idx]));
      delete clone.id;
      const next = [...prev];
      next.splice(idx + 1, 0, clone);
      return next;
    });
  };

  const deleteQuestion = (idx: number) => {
    setEditedItems(prev => prev.filter((_, i) => i !== idx));
  };

  // ── Answer Key Tab state ──
  const [answerKeyExamId, setAnswerKeyExamId] = useState<string | null>(null);
  const [answerKeyMap, setAnswerKeyMap] = useState<Record<number, string>>({});
  const answerKeyRefs = useRef<Array<HTMLElement | null>>([]);
  const [answerKeySaved, setAnswerKeySaved] = useState(false);
  const [answerKeyDbItems, setAnswerKeyDbItems] = useState<any[]>([]);
  const [answerKeyTypeOverrides, setAnswerKeyTypeOverrides] = useState<Record<number, string>>({});

  const setAnswerKey = (idx: number, val: string) => {
    setAnswerKeyMap(prev => ({ ...prev, [idx]: val }));
    setAnswerKeySaved(false);
  };

  const focusNextAnswerKey = (idx: number) => {
    const next = answerKeyRefs.current[idx + 1];
    if (next) {
      next.focus();
    }
  };

  // ── Cross-tab pre-fill ──
  const [prefilledAssessmentId, setPrefilledAssessmentId] = useState<string | null>(null);
  const [popupItem, setPopupItem] = useState<UploadedFile | null>(null);
  const [popupType, setPopupType] = useState<"plan" | "exam" | "score" | null>(null);

  // ── Lesson Plan Detail Popup ──
  const [lpPopupId, setLpPopupId] = useState<string | null>(null);
  const lpPopupIdRef = useRef<string | null>(null);
  const lpPopupStatusRef = useRef<string | null>(null);
  useEffect(() => { lpPopupIdRef.current = lpPopupId; }, [lpPopupId]);
  const [lpPopupData, setLpPopupData] = useState<any>(null);
  const [lpObjectives, setLpObjectives] = useState<any[]>([]);
  const [lpAssessments, setLpAssessments] = useState<any[]>([]);
  // P12d F3: refs so the polling callback can read current popup state
  // without re-subscribing (avoids stale closure / re-creating callback).
  const lpObjectivesRef = useRef<any[]>([]);
  const lpAssessmentsRef = useRef<any[]>([]);
  useEffect(() => { lpObjectivesRef.current = lpObjectives; }, [lpObjectives]);
  useEffect(() => { lpAssessmentsRef.current = lpAssessments; }, [lpAssessments]);
  const [lpIndicatorDetails, setLpIndicatorDetails] = useState<any[]>([]);
  const [lpLoading, setLpLoading] = useState(false);
  // P12f F7: surface HTTP errors instead of swallowing them silently
  // (the previous `catch {}` made fetch failures look like a permanent
  // "กำลังโหลด…" hang). lpLoadError shows a red banner with a retry
  // button; lpSectionFallback marks a section that retried N times and
  // still came back empty (DB has rows but the GET keeps returning []).
  const [lpLoadError, setLpLoadError] = useState(false);
  const [lpSectionFallback, setLpSectionFallback] = useState<{ objectives: boolean; assessments: boolean }>({ objectives: false, assessments: false });
  // P12f F6/F7: bounded one-shot re-fetch bookkeeping. emptyStreak counts
  // consecutive empty results; refetchTimer holds the pending 1.5s retry.
  const lpEmptyStreakRef = useRef(0);
  const lpRefetchTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const [lpVerifying, setLpVerifying] = useState(false);
  const [lpReExtracting, setLpReExtracting] = useState(false);
  const [lpActiveTab, setLpActiveTab] = useState<"metadata" | "content" | "original">("metadata");
  const [lpExtractedText, setLpExtractedText] = useState<string | null>(null);
  const [lpExtractedFilename, setLpExtractedFilename] = useState<string | null>(null);
  const [lpExtractedTextLoading, setLpExtractedTextLoading] = useState(false);
  const [lpTokenIn, setLpTokenIn] = useState<number | null>(null);
  const [lpTokenOut, setLpTokenOut] = useState<number | null>(null);
  const [lpCostThb, setLpCostThb] = useState<number | null>(null);
  const lpExtractedTextFetchedRef = useRef<string | null>(null);

  // P12f F5/F6/F7/F9: shared structured-data fetcher used by openLpPopup,
  // the polling auto-refresh (F3), and the one-shot 1.5s retry. Decouples
  // objectives from assessments via allSettled (one slow/failing endpoint
  // no longer blocks the other), surfaces HTTP errors instead of swallowing
  // them, and schedules a fast 1.5s re-fetch when the result is empty
  // despite positive backend counts (the race that P12e's 3s poll caught
  // too slowly). Bounded to MAX_EMPTY_STREAK retries per popup open.
  const MAX_EMPTY_STREAK = 4;
  const clearLpRefetchTimer = () => {
    if (lpRefetchTimerRef.current) {
      clearTimeout(lpRefetchTimerRef.current);
      lpRefetchTimerRef.current = null;
    }
  };
  const runLpStructuredFetch = useCallback(async (
    planId: string,
    opts?: { setLoadingOnError?: boolean },
  ) => {
    const setLoadingOnError = opts?.setLoadingOnError ?? false;
    // P12f F9: time the fetch so we can warn on slow calls (>3s) — helps
    // diagnose whether the hang is a backend/proxy issue vs a frontend race.
    const t0 = Date.now();
    try {
      // P12f F5: allSettled — objectives and assessments load independently.
      // A slow/failed assessment-items call no longer blocks objectives
      // (Promise.all fast-fail used to leave BOTH sections on "กำลังโหลด…").
      const [objSettled, assSettled] = await Promise.allSettled([
        kruApi.getLearningObjectives(planId),
        kruApi.getAssessmentItems(planId, undefined, undefined, "lesson_plan"),
      ]);
      const elapsed = Date.now() - t0;
      if (elapsed > 3000) {
        console.warn(`[KRU] slow popup structured fetch: ${elapsed}ms (plan=${planId})`);
      }
      const objItems = objSettled.status === "fulfilled"
        ? ((objSettled.value as any)?.data?.items || [])
        : [];
      const assItems = assSettled.status === "fulfilled"
        ? ((assSettled.value as any)?.data?.items || [])
        : [];
      if (objSettled.status === "rejected") {
        console.warn("[KRU] popup getLearningObjectives failed:", objSettled.reason);
      }
      if (assSettled.status === "rejected") {
        console.warn("[KRU] popup getAssessmentItems failed:", assSettled.reason);
      }
      setLpObjectives(objItems);
      setLpAssessments(assItems);
      setLpLoadError(false);
      // P12f F6/F7: if backend counts are positive but this fetch came back
      // empty (race), schedule a fast 1.5s retry instead of waiting for the
      // 3s poll. Stop after MAX_EMPTY_STREAK consecutive empties and mark
      // the section as fallback so the popup shows "โหลดไม่สำเร็จ — โหลดซ้ำ"
      // instead of an infinite spinner.
      const matched = lessonPlansRaw.find((p: any) => p.id === planId);
      const objCount = matched?.objective_count ?? 0;
      const assessCount = matched?.assessment_count ?? 0;
      const objEmpty = objCount > 0 && objItems.length === 0;
      const assEmpty = assessCount > 0 && assItems.length === 0;
      if (objEmpty || assEmpty) {
        lpEmptyStreakRef.current += 1;
        if (lpEmptyStreakRef.current >= MAX_EMPTY_STREAK) {
          setLpSectionFallback({ objectives: objEmpty, assessments: assEmpty });
        } else if (lpPopupIdRef.current === planId) {
          clearLpRefetchTimer();
          lpRefetchTimerRef.current = setTimeout(() => {
            if (lpPopupIdRef.current === planId) {
              runLpStructuredFetch(planId);
            }
          }, 1500);
        }
      } else {
        lpEmptyStreakRef.current = 0;
        setLpSectionFallback({ objectives: false, assessments: false });
      }
    } catch (err) {
      console.warn("[KRU] popup structured fetch failed:", err);
      setLpLoadError(true);
      if (setLoadingOnError) setLpLoading(false);
    }
  }, [lessonPlansRaw]);

  const handleLpReload = useCallback(async () => {
    // P12f F7: manual retry from the popup's "ลองอีกครั้ง" / "โหลดซ้ำ" buttons.
    // Resets error/fallback state and the empty-streak counter so the
    // bounded auto-retry can run again.
    setLpLoadError(false);
    setLpSectionFallback({ objectives: false, assessments: false });
    lpEmptyStreakRef.current = 0;
    clearLpRefetchTimer();
    if (lpPopupIdRef.current) {
      setLpLoading(true);
      try {
        await runLpStructuredFetch(lpPopupIdRef.current);
      } finally {
        setLpLoading(false);
      }
    }
  }, [runLpStructuredFetch]);

  const openLpPopup = async (planId: string) => {
    setLpPopupId(planId);
    setLpLoading(true);
    setLpObjectives([]);
    setLpAssessments([]);
    setLpIndicatorDetails([]);
    setLpActiveTab("metadata");
    setLpExtractedText(null);
    setLpExtractedFilename(null);
    setLpTokenIn(null);
    setLpTokenOut(null);
    setLpCostThb(null);
    lpExtractedTextFetchedRef.current = null;
    lpPopupStatusRef.current = null;
    // P12f F6/F7: reset retry bookkeeping for this open.
    lpEmptyStreakRef.current = 0;
    setLpLoadError(false);
    setLpSectionFallback({ objectives: false, assessments: false });
    clearLpRefetchTimer();

    // Immediately fallback to existing raw or simplified plan in state
    const existingRaw = lessonPlansRaw.find((p: any) => p.id === planId);
    if (existingRaw) {
      setLpPopupData(existingRaw);
    } else {
      const existingSimple = lessonPlans.find((p: any) => p.id === planId);
      if (existingSimple) {
        setLpPopupData({
          id: existingSimple.id,
          title: existingSimple.title,
          description: existingSimple.objectives,
          processing_status: existingSimple.status,
        });
      } else {
        setLpPopupData(null);
      }
    }

    try {
      // P12f F5: plan list fetch stays on Promise.all with the structured
      // fetcher (the plan list is the source of objective/assessment counts
      // used by the empty-race retry, so it must complete first). The
      // structured fetcher itself uses allSettled internally.
      const planRes = await kruApi.getLessonPlans(courseAcademicContextId || courseId || undefined, course.source === "classrooms" ? course.id : undefined);
      const plans = (planRes as any)?.data?.items || [];
      const fetchedPlan = plans.find((p: any) => p.id === planId);
      if (fetchedPlan) {
        setLpPopupData(fetchedPlan);
        lpPopupStatusRef.current = fetchedPlan.processing_status;

        // Fetch OBEC indicator details if the plan has indicator IDs
        const indicatorIds = fetchedPlan.obec_indicator_ids;
        if (Array.isArray(indicatorIds) && indicatorIds.length > 0) {
          try {
            const indRes = await kruApi.getOBECIndicatorsByIds(indicatorIds);
            setLpIndicatorDetails((indRes as any)?.data?.items || []);
          } catch {
            setLpIndicatorDetails([]);
          }
        }
      }
      await runLpStructuredFetch(planId);
    } catch (err) {
      console.error("Failed to fetch fresh lesson plan details:", err);
    } finally {
      setLpLoading(false);
    }
  };


  const closeLpPopup = () => {
    setLpPopupId(null);
    setLpPopupData(null);
    setLpObjectives([]);
    setLpAssessments([]);
    setLpActiveTab("metadata");
    setLpExtractedText(null);
    setLpExtractedFilename(null);
    setLpTokenIn(null);
    setLpTokenOut(null);
    setLpCostThb(null);
    lpExtractedTextFetchedRef.current = null;
    lpPopupStatusRef.current = null;
    // P12f F6: cancel any pending one-shot retry and reset error/fallback
    // state so a future open starts clean.
    clearLpRefetchTimer();
    lpEmptyStreakRef.current = 0;
    setLpLoadError(false);
    setLpSectionFallback({ objectives: false, assessments: false });
  };

  const handleLpTabSwitch = async (tab: "metadata" | "content" | "original") => {
    setLpActiveTab(tab);
    if (tab === "original" && lpPopupId && lpExtractedTextFetchedRef.current !== lpPopupId) {
      lpExtractedTextFetchedRef.current = lpPopupId;
      setLpExtractedTextLoading(true);
      try {
        const res = await kruApi.getExtractedText(lpPopupId);
        const data = (res as any)?.data;
        setLpExtractedText(data?.extracted_text ?? null);
        setLpExtractedFilename(data?.filename ?? null);
        setLpTokenIn(data?.token_in ?? null);
        setLpTokenOut(data?.token_out ?? null);
        setLpCostThb(data?.cost_thb ?? null);
      } catch {
        // V2.x: surface the fetch failure so the popup shows the retry banner
        // instead of the misleading "ยังไม่มีข้อความต้นฉบับที่สกัดไว้" empty state.
        // handleLpReload resets lpExtractedTextFetchedRef so the user can retry.
        setLpExtractedText(null);
        setLpExtractedFilename(null);
        setLpTokenIn(null);
        setLpTokenOut(null);
        setLpCostThb(null);
        setLpLoadError(true);
      } finally {
        setLpExtractedTextLoading(false);
      }
    }
  };

  const handleVerifyLessonPlan = async () => {
    if (!lpPopupId) return;
    setLpVerifying(true);
    try {
      await kruApi.verifyLessonPlan(lpPopupId);
      setLessonPlans(prev => prev.map(p =>
        p.id === lpPopupId ? { ...p, status: "verified" as LessonPlan["status"] } : p
      ));
      setLpPopupData((prev: any) => prev ? { ...prev, processing_status: "verified" } : prev);
    } catch {
      alert("ไม่สามารถยืนยันแผนได้");
    } finally {
      setLpVerifying(false);
    }
  };

  const handleReExtract = async () => {
    if (!lpPopupId) return;
    setLpReExtracting(true);
    try {
      await kruApi.reExtractLessonPlan(lpPopupId);
      setLpPopupData((prev: any) => prev ? { ...prev, processing_status: "pending" } : prev);
      setLessonPlans(prev => prev.map(p =>
        p.id === lpPopupId ? { ...p, status: "pending" as LessonPlan["status"] } : p
      ));
      setLpObjectives([]);
      setLpAssessments([]);
      lpPopupStatusRef.current = "pending";
      // P12f F6: reset retry bookkeeping for the new extraction run.
      clearLpRefetchTimer();
      lpEmptyStreakRef.current = 0;
      setLpLoadError(false);
      setLpSectionFallback({ objectives: false, assessments: false });
      // Auto-refresh will pick up the new status via polling
    } catch {
      alert("ไม่สามารถสั่งสกัดข้อมูลใหม่ได้");
    } finally {
      setLpReExtracting(false);
    }
  };

  const [course, setCourse] = useState<Course>({
    id: "", name: "", subject: "", grade: "", year: "", semester: "", studentCount: 0, color: "#3b82f6",
  });
  // P16-audit (C2.1/C3.2): surface course-load failures. Without this, a
  // missing/empty academic_contexts response left the workspace header blank
  // with no clue that the lookup itself failed. Also try classrooms first
  // because the primary student-creation flow writes to `classrooms`, not
  // `academic_contexts`.
  const [courseLoadError, setCourseLoadError] = useState<string | null>(null);

  // V2.x: when the course card is classroom-backed, we resolve (find-or-create)
  // an AcademicContext + Project so the lesson-plan pipeline can run. These
  // hold the resolved ids; null until resolved (or not needed for academic_contexts).
  const [courseAcademicContextId, setCourseAcademicContextId] = useState<string | null>(null);
  const [courseProjectId, setCourseProjectId] = useState<string | null>(null);

  // Load current course from API
  useEffect(() => {
    async function load() {
      setCourseLoadError(null);
      // No course selected (e.g. user landed on /workspace with no ?course=
      // param, or a pending-task link had no resolvable id). Show a clear
      // "please pick a course" message instead of the misleading
      // "ไม่พบห้องเรียน (id: )" error which implies the course was deleted.
      if (!courseId) {
        setCourse({
          id: "", name: "", subject: "", grade: "", year: "", semester: "", studentCount: 0, color: "#3b82f6",
        });
        setCourseAcademicContextId(null);
        setCourseProjectId(null);
        setCourseLoadError("ยังไม่ได้เลือกวิชาเรียน — กรุณาเลือกวิชาจากหน้าจัดการวิชา");
        return;
      }
      try {
        const found = await loadCourseByIdWithFallback(courseId);
        if (found) {
          const loadedCourse = {
            id: found.id,
            name: found.name,
            subject: found.subject_area,
            grade: found.grade_label || "ป.1",
            year: found.academic_year || "2567",
            semester: found.semester || "1",
            studentCount: found.student_count ?? found.class_size ?? 0,
            projectId: found.project_id || undefined,
            color: "#3b82f6",
            source: found.source,
          };
          console.log("[ID-VALIDATION] workspace course loaded:", { id: loadedCourse.id, projectId: loadedCourse.projectId, source: found.source });
          setCourse(loadedCourse);

          // V2.x: classroom-backed cards have no project/context — resolve now.
          if (found.source === "classrooms") {
            try {
              const res = await kruApi.resolveClassroomAcademicContext(found.id);
              const data = (res as any)?.data || {};
              setCourseAcademicContextId(data.id || found.id);
              setCourseProjectId(data.project_id || null);
              // Root fix: also stamp project_id onto `course` so every consumer
              // that reads `course.projectId` (refreshDocuments effect,
              // handleExamUpload, etc.) sees the resolved value. Without this,
              // classroom-backed cards have course.projectId === undefined
              // forever (normalizeClassroom never sets it), causing
              // "ไม่พบ project ของการ์ดวิชา" on exam upload and silently skipped
              // document loads.
              if (data.project_id) {
                setCourse((prev) => ({ ...prev, projectId: data.project_id }));
              }
              console.log("[ID-VALIDATION] classroom→ctx resolved:", data);
            } catch (err: any) {
              console.error("[workspace] resolve classroom academic context failed:", err);
              setCourseLoadError(
                err?.response?.data?.detail || err?.message || "ไม่สามารถเตรียมบริบทวิชาเรียนสำหรับห้องเรียนนี้ได้"
              );
            }
          } else {
            setCourseAcademicContextId(found.id);
            setCourseProjectId(found.project_id || null);
          }
        } else {
          setCourseLoadError(
            `ไม่พบห้องเรียน (id: ${courseId}) ในระบบ — อาจถูกลบ หรือสร้างโดยผู้ใช้อื่น`
          );
        }
      } catch (err: any) {
        console.error("[workspace] Failed to load course header:", err);
        setCourseLoadError(
          err?.response?.data?.detail || err?.message || "โหลดข้อมูลห้องเรียนไม่สำเร็จ"
        );
      }
    }
    load();
  }, [courseId]);

  // ── SUBJECT/GRADE options + mappings (declared early for use in effects) ──
  // OBEC canonical 8 core subjects — single source of truth from @/lib/constants/obec
  const SUBJECT_OPTIONS = OBEC_CANONICAL_SUBJECT_LIST;
  const GRADE_OPTIONS = ["ป.1", "ป.2", "ป.3", "ป.4", "ป.5", "ป.6", "ม.1", "ม.2", "ม.3", "ม.4", "ม.5", "ม.6"];

  // Mapping: English subject_area (from AcademicContext) → Thai canonical label (for dropdown)
  // Uses normalizeSubjectName() so legacy codes/short forms map to OBEC canonical names
  const SUBJECT_EN_TO_THAI: Record<string, string> = {
    mathematics: normalizeSubjectName("mathematics"),
    science: normalizeSubjectName("science"),
    science_additional: normalizeSubjectName("วิทยาศาสตร์เพิ่มเติม"),
    thai: normalizeSubjectName("ภาษาไทย"),
    social_studies: normalizeSubjectName("social_studies"),
    geography: normalizeSubjectName("ภูมิศาสตร์"),
    foreign_language: normalizeSubjectName("foreign_language"),
    art: normalizeSubjectName("arts"),
    arts: normalizeSubjectName("arts"),
    music: normalizeSubjectName("music"),
    technology: normalizeSubjectName("technology"),
    health: normalizeSubjectName("สุขศึกษา"),
    physical_education: normalizeSubjectName("physical_education"),
    health_physical: normalizeSubjectName("health_physical"),
    career: normalizeSubjectName("career"),
    career_technology: normalizeSubjectName("career_technology"),
  };

  // Only show missing-field warnings for fields that have UI inputs in the exam scan preview
  const EXAM_SCAN_FIELDS = ["subject_area", "grade_label", "academic_year", "semester", "exam_title", "total_items"];

  // P14-followup: detect fields where the extracted exam value disagrees
  // with the bound course card. Only flag a mismatch when both sides have a
  // value and (for the scan path) the extraction confidence is high enough
  // to trust the extracted value as a real signal rather than noise. The
  // subject_area is normalized on both sides before comparison so legacy
  // codes ("foreign_language") map to the OBEC canonical Thai name.
  const detectMismatches = (
    examValues: { subject_area?: string | null; grade_label?: string | null; academic_year?: string | null; semester?: string | null },
    courseValues: { subject_area?: string | null; grade_label?: string | null; academic_year?: string | null; semester?: string | null },
    conf?: Record<string, number>
  ): CourseMismatch[] => {
    const out: CourseMismatch[] = [];
    const fields: Array<{ field: keyof typeof examValues; label: string; normalize?: boolean }> = [
      { field: "subject_area", label: "สาระวิชา", normalize: true },
      { field: "grade_label", label: "ระดับชั้น" },
      { field: "academic_year", label: "ปีการศึกษา" },
      { field: "semester", label: "ภาคเรียน" },
    ];
    for (const f of fields) {
      let examVal = (examValues as any)[f.field] as string | null | undefined;
      const courseVal = (courseValues as any)[f.field] as string | null | undefined;
      if (f.normalize && examVal) examVal = normalizeSubjectName(examVal);
      const normCourse = courseVal && f.normalize ? normalizeSubjectName(courseVal) : courseVal;
      if (!examVal || !normCourse) continue;
      // Skip low-confidence scan values — they may be hallucinated.
      if (conf && (conf[f.field] ?? 0) < 0.75) continue;
      if (String(examVal).trim() !== String(normCourse).trim()) {
        out.push({ field: String(f.field), label: f.label, examValue: String(examVal), courseValue: String(normCourse) });
      }
    }
    return out;
  };

  // Source badge helper for exam metadata fields
  const renderSourceBadge = (field: string, value: any) => {
    const src = fieldSources[field];
    if (!value || value === "" || value === 0 || value === null) {
      return <span className="text-xxs px-1.5 py-0.5 rounded-full bg-amber-100 dark:bg-amber-950 text-amber-700 dark:text-amber-300">กรอกเอง</span>;
    }
    if (src === "exam") return <span className="text-xxs px-1.5 py-0.5 rounded-full bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300">จากข้อสอบ</span>;
    if (src === "plan") return <span className="text-xxs px-1.5 py-0.5 rounded-full bg-blue-100 dark:bg-blue-950 text-blue-700 dark:text-blue-300">จากแผน</span>;
    if (src === "course") return <span className="text-xxs px-1.5 py-0.5 rounded-full bg-muted text-muted-foreground">จากการ์ดวิชา</span>;
    return <span className="text-xxs px-1.5 py-0.5 rounded-full bg-amber-100 dark:bg-amber-950 text-amber-700 dark:text-amber-300">กรอกเอง</span>;
  };

  // ── Auto-fill editedScanFields from Course Context on load ──
  useEffect(() => {
    if (course.id) {
      setEditedScanFields(prev => ({
        ...prev,
        subject_area: prev.subject_area || SUBJECT_EN_TO_THAI[course.subject] || course.subject || null,
        grade_label: prev.grade_label || course.grade || null,
        academic_year: prev.academic_year || course.year || null,
        semester: prev.semester || course.semester || null,
      }));
      setFieldSources(prev => {
        const next: Record<string, FieldSource> = { ...prev };
        if (!next.subject_area && (SUBJECT_EN_TO_THAI[course.subject] || course.subject)) next.subject_area = "course";
        if (!next.grade_label && course.grade) next.grade_label = "course";
        if (!next.academic_year && course.year) next.academic_year = "course";
        if (!next.semester && course.semester) next.semester = "course";
        return next;
      });
    }
  }, [course.id]); // eslint-disable-line react-hooks/exhaustive-deps

  // ── Auto-fill TabPerformance defaults from Course Context ──
  useEffect(() => {
    if (course.id) {
      // Default examDate to today (ISO yyyy-mm-dd) if not set
      if (!examDate) {
        const today = new Date();
        const yyyy = today.getFullYear();
        const mm = String(today.getMonth() + 1).padStart(2, "0");
        const dd = String(today.getDate()).padStart(2, "0");
        setExamDate(`${yyyy}-${mm}-${dd}`);
      }
    }
  }, [course.id]); // eslint-disable-line react-hooks/exhaustive-deps

  // ── P2: Wire examType (TabAssessment) → assessmentType (TabPerformance) ──
  useEffect(() => {
    if (examType && !assessmentType) {
      setAssessmentType(examType);
    }
  }, [examType]); // eslint-disable-line react-hooks/exhaustive-deps

  // ── Lesson Plans & Documents ──
  const [lessonPlans, setLessonPlans] = useState<LessonPlan[]>([]);
  const [documents, setDocuments] = useState<UploadedFile[]>([]);
  const [loadingWorkspace, setLoadingWorkspace] = useState(false);

  // Helper: fetch real assessment item count for a document by document_id.
  const fetchActualItemCount = useCallback(async (doc: UploadedFile): Promise<number | null> => {
    try {
      const res = await kruApi.getAssessmentItems(undefined, doc.id);
      return (res as any)?.data?.total ?? 0;
    } catch {
      return null;
    }
  }, []);

  useEffect(() => {
    if (!courseId) return;
    clearApiCache();
    let cancelled = false;
    async function loadWorkspace() {
      setLoadingWorkspace(true);
      try {
        // Fetch lesson plans
        const lpRes = await kruApi.getLessonPlans(courseAcademicContextId || courseId || undefined, course.source === "classrooms" ? course.id : undefined);
        const lpItems = (lpRes as any)?.data?.items || [];
        if (!cancelled) {
          setLessonPlansRaw(lpItems);
          setLessonPlans(lpItems.map((lp: any) => ({
            id: lp.id,
            title: lp.title || lp.unit_title || "ไม่มีชื่อ",
            // P12c: prefer learning_objectives_text (populated by Phase 3)
            // over description (which is never written by the pipeline).
            objectives: lp.learning_objectives_text || lp.description || "",
            status: (lp.processing_status as LessonPlan["status"]) || "pending",
            document_id: lp.document_id ?? null,
            extraction_error: lp.extraction_error ?? null,
            objective_count: lp.objective_count ?? 0,
            assessment_count: lp.assessment_count ?? 0,
          })));
        }
        // Documents are fetched by refreshDocuments after course.projectId is loaded
        // to avoid showing documents from other courses during the initial flash period.
      } catch {
        if (!cancelled) {
          setLessonPlans([]);
          setDocuments([]);
        }
      } finally {
        if (!cancelled) setLoadingWorkspace(false);
      }
    }
    loadWorkspace();
    return () => { cancelled = true; };
  }, [courseId]);

  // Fetch assessment items from DB when answerKeyExamId changes
  useEffect(() => {
    if (!answerKeyExamId) {
      setAnswerKeyDbItems([]);
      return;
    }
    const sd = (() => {
      try { return JSON.parse(localStorage.getItem(`examScan_${answerKeyExamId}`) || "null"); }
      catch { return null; }
    })();
    const doc = documents.find(d => d.id === answerKeyExamId);
    const planId = sd?.linkedPlanId || doc?.linkedPlanId || linkedPlanId;
    if (planId) {
      kruApi.getAssessmentItems(planId, answerKeyExamId, undefined, "exam").then((res: any) => {
        const dbItems = res?.data?.items || [];
        setAnswerKeyDbItems(dbItems);
      }).catch(() => setAnswerKeyDbItems([]));
    } else if (answerKeyExamId) {
      kruApi.getAssessmentItems(undefined, answerKeyExamId, undefined, "exam").then((res: any) => {
        const dbItems = res?.data?.items || [];
        setAnswerKeyDbItems(dbItems);
      }).catch(() => setAnswerKeyDbItems([]));
    } else {
      setAnswerKeyDbItems([]);
    }
  }, [answerKeyExamId, linkedPlanId, documents]);


  // ── Auto-refresh polling ──
  const pollIntervalRef = useRef<NodeJS.Timeout | null>(null);
  const isPollingRef = useRef(false);

  // P12g: prevent /kru/assessment-items 429 flood. The previous behavior fired
  // one getAssessmentItems(document_id) request per document on every 3s poll
  // tick (~300 req/min for 15 docs), exhausting the backend's 60 req/min
  // per-path KRU rate limit and starving the lesson-plan popup's own
  // assessment-items fetch. We now cache counts per (doc.id, doc.status) and
  // throttle aggregate refreshes to once per 30s; only documents whose status
  // changed (e.g. pending → completed) or that are newly seen get re-counted.
  const countedDocStatusRef = useRef<Record<string, string>>({});
  const lastCountRefreshRef = useRef(0);
  const COUNT_REFRESH_MIN_INTERVAL_MS = 30000;

  const refreshLessonPlans = useCallback(async () => {
    try {
      const lpRes = await kruApi.getLessonPlans(courseAcademicContextId || courseId || undefined, course.source === "classrooms" ? course.id : undefined);
      const lpItems = (lpRes as any)?.data?.items || [];
      setLessonPlansRaw(lpItems);
      setLessonPlans(lpItems.map((lp: any) => ({
        id: lp.id,
        title: lp.title || lp.unit_title || "ไม่มีชื่อ",
        // P12c: prefer learning_objectives_text (populated by Phase 3)
        objectives: lp.learning_objectives_text || lp.description || "",
        status: (lp.processing_status as LessonPlan["status"]) || "pending",
        document_id: lp.document_id ?? null, // P9: from backend _assessment_lesson.py
        extraction_error: lp.extraction_error ?? null, // P12: partial/failed extraction hint
        objective_count: lp.objective_count ?? 0, // P12c: data-presence gate
        assessment_count: lp.assessment_count ?? 0, // P12c: data-presence gate
      })));

      // Auto-refresh objectives for currently open popup modal only when status changes
      if (lpPopupIdRef.current) {
        const activeId = lpPopupIdRef.current;
        const matched = lpItems.find((lp: any) => lp.id === activeId);
        if (matched) {
          const prevStatus = lpPopupStatusRef.current;
          const newStatus = matched.processing_status;
          const statusChanged = prevStatus !== newStatus;
          // P12d F3: also re-fetch when status is completed/extracted but the
          // popup's structured data is still empty even though the list
          // response reports positive counts (race: backend committed, but
          // the previous popup fetch returned empty). This closes the window
          // where the popup shows "ยังไม่มีรายการประเมิน" right after the
          // card already flipped to "รอยืนยัน".
          const doneStatus = newStatus === "completed" || newStatus === "extracted";
          const objCount = matched.objective_count ?? 0;
          const assessCount = matched.assessment_count ?? 0;
          const objStillEmpty = objCount > 0 && lpObjectivesRef.current.length === 0;
          const assStillEmpty = assessCount > 0 && lpAssessmentsRef.current.length === 0;
          const structuredEmpty = objStillEmpty || assStillEmpty;
          // P12f F7: skip the refetch if both empty sections have already
          // hit the fallback cap — the popup is showing "โหลดไม่สำเร็จ —
          // โหลดซ้ำ" and the user can retry manually. Without this guard
          // polling would churn network forever against a broken endpoint.
          const bothFallback = (!objStillEmpty || lpSectionFallback.objectives)
            && (!assStillEmpty || lpSectionFallback.assessments);
          const needsRefetch = (statusChanged || (doneStatus && structuredEmpty)) && !bothFallback;
          if (needsRefetch) {
            // Status changed — extraction finished or state transitioned → refresh popup
            lpPopupStatusRef.current = newStatus;
            setLpPopupData(matched);
            // P12e F4c: set lpLoading only on statusChanged (covers the
            // pending→completed transition where partial content flash must
            // be hidden). On structuredEmpty re-fetches (polling catches a
            // race where the first fetch returned empty), do NOT toggle
            // lpLoading — the popup already shows per-section loading
            // indicators (objectivesPending / assessmentsPending) and a
            // full-popup spinner every 3s would flicker.
            if (statusChanged) setLpLoading(true);
            try {
              // P12f F5/F6/F7: delegate to the shared fetcher (allSettled,
              // fast 1.5s retry on empty, bounded fallback, error logging).
              await runLpStructuredFetch(activeId);
            } finally {
              if (statusChanged) setLpLoading(false);
            }
          }
          // Status unchanged and structured data present — do NOT refresh
          // to avoid wiping existing popup data.
        }
      }
    } catch {
      // silent
    }
  }, [courseId, runLpStructuredFetch, lpSectionFallback]);

  const refreshDocuments = useCallback(async () => {
    try {
      // V2.x: prefer courseProjectId (set after classroom resolve) so
      // classroom-backed cards load documents before course.projectId is
      // stamped. Falls back to course.projectId for academic_contexts cards.
      const projectId = courseProjectId || course.projectId;
      console.log("[ID-VALIDATION] refreshDocuments projectId=", projectId, "courseProjectId=", courseProjectId, "course.projectId=", course.projectId);
      if (!projectId) {
        console.log("[ID-VALIDATION] refreshDocuments skipped: projectId not loaded yet");
        return;
      }
      const docRes = await kruApi.getDocuments(projectId, 100);
      const docItems = (docRes as any)?.data?.documents || [];
      console.log("[ID-VALIDATION] documents fetched count=", docItems.length, "projectId=", projectId);
      const initialDocs = docItems.map((doc: any) => ({
        id: doc.id,
        filename: doc.filename || doc.original_filename || "ไม่มีชื่อ",
        examName: doc.metadata?.exam_name || doc.doc_metadata?.exam_name || "",
        totalItems: doc.metadata?.total_items || doc.doc_metadata?.total_items || 0,
        // P14: declared total_score from doc_metadata (set by wave2)
        totalScore: doc.doc_metadata?.total_score ?? doc.metadata?.total_score ?? null,
        linkedPlanId: doc.metadata?.linked_plan_id || doc.doc_metadata?.linked_plan_id || "",
        uploadTime: doc.created_at ? new Date(doc.created_at).toLocaleDateString("th-TH") : "",
        uploader: "",
        fileSize: doc.file_size ? `${(doc.file_size / 1024 / 1024).toFixed(1)} MB` : "",
        status: mapDocStatus(doc.processing_status),
        linkedPlanIds: [],
        linkedExamIds: [],
        examType: doc.metadata?.exam_type || doc.doc_metadata?.exam_type || "",
        planName: "",
        className: "",
        scoreName: "",
        subject_area: doc.metadata?.subject_area || doc.doc_metadata?.subject_area || "",
        grade_label: doc.metadata?.grade_label || doc.doc_metadata?.grade_label || "",
        exam_title: doc.metadata?.exam_title || doc.doc_metadata?.exam_title || "",
        academic_year: doc.metadata?.academic_year || doc.doc_metadata?.academic_year || "",
        semester: doc.metadata?.semester || doc.doc_metadata?.semester || "",
        obec_coverage: doc.metadata?.obec_coverage || doc.doc_metadata?.obec_coverage || null,
        parts: doc.metadata?.parts || doc.doc_metadata?.parts || null,
        metadata: doc.metadata || doc.doc_metadata || {},
        // P9: dataset consent + source_type from backend
        consent_for_training: !!doc.consent_for_training,
        source_type: doc.source_type ?? null,
      }));
      setDocuments(initialDocs);
      // P12g: only re-fetch assessment-item counts for documents whose status
      // changed since last count (or that are newly seen), and throttle the
      // whole aggregate refresh to once per 30s. This stops the per-poll
      // parallel burst of getAssessmentItems(document_id) requests that was
      // hitting the backend's 60 req/min KRU rate limit and 429-ing the
      // lesson-plan popup's own assessment-items fetch.
      const now = Date.now();
      const throttleOk = now - lastCountRefreshRef.current > COUNT_REFRESH_MIN_INTERVAL_MS;
      if (throttleOk) {
        lastCountRefreshRef.current = now;
        const docsToCount = initialDocs.filter((doc: UploadedFile) => {
          const prev = countedDocStatusRef.current[doc.id];
          return prev !== doc.status;
        });
        if (docsToCount.length > 0) {
          // Bounded concurrency: process in small batches to avoid a burst
          // even when many docs change status at once (e.g. initial load).
          const BATCH = 3;
          const counts: Array<{ id: string; actual: number | null }> = [];
          for (let i = 0; i < docsToCount.length; i += BATCH) {
            const batch = docsToCount.slice(i, i + BATCH);
            const batchCounts = await Promise.all(batch.map(async (doc: UploadedFile) => {
              const actual = await fetchActualItemCount(doc);
              return { id: doc.id, actual };
            }));
            counts.push(...batchCounts);
          }
          setDocuments(prev => prev.map(doc => {
            const found = counts.find(c => c.id === doc.id);
            if (found && found.actual !== null && found.actual !== undefined) {
              return { ...doc, totalItems: found.actual };
            }
            return doc;
          }));
          // Mark counted only for docs whose fetch succeeded (actual !== null);
          // failed fetches stay un-counted so they can retry on a later tick
          // (still subject to the 30s throttle).
          for (const c of counts) {
            if (c.actual !== null && c.actual !== undefined) {
              const doc = initialDocs.find((d: UploadedFile) => d.id === c.id);
              if (doc) countedDocStatusRef.current[c.id] = doc.status;
            }
          }
        }
      }
    } catch (err: any) {
      console.error("[KRU] refreshDocuments failed:", err);
      if (err?.message === "session_expired") return;
    }
  }, [course.projectId, courseProjectId, fetchActualItemCount]);

  // Call refreshDocuments when course.projectId (academic_contexts cards)
  // OR courseProjectId (classroom-backed cards, set after resolve) is loaded.
  useEffect(() => {
    if (course.projectId || courseProjectId) {
      console.log("[ID-VALIDATION] projectId loaded, triggering refreshDocuments", { courseProjectId: course.projectId, resolvedProjectId: courseProjectId });
      refreshDocuments();
    }
  }, [course.projectId, courseProjectId, refreshDocuments]);

  // P16-audit (data-browser deep-link): when the user clicks "เปิดในหน้างาน"
  // on an exam batch in the analytics data-browser, they land here with
  // ?document=<docId>. Auto-open the ExamDetailModal for that document once
  // documents are loaded, AND fetch the real assessment items from the DB so
  // the modal shows the questions immediately (instead of the empty
  // "ยังไม่มีข้อมูลรายข้อสอบ" state). Mirrors the "ตรวจสอบรายข้อ" button in
  // TabAssessment. Ref-guarded so it only fires once per document id.
  const autoOpenedDocRef = useRef<string | null>(null);
  useEffect(() => {
    if (!initialDocumentId || autoOpenedDocRef.current === initialDocumentId) return;
    if (documents.length === 0) return; // still loading
    const doc = documents.find((d) => d.id === initialDocumentId);
    if (!doc) return; // not in this course's project
    autoOpenedDocRef.current = initialDocumentId;
    // Switch to the assessment tab so the modal context makes sense.
    setActiveMode("assessment");
    setExamDetailId(doc.id);
    const draftData = (() => {
      try { return JSON.parse(localStorage.getItem(`examScan_${doc.id}`) || "null"); }
      catch { return null; }
    })();
    const planId = doc.linkedPlanId || undefined;
    // Seed metadata first so the modal header renders instantly, then fetch
    // the real items async and merge them in.
    setExamDetailData({
      examName: getExamTitle(doc, draftData?.exam_title || draftData?.examName) || doc.filename,
      examType: doc.examType || draftData?.examType || "",
      subject_area: doc.subject_area || draftData?.subject_area || "",
      grade_label: doc.grade_label || draftData?.grade_label || "",
      exam_title: doc.exam_title || draftData?.exam_title || "",
      academic_year: doc.academic_year || draftData?.academic_year || "",
      semester: doc.semester || draftData?.semester || "",
      linkedPlanId: doc.linkedPlanId || null,
      ...(draftData || {}),
    });
    // Fetch real assessment items from the DB (same mapping as TabAssessment's
    // "ตรวจสอบรายข้อ" button) so the modal body isn't empty.
    (async () => {
      try {
        const assRes = await kruApi.getAssessmentItems(planId, doc.id);
        const dbItems = (assRes as any)?.data?.items || [];
        const dbObecCoverage = (assRes as any)?.data?.obec_coverage || null;
        if (dbItems.length > 0) {
          setExamDetailData((prev: any) => ({
            ...(prev || {}),
            linkedPlanId: planId || prev?.linkedPlanId || null,
            wave2Result: { obec_coverage: dbObecCoverage || prev?.wave2Result?.obec_coverage || null },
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
              images: it.images || [],
              parent_image_url: it.parent_image_url || null,
              part_no: it.part_no ?? null,
              part_title: it.part_title ?? null,
              part_instruction: it.part_instruction ?? null,
            })),
            total_items: dbItems.length,
          }));
          setWave2Result({ exam_items: [], obec_coverage: dbObecCoverage || null });
        } else if (draftData?.exam_items?.length > 0 || draftData?.wave2Result?.exam_items?.length > 0) {
          // DB empty — fall back to localStorage draft if it has items.
          setExamDetailData((prev: any) => ({ ...(prev || {}), ...draftData }));
          setWave2Result(draftData?.wave2Result || null);
        }
      } catch (err: any) {
        console.warn("[KRU] deep-link: failed to fetch assessment items:", err);
      }
    })();
  }, [initialDocumentId, documents]);

  // P9: toggle dataset consent for a document (PDPA opt-in/revoke).
  // Optimistic update — rollback on error. Backend logs to teacher_consents.
  const handleToggleDocumentConsent = useCallback(async (docId: string, next: boolean) => {
    setDocuments(prev => prev.map(d => d.id === docId ? { ...d, consent_for_training: next } : d));
    try {
      await kruApi.setDocumentConsent(docId, next);
    } catch (err) {
      console.error("[KRU] setDocumentConsent failed, rolling back:", err);
      setDocuments(prev => prev.map(d => d.id === docId ? { ...d, consent_for_training: !next } : d));
    }
  }, []);

  const refreshAll = useCallback(async () => {
    await Promise.all([refreshLessonPlans(), refreshDocuments()]);
  }, [refreshLessonPlans, refreshDocuments]);

  const startPolling = useCallback(() => {
    if (isPollingRef.current) return;
    isPollingRef.current = true;
    pollIntervalRef.current = setInterval(async () => {
      await refreshAll();
    }, 3000);
  }, [refreshAll]);

  const stopPolling = useCallback(() => {
    if (pollIntervalRef.current) {
      clearInterval(pollIntervalRef.current);
      pollIntervalRef.current = null;
    }
    isPollingRef.current = false;
  }, []);

  useEffect(() => {
    const hasPending = lessonPlans.some(
      p => p.status === "pending" || p.status === "processing"
    ) || documents.some(
      d => d.status === "pending_extract"
    );
    // P12e F4b: keep polling while the popup is open and the backend
    // reports positive objective/assessment counts but the popup's
    // structured arrays are still empty (race: status already flipped to
    // completed, but the first structured fetch returned empty). Without
    // this, polling stops the moment every plan is completed, so the
    // defensive structuredEmpty re-fetch in refreshLessonPlans never runs
    // again and the popup stays stuck on "กำลังโหลดรายการประเมิน…"
    // until the teacher closes and reopens the card.
    const popupObjCount = lpPopupData?.objective_count ?? 0;
    const popupAssessCount = lpPopupData?.assessment_count ?? 0;
    // P12f F7: a section counts as "still needed" only if it's empty AND
    // hasn't hit the fallback cap. Once both empty sections are in fallback
    // the popup shows "โหลดไม่สำเร็จ — โหลดซ้ำ" and polling would only
    // churn network against a broken endpoint, so stop.
    const objNeeded = popupObjCount > 0 && lpObjectives.length === 0 && !lpSectionFallback.objectives;
    const assNeeded = popupAssessCount > 0 && lpAssessments.length === 0 && !lpSectionFallback.assessments;
    const popupIncomplete = !!lpPopupId && (objNeeded || assNeeded);
    if (hasPending || popupIncomplete) {
      startPolling();
    } else {
      stopPolling();
    }
    return () => stopPolling();
  }, [lessonPlans, documents, lpPopupId, lpPopupData, lpObjectives, lpAssessments, lpSectionFallback, startPolling, stopPolling]);

  // P12f F6: clear any pending one-shot retry timer on unmount so we don't
  // fire a fetch after the component is gone.
  useEffect(() => () => clearLpRefetchTimer(), []);

  function mapDocStatus(status?: string): UploadedFile["status"] {
    const s = (status || "").toLowerCase();
    if (s === "verified") return "verified";
    if (s === "completed") return "completed";
    if (s === "processing" || s === "pending") return "pending_extract";
    if (s === "extracted" || s === "needs_review") return "extracted";
    if (s === "failed") return "failed";
    return "uploaded";
  }

  // ── OBEC Selection (managed by OBECSelector component) ──
  const [obecSelection, setObecSelection] = useState<OBECSelection>({
    strandName: "",
    curriculumYear: 2560,
    standardCode: "",
    indicatorIds: [],
  });

  // ── Form state ──
  // P11: planName state removed — title fallback uses scannedMeta/filename
  // directly in handleUpload; teacher edits title in LpHitlPopup review.
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [uploadSuccess, setUploadSuccess] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  // ── Exam upload state ──
  const examFileInputRef = useRef<HTMLInputElement>(null);
  const [examFile, setExamFile] = useState<File | null>(null);
  const [examUploading, setExamUploading] = useState(false);
  const [examUploadError, setExamUploadError] = useState<string | null>(null);
  const [examUploadSuccess, setExamUploadSuccess] = useState<string | null>(null);
  const [examScanning, setExamScanning] = useState(false);
  const [examScanResult, setExamScanResult] = useState<AssessmentScanResponse | null>(null);
  const [examScanError, setExamScanError] = useState<string | null>(null);

  // Keep examFile URL for PDF preview
  useEffect(() => {
    if (examFile) {
      if (examPreviewUrlRef.current) URL.revokeObjectURL(examPreviewUrlRef.current);
      examPreviewUrlRef.current = URL.createObjectURL(examFile);
    }
  }, [examFile]);

  // ── Score upload state ──
  const scoreFileInputRef = useRef<HTMLInputElement>(null);
  const [scoreFile, setScoreFile] = useState<File | null>(null);
  const [scoreUploading, setScoreUploading] = useState(false);
  const [scoreUploadError, setScoreUploadError] = useState<string | null>(null);
  const [scoreUploadSuccess, setScoreUploadSuccess] = useState<string | null>(null);

  // ── Score preview & analytics state ──
  const [scorePreviewData, setScorePreviewData] = useState<any>(null);
  const [scorePreviewLoading, setScorePreviewLoading] = useState(false);
  // P14-followup: metadata parsed from the uploaded template file's
  // "ข้อมูลแบบฟอร์ม" sheet. When present, the 5 manual fields are
  // auto-filled from the file instead of requiring the teacher to enter them.
  const [scoreFileMetadata, setScoreFileMetadata] = useState<any>(null);
  const [scorePreviewOpen, setScorePreviewOpen] = useState(false);
  const [scoreAnalytics, setScoreAnalytics] = useState<ScoreAnalyticsData | null>(null);
  const [scoreAnalyticsLoading, setScoreAnalyticsLoading] = useState(false);
  const [scoreDownloading, setScoreDownloading] = useState(false);
  const [templateDownloading, setTemplateDownloading] = useState(false);
  const [templateError, setTemplateError] = useState<string | null>(null);
  const [templateSuccess, setTemplateSuccess] = useState<string | null>(null);
  // P14-followup: per-exam template download (button in the exam card).
  // The teacher picks a classroom in a modal first because the template
  // needs a roster; the backend resolves the exam batch via document_id.
  const [examTemplateDocId, setExamTemplateDocId] = useState<string | null>(null);
  const [examTemplateDocName, setExamTemplateDocName] = useState<string>("");
  const [examTemplateDownloading, setExamTemplateDownloading] = useState(false);
  const [examTemplateError, setExamTemplateError] = useState<string | null>(null);
  const [selectedClassroomId, setSelectedClassroomId] = useState<string>("");
  const [classroomList, setClassroomList] = useState<any[]>([]);
  // P16-audit (C3.4): surface classroom dropdown load failures so users see
  // why the dropdown is empty instead of "— ยังไม่มีห้องเรียน —".
  const [classroomError, setClassroomError] = useState<string | null>(null);
  const [teacherIdState, setTeacherIdState] = useState<string | null>(null);
  // P14-followup: surface teacher-profile load failures instead of swallowing
  // them. Without this, a failed /kru/teacher-profile left teacherIdState null
  // and every score/template handler only said "ไม่พบข้อมูลครู" with no clue
  // that the profile fetch itself failed (e.g. expired session, 500).
  const [teacherProfileError, setTeacherProfileError] = useState<string | null>(null);

  // ── Exam batch & report card state ──
  const [examBatchList, setExamBatchList] = useState<any[]>([]);
  // P16-audit (C3.3): surface exam/report load failures so users see why
  // the lists are empty instead of "ยังไม่มีรายงาน" when the API failed.
  const [examBatchError, setExamBatchError] = useState<string | null>(null);
  const [reportCardError, setReportCardError] = useState<string | null>(null);
  const [selectedExamBatchId, setSelectedExamBatchId] = useState<string>("");
  const [scoreTitle, setScoreTitle] = useState<string>("");
  const [assessmentType, setAssessmentType] = useState<string>("");
  const [examDate, setExamDate] = useState<string>("");
  const [reportCardList, setReportCardList] = useState<any[]>([]);
  const [reportCardLoading, setReportCardLoading] = useState(false);
  const [reportCardDetail, setReportCardDetail] = useState<any>(null);
  const [reportCardDetailOpen, setReportCardDetailOpen] = useState(false);
  const [reportCardDetailLoading, setReportCardDetailLoading] = useState(false);
  const [lastReportCardId, setLastReportCardId] = useState<string | null>(null);
  const [reportCardDownloading, setReportCardDownloading] = useState(false);

  // ── Term Summary (end-of-term AI executive report) state ──
  const [termSummaryOpen, setTermSummaryOpen] = useState(false);
  const [termSummaryResult, setTermSummaryResult] = useState<TermSummaryPayload | null>(null);

  // Load teacher profile + classrooms
  useEffect(() => {
    async function loadTeacherAndClassrooms() {
      try {
        const tRes = await postgresApi.post("/kru/teacher-profile");
        if (tRes.data?.id) {
          setTeacherIdState(tRes.data.id);
          setTeacherProfileError(null);
        } else {
          setTeacherProfileError("โหลดข้อมูลครูไม่สำเร็จ — โปรไฟล์ครูยังไม่ถูกสร้าง กรุณาเข้าสู่ระบบใหม่หรือสร้างโปรไฟล์ครูก่อน");
        }
      } catch (err: any) {
        console.error("[KRU] Failed to load teacher profile:", err);
        setTeacherProfileError(
          err?.response?.data?.detail ||
          err?.message ||
          "โหลดข้อมูลครูไม่สำเร็จ — คะแนนสอบ/แบบฟอร์มจะบันทึกไม่ได้จนกว่าจะเข้าสู่ระบบใหม่"
        );
      }
      try {
        setClassroomError(null);
        const cRes = await kruApi.getClassrooms({ academic_year: course.year || undefined });
        const items = (cRes as any)?.data?.items || [];
        setClassroomList(items);
        if (items.length > 0 && !selectedClassroomId) setSelectedClassroomId(items[0].id);
      } catch (err: any) {
        console.error("[KRU] Failed to load classrooms:", err);
        setClassroomError(
          err?.response?.data?.detail || err?.message || "โหลดรายการห้องเรียนไม่สำเร็จ"
        );
      }
    }
    loadTeacherAndClassrooms();
  }, [course.year]); // eslint-disable-line react-hooks/exhaustive-deps

  // Load exam batches + report cards when course changes
  useEffect(() => {
    async function loadExamBatchesAndReports() {
      try {
        setExamBatchError(null);
        const bRes = await kruApi.getExamBatches(courseId || undefined);
        setExamBatchList((bRes as any)?.data?.items || []);
      } catch (err: any) {
        setExamBatchError(
          err?.response?.data?.detail || err?.message || "โหลดชุดข้อสอบไม่สำเร็จ"
        );
      }
      try {
        setReportCardLoading(true);
        setReportCardError(null);
        const rRes = await kruApi.getReportCards(undefined, undefined, courseId || undefined);
        setReportCardList((rRes as any)?.data?.items || []);
      } catch (err: any) {
        setReportCardError(
          err?.response?.data?.detail || err?.message || "โหลดรายงานคะแนนไม่สำเร็จ"
        );
      } finally {
        setReportCardLoading(false);
      }
    }
    loadExamBatchesAndReports();
  }, [courseId]); // eslint-disable-line react-hooks/exhaustive-deps

  // ── Lesson upload state ──
  // P12: wave-1 auto-scan removed — file selection only shows the filename;
  // a single "อัพโหลดและสกัด" button triggers upload + full extraction.
  // P9: dataset consent (kept); scannedDocumentId/scannedMeta/showPreview
  // removed because scan-metadata is no longer called on file select.
  const [datasetConsent, setDatasetConsent] = useState(false);

  // Removed auto-fill planName when strand selected to prevent overriding user input
  // useEffect(() => {
  //   if (obecSelection.strandName && !planName) {
  //     setPlanName(`แผนการสอน ${obecSelection.strandName}`);
  //   }
  // }, [obecSelection.strandName]);

  useEffect(() => { /* PDPA key check */ }, []);

  const handleUnlock = () => {
    if (keyInput.trim()) {
      setDecryptionKey(keyInput.trim());
      setShowKeyModal(false);
      setKeyInput("");
    }
  };

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0] ?? null;
    setSelectedFile(file);
    setUploadError(null);
    setUploadSuccess(null);
    // P12: no wave-1 scan on file select — just show the filename.
    // Extraction happens once on "อัพโหลดและสกัด" click.
  };

  const handleUpload = async () => {
    if (!selectedFile) {
      setUploadError("กรุณาเลือกไฟล์แผนการสอน");
      return;
    }
    // P12: title fallback = filename without extension (no wave-1 scan).
    // Teacher edits the title in the LpHitlPopup review before finalize.
    const finalPlanName = selectedFile.name.replace(/\.[^.]+$/, "").trim();

    setUploading(true);
    setUploadError(null);
    setUploadSuccess(null);

    try {
      // P12: use course card values directly — no pre-scan metadata.
      const previewGrade = course.grade;
      const gradeInfo = GRADE_MAP[previewGrade] || { academic_level: "primary", grade_level: 1 };
      const academicLevel = previewGrade.startsWith("ม.")
        ? (parseInt(previewGrade.replace(/[^0-9]/g, "")) >= 4 ? "upper_secondary" : "lower_secondary")
        : gradeInfo.academic_level;

      // 1. Use resolved academic context id (find-or-create for classrooms,
      //    direct id for academic_contexts). Fall back to courseId if not yet
      //    resolved (e.g. race during initial load).
      const academicContextId = courseAcademicContextId || courseId;
      if (!academicContextId) throw new Error("ไม่พบ course ที่เปิดอยู่");

      // 2. Use the resolved project id (classrooms get one via find-or-create;
      //    academic_contexts already have one). Throw only if neither path
      //    produced a project id.
      const projectId = courseProjectId || course.projectId;
      console.log("[ID-VALIDATION] upload lesson plan projectId=", projectId, "academicContextId=", academicContextId);
      if (!projectId) {
        throw new Error("ไม่พบ project ของการ์ดวิชา กรุณาลองสร้างการ์ดวิชาใหม่");
      }

      // 3. Upload document — P12: always upload (no scannedDocumentId reuse
      //    since wave-1 scan is no longer run on file select).
      const formData = new FormData();
      formData.append("file", selectedFile);
      formData.append("project_id", projectId);
      const docRes = await kruApi.uploadDocument(formData);
      console.log("[ID-VALIDATION] upload lesson plan response documentId=", docRes.data?.id);
      const documentId = docRes.data?.id;
      if (!documentId) throw new Error("ไม่ได้รับ document_id");

      // P9: send dataset consent if user opted in (non-fatal).
      if (datasetConsent) {
        try { await kruApi.setDocumentConsent(documentId, true); }
        catch (e) { console.warn("[KRU] setDocumentConsent failed (non-fatal):", e); }
      }

      // 4. Trigger KRU extraction — P12: single full extraction.
      //    No pre_scanned_* / obec_* payload → backend runs the full pipeline
      //    (metadata + objectives + assessments + details) once. OBEC
      //    alignment and title are reviewed/edited in LpHitlPopup.
      //    V2.x: pass classroom_id so the backend can resolve (find-or-create)
      //    the AcademicContext for classroom-backed cards.
      const extractRes = await kruApi.extractLessonPlan({
        document_id: documentId,
        academic_context_id: academicContextId,
        classroom_id: course.source === "classrooms" ? course.id : undefined,
        lesson_title: finalPlanName,
        subject_area: course.subject,
        academic_level: academicLevel,
        duration_minutes: 50,
      });

      setUploadSuccess(
        `✅ อัพโหลดสำเร็จ — กำลังประมวลผล (run_id: ${extractRes.data?.run_id})`
      );
      setSelectedFile(null);
      setDatasetConsent(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
      // Refresh lesson plans and documents immediately
      await refreshAll();
      // Auto-clear success message after 3 seconds
      setTimeout(() => setUploadSuccess(null), 3000);
    } catch (err: any) {
      // V2.x: translate axios timeout into a friendly Thai message instead of
      // the raw "timeout of 15000ms exceeded" string.
      const isTimeout = err?.code === "ECONNABORTED" || /timeout/i.test(String(err?.message || ""));
      setUploadError(
        err?.response?.data?.detail
        || (isTimeout ? "การอัพโหลดใช้เวลานานเกินไป — ลองอีกครั้ง หรือตรวจไฟล์ขนาดใหญ่เกินไป" : null)
        || err?.message
        || "เกิดข้อผิดพลาด"
      );
    } finally {
      setUploading(false);
    }
  };

  // ── Exam file handlers ──
  const handleExamFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0] ?? null;
    setExamFile(file);
    setExamUploadError(null);
    setExamUploadSuccess(null);
    setExamScanResult(null);
    setExamScanError(null);
    setEditedScanFields({});
    setFieldSources({});
    setWave2Result(null);
    setScanMismatches([]);
    setScanMismatchDismissed(false);
    // Re-apply plan auto-fill if a plan is already linked
    if (linkedPlanId) {
      applyPlanAutoFill(linkedPlanId);
    }
    // Re-apply course context auto-fill
    if (course.id) {
      setEditedScanFields(prev => ({
        ...prev,
        subject_area: prev.subject_area || SUBJECT_EN_TO_THAI[course.subject] || course.subject || null,
        grade_label: prev.grade_label || course.grade || null,
        academic_year: prev.academic_year || course.year || null,
        semester: prev.semester || course.semester || null,
      }));
      setFieldSources(prev => {
        const next: Record<string, FieldSource> = { ...prev };
        if (!next.subject_area && (SUBJECT_EN_TO_THAI[course.subject] || course.subject)) next.subject_area = "course";
        if (!next.grade_label && course.grade) next.grade_label = "course";
        if (!next.academic_year && course.year) next.academic_year = "course";
        if (!next.semester && course.semester) next.semester = "course";
        return next;
      });
    }
    if (file) {
      // Auto-trigger Wave 1 scan (regex + LLM fallback)
      handleExamScan(file);
    }
  };

  const handleExamScan = async (file: File) => {
    setExamScanning(true);
    setExamScanError(null);
    setExamScanResult(null);
    try {
      const res = await kruApi.scanAssessment(file);
      const data = res.data as AssessmentScanResponse;
      setExamScanResult(data);
      // Priority merge: course card → linked plan → scan (exam) → empty (manual).
      // Course-first is consistent with subject_area: the exam is already bound
      // to a course (grade/year/semester), so the course's context wins over a
      // raw scan value. A separate mismatch banner surfaces when the scan
      // disagrees with the course so the teacher can spot a wrong-file upload.
      const planRaw = linkedPlanId ? lessonPlansRaw.find((lp: any) => lp.id === linkedPlanId) : null;
      const planValues = {
        subject_area: planRaw?.subject_area ? (SUBJECT_EN_TO_THAI[planRaw.subject_area] || planRaw.subject_area) : null,
        grade_label: planRaw?.grade_level ? GRADE_OPTIONS[planRaw.grade_level - 1] : null,
        academic_year: planRaw?.academic_year || null,
        semester: planRaw?.semester || null,
      };
      const courseValues = {
        subject_area: SUBJECT_EN_TO_THAI[course.subject] || course.subject || null,
        grade_label: course.grade || null,
        academic_year: course.year || null,
        semester: course.semester || null,
      };
      const newSrc: Record<string, FieldSource> = {};
      const conf = data.confidence || {};
      const resolve = (field: string, scanVal: any, planVal: any, courseVal: any) => {
        if (courseVal) { newSrc[field] = "course"; return courseVal; }
        if (planVal) { newSrc[field] = "plan"; return planVal; }
        const scanConf = conf[field] ?? 0;
        if (scanVal && scanConf >= 0.75) { newSrc[field] = "exam"; return scanVal; }
        newSrc[field] = "manual"; return null;
      };
      // P13-followup: subject_area uses a different priority — course → plan →
      // scan (normalized) — because the exam is already bound to the course's
      // subject and a raw scan code (e.g. "foreign_language") should not
      // override the canonical Thai name from the course.
      const resolveSubject = () => {
        if (courseValues.subject_area) { newSrc.subject_area = "course"; return courseValues.subject_area; }
        if (planValues.subject_area) { newSrc.subject_area = "plan"; return planValues.subject_area; }
        const scanSubj = data.subject_area ? normalizeSubjectName(data.subject_area) : null;
        if (scanSubj) {
          const scanConf = conf.subject_area ?? 0;
          newSrc.subject_area = scanConf >= 0.75 ? "exam" : "manual";
          return scanSubj;
        }
        newSrc.subject_area = "manual"; return null;
      };
      setEditedScanFields({
        subject_area: resolveSubject(),
        grade_label: resolve("grade_label", data.grade_label, planValues.grade_label, courseValues.grade_label),
        academic_year: resolve("academic_year", data.academic_year, planValues.academic_year, courseValues.academic_year),
        semester: resolve("semester", data.semester, planValues.semester, courseValues.semester),
        exam_title: data.exam_title || null,
        total_items: data.total_items || 0,
      });
      const examTitleConf = conf.exam_title ?? 0;
      const totalItemsConf = conf.total_items ?? 0;
      newSrc.exam_title = data.exam_title && examTitleConf >= 0.75 ? "exam" : "manual";
      newSrc.total_items = data.total_items && totalItemsConf >= 0.75 ? "exam" : "manual";
      setFieldSources(newSrc);
      // P14-followup: surface scan-vs-course disagreements as a one-time
      // dismissible banner. Only fields with confidence ≥ 0.75 are flagged
      // so low-confidence hallucinations don't trigger false alarms.
      setScanMismatches(detectMismatches(
        { subject_area: data.subject_area, grade_label: data.grade_label, academic_year: data.academic_year, semester: data.semester },
        courseValues,
        conf as Record<string, number>
      ));
      setScanMismatchDismissed(false);
    } catch (err: any) {
      setExamScanError(err?.response?.data?.detail || err.message || "สกัดข้อมูลไม่สำเร็จ");
    } finally {
      setExamScanning(false);
    }
  };

  const handleExamUpload = async () => {
    if (!examFile) {
      setExamUploadError("กรุณาเลือกไฟล์ข้อสอบ");
      return;
    }
    if (!linkedPlanId) {
      setExamUploadError("⚠️ กรุณาเลือกแผนการสอนเป้าหมายก่อนทำการสกัดข้อสอบ");
      setModalSelectedPlan(null);
      setShowPlanSelectorModal(true);
      return;
    }
    setExamUploading(true);
    setExamUploadError(null);
    setExamUploadSuccess(null);
    try {
      // V2.x: classroom-backed cards have project_id only after resolve
      // (stored in courseProjectId). Prefer it; fall back to course.projectId
      // (set by academic_contexts-backed cards or after Step 1 stamp).
      const projectId = courseProjectId || course.projectId;
      console.log("[ID-VALIDATION] upload exam projectId=", projectId, "courseProjectId=", courseProjectId, "course.projectId=", course.projectId);
      if (!projectId) {
        throw new Error("ไม่พบ project ของการ์ดวิชา กรุณาลองสร้างการ์ดวิชาใหม่");
      }

      // P9: reuse wave2DocumentId if wave2 already uploaded the doc (avoids
      // duplicate). Fallback to fresh upload when wave2 didn't persist one.
      let documentId = wave2DocumentId;
      if (!documentId) {
        const formData = new FormData();
        formData.append("file", examFile);
        formData.append("project_id", projectId);
        formData.append("force_new", "true");
        const docRes = await kruApi.uploadDocument(formData);
        documentId = docRes.data?.id;
        console.log("[ID-VALIDATION] upload exam response documentId=", documentId);
      }
      if (!documentId) throw new Error("ไม่ได้รับ document_id");

      // P9: send dataset consent if user opted in (non-fatal).
      if (examDatasetConsent) {
        try { await kruApi.setDocumentConsent(documentId, true); }
        catch (e) { console.warn("[KRU] setDocumentConsent failed (non-fatal):", e); }
      }

      // Save custom exam name and type to the database
      try {
        // First fetch current metadata to preserve existing fields like obec_coverage
        const currentDoc = documents.find((d: any) => d.id === documentId);
        const existingMetadata = currentDoc?.metadata || {};
        
        await kruApi.updateDocument(documentId, {
          metadata: {
            ...existingMetadata, // Preserve existing metadata including obec_coverage
            is_exam: true,
            exam_title: (editedScanFields.exam_title || getExamTitle({ exam_title: editedScanFields.exam_title || undefined }, examFile.name.replace(/\.[^/.]+$/, "")) || undefined),
            exam_type: examType || "อื่นๆ",
            linked_plan_id: linkedPlanId,
            // Wire user-edited fields from TabAssessment to backend metadata.
            // P13-followup: normalize subject_area so raw scan codes (e.g.
            // "foreign_language") are persisted as the OBEC canonical Thai
            // name ("ภาษาต่างประเทศ") to match what the card displays.
            subject_area: normalizeSubjectName(editedScanFields.subject_area || "") || existingMetadata.subject_area || undefined,
            grade_label: editedScanFields.grade_label || existingMetadata.grade_label || undefined,
            academic_year: editedScanFields.academic_year || existingMetadata.academic_year || undefined,
            semester: editedScanFields.semester || existingMetadata.semester || undefined,
          }
        });
      } catch (metaErr) {
        console.error("Failed to save document metadata:", metaErr);
        setExamUploadError("⚠️ บันทึก metadata ไม่สำเร็จ — ข้อสอบอาจไม่แสดงในคลังข้อสอบ กรุณาลองอัปโหลดใหม่");
      }

      // Always persist to localStorage so examDocs filter recognizes this file as an exam
      const persistData = { ...(examScanResult || {}), ...editedScanFields, examType, linkedPlanId, wave2Result };
      localStorage.setItem(`examScan_${documentId}`, JSON.stringify(persistData));
      console.log("[ID-VALIDATION] localStorage saved key=", `examScan_${documentId}`);

      // ── Always trigger Wave 2 after upload (extraction works without lesson plan) ──
      const planRaw = linkedPlanId ? lessonPlansRaw.find((lp: any) => lp.id === linkedPlanId) : undefined;
      const indicatorIds: string[] = planRaw?.obec_indicator_ids || [];
      // Run Wave 2 in background (non-blocking) using the original examFile
      handleWave2Analysis(examFile, editedScanFields, planRaw, indicatorIds, documentId).then(() => {
        // Persist Wave 2 result to localStorage after it completes
        setWave2Result(prev => {
          if (prev) {
            const updatedPersist = { ...persistData, wave2Result: prev, exam_items: prev.exam_items || [] };
            localStorage.setItem(`examScan_${documentId}`, JSON.stringify(updatedPersist));
          }
          return prev;
        });
        // Refresh documents to reflect DB status and item count
        refreshDocuments();
      });

      setExamUploadSuccess("✅ อัปโหลดข้อสอบสำเร็จ — กำลังวิเคราะห์รายข้อสอบ...");
      setExamFile(null);
      setExamScanResult(null);
      setExamScanError(null);
      setWave2DocumentId(null);
      setExamDatasetConsent(false);
      // Note: Do NOT clear wave2Result here — Wave 2 runs async in background
      setEditedScanFields({});
      setFieldSources({});
      setScanMismatches([]);
      setScanMismatchDismissed(false);
      setExamType("");
      setLinkedPlanId(null);
      if (examFileInputRef.current) examFileInputRef.current.value = "";
      await refreshAll();
      setTimeout(() => setExamUploadSuccess(null), 3000);
    } catch (err: any) {
      setExamUploadError(err?.response?.data?.detail || err.message || "เกิดข้อผิดพลาด");
    } finally {
      setExamUploading(false);
    }
  };

  // ── Score file handlers (new preview-based flow) ──
  const handleScoreFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0] ?? null;
    if (!file) return;
    setScoreFile(file);
    setScoreUploadError(null);
    setScoreUploadSuccess(null);
  };

  // ── Score template download (pre-filled Excel from classroom roster) ──
  const handleDownloadTemplate = async () => {
    setTemplateError(null);
    setTemplateSuccess(null);
    if (!selectedClassroomId) {
      setTemplateError("กรุณาเลือกห้องเรียนก่อนดาวน์โหลดแบบฟอร์ม");
      return;
    }
    if (!teacherIdState) {
      setTemplateError("ไม่พบข้อมูลครู กรุณาเข้าสู่ระบบใหม่");
      return;
    }
    const keyEntry = getDecryptionKeyEntry(teacherIdState);
    if (!keyEntry) {
      setTemplateError("ไม่พบ encryption key กรุณานำเข้า key ก่อนดาวน์โหลดแบบฟอร์ม");
      return;
    }

    setTemplateDownloading(true);
    try {
      const res = await kruApi.downloadScoreTemplate(
        selectedClassroomId,
        keyEntry.key,
        selectedExamBatchId || undefined,
      );
      const blob = new Blob([res.data], {
        type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
      });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      const disp = (res as any)?.headers?.["content-disposition"] || "";
      const m = /filename="?([^";]+)"?/.exec(disp);
      a.download = (m && m[1]) ? m[1] : `score_template_${selectedClassroomId.slice(0, 8)}.xlsx`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
      setTemplateSuccess("ดาวน์โหลดแบบฟอร์มสำเร็จ กรอกคะแนนแล้วอัปโหลดไฟล์นี้กลับเข้าระบบ");
      setTimeout(() => setTemplateSuccess(null), 5000);
    } catch (err: any) {
      // Backend may return JSON error (e.g. empty classroom) inside a blob
      let detail = err?.response?.data?.detail || err.message || "ดาวน์โหลดแบบฟอร์มไม่สำเร็จ";
      if (err?.response?.data instanceof Blob) {
        try {
          const txt = await err.response.data.text();
          const parsed = JSON.parse(txt);
          detail = parsed?.detail || detail;
        } catch {}
      }
      setTemplateError(detail);
    } finally {
      setTemplateDownloading(false);
    }
  };

  // P14-followup: paste-grid save handler — calls /scores/upload with
  // scores_json instead of a file. Reuses the same analytics + report
  // pipeline as the file upload path.
  const [gridSaving, setGridSaving] = useState(false);
  const handleSaveGridScores = async (scoresJson: string, totalOnly?: boolean) => {
    if (!selectedClassroomId || !teacherIdState) {
      setScoreUploadError("กรุณาเลือกห้องเรียนก่อนบันทึกคะแนน");
      return;
    }
    const keyEntry = getDecryptionKeyEntry(teacherIdState);
    if (!keyEntry) {
      setScoreUploadError("ไม่พบ encryption key กรุณานำเข้า key ก่อน");
      return;
    }
    setGridSaving(true);
    setScoreUploadError(null);
    try {
      // P14-followup v2: in "คะแนนรวม" mode the grid emits a single
      // total value per student. Omit exam_batch_id so the backend
      // doesn't map that single value onto question 1 of the batch.
      const batchIdForSave = totalOnly ? undefined : (selectedExamBatchId || undefined);
      const res = await kruApi.uploadScoresJson(
        scoresJson,
        keyEntry.key,
        selectedClassroomId,
        batchIdForSave,
        scoreTitle || undefined,
        assessmentType || undefined,
        examDate || undefined,
        course.year || undefined,
        undefined, // academicContextId
      );
      const data = (res as any)?.data;
      setScoreUploadSuccess(`✅ บันทึกคะแนน ${data?.saved_count || 0} รายการ และสร้างรายงานแล้ว`);
      // Refresh report card list
      if (data?.report_card_id) {
        try {
          const rRes = await kruApi.getReportCards(undefined, undefined, courseId || undefined);
          setReportCardList((rRes as any)?.data?.items || []);
        } catch (err: any) {
          setReportCardError(
            err?.response?.data?.detail || err?.message || "โหลดรายงานคะแนนไม่สำเร็จ"
          );
        }
      }
    } catch (err: any) {
      setScoreUploadError(err?.response?.data?.detail || err.message || "บันทึกคะแนนไม่สำเร็จ");
    } finally {
      setGridSaving(false);
    }
  };

  // P14-followup: per-exam template download flow. The teacher clicks
  // "ดาวน์โหลดแบบฟอร์ม" on an exam card → we open a classroom picker
  // modal (the template needs a roster) → on confirm we call the template
  // endpoint with document_id so the backend resolves the exam batch and
  // emits per-question columns matching that exam.
  const handleOpenExamTemplate = (docId: string, docName: string) => {
    setExamTemplateDocId(docId);
    setExamTemplateDocName(docName);
    setExamTemplateError(null);
  };

  const handleConfirmExamTemplate = async (classroomId: string) => {
    if (!examTemplateDocId || !teacherIdState) {
      setExamTemplateError("ไม่พบข้อมูลที่จำเป็น กรุณาลองอีกครั้ง");
      return;
    }
    const keyEntry = getDecryptionKeyEntry(teacherIdState);
    if (!keyEntry) {
      setExamTemplateError("ไม่พบ encryption key กรุณานำเข้า key ก่อนดาวน์โหลดแบบฟอร์ม");
      return;
    }
    setExamTemplateDownloading(true);
    setExamTemplateError(null);
    try {
      const res = await kruApi.downloadScoreTemplate(
        classroomId,
        keyEntry.key,
        undefined, // examBatchId — let the backend resolve via document_id
        examTemplateDocId,
      );
      const blob = new Blob([res.data], {
        type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
      });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      const disp = (res as any)?.headers?.["content-disposition"] || "";
      const m = /filename\*=UTF-8''([^";]+)/.exec(disp) || /filename="?([^";]+)"?/.exec(disp);
      a.download = (m && m[1]) ? decodeURIComponent(m[1]) : `score_template_${examTemplateDocId.slice(0, 8)}.xlsx`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
      setExamTemplateDocId(null); // close modal on success
    } catch (err: any) {
      setExamTemplateError(err?.response?.data?.detail || err.message || "ดาวน์โหลดแบบฟอร์มไม่สำเร็จ");
    } finally {
      setExamTemplateDownloading(false);
    }
  };

  const handleScoreUpload = async () => {
    if (!scoreFile) { setScoreUploadError("⚠️ กรุณาเลือกไฟล์คะแนนสอบก่อนทำรายการ"); return; }
    // P14-followup: the 5 manual fields are only required for non-template
    // files. For template files, the backend reads metadata from the Excel
    // "ข้อมูลแบบฟอร์ม" sheet, so we skip the client-side validation.
    // We still require classroom_id here because the preview endpoint
    // needs it for non-template files (template files carry it in metadata).
    if (!selectedClassroomId) { setScoreUploadError("กรุณาเลือกห้องเรียนก่อนอัปโหลด"); return; }
    if (!teacherIdState) { setScoreUploadError("ไม่พบข้อมูลครู กรุณาเข้าสู่ระบบใหม่"); return; }
    const keyEntry = getDecryptionKeyEntry(teacherIdState);
    if (!keyEntry) { setScoreUploadError("ไม่พบ encryption key กรุณานำเข้า key ก่อน"); return; }

    setScoreUploadError(null);
    setScorePreviewLoading(true);
    setScorePreviewOpen(true);
    try {
      // P14-followup: pass undefined for exam_batch_id so the backend can
      // resolve it from the template file's metadata sheet when present.
      const res = await kruApi.previewScores(
        scoreFile,
        keyEntry.key,
        selectedClassroomId || undefined,
        undefined,
        selectedExamBatchId || undefined,
      );
      const data = (res as any)?.data ?? null;
      setScorePreviewData(data);

      // P14-followup: autofill the 5 fields from the template file's
      // metadata so the upload confirmation uses the right values
      // without the teacher re-entering them.
      const fm = data?.file_metadata;
      if (fm) {
        setScoreFileMetadata(fm);
        if (fm.classroom_id && fm.classroom_id !== selectedClassroomId) {
          setSelectedClassroomId(fm.classroom_id);
        }
        if (fm.exam_batch_id) setSelectedExamBatchId(fm.exam_batch_id);
        if (fm.title) setScoreTitle(fm.title);
        if (fm.assessment_type) setAssessmentType(fm.assessment_type);
        if (fm.exam_date) setExamDate(fm.exam_date);
      } else {
        setScoreFileMetadata(null);
      }
    } catch (err: any) {
      setScoreUploadError(err?.response?.data?.detail || err.message || "เกิดข้อผิดพลาดในการประมวลผลไฟล์");
      setScorePreviewOpen(false);
    } finally {
      setScorePreviewLoading(false);
    }
  };

  const handleScoreConfirm = async (overrides: Record<string, string>, itemColumnMappings: Record<string, string>) => {
    if (!scoreFile || !selectedClassroomId || !teacherIdState) return;
    setScoreUploading(true);
    setScoreUploadError(null);
    try {
      const keyEntry = getDecryptionKeyEntry(teacherIdState);
      if (!keyEntry) throw new Error("ไม่พบ encryption key");

      const res = await kruApi.uploadScores(
        scoreFile,
        keyEntry.key,
        overrides,
        selectedClassroomId,
        undefined,
        course.year || undefined,
        selectedExamBatchId || undefined,
        itemColumnMappings,
        scoreTitle || undefined,
        courseId || undefined,
        assessmentType || undefined,
        examDate || undefined,
      );
      const data = (res as any)?.data;
      if (data) {
        setScoreAnalytics({
          statistics: data.statistics,
          grouping: data.grouping,
          item_analysis: data.item_analysis,
        });
        setLastReportCardId(data.report_card_id || null);
        setScoreUploadSuccess(`✅ บันทึกคะแนนสำเร็จ (${data.saved_count} รายการ)`);
        setTimeout(() => setScoreUploadSuccess(null), 4000);
        // Refresh report card list
        try {
          const rRes = await kruApi.getReportCards(undefined, undefined, courseId || undefined);
          setReportCardList((rRes as any)?.data?.items || []);
        } catch (err: any) {
          setReportCardError(
            err?.response?.data?.detail || err?.message || "โหลดรายงานคะแนนไม่สำเร็จ"
          );
        }
      }
      setScorePreviewOpen(false);
      setScoreFile(null);
      if (scoreFileInputRef.current) scoreFileInputRef.current.value = "";
      setAssessmentType("");
      setExamDate("");
      await refreshAll();
    } catch (err: any) {
      setScoreUploadError(err?.response?.data?.detail || err.message || "เกิดข้อผิดพลาด");
    } finally {
      setScoreUploading(false);
    }
  };

  const handleScoreDownload = async (format: "excel" | "pdf") => {
    const reportId = lastReportCardId;
    if (!reportId) {
      setScoreUploadError("ไม่พบรายงานที่บันทึกไว้ กรุณาอัปโหลดคะแนนก่อน");
      return;
    }
    setScoreDownloading(true);
    try {
      const res = await kruApi.downloadReportCard(reportId, format);
      const blob = new Blob([res.data as any], {
        type: format === "excel"
          ? "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
          : "application/pdf",
      });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `score_report_${reportId.slice(0, 8)}.${format === "excel" ? "xlsx" : "pdf"}`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err: any) {
      setScoreUploadError(err?.response?.data?.detail || err.message || "เกิดข้อผิดพลาดในการดาวน์โหลด");
    } finally {
      setScoreDownloading(false);
    }
  };

  const handleReportCardClick = async (reportId: string) => {
    setReportCardDetailOpen(true);
    setReportCardDetailLoading(true);
    try {
      const res = await kruApi.getReportCard(reportId);
      setReportCardDetail((res as any)?.data ?? null);
    } catch (err: any) {
      setReportCardDetail(null);
    } finally {
      setReportCardDetailLoading(false);
    }
  };

  const handleReportCardDownload = async (reportId: string, format: "excel" | "pdf" | "docx", sections?: string[]) => {
    setReportCardDownloading(true);
    try {
      const res = await kruApi.downloadReportCard(reportId, format, sections);
      const mimeTypes: Record<string, string> = {
        excel: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        pdf: "application/pdf",
        docx: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
      };
      const extensions: Record<string, string> = { excel: "xlsx", pdf: "pdf", docx: "docx" };
      const blob = new Blob([res.data as any], { type: mimeTypes[format] });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `score_report_${reportId.slice(0, 8)}.${extensions[format]}`;
      a.style.display = "none";
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } catch (err: any) {
      console.error("Download error:", err);
      setScoreUploadError(err?.response?.data?.detail || err?.message || "เกิดข้อผิดพลาดในการดาวน์โหลด");
    } finally {
      setReportCardDownloading(false);
    }
  };

  const handleDeleteReportCard = async (e: React.MouseEvent, reportId: string, title: string) => {
    e.stopPropagation();
    if (!confirm(`ลบรายงาน "${title}" ออกจากระบบ?`)) return;
    try {
      await kruApi.deleteReportCard(reportId);
      setReportCardList(prev => prev.filter(rc => rc.id !== reportId));
    } catch {
      alert("ไม่สามารถลบรายงานได้");
    }
  };

  // ── Filter documents by file type for each tab ──
  // is_exam flag is set by backend during Wave 2 extraction (_save_wave2_exam_items)
  // and during exam upload (handleExamUpload). Docs without this flag are NOT exams.
  const examDocs = documents.filter(d => !!d.metadata?.is_exam);
  const scoreDocs = documents.filter(d => /\.(csv|xlsx)$/i.test(d.filename));
  const lessonDocs = documents.filter(d => /\.(pdf|docx|txt)$/i.test(d.filename) && !d.metadata?.is_exam);

  // ── Drag-and-drop handlers for exam dropzone ──
  const handleExamDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragOverExam(true);
  };
  const handleExamDragLeave = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragOverExam(false);
  };
  const handleExamDrop = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragOverExam(false);
    const file = e.dataTransfer.files?.[0];
    if (file && /\.(pdf|docx)$/i.test(file.name)) {
      setExamFile(file);
      setExamUploadError(null);
      setExamUploadSuccess(null);
      setExamScanResult(null);
      setExamScanError(null);
      setEditedScanFields({});
      setFieldSources({});
      setScanMismatches([]);
      setScanMismatchDismissed(false);
      handleExamScan(file);
    }
  };

  // ── Auto-fill form fields when a lesson plan is linked (prev || new pattern) ──
  // Fills subject_area + grade_label + academic_year + semester from plan when available
  const applyPlanAutoFill = (planId: string) => {
    const raw = lessonPlansRaw.find((lp: any) => lp.id === planId);
    if (!raw) return;
    const planSubject = SUBJECT_EN_TO_THAI[raw.subject_area] || raw.subject_area || null;
    const planGrade = raw.grade_level ? GRADE_OPTIONS[raw.grade_level - 1] : null;
    const planYear = raw.academic_year || null;
    const planSemester = raw.semester || null;
    setFieldSources(prev => {
      const next: Record<string, FieldSource> = { ...prev };
      if (!next.subject_area && planSubject) next.subject_area = "plan";
      if (!next.grade_label && planGrade) next.grade_label = "plan";
      if (!next.academic_year && planYear) next.academic_year = "plan";
      if (!next.semester && planSemester) next.semester = "plan";
      return next;
    });
    setEditedScanFields(prev => ({
      ...prev,
      subject_area: prev.subject_area || planSubject,
      grade_label: prev.grade_label || planGrade,
      academic_year: prev.academic_year || planYear,
      semester: prev.semester || planSemester,
    }));
  };

  // ── Wave 2: Extract exam items + OBEC coverage analysis ──
  const handleWave2Analysis = async (
    file: File,
    fields: Partial<AssessmentScanResponse>,
    planRaw?: any,
    indicatorIds?: string[],
    documentId?: string,
  ) => {
    setWave2Loading(true);
    setWave2Error(null);
    setWave2Result(null);
    try {
      const formData = new FormData();
      formData.append("file", file);
      formData.append("subject", fields.subject_area || planRaw?.subject_area || "");
      formData.append("grade", fields.grade_label || "");
      formData.append("curriculum_year", String(planRaw?.obec_curriculum_year || 2560));
      formData.append("plan_subject", planRaw?.subject_area || "");
      formData.append("plan_grade", String(planRaw?.grade_level || planRaw?.academic_level || ""));
      if (indicatorIds && indicatorIds.length > 0) {
        formData.append("obec_indicator_ids", JSON.stringify(indicatorIds));
      }
      const res = await kruApi.scanAssessmentWave2(
        formData,
        documentId,
        planRaw?.id
      );
      const data = res.data as { exam_items: any[]; obec_coverage: any; total_items_extracted: number; saved_to_db?: number; wave_used?: number; document_id?: string };

      // P9: capture document_id from wave2 response for reuse in handleExamUpload
      if (data.document_id) setWave2DocumentId(data.document_id);

      // Diagnostic: Log Wave 2 response
      console.log("[KRU] Wave 2 response received:", {
        exam_items_count: data.exam_items?.length || 0,
        obec_coverage: data.obec_coverage,
        total_items_extracted: data.total_items_extracted,
        saved_to_db: data.saved_to_db,
        document_id: data.document_id,
        sample_item: data.exam_items?.[0] || null
      });

      setWave2Result(data);
      // Update examScanResult with exam_items for the detail modal
      if (examScanResult) {
        setExamScanResult(prev => prev ? { ...prev, exam_items: data.exam_items } : prev);
      }
    } catch (err: any) {
      setWave2Error(err?.response?.data?.detail || err.message || "วิเคราะห์รายข้อสอบไม่สำเร็จ");
    } finally {
      setWave2Loading(false);
    }
  };

  const toggleExamCheckbox = (id: string) =>
    setSelectedExamCheckboxes(prev => prev.includes(id) ? prev.filter(x => x !== id) : [...prev, id]);

  const handleDeleteDocument = async (id: string, filename: string) => {
    if (!confirm(`ลบไฟล์ "${filename}" ออกจากระบบ?`)) return;
    try {
      await kruApi.deleteDocument(id);
      setDocuments(prev => prev.filter(d => d.id !== id));
    } catch {
      alert("ไม่สามารถลบไฟล์ได้");
    }
  };

  const handleDeleteLessonPlan = async (e: React.MouseEvent, id: string, title: string) => {
    e.stopPropagation();
    if (!confirm(`ลบแผนการสอน "${title}" ออกจากระบบ?`)) return;
    try {
      await kruApi.deleteLessonPlan(id);
      setLessonPlans(prev => prev.filter(p => p.id !== id));
      if (lpPopupId === id) closeLpPopup();
    } catch {
      alert("ไม่สามารถลบแผนการสอนได้");
    }
  };

  const openPopup = (item: UploadedFile, type: "plan" | "exam" | "score") => { setPopupItem(item); setPopupType(type); };
  const closePopup = () => { setPopupItem(null); setPopupType(null); };

  const getStatusBadge = (status: UploadedFile["status"]) => {
    if (status === "uploaded") return <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-muted text-muted-foreground border border-border"><CheckCircle className="w-3 h-3" />อัพโหลดแล้ว</span>;
    if (status === "pending_extract") return <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-amber-100 dark:bg-amber-950 text-amber-700 dark:text-amber-300 border border-amber-200 dark:border-amber-800"><Clock className="w-3 h-3" />กำลังวิเคราะห์</span>;
    if (status === "extracted") return <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-blue-100 dark:bg-blue-950 text-blue-700 dark:text-blue-300 border border-blue-200 dark:border-blue-800"><AlertCircle className="w-3 h-3" />สกัดแล้ว-รอยืนยัน</span>;
    if (status === "completed") return <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800"><CheckCircle className="w-3 h-3" />บันทึกลงคลังแล้ว</span>;
    if (status === "failed") return <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-red-100 dark:bg-red-950 text-red-700 dark:text-red-300 border border-red-200 dark:border-red-800"><AlertTriangle className="w-3 h-3" />ล้มเหลว</span>;
    return <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800"><CheckCircle className="w-3 h-3" />ยืนยันแล้ว</span>;
  };

  // ── Computed vars for exam detail modal (avoid IIFE in JSX for SWC compat) ──
  const detailItems = (examDetailData?.exam_items?.length > 0)
    ? examDetailData.exam_items
    : (wave2Result?.exam_items || examDetailData?.wave2Result?.exam_items || []);
  const rawCoverage = wave2Result?.obec_coverage || examDetailData?.wave2Result?.obec_coverage;

  // Normalize detailCoverage: if stored data lacks `status` fields (old backend),
  // compute status from editedItems[].suggested_indicators
  const detailCoverage = useMemo(() => {
    if (!rawCoverage) return null;
    const indicators = rawCoverage.indicators || [];
    if (!indicators.length) return rawCoverage;

    // If indicators already have status, use as-is
    if (indicators[0]?.status) {
      return rawCoverage;
    }

    // Collect all suggested_indicators from exam items
    const matchedIds = new Set<string>();
    const matchedQuestions: Record<string, string[]> = {};
    for (const it of editedItems) {
      const inds = it.suggested_indicators || it.curriculum_standards || it.obec_indicators || [];
      const qn = String(it.question_number ?? (editedItems.indexOf(it) + 1));
      for (const ref of inds) {
        const key = String(ref);
        matchedIds.add(key);
        (matchedQuestions[key] ||= []).push(qn);
      }
    }

    let covered = 0;
    let missing = 0;
    const normalizedIndicators = indicators.map((ind: any) => {
      const indId = String(ind.id || ind.indicator_group_id || "");
      const indNumber = String(ind.indicator_number || "");
      const isCovered = matchedIds.has(indId) || matchedIds.has(indNumber);
      if (isCovered) covered++;
      else missing++;

      const qnums = matchedQuestions[indId] || matchedQuestions[indNumber] || [];
      return {
        ...ind,
        status: isCovered ? "covered" : "missing",
        matched_question: qnums.length ? qnums.map((q: string) => `ข้อ ${q}`).join(", ") : null,
      };
    });

    const total = normalizedIndicators.length;
    const missingList = normalizedIndicators.filter((r: any) => r.status === "missing");
    const ai_suggestion = rawCoverage.ai_suggestion || (missingList.length > 0
      ? `ยังขาดข้อสอบที่วัดตัวชี้วัด ${missingList.length} รายการ (${missingList.slice(0, 5).map((r: any) => r.indicator_number).join(", ")}${missingList.length > 5 ? "…" : ""}) — ควรเพิ่มข้อสอบเพื่อครอบคลุมตัวชี้วัดที่เหลือ`
      : "ข้อสอบครอบคลุมตัวชี้วัด OBEC ทั้งหมดแล้ว");

    return {
      ...rawCoverage,
      indicators: normalizedIndicators,
      total: total,
      total_indicators: total,
      covered,
      partial: 0,
      missing,
      ai_suggestion,
    };
  }, [rawCoverage, editedItems]);

  // Diagnostic: Log computed display values
  console.log("[KRU] Computed display values:", {
    detailItems_count: detailItems.length,
    detailCoverage,
    examDetailData_exam_items_count: examDetailData?.exam_items?.length || 0,
    wave2Result_exam_items_count: wave2Result?.exam_items?.length || 0,
    examDetailData_wave2Result_obec_coverage: examDetailData?.wave2Result?.obec_coverage,
    wave2Result_obec_coverage: wave2Result?.obec_coverage
  });

  // Resolve subject key: from examDetailData, editedScanFields, or course context
  const detailSubjectKey = (
    examDetailData?.subject_area ||
    (editedScanFields as any)?.subject_area ||
    course.subject ||
    ""
  ).toLowerCase().replace(/ /g, "_");
  // Map Thai label back to key if needed
  const SUBJECT_THAI_TO_KEY: Record<string, string> = {
    "คณิตศาสตร์": "mathematics", "วิทยาศาสตร์": "science", "ภาษาไทย": "language_arts",
    "สังคมศึกษา": "social_studies", "ภาษาต่างประเทศ": "foreign_language",
    "พลศึกษา": "physical_education", "ศิลปะ": "arts", "ดนตรี": "music", "เทคโนโลยี": "technology",
  };
  const resolvedSubjectKey = SUBJECT_THAI_TO_KEY[detailSubjectKey] || detailSubjectKey;
  const detailMicroSkills = (
    MICRO_SKILLS_BY_SUBJECT[resolvedSubjectKey] ||
    MICRO_SKILLS_BY_SUBJECT["foreign_language"] ||
    []
  ) as string[];

  // ── Pagination computed vars ──
  const totalPages = Math.max(1, Math.ceil(editedItems.length / itemsPerPage));
  const pageStart = (currentPage - 1) * itemsPerPage;
  const pagedItems = editedItems.slice(pageStart, pageStart + itemsPerPage);

  return (
    <div className="min-h-screen bg-background text-foreground transition-colors duration-200">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">

        {/* P16-audit (C2.1/C3.2): surface course-load failures at the top so
            users see why the header is blank instead of guessing. */}
        {courseLoadError && (
          <div className="mb-4 rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 px-4 py-3 flex items-start gap-2">
            <AlertTriangle className="w-4 h-4 text-amber-600 dark:text-amber-400 mt-0.5 shrink-0" />
            <div className="flex-1 text-sm text-amber-800 dark:text-amber-300">
              <p className="font-medium">
                {courseId ? "โหลดข้อมูลห้องเรียนไม่สำเร็จ" : "ยังไม่ได้เลือกวิชาเรียน"}
              </p>
              <p className="text-xs mt-0.5">{courseLoadError}</p>
              {!courseId && (
                <a
                  href="/plugins/kru/courses"
                  className="inline-block mt-2 text-xs font-medium px-3 py-1.5 rounded-lg bg-amber-600 hover:bg-amber-700 text-white transition-colors"
                >
                  ไปยังหน้าจัดการวิชา
                </a>
              )}
            </div>
          </div>
        )}

        {/* ── Compact Course Header ── */}
        <div className="bg-gradient-to-r from-blue-600 via-indigo-600 to-purple-600 text-white rounded-xl shadow-md px-4 py-3 mb-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 bg-white/20 backdrop-blur-sm rounded-xl flex items-center justify-center">
              <GraduationCap className="w-5 h-5 text-white" />
            </div>
            <div>
              <h2 className="text-sm font-bold leading-tight">{course.name}</h2>
              <p className="text-xs text-blue-100 font-medium">
                {SUBJECT_TH[course.subject]} · {course.grade} · ปี{course.year} เทอม{course.semester} · นักเรียน {course.studentCount} คน
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={() => router.push("/plugins/kru/courses")}
              className="bg-white/20 hover:bg-white/30 text-white text-xs font-semibold px-4 py-2 rounded-xl flex items-center gap-1.5 transition-all hover:scale-105 active:scale-95"
            >
              <ArrowLeft className="w-3.5 h-3.5" />
              กลับสู่หน้าจัดการวิชา
            </button>
          </div>
        </div>

        {/* ── Tab Navigation ── */}
        <WorkspaceTabs activeTab={activeMode} onTabChange={setActiveMode} />

        {/* ════════════════ TAB 1: อัพโหลดแผนการสอน — 2 columns ════════════════ */}
        {activeMode === "upload_lesson" && (
          <TabUploadLesson
            course={course}
            uploading={uploading}
            uploadError={uploadError}
            uploadSuccess={uploadSuccess}
            fileInputRef={fileInputRef}
            selectedFile={selectedFile}
            handleFileSelect={handleFileSelect}
            handleUpload={handleUpload}
            lessonPlans={lessonPlans}
            documents={documents}
            openLpPopup={openLpPopup}
            handleDeleteLessonPlan={handleDeleteLessonPlan}
            onToggleConsent={handleToggleDocumentConsent}
            datasetConsent={datasetConsent}
            setDatasetConsent={setDatasetConsent}
          />
        )}



        {/* ════════════════ TAB 2: อัพโหลดข้อสอบ — 2-Column Flat Layout ════════════════ */}
        {activeMode === "assessment" && (
          <TabAssessment
            examFile={examFile}
            examUploading={examUploading}
            examUploadError={examUploadError}
            examUploadSuccess={examUploadSuccess}
            examScanning={examScanning}
            examScanResult={examScanResult}
            examScanError={examScanError}
            dragOverExam={dragOverExam}
            handleExamDragOver={handleExamDragOver}
            handleExamDragLeave={handleExamDragLeave}
            handleExamDrop={handleExamDrop}
            handleExamFileSelect={handleExamFileSelect}
            handleExamUpload={handleExamUpload}
            examFileInputRef={examFileInputRef}
            wave2Loading={wave2Loading}
            wave2Result={wave2Result}
            wave2Error={wave2Error}
            linkedPlanId={linkedPlanId}
            setLinkedPlanId={setLinkedPlanId}
            lessonPlans={lessonPlans}
            examDocs={examDocs}
            setDocuments={setDocuments}
            getStatusBadge={getStatusBadge}
            setShowPlanSelectorModal={setShowPlanSelectorModal}
            setModalSelectedPlan={setModalSelectedPlan}
            setExamDetailId={setExamDetailId}
            setExamDetailData={setExamDetailData}
            setWave2Result={setWave2Result}
            setAnswerKeyExamId={setAnswerKeyExamId}
            setAnswerKeyMap={setAnswerKeyMap}
            setAnswerKeySaved={setAnswerKeySaved}
            setActiveMode={setActiveMode}
            setPrefilledAssessmentId={setPrefilledAssessmentId}
            setSelectedExamCheckboxes={setSelectedExamCheckboxes}
            setPreviewQuestions={setPreviewQuestions}
            setEditedMetadata={setEditedMetadata}
            setIsPreviewOpen={setIsPreviewOpen}
            setPreviewDocumentId={setPreviewDocumentId}
            onToggleConsent={handleToggleDocumentConsent}
            examDatasetConsent={examDatasetConsent}
            setExamDatasetConsent={setExamDatasetConsent}
            courseSubject={course.subject}
            courseGrade={course.grade}
            courseYear={course.year}
            courseSemester={course.semester}
            scanMismatches={scanMismatches}
            scanMismatchDismissed={scanMismatchDismissed}
            onDismissScanMismatch={() => setScanMismatchDismissed(true)}
            onDownloadExamTemplate={handleOpenExamTemplate}
          />
        )}

        {/* ════════════════ TAB 2.5: บันทึกเฉลย — Matrix Grid ════════════════ */}
        {activeMode === "answer_key" && (
          <TabAnswerKey
            answerKeyExamId={answerKeyExamId}
            setAnswerKeyExamId={setAnswerKeyExamId}
            answerKeyMap={answerKeyMap}
            setAnswerKeyMap={setAnswerKeyMap}
            answerKeyRefs={answerKeyRefs}
            answerKeySaved={answerKeySaved}
            setAnswerKeySaved={setAnswerKeySaved}
            answerKeyDbItems={answerKeyDbItems}
            setAnswerKeyDbItems={setAnswerKeyDbItems}
            answerKeyTypeOverrides={answerKeyTypeOverrides}
            setAnswerKeyTypeOverrides={setAnswerKeyTypeOverrides}
            setAnswerKey={setAnswerKey}
            focusNextAnswerKey={focusNextAnswerKey}
            examDocs={examDocs}
            documents={documents}
            setExamDetailId={setExamDetailId}
            setExamDetailData={setExamDetailData}
            setWave2Result={setWave2Result}
            setEditedItems={setEditedItems}
          />
        )}

        {/* ════════════════ TAB 3: อัพโหลดคะแนนสอบ — 3 columns ════════════════ */}
        {activeMode === "performance" && teacherProfileError && (
          <div className="mb-4 rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 px-4 py-3 flex items-start gap-2">
            <AlertTriangle className="w-4 h-4 text-amber-600 dark:text-amber-400 mt-0.5 shrink-0" />
            <div className="flex-1 text-sm text-amber-800 dark:text-amber-300">
              <p className="font-medium">โหลดข้อมูลครูไม่สำเร็จ</p>
              <p className="text-xs mt-0.5">{teacherProfileError}</p>
              <p className="text-xs mt-1 text-amber-700 dark:text-amber-400">
                คะแนนสอบ/แบบฟอร์มจะบันทึกไม่ได้จนกว่าจะแก้ไข — ลองเข้าสู่ระบบใหม่ หรือสร้างโปรไฟล์ครูก่อน
              </p>
            </div>
          </div>
        )}
        {activeMode === "performance" && (
          <TabPerformance
            course={course}
            prefilledAssessmentId={prefilledAssessmentId}
            setPrefilledAssessmentId={setPrefilledAssessmentId}
            examDocs={examDocs}
            scoreFileInputRef={scoreFileInputRef}
            handleScoreFileSelect={handleScoreFileSelect}
            scoreUploading={scoreUploading}
            scoreFile={scoreFile}
            scoreUploadError={scoreUploadError}
            scoreUploadSuccess={scoreUploadSuccess}
            scoreTitle={scoreTitle}
            setScoreTitle={setScoreTitle}
            assessmentType={assessmentType}
            setAssessmentType={setAssessmentType}
            examDate={examDate}
            setExamDate={setExamDate}
            selectedExamBatchId={selectedExamBatchId}
            setSelectedExamBatchId={setSelectedExamBatchId}
            examBatchList={examBatchList}
            selectedClassroomId={selectedClassroomId}
            setSelectedClassroomId={setSelectedClassroomId}
            classroomList={classroomList}
            handleScoreUpload={handleScoreUpload}
            scorePreviewLoading={scorePreviewLoading}
            reportCardLoading={reportCardLoading}
            reportCardList={reportCardList}
            handleReportCardClick={handleReportCardClick}
            handleDeleteReportCard={handleDeleteReportCard}
            handleDownloadTemplate={handleDownloadTemplate}
            templateDownloading={templateDownloading}
            templateError={templateError}
            templateSuccess={templateSuccess}
            fileMetadata={scoreFileMetadata}
            encryptionKey={teacherIdState ? getDecryptionKeyEntry(teacherIdState)?.key : undefined}
            teacherId={teacherIdState}
            onSaveGridScores={handleSaveGridScores}
            gridSaving={gridSaving}
          />
        )}

        {/* ════════════════ TAB 4: วิเคราะห์สรุปผลรายเทอมด้วย AI ════════════════ */}
        {activeMode === "analytics" && (
          <TabTermAnalytics
            course={course}
            classroomList={classroomList}
            selectedClassroomId={selectedClassroomId}
            setSelectedClassroomId={setSelectedClassroomId}
            onOpenSummary={(payload) => {
              setTermSummaryResult(payload);
              setTermSummaryOpen(true);
            }}
          />
        )}

      </div>

      {/* ════════════════ Score Mapping Modal ════════════════ */}
      <ScoreMappingModal
        open={scorePreviewOpen}
        onClose={() => setScorePreviewOpen(false)}
        previewData={scorePreviewData}
        loading={scorePreviewLoading}
        onConfirm={handleScoreConfirm}
        uploading={scoreUploading}
      />

      {/* ════════════════ Detailed Report Modal ════════════════ */}
      <DetailedReportModal
        open={reportCardDetailOpen}
        onClose={() => setReportCardDetailOpen(false)}
        data={reportCardDetail as ReportCardDetail | null}
        loading={reportCardDetailLoading}
        onDownload={(format, sections) => {
          if (reportCardDetail) handleReportCardDownload(reportCardDetail.id, format, sections);
        }}
        downloading={reportCardDownloading}
      />

      {/* ════════════════ Term Summary Report Modal (end-of-term AI executive report) ════════════════ */}
      <TermSummaryReportModal
        open={termSummaryOpen}
        onClose={() => setTermSummaryOpen(false)}
        payload={termSummaryResult}
      />

      {/* ════════════════ Popup Modal ════════════════ */}
      {popupItem && (
        <PopupModal
          popupItem={popupItem}
          popupType={popupType}
          course={course}
          lessonPlans={lessonPlans}
          documents={documents}
          closePopup={closePopup}
          getStatusBadge={getStatusBadge}
        />
      )}

      {/* ════════════════ Lesson Plan HITL Popup ════════════════ */}
      {lpPopupId && lpPopupData && (
        <LpHitlPopup
          lpPopupId={lpPopupId}
          lpPopupData={lpPopupData}
          lpObjectives={lpObjectives}
          lpAssessments={lpAssessments}
          lpIndicatorDetails={lpIndicatorDetails}
          lpLoading={lpLoading}
          lpVerifying={lpVerifying}
          lpReExtracting={lpReExtracting}
          lpActiveTab={lpActiveTab}
          lpExtractedText={lpExtractedText}
          lpExtractedFilename={lpExtractedFilename}
          lpExtractedTextLoading={lpExtractedTextLoading}
          lpTokenIn={lpTokenIn}
          lpTokenOut={lpTokenOut}
          lpCostThb={lpCostThb}
          // P12f F7/F8: surface fetch errors and per-section fallback so the
          // popup can show a retry banner instead of an infinite spinner.
          lpLoadError={lpLoadError}
          lpSectionFallback={lpSectionFallback}
          onLpReload={handleLpReload}
          courseYear={course.year}
          courseSemester={course.semester}
          courseSubject={course.subject}
          courseGrade={course.grade}
          closeLpPopup={closeLpPopup}
          handleLpTabSwitch={handleLpTabSwitch}
          handleVerifyLessonPlan={handleVerifyLessonPlan}
          handleReExtract={handleReExtract}
          BLOOM_LEVELS={BLOOM_LEVELS}
          ASSESSMENT_TYPES={ASSESSMENT_TYPES}
          TOOL_TYPES={TOOL_TYPES}
          onLessonPlanUpdated={() => { if (lpPopupId) openLpPopup(lpPopupId); }}
        />
      )}

      {/* ════════════════ Smart Plan Selector Modal (Single-Select) ════════════════ */}
      {showPlanSelectorModal && (
        <PlanSelectorModal
          showPlanSelectorModal={showPlanSelectorModal}
          planSortMode={planSortMode}
          setPlanSortMode={setPlanSortMode}
          modalSelectedPlan={modalSelectedPlan}
          setModalSelectedPlan={setModalSelectedPlan}
          lessonPlansRaw={lessonPlansRaw}
          setShowPlanSelectorModal={setShowPlanSelectorModal}
          setLinkedPlanId={setLinkedPlanId}
          applyPlanAutoFill={applyPlanAutoFill}
        />
      )}

      {/* ════════════════ Exam Detail Full-width Modal ════════════════ */}
      {examDetailId && (
        <ExamDetailModal
          examDetailId={examDetailId}
          examDetailData={examDetailData}
          setExamDetailId={setExamDetailId}
          setExamDetailData={setExamDetailData}
          editedMetadata={editedMetadata}
          setEditedMetadata={setEditedMetadata}
          editedItems={editedItems}
          setEditedItems={setEditedItems}
          updateItem={updateItem}
          lessonPlans={lessonPlans}
          linkedPlanId={linkedPlanId}
          wave2Loading={wave2Loading}
          wave2Result={wave2Result}
          detailCoverage={detailCoverage}
          detailMicroSkills={detailMicroSkills}
          currentPage={currentPage}
          setCurrentPage={setCurrentPage}
          itemsPerPage={itemsPerPage}
          setItemsPerPage={setItemsPerPage}
          totalPages={totalPages}
          pageStart={pageStart}
          pagedItems={pagedItems}
          pdfPreviewOpen={pdfPreviewOpen}
          setPdfPreviewOpen={setPdfPreviewOpen}
          examPreviewUrlRef={examPreviewUrlRef}
          courseId={courseId}
          obecSelection={obecSelection}
          setDocuments={setDocuments}
          refreshDocuments={refreshDocuments}
          setAnswerKeyExamId={setAnswerKeyExamId}
          setAnswerKeyMap={setAnswerKeyMap}
          setAnswerKeySaved={setAnswerKeySaved}
          setActiveMode={setActiveMode}
          insertQuestionAfter={insertQuestionAfter}
          duplicateQuestion={duplicateQuestion}
          deleteQuestion={deleteQuestion}
          consentChecked={!!documents.find(d => d.id === examDetailId)?.consent_for_training}
          onToggleConsent={handleToggleDocumentConsent}
          mismatches={detailMismatches}
          mismatchDismissed={detailMismatchDismissed}
          onDismissMismatch={() => setDetailMismatchDismissed(true)}
        />
      )}

      {/* ════════════════ Per-exam template download (classroom picker) ════════════════ */}
      <ClassroomPickerModal
        open={!!examTemplateDocId}
        onOpenChange={(o) => { if (!o) setExamTemplateDocId(null); }}
        classrooms={classroomList}
        courseGrade={course.grade}
        examName={examTemplateDocName}
        onConfirm={handleConfirmExamTemplate}
        downloading={examTemplateDownloading}
        error={examTemplateError}
      />

      {/* PDPA Key Modal */}
      {showKeyModal && (
        <PDPAKeyModal
          showKeyModal={showKeyModal}
          setShowKeyModal={setShowKeyModal}
          keyInput={keyInput}
          setKeyInput={setKeyInput}
          handleUnlock={handleUnlock}
        />
      )}

      {/* Exam Preview Modal */}
      <Modal open={isPreviewOpen} onOpenChange={setIsPreviewOpen}>
        <ModalContent className="max-w-6xl w-[95vw] max-h-[90vh] overflow-hidden flex flex-col p-6">
          <ModalHeader className="pb-4 border-b border-muted">
            <ModalTitle className="text-xl flex items-center gap-2">
              <FileText className="h-5 w-5 text-primary" />
              ตัวอย่างข้อสอบจำลอง: {editedMetadata.exam_title || "Exam Preview"}
            </ModalTitle>
          </ModalHeader>
          
          <div className="flex-1 overflow-y-auto mt-4 pr-1">
            <ExamSheetRenderer
              initialQuestions={previewQuestions}
              examName={editedMetadata.exam_title || "Exam Preview"}
              documentId={previewDocumentId || undefined}
              subjectArea={editedMetadata.subject_area || undefined}
              gradeLabel={editedMetadata.grade_label || undefined}
              semester={editedMetadata.semester || undefined}
              academicYear={editedMetadata.academic_year || undefined}
              examType={editedMetadata.exam_type || undefined}
              totalScore={editedMetadata.total_score}
            />
          </div>
        </ModalContent>
      </Modal>
    </div>
  );
}

function WorkspacePage() {
  const searchParams = useSearchParams();
  const courseId = searchParams.get("course");
  const documentId = searchParams.get("document");
  return <WorkspacePageContent courseId={courseId} initialDocumentId={documentId} />;
}

export default function Page() {
  return (
    <Suspense fallback={<div className="p-6 text-center">Loading workspace...</div>}>
      <WorkspacePage />
    </Suspense>
  );
}