"use client";

import { useState, useRef } from "react";
import { kruApi, type FullScanMetadata } from "@/lib/kru-api";
import { type OBECSelection } from "@/components/kru/upload/OBECSelector";
import { type PreviewFields } from "@/components/kru/upload/SmartPreviewPanel";

export function useLessonPlanUpload(
  courseId: string | null,
  course: any,
  onSuccess: () => void
) {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [planName, setPlanName] = useState("");
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [uploadSuccess, setUploadSuccess] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  // Smart Preview state
  const [scanning, setScanning] = useState(false);
  const [scanError, setScanError] = useState<string | null>(null);
  const [scannedMeta, setScannedMeta] = useState<FullScanMetadata | null>(null);
  const [showPreview, setShowPreview] = useState(false);
  const [previewFields, setPreviewFields] = useState<PreviewFields | null>(null);

  const [obecSelection, setObecSelection] = useState<OBECSelection>({
    strandName: "",
    curriculumYear: 2560,
    standardCode: "",
    indicatorIds: [],
  });

  // P9: dataset consent (PDPA opt-in) — sent to backend after we have a
  // document_id, either from scan-metadata (preferred) or from uploadDocument
  // (fallback). Default false; user must explicitly opt in.
  const [datasetConsent, setDatasetConsent] = useState(false);
  // Track the document_id returned by scan-metadata so handleUpload can
  // reuse it instead of creating a duplicate upload.
  const [scannedDocumentId, setScannedDocumentId] = useState<string | null>(null);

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
      // P9: pass projectId so the backend persists the raw document during
      // scan and returns document_id — handleUpload can then reuse it
      // instead of uploading a duplicate.
      const res = await kruApi.scanMetadata(file, course?.projectId);
      const meta: FullScanMetadata = res.data;
      setScannedMeta(meta);
      setShowPreview(true);
      setScannedDocumentId(meta?.document_id || null);

      const autoName = meta?.lesson_title || meta?.unit_title || (meta?.unit_number
        ? `แผนการสอน หน่วยที่ ${meta.unit_number}${meta.lesson_number ? ` แผนที่ ${meta.lesson_number}` : ""}`
        : "");
      if (autoName) setPlanName(autoName);

      if (meta.curriculum_alignment?.strand) {
        setObecSelection({
          strandName: meta.curriculum_alignment.strand,
          curriculumYear: meta.curriculum_alignment.curriculum_year || 2560,
          standardCode: meta.curriculum_alignment.standard_code || "",
          indicatorIds: meta.curriculum_alignment.indicator_ids,
        });
      }
    } catch (err: any) {
      setScanError(err?.response?.data?.detail || "สแกนไฟล์ไม่สำเร็จ กรุณากรอกข้อมูลเอง");
      setShowPreview(true);
      setScannedDocumentId(null);
    } finally {
      setScanning(false);
    }
  };

  const handleUpload = async () => {
    if (!selectedFile) {
      setUploadError("กรุณาเลือกไฟล์แผนการสอน");
      return;
    }
    const finalPlanName = planName || scannedMeta?.lesson_title;
    if (!finalPlanName || !finalPlanName.trim()) {
      setUploadError("กรุณากรอกชื่อแผนการสอน");
      return;
    }

    setUploading(true);
    setUploadError(null);
    setUploadSuccess(null);

    try {
      // P9: reuse the document_id from scan-metadata if present (avoids
      // creating a duplicate upload). Fallback to uploadDocument when scan
      // did not persist one (e.g. scan failed or project_id was missing).
      let documentId = scannedDocumentId;
      if (!documentId) {
        const formData = new FormData();
        formData.append("file", selectedFile);
        formData.append("project_id", course.projectId);
        const uploadRes = await kruApi.uploadDocument(formData);
        documentId = uploadRes.data?.id || uploadRes.data?.document?.id;
      }
      if (!documentId) {
        throw new Error("Upload succeeded but no document ID returned");
      }

      // P9: send dataset consent (opt-in) now that we have a document_id.
      // Non-fatal — if it fails, the document is still usable; consent just
      // stays false and the document won't appear in training-dataset export.
      if (datasetConsent) {
        try {
          await kruApi.setDocumentConsent(documentId, true);
        } catch (e) {
          // best-effort; log but don't fail the upload
          console.warn("[KRU] setDocumentConsent failed (non-fatal):", e);
        }
      }

      // 2. Trigger Extraction
      const academicLevel = (() => {
        const gradeStr = course.grade || "ป.1";
        if (gradeStr.startsWith("อ.")) return "kindergarten";
        if (gradeStr.startsWith("ป.")) return "primary";
        if (gradeStr.startsWith("ม.1") || gradeStr.startsWith("ม.2") || gradeStr.startsWith("ม.3")) return "lower_secondary";
        return "upper_secondary";
      })();

      const SUBJECT_AREA_MAP: Record<string, string> = {
        "คณิตศาสตร์": "mathematics",
        "วิทยาศาสตร์": "science",
        "ภาษาไทย": "language_arts",
        "สังคมศึกษา": "social_studies",
        "ศิลปะ": "arts",
        "ดนตรี": "music",
        "เทคโนโลยี": "technology",
        "ภาษาต่างประเทศ": "foreign_language",
        "ภาษาอังกฤษ": "foreign_language",
        "สุขศึกษา": "physical_education",
        "พลศึกษา": "physical_education",
      };
      const rawSubject = previewFields?.subject || course.subject || "mathematics";
      const subjectArea = SUBJECT_AREA_MAP[rawSubject] || rawSubject;

      await kruApi.extractLessonPlan({
        document_id: documentId,
        academic_context_id: course.id,
        lesson_title: finalPlanName,
        subject_area: subjectArea,
        academic_level: academicLevel,
        duration_minutes: scannedMeta?.duration_minutes || 50,
        obec_strand_name: obecSelection.strandName,
        obec_standard_codes: obecSelection.standardCode ? [obecSelection.standardCode] : [],
        obec_indicator_ids: obecSelection.indicatorIds,
        obec_curriculum_year: obecSelection.curriculumYear,
        unit_title: previewFields?.unitTitle || scannedMeta?.unit_title || "",
        unit_number: previewFields?.unitNumber ? Number(previewFields.unitNumber) : (scannedMeta?.unit_number ?? undefined),
        lesson_number: previewFields?.lessonNumber ? Number(previewFields.lessonNumber) : (scannedMeta?.lesson_number ?? undefined),
        pre_scanned_objectives: scannedMeta?.learning_objectives || undefined,
        pre_scanned_assessments: scannedMeta?.assessments || undefined,
        pre_scanned_teaching_methods: scannedMeta?.teaching_methods || undefined,
        pre_scanned_activities: scannedMeta?.activities || undefined,
        pre_scanned_resources_needed: scannedMeta?.resources_needed || undefined,
        pre_scanned_duration_minutes: scannedMeta?.duration_minutes || undefined,
      });

      setUploadSuccess("อัปโหลดแผนการสอนสำเร็จ เริ่มสกัดข้อมูลอัตโนมัติแล้ว");
      setSelectedFile(null);
      setPlanName("");
      setObecSelection({ strandName: "", curriculumYear: 2560, standardCode: "", indicatorIds: [] });
      setShowPreview(false);
      setScannedMeta(null);
      setScannedDocumentId(null);
      setDatasetConsent(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
      onSuccess();
    } catch (err: any) {
      setUploadError(err?.response?.data?.detail || "เกิดข้อผิดพลาดในการอัปโหลด");
    } finally {
      setUploading(false);
    }
  };

  return {
    selectedFile,
    setSelectedFile,
    planName,
    setPlanName,
    uploading,
    uploadError,
    setUploadError,
    uploadSuccess,
    setUploadSuccess,
    fileInputRef,
    scanning,
    scanError,
    scannedMeta,
    showPreview,
    previewFields,
    setPreviewFields,
    obecSelection,
    setObecSelection,
    datasetConsent,
    setDatasetConsent,
    scannedDocumentId,
    handleFileSelect,
    handleScan,
    handleUpload,
  };
}
