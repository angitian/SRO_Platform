"use client";

import { useState, useRef, useEffect } from "react";
import { kruApi, type AssessmentScanResponse } from "@/lib/kru-api";
import { normalizeSubjectName } from "@/lib/constants/obec";

// Unified OBEC canonical mapping — replaces 3 duplicate SUBJECT_EN_TO_THAI maps below.
// Legacy codes/short forms are normalized to canonical OBEC Thai names.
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

export function useExamUpload(
  course: any,
  lessonPlansRaw: any[],
  onSuccess: () => void
) {
  const examFileInputRef = useRef<HTMLInputElement>(null);
  const [examFile, setExamFile] = useState<File | null>(null);
  const [examUploading, setExamUploading] = useState(false);
  const [examUploadError, setExamUploadError] = useState<string | null>(null);
  const [examUploadSuccess, setExamUploadSuccess] = useState<string | null>(null);

  // Scanning & Wave 2 state
  const [examScanning, setExamScanning] = useState(false);
  const [examScanResult, setExamScanResult] = useState<AssessmentScanResponse | null>(null);
  const [examScanError, setExamScanError] = useState<string | null>(null);
  const [editedScanFields, setEditedScanFields] = useState<Partial<AssessmentScanResponse>>({});
  const [fieldSources, setFieldSources] = useState<Record<string, "exam" | "plan" | "course" | "manual">>({});

  const [wave2Loading, setWave2Loading] = useState(false);
  const [wave2Result, setWave2Result] = useState<{ exam_items: any[]; obec_coverage: any; saved_to_db?: number; total_items_extracted?: number } | null>(null);
  const [wave2Error, setWave2Error] = useState<string | null>(null);

  const [linkedPlanId, setLinkedPlanId] = useState<string | null>(null);
  const [showPlanSelectorModal, setShowPlanSelectorModal] = useState(false);
  const [planSortMode, setPlanSortMode] = useState<"date" | "name">("date");
  const [modalSelectedPlan, setModalSelectedPlan] = useState<string | null>(null);

  // P9: dataset consent + document_id reuse. wave2 now uploads the doc
  // first (so images/assets are persisted) and returns document_id, which
  // handleExamUpload reuses instead of uploading a duplicate.
  const [datasetConsent, setDatasetConsent] = useState(false);
  const [wave2DocumentId, setWave2DocumentId] = useState<string | null>(null);

  const examPreviewUrlRef = useRef<string | null>(null);

  // Keep examFile URL for PDF preview
  useEffect(() => {
    if (examFile) {
      if (examPreviewUrlRef.current) URL.revokeObjectURL(examPreviewUrlRef.current);
      examPreviewUrlRef.current = URL.createObjectURL(examFile);
    }
    return () => {
      if (examPreviewUrlRef.current) {
        URL.revokeObjectURL(examPreviewUrlRef.current);
      }
    };
  }, [examFile]);

  const handleExamFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0] ?? null;
    setExamFile(file);
    setExamUploadError(null);
    setExamUploadSuccess(null);
    setExamScanResult(null);
    setExamScanError(null);
    setWave2Result(null);
    setWave2Error(null);
    setLinkedPlanId(null);
    setModalSelectedPlan(null);
    if (file) {
      handleExamScan(file);
    }
  };

  const handleExamScan = async (file: File) => {
    setExamScanning(true);
    setExamScanError(null);
    try {
      const res = await kruApi.scanAssessment(file);
      const scanData = res.data;
      setExamScanResult(scanData);
      
      const defaultFields: Partial<AssessmentScanResponse> = {
        subject_area: scanData.subject_area || SUBJECT_EN_TO_THAI[course.subject] || course.subject || "",
        grade_label: scanData.grade_label || course.grade || "",
        academic_year: scanData.academic_year || course.year || "",
        semester: scanData.semester || course.semester || "",
        exam_title: scanData.exam_title || file.name.replace(/\.[^/.]+$/, ""),
        total_items: scanData.total_items || 0,
      };

      setEditedScanFields(defaultFields);

      const sources: Record<string, "exam" | "plan" | "course" | "manual"> = {};
      Object.keys(defaultFields).forEach((k) => {
        const key = k as keyof AssessmentScanResponse;
        if (scanData[key]) sources[k] = "exam";
        else if (key === "subject_area" && SUBJECT_EN_TO_THAI[course.subject]) sources[k] = "course";
        else if (key === "grade_label" && course.grade) sources[k] = "course";
        else if (key === "academic_year" && course.year) sources[k] = "course";
        else if (key === "semester" && course.semester) sources[k] = "course";
        else sources[k] = "manual";
      });
      setFieldSources(sources);

    } catch (err: any) {
      setExamScanError(err?.response?.data?.detail || "สแกนข้อสอบไม่สำเร็จ กรุณากรอกข้อมูลเอง");
      setEditedScanFields({
        subject_area: SUBJECT_EN_TO_THAI[course.subject] || course.subject || "",
        grade_label: course.grade || "",
        academic_year: course.year || "",
        semester: course.semester || "",
        exam_title: file.name.replace(/\.[^/.]+$/, ""),
        total_items: 0,
      });
    } finally {
      setExamScanning(false);
    }
  };

  const handleWave2 = async () => {
    if (!examFile) return;
    setWave2Loading(true);
    setWave2Error(null);
    setWave2Result(null);
    try {
      // P9: upload the document FIRST so the backend can persist the raw
      // file + run the Pillow image handler during wave2 extraction. The
      // returned document_id is reused by handleExamUpload to avoid a
      // duplicate upload.
      let docId: string | undefined;
      try {
        const upFd = new FormData();
        upFd.append("file", examFile);
        upFd.append("project_id", course.projectId);
        if (editedScanFields.exam_title) upFd.append("exam_name", editedScanFields.exam_title);
        if (linkedPlanId) upFd.append("linked_plan_id", linkedPlanId);
        const docRes = await kruApi.uploadDocument(upFd);
        docId = docRes.data?.id || docRes.data?.document?.id;
      } catch (e) {
        // Non-fatal: wave2 can still run without a persisted document,
        // but images won't be optimized/saved. Continue with undefined.
        console.warn("[KRU] pre-wave2 document upload failed (non-fatal):", e);
      }
      setWave2DocumentId(docId || null);

      // P9: send consent if user opted in (non-fatal).
      if (docId && datasetConsent) {
        try { await kruApi.setDocumentConsent(docId, true); }
        catch (e) { console.warn("[KRU] setDocumentConsent failed (non-fatal):", e); }
      }

      const fd = new FormData();
      fd.append("file", examFile);
      if (editedScanFields.subject_area) fd.append("subject", editedScanFields.subject_area);
      if (editedScanFields.grade_label) fd.append("grade", editedScanFields.grade_label);
      const res = await kruApi.scanAssessmentWave2(fd, docId, linkedPlanId || undefined);
      setWave2Result(res.data);
      // Backend may also return document_id in the wave2 response — prefer
      // that if present (it's authoritative).
      if (res.data?.document_id) setWave2DocumentId(res.data.document_id);
    } catch (err: any) {
      setWave2Error(err?.response?.data?.detail || "ระบบคลาวด์วิเคราะห์ข้อสอบล้มเหลว กรุณาลองใหม่อีกครั้ง");
    } finally {
      setWave2Loading(false);
    }
  };

  const handleExamUpload = async (finalItems: any[]) => {
    if (!examFile) {
      setExamUploadError("กรุณาเลือกไฟล์ข้อสอบ");
      return;
    }
    setExamUploading(true);
    setExamUploadError(null);
    setExamUploadSuccess(null);
    try {
      // P9: reuse the document uploaded during wave2 if available (avoids
      // creating a duplicate). Fallback to a fresh upload when wave2 didn't
      // run or didn't persist a document.
      let docId = wave2DocumentId;
      if (!docId) {
        const fd = new FormData();
        fd.append("file", examFile);
        fd.append("project_id", course.projectId);
        if (editedScanFields.exam_title) fd.append("exam_name", editedScanFields.exam_title);
        if (linkedPlanId) fd.append("linked_plan_id", linkedPlanId);
        const docRes = await kruApi.uploadDocument(fd);
        docId = docRes.data?.id || docRes.data?.document?.id;
      }
      if (!docId) throw new Error("Document ID missing");

      // P9: send consent if user opted in (non-fatal).
      if (datasetConsent) {
        try { await kruApi.setDocumentConsent(docId, true); }
        catch (e) { console.warn("[KRU] setDocumentConsent failed (non-fatal):", e); }
      }

      // 2. Save items in bulk
      const subjectTh = editedScanFields.subject_area || course.subject;
      const SUBJECT_THAI_TO_KEY: Record<string, string> = {
        "คณิตศาสตร์": "mathematics", "วิทยาศาสตร์": "science", "ภาษาไทย": "language_arts",
        "สังคมศึกษา ศาสนา และวัฒนธรรม": "social_studies", "ภาษาต่างประเทศ": "foreign_language",
        "สุขศึกษาและพลศึกษา": "physical_education", "ศิลปะ": "arts", "ดนตรี": "music", "เทคโนโลยี": "technology",
      };
      const subjectEn = SUBJECT_THAI_TO_KEY[subjectTh] || subjectTh;

      const payload = finalItems.map((it: any, idx: number) => ({
        title: it.title || `Question ${idx + 1}`,
        question_text: it.question_body || it.question_text || "",
        options: Array.isArray(it.choices)
          ? it.choices
          : it.choices && typeof it.choices === "object"
            ? Object.values(it.choices).map((v) => String(v || ""))
            : [],
        correct_answer: it.correct_answer || "",
        assessment_type: it.assessment_type || "summative",
        max_points: it.max_points ?? 1.0,
        bloom_level: it.bloom_level || "understand",
        difficulty_level: it.difficulty_label || it.difficulty_level || "medium",
        assessed_skills: it.assessed_skills || it.language_skills || [],
        curriculum_standards: it.curriculum_standards || [],
        position_in_lesson: idx + 1,
      }));

      await kruApi.bulkCreateAssessmentItems({
        lesson_plan_id: linkedPlanId || "",
        document_id: docId,
        source_type: "exam",
        items: payload,
      });

      setExamUploadSuccess("บันทึกและสกัดข้อสอบเข้าระบบสำเร็จ!");
      setExamFile(null);
      setExamScanResult(null);
      setWave2Result(null);
      setWave2DocumentId(null);
      setLinkedPlanId(null);
      setDatasetConsent(false);
      if (examFileInputRef.current) examFileInputRef.current.value = "";
      onSuccess();
    } catch (err: any) {
      setExamUploadError(err?.response?.data?.detail || "บันทึกข้อสอบไม่สำเร็จ");
    } finally {
      setExamUploading(false);
    }
  };

  // ── HITL: save edited items + finalize review (P4) ──
  const [editedItemsSaving, setEditedItemsSaving] = useState(false);
  const [editedItemsError, setEditedItemsError] = useState<string | null>(null);
  const [editedItemsSuccess, setEditedItemsSuccess] = useState<string | null>(null);

  const handleSaveEditedItems = async (editedItems: any[]) => {
    if (!examFile) {
      setEditedItemsError("กรุณาเลือกไฟล์ข้อสอบ");
      return;
    }
    setEditedItemsSaving(true);
    setEditedItemsError(null);
    setEditedItemsSuccess(null);
    try {
      // If wave-2 did not auto-save (missing lesson_plan_id), persist via the
      // same upload → bulk flow used by handleExamUpload.
      const alreadySaved = (wave2Result?.saved_to_db ?? 0) > 0;
      if (!alreadySaved) {
        // P9: reuse wave2 document if available; fallback to fresh upload.
        let docId = wave2DocumentId;
        if (!docId) {
          const fd = new FormData();
          fd.append("file", examFile);
          fd.append("project_id", course.projectId);
          if (editedScanFields.exam_title) fd.append("exam_name", editedScanFields.exam_title);
          if (linkedPlanId) fd.append("linked_plan_id", linkedPlanId);
          const docRes = await kruApi.uploadDocument(fd);
          docId = docRes.data?.id || docRes.data?.document?.id;
        }
        if (!docId) throw new Error("Document ID missing");

        const payload = editedItems.map((it: any, idx: number) => ({
          title: it.title || `Question ${idx + 1}`,
          question_text: it.question_body || it.question_text || "",
          options: Array.isArray(it.choices)
            ? it.choices
            : it.choices && typeof it.choices === "object"
              ? Object.values(it.choices).map((v) => String(v || ""))
              : [],
          correct_answer: it.correct_answer || "",
          assessment_type: it.assessment_type || "summative",
          max_points: it.max_points ?? 1.0,
          bloom_level: it.bloom_level || "understand",
          difficulty_level: it.difficulty_label || it.difficulty_level || "medium",
          position_in_lesson: idx + 1,
        }));
        await kruApi.bulkCreateAssessmentItems({
          lesson_plan_id: linkedPlanId || "",
          document_id: docId,
          source_type: "exam",
          items: payload,
        });
      }
      setEditedItemsSuccess("บันทึกการแก้ไขข้อสอบสำเร็จ");
    } catch (err: any) {
      setEditedItemsError(err?.response?.data?.detail || "บันทึกการแก้ไขไม่สำเร็จ");
    } finally {
      setEditedItemsSaving(false);
    }
  };

  const handleFinalizeReview = async () => {
    const items: any[] = wave2Result?.exam_items || [];
    const ids = items
      .map((it: any) => it.id)
      .filter((id: any) => typeof id === "string" && id.length > 0);
    if (ids.length === 0) {
      setEditedItemsError("ยังไม่มี id ของข้อสอบที่บันทึกไว้ — กรุณาบันทึกการแก้ไขก่อน");
      return;
    }
    setEditedItemsSaving(true);
    setEditedItemsError(null);
    try {
      await kruApi.batchFinalizeAssessmentItems(ids);
      setEditedItemsSuccess("ข้อสอบผ่านการตรวจสอบแล้ว (Verified)");
    } catch (err: any) {
      setEditedItemsError(err?.response?.data?.detail || "ยืนยันการตรวจสอบไม่สำเร็จ");
    } finally {
      setEditedItemsSaving(false);
    }
  };

  const handleSelectPlan = (planId: string) => {
    setLinkedPlanId(planId);
    setShowPlanSelectorModal(false);
    
    // Auto-fill metadata from plan
    const plan = lessonPlansRaw.find(p => p.id === planId);
    if (plan) {
      setEditedScanFields(prev => ({
        ...prev,
        subject_area: SUBJECT_EN_TO_THAI[plan.subject_area] || plan.subject_area || prev.subject_area,
        grade_label: plan.grade_label || prev.grade_label,
        academic_year: plan.academic_year ? String(plan.academic_year) : prev.academic_year,
        semester: plan.semester ? String(plan.semester) : prev.semester,
      }));
      setFieldSources(prev => ({
        ...prev,
        subject_area: "plan",
        grade_label: "plan",
        academic_year: "plan",
        semester: "plan",
      }));
    }
  };

  return {
    examFileInputRef,
    examFile,
    setExamFile,
    examUploading,
    examUploadError,
    setExamUploadError,
    examUploadSuccess,
    setExamUploadSuccess,
    examScanning,
    examScanResult,
    setExamScanResult,
    examScanError,
    setExamScanError,
    editedScanFields,
    setEditedScanFields,
    fieldSources,
    setFieldSources,
    wave2Loading,
    wave2Result,
    setWave2Result,
    wave2Error,
    setWave2Error,
    linkedPlanId,
    setLinkedPlanId,
    showPlanSelectorModal,
    setShowPlanSelectorModal,
    planSortMode,
    setPlanSortMode,
    modalSelectedPlan,
    setModalSelectedPlan,
    datasetConsent,
    setDatasetConsent,
    wave2DocumentId,
    examPreviewUrlRef,
    handleExamFileSelect,
    handleExamScan,
    handleWave2,
    handleExamUpload,
    handleSelectPlan,
    editedItemsSaving,
    editedItemsError,
    editedItemsSuccess,
    handleSaveEditedItems,
    handleFinalizeReview,
  };
}
