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
import { keyStorage } from "@/lib/keyStorage";
import { importAesKey, aesGcmEncrypt, aesGcmDecrypt } from "@/lib/aes-gcm";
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

  useEffect(() => {
    async function load() {
      try {
        const res = await kruApi.getAcademicContexts();
        const items = (res as any)?.data?.items || [];
        const found = items.find((c: any) => c.id === classroomToken);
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

  // Check teacher key
  const storedKey = useMemo(() => {
    if (typeof window === "undefined") return null;
    return keyStorage.getTeacherKey("current");
  }, []);
  const hasKey = !!storedKey;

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

      if (!hasKey || !storedKey) {
        setStudents(
          items.map((s) => ({
            id: s.id,
            anonymized_id: s.anonymized_id,
            realName: "",
            classroom: s.classroom,
            grade_level: s.grade_level,
            encryption_key_version: s.encryption_key_version,
            decryptError: true,
          }))
        );
        setLoading(false);
        return;
      }

      const cryptoKey = await importAesKey(storedKey.key);
      const decrypted: DisplayStudent[] = await Promise.all(
        items.map(async (s) => {
          if (!s.encrypted_name) {
            return {
              id: s.id,
              anonymized_id: s.anonymized_id,
              realName: "",
              classroom: s.classroom,
              grade_level: s.grade_level,
              encryption_key_version: s.encryption_key_version,
              decryptError: false,
            };
          }
          try {
            const realName = await aesGcmDecrypt(s.encrypted_name, cryptoKey);
            return {
              id: s.id,
              anonymized_id: s.anonymized_id,
              realName,
              classroom: s.classroom,
              grade_level: s.grade_level,
              encryption_key_version: s.encryption_key_version,
              decryptError: false,
            };
          } catch {
            return {
              id: s.id,
              anonymized_id: s.anonymized_id,
              realName: "",
              classroom: s.classroom,
              grade_level: s.grade_level,
              encryption_key_version: s.encryption_key_version,
              decryptError: true,
            };
          }
        })
      );
      setStudents(decrypted);
    } catch (err: any) {
      setError(err?.message || "โหลดข้อมูลไม่สำเร็จ");
    } finally {
      setLoading(false);
    }
  }, [classroomToken, hasKey, storedKey]);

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
    if (!hasKey || !storedKey || !editName.trim()) {
      handleCancelEdit();
      return;
    }
    setSaving(true);
    try {
      const cryptoKey = await importAesKey(storedKey.key);
      const encrypted_name = await aesGcmEncrypt(editName.trim(), cryptoKey);

      await kruApi.updateStudent(student.id, { encrypted_name });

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
        masterToken: student.anonymized_id.split("-").slice(0, 2).join("-"),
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
    if (!hasKey || !storedKey) return;
    if (!addForm.realName.trim() || !addForm.studentId.trim() || !addForm.nationalId.trim()) {
      setError("กรุณากรอกข้อมูลให้ครบถ้วน");
      return;
    }
    setAdding(true);
    setError(null);
    try {
      const masterToken = generateMasterToken(addForm.studentId.trim(), addForm.nationalId.trim());
      const compositeToken = generateCompositeToken(
        masterToken,
        gradeLevel,
        classroom,
        academicYear,
        subjectCode
      );

      const cryptoKey = await importAesKey(storedKey.key);
      const encrypted_name = await aesGcmEncrypt(addForm.realName.trim(), cryptoKey);
      const encrypted_student_id = await aesGcmEncrypt(addForm.studentId.trim(), cryptoKey);

      await kruApi.bulkCreateStudents({
        items: [
          {
            anonymized_id: compositeToken,
            encrypted_name,
            encrypted_student_id,
            classroom_id: classroomToken,
            encryption_key_version: storedKey.keyVersion,
          },
        ],
      });

      const mapping: StudentMapping = {
        compositeToken,
        realName: addForm.realName.trim(),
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
      setError(err?.message || "เพิ่มนักเรียนไม่สำเร็จ");
    } finally {
      setAdding(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50">
      <div className="max-w-4xl mx-auto px-5 py-4">
        {/* ── Course Header ── */}
        <div className="bg-gradient-to-r from-indigo-600 via-purple-600 to-pink-600 text-white rounded-xl shadow-md px-4 py-3 mb-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 bg-white/20 backdrop-blur-sm rounded-xl flex items-center justify-center">
              <GraduationCap className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-sm font-bold leading-tight">{course.name}</h2>
              <p className="text-xs text-indigo-100 font-medium">
                {SUBJECT_TH[course.subject]} · {course.grade} · ปี{course.year} เทอม
                {course.semester} · นักเรียน {course.studentCount} คน
              </p>
            </div>
          </div>
          <button
            onClick={() => router.push(`/plugins/kru/workspace?course=${course.id}`)}
            className="bg-white/20 hover:bg-white/30 text-white text-xs font-semibold px-4 py-2 rounded-lg flex items-center gap-1.5 transition-all hover:scale-105 active:scale-95"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            กลับสู่ห้องทำงาน
          </button>
        </div>

        {/* ── Page Title ── */}
        <div className="flex items-center gap-2 mb-4">
          <Users className="w-5 h-5 text-indigo-600" />
          <h1 className="text-lg font-bold text-gray-900">จัดการรายชื่อนักเรียน</h1>
          {uploadDone && (
            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-emerald-100 text-emerald-700 border border-emerald-200 ml-auto">
              <CheckCircle className="w-3 h-3" /> อัปโหลดแล้ว
            </span>
          )}
        </div>

        {/* ── Error Banner ── */}
        {error && (
          <div className="mb-4 rounded-lg bg-red-50 border border-red-200 px-4 py-3 flex items-start gap-2">
            <AlertTriangle className="w-4 h-4 text-red-600 mt-0.5 shrink-0" />
            <p className="text-sm text-red-700">{error}</p>
            <button onClick={() => setError(null)} className="ml-auto text-red-400 hover:text-red-600">
              <X className="w-4 h-4" />
            </button>
          </div>
        )}

        {/* ── No Key Banner ── */}
        {!hasKey && (
          <div className="mb-4 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3">
            <div className="flex items-center gap-3">
              <Shield className="w-5 h-5 text-amber-600 shrink-0" />
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-amber-800">
                  ต้องสร้าง Teacher Key ก่อนจึงจะดูและจัดการรายชื่อนักเรียนได้
                </p>
                <p className="text-xs text-amber-700 mt-0.5">
                  ข้อมูลชื่อนักเรียนต้องถูกเข้ารหัสก่อนบันทึก
                </p>
              </div>
              <a
                href="/admin/key-management"
                target="_blank"
                rel="noopener noreferrer"
                className="shrink-0 text-xs font-semibold text-amber-700 hover:text-amber-900 underline underline-offset-2"
              >
                ไปสร้าง Key →
              </a>
            </div>
          </div>
        )}

        {/* ── Actions Bar ── */}
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2">
            <Shield className="w-4 h-4 text-indigo-500" />
            <p className="text-sm font-bold text-gray-700">รายชื่อนักเรียนในระบบ</p>
            <span className="text-xs text-gray-400">({students.length} คน)</span>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={() => setShowUpload((v) => !v)}
              className="flex items-center gap-1.5 text-xs font-medium text-indigo-600 bg-indigo-50 hover:bg-indigo-100 border border-indigo-200 px-3 py-2 rounded-lg transition-all"
            >
              <FileSpreadsheet className="w-3.5 h-3.5" />
              {showUpload ? "ซ่อนอัปโหลด" : "อัปโหลด CSV"}
              {showUpload ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
            </button>
            {hasKey && (
              <button
                onClick={() => setShowAddModal(true)}
                className="flex items-center gap-1.5 text-xs font-medium text-white bg-indigo-600 hover:bg-indigo-700 px-3 py-2 rounded-lg transition-all"
              >
                <Plus className="w-3.5 h-3.5" />
                เพิ่มนักเรียน
              </button>
            )}
          </div>
        </div>

        {/* ── Student Table ── */}
        <div className="bg-white border border-gray-200 rounded-2xl shadow-sm overflow-hidden mb-4">
          {loading ? (
            <div className="text-sm text-gray-400 text-center py-12 flex items-center justify-center gap-2">
              <Loader2 className="w-4 h-4 animate-spin" />
              กำลังโหลดข้อมูล...
            </div>
          ) : students.length === 0 ? (
            <div className="text-center py-12">
              <Users className="w-10 h-10 text-gray-300 mx-auto mb-2" />
              <p className="text-sm text-gray-500">ยังไม่มีข้อมูลนักเรียนในระบบ</p>
              <p className="text-xs text-gray-400 mt-1">
                {hasKey ? "เพิ่มนักเรียนด้วยตนเอง หรืออัปโหลดไฟล์ CSV" : "ต้องสร้าง Teacher Key ก่อน"}
              </p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-gray-200 text-left text-xs text-gray-500 uppercase bg-gray-50">
                    <th className="py-2.5 px-3 font-medium w-12">ลำดับ</th>
                    <th className="py-2.5 px-3 font-medium">ชื่อจริง</th>
                    <th className="py-2.5 px-3 font-medium">รหัสอนิรนาม</th>
                    <th className="py-2.5 px-3 font-medium w-20 text-center">แก้ไข</th>
                    <th className="py-2.5 px-3 font-medium w-20 text-center">ลบ</th>
                  </tr>
                </thead>
                <tbody>
                  {students.map((s, idx) => (
                    <tr key={s.id} className="border-b border-gray-100 hover:bg-gray-50">
                      <td className="py-2.5 px-3 text-gray-400 text-xs">{idx + 1}</td>
                      <td className="py-2.5 px-3">
                        {editingId === s.id ? (
                          <input
                            type="text"
                            value={editName}
                            onChange={(e) => setEditName(e.target.value)}
                            className="w-full text-sm border border-indigo-300 rounded-md px-2 py-1 focus:outline-none focus:ring-2 focus:ring-indigo-200"
                            autoFocus
                            disabled={saving}
                          />
                        ) : s.decryptError ? (
                          <span className="text-xs text-red-500">ถอดรหัสไม่ได้</span>
                        ) : (
                          <span className="font-medium text-gray-800">{s.realName}</span>
                        )}
                      </td>
                      <td className="py-2.5 px-3 font-mono text-xs text-indigo-600">{s.anonymized_id}</td>
                      <td className="py-2.5 px-3 text-center">
                        {editingId === s.id ? (
                          <div className="flex items-center justify-center gap-1">
                            <button
                              onClick={() => handleSaveEdit(s)}
                              disabled={saving}
                              className="p-1 rounded-md bg-emerald-100 text-emerald-700 hover:bg-emerald-200 disabled:opacity-50"
                            >
                              {saving ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Save className="w-3.5 h-3.5" />}
                            </button>
                            <button
                              onClick={handleCancelEdit}
                              disabled={saving}
                              className="p-1 rounded-md bg-gray-100 text-gray-600 hover:bg-gray-200"
                            >
                              <X className="w-3.5 h-3.5" />
                            </button>
                          </div>
                        ) : (
                          <button
                            onClick={() => handleStartEdit(s)}
                            className="p-1.5 rounded-md text-gray-400 hover:text-indigo-600 hover:bg-indigo-50 transition-colors"
                          >
                            <Pencil className="w-3.5 h-3.5" />
                          </button>
                        )}
                      </td>
                      <td className="py-2.5 px-3 text-center">
                        <button
                          onClick={() => handleDelete(s)}
                          disabled={deletingId === s.id}
                          className="p-1.5 rounded-md text-gray-400 hover:text-red-600 hover:bg-red-50 transition-colors disabled:opacity-50"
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
              academicYear={academicYear}
              gradeLevel={gradeLevel}
              subjectCode={subjectCode}
              onUploadComplete={() => setUploadDone(true)}
            />
          </div>
        )}

        {/* ── Add Student Modal ── */}
        {showAddModal && (
          <div className="fixed inset-0 bg-black/40 backdrop-blur-sm flex items-center justify-center z-50 p-4">
            <div className="bg-white rounded-2xl shadow-xl max-w-md w-full p-5">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-base font-bold text-gray-900">เพิ่มนักเรียน</h3>
                <button onClick={() => setShowAddModal(false)} className="text-gray-400 hover:text-gray-600">
                  <X className="w-5 h-5" />
                </button>
              </div>
              <div className="space-y-3">
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">ชื่อ-นามสกุล</label>
                  <input
                    type="text"
                    value={addForm.realName}
                    onChange={(e) => setAddForm((f) => ({ ...f, realName: e.target.value }))}
                    className="w-full text-sm border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-indigo-200 focus:border-indigo-400"
                    placeholder="เช่น สมชาย ใจดี"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">รหัสนักเรียน</label>
                  <input
                    type="text"
                    value={addForm.studentId}
                    onChange={(e) => setAddForm((f) => ({ ...f, studentId: e.target.value }))}
                    className="w-full text-sm border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-indigo-200 focus:border-indigo-400"
                    placeholder="เช่น 10001"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">เลขบัตรประชาชน</label>
                  <input
                    type="text"
                    value={addForm.nationalId}
                    onChange={(e) => setAddForm((f) => ({ ...f, nationalId: e.target.value }))}
                    className="w-full text-sm border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-indigo-200 focus:border-indigo-400"
                    placeholder="เช่น 1234567890101"
                  />
                </div>
              </div>
              <div className="flex items-center gap-2 mt-5">
                <button
                  onClick={() => setShowAddModal(false)}
                  className="flex-1 text-xs font-medium text-gray-600 bg-gray-100 hover:bg-gray-200 px-4 py-2.5 rounded-lg transition-all"
                >
                  ยกเลิก
                </button>
                <button
                  onClick={handleAdd}
                  disabled={adding}
                  className="flex-1 text-xs font-medium text-white bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 px-4 py-2.5 rounded-lg transition-all flex items-center justify-center gap-1.5"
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
