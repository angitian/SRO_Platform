"use client";

import { useState, useEffect, Suspense, useRef, useCallback } from "react";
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
} from "lucide-react";
import { Card } from "@/components/ui/card";
import { WorkspaceTabs } from "@/components/kru/workspace-tabs";
import { setDecryptionKey } from "@/lib/pdpa-utils";
import { kruApi, type FullScanMetadata, type AssessmentScanResponse } from "@/lib/kru-api";
import { postgresApi } from "@/lib/api";
import { SUBJECT_TH, GRADE_MAP, MICRO_SKILLS_BY_SUBJECT } from "@/lib/constants/kru-education";
import OBECSelector, { type OBECSelection } from "@/components/kru/upload/OBECSelector";
import SmartPreviewPanel, { type PreviewFields } from "@/components/kru/upload/SmartPreviewPanel";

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
  uploadTime: string;
  uploader: string;
  fileSize: string;
  status: "uploaded" | "pending_extract" | "extracted" | "verified";
  linkedPlanIds?: string[];
  linkedExamIds?: string[];
  examType?: string;
  planName?: string;
  weekNo?: string;
  className?: string;
  scoreName?: string;
}

// ── Helpers ──────────────────────────────────────────────────────────────────

// ── Main Component ───────────────────────────────────────────────────────────
function WorkspacePageContent({ courseId }: { courseId: string | null }) {
  const router = useRouter();

  const [activeMode, setActiveMode] = useState<"assessment" | "answer_key" | "performance" | "upload_lesson">("upload_lesson");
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
  const [examName, setExamName] = useState("");
  const [examType, setExamType] = useState("");
  const [editedScanFields, setEditedScanFields] = useState<Partial<AssessmentScanResponse>>({});
  const [dragOverExam, setDragOverExam] = useState(false);

  // ── Wave 2 analysis state ──
  const [wave2Loading, setWave2Loading] = useState(false);
  const [wave2Result, setWave2Result] = useState<{ exam_items: any[]; obec_coverage: any } | null>(null);
  const [wave2Error, setWave2Error] = useState<string | null>(null);

  // ── Exam detail modal ──
  const [examDetailId, setExamDetailId] = useState<string | null>(null);
  const [examDetailData, setExamDetailData] = useState<any>(null);
  const [editedItems, setEditedItems] = useState<any[]>([]);
  const [editedMetadata, setEditedMetadata] = useState<{
    subject_area: string;
    grade_label: string;
    total_items: number;
    exam_title: string;
    academic_year: string;
    semester: string;
  }>({
    subject_area: "",
    grade_label: "",
    total_items: 0,
    exam_title: "",
    academic_year: "",
    semester: "",
  });
  const [pdfPreviewOpen, setPdfPreviewOpen] = useState<number | null>(null);
  const examPreviewUrlRef = useRef<string | null>(null);
  const [currentPage, setCurrentPage] = useState(1);
  const [itemsPerPage, setItemsPerPage] = useState(10);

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

      setEditedItems(detailItems.map((it: any) => ({
        ...it,
        difficulty_level: normalizeDifficulty(it.difficulty_level),
        language_skills: (it.language_skills && it.language_skills.length > 0)
          ? it.language_skills
          : suggestSkills(it.bloom_level || "understand", microSkills),
      })));
    }
  }, [examDetailData?.exam_items, wave2Result?.exam_items, examDetailData?.wave2Result?.exam_items]);

  // Initialize editedMetadata when examDetailData changes
  useEffect(() => {
    if (!examDetailData) return;
    setEditedMetadata({
      subject_area: examDetailData.subject_area || "",
      grade_label: examDetailData.grade_label || "",
      total_items: examDetailData.total_items || 0,
      exam_title: examDetailData.exam_title || "",
      academic_year: examDetailData.academic_year || "",
      semester: examDetailData.semester || "",
    });
    setCurrentPage(1);
  }, [examDetailData]);

  const updateItem = (idx: number, field: string, val: any) =>
    setEditedItems(prev => prev.map((it, i) => i === idx ? { ...it, [field]: val } : it));

  // ── Answer Key Tab state ──
  const [answerKeyExamId, setAnswerKeyExamId] = useState<string | null>(null);
  const [answerKeyMap, setAnswerKeyMap] = useState<Record<number, string>>({});
  const answerKeyRefs = useRef<Array<HTMLElement | null>>([]);
  const [answerKeySaved, setAnswerKeySaved] = useState(false);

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
  const [lpPopupData, setLpPopupData] = useState<any>(null);
  const [lpObjectives, setLpObjectives] = useState<any[]>([]);
  const [lpAssessments, setLpAssessments] = useState<any[]>([]);
  const [lpLoading, setLpLoading] = useState(false);
  const [lpVerifying, setLpVerifying] = useState(false);
  const [lpReExtracting, setLpReExtracting] = useState(false);

  const openLpPopup = async (planId: string) => {
    setLpPopupId(planId);
    setLpLoading(true);
    setLpObjectives([]);
    setLpAssessments([]);
    try {
      const [planRes, objRes, assRes] = await Promise.all([
        kruApi.getLessonPlans(courseId || undefined),
        kruApi.getLearningObjectives(planId),
        kruApi.getAssessmentItems(planId),
      ]);
      const plans = (planRes as any)?.data?.items || [];
      setLpPopupData(plans.find((p: any) => p.id === planId) || null);
      setLpObjectives((objRes as any)?.data?.items || []);
      setLpAssessments((assRes as any)?.data?.items || []);
    } catch {
      setLpPopupData(null);
    } finally {
      setLpLoading(false);
    }
  };

  const closeLpPopup = () => {
    setLpPopupId(null);
    setLpPopupData(null);
    setLpObjectives([]);
    setLpAssessments([]);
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

  // Load current course from API
  useEffect(() => {
    async function load() {
      try {
        const res = await kruApi.getAcademicContexts();
        const items = (res as any)?.data?.items || [];
        const found = items.find((c: any) => c.id === courseId);
        if (found) {
          setCourse({
            id: found.id,
            name: found.name,
            subject: found.subject_area,
            grade: (() => {
              const gl = found.grade_level;
              const al = found.academic_level;
              if (!gl) return "ป.1";
              if (al === "kindergarten") return `อ.${gl}`;
              if (al === "primary") return `ป.${gl}`;
              if (al === "lower_secondary") return `ม.${gl - 6}`;
              if (al === "upper_secondary") return `ม.${gl - 6}`;
              return `ป.${gl}`;
            })(),
            year: found.academic_year || "2567",
            semester: found.semester || "1",
            studentCount: found.class_size || 0,
            color: "#3b82f6",
          });
        }
      } catch {
        // Fail silently
      }
    }
    load();
  }, [courseId]);

  // ── SUBJECT/GRADE options + mappings (declared early for use in effects) ──
  const SUBJECT_OPTIONS = ["คณิตศาสตร์", "วิทยาศาสตร์", "ภาษาไทย", "สังคมศึกษา", "ภาษาต่างประเทศ", "ศิลปะ", "สุขศึกษา", "การงานอาชีพ"];
  const GRADE_OPTIONS = ["ป.1", "ป.2", "ป.3", "ป.4", "ป.5", "ป.6", "ม.1", "ม.2", "ม.3", "ม.4", "ม.5", "ม.6"];

  // Mapping: English subject_area (from AcademicContext) → Thai label (for dropdown)
  const SUBJECT_EN_TO_THAI: Record<string, string> = {
    mathematics: "คณิตศาสตร์",
    science: "วิทยาศาสตร์",
    thai: "ภาษาไทย",
    social_studies: "สังคมศึกษา",
    foreign_language: "ภาษาต่างประเทศ",
    art: "ศิลปะ",
    health: "สุขศึกษา",
    career: "การงานอาชีพ",
  };

  // Only show missing-field warnings for fields that have UI inputs in the exam scan preview
  const EXAM_SCAN_FIELDS = ["subject_area", "grade_label", "academic_year", "semester", "exam_title", "total_items"];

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
    }
  }, [course.id]); // eslint-disable-line react-hooks/exhaustive-deps

  // ── Lesson Plans & Documents ──
  const [lessonPlans, setLessonPlans] = useState<LessonPlan[]>([]);
  const [documents, setDocuments] = useState<UploadedFile[]>([]);
  const [loadingWorkspace, setLoadingWorkspace] = useState(false);

  useEffect(() => {
    if (!courseId) return;
    let cancelled = false;
    async function loadWorkspace() {
      setLoadingWorkspace(true);
      try {
        // Fetch lesson plans
        const lpRes = await kruApi.getLessonPlans(courseId || undefined);
        const lpItems = (lpRes as any)?.data?.items || [];
        if (!cancelled) {
          setLessonPlansRaw(lpItems);
          setLessonPlans(lpItems.map((lp: any) => ({
            id: lp.id,
            title: lp.title || lp.unit_title || "ไม่มีชื่อ",
            objectives: lp.description || "",
            status: (lp.processing_status as LessonPlan["status"]) || "pending",
          })));
        }
        // Fetch documents
        const docRes = await kruApi.getDocuments(undefined, 100);
        const docItems = (docRes as any)?.data?.documents || [];
        if (!cancelled) {
          setDocuments(docItems.map((doc: any) => ({
            id: doc.id,
            filename: doc.filename || doc.original_filename || "ไม่มีชื่อ",
            uploadTime: doc.created_at ? new Date(doc.created_at).toLocaleString("th-TH") : "",
            uploader: "",
            fileSize: doc.file_size ? `${(doc.file_size / 1024 / 1024).toFixed(1)} MB` : "",
            status: mapDocStatus(doc.processing_status),
            linkedPlanIds: [],
            linkedExamIds: [],
            examType: "",
            planName: "",
            weekNo: "",
            className: "",
            scoreName: "",
          })));
        }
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

  // ── Auto-refresh polling ──
  const pollIntervalRef = useRef<NodeJS.Timeout | null>(null);
  const isPollingRef = useRef(false);

  const refreshLessonPlans = useCallback(async () => {
    try {
      const lpRes = await kruApi.getLessonPlans(courseId || undefined);
      const lpItems = (lpRes as any)?.data?.items || [];
      setLessonPlansRaw(lpItems);
      setLessonPlans(lpItems.map((lp: any) => ({
        id: lp.id,
        title: lp.title || lp.unit_title || "ไม่มีชื่อ",
        objectives: lp.description || "",
        status: (lp.processing_status as LessonPlan["status"]) || "pending",
      })));
    } catch {
      // silent
    }
  }, [courseId]);

  const refreshDocuments = useCallback(async () => {
    try {
      const docRes = await kruApi.getDocuments(undefined, 100);
      const docItems = (docRes as any)?.data?.documents || [];
      setDocuments(docItems.map((doc: any) => ({
        id: doc.id,
        filename: doc.filename || doc.original_filename || "ไม่มีชื่อ",
        uploadTime: doc.created_at ? new Date(doc.created_at).toLocaleString("th-TH") : "",
        uploader: "",
        fileSize: doc.file_size ? `${(doc.file_size / 1024 / 1024).toFixed(1)} MB` : "",
        status: mapDocStatus(doc.processing_status),
        linkedPlanIds: [],
        linkedExamIds: [],
        examType: "",
        planName: "",
        weekNo: "",
        className: "",
        scoreName: "",
      })));
    } catch {
      // silent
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
      d => d.status === "pending_extract" || d.status === "uploaded"
    );
    if (hasPending) {
      startPolling();
    } else {
      stopPolling();
    }
    return () => stopPolling();
  }, [lessonPlans, documents, startPolling, stopPolling]);

  function mapDocStatus(status?: string): UploadedFile["status"] {
    if (status === "completed" || status === "verified") return "verified";
    if (status === "processing" || status === "pending") return "pending_extract";
    if (status === "extracted" || status === "needs_review") return "extracted";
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
  const [planName, setPlanName] = useState("");
  const [weekNo, setWeekNo] = useState(1);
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

  // ── Smart Preview state (2-Wave Adaptive Chunking) ──
  const [scanning, setScanning] = useState(false);
  const [scanError, setScanError] = useState<string | null>(null);
  const [scannedMeta, setScannedMeta] = useState<FullScanMetadata | null>(null);
  const [showPreview, setShowPreview] = useState(false);
  // Preview fields managed by SmartPreviewPanel component
  const [previewFields, setPreviewFields] = useState<PreviewFields | null>(null);

  // Auto-fill planName when strand selected
  useEffect(() => {
    if (obecSelection.strandName && !planName) {
      setPlanName(`แผนการสอน ${obecSelection.strandName}`);
    }
  }, [obecSelection.strandName]);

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
    setScanError(null);
    setShowPreview(false);
    setScannedMeta(null);
    setObecSelection({ strandName: "", curriculumYear: 2560, standardCode: "", indicatorIds: [] });
    if (file) {
      handleScan(file);
    }
  };

  const handleScan = async (file: File) => {
    setScanning(true);
    setScanError(null);
    try {
      const res = await kruApi.scanMetadata(file);
      const meta: FullScanMetadata = res.data;
      setScannedMeta(meta);
      setShowPreview(true);
      // Auto-fill plan name if unit/lesson available
      const autoName = meta?.unit_number
        ? `แผนการสอน หน่วยที่ ${meta.unit_number}${meta.lesson_number ? ` แผนที่ ${meta.lesson_number}` : ""}`
        : "";
      if (autoName && !planName) setPlanName(autoName);
      // Auto-populate OBECSelector from curriculum_alignment
      if (meta.curriculum_alignment?.strand) {
        setObecSelection({
          strandName: meta.curriculum_alignment.strand,
          curriculumYear: 2560,
          standardCode: meta.curriculum_alignment.standard_code || "",
          indicatorIds: meta.curriculum_alignment.indicator_ids,
        });
      }
    } catch (err: any) {
      setScanError(err?.response?.data?.detail || "สแกนไฟล์ไม่สำเร็จ กรุณากรอกข้อมูลเอง");
      setShowPreview(true);
    } finally {
      setScanning(false);
    }
  };

  const handleUpload = async () => {
    if (!selectedFile) {
      setUploadError("กรุณาเลือกไฟล์แผนการสอน");
      return;
    }
    if (!planName.trim()) {
      setUploadError("กรุณากรอกชื่อแผนการสอน");
      return;
    }
    if (!obecSelection.strandName) {
      setUploadError("กรุณาเลือกสาระ OBEC");
      return;
    }
    if (obecSelection.indicatorIds.length === 0) {
      setUploadError("กรุณาเลือกตัวชี้วัด OBEC อย่างน้อย 1 ข้อ");
      return;
    }

    setUploading(true);
    setUploadError(null);
    setUploadSuccess(null);

    try {
      // Use preview values (user may have edited them)
      const previewGrade = previewFields?.grade || course.grade;
      const gradeInfo = GRADE_MAP[previewGrade] || { academic_level: "primary", grade_level: 1 };
      const academicLevel = previewGrade.startsWith("ม.")
        ? (parseInt(previewGrade.replace(/[^0-9]/g, "")) >= 4 ? "upper_secondary" : "lower_secondary")
        : gradeInfo.academic_level;
      // gradeLevel removed — no longer needed after removing createAcademicContext

      // 1. Use current course ID directly
      const academicContextId = courseId;
      if (!academicContextId) throw new Error("ไม่พบ course ที่เปิดอยู่");

      // 2. Resolve project UUID
      let projectId = "";
      try {
        const projRes = await postgresApi.get('projects/');
        const projects = projRes.data?.projects || projRes.data?.items || [];
        if (projects.length > 0 && projects[0].id) {
          projectId = projects[0].id;
        } else {
          const newProj = await postgresApi.post('projects/', {
            name: "KRU Default",
            plugin_type: "kru",
            description: "Default project for KRU lesson plans",
          });
          projectId = newProj.data?.id || "";
        }
      } catch {
        // fallback: let backend handle it
      }

      // 3. Upload document
      const formData = new FormData();
      formData.append("file", selectedFile);
      if (projectId) formData.append("project_id", projectId);
      const docRes = await kruApi.uploadDocument(formData);
      const documentId = docRes.data?.id;
      if (!documentId) throw new Error("ไม่ได้รับ document_id");

      // 4. Trigger KRU extraction with OBEC metadata
      //    Reuse scan results from smart preview to avoid context drift and duplicate LLM work
      const extractRes = await kruApi.extractLessonPlan({
        document_id: documentId,
        academic_context_id: academicContextId,
        lesson_title: planName,
        subject_area: previewFields?.subject || course.subject,
        academic_level: academicLevel,
        duration_minutes: scannedMeta?.duration_minutes || 50,
        obec_strand_name: obecSelection.strandName,
        obec_standard_codes: obecSelection.standardCode ? [obecSelection.standardCode] : undefined,
        obec_indicator_ids: obecSelection.indicatorIds,
        obec_curriculum_year: obecSelection.curriculumYear,
        pre_scanned_objectives: scannedMeta?.learning_objectives || undefined,
        pre_scanned_assessments: scannedMeta?.assessments || undefined,
        pre_scanned_teaching_methods: scannedMeta?.teaching_methods || undefined,
        pre_scanned_activities: scannedMeta?.activities || undefined,
        pre_scanned_resources_needed: scannedMeta?.resources_needed || undefined,
        pre_scanned_duration_minutes: scannedMeta?.duration_minutes || undefined,
        unit_title: scannedMeta?.unit_title || undefined,
        unit_number: scannedMeta?.unit_number || undefined,
        lesson_number: scannedMeta?.lesson_number || undefined,
      });

      setUploadSuccess(
        `✅ อัพโหลดสำเร็จ — กำลังประมวลผล (run_id: ${extractRes.data?.run_id})`
      );
      setPlanName("");
      setSelectedFile(null);
      setShowPreview(false);
      setScannedMeta(null);
      setObecSelection({ strandName: "", curriculumYear: 2560, standardCode: "", indicatorIds: [] });
      if (fileInputRef.current) fileInputRef.current.value = "";
      // Refresh lesson plans and documents immediately
      await refreshAll();
      // Auto-clear success message after 3 seconds
      setTimeout(() => setUploadSuccess(null), 3000);
    } catch (err: any) {
      setUploadError(err?.response?.data?.detail || err.message || "เกิดข้อผิดพลาด");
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
      // Merge scan results with prev (prev || scan_value — don't overwrite auto-filled values with null)
      setEditedScanFields(prev => ({
        ...prev,
        subject_area: prev.subject_area || data.subject_area || null,
        grade_label: prev.grade_label || data.grade_label || null,
        exam_title: data.exam_title || prev.exam_title || null,
        total_items: data.total_items || prev.total_items || 0,
        academic_year: prev.academic_year || data.academic_year || null,
        semester: prev.semester || data.semester || null,
      }));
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
    setExamUploading(true);
    setExamUploadError(null);
    setExamUploadSuccess(null);
    try {
      let projectId = "";
      try {
        const projRes = await postgresApi.get('projects/');
        const projects = projRes.data?.projects || projRes.data?.items || [];
        if (projects.length > 0 && projects[0].id) projectId = projects[0].id;
      } catch { /* fallback */ }

      const formData = new FormData();
      formData.append("file", examFile);
      if (projectId) formData.append("project_id", projectId);
      formData.append("force_new", "true");
      const docRes = await kruApi.uploadDocument(formData);
      const documentId = docRes.data?.id;
      if (!documentId) throw new Error("ไม่ได้รับ document_id");

      // Always persist to localStorage so examDocs filter recognizes this file as an exam
      const persistData = { ...(examScanResult || {}), ...editedScanFields, examName, examType, linkedPlanId, wave2Result };
      localStorage.setItem(`examScan_${documentId}`, JSON.stringify(persistData));

      // ── Trigger Wave 2 after upload if a lesson plan is linked ──
      if (linkedPlanId) {
        const planRaw = lessonPlansRaw.find((lp: any) => lp.id === linkedPlanId);
        const indicatorIds: string[] = planRaw?.obec_indicator_ids || [];
        // Run Wave 2 in background (non-blocking) using the original examFile
        handleWave2Analysis(examFile, editedScanFields, planRaw, indicatorIds).then(() => {
          // Persist Wave 2 result to localStorage after it completes
          setWave2Result(prev => {
            if (prev) {
              const updatedPersist = { ...persistData, wave2Result: prev, exam_items: prev.exam_items };
              localStorage.setItem(`examScan_${documentId}`, JSON.stringify(updatedPersist));
            }
            return prev;
          });
        });
      }

      setExamUploadSuccess("✅ อัปโหลดข้อสอบสำเร็จ");
      setExamFile(null);
      setExamScanResult(null);
      setExamScanError(null);
      setEditedScanFields({});
      setExamName("");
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

  // ── Score file handlers ──
  const handleScoreFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0] ?? null;
    setScoreFile(file);
    setScoreUploadError(null);
    setScoreUploadSuccess(null);
  };

  const handleScoreUpload = async () => {
    if (!scoreFile) {
      setScoreUploadError("กรุณาเลือกไฟล์คะแนนสอบ");
      return;
    }
    setScoreUploading(true);
    setScoreUploadError(null);
    setScoreUploadSuccess(null);
    try {
      let projectId = "";
      try {
        const projRes = await postgresApi.get('projects/');
        const projects = projRes.data?.projects || projRes.data?.items || [];
        if (projects.length > 0 && projects[0].id) projectId = projects[0].id;
      } catch { /* fallback */ }

      const formData = new FormData();
      formData.append("file", scoreFile);
      if (projectId) formData.append("project_id", projectId);
      const docRes = await kruApi.uploadDocument(formData);
      const documentId = docRes.data?.id;
      if (!documentId) throw new Error("ไม่ได้รับ document_id");

      setScoreUploadSuccess("✅ อัปโหลดคะแนนสอบสำเร็จ");
      setScoreFile(null);
      if (scoreFileInputRef.current) scoreFileInputRef.current.value = "";
      await refreshAll();
      setTimeout(() => setScoreUploadSuccess(null), 3000);
    } catch (err: any) {
      setScoreUploadError(err?.response?.data?.detail || err.message || "เกิดข้อผิดพลาด");
    } finally {
      setScoreUploading(false);
    }
  };

  // ── Filter documents by file type for each tab ──
  // examDocs: only PDFs/DOCXs that have a scan result in localStorage (uploaded via exam tab)
  const examDocs = documents.filter(d =>
    /\.(pdf|docx)$/i.test(d.filename) &&
    typeof window !== "undefined" &&
    !!localStorage.getItem(`examScan_${d.id}`)
  );
  const scoreDocs = documents.filter(d => /\.(csv|xlsx)$/i.test(d.filename));
  // lessonDocs: PDFs/DOCXs/TXTs that are NOT exam files
  const lessonDocs = documents.filter(d =>
    /\.(pdf|docx|txt)$/i.test(d.filename) &&
    !(typeof window !== "undefined" && !!localStorage.getItem(`examScan_${d.id}`))
  );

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
      handleExamScan(file);
    }
  };

  // ── Auto-fill form fields when a lesson plan is linked (prev || new pattern) ──
  // Only fills subject_area + grade_label from plan; academic_year + semester come from course context
  const applyPlanAutoFill = (planId: string) => {
    const raw = lessonPlansRaw.find((lp: any) => lp.id === planId);
    if (!raw) return;
    setEditedScanFields((prev: any) => ({
      ...prev,
      subject_area: prev.subject_area || SUBJECT_EN_TO_THAI[raw.subject_area] || raw.subject_area || null,
      grade_label: prev.grade_label || (raw.grade_level ? GRADE_OPTIONS[raw.grade_level - 1] : null),
    }));
  };

  // ── Wave 2: Extract exam items + OBEC coverage analysis ──
  const handleWave2Analysis = async (
    file: File,
    fields: Partial<AssessmentScanResponse>,
    planRaw?: any,
    indicatorIds?: string[],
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
      const res = await kruApi.scanAssessmentWave2(formData);
      const data = res.data as { exam_items: any[]; obec_coverage: any; total_items_extracted: number };
      setWave2Result(data);
      // Update examScanResult with exam_items for the detail modal
      if (examScanResult) {
        setExamScanResult(prev => prev ? { ...prev, exam_items: data.exam_items } : prev);
      }
    } catch (err: any) {
      setWave2Error(err?.response?.data?.detail || err.message || "วิเคราะห์ Wave 2 ไม่สำเร็จ");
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
    if (status === "uploaded") return <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-gray-100 text-gray-700 border border-gray-200"><CheckCircle className="w-3 h-3" />อัพโหลดแล้ว</span>;
    if (status === "pending_extract") return <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-amber-100 text-amber-700 border border-amber-200"><Clock className="w-3 h-3" />รอสกัดข้อมูล</span>;
    if (status === "extracted") return <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-700 border border-blue-200"><AlertCircle className="w-3 h-3" />สกัดแล้ว-รอยืนยัน</span>;
    return <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-emerald-100 text-emerald-700 border border-emerald-200"><CheckCircle className="w-3 h-3" />ยืนยันแล้ว</span>;
  };

  // ── Computed vars for exam detail modal (avoid IIFE in JSX for SWC compat) ──
  const detailItems = (examDetailData?.exam_items?.length > 0)
    ? examDetailData.exam_items
    : (wave2Result?.exam_items || examDetailData?.wave2Result?.exam_items || []);
  const detailCoverage = wave2Result?.obec_coverage || examDetailData?.wave2Result?.obec_coverage;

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
    <div className="min-h-screen bg-slate-50">
      <div className="max-w-7xl mx-auto px-5 py-4">

        {/* ── Compact Course Header ── */}
        <div className="bg-gradient-to-r from-blue-600 via-indigo-600 to-purple-600 text-white rounded-xl shadow-md px-4 py-3 mb-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 bg-white/20 backdrop-blur-sm rounded-xl flex items-center justify-center">
              <GraduationCap className="w-5 h-5" />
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
              className="bg-white/20 hover:bg-white/30 text-white text-xs font-semibold px-4 py-2 rounded-lg flex items-center gap-1.5 transition-all hover:scale-105 active:scale-95"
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
          <div className="grid grid-cols-2 gap-5">
            {/* Left: Upload Zone */}
            <div className="bg-white border border-gray-200 rounded-2xl p-5 shadow-sm">
              <p className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-4">📤 อัพโหลดแผนการสอน</p>
              <input
                type="file"
                ref={fileInputRef}
                onChange={handleFileSelect}
                accept=".pdf,.docx,.txt"
                className="hidden"
              />
              <div
                onClick={() => fileInputRef.current?.click()}
                className="border-2 border-dashed border-gray-300 hover:border-purple-400 hover:bg-purple-50/30 rounded-2xl p-8 text-center cursor-pointer transition-all duration-300 group hover:shadow-lg mb-4"
              >
                {uploading ? (
                  <div className="flex items-center justify-center gap-2 text-purple-600">
                    <Loader2 className="w-5 h-5 animate-spin" />
                    <span className="font-medium text-sm">กำลังประมวลผล...</span>
                  </div>
                ) : (
                  <>
                    <div className="w-14 h-14 bg-purple-50 group-hover:bg-purple-100 rounded-2xl flex items-center justify-center mx-auto mb-3 transition-all group-hover:scale-110">
                      <Upload className="w-6 h-6 text-purple-400" />
                    </div>
                    <p className="font-semibold text-gray-700 text-sm">ลากวางหรือคลิกอัพโหลด</p>
                    <p className="text-xs text-gray-400 mt-1">.pdf, .docx, .txt — สูงสุด 50 MB</p>
                  </>
                )}
              </div>
              <div className="space-y-3">
                {selectedFile && (
                  <div className="bg-purple-50 border border-purple-200 rounded-lg px-3 py-2 flex items-center gap-2">
                    <FileText className="w-4 h-4 text-purple-500 shrink-0" />
                    <span className="text-xs text-purple-700 truncate">{selectedFile.name}</span>
                  </div>
                )}

                {/* Scanning state */}
                {scanning && (
                  <div className="flex items-center gap-2 text-purple-600 bg-purple-50 border border-purple-200 rounded-lg px-3 py-2">
                    <Loader2 className="w-4 h-4 animate-spin" />
                    <span className="text-xs font-medium">🤖 AI กำลังอ่านไฟล์...</span>
                  </div>
                )}
                {scanError && (
                  <div className="text-xs text-amber-600 bg-amber-50 border border-amber-200 rounded-lg px-3 py-2">
                    ⚠️ {scanError}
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
                  <>
                    <div>
                      <label className="block text-xs font-medium text-gray-600 mb-1">ชื่อแผนการสอน</label>
                      <input
                        type="text"
                        value={planName}
                        onChange={e => setPlanName(e.target.value)}
                        placeholder="เช่น แผนการสอน คณิตศาสตร์ สัปดาห์ที่ 1"
                        className="w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-purple-400"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-medium text-gray-600 mb-1">สัปดาห์ที่</label>
                      <select
                        value={weekNo}
                        onChange={e => setWeekNo(Number(e.target.value))}
                        className="w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-purple-400"
                      >
                        {[1,2,3,4,5,6,7,8,9,10].map(w => <option key={w} value={w}>สัปดาห์ที่ {w}</option>)}
                      </select>
                    </div>
                    <div>
                      <label className="block text-xs font-medium text-gray-600 mb-1">ห้องเรียน</label>
                      <select className="w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-purple-400">
                        <option>{course.grade}/1 ({course.studentCount} คน)</option>
                      </select>
                    </div>
                  </>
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
                  <div className="text-xs text-red-600 bg-red-50 border border-red-200 rounded-lg px-3 py-2">
                    ⚠️ {uploadError}
                  </div>
                )}
                {uploadSuccess && (
                  <div className="text-xs text-emerald-600 bg-emerald-50 border border-emerald-200 rounded-lg px-3 py-2">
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
            <div className="bg-white border border-gray-200 rounded-2xl p-5 shadow-sm">
              <p className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-4 flex items-center gap-2">
                📋 สถานะแผนการสอน
                {documents.some(d => d.status === "pending_extract" || d.status === "uploaded") && (
                  <span className="inline-flex w-2 h-2 rounded-full bg-amber-400 animate-pulse" title="กำลังโหลดสถานะ..." />
                )}
              </p>
              <div className="space-y-2">
                {lessonPlans.map((plan) => (
                  <div key={plan.id}
                    className="flex items-center justify-between p-3 rounded-xl border border-gray-200 hover:border-purple-300 hover:bg-purple-50/30 transition-all cursor-pointer"
                    onClick={() => openLpPopup(plan.id)}>
                    <div className="flex items-center gap-3 min-w-0 flex-1">
                      <FileText className="w-4 h-4 text-gray-400 shrink-0" />
                      <div className="min-w-0">
                        <p className="text-sm font-medium text-gray-800 truncate">{plan.title}</p>
                        <p className="text-xs text-gray-400">{plan.objectives?.slice(0, 60) || ""}{plan.objectives?.length > 60 ? "..." : ""}</p>
                      </div>
                    </div>
                    <div className="shrink-0 ml-3 flex items-center gap-2">
                      <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium border ${
                        plan.status === "verified"
                          ? "bg-emerald-100 text-emerald-700 border-emerald-200"
                          : plan.status === "completed" || plan.status === "extracted"
                          ? "bg-blue-100 text-blue-700 border-blue-200"
                          : plan.status === "processing"
                          ? "bg-amber-100 text-amber-700 border-amber-200 animate-pulse"
                          : plan.status === "pending"
                          ? "bg-gray-100 text-gray-600 border-gray-200"
                          : "bg-gray-100 text-gray-700 border-gray-200"
                      }`}>
                        {plan.status === "verified" ? "✅ ยืนยันแล้ว"
                          : plan.status === "completed" || plan.status === "extracted" ? "🔍 รอยืนยัน"
                          : plan.status === "processing" ? "⏳ กำลังสกัด"
                          : plan.status === "pending" ? "📤 อัพโหลดแล้ว"
                          : "📤 อัพโหลดแล้ว"}
                      </span>
                      <button
                        onClick={(e) => handleDeleteLessonPlan(e, plan.id, plan.title)}
                        className="p-1.5 rounded-lg text-gray-400 hover:text-red-500 hover:bg-red-50 transition-colors"
                        title="ลบแผนการสอน"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>
                ))}
                {lessonPlans.length === 0 && (
                  <p className="text-sm text-gray-400 text-center py-4">ยังไม่มีแผนการสอน</p>
                )}
              </div>
            </div>
          </div>
        )}

        {/* ════════════════ TAB 2: อัพโหลดข้อสอบ — 2-Column Flat Layout ════════════════ */}
        {activeMode === "assessment" && (
          <div className="grid lg:grid-cols-12 gap-5">
            {/* ── Left Column (lg:col-span-5): Dropzone + Form + Smart Linking ── */}
            <div className="lg:col-span-5 bg-white border border-gray-200 rounded-2xl p-5 shadow-sm">
              <p className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-4">� อัพโหลดข้อสอบ</p>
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
                    ? "border-blue-500 bg-blue-50 scale-[1.02]"
                    : "border-gray-300 hover:border-blue-400 hover:bg-blue-50/30"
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
                    <div className="w-14 h-14 bg-blue-50 group-hover:bg-blue-100 rounded-2xl flex items-center justify-center mx-auto mb-3 transition-all group-hover:scale-110">
                      <Upload className="w-6 h-6 text-blue-400" />
                    </div>
                    <p className="font-semibold text-gray-700 text-sm">ลากวางหรือคลิกอัพโหลด</p>
                    <p className="text-xs text-gray-400 mt-1">.pdf, .docx — สูงสุด 50 MB</p>
                    {linkedPlanId && (
                      <p className="text-xs text-blue-500 mt-2 font-medium">📌 ผูกกับแผนการสอนหลักแล้ว</p>
                    )}
                  </>
                )}
              </div>

              {/* Wave 1 Scan Results — Editable SmartPreview */}
              {examScanning && (
                <div className="flex items-center gap-2 text-blue-600 bg-blue-50 border border-blue-200 rounded-lg px-3 py-2.5 mb-3">
                  <Loader2 className="w-4 h-4 animate-spin" />
                  <span className="text-sm font-medium">กำลังสกัดข้อมูลเบื้องต้น (Wave 1)...</span>
                </div>
              )}
              {examScanError && !examScanning && (
                <div className="text-xs text-amber-700 bg-amber-50 border border-amber-200 rounded-lg px-3 py-2 mb-3">
                  ⚠️ สกัดข้อมูลเบื้องต้นไม่สำเร็จ: {examScanError}
                </div>
              )}
              {examScanResult && !examScanning && examScanResult.is_exam_file === false && (
                <div className="bg-amber-50 border border-amber-300 rounded-lg px-3 py-2 text-xs text-amber-800 flex items-start gap-2 mb-2">
                  <span className="shrink-0">⚠️</span>
                  <span>ระบบตรวจพบว่าไฟล์นี้อาจ<strong>ไม่ใช่ข้อสอบ</strong> — กรุณาตรวจสอบก่อนอัปโหลด</span>
                </div>
              )}
              {examScanResult && !examScanning && (
                <div className="bg-violet-50 border border-violet-200 rounded-xl p-4 mb-3 space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold text-violet-700">ข้อมูลที่สกัดได้เบื้องต้น (แก้ไขได้)</span>
                    <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${
                      examScanResult.wave_used === 2
                        ? "bg-blue-100 text-blue-600"
                        : "bg-gray-100 text-gray-500"
                    }`}>
                      {examScanResult.wave_used === 2 ? "Regex + LLM" : "Regex"}
                    </span>
                  </div>
                  <div className="grid grid-cols-2 gap-2">
                    <div>
                      <label className="block text-xs text-gray-500 mb-0.5">สาระ</label>
                      <select
                        value={editedScanFields.subject_area || ""}
                        onChange={(e) => setEditedScanFields(prev => ({ ...prev, subject_area: e.target.value }))}
                        className="w-full border rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400"
                      >
                        <option value="">-- เลือก --</option>
                        {SUBJECT_OPTIONS.map(s => <option key={s} value={s}>{s}</option>)}
                      </select>
                    </div>
                    <div>
                      <label className="block text-xs text-gray-500 mb-0.5">ระดับชั้น</label>
                      <select
                        value={editedScanFields.grade_label || ""}
                        onChange={(e) => setEditedScanFields(prev => ({ ...prev, grade_label: e.target.value }))}
                        className="w-full border rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400"
                      >
                        <option value="">-- เลือก --</option>
                        {GRADE_OPTIONS.map(g => <option key={g} value={g}>{g}</option>)}
                      </select>
                    </div>
                    <div className="col-span-2">
                      <label className="block text-xs text-gray-500 mb-0.5">ชื่อข้อสอบ</label>
                      <input
                        type="text"
                        value={editedScanFields.exam_title || ""}
                        onChange={(e) => setEditedScanFields(prev => ({ ...prev, exam_title: e.target.value }))}
                        placeholder="ชื่อข้อสอบ"
                        className="w-full border rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400"
                      />
                    </div>
                    <div>
                      <label className="block text-xs text-gray-500 mb-0.5">จำนวนข้อ</label>
                      <input
                        type="number"
                        value={editedScanFields.total_items ?? ""}
                        onChange={(e) => setEditedScanFields(prev => ({ ...prev, total_items: parseInt(e.target.value) || 0 }))}
                        className="w-full border rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400"
                      />
                    </div>
                    <div>
                      <label className="block text-xs text-gray-500 mb-0.5">ภาคเรียน</label>
                      <select
                        value={editedScanFields.semester || ""}
                        onChange={(e) => setEditedScanFields(prev => ({ ...prev, semester: e.target.value }))}
                        className="w-full border rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400"
                      >
                        <option value="">-- เลือก --</option>
                        <option value="1">ภาคเรียนที่ 1</option>
                        <option value="2">ภาคเรียนที่ 2</option>
                      </select>
                    </div>
                    <div className="col-span-2">
                      <label className="block text-xs text-gray-500 mb-0.5">ปีการศึกษา</label>
                      <input
                        type="text"
                        value={editedScanFields.academic_year || ""}
                        onChange={(e) => setEditedScanFields(prev => ({ ...prev, academic_year: e.target.value }))}
                        placeholder="เช่น 2567"
                        className="w-full border rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400"
                      />
                    </div>
                  </div>
                  <div className="flex items-center justify-between text-xs">
                    <span className="text-gray-500">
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
                <div className="text-xs text-violet-700 bg-violet-50 border border-violet-200 rounded-lg px-3 py-2 flex items-center gap-2">
                  <span className="inline-block w-3 h-3 border-2 border-violet-500 border-t-transparent rounded-full animate-spin" />
                  กำลังวิเคราะห์ Wave 2: สกัดรายข้อสอบ + วิเคราะห์ความครอบคลุม OBEC...
                </div>
              )}
              {wave2Error && (
                <div className="text-xs text-red-600 bg-red-50 border border-red-200 rounded-lg px-3 py-2">
                  ⚠️ Wave 2: {wave2Error}
                </div>
              )}
              {wave2Result && !wave2Loading && (
                <div className="text-xs text-emerald-700 bg-emerald-50 border border-emerald-200 rounded-lg px-3 py-2 space-y-1">
                  <div>✅ Wave 2 สำเร็จ: สกัดได้ {wave2Result.exam_items.length} ข้อ</div>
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
                  <div className="text-xs text-red-600 bg-red-50 border border-red-200 rounded-lg px-3 py-2">
                    ⚠️ {examUploadError}
                  </div>
                )}
                {examUploadSuccess && (
                  <div className="text-xs text-emerald-600 bg-emerald-50 border border-emerald-200 rounded-lg px-3 py-2">
                    {examUploadSuccess}
                  </div>
                )}

                {/* Form inputs */}
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">ชื่อชุดข้อสอบ</label>
                  <input
                    type="text"
                    value={examName}
                    onChange={(e) => setExamName(e.target.value)}
                    placeholder="เช่น สอบปลายภาค 2567/1"
                    className="w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">ประเภทการสอบ</label>
                  <select
                    value={examType}
                    onChange={(e) => setExamType(e.target.value)}
                    className="w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400"
                  >
                    <option value="">-- เลือกประเภท --</option>
                    <option>สอบปลายภาค</option>
                    <option>สอบกลางภาค</option>
                    <option>สอบย่อย</option>
                    <option>แบบฝึกหัด</option>
                    <option>อื่นๆ</option>
                  </select>
                </div>

                {/* Smart Linking — Button or Smart Tag */}
                {linkedPlanId ? (
                  <div className="flex items-center gap-2 flex-wrap">
                    {(() => {
                      const plan = lessonPlans.find(p => p.id === linkedPlanId);
                      return plan ? (
                        <span className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-blue-100 text-blue-700 text-xs font-medium rounded-full border border-blue-200">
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
                    className="w-full border-2 border-dashed border-blue-300 hover:border-blue-400 hover:bg-blue-50/50 rounded-xl px-4 py-3 text-sm text-blue-600 font-medium transition-all flex items-center justify-center gap-2"
                  >
                    📌 ผูกเชื่อมโยงแผนการสอนหลัก (คลิกเพื่อเลือกแผน...)
                  </button>
                )}

                {/* Upload button */}
                <button
                  onClick={handleExamUpload}
                  disabled={examUploading || !examFile}
                  className="w-full bg-blue-600 hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed text-white font-semibold text-sm py-2.5 rounded-xl transition-all hover:scale-105 active:scale-95 shadow-md"
                >
                  {examUploading ? "⏳ กำลังอัปโหลด..." : "📤 อัพโหลด"}
                </button>
              </div>
            </div>

            {/* ── Right Column (lg:col-span-7): Smart Datatable ── */}
            <div className="lg:col-span-7 bg-white border border-gray-200 rounded-2xl p-5 shadow-sm">
              <p className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-4">📊 คลังข้อสอบ</p>
              {examDocs.length === 0 ? (
                <div className="text-center py-12 text-gray-400 text-sm">
                  <FileText className="w-10 h-10 mx-auto mb-2 opacity-40" />
                  ยังไม่มีข้อสอบในคลัง
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b border-gray-200">
                        <th className="text-left py-2 px-3 text-xs font-bold text-gray-500">ชื่อชุดข้อสอบ</th>
                        <th className="text-center py-2 px-3 text-xs font-bold text-gray-500 whitespace-nowrap">จำนวนข้อ</th>
                        <th className="text-left py-2 px-3 text-xs font-bold text-gray-500 whitespace-nowrap">วันที่บันทึก</th>
                        <th className="text-center py-2 px-3 text-xs font-bold text-gray-500">สถานะ</th>
                        <th className="text-right py-2 px-3 text-xs font-bold text-gray-500">การจัดการ</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-100">
                      {examDocs.map((item) => {
                        const scanData = (() => {
                          try { return JSON.parse(localStorage.getItem(`examScan_${item.id}`) || "null"); }
                          catch { return null; }
                        })();
                        return (
                          <tr key={item.id} className="hover:bg-gray-50 transition-colors">
                            <td className="py-3 px-3">
                              <div className="flex items-center gap-2">
                                <FileText className="w-4 h-4 text-gray-400 shrink-0" />
                                <div className="min-w-0">
                                  <p className="text-sm font-medium text-gray-800 truncate">{scanData?.examName || item.filename}</p>
                                  {scanData?.examType && <p className="text-xs text-blue-500">{scanData.examType}</p>}
                                </div>
                              </div>
                            </td>
                            <td className="text-center py-3 px-3 text-sm text-gray-600">
                              {scanData?.total_items || "—"}
                            </td>
                            <td className="py-3 px-3 text-xs text-gray-400 whitespace-nowrap">{item.uploadTime}</td>
                            <td className="text-center py-3 px-3">{getStatusBadge(item.status)}</td>
                            <td className="py-3 px-3">
                              <div className="flex items-center justify-end gap-2">
                                <button
                                  onClick={() => {
                                    setExamDetailId(item.id);
                                    setExamDetailData(scanData);
                                    setWave2Result(scanData?.wave2Result || null);
                                  }}
                                  className="px-2.5 py-1.5 bg-gray-100 hover:bg-gray-200 text-gray-700 text-xs font-medium rounded-lg transition-all whitespace-nowrap"
                                >
                                  📝 ตรวจ/ดูข้อมูล
                                </button>
                                <button
                                  onClick={() => {
                                    setAnswerKeyExamId(item.id);
                                    setAnswerKeyMap({});
                                    setAnswerKeySaved(false);
                                    setActiveMode("answer_key");
                                  }}
                                  className="px-2.5 py-1.5 bg-amber-100 hover:bg-amber-200 text-amber-700 text-xs font-medium rounded-lg transition-all whitespace-nowrap"
                                >
                                  🔑 บันทึกเฉลย
                                </button>
                                <button
                                  onClick={() => {
                                    setPrefilledAssessmentId(item.id);
                                    setSelectedExamCheckboxes([item.id]);
                                    setActiveMode("performance");
                                  }}
                                  className="px-2.5 py-1.5 bg-emerald-100 hover:bg-emerald-200 text-emerald-700 text-xs font-medium rounded-lg transition-all whitespace-nowrap"
                                >
                                  📊 นำเข้าคะแนน
                                </button>
                                <button
                                  onClick={async () => {
                                    if (!confirm(`ลบข้อสอบ "${scanData?.examName || item.filename}" ออกจากคลัง?`)) return;
                                    try {
                                      await kruApi.deleteDocument(item.id);
                                      localStorage.removeItem(`examScan_${item.id}`);
                                      setDocuments(prev => prev.filter(d => d.id !== item.id));
                                    } catch {
                                      alert("ไม่สามารถลบข้อสอบได้");
                                    }
                                  }}
                                  className="px-2.5 py-1.5 bg-red-50 hover:bg-red-100 text-red-600 text-xs font-medium rounded-lg transition-all whitespace-nowrap"
                                >
                                  🗑️ ลบ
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

            {/* Recovery: PDFs not yet marked as exams (e.g. test5 that lost localStorage) */}
            {lessonDocs.filter(d => /\.(pdf|docx)$/i.test(d.filename)).length > 0 && (
              <div className="mt-4 border-t border-gray-100 pt-4">
                <p className="text-xs font-bold text-gray-400 uppercase tracking-wider mb-2">📎 ไฟล์ที่ยังไม่ได้ทำเครื่องหมายเป็นข้อสอบ</p>
                <div className="space-y-1.5">
                  {lessonDocs.filter(d => /\.(pdf|docx)$/i.test(d.filename)).map((item) => (
                    <div key={item.id} className="flex items-center justify-between bg-gray-50 rounded-lg px-3 py-2">
                      <div className="flex items-center gap-2 min-w-0">
                        <FileText className="w-4 h-4 text-gray-400 shrink-0" />
                        <span className="text-sm text-gray-600 truncate">{item.filename}</span>
                      </div>
                      <button
                        onClick={() => {
                          const stub = { examName: item.filename, examType: "", total_items: 0, linkedPlanId: null, wave2Result: null };
                          localStorage.setItem(`examScan_${item.id}`, JSON.stringify(stub));
                          setDocuments(prev => [...prev]);
                        }}
                        className="px-2.5 py-1 bg-blue-50 hover:bg-blue-100 text-blue-600 text-xs font-medium rounded-lg transition-all whitespace-nowrap shrink-0"
                      >
                        📥 ทำเครื่องหมายเป็นข้อสอบ
                      </button>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* ════════════════ TAB 2.5: บันทึกเฉลย — Matrix Grid ════════════════ */}
        {activeMode === "answer_key" && (
          <div className="space-y-4">
            {/* Exam selector */}
            <div className="bg-white border border-gray-200 rounded-2xl p-4 shadow-sm">
              <div className="flex items-center gap-3">
                <label className="text-xs font-bold text-gray-500 uppercase tracking-wider shrink-0">เลือกชุดข้อสอบ:</label>
                <select
                  value={answerKeyExamId || ""}
                  onChange={(e) => {
                    setAnswerKeyExamId(e.target.value || null);
                    setAnswerKeyMap({});
                    setAnswerKeySaved(false);
                  }}
                  className="flex-1 border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-amber-400"
                >
                  <option value="">— เลือกข้อสอบ —</option>
                  {examDocs.map((item) => {
                    const sd = (() => { try { return JSON.parse(localStorage.getItem(`examScan_${item.id}`) || "null"); } catch { return null; } })();
                    return (
                      <option key={item.id} value={item.id}>
                        {sd?.examName || item.filename}
                      </option>
                    );
                  })}
                </select>
                {answerKeyExamId && (
                  <button
                    onClick={() => {
                      const sd = (() => {
                        try { return JSON.parse(localStorage.getItem(`examScan_${answerKeyExamId}`) || "null"); }
                        catch { return null; }
                      })();
                      if (sd) {
                        setExamDetailId(answerKeyExamId);
                        setExamDetailData(sd);
                        setWave2Result(sd?.wave2Result || null);
                      }
                    }}
                    className="px-3 py-2 bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold rounded-lg transition-all whitespace-nowrap shrink-0 shadow-sm"
                  >
                    📝 ตรวจสอบ/แก้ไขข้อสอบ
                  </button>
                )}
              </div>
            </div>

            {/* Paywall banner */}
            <div className="bg-gradient-to-r from-amber-50 to-orange-50 border border-amber-200 rounded-xl p-3 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <span className="text-lg">🤖</span>
                <div>
                  <p className="text-xs font-semibold text-amber-800">⚡ ระบบ AI สแกนเฉลยอัตโนมัติ</p>
                  <p className="text-xs text-amber-600">โควต้าใช้งานฟรีรายวันของคุณหมดแล้ว — อัปเกรดเป็นแพ็กเกจรายเดือนเพื่อสแกนเฉลยไร้ขีดจำกัด</p>
                </div>
              </div>
              <button className="bg-orange-500 hover:bg-orange-600 text-white px-4 py-2 rounded-lg text-xs font-semibold transition-all shrink-0">
                อัปเกรด
              </button>
            </div>

            {/* Matrix Grid */}
            {answerKeyExamId ? (
              (() => {
                const sd = (() => { try { return JSON.parse(localStorage.getItem(`examScan_${answerKeyExamId}`) || "null"); } catch { return null; } })();
                const items = sd?.wave2Result?.exam_items || sd?.exam_items || [];
                if (items.length === 0) {
                  return (
                    <div className="text-center py-12 text-gray-400 text-sm bg-gray-50 rounded-xl border border-gray-100">
                      📋 ยังไม่มีข้อมูลรายข้อสอบ — กรุณาวิเคราะห์ Wave 2 ก่อน
                    </div>
                  );
                }
                const half = Math.ceil(items.length / 2);
                const col1 = items.slice(0, half);
                const col2 = items.slice(half);
                const renderAnswerInput = (item: any, idx: number) => {
                  const qType = item.question_type || "multiple_choice";
                  const val = answerKeyMap[idx] || "";
                  if (qType === "multiple_choice") {
                    const rawChoices = item.choices && typeof item.choices === "object" ? item.choices : {};
                    const rawKeys = Object.keys(rawChoices);
                    const keys = (rawKeys.length > 0 && rawKeys.every(k => /^[A-Za-z]$/.test(k)))
                      ? rawKeys
                      : ["A", "B", "C", "D"];
                    return (
                      <div className="flex gap-1.5" ref={(el) => { answerKeyRefs.current[idx] = el; }} tabIndex={0}
                        onKeyDown={(e) => {
                          const upper = e.key.toUpperCase();
                          if (keys.includes(upper)) { setAnswerKey(idx, upper); focusNextAnswerKey(idx); }
                        }}
                      >
                        {keys.map((k) => (
                          <button
                            key={k}
                            onClick={() => { setAnswerKey(idx, k); focusNextAnswerKey(idx); }}
                            className={`w-9 h-9 rounded-lg text-xs font-bold transition-all ${
                              val === k
                                ? "bg-green-500 text-white shadow-md scale-110"
                                : "bg-gray-100 hover:bg-gray-200 text-gray-600"
                            }`}
                          >
                            {k}
                          </button>
                        ))}
                      </div>
                    );
                  }
                  if (qType === "true_false") {
                    return (
                      <div className="flex gap-1.5" ref={(el) => { answerKeyRefs.current[idx] = el; }} tabIndex={0}
                        onKeyDown={(e) => {
                          if (e.key === "1" || e.key.toLowerCase() === "t") { setAnswerKey(idx, "true"); focusNextAnswerKey(idx); }
                          if (e.key === "0" || e.key.toLowerCase() === "f") { setAnswerKey(idx, "false"); focusNextAnswerKey(idx); }
                        }}
                      >
                        <button
                          onClick={() => { setAnswerKey(idx, "true"); focusNextAnswerKey(idx); }}
                          className={`px-3 h-9 rounded-lg text-xs font-bold transition-all ${
                            val === "true" ? "bg-green-500 text-white shadow-md scale-110" : "bg-gray-100 hover:bg-gray-200 text-gray-600"
                          }`}
                        >ถูก</button>
                        <button
                          onClick={() => { setAnswerKey(idx, "false"); focusNextAnswerKey(idx); }}
                          className={`px-3 h-9 rounded-lg text-xs font-bold transition-all ${
                            val === "false" ? "bg-red-500 text-white shadow-md scale-110" : "bg-gray-100 hover:bg-gray-200 text-gray-600"
                          }`}
                        >ผิด</button>
                      </div>
                    );
                  }
                  if (qType === "short_answer") {
                    return (
                      <input
                        ref={(el) => { answerKeyRefs.current[idx] = el; }}
                        type="text"
                        value={val}
                        onChange={(e) => setAnswerKey(idx, e.target.value)}
                        onKeyDown={(e) => { if (e.key === "Enter") focusNextAnswerKey(idx); }}
                        className="w-full border rounded-lg px-3 py-2 text-xs focus:outline-none focus:ring-2 focus:ring-amber-400"
                        placeholder="พิมพ์คำตอบ..."
                      />
                    );
                  }
                  // essay: score buttons 0..max_score
                  const maxScore = Math.floor(item.max_score || 3);
                  const scoreBtns = Array.from({ length: maxScore + 1 }, (_, i) => i);
                  return (
                    <div className="flex flex-wrap gap-1" ref={(el) => { answerKeyRefs.current[idx] = el; }} tabIndex={0}
                      onKeyDown={(e) => {
                        const n = parseInt(e.key, 10);
                        if (!isNaN(n) && n >= 0 && n <= maxScore) { setAnswerKey(idx, String(n)); focusNextAnswerKey(idx); }
                      }}
                    >
                      {scoreBtns.map((n) => (
                        <button
                          key={n}
                          onClick={() => { setAnswerKey(idx, String(n)); focusNextAnswerKey(idx); }}
                          className={`w-8 h-8 rounded-lg text-xs font-bold transition-all ${
                            val === String(n)
                              ? "bg-green-500 text-white shadow-md scale-110"
                              : "bg-gray-100 hover:bg-gray-200 text-gray-600"
                          }`}
                        >
                          {n}
                        </button>
                      ))}
                    </div>
                  );
                };
                const renderColumn = (colItems: any[], startIdx: number) => (
                  <div className="space-y-2">
                    {colItems.map((item, ci) => {
                      const idx = startIdx + ci;
                      const qType = item.question_type || "multiple_choice";
                      return (
                        <div key={idx} className="flex items-center gap-3 bg-white border border-gray-200 rounded-lg px-3 py-2">
                          <span className="text-xs font-bold text-gray-600 shrink-0 w-6 text-right">{idx + 1}</span>
                          <span className={`shrink-0 px-1.5 py-0.5 rounded text-[10px] font-medium ${
                            qType === "multiple_choice" ? "bg-blue-100 text-blue-700" :
                            qType === "short_answer" ? "bg-purple-100 text-purple-700" :
                            qType === "essay" ? "bg-amber-100 text-amber-700" :
                            "bg-gray-100 text-gray-700"
                          }`}>
                            {qType === "multiple_choice" ? "ปรนัย" : qType === "short_answer" ? "เติมคำ" : qType === "essay" ? "อัตนัย" : "ถูก/ผิด"}
                          </span>
                          <div className="flex-1 min-w-0">
                            {renderAnswerInput(item, idx)}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                );
                return (
                  <>
                    <div className="grid grid-cols-2 gap-4">
                      {renderColumn(col1, 0)}
                      {renderColumn(col2, half)}
                    </div>
                    {/* Save bar */}
                    <div className="flex items-center justify-between bg-white border border-gray-200 rounded-xl px-4 py-3">
                      <span className="text-xs text-gray-500">
                        {Object.keys(answerKeyMap).length} / {items.length} ข้อที่กรอกแล้ว
                        {answerKeySaved && <span className="text-green-600 ml-2">✅ บันทึกแล้ว</span>}
                      </span>
                      <button
                        onClick={() => {
                          setAnswerKeySaved(true);
                          // Merge answerKeyMap into editedItems
                          setEditedItems(prev => prev.map((it, i) => answerKeyMap[i] !== undefined ? { ...it, correct_answer: answerKeyMap[i] } : it));
                        }}
                        className="bg-amber-600 hover:bg-amber-700 text-white font-semibold text-sm px-5 py-2 rounded-xl transition-all"
                      >
                        💾 บันทึกเฉลย
                      </button>
                    </div>
                  </>
                );
              })()
            ) : (
              <div className="text-center py-12 text-gray-400 text-sm bg-gray-50 rounded-xl border border-gray-100">
                🔑 เลือกชุดข้อสอบด้านบนเพื่อเริ่มบันทึกเฉลย
              </div>
            )}
          </div>
        )}

        {/* ════════════════ TAB 3: อัพโหลดคะแนนสอบ — 3 columns ════════════════ */}
        {activeMode === "performance" && (
          <>
          {prefilledAssessmentId && (
            <div className="mb-4 flex items-center justify-between bg-emerald-50 border border-emerald-200 rounded-xl px-4 py-3">
              <div className="flex items-center gap-2 text-sm text-emerald-700">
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
            <div className="bg-white border border-gray-200 rounded-2xl p-5 shadow-sm">
              <p className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-2">📝 เลือกข้อสอบ</p>
              <p className="text-xs text-gray-400 mb-3">เลือกข้อสอบที่ไฟล์คะแนนนี้เชื่อมโยง</p>
              <div className="space-y-2">
                {examDocs.map((exam) => {
                  const checked = selectedExamCheckboxes.includes(exam.id);
                  return (
                    <div key={exam.id} onClick={() => toggleExamCheckbox(exam.id)}
                      className={`flex items-start gap-3 p-3 rounded-xl border cursor-pointer transition-all ${checked ? "border-emerald-400 bg-emerald-50 ring-2 ring-emerald-200" : "border-gray-200 hover:border-emerald-300 hover:bg-gray-50"}`}>
                      <div className={`w-4 h-4 mt-0.5 rounded border-2 flex items-center justify-center shrink-0 transition-all ${checked ? "bg-emerald-600 border-emerald-600" : "border-gray-400"}`}>
                        {checked && <CheckCircle className="w-3 h-3 text-white" />}
                      </div>
                      <div className="min-w-0">
                        <p className="text-sm font-medium text-gray-800 truncate">{exam.filename}</p>
                        {exam.examType && <p className="text-xs text-gray-500 mt-0.5">{exam.examType}</p>}
                        <div className="mt-1">{getStatusBadge(exam.status)}</div>
                      </div>
                    </div>
                  );
                })}
              </div>
              {selectedExamCheckboxes.length > 0 && (
                <p className="text-xs font-medium text-emerald-600 mt-3">เลือกแล้ว {selectedExamCheckboxes.length} ชุดข้อสอบ</p>
              )}
            </div>

            {/* Center: Upload Zone */}
            <div className="bg-white border border-gray-200 rounded-2xl p-5 shadow-sm">
              <p className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-4">📤 อัพโหลดคะแนนสอบ</p>
              <input
                type="file"
                ref={scoreFileInputRef}
                onChange={handleScoreFileSelect}
                accept=".csv,.xlsx"
                className="hidden"
              />
              <div
                onClick={() => scoreFileInputRef.current?.click()}
                className="border-2 border-dashed border-gray-300 hover:border-emerald-400 hover:bg-emerald-50/30 rounded-2xl p-8 text-center cursor-pointer transition-all duration-300 group hover:shadow-lg mb-4"
              >
                {scoreUploading ? (
                  <div className="flex items-center justify-center gap-2 text-emerald-600">
                    <Loader2 className="w-5 h-5 animate-spin" />
                    <span className="font-medium text-sm">กำลังอัปโหลด...</span>
                  </div>
                ) : scoreFile ? (
                  <div className="flex items-center justify-center gap-2 text-emerald-600">
                    <FileText className="w-5 h-5" />
                    <span className="text-sm font-medium truncate max-w-[200px]">{scoreFile.name}</span>
                  </div>
                ) : (
                  <>
                    <div className="w-14 h-14 bg-emerald-50 group-hover:bg-emerald-100 rounded-2xl flex items-center justify-center mx-auto mb-3 transition-all group-hover:scale-110">
                      <Upload className="w-6 h-6 text-emerald-400" />
                    </div>
                    <p className="font-semibold text-gray-700 text-sm">ลากวางหรือคลิกอัพโหลด</p>
                    <p className="text-xs text-gray-400 mt-1">.csv, .xlsx — สูงสุด 50 MB</p>
                    {selectedExamCheckboxes.length > 0 && (
                      <p className="text-xs text-emerald-500 mt-2 font-medium">ผูกกับ {selectedExamCheckboxes.length} ชุดข้อสอบ</p>
                    )}
                  </>
                )}
              </div>
              <div className="space-y-3">
                {scoreUploadError && (
                  <div className="text-xs text-red-600 bg-red-50 border border-red-200 rounded-lg px-3 py-2">
                    ⚠️ {scoreUploadError}
                  </div>
                )}
                {scoreUploadSuccess && (
                  <div className="text-xs text-emerald-600 bg-emerald-50 border border-emerald-200 rounded-lg px-3 py-2">
                    {scoreUploadSuccess}
                  </div>
                )}
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">ชื่อชุดคะแนน</label>
                  <input type="text" placeholder="เช่น คะแนนสอบกลางภาค ม.1/1" className="w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-400" />
                </div>
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">เลือกห้องเรียน</label>
                  <select className="w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-400">
                    <option value="">-- เลือกห้องเรียน --</option>
                    <option>{course.grade}/1 ({course.studentCount} คน)</option>
                    <option>{course.grade}/2</option>
                    <option>{course.grade}/3</option>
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

            {/* Right: Status Board */}
            <div className="bg-white border border-gray-200 rounded-2xl p-5 shadow-sm">
              <p className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-4">📊 สถานะคะแนนสอบ</p>
              <div className="space-y-2">
                {scoreDocs.map((item) => (
                  <div key={item.id} onClick={() => openPopup(item, "score")}
                    className="flex items-center justify-between p-3 rounded-xl border border-gray-200 hover:border-emerald-300 hover:bg-emerald-50/30 cursor-pointer transition-all">
                    <div className="flex items-center gap-3 min-w-0">
                      <FileText className="w-4 h-4 text-gray-400 shrink-0" />
                      <div className="min-w-0">
                        <p className="text-sm font-medium text-gray-800 truncate">{item.filename}</p>
                        <p className="text-xs text-gray-400">{item.uploadTime} · {item.fileSize}</p>
                        {item.scoreName && <p className="text-xs text-emerald-500 font-medium">{item.scoreName}</p>}
                      </div>
                    </div>
                    <div className="shrink-0 ml-2">{getStatusBadge(item.status)}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>
          </>
        )}

      </div>

      {/* ════════════════ Popup Modal ════════════════ */}
      {popupItem && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4" onClick={closePopup}>
          <div className="bg-white rounded-2xl shadow-2xl w-full max-w-lg mx-4 max-h-[90vh] overflow-y-auto" onClick={e => e.stopPropagation()}>
            <div className="p-6">
              <div className="flex items-center justify-between mb-5">
                <h2 className="text-base font-bold text-gray-900 flex items-center gap-2">
                  <FileText className="w-5 h-5 text-gray-500" />
                  {popupType === "plan" ? "รายละเอียดแผนการสอน" : popupType === "exam" ? "รายละเอียดข้อสอบ" : "รายละเอียดคะแนนสอบ"}
                </h2>
                <button onClick={closePopup} className="text-gray-400 hover:text-gray-600"><X className="w-5 h-5" /></button>
              </div>

              {/* File info */}
              <div className="bg-gray-50 rounded-xl p-4 mb-4 space-y-2">
                <div className="flex justify-between text-sm"><span className="text-gray-500">ชื่อไฟล์</span><span className="font-medium text-gray-800">{popupItem.filename}</span></div>
                <div className="flex justify-between text-sm"><span className="text-gray-500">อัพโหลดเมื่อ</span><span className="font-medium text-gray-800">{popupItem.uploadTime}</span></div>
                <div className="flex justify-between text-sm"><span className="text-gray-500">ผู้บันทึก</span><span className="font-medium text-gray-800">{popupItem.uploader}</span></div>
                <div className="flex justify-between text-sm"><span className="text-gray-500">ขนาดไฟล์</span><span className="font-medium text-gray-800">{popupItem.fileSize}</span></div>
                <div className="flex justify-between text-sm items-center"><span className="text-gray-500">สถานะ</span>{getStatusBadge(popupItem.status)}</div>
              </div>

              {/* Editable fields */}
              <div className="space-y-3">
                {popupType === "plan" && (
                  <>
                    <div>
                      <label className="block text-xs font-medium text-gray-600 mb-1">ชื่อแผนการสอน</label>
                      <input type="text" defaultValue={popupItem.planName} className="w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-purple-400" />
                    </div>
                    <div>
                      <label className="block text-xs font-medium text-gray-600 mb-1">สัปดาห์ที่</label>
                      <select className="w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-purple-400">
                        {[1,2,3,4,5,6,7,8,9,10].map(w => <option key={w}>สัปดาห์ที่ {w}</option>)}
                      </select>
                    </div>
                    <div>
                      <label className="block text-xs font-medium text-gray-600 mb-1">ห้องเรียน</label>
                      <select className="w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-purple-400">
                        <option>{course.grade}/1</option>
                      </select>
                    </div>
                  </>
                )}
                {popupType === "exam" && (
                  <>
                    <div>
                      <label className="block text-xs font-medium text-gray-600 mb-1">ชื่อชุดข้อสอบ</label>
                      <input type="text" defaultValue={popupItem.filename.replace(".pdf","").replace(".docx","")} className="w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400" />
                    </div>
                    <div>
                      <label className="block text-xs font-medium text-gray-600 mb-1">ประเภทการสอบ</label>
                      <select className="w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400">
                        <option>สอบปลายภาค</option>
                        <option>สอบกลางภาค</option>
                        <option>สอบย่อย</option>
                        <option>แบบฝึกหัด</option>
                        <option>อื่นๆ</option>
                      </select>
                    </div>
                    <div>
                      <label className="block text-xs font-medium text-gray-600 mb-1">แผนการสอนที่ผูกไว้</label>
                      <div className="flex flex-wrap gap-1.5">
                        {(popupItem.linkedPlanIds || []).map(pid => {
                          const plan = lessonPlans.find((p: LessonPlan) => p.id === pid);
                          return plan ? <span key={pid} className="px-2 py-0.5 bg-blue-100 text-blue-700 text-xs rounded-full">{plan.title}</span> : null;
                        })}
                      </div>
                    </div>
                  </>
                )}
                {popupType === "score" && (
                  <>
                    <div>
                      <label className="block text-xs font-medium text-gray-600 mb-1">ชื่อชุดคะแนน</label>
                      <input type="text" defaultValue={popupItem.scoreName} className="w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-400" />
                    </div>
                    <div>
                      <label className="block text-xs font-medium text-gray-600 mb-1">ห้องเรียน</label>
                      <select className="w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-400">
                        <option>{popupItem.className}</option>
                        <option>{course.grade}/2</option>
                      </select>
                    </div>
                    <div>
                      <label className="block text-xs font-medium text-gray-600 mb-1">ข้อสอบที่ผูกไว้</label>
                      <div className="flex flex-wrap gap-1.5">
                        {(popupItem.linkedExamIds || []).map(eid => {
                          const exam = documents.find((e: UploadedFile) => e.id === eid);
                          return exam ? <span key={eid} className="px-2 py-0.5 bg-emerald-100 text-emerald-700 text-xs rounded-full">{exam.filename}</span> : null;
                        })}
                      </div>
                    </div>
                  </>
                )}
              </div>

              {/* Action buttons */}
              <div className="flex gap-3 mt-5">
                <button onClick={closePopup} className="flex-1 bg-gray-100 hover:bg-gray-200 text-gray-700 font-semibold text-sm py-2.5 rounded-xl transition-all">
                  ปิด
                </button>
                <button className={`flex-1 text-white font-semibold text-sm py-2.5 rounded-xl transition-all hover:scale-105 active:scale-95 shadow-md ${
                  popupType === "plan" ? "bg-purple-600 hover:bg-purple-700" :
                  popupType === "exam" ? "bg-blue-600 hover:bg-blue-700" : "bg-emerald-600 hover:bg-emerald-700"
                }`}>
                  ✅ ยืนยันข้อมูล
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* ════════════════ Lesson Plan HITL Popup ════════════════ */}
      {lpPopupId && lpPopupData && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4" onClick={closeLpPopup}>
          <div className="bg-white rounded-2xl shadow-2xl w-full max-w-2xl mx-4 max-h-[90vh] overflow-y-auto" onClick={e => e.stopPropagation()}>
            <div className="p-6">
              <div className="flex items-center justify-between mb-5">
                <h2 className="text-base font-bold text-gray-900 flex items-center gap-2">
                  <FileText className="w-5 h-5 text-gray-500" />
                  {lpPopupData.title}
                </h2>
                <button onClick={closeLpPopup} className="text-gray-400 hover:text-gray-600"><X className="w-5 h-5" /></button>
              </div>

              {/* Status badge */}
              <div className="mb-4">
                <span className={`inline-flex items-center gap-1 px-3 py-1 rounded-full text-xs font-medium border ${
                  lpPopupData.processing_status === "verified"
                    ? "bg-emerald-100 text-emerald-700 border-emerald-200"
                    : lpPopupData.processing_status === "completed" || lpPopupData.processing_status === "extracted"
                    ? "bg-blue-100 text-blue-700 border-blue-200"
                    : "bg-amber-100 text-amber-700 border-amber-200"
                }`}>
                  {lpPopupData.processing_status === "verified" ? "✅ ยืนยันแล้ว"
                    : lpPopupData.processing_status === "completed" || lpPopupData.processing_status === "extracted"
                    ? "🔍 รอยืนยัน"
                    : "⏳ รอสกัดข้อมูล"}
                </span>
              </div>

              {lpLoading ? (
                <div className="flex items-center justify-center py-12">
                  <Loader2 className="w-6 h-6 text-purple-500 animate-spin" />
                  <span className="ml-2 text-sm text-gray-500">กำลังโหลดข้อมูล...</span>
                </div>
              ) : (
                <>
                  {/* Unit Info */}
                  {(lpPopupData.unit_number || lpPopupData.unit_title) && (
                    <div className="mb-5">
                      <h3 className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-2 flex items-center gap-1">📖 ข้อมูลหน่วย</h3>
                      <div className="bg-gray-50 rounded-lg p-3 border border-gray-100 space-y-1">
                        <p className="text-sm text-gray-700">
                          {lpPopupData.unit_number ? `หน่วยที่ ${lpPopupData.unit_number}` : ""}
                          {lpPopupData.unit_title ? ` — ${lpPopupData.unit_title}` : ""}
                          {lpPopupData.lesson_number ? ` / แผนที่ ${lpPopupData.lesson_number}` : ""}
                        </p>
                      </div>
                    </div>
                  )}

                  {/* OBEC Curriculum */}
                  {(lpPopupData.obec_strand_name || (lpPopupData.obec_indicator_ids && lpPopupData.obec_indicator_ids.length > 0)) && (
                    <div className="mb-5">
                      <h3 className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-2 flex items-center gap-1">📌 หลักสูตร OBEC</h3>
                      <div className="bg-gray-50 rounded-lg p-3 border border-gray-100 space-y-1">
                        {lpPopupData.subject_area && (
                          <div className="flex items-center gap-2">
                            <span className="text-xs text-gray-500 w-16 shrink-0">สาระ</span>
                            <span className="text-sm text-gray-800">{SUBJECT_TH[lpPopupData.subject_area] || lpPopupData.subject_area}</span>
                          </div>
                        )}
                        {lpPopupData.obec_strand_name && (
                          <div className="flex items-center gap-2">
                            <span className="text-xs text-gray-500 w-16 shrink-0">สาขา</span>
                            <span className="text-sm text-gray-800">{lpPopupData.obec_strand_name}</span>
                          </div>
                        )}
                        {lpPopupData.obec_standard_codes && lpPopupData.obec_standard_codes.length > 0 && (
                          <div className="flex items-center gap-2">
                            <span className="text-xs text-gray-500 w-16 shrink-0">มาตรฐาน</span>
                            <span className="text-sm text-gray-800">{lpPopupData.obec_standard_codes.join(", ")}</span>
                          </div>
                        )}
                        {lpPopupData.obec_indicator_ids && lpPopupData.obec_indicator_ids.length > 0 && (
                          <div className="flex items-center gap-2">
                            <span className="text-xs text-gray-500 w-16 shrink-0">ตัวชี้วัด</span>
                            <span className="text-sm text-gray-800">{lpPopupData.obec_indicator_ids.length} ข้อ</span>
                          </div>
                        )}
                      </div>
                    </div>
                  )}

                  {/* Learning Objectives */}
                  {lpObjectives.length > 0 && (
                    <div className="mb-5">
                      <h3 className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-2 flex items-center gap-1">🎯 วัตถุประสงค์การเรียนรู้</h3>
                      <div className="space-y-2">
                        {lpObjectives.map((obj: any, idx: number) => (
                          <div key={obj.id || idx} className="bg-gray-50 rounded-lg p-3 border border-gray-100">
                            <p className="text-sm font-medium text-gray-800">{obj.title || obj.description || "ไม่มีชื่อ"}</p>
                            <div className="flex items-center gap-2 mt-1">
                              {obj.bloom_taxonomy_level && (
                                <span className="px-1.5 py-0.5 bg-purple-100 text-purple-700 text-xs rounded">{BLOOM_LEVELS[obj.bloom_taxonomy_level] || obj.bloom_taxonomy_level}</span>
                              )}
                              {obj.difficulty_level && (
                                <span className="px-1.5 py-0.5 bg-gray-100 text-gray-600 text-xs rounded">ระดับ {obj.difficulty_level}</span>
                              )}
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Missing objectives placeholder */}
                  {lpObjectives.length === 0 &&
                    (lpPopupData.processing_status === "completed" || lpPopupData.processing_status === "extracted") && (
                    <div className="mb-4 p-3 bg-amber-50 border border-amber-200 rounded-lg text-xs text-amber-700">
                      ⚠️ ไม่พบวัตถุประสงค์การเรียนรู้ — กด "สกัดข้อมูลใหม่" เพื่อสกัดข้อมูลชุดใหม่
                    </div>
                  )}

                  {/* Assessment Items */}
                  {lpAssessments.length > 0 && (
                    <div className="mb-5">
                      <h3 className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-2 flex items-center gap-1">📝 รายการประเมิน</h3>
                      <div className="space-y-2">
                        {lpAssessments.map((ass: any, idx: number) => (
                          <div key={ass.id || idx} className="bg-gray-50 rounded-lg p-3 border border-gray-100">
                            <p className="text-sm font-medium text-gray-800">{ass.title || ass.question_text || "ไม่มีชื่อ"}</p>
                            <div className="flex items-center gap-2 mt-1">
                              {ass.assessment_type && (
                                <span className="px-1.5 py-0.5 bg-blue-100 text-blue-700 text-xs rounded">{ASSESSMENT_TYPES[ass.assessment_type] || ass.assessment_type}</span>
                              )}
                              {ass.question_type && (
                                <span className="px-1.5 py-0.5 bg-gray-100 text-gray-600 text-xs rounded">{TOOL_TYPES[ass.question_type] || ass.question_type}</span>
                              )}
                              {ass.max_points !== undefined && (
                                <span className="px-1.5 py-0.5 bg-gray-100 text-gray-600 text-xs rounded">{ass.max_points} คะแนน</span>
                              )}
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Teaching Methods */}
                  {lpPopupData.teaching_methods && lpPopupData.teaching_methods.length > 0 && (
                    <div className="mb-5">
                      <h3 className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-2 flex items-center gap-1">📖 วิธีการสอน</h3>
                      <div className="flex flex-wrap gap-1.5">
                        {lpPopupData.teaching_methods.map((m: string, i: number) => (
                          <span key={i} className="px-2 py-0.5 bg-blue-100 text-blue-700 text-xs rounded-full">{m}</span>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Activities / Teaching Materials */}
                  {lpPopupData.teaching_materials && lpPopupData.teaching_materials.length > 0 && (
                    <div className="mb-5">
                      <h3 className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-2 flex items-center gap-1">🎬 กิจกรรมการเรียนรู้</h3>
                      <div className="flex flex-wrap gap-1.5">
                        {lpPopupData.teaching_materials.map((m: string, i: number) => (
                          <span key={i} className="px-2 py-0.5 bg-purple-100 text-purple-700 text-xs rounded-full">{m}</span>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Resources Needed */}
                  {lpPopupData.resources_needed && lpPopupData.resources_needed.length > 0 && (
                    <div className="mb-5">
                      <h3 className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-2 flex items-center gap-1">📚 แหล่งเรียนรู้/สื่อการสอน</h3>
                      <div className="flex flex-wrap gap-1.5">
                        {lpPopupData.resources_needed.map((r: string, i: number) => (
                          <span key={i} className="px-2 py-0.5 bg-emerald-100 text-emerald-700 text-xs rounded-full">{r}</span>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Homework Assignment */}
                  {lpPopupData.homework_assignment && (
                    <div className="mb-5">
                      <h3 className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-2 flex items-center gap-1">📝 การบ้าน</h3>
                      <p className="text-sm text-gray-700 bg-gray-50 rounded-lg p-3 border border-gray-100">{lpPopupData.homework_assignment}</p>
                    </div>
                  )}

                  {/* Duration */}
                  {lpPopupData.duration_minutes && (
                    <div className="mb-5">
                      <h3 className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-2 flex items-center gap-1">⏱️ ระยะเวลาการสอน</h3>
                      <p className="text-sm text-gray-700">{lpPopupData.duration_minutes} นาที</p>
                    </div>
                  )}

                  {/* Missing lesson details placeholder */}
                  {!lpPopupData.teaching_methods?.length && !lpPopupData.teaching_materials?.length &&
                    !lpPopupData.resources_needed?.length &&
                    (lpPopupData.processing_status === "completed" || lpPopupData.processing_status === "extracted") && (
                    <div className="mb-4 p-3 bg-amber-50 border border-amber-200 rounded-lg text-xs text-amber-700">
                      ⚠️ ไม่พบวิธีการสอน กิจกรรม และสื่อการสอน — กด "สกัดข้อมูลใหม่"
                    </div>
                  )}

                  {lpObjectives.length === 0 && lpAssessments.length === 0 && (
                    <div className="space-y-4">
                      {/* Plan metadata fallback */}
                      {lpPopupData.learning_objectives_text && (
                        <div>
                          <h3 className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-1">🎯 วัตถุประสงค์ (ข้อความดิบ)</h3>
                          <p className="text-sm text-gray-700 whitespace-pre-wrap bg-gray-50 rounded-lg p-3 border border-gray-100">{lpPopupData.learning_objectives_text}</p>
                        </div>
                      )}
                      {lpPopupData.teaching_methods && lpPopupData.teaching_methods.length > 0 && (
                        <div>
                          <h3 className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-1">📚 วิธีการสอน</h3>
                          <div className="flex flex-wrap gap-1.5">
                            {lpPopupData.teaching_methods.map((m: string, i: number) => (
                              <span key={i} className="px-2 py-0.5 bg-blue-100 text-blue-700 text-xs rounded-full">{m}</span>
                            ))}
                          </div>
                        </div>
                      )}
                      {lpPopupData.assessment_methods && lpPopupData.assessment_methods.length > 0 && (
                        <div>
                          <h3 className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-1">📝 วิธีการประเมิน</h3>
                          <div className="flex flex-wrap gap-1.5">
                            {lpPopupData.assessment_methods.map((m: string, i: number) => (
                              <span key={i} className="px-2 py-0.5 bg-purple-100 text-purple-700 text-xs rounded-full">{m}</span>
                            ))}
                          </div>
                        </div>
                      )}
                      {(lpPopupData.unit_number || lpPopupData.unit_title) && (
                        <div>
                          <h3 className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-1">📖 ข้อมูลหน่วย</h3>
                          <p className="text-sm text-gray-700">
                            {lpPopupData.unit_number ? `หน่วยที่ ${lpPopupData.unit_number}` : ""}
                            {lpPopupData.unit_title ? ` — ${lpPopupData.unit_title}` : ""}
                            {lpPopupData.lesson_number ? ` / แผนที่ ${lpPopupData.lesson_number}` : ""}
                          </p>
                        </div>
                      )}
                      {lpPopupData.duration_minutes && (
                        <div>
                          <h3 className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-1">⏱️ เวลา</h3>
                          <p className="text-sm text-gray-700">{lpPopupData.duration_minutes} นาที</p>
                        </div>
                      )}
                      {lpPopupData.obec_strand_name && (
                        <div>
                          <h3 className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-1">📌 หลักสูตร OBEC</h3>
                          <p className="text-sm text-gray-700">สาระ: {lpPopupData.obec_strand_name}</p>
                          {lpPopupData.obec_standard_codes && lpPopupData.obec_standard_codes.length > 0 && (
                            <p className="text-sm text-gray-700">มาตรฐาน: {lpPopupData.obec_standard_codes.join(", ")}</p>
                          )}
                          {lpPopupData.obec_indicator_ids && lpPopupData.obec_indicator_ids.length > 0 && (
                            <p className="text-sm text-gray-700">ตัวชี้วัด: {lpPopupData.obec_indicator_ids.length} ข้อ</p>
                          )}
                        </div>
                      )}
                      {!lpPopupData.learning_objectives_text && !lpPopupData.teaching_methods?.length && !lpPopupData.assessment_methods?.length && !lpPopupData.unit_number && !lpPopupData.unit_title && !lpPopupData.duration_minutes && !lpPopupData.obec_strand_name && (
                        <div className="text-center py-8 text-gray-400 text-sm bg-gray-50 rounded-lg border border-gray-100">
                          ⚠️ ไม่พบข้อมูลที่สกัดได้ (LLM ไม่ส่งคืน JSON ที่ถูกต้อง)<br/>
                          <span className="text-xs text-gray-300 mt-1 block">ลองอัพโหลดไฟล์ใหม่หรือเปลี่ยน model LLM</span>
                        </div>
                      )}
                    </div>
                  )}
                </>
              )}

              {/* Action buttons */}
              <div className="flex gap-3 mt-5">
                <button onClick={closeLpPopup} className="flex-1 bg-gray-100 hover:bg-gray-200 text-gray-700 font-semibold text-sm py-2.5 rounded-xl transition-all">
                  ปิด
                </button>
                {(lpPopupData.processing_status === "completed" || lpPopupData.processing_status === "extracted") && (
                  <button
                    onClick={handleVerifyLessonPlan}
                    disabled={lpVerifying}
                    className="flex-1 bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white font-semibold text-sm py-2.5 rounded-xl transition-all hover:scale-105 active:scale-95 shadow-md"
                  >
                    {lpVerifying ? "⏳ กำลังบันทึก..." : "✅ ยืนยันข้อมูล"}
                  </button>
                )}
                {lpPopupData.processing_status !== "pending" &&
                  (lpObjectives.length === 0 || !lpPopupData.teaching_methods?.length) && (
                  <button
                    onClick={handleReExtract}
                    disabled={lpReExtracting}
                    className="flex-1 bg-amber-500 hover:bg-amber-600 disabled:opacity-50 text-white font-semibold text-sm py-2.5 rounded-xl transition-all hover:scale-105 active:scale-95 shadow-md"
                  >
                    {lpReExtracting ? "⏳ กำลังสั่งสกัด..." : "🔄 สกัดข้อมูลใหม่"}
                  </button>
                )}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* ════════════════ Smart Plan Selector Modal (Single-Select) ════════════════ */}
      {showPlanSelectorModal && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4" onClick={() => setShowPlanSelectorModal(false)}>
          <div className="bg-white rounded-2xl shadow-2xl w-full max-w-2xl mx-4 max-h-[80vh] overflow-y-auto" onClick={e => e.stopPropagation()}>
            <div className="p-6">
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-base font-bold text-gray-900">📌 เลือกแผนการสอนหลัก</h2>
                <button onClick={() => setShowPlanSelectorModal(false)} className="text-gray-400 hover:text-gray-600"><X className="w-5 h-5" /></button>
              </div>

              {/* Sort buttons */}
              <div className="flex items-center gap-2 mb-4">
                <button
                  onClick={() => setPlanSortMode("date")}
                  className={`px-3 py-1.5 text-xs font-medium rounded-lg transition-all ${
                    planSortMode === "date" ? "bg-blue-100 text-blue-700 border border-blue-200" : "bg-gray-100 text-gray-500 hover:bg-gray-200"
                  }`}
                >
                  📅 เรียงตามเวลาอัปโหลดล่าสุด
                </button>
                <button
                  onClick={() => setPlanSortMode("name")}
                  className={`px-3 py-1.5 text-xs font-medium rounded-lg transition-all ${
                    planSortMode === "name" ? "bg-blue-100 text-blue-700 border border-blue-200" : "bg-gray-100 text-gray-500 hover:bg-gray-200"
                  }`}
                >
                  🔤 เรียงตามรายชื่อแผน/สัปดาห์
                </button>
              </div>

              {/* Plan card list */}
              <div className="space-y-2 max-h-[50vh] overflow-y-auto">
                {[...lessonPlansRaw]
                  .sort((a: any, b: any) => {
                    if (planSortMode === "date") {
                      return new Date(b.created_at || 0).getTime() - new Date(a.created_at || 0).getTime();
                    }
                    return (a.title || a.unit_title || "").localeCompare(b.title || b.unit_title || "");
                  })
                  .map((lp: any) => {
                    const selected = modalSelectedPlan === lp.id;
                    const title = lp.title || lp.unit_title || "ไม่มีชื่อ";
                    const objectives = lp.description || lp.learning_objectives_text || "";
                    const objLines = objectives.split("\n").filter((s: string) => s.trim()).slice(0, 3);
                    return (
                      <div
                        key={lp.id}
                        onClick={() => setModalSelectedPlan(lp.id)}
                        className={`flex items-start gap-3 p-4 rounded-xl border cursor-pointer transition-all ${
                          selected ? "border-blue-400 bg-blue-50 ring-2 ring-blue-200" : "border-gray-200 hover:border-blue-300 hover:bg-gray-50"
                        }`}
                      >
                        <div className={`w-5 h-5 mt-0.5 rounded-full border-2 flex items-center justify-center shrink-0 transition-all ${
                          selected ? "bg-blue-600 border-blue-600" : "border-gray-400"
                        }`}>
                          {selected && <div className="w-2 h-2 bg-white rounded-full" />}
                        </div>
                        <div className="min-w-0 flex-1">
                          <p className="text-sm font-medium text-gray-800">{title}</p>
                          {objLines.length > 0 && (
                            <div className="mt-1 space-y-0.5">
                              {objLines.map((line: string, i: number) => (
                                <p key={i} className="text-xs text-gray-500 line-clamp-1">{line.trim()}</p>
                              ))}
                            </div>
                          )}
                          {lp.obec_strand_name && (
                            <p className="text-xs text-blue-500 mt-1">📌 {lp.obec_strand_name}</p>
                          )}
                        </div>
                      </div>
                    );
                  })}
                {lessonPlansRaw.length === 0 && (
                  <div className="text-center py-8 text-gray-400 text-sm">ยังไม่มีแผนการสอนในระบบ</div>
                )}
              </div>

              {/* Footer */}
              <div className="flex gap-3 mt-5">
                <button
                  onClick={() => setShowPlanSelectorModal(false)}
                  className="flex-1 bg-gray-100 hover:bg-gray-200 text-gray-700 font-semibold text-sm py-2.5 rounded-xl transition-all"
                >
                  ยกเลิก
                </button>
                <button
                  onClick={() => {
                    if (modalSelectedPlan) {
                      setLinkedPlanId(modalSelectedPlan);
                      applyPlanAutoFill(modalSelectedPlan);
                    }
                    setShowPlanSelectorModal(false);
                  }}
                  disabled={!modalSelectedPlan}
                  className="flex-1 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed text-white font-semibold text-sm py-2.5 rounded-xl transition-all hover:scale-105 active:scale-95 shadow-md"
                >
                  ตกลง
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* ════════════════ Exam Detail Full-width Modal ════════════════ */}
      {examDetailId && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4" onClick={() => { setExamDetailId(null); setExamDetailData(null); }}>
          <div className="bg-white rounded-2xl shadow-2xl w-full max-w-5xl mx-4 max-h-[90vh] overflow-y-auto" onClick={e => e.stopPropagation()}>
            <div className="p-6">
              <div className="flex items-center justify-between mb-5">
                <h2 className="text-base font-bold text-gray-900 flex items-center gap-2">
                  <FileText className="w-5 h-5 text-gray-500" />
                  ตรวจสอบ/แก้ไขข้อสอบ
                </h2>
                <button onClick={() => { setExamDetailId(null); setExamDetailData(null); }} className="text-gray-400 hover:text-gray-600"><X className="w-5 h-5" /></button>
              </div>

              {examDetailData ? (
                <>
                  {/* Editable metadata fields */}
                  <div className="bg-violet-50 border border-violet-200 rounded-xl p-4 mb-5">
                    <h3 className="text-xs font-bold text-violet-700 mb-3">ข้อมูลชุดข้อสอบ (แก้ไขได้)</h3>
                    <div className="grid grid-cols-3 gap-3">
                      <div>
                        <label className="block text-xs text-gray-500 mb-1">สาระ</label>
                        <input
                          type="text"
                          value={editedMetadata.subject_area}
                          onChange={(e) => setEditedMetadata(prev => ({ ...prev, subject_area: e.target.value }))}
                          className="w-full border rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400"
                        />
                      </div>
                      <div>
                        <label className="block text-xs text-gray-500 mb-1">ระดับชั้น</label>
                        <input
                          type="text"
                          value={editedMetadata.grade_label}
                          onChange={(e) => setEditedMetadata(prev => ({ ...prev, grade_label: e.target.value }))}
                          className="w-full border rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400"
                        />
                      </div>
                      <div>
                        <label className="block text-xs text-gray-500 mb-1">จำนวนข้อ</label>
                        <input
                          type="number"
                          value={editedMetadata.total_items || ""}
                          onChange={(e) => setEditedMetadata(prev => ({ ...prev, total_items: parseFloat(e.target.value) || 0 }))}
                          className="w-full border rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400"
                        />
                      </div>
                      <div className="col-span-3">
                        <label className="block text-xs text-gray-500 mb-1">ชื่อข้อสอบ</label>
                        <input
                          type="text"
                          value={editedMetadata.exam_title}
                          onChange={(e) => setEditedMetadata(prev => ({ ...prev, exam_title: e.target.value }))}
                          className="w-full border rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400"
                        />
                      </div>
                      <div>
                        <label className="block text-xs text-gray-500 mb-1">ปีการศึกษา</label>
                        <input
                          type="text"
                          value={editedMetadata.academic_year}
                          onChange={(e) => setEditedMetadata(prev => ({ ...prev, academic_year: e.target.value }))}
                          className="w-full border rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400"
                        />
                      </div>
                      <div>
                        <label className="block text-xs text-gray-500 mb-1">ภาคเรียน</label>
                        <input
                          type="text"
                          value={editedMetadata.semester}
                          onChange={(e) => setEditedMetadata(prev => ({ ...prev, semester: e.target.value }))}
                          className="w-full border rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400"
                        />
                      </div>
                      <div>
                        <label className="block text-xs text-gray-500 mb-1">ประเภทการสอบ</label>
                        <input
                          type="text"
                          defaultValue={examDetailData.examType || ""}
                          className="w-full border rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400"
                        />
                      </div>
                    </div>
                  </div>

                  {/* OBEC Coverage Analysis */}
                  {detailCoverage && (
                    <div className="bg-blue-50 border border-blue-200 rounded-xl p-4 mb-5">
                      <h3 className="text-xs font-bold text-blue-700 mb-3">📊 ความครอบคลุมตัวชี้วัด OBEC</h3>
                      <div className="flex gap-4 mb-3 text-xs">
                        <span className="text-emerald-600 font-semibold">✅ ครอบคลุม: {detailCoverage.covered}</span>
                        <span className="text-amber-600 font-semibold">⚠️ บางส่วน: {detailCoverage.partial}</span>
                        <span className="text-red-600 font-semibold">❌ ไม่พบ: {detailCoverage.missing}</span>
                        <span className="text-gray-500">รวมตัวชี้วัด: {detailCoverage.total}</span>
                      </div>
                      <div className="space-y-1.5 max-h-48 overflow-y-auto">
                        {detailCoverage.indicators.map((ind: any, idx: number) => (
                          <div key={idx} className="flex items-start gap-2 text-xs">
                            <span className={`shrink-0 px-1.5 py-0.5 rounded font-medium ${
                              ind.status === "covered" ? "bg-emerald-100 text-emerald-700" :
                              ind.status === "partial" ? "bg-amber-100 text-amber-700" :
                              "bg-red-100 text-red-700"
                            }`}>
                              {ind.status === "covered" ? "✅" : ind.status === "partial" ? "⚠️" : "❌"}
                            </span>
                            <div className="flex-1">
                              <span className="font-medium text-gray-700">{ind.indicator_number}</span>
                              <span className="text-gray-500"> ({ind.standard_code})</span>
                              <span className="text-gray-600"> — {ind.indicator_description}</span>
                              {ind.matched_question && (
                                <span className="text-blue-600 ml-1">→ {ind.matched_question}</span>
                              )}
                            </div>
                          </div>
                        ))}
                      </div>
                      {detailCoverage.ai_suggestion && (
                        <div className="mt-3 text-xs text-blue-700 bg-blue-100 rounded-lg px-3 py-2">
                          💡 {detailCoverage.ai_suggestion}
                        </div>
                      )}
                    </div>
                  )}

                  {/* Exam questions (if available) */}
                  {editedItems.length > 0 ? (
                    <div className="space-y-4 mb-5">
                      <h3 className="text-xs font-bold text-gray-500 uppercase tracking-wider">📝 รายโจทย์ข้อสอบ (แก้ไขได้)</h3>

                      {/* Pagination Controls — Top */}
                      {totalPages > 1 && (
                        <div className="flex items-center justify-between py-2 px-1 bg-gray-50 rounded-lg">
                          <div className="flex items-center gap-1.5">
                            <span className="text-xs text-gray-500">ข้อต่อหน้า:</span>
                            {[5, 10, 20].map(n => (
                              <button key={n}
                                onClick={() => { setItemsPerPage(n); setCurrentPage(1); }}
                                className={`px-2 py-1 rounded text-xs font-medium transition-all ${itemsPerPage === n ? "bg-blue-600 text-white" : "bg-gray-100 hover:bg-gray-200 text-gray-600"}`}
                              >{n}</button>
                            ))}
                            <span className="text-xs text-gray-400 ml-2">รวม {editedItems.length} ข้อ · หน้า {currentPage}/{totalPages}</span>
                          </div>
                          <div className="flex items-center gap-1">
                            <button disabled={currentPage === 1}
                              onClick={() => setCurrentPage(p => Math.max(1, p - 1))}
                              className="px-2.5 py-1.5 rounded-lg text-xs font-medium bg-gray-100 hover:bg-gray-200 disabled:opacity-40 disabled:cursor-not-allowed transition-all"
                            >◀</button>
                            {Array.from({ length: totalPages }, (_, i) => i + 1).map(p => (
                              <button key={p} onClick={() => setCurrentPage(p)}
                                className={`w-8 h-8 rounded-lg text-xs font-bold transition-all ${currentPage === p ? "bg-blue-600 text-white shadow" : "bg-gray-100 hover:bg-gray-200 text-gray-600"}`}
                              >{p}</button>
                            ))}
                            <button disabled={currentPage === totalPages}
                              onClick={() => setCurrentPage(p => Math.min(totalPages, p + 1))}
                              className="px-2.5 py-1.5 rounded-lg text-xs font-medium bg-gray-100 hover:bg-gray-200 disabled:opacity-40 disabled:cursor-not-allowed transition-all"
                            >▶</button>
                          </div>
                        </div>
                      )}

                      {pagedItems.map((item: any, pageIdx: number) => {
                        const idx = pageStart + pageIdx;
                        return (
                        <div key={idx} className="bg-gray-50 border border-gray-200 rounded-xl p-4">
                          <div className="flex items-center justify-between mb-3">
                            <span className="text-xs font-bold text-gray-600">ข้อ {idx + 1}</span>
                            <div className="flex items-center gap-2">
                              <span className={`px-2 py-0.5 rounded text-xs font-medium ${
                                item.question_type === "multiple_choice" ? "bg-blue-100 text-blue-700" :
                                item.question_type === "short_answer" ? "bg-purple-100 text-purple-700" :
                                item.question_type === "essay" ? "bg-amber-100 text-amber-700" :
                                "bg-gray-100 text-gray-700"
                              }`}>
                                {item.question_type === "multiple_choice" ? "ปรนัย" :
                                 item.question_type === "short_answer" ? "เติมคำ" :
                                 item.question_type === "essay" ? "อัตนัย" :
                                 item.question_type === "true_false" ? "ถูก/ผิด" : "ไม่ระบุ"}
                              </span>
                              <button
                                onClick={() => setPdfPreviewOpen(idx)}
                                className="text-xs text-blue-600 hover:text-blue-800 flex items-center gap-1"
                              >
                                🖼️ ดูภาพต้นฉบับ
                              </button>
                            </div>
                          </div>
                          <div className="grid grid-cols-12 gap-4">
                            {/* Left Column - Content Area (55%) */}
                            <div className="col-span-7 space-y-3">
                              <textarea
                                value={item.question_text || ""}
                                onChange={(e) => updateItem(idx, "question_text", e.target.value)}
                                className="w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400"
                                placeholder="โจทย์คำถาม"
                                rows={3}
                              />
                              {(item.question_type === "multiple_choice" || item.question_type === "true_false") && item.choices && typeof item.choices === "object" && Object.keys(item.choices).length > 0 && (
                                <div className="space-y-1">
                                  {Object.entries(item.choices).map(([key, val]) => (
                                    <div
                                      key={key}
                                      className={`flex items-center gap-2 px-2 py-1 rounded text-xs border ${
                                        item.correct_answer === key
                                          ? "bg-green-50 border-green-200 text-green-700 font-semibold"
                                          : "bg-white border-gray-200 text-gray-600"
                                      }`}
                                    >
                                      <span className="font-bold shrink-0 w-5">{key}.</span>
                                      <input
                                        type="text"
                                        value={val as string}
                                        onChange={(e) => updateItem(idx, "choices", { ...item.choices, [key]: e.target.value })}
                                        className="flex-1 bg-transparent border-none outline-none text-xs"
                                      />
                                      {item.correct_answer === key && (
                                        <span className="text-green-600 shrink-0">✓</span>
                                      )}
                                    </div>
                                  ))}
                                </div>
                              )}
                            </div>
                            {/* Right Column - Analysis Settings (45%) */}
                            <div className="col-span-5 space-y-3">
                              <div>
                                <label className="block text-xs text-gray-500 mb-1">ลักษณะข้อสอบ{item.question_type && <span className="ml-1 px-1 py-0.5 rounded text-[9px] bg-violet-100 text-violet-600 font-medium">🤖 AI</span>}</label>
                                <select
                                  value={item.question_type || "multiple_choice"}
                                  onChange={(e) => {
                                    const newType = e.target.value;
                                    const updates: any = { question_type: newType };
                                    if (newType === "multiple_choice") {
                                      const existingKeys = Object.keys(item.choices || {});
                                      const isCompatible = existingKeys.length > 0 && existingKeys.every(k => /^[A-Za-z]$/.test(k));
                                      if (!isCompatible) updates.choices = { A: "", B: "", C: "", D: "" };
                                    } else if (newType === "true_false") {
                                      updates.choices = { ถูก: "ถูก", ผิด: "ผิด" };
                                    } else {
                                      updates.choices = {};
                                    }
                                    setEditedItems(prev => prev.map((it, i) => i === idx ? { ...it, ...updates } : it));
                                  }}
                                  className="w-full border rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400"
                                >
                                  <option value="multiple_choice">ปรนัย (MCQ)</option>
                                  <option value="short_answer">เติมคำ/ตอบสั้น</option>
                                  <option value="essay">แสดงวิธีทำ/อัตนัย</option>
                                  <option value="true_false">ถูก/ผิด</option>
                                </select>
                              </div>
                              <div>
                                <label className="block text-xs text-gray-500 mb-1">คะแนนเต็ม</label>
                                <input
                                  type="number"
                                  value={item.max_score ?? 1}
                                  onChange={(e) => updateItem(idx, "max_score", parseFloat(e.target.value) || 1)}
                                  className="w-full border rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400"
                                />
                              </div>
                              <div>
                                <label className="block text-xs text-gray-500 mb-1">🧠 ระดับทางปัญญา (Bloom's){item.bloom_level && <span className="ml-1 px-1 py-0.5 rounded text-[9px] bg-violet-100 text-violet-600 font-medium">🤖 AI</span>}</label>
                                <select
                                  value={item.bloom_level || ""}
                                  onChange={(e) => updateItem(idx, "bloom_level", e.target.value)}
                                  className="w-full border rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400"
                                >
                                  <option value="">— เลือก —</option>
                                  <option value="remember">จำ (Remember)</option>
                                  <option value="understand">เข้าใจ (Understand)</option>
                                  <option value="apply">ประยุกต์ (Apply)</option>
                                  <option value="analyze">วิเคราะห์ (Analyze)</option>
                                  <option value="evaluate">ประเมิน (Evaluate)</option>
                                  <option value="create">สร้างสรรค์ (Create)</option>
                                </select>
                              </div>
                              <div>
                                <label className="block text-xs text-gray-500 mb-1">🔬 ทักษะย่อย (Domain Skills){(item.language_skills?.length > 0) && <span className="ml-1 px-1 py-0.5 rounded text-[9px] bg-indigo-100 text-indigo-600 font-medium">🤖 แนะนำ</span>}</label>
                                <div className="flex flex-wrap gap-1">
                                  {detailMicroSkills.map((skill) => {
                                    const selected: string[] = item.language_skills || [];
                                    const isSelected = selected.includes(skill);
                                    return (
                                      <button
                                        key={skill}
                                        onClick={() => {
                                          const current = item.language_skills || [];
                                          updateItem(idx, "language_skills", isSelected
                                            ? current.filter((s: string) => s !== skill)
                                            : [...current, skill]);
                                        }}
                                        className={`px-2 py-1 rounded-full text-[10px] font-medium transition-all ${
                                          isSelected
                                            ? "bg-indigo-500 text-white shadow-sm"
                                            : "bg-gray-100 hover:bg-gray-200 text-gray-600"
                                        }`}
                                      >
                                        {skill}
                                      </button>
                                    );
                                  })}
                                </div>
                              </div>
                              <div>
                                <label className="block text-xs text-gray-500 mb-1">📊 ระดับความยาก{item.difficulty_level && <span className="ml-1 px-1 py-0.5 rounded text-[9px] bg-violet-100 text-violet-600 font-medium">🤖 AI</span>}</label>
                                <div className="flex gap-1.5">
                                  {[
                                    { val: "easy", label: "ง่าย", color: "bg-green-500" },
                                    { val: "medium", label: "ปานกลาง", color: "bg-amber-500" },
                                    { val: "hard", label: "ยาก", color: "bg-red-500" },
                                  ].map((lvl) => (
                                    <button
                                      key={lvl.val}
                                      onClick={() => updateItem(idx, "difficulty_level", lvl.val)}
                                      className={`flex-1 px-2 py-1.5 rounded-lg text-xs font-medium transition-all ${
                                        (item.difficulty_level || "") === lvl.val
                                          ? `${lvl.color} text-white shadow-md`
                                          : "bg-gray-100 hover:bg-gray-200 text-gray-600"
                                      }`}
                                    >
                                      {lvl.label}
                                    </button>
                                  ))}
                                </div>
                              </div>
                              <div>
                                <label className="block text-xs text-gray-500 mb-1">ตัวชี้วัดจากแผน{(item.suggested_indicators?.length > 0) && <span className="ml-1 px-1 py-0.5 rounded text-[9px] bg-violet-100 text-violet-600 font-medium">🤖 AI</span>}</label>
                                <div className="border rounded-lg px-2 py-1.5 text-xs bg-white">
                                  {detailCoverage?.indicators?.length > 0 ? (
                                    <div className="space-y-1">
                                      {detailCoverage.indicators.map((ind: any, ti: number) => (
                                        <label key={ti} className="flex items-center gap-1 text-xs">
                                          <input
                                            type="checkbox"
                                            checked={(item.suggested_indicators || []).includes(ind.indicator_number)}
                                            onChange={(e) => {
                                              const current = item.suggested_indicators || [];
                                              if (e.target.checked) {
                                                updateItem(idx, "suggested_indicators", [...current, ind.indicator_number]);
                                              } else {
                                                updateItem(idx, "suggested_indicators", current.filter((x: string) => x !== ind.indicator_number));
                                              }
                                            }}
                                            className="text-indigo-600"
                                          />
                                          <span className="text-gray-700">{ind.indicator_number}</span>
                                        </label>
                                      ))}
                                    </div>
                                  ) : (
                                    <span className="text-gray-400">ไม่มีตัวชี้วัดจากแผน</span>
                                  )}
                                </div>
                              </div>
                            </div>
                          </div>
                        </div>
                        );
                      })}

                      {/* Pagination Controls — Bottom */}
                      {totalPages > 1 && (
                        <div className="flex items-center justify-between py-2 px-1 bg-gray-50 rounded-lg">
                          <span className="text-xs text-gray-400">รวม {editedItems.length} ข้อ · หน้า {currentPage}/{totalPages}</span>
                          <div className="flex items-center gap-1">
                            <button disabled={currentPage === 1}
                              onClick={() => setCurrentPage(p => Math.max(1, p - 1))}
                              className="px-2.5 py-1.5 rounded-lg text-xs font-medium bg-gray-100 hover:bg-gray-200 disabled:opacity-40 disabled:cursor-not-allowed transition-all"
                            >◀ ย้อนกลับ</button>
                            {Array.from({ length: totalPages }, (_, i) => i + 1).map(p => (
                              <button key={p} onClick={() => setCurrentPage(p)}
                                className={`w-8 h-8 rounded-lg text-xs font-bold transition-all ${currentPage === p ? "bg-blue-600 text-white shadow" : "bg-gray-100 hover:bg-gray-200 text-gray-600"}`}
                              >{p}</button>
                            ))}
                            <button disabled={currentPage === totalPages}
                              onClick={() => setCurrentPage(p => Math.min(totalPages, p + 1))}
                              className="px-2.5 py-1.5 rounded-lg text-xs font-medium bg-gray-100 hover:bg-gray-200 disabled:opacity-40 disabled:cursor-not-allowed transition-all"
                            >ถัดไป ▶</button>
                          </div>
                        </div>
                      )}
                    </div>
                  ) : wave2Loading ? (
                    <div className="text-center py-8 text-violet-600 text-sm bg-violet-50 rounded-xl border border-violet-100 mb-5 flex items-center justify-center gap-2">
                      <span className="inline-block w-4 h-4 border-2 border-violet-500 border-t-transparent rounded-full animate-spin" />
                      กำลังวิเคราะห์รายข้อสอบ (Wave 2)...
                    </div>
                  ) : (
                    <div className="text-center py-8 text-gray-400 text-sm bg-gray-50 rounded-xl border border-gray-100 mb-5">
                      📋 ยังไม่มีข้อมูลรายข้อสอบ — ผูกแผนการสอนเพื่อเริ่มวิเคราะห์ Wave 2
                    </div>
                  )}

                  {/* PDF Preview Popover */}
                  {pdfPreviewOpen !== null && examPreviewUrlRef.current && (
                    <div className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center p-4" onClick={() => setPdfPreviewOpen(null)}>
                      <div className="bg-white rounded-2xl shadow-2xl w-full max-w-2xl mx-4 max-h-[85vh] overflow-hidden" onClick={e => e.stopPropagation()}>
                        <div className="p-4 border-b flex items-center justify-between">
                          <h3 className="text-sm font-bold text-gray-900">🖼️ ภาพต้นฉบับ PDF</h3>
                          <button onClick={() => setPdfPreviewOpen(null)} className="text-gray-400 hover:text-gray-600"><X className="w-5 h-5" /></button>
                        </div>
                        <div className="p-4">
                          <embed src={examPreviewUrlRef.current} type="application/pdf" width="100%" height="600px" className="border rounded-lg" />
                        </div>
                      </div>
                    </div>
                  )}

                  {/* Strict pre-save validation */}
                  {!(examDetailData?.linkedPlanId || linkedPlanId) && (
                    <div className="text-xs text-amber-700 bg-amber-50 border border-amber-200 rounded-lg px-3 py-2 mb-3">
                      ⚠️ ยังไม่ได้ผูกแผนการสอนหลัก — กรุณาเลือกแผนในคอลัมน์ซ้ายก่อนบันทึก
                    </div>
                  )}

                  {/* Action buttons */}
                  <div className="flex gap-3">
                    <button
                      onClick={() => { setExamDetailId(null); setExamDetailData(null); }}
                      className="flex-1 bg-gray-100 hover:bg-gray-200 text-gray-700 font-semibold text-sm py-2.5 rounded-xl transition-all"
                    >
                      ปิด
                    </button>
                    <button
                      onClick={() => {
                        setAnswerKeyExamId(examDetailId);
                        setAnswerKeyMap({});
                        setAnswerKeySaved(false);
                        setExamDetailId(null);
                        setExamDetailData(null);
                        setActiveMode("answer_key");
                      }}
                      className="flex-1 bg-amber-500 hover:bg-amber-600 text-white font-semibold text-sm py-2.5 rounded-xl transition-all hover:scale-105 active:scale-95 shadow-md"
                    >
                      🔑 ไปบันทึกเฉลย
                    </button>
                    <button
                      disabled={!(examDetailData?.linkedPlanId || linkedPlanId)}
                      onClick={async () => {
                        const existing = (() => {
                          try { return JSON.parse(localStorage.getItem(`examScan_${examDetailId}`) || "{}"); }
                          catch { return {}; }
                        })();
                        const updated = {
                          ...existing,
                          ...editedMetadata,
                          exam_items: editedItems,
                          wave2Result: existing.wave2Result
                            ? { ...existing.wave2Result, exam_items: editedItems }
                            : null,
                        };
                        localStorage.setItem(`examScan_${examDetailId}`, JSON.stringify(updated));
                        setExamDetailData(updated);

                        // Update document status to "completed" in backend
                        try {
                          await kruApi.updateDocument(examDetailId, { processing_status: "completed" });
                          const docRes = await kruApi.getDocuments(courseId, 100);
                          const docItems = (docRes as any)?.data?.documents || [];
                          setDocuments(docItems.map((doc: any) => ({
                            id: doc.id,
                            filename: doc.filename || doc.original_filename || "ไม่มีชื่อ",
                            uploadTime: doc.created_at ? new Date(doc.created_at).toLocaleString("th-TH") : "",
                            uploader: "",
                            fileSize: doc.file_size ? `${(doc.file_size / 1024 / 1024).toFixed(1)} MB` : "",
                            status: mapDocStatus(doc.processing_status),
                            linkedPlanIds: [],
                            linkedExamIds: [],
                            examType: "",
                            planName: "",
                            weekNo: "",
                            className: "",
                            scoreName: "",
                          })));
                        } catch (err) {
                          console.error("Failed to update document status:", err);
                        }
                      }}
                      className={`flex-1 font-semibold text-sm py-2.5 rounded-xl transition-all ${
                        (examDetailData?.linkedPlanId || linkedPlanId)
                          ? "bg-blue-600 hover:bg-blue-700 text-white hover:scale-105 active:scale-95 shadow-md"
                          : "bg-gray-300 text-gray-500 cursor-not-allowed"
                      }`}
                    >
                      {(examDetailData?.linkedPlanId || linkedPlanId) ? "💾 บันทึกชุดข้อสอบลงคลังวิชา" : "🔒 กรุณาผูกแผนการสอนหลักก่อนบันทึก"}
                    </button>
                  </div>
                </>
              ) : (
                <div className="text-center py-12 text-gray-400 text-sm">
                  ไม่พบข้อมูลสแกนสำหรับข้อสอบนี้
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* PDPA Key Modal */}
      {showKeyModal && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <Card className="w-full max-w-sm p-6">
            <div className="flex items-center justify-between mb-4">
              <h3 className="font-bold text-gray-900 flex items-center gap-2">
                <Lock className="w-5 h-5 text-red-500" />ปลดล็อกชื่อนักเรียน
              </h3>
              <button onClick={() => setShowKeyModal(false)} className="text-gray-400 hover:text-gray-600"><X className="w-5 h-5" /></button>
            </div>
            <input type="password" value={keyInput} onChange={(e) => setKeyInput(e.target.value)} placeholder="กรอกรหัสลับ..."
              className="w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400 mb-4"
              onKeyDown={(e) => e.key === "Enter" && handleUnlock()} />
            <button onClick={handleUnlock} disabled={!keyInput.trim()}
              className="w-full bg-blue-600 hover:bg-blue-700 disabled:bg-gray-300 text-white font-semibold text-sm py-2.5 rounded-xl transition-all">
              🔓 ปลดล็อก
            </button>
            <div className="mt-3 flex items-center gap-1.5 text-xs text-amber-600 bg-amber-50 rounded-lg p-2">
              <AlertTriangle className="w-3.5 h-3.5 shrink-0" />
              <span>ระบบนี้เป็นไปตามมาตรฐาน PDPA · ข้อมูลถูกเข้ารหัสใน localStorage</span>
            </div>
          </Card>
        </div>
      )}
    </div>
  );
}

function WorkspacePage() {
  const searchParams = useSearchParams();
  const courseId = searchParams.get("course");
  return <WorkspacePageContent courseId={courseId} />;
}

export default function Page() {
  return (
    <Suspense fallback={<div className="p-6 text-center">Loading workspace...</div>}>
      <WorkspacePage />
    </Suspense>
  );
}