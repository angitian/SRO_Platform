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
import { kruApi, type FullScanMetadata } from "@/lib/kru-api";
import { postgresApi } from "@/lib/api";
import { SUBJECT_TH, GRADE_MAP } from "@/lib/constants/kru-education";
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

  const [activeMode, setActiveMode] = useState<"assessment" | "performance" | "upload_lesson">("upload_lesson");
  const [uploading, setUploading] = useState(false);
  const [showKeyModal, setShowKeyModal] = useState(false);
  const [keyInput, setKeyInput] = useState("");
  const [selectedPlanCheckboxes, setSelectedPlanCheckboxes] = useState<string[]>([]);
  const [selectedExamCheckboxes, setSelectedExamCheckboxes] = useState<string[]>([]);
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
          setLessonPlans(lpItems.map((lp: any) => ({
            id: lp.id,
            title: lp.title || lp.unit_title || "ไม่มีชื่อ",
            objectives: lp.description || "",
            status: (lp.processing_status as LessonPlan["status"]) || "pending",
          })));
        }
        // Fetch documents
        const docRes = await kruApi.getDocuments();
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
      const docRes = await kruApi.getDocuments();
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

  const togglePlanCheckbox = (id: string) =>
    setSelectedPlanCheckboxes(prev => prev.includes(id) ? prev.filter(x => x !== id) : [...prev, id]);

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

        {/* ════════════════ TAB 2: อัพโหลดข้อสอบ — 3 columns ════════════════ */}
        {activeMode === "assessment" && (
          <div className="grid grid-cols-[260px_1fr_280px] gap-5">
            {/* Left: Lesson Plans Checkboxes */}
            <div className="bg-white border border-gray-200 rounded-2xl p-5 shadow-sm">
              <p className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-2">📋 เลือกแผนการสอน</p>
              <p className="text-xs text-gray-400 mb-3">เลือกแผนที่ข้อสอบนี้เชื่อมโยง</p>
              <div className="space-y-2">
                {lessonPlans.map((plan) => {
                  const checked = selectedPlanCheckboxes.includes(plan.id);
                  return (
                    <div key={plan.id} onClick={() => togglePlanCheckbox(plan.id)}
                      className={`flex items-start gap-3 p-3 rounded-xl border cursor-pointer transition-all ${checked ? "border-blue-400 bg-blue-50 ring-2 ring-blue-200" : "border-gray-200 hover:border-blue-300 hover:bg-gray-50"}`}>
                      <div className={`w-4 h-4 mt-0.5 rounded border-2 flex items-center justify-center shrink-0 transition-all ${checked ? "bg-blue-600 border-blue-600" : "border-gray-400"}`}>
                        {checked && <CheckCircle className="w-3 h-3 text-white" />}
                      </div>
                      <div className="min-w-0">
                        <p className="text-sm font-medium text-gray-800">{plan.title}</p>
                        <p className="text-xs text-gray-500 mt-0.5 line-clamp-1">{plan.objectives}</p>
                      </div>
                    </div>
                  );
                })}
              </div>
              {selectedPlanCheckboxes.length > 0 && (
                <p className="text-xs font-medium text-blue-600 mt-3">เลือกแล้ว {selectedPlanCheckboxes.length} แผน</p>
              )}
            </div>

            {/* Center: Upload Zone */}
            <div className="bg-white border border-gray-200 rounded-2xl p-5 shadow-sm">
              <p className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-4">📤 อัพโหลดข้อสอบ</p>
              <div onClick={handleUpload} className="border-2 border-dashed border-gray-300 hover:border-blue-400 hover:bg-blue-50/30 rounded-2xl p-8 text-center cursor-pointer transition-all duration-300 group hover:shadow-lg mb-4">
                {uploading ? (
                  <div className="flex items-center justify-center gap-2 text-blue-600">
                    <Loader2 className="w-5 h-5 animate-spin" />
                    <span className="font-medium text-sm">AI กำลังสกัดตัวชี้วัด...</span>
                  </div>
                ) : (
                  <>
                    <div className="w-14 h-14 bg-blue-50 group-hover:bg-blue-100 rounded-2xl flex items-center justify-center mx-auto mb-3 transition-all group-hover:scale-110">
                      <Upload className="w-6 h-6 text-blue-400" />
                    </div>
                    <p className="font-semibold text-gray-700 text-sm">ลากวางหรือคลิกอัพโหลด</p>
                    <p className="text-xs text-gray-400 mt-1">.pdf, .docx — สูงสุด 50 MB</p>
                    {selectedPlanCheckboxes.length > 0 && (
                      <p className="text-xs text-blue-500 mt-2 font-medium">ผูกกับ {selectedPlanCheckboxes.length} แผนการสอน</p>
                    )}
                  </>
                )}
              </div>
              <div className="space-y-3">
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">ชื่อชุดข้อสอบ</label>
                  <input type="text" placeholder="เช่น สอบปลายภาค 2567/1" className="w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400" />
                </div>
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">ประเภทการสอบ</label>
                  <select className="w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400">
                    <option value="">-- เลือกประเภท --</option>
                    <option>สอบปลายภาค</option>
                    <option>สอบกลางภาค</option>
                    <option>สอบย่อย</option>
                    <option>แบบฝึกหัด</option>
                    <option>อื่นๆ</option>
                  </select>
                </div>
                <button onClick={handleUpload} className="w-full bg-blue-600 hover:bg-blue-700 text-white font-semibold text-sm py-2.5 rounded-xl transition-all hover:scale-105 active:scale-95 shadow-md">
                  📤 อัพโหลด
                </button>
              </div>
            </div>

            {/* Right: Status Board */}
            <div className="bg-white border border-gray-200 rounded-2xl p-5 shadow-sm">
              <p className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-4">📊 สถานะข้อสอบ</p>
              <div className="space-y-2">
                {documents.map((item) => (
                  <div key={item.id} onClick={() => openPopup(item, "exam")}
                    className="flex items-center justify-between p-3 rounded-xl border border-gray-200 hover:border-blue-300 hover:bg-blue-50/30 cursor-pointer transition-all">
                    <div className="flex items-center gap-3 min-w-0">
                      <FileText className="w-4 h-4 text-gray-400 shrink-0" />
                      <div className="min-w-0">
                        <p className="text-sm font-medium text-gray-800 truncate">{item.filename}</p>
                        <p className="text-xs text-gray-400">{item.uploadTime} · {item.fileSize}</p>
                        {item.examType && <p className="text-xs text-blue-500 font-medium">{item.examType}</p>}
                      </div>
                    </div>
                    <div className="shrink-0 ml-2">{getStatusBadge(item.status)}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* ════════════════ TAB 3: อัพโหลดคะแนนสอบ — 3 columns ════════════════ */}
        {activeMode === "performance" && (
          <div className="grid grid-cols-[260px_1fr_280px] gap-5">
            {/* Left: Exams Checkboxes */}
            <div className="bg-white border border-gray-200 rounded-2xl p-5 shadow-sm">
              <p className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-2">📝 เลือกข้อสอบ</p>
              <p className="text-xs text-gray-400 mb-3">เลือกข้อสอบที่ไฟล์คะแนนนี้เชื่อมโยง</p>
              <div className="space-y-2">
                {documents.map((exam) => {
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
              <div onClick={handleUpload} className="border-2 border-dashed border-gray-300 hover:border-emerald-400 hover:bg-emerald-50/30 rounded-2xl p-8 text-center cursor-pointer transition-all duration-300 group hover:shadow-lg mb-4">
                {uploading ? (
                  <div className="flex items-center justify-center gap-2 text-emerald-600">
                    <Loader2 className="w-5 h-5 animate-spin" />
                    <span className="font-medium text-sm">กำลังประมวลผลคะแนน...</span>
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
                <button onClick={handleUpload} className="w-full bg-emerald-600 hover:bg-emerald-700 text-white font-semibold text-sm py-2.5 rounded-xl transition-all hover:scale-105 active:scale-95 shadow-md">
                  📤 อัพโหลด
                </button>
              </div>
            </div>

            {/* Right: Status Board */}
            <div className="bg-white border border-gray-200 rounded-2xl p-5 shadow-sm">
              <p className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-4">📊 สถานะคะแนนสอบ</p>
              <div className="space-y-2">
                {documents.map((item) => (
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