"use client";

import { useState, useEffect, Suspense, useRef } from "react";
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
} from "lucide-react";
import { Card } from "@/components/ui/card";
import { WorkspaceTabs } from "@/components/kru/workspace-tabs";
import { setDecryptionKey } from "@/lib/pdpa-utils";
import { kruApi } from "@/lib/kru-api";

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
  status: "pending" | "completed" | "verified";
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
const SUBJECT_TH: Record<string, string> = {
  mathematics: "คณิตศาสตร์",
  science: "วิทยาศาสตร์",
  language_arts: "ภาษาไทย",
  social_studies: "สังคมศึกษา",
  physical_education: "พลศึกษา",
  arts: "ศิลปะ",
  technology: "เทคโนโลยี",
  foreign_language: "ภาษาต่างประเทศ",
};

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
            grade: found.grade_level ? `ม.${found.grade_level - 6}` : "ม.1",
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

  function mapDocStatus(status?: string): UploadedFile["status"] {
    if (status === "completed" || status === "verified") return "verified";
    if (status === "processing" || status === "pending") return "pending_extract";
    if (status === "extracted" || status === "needs_review") return "extracted";
    return "uploaded";
  }

  // ── OBEC Cascading State ──
  const [obecStrand, setObecStrand] = useState("");
  const [availableStrands, setAvailableStrands] = useState<string[]>([]);
  const [loadingStrands, setLoadingStrands] = useState(false);

  const [obecStandard, setObecStandard] = useState("");
  const [availableStandards, setAvailableStandards] = useState<{code: string; name: string}[]>([]);

  const [selectedIndicators, setSelectedIndicators] = useState<string[]>([]);
  const [availableIndicators, setAvailableIndicators] = useState<{id: string; number: string; desc: string}[]>([]);

  const [curriculumYear, setCurriculumYear] = useState(2560);

  // ── Form state ──
  const [planName, setPlanName] = useState("");
  const [weekNo, setWeekNo] = useState(1);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [uploadSuccess, setUploadSuccess] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  // Load strands whenever course changes
  useEffect(() => {
    let cancelled = false;
    async function loadStrands() {
      setLoadingStrands(true);
      setObecStrand("");
      setObecStandard("");
      setAvailableStandards([]);
      setSelectedIndicators([]);
      setAvailableIndicators([]);
      try {
        const subjectTh = SUBJECT_TH[course.subject] || course.subject;
        const res = await kruApi.getOBECStrands(subjectTh, course.grade, curriculumYear);
        if (!cancelled) setAvailableStrands(res.data?.strands || []);
      } catch {
        if (!cancelled) setAvailableStrands([]);
      } finally {
        if (!cancelled) setLoadingStrands(false);
      }
    }
    loadStrands();
    return () => { cancelled = true; };
  }, [course.subject, course.grade, curriculumYear]);

  // Load indicators (and derive standards) when strand changes
  useEffect(() => {
    let cancelled = false;
    async function loadIndicators() {
      setObecStandard("");
      setAvailableStandards([]);
      setSelectedIndicators([]);
      setAvailableIndicators([]);
      if (!obecStrand) return;
      try {
        const subjectTh = SUBJECT_TH[course.subject] || course.subject;
        const res = await kruApi.getOBECIndicators(subjectTh, course.grade, curriculumYear, undefined, obecStrand);
        const items: any[] = res.data?.items || [];
        if (!cancelled) {
          // Derive distinct standards
          const stdMap = new Map<string, string>();
          const indList: {id: string; number: string; desc: string}[] = [];
          for (const it of items) {
            stdMap.set(it.standard_code, it.strand_name || it.standard_code);
            indList.push({
              id: it.indicator_group_id,
              number: it.indicator_number,
              desc: it.indicator_description,
            });
          }
          setAvailableStandards(Array.from(stdMap.entries()).map(([code, name]) => ({ code, name })));
          setAvailableIndicators(indList);
        }
      } catch {
        if (!cancelled) {
          setAvailableStandards([]);
          setAvailableIndicators([]);
        }
      }
    }
    loadIndicators();
    return () => { cancelled = true; };
  }, [obecStrand, course.subject, course.grade, curriculumYear]);

  // Filter indicators when standard changes
  useEffect(() => {
    setSelectedIndicators([]);
  }, [obecStandard]);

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
    if (!obecStrand) {
      setUploadError("กรุณาเลือกสาระ OBEC");
      return;
    }
    if (selectedIndicators.length === 0) {
      setUploadError("กรุณาเลือกตัวชี้วัด OBEC อย่างน้อย 1 ข้อ");
      return;
    }

    setUploading(true);
    setUploadError(null);
    setUploadSuccess(null);

    try {
      // 1. Create academic context
      const subjectTh = SUBJECT_TH[course.subject] || course.subject;
      const ctxRes = await kruApi.createAcademicContext({
        name: `${subjectTh} ${course.grade} ปี${course.year} เทอม${course.semester}`,
        academic_level: course.grade.startsWith("ม.") ? "lower_secondary" : "primary",
        subject_area: course.subject,
        grade_level: parseInt(course.grade.replace(/[^0-9]/g, "")),
        semester: course.semester,
        academic_year: course.year,
        class_size: course.studentCount,
        curriculum_standards: ["OBEC"],
      });
      const academicContextId = ctxRes.data?.id;
      if (!academicContextId) throw new Error("ไม่ได้รับ academic_context_id");

      // 2. Upload document
      const formData = new FormData();
      formData.append("file", selectedFile);
      formData.append("project_id", "default");
      const docRes = await kruApi.uploadDocument(formData);
      const documentId = docRes.data?.id;
      if (!documentId) throw new Error("ไม่ได้รับ document_id");

      // 3. Trigger KRU extraction with OBEC metadata
      const extractRes = await kruApi.extractLessonPlan({
        document_id: documentId,
        academic_context_id: academicContextId,
        lesson_title: planName,
        subject_area: course.subject,
        academic_level: course.grade.startsWith("ม.") ? "lower_secondary" : "primary",
        duration_minutes: 50,
        obec_strand_name: obecStrand,
        obec_standard_codes: obecStandard ? [obecStandard] : undefined,
        obec_indicator_ids: selectedIndicators,
        obec_curriculum_year: curriculumYear,
      });

      setUploadSuccess(
        `✅ อัพโหลดสำเร็จ — กำลังประมวลผล (run_id: ${extractRes.data?.run_id})`
      );
      setSelectedFile(null);
      if (fileInputRef.current) fileInputRef.current.value = "";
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
              onClick={() => router.push("/plugins/kru")}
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

                {/* OBEC Curriculum Binding */}
                <div className="pt-2 border-t border-gray-100">
                  <p className="text-xs font-semibold text-purple-700 mb-2">📋 ผูกตัวชี้วัดหลักสูตร OBEC</p>
                  <div className="space-y-2">
                    <div>
                      <label className="block text-xs font-medium text-gray-500 mb-1">สาระ</label>
                      <select
                        value={obecStrand}
                        onChange={e => setObecStrand(e.target.value)}
                        disabled={loadingStrands || availableStrands.length === 0}
                        className="w-full border rounded-lg px-3 py-2 text-sm bg-white focus:outline-none focus:ring-2 focus:ring-purple-400 disabled:opacity-50 disabled:cursor-not-allowed"
                      >
                        <option value="">{loadingStrands ? "กำลังโหลด…" : "— เลือกสาระ —"}</option>
                        {availableStrands.map(s => <option key={s} value={s}>{s}</option>)}
                      </select>
                    </div>
                    <div>
                      <label className="block text-xs font-medium text-gray-500 mb-1">มาตรฐาน</label>
                      <select
                        value={obecStandard}
                        onChange={e => setObecStandard(e.target.value)}
                        disabled={!obecStrand || availableStandards.length === 0}
                        className="w-full border rounded-lg px-3 py-2 text-sm bg-white focus:outline-none focus:ring-2 focus:ring-purple-400 disabled:opacity-50 disabled:cursor-not-allowed"
                      >
                        <option value="">— เลือกมาตรฐาน —</option>
                        {availableStandards.map(std => <option key={std.code} value={std.code}>{std.code} — {std.name}</option>)}
                      </select>
                    </div>
                    <div>
                      <label className="block text-xs font-medium text-gray-500 mb-1">ตัวชี้วัด (เลือกได้หลายข้อ)</label>
                      <div className="border rounded-lg p-2 max-h-32 overflow-y-auto space-y-1 bg-gray-50">
                        {availableIndicators
                          .filter(ind => !obecStandard || ind.number.startsWith(obecStandard) || ind.number.includes(obecStandard))
                          .map(ind => {
                            const checked = selectedIndicators.includes(ind.id);
                            return (
                              <label key={ind.id} className="flex items-start gap-2 cursor-pointer hover:bg-white rounded px-1 py-0.5">
                                <input
                                  type="checkbox"
                                  checked={checked}
                                  onChange={() => setSelectedIndicators(prev =>
                                    checked ? prev.filter(id => id !== ind.id) : [...prev, ind.id]
                                  )}
                                  className="mt-0.5 w-3.5 h-3.5 text-purple-600 rounded border-gray-300"
                                />
                                <span className="text-xs text-gray-700 leading-tight">{ind.number}: {ind.desc}</span>
                              </label>
                            );
                          })}
                        {availableIndicators.length === 0 && (
                          <p className="text-xs text-gray-400 px-1">เลือกสาระและมาตรฐานก่อน</p>
                        )}
                      </div>
                      {selectedIndicators.length > 0 && (
                        <p className="text-xs text-purple-600 mt-1">เลือกแล้ว {selectedIndicators.length} ตัวชี้วัด</p>
                      )}
                    </div>
                  </div>
                </div>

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
              <p className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-4">📋 สถานะแผนการสอน</p>
              <div className="space-y-2">
                {documents.map((item) => (
                  <div key={item.id} onClick={() => openPopup(item, "plan")}
                    className="flex items-center justify-between p-3 rounded-xl border border-gray-200 hover:border-purple-300 hover:bg-purple-50/30 cursor-pointer transition-all">
                    <div className="flex items-center gap-3 min-w-0">
                      <FileText className="w-4 h-4 text-gray-400 shrink-0" />
                      <div className="min-w-0">
                        <p className="text-sm font-medium text-gray-800 truncate">{item.filename}</p>
                        <p className="text-xs text-gray-400">{item.uploadTime} · {item.fileSize}</p>
                        {item.planName && <p className="text-xs text-purple-500 font-medium">{item.planName}</p>}
                      </div>
                    </div>
                    <div className="shrink-0 ml-3">{getStatusBadge(item.status)}</div>
                  </div>
                ))}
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