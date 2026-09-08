"use client";

import { useState, useEffect, useRef, useCallback } from "react";
import { kruApi, type FullScanMetadata, type AssessmentScanResponse } from "@/lib/kru-api";
import { clearApiCache } from "@/lib/api";
import { normalizeSubjectName } from "@/lib/constants/obec";
import { loadCourseByIdWithFallback } from "@/lib/course-source";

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
}

// Unified OBEC canonical mapping — uses normalizeSubjectName() from @/lib/constants/obec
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

export function useWorkspaceData(courseId: string | null) {
  const [course, setCourse] = useState<Course>({
    id: "", name: "", subject: "", grade: "", year: "", semester: "", studentCount: 0, color: "#3b82f6",
  });
  const [lessonPlans, setLessonPlans] = useState<LessonPlan[]>([]);
  const [lessonPlansRaw, setLessonPlansRaw] = useState<any[]>([]);
  const [documents, setDocuments] = useState<UploadedFile[]>([]);
  const [loadingWorkspace, setLoadingWorkspace] = useState(false);
  // P16-audit (C2.2/C3.1): surface course-load failure so the workspace
  // header doesn't render blank without explanation.
  const [courseLoadError, setCourseLoadError] = useState<string | null>(null);
  // P16-audit (C3.1): surface lesson-plan / document load failures instead
  // of swallowing them — users saw "no lesson plans" when the API actually
  // returned an error.
  const [lessonPlansError, setLessonPlansError] = useState<string | null>(null);
  const [documentsError, setDocumentsError] = useState<string | null>(null);

  // V2.x: when the course card is classroom-backed, we resolve (find-or-create)
  // an AcademicContext so lesson-plan fetches/upload work without a schema change.
  const [courseAcademicContextId, setCourseAcademicContextId] = useState<string | null>(null);

  const pollIntervalRef = useRef<NodeJS.Timeout | null>(null);
  const isPollingRef = useRef(false);

  const mapDocStatus = (status?: string): UploadedFile["status"] => {
    const s = (status || "").toLowerCase();
    if (s === "verified") return "verified";
    if (s === "completed") return "completed";
    if (s === "processing" || s === "pending") return "pending_extract";
    if (s === "extracted" || s === "needs_review") return "extracted";
    if (s === "failed") return "failed";
    return "uploaded";
  };

  const fetchActualItemCount = useCallback(async (doc: UploadedFile): Promise<number | null> => {
    try {
      const res = await kruApi.getAssessmentItems(undefined, doc.id);
      return (res as any)?.data?.total ?? 0;
    } catch {
      return null;
    }
  }, []);

  const refreshLessonPlans = useCallback(async () => {
    if (!courseId) return;
    setLessonPlansError(null);
    try {
      // V2.x: prefer the resolved academic context id (find-or-create for
      // classrooms); fall back to courseId for academic_contexts.
      const lpRes = await kruApi.getLessonPlans(courseAcademicContextId || courseId);
      const lpItems = (lpRes as any)?.data?.items || [];
      setLessonPlansRaw(lpItems);
      setLessonPlans(lpItems.map((lp: any) => ({
        id: lp.id,
        title: lp.title || lp.unit_title || "ไม่มีชื่อ",
        objectives: lp.description || "",
        status: (lp.processing_status as LessonPlan["status"]) || "pending",
      })));
    } catch (err: any) {
      // P16-audit (C3.1): surface the error instead of swallowing it.
      setLessonPlansError(
        err?.response?.data?.detail || err?.message || "โหลดแผนการสอนไม่สำเร็จ"
      );
    }
  }, [courseId, courseAcademicContextId]);

  const refreshDocuments = useCallback(async () => {
    if (!course.projectId) return;
    setDocumentsError(null);
    try {
      const docRes = await kruApi.getDocuments(course.projectId, 100);
      const docItems = (docRes as any)?.data?.documents || [];
      const initialDocs = docItems.map((doc: any) => ({
        id: doc.id,
        filename: doc.filename || doc.original_filename || "ไม่มีชื่อ",
        examName: doc.metadata?.exam_name || doc.doc_metadata?.exam_name || "",
        totalItems: doc.metadata?.total_items || doc.doc_metadata?.total_items || 0,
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
        metadata: doc.metadata || doc.doc_metadata || {},
      }));

      setDocuments(initialDocs);

      const countPromises = initialDocs.map(async (doc: UploadedFile) => {
        const actual = await fetchActualItemCount(doc);
        return { id: doc.id, actual };
      });
      const counts = await Promise.all(countPromises);
      setDocuments(prev => prev.map(doc => {
        const found = counts.find(c => c.id === doc.id);
        if (found && found.actual !== null && found.actual !== undefined) {
          return { ...doc, totalItems: found.actual };
        }
        return doc;
      }));
    } catch (err: any) {
      // P16-audit (C3.1): surface the error instead of swallowing it.
      setDocumentsError(
        err?.response?.data?.detail || err?.message || "โหลดเอกสารไม่สำเร็จ"
      );
    }
  }, [course.projectId, fetchActualItemCount]);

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
    if (course.projectId) {
      refreshDocuments();
    }
  }, [course.projectId, refreshDocuments]);

  useEffect(() => {
    const hasPending = lessonPlans.some(
      p => p.status === "pending" || p.status === "processing"
    ) || documents.some(
      d => d.status === "pending_extract"
    );
    if (hasPending) {
      startPolling();
    } else {
      stopPolling();
    }
    return () => stopPolling();
  }, [lessonPlans, documents, startPolling, stopPolling]);

  // Load course details — classrooms first, academic_contexts fallback (audit C2.2)
  useEffect(() => {
    async function load() {
      if (!courseId) return;
      setLoadingWorkspace(true);
      setCourseLoadError(null);
      clearApiCache();
      try {
        const found = await loadCourseByIdWithFallback(courseId);
        if (found) {
          setCourse({
            id: found.id,
            name: found.name,
            subject: found.subject_area,
            grade: found.grade_label || "ป.1",
            year: found.academic_year || "2567",
            semester: found.semester || "1",
            studentCount: found.student_count ?? found.class_size ?? 0,
            projectId: found.project_id || undefined,
            color: "#3b82f6",
          });
          // V2.x: classroom-backed cards need find-or-create resolution to
          // an AcademicContext so lesson-plan fetches/upload work.
          if (found.source === "classrooms") {
            try {
              const res = await kruApi.resolveClassroomAcademicContext(found.id);
              setCourseAcademicContextId((res as any)?.data?.id || found.id);
            } catch (err: any) {
              console.error("[useWorkspaceData] resolve classroom academic context failed:", err);
              setCourseLoadError(
                err?.response?.data?.detail || err?.message || "ไม่สามารถเตรียมบริบทวิชาเรียนสำหรับห้องเรียนนี้ได้"
              );
            }
          } else {
            setCourseAcademicContextId(found.id);
          }
        } else {
          setCourseLoadError(
            `ไม่พบห้องเรียน (id: ${courseId}) — อาจถูกลบ หรือสร้างโดยผู้ใช้อื่น`
          );
        }
      } catch (err: any) {
        console.error("[useWorkspaceData] Failed to load course:", err);
        setCourseLoadError(
          err?.response?.data?.detail || err?.message || "โหลดข้อมูลห้องเรียนไม่สำเร็จ"
        );
      } finally {
        setLoadingWorkspace(false);
      }
    }
    load();
    refreshLessonPlans();
  }, [courseId, refreshLessonPlans]);

  const examDocs = documents.filter(d => !!d.metadata?.is_exam || !!d.doc_metadata?.is_exam);
  const lessonDocs = documents.filter(d => !d.metadata?.is_exam && !d.doc_metadata?.is_exam);

  return {
    course,
    lessonPlans,
    lessonPlansRaw,
    documents,
    lessonDocs,
    examDocs,
    loadingWorkspace,
    courseLoadError,
    lessonPlansError,
    documentsError,
    refreshAll,
    setLessonPlans,
    setDocuments,
  };
}
