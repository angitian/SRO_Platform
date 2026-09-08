"use client";

import { useState, useEffect, Suspense, useMemo, useCallback } from "react";
import { useParams, useRouter } from "next/navigation";
import {
  GraduationCap,
  ArrowLeft,
  Users,
  CheckCircle,
  Shield,
  AlertTriangle,
  Pencil,
  Trash2,
  Plus,
  Save,
  X,
  ChevronDown,
  ChevronUp,
  Loader2,
  FileSpreadsheet,
} from "lucide-react";
import { StudentUpload } from "@/components/students/student-upload";
import {
  saveMapping,
  deleteMapping,
  StudentMapping,
} from "@/lib/lookup-matrix";
import { kruApi } from "@/lib/kru-api";
import { postgresApi } from "@/lib/api";
import { keyring } from "@/lib/keyring";
import { useAuthStore } from "@/lib/store/auth-store";
import { getEffectiveTeacherId } from "@/lib/teacher-utils";
import { resolveStudentName, resolveStudentNumber, numericStudentNoComparator } from "@/lib/decryption-helper";
import { importAesKey, aesGcmEncrypt, aesGcmDecrypt } from "@/lib/encryption";
import { generateMasterToken, generateCompositeToken } from "@/lib/token-generator";
import { SUBJECT_TH } from "@/lib/constants/kru-education";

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

interface DisplayStudent {
  id: string;
  anonymized_id: string;
  realName: string;
  studentNo: string;
  classroom: string;
  grade_level: number;
  encryption_key_version: number;
  decryptError: boolean;
}

const SUBJECT_CODE: Record<string, string> = {
  mathematics: "MATH",
  science: "SCI",
  language_arts: "THAI",
  social_studies: "SOC",
  physical_education: "PE",
  arts: "ART",
  technology: "TEC",
  foreign_language: "ENG",
};

// Unified level integer → Thai grade label (matches students picker page)
const LEVEL_TO_GRADE: Record<number, string> = {
  1: "อ.1", 2: "อ.2", 3: "อ.3",
  4: "ป.1", 5: "ป.2", 6: "ป.3", 7: "ป.4", 8: "ป.5", 9: "ป.6",
  10: "ม.1", 11: "ม.2", 12: "ม.3", 13: "ม.4", 14: "ม.5", 15: "ม.6",
};
const THIS_YEAR_BE = (new Date().getFullYear() + 543).toString();

// ── Helpers ──────────────────────────────────────────────────────────────────
function parseGradeLevel(grade: string): number {
  const match = grade.match(/\d+/);
  return match ? parseInt(match[0], 10) : 0;
}

function parseClassroom(course: Course): string {
  const match = course.name.match(/ม\.\d+\/\d+|ป\.\d+\/\d+/);
  if (match) return match[0];
  return `${course.grade}/1`;
}

// ── Main Component ───────────────────────────────────────────────────────────
function StudentsStandalonePageContent() {
  const router = useRouter();
  const params = useParams();
  const classroomToken = (params.classroom_token as string) || "";
  const academicYear = (params.academic_year as string) || "";

  const [course, setCourse] = useState<Course>({
    id: "", name: "", subject: "", grade: "", year: "", semester: "", studentCount: 0, color: "#3b82f6",
  });
  // P15: surface course-load failures. Without this, a missing/empty
  // academic_contexts response left the header blank ("· · ปี เทอม · นักเรียน 0 คน")
  // with no clue that the lookup itself failed.
  const [courseLoadError, setCourseLoadError] = useState<string | null>(null);

  // P15: classrooms created via /plugins/kru/students live in the `classrooms`
  // table, NOT `academic_contexts`. The previous code only queried
  // academic-contexts, so the header stayed empty for any classroom created
  // through the new flow. Try classrooms first, fall back to academic-contexts
  // for backward compatibility with older records.
  useEffect(() => {
    async function load() {
      setCourseLoadError(null);
      try {
        let items: any[] = [];
        // 1) Try classrooms table first (current creation flow)
        try {
          const res = await kruApi.getClassrooms();
          items = (res as any)?.data?.items || [];
        } catch {
          // ignore — will fallback to academic contexts
        }
        // 2) Fallback to academic_contexts for legacy records
        if (items.length === 0) {
          const acRes = await kruApi.getAcademicContexts();
          items = (acRes as any)?.data?.items || [];
        }
        const found = items.find((c: any) => c.id === classroomToken);
        if (found) {
          setCourse({
            id: found.id,
            name: found.name,
            // classrooms table has no subject_area; academic_contexts does
            subject: found.subject_area || "",
            grade: found.grade_level
              ? LEVEL_TO_GRADE[found.grade_level] || `ม.${found.grade_level - 6}`
              : "ม.1",
            year: found.academic_year || THIS_YEAR_BE,
            semester: found.semester || "1",
            studentCount: found.student_count ?? found.class_size ?? 0,
            color: "#3b82f6",
          });
        } else {
          setCourseLoadError(
            `ไม่พบห้องเรียน (id: ${classroomToken}) ในระบบ — อาจถูกลบ หรือสร้างโดยผู้ใช้อื่น`
          );
        }
      } catch (err: any) {
        console.error("[students-page] Failed to load course header:", err);
        setCourseLoadError(
          err?.response?.data?.detail || err?.message || "โหลดข้อมูลห้องเรียนไม่สำเร็จ"
        );
      }
    }
    load();
  }, [classroomToken]);

  const classroom = useMemo(() => parseClassroom(course), [course]);
  const gradeLevel = useMemo(() => parseGradeLevel(course.grade), [course.grade]);
  const subjectCode = useMemo(() => SUBJECT_CODE[course.subject] || "UNK", [course.subject]);

  // Students from backend (decrypted)
  const [students, setStudents] = useState<DisplayStudent[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Upload state
  const [uploadDone, setUploadDone] = useState(false);
  const [showUpload, setShowUpload] = useState(false);

  // Edit state
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editName, setEditName] = useState("");
  const [saving, setSaving] = useState(false);

  // Add modal state
  const [showAddModal, setShowAddModal] = useState(false);
  const [addForm, setAddForm] = useState({ realName: "", studentId: "", nationalId: "" });
  const [adding, setAdding] = useState(false);

  // Delete state
  const [deletingId, setDeletingId] = useState<string | null>(null);

  // Teacher ID resolution — P15: getEffectiveTeacherId(user) returns User.id
  // when the login response lacks teacher_id (which it does — see
  // auth_service._format_user_output). That breaks keyring lookup because
  // keys are stored under Teacher.id, not User.id. Resolve the authoritative
  // Teacher.id via POST /kru/teacher-profile (same pattern as workspace page).
  const { user } = useAuthStore();
  const fallbackTeacherId = getEffectiveTeacherId(user);
  const [teacherIdState, setTeacherIdState] = useState<string | null>(null);
  const [teacherProfileError, setTeacherProfileError] = useState<string | null>(null);

  useEffect(() => {
    async function loadTeacherProfile() {
      setTeacherProfileError(null);
      try {
        const tRes = await postgresApi.post("/kru/teacher-profile");
        if (tRes.data?.id) {
          setTeacherIdState(tRes.data.id);
        } else {
          setTeacherProfileError(
            "โหลดข้อมูลครูไม่สำเร็จ — โปรไฟล์ครูยังไม่ถูกสร้าง กรุณาเข้าสู่ระบบใหม่หรือสร้างโปรไฟล์ครูก่อน"
          );
        }
      } catch (err: any) {
        console.error("[students-page] Failed to load teacher profile:", err);
        setTeacherProfileError(
          err?.response?.data?.detail || err?.message || "โหลดข้อมูลครูไม่สำเร็จ"
        );
      }
    }
    loadTeacherProfile();
  }, []);

  // Use resolved Teacher.id; fall back to getEffectiveTeacherId only while
  // the profile fetch is in-flight so the UI doesn't flicker to "no key".
  const teacherId = teacherIdState || fallbackTeacherId;

  const hasKey = useMemo(() => {
    if (!teacherId) return false;
    return keyring.hasKeys(teacherId) || keyring.getAllAvailableVersions(teacherId).length > 0;
  }, [teacherId]);

  // Fetch and decrypt students
  const loadStudents = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await kruApi.getStudentsByClassroom(classroomToken);
      const items: Array<{
        id: string;
        anonymized_id: string;
        encrypted_name: string;
        encrypted_student_id: string;
        classroom: string;
        grade_level: number;
        encryption_key_version: number;
        created_at: string;
      }> = (res as any)?.data?.items || (res as any)?.items || [];

      const decrypted: DisplayStudent[] = await Promise.all(
        items.map(async (s) => {
          const resolved = await resolveStudentName(s, teacherId);
          const studentNo = await resolveStudentNumber(s, teacherId);
          return {
            id: s.id,
            anonymized_id: s.anonymized_id,
            realName: resolved.realName,
            studentNo,
            classroom: s.classroom,
            grade_level: s.grade_level,
            encryption_key_version: s.encryption_key_version,
            decryptError: !resolved.isDecrypted,
          };
        })
      );
      // Sort by real student number (1, 2, 3, ..., 10, 11) — matches the
      // order teachers expect from their CSV roster and the template xlsx.
      // Falls back to anonymized_id lexicographic when studentNo is absent.
      decrypted.sort((a, b) => numericStudentNoComparator(a.studentNo, b.studentNo));
      setStudents(decrypted);
    } catch (err: any) {
      setError(err.message || "ไม่สามารถโหลดข้อมูลนักเรียนได้");
    } finally {
      setLoading(false);
    }
  }, [classroomToken, teacherId]);

  useEffect(() => {
    loadStudents();
  }, [loadStudents, uploadDone]);

  // Inline edit handlers
  const handleStartEdit = (student: DisplayStudent) => {
    setEditingId(student.id);
    setEditName(student.realName);
  };

  const handleCancelEdit = () => {
    setEditingId(null);
    setEditName("");
  };

  const handleSaveEdit = async (student: DisplayStudent) => {
    if (!editName.trim()) {
      handleCancelEdit();
      return;
    }
    setSaving(true);
    try {
      if (teacherId) {
        const latestKey = keyring.getLatestKey(teacherId) || keyring.getKeyWithFallback(teacherId, 1);
        if (latestKey?.key) {
          const cryptoKey = await importAesKey(latestKey.key);
          const encrypted_name = await aesGcmEncrypt(editName.trim(), cryptoKey);
          await kruApi.updateStudent(student.id, { encrypted_name });
        }
      }

      setStudents((prev) =>
        prev.map((s) =>
          s.id === student.id
            ? { ...s, realName: editName.trim(), decryptError: false }
            : s
        )
      );

      const mapping: StudentMapping = {
        compositeToken: student.anonymized_id,
        realName: editName.trim(),
        masterToken: student.anonymized_id ? student.anonymized_id.split("-").slice(0, 2).join("-") : "",
        gradeLevel: student.grade_level,
        classroom: student.classroom,
        academicYear,
        subjectCode,
        timestamp: Date.now(),
      };
      await saveMapping(mapping);
    } catch (err: any) {
      setError(err?.message || "บันทึกไม่สำเร็จ");
    } finally {
      setSaving(false);
      setEditingId(null);
    }
  };

  // Delete handler
  const handleDelete = async (student: DisplayStudent) => {
    setDeletingId(student.id);
    try {
      await kruApi.deleteStudent(student.id);
      setStudents((prev) => prev.filter((s) => s.id !== student.id));
      await deleteMapping(student.anonymized_id);
    } catch (err: any) {
      setError(err?.message || "ลบไม่สำเร็จ");
    } finally {
      setDeletingId(null);
    }
  };

  // Add handler
  const handleAdd = async () => {
    if (!hasKey || !teacherId) {
      setError("ต้องสร้าง Teacher Key ก่อนจึงจะเพิ่มนักเรียนได้ — ไปที่หน้าจัดการ Key เพื่อสร้าง/นำเข้ากุญแจ");
      return;
    }
    const latestKey = keyring.getLatestKey(teacherId);
    if (!latestKey) {
      setError("ไม่พบ Teacher Key ในเครื่องนี้ — กรุณาสร้าง/นำเข้ากุญแจที่หน้าจัดการ Key แล้วลองอีกครั้ง");
      return;
    }
    if (!addForm.realName.trim() || !addForm.studentId.trim() || !addForm.nationalId.trim()) {
      setError("กรุณากรอกข้อมูลให้ครบถ้วน");
      return;
    }
    setAdding(true);
    setError(null);
    try {
      const realName = addForm.realName.trim();
      console.log("Encrypting name:", realName);
      
      const masterToken = generateMasterToken(addForm.studentId.trim(), addForm.nationalId.trim());
      const compositeToken = generateCompositeToken(
        masterToken,
        gradeLevel,
        classroom,
        academicYear,
        subjectCode
      );

      const cryptoKey = await importAesKey(latestKey.key);
      const encrypted_name = await aesGcmEncrypt(realName, cryptoKey);
      const encrypted_student_id = await aesGcmEncrypt(addForm.studentId.trim(), cryptoKey);
      
      console.log("Encrypted name:", encrypted_name);
      console.log("Encrypted student_id:", encrypted_student_id);

      await kruApi.bulkCreateStudents({
        items: [
          {
            anonymized_id: compositeToken,
            encrypted_name,
            encrypted_student_id,
            classroom_id: classroomToken,
            encryption_key_version: latestKey.version,
          },
        ],
      });

      const mapping: StudentMapping = {
        compositeToken,
        realName: realName,
        masterToken,
        gradeLevel,
        classroom,
        academicYear,
        subjectCode,
        timestamp: Date.now(),
      };
      await saveMapping(mapping);

      await loadStudents();
      setAddForm({ realName: "", studentId: "", nationalId: "" });
      setShowAddModal(false);
    } catch (err: any) {
      console.error("Add student error:", err);
      setError(err?.message || "เพิ่มนักเรียนไม่สำเร็จ");
    } finally {
      setAdding(false);
    }
  };

  return (
    <div className="min-h-screen bg-background text-foreground transition-colors duration-200">
      <div className="max-w-4xl mx-auto px-5 py-4">
        {/* ── Course Header ── */}
        <div className="bg-gradient-to-r from-indigo-600 via-purple-600 to-pink-600 text-white rounded-xl shadow-md px-4 py-3 mb-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 bg-white/20 backdrop-blur-sm rounded-xl flex items-center justify-center">
              <GraduationCap className="w-5 h-5 text-white" />
            </div>
            <div>
              <h2 className="text-sm font-bold leading-tight">{course.name}</h2>
              <p className="text-xs text-indigo-100 font-medium">
                {SUBJECT_TH[course.subject]} · {course.grade} · ปี{course.year} เทอม
                {course.semester} · นักเรียน {loading ? "…" : students.length} คน
              </p>
            </div>
          </div>
          <button
            onClick={() => router.push(`/plugins/kru/workspace?course=${course.id}`)}
            className="bg-white/20 hover:bg-white/30 text-white text-xs font-semibold px-4 py-2 rounded-xl flex items-center gap-1.5 transition-all hover:scale-105 active:scale-95"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            กลับสู่ห้องทำงาน
          </button>
        </div>

        {/* ── Page Title ── */}
        <div className="flex items-center gap-2 mb-4">
          <Users className="w-5 h-5 text-indigo-600 dark:text-indigo-400" />
          <h1 className="text-lg font-bold text-foreground">จัดการรายชื่อนักเรียน</h1>
          {uploadDone && (
            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800 ml-auto">
              <CheckCircle className="w-3 h-3" /> อัปโหลดแล้ว
            </span>
          )}
        </div>

        {/* ── Error Banner ── */}
        {error && (
          <div className="mb-4 rounded-xl bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 px-4 py-3 flex items-start gap-2">
            <AlertTriangle className="w-4 h-4 text-red-600 dark:text-red-400 mt-0.5 shrink-0" />
            <p className="text-sm text-red-700 dark:text-red-300">{error}</p>
            <button onClick={() => setError(null)} className="ml-auto text-red-400 hover:text-red-600">
              <X className="w-4 h-4" />
            </button>
          </div>
        )}

        {/* ── Course Load Error Banner (P15) ── */}
        {courseLoadError && (
          <div className="mb-4 rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 px-4 py-3 flex items-start gap-2">
            <AlertTriangle className="w-4 h-4 text-amber-600 dark:text-amber-400 mt-0.5 shrink-0" />
            <p className="text-sm text-amber-700 dark:text-amber-300">{courseLoadError}</p>
            <button onClick={() => setCourseLoadError(null)} className="ml-auto text-amber-400 hover:text-amber-600">
              <X className="w-4 h-4" />
            </button>
          </div>
        )}

        {/* ── Teacher Profile Error Banner (P15) ── */}
        {teacherProfileError && (
          <div className="mb-4 rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 px-4 py-3 flex items-start gap-2">
            <AlertTriangle className="w-4 h-4 text-amber-600 dark:text-amber-400 mt-0.5 shrink-0" />
            <p className="text-sm text-amber-700 dark:text-amber-300">
              {teacherProfileError} — การถอดรหัสชื่อนักเรียนอาจไม่สำเร็จ
            </p>
            <button onClick={() => setTeacherProfileError(null)} className="ml-auto text-amber-400 hover:text-amber-600">
              <X className="w-4 h-4" />
            </button>
          </div>
        )}

        {/* ── No Key Banner ── */}
        {!hasKey && (
          <div className="mb-4 rounded-xl border border-amber-200 dark:border-amber-800 bg-amber-50 dark:bg-amber-950/40 px-4 py-3">
            <div className="flex items-center gap-3">
              <Shield className="w-5 h-5 text-amber-600 dark:text-amber-400 shrink-0" />
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-amber-800 dark:text-amber-300">
                  ต้องสร้าง Teacher Key ก่อนจึงจะดูและจัดการรายชื่อนักเรียนได้
                </p>
                <p className="text-xs text-amber-700 dark:text-amber-400 mt-0.5">
                  ข้อมูลชื่อนักเรียนต้องถูกเข้ารหัสก่อนบันทึก
                </p>
              </div>
              <a
                href="/admin/key-management"
                target="_blank"
                rel="noopener noreferrer"
                className="shrink-0 text-xs font-semibold text-amber-700 dark:text-amber-300 hover:underline underline-offset-2"
              >
                ไปสร้าง Key →
              </a>
            </div>
          </div>
        )}

        {/* ── Key Version Info Banner ── */}
        {hasKey && (
          <div className="mb-4 rounded-xl border border-blue-200 dark:border-blue-800 bg-blue-50 dark:bg-blue-950/40 px-4 py-3">
            <div className="flex items-center gap-3">
              <Shield className="w-5 h-5 text-blue-600 dark:text-blue-400 shrink-0" />
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-blue-800 dark:text-blue-300">
                  Key Versions ที่มี:{" "}
                  {keyring
                    .listAvailableKeys()
                    .map((k) => `v${k.version}`)
                    .join(", ") || "ไม่มี"}
                </p>
                <p className="text-xs text-blue-700 dark:text-blue-400 mt-0.5">
                  ระบบจะลองใช้ key version ที่ตรงกันก่อน ถ้าไม่มีจะลอง version อื่นๆ อัตโนมัติ
                </p>
              </div>
            </div>
          </div>
        )}

        {/* ── Actions Bar ── */}
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2">
            <Shield className="w-4 h-4 text-indigo-500" />
            <p className="text-sm font-bold text-foreground">รายชื่อนักเรียนในระบบ</p>
            <span className="text-xs text-muted-foreground">({students.length} คน)</span>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={() => setShowUpload((v) => !v)}
              className="flex items-center gap-1.5 text-xs font-medium text-indigo-600 dark:text-indigo-400 bg-indigo-50 dark:bg-indigo-950/40 hover:bg-indigo-100 border border-indigo-200 dark:border-indigo-800 px-3 py-2 rounded-xl transition-all"
            >
              <FileSpreadsheet className="w-3.5 h-3.5" />
              {showUpload ? "ซ่อนอัปโหลด" : "อัปโหลด CSV"}
              {showUpload ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
            </button>
            {hasKey && (
              <button
                onClick={() => setShowAddModal(true)}
                className="flex items-center gap-1.5 text-xs font-medium text-white bg-indigo-600 hover:bg-indigo-700 px-3.5 py-2 rounded-xl transition-all shadow-sm hover:scale-105 active:scale-95"
              >
                <Plus className="w-3.5 h-3.5" />
                เพิ่มนักเรียน
              </button>
            )}
          </div>
        </div>

        {/* ── Student Table ── */}
        <div className="bg-card border border-border text-card-foreground rounded-xl shadow-sm overflow-hidden mb-4">
          {loading ? (
            <div className="text-sm text-muted-foreground text-center py-12 flex items-center justify-center gap-2">
              <Loader2 className="w-4 h-4 animate-spin" />
              กำลังโหลดข้อมูล...
            </div>
          ) : students.length === 0 ? (
            <div className="text-center py-12">
              <Users className="w-10 h-10 text-muted-foreground/40 mx-auto mb-2" />
              <p className="text-sm text-muted-foreground">ยังไม่มีข้อมูลนักเรียนในระบบ</p>
              <p className="text-xs text-muted-foreground/70 mt-1">
                {hasKey ? "เพิ่มนักเรียนด้วยตนเอง หรืออัปโหลดไฟล์ CSV" : "ต้องสร้าง Teacher Key ก่อน"}
              </p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border text-left text-xs text-muted-foreground uppercase bg-muted/40">
                    <th className="py-2.5 px-3 font-medium w-12">เลขที่</th>
                    <th className="py-2.5 px-3 font-medium">ชื่อจริง</th>
                    <th className="py-2.5 px-3 font-medium">รหัสอนิรนาม</th>
                    <th className="py-2.5 px-3 font-medium w-20 text-center">แก้ไข</th>
                    <th className="py-2.5 px-3 font-medium w-20 text-center">ลบ</th>
                  </tr>
                </thead>
                <tbody>
                  {students.map((s, idx) => (
                    <tr key={s.id} className="border-b border-border hover:bg-accent/50 transition-colors">
                      <td className="py-2.5 px-3 text-muted-foreground text-xs font-mono">
                        {s.studentNo || idx + 1}
                      </td>
                      <td className="py-2.5 px-3">
                        {editingId === s.id ? (
                          <input
                            type="text"
                            value={editName}
                            onChange={(e) => setEditName(e.target.value)}
                            className="w-full text-sm border border-indigo-300 dark:border-indigo-700 bg-background text-foreground rounded-lg px-2 py-1 focus:outline-none focus:ring-2 focus:ring-ring"
                            autoFocus
                            disabled={saving}
                          />
                        ) : s.realName ? (
                          <span className="font-medium text-foreground">{s.realName}</span>
                        ) : (
                          <span className="text-xs text-amber-600 dark:text-amber-400 font-mono" title="กดปุ่มดินสอเพื่อระบุชื่อนักเรียน">{s.anonymized_id || "ระบุชื่อนักเรียน"}</span>
                        )}
                      </td>
                      <td className="py-2.5 px-3 font-mono text-xs text-indigo-600 dark:text-indigo-400">{s.anonymized_id}</td>
                      <td className="py-2.5 px-3 text-center">
                        {editingId === s.id ? (
                          <div className="flex items-center justify-center gap-1">
                            <button
                              onClick={() => handleSaveEdit(s)}
                              disabled={saving}
                              className="p-1 rounded-lg bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300 hover:bg-emerald-200 disabled:opacity-50"
                            >
                              {saving ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Save className="w-3.5 h-3.5" />}
                            </button>
                            <button
                              onClick={handleCancelEdit}
                              disabled={saving}
                              className="p-1 rounded-lg bg-muted text-muted-foreground hover:bg-accent"
                            >
                              <X className="w-3.5 h-3.5" />
                            </button>
                          </div>
                        ) : (
                          <button
                            onClick={() => handleStartEdit(s)}
                            className="p-1.5 rounded-lg text-muted-foreground hover:text-indigo-600 dark:hover:text-indigo-400 hover:bg-accent transition-colors"
                          >
                            <Pencil className="w-3.5 h-3.5" />
                          </button>
                        )}
                      </td>
                      <td className="py-2.5 px-3 text-center">
                        <button
                          onClick={() => handleDelete(s)}
                          disabled={deletingId === s.id}
                          className="p-1.5 rounded-lg text-muted-foreground hover:text-red-600 dark:hover:text-red-400 hover:bg-red-50 dark:hover:bg-red-950/50 transition-colors disabled:opacity-50"
                        >
                          {deletingId === s.id ? (
                            <Loader2 className="w-3.5 h-3.5 animate-spin" />
                          ) : (
                            <Trash2 className="w-3.5 h-3.5" />
                          )}
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* ── Upload Accordion ── */}
        {showUpload && (
          <div className="mb-4">
            <StudentUpload
              classroom={classroom}
              classroomToken={classroomToken}
              academicYear={academicYear}
              gradeLevel={gradeLevel}
              subjectCode={subjectCode}
              onUploadComplete={() => setUploadDone(true)}
              teacherId={teacherId || undefined}
            />
          </div>
        )}

        {/* ── Add Student Modal ── */}
        {showAddModal && (
          <div className="fixed inset-0 bg-black/40 backdrop-blur-sm flex items-center justify-center z-50 p-4">
            <div className="bg-card border border-border text-card-foreground rounded-2xl shadow-xl max-w-md w-full p-5">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-base font-bold text-foreground">เพิ่มนักเรียน</h3>
                <button onClick={() => setShowAddModal(false)} className="text-muted-foreground hover:text-foreground">
                  <X className="w-5 h-5" />
                </button>
              </div>
              <div className="space-y-3">
                <div>
                  <label className="block text-xs font-medium text-muted-foreground mb-1">ชื่อ-นามสกุล</label>
                  <input
                    type="text"
                    value={addForm.realName}
                    onChange={(e) => setAddForm((f) => ({ ...f, realName: e.target.value }))}
                    className="w-full text-sm border border-input bg-background text-foreground rounded-xl px-3 py-2 focus:outline-none focus:ring-2 focus:ring-ring"
                    placeholder="เช่น สมชาย ใจดี"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-muted-foreground mb-1">รหัสนักเรียน</label>
                  <input
                    type="text"
                    value={addForm.studentId}
                    onChange={(e) => setAddForm((f) => ({ ...f, studentId: e.target.value }))}
                    className="w-full text-sm border border-input bg-background text-foreground rounded-xl px-3 py-2 focus:outline-none focus:ring-2 focus:ring-ring"
                    placeholder="เช่น 10001"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-muted-foreground mb-1">เลขบัตรประชาชน</label>
                  <input
                    type="text"
                    value={addForm.nationalId}
                    onChange={(e) => setAddForm((f) => ({ ...f, nationalId: e.target.value }))}
                    className="w-full text-sm border border-input bg-background text-foreground rounded-xl px-3 py-2 focus:outline-none focus:ring-2 focus:ring-ring"
                    placeholder="เช่น 1234567890101"
                  />
                </div>
              </div>
              <div className="flex items-center gap-2 mt-5">
                <button
                  onClick={() => setShowAddModal(false)}
                  className="flex-1 text-xs font-medium text-muted-foreground bg-muted hover:bg-accent hover:text-foreground px-4 py-2.5 rounded-xl transition-all"
                >
                  ยกเลิก
                </button>
                <button
                  onClick={handleAdd}
                  disabled={adding}
                  className="flex-1 text-xs font-medium text-white bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 px-4 py-2.5 rounded-xl transition-all flex items-center justify-center gap-1.5 shadow-sm hover:scale-[1.02] active:scale-[0.98]"
                >
                  {adding ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Plus className="w-3.5 h-3.5" />}
                  {adding ? "กำลังบันทึก..." : "บันทึก"}
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default function Page() {
  return (
    <Suspense fallback={<div className="p-6 text-center">Loading students...</div>}>
      <StudentsStandalonePageContent />
    </Suspense>
  );
}
