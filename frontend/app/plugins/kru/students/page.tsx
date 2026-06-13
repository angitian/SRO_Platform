"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import {
  Users,
  ArrowLeft,
  GraduationCap,
  ChevronRight,
  Plus,
  X,
  CheckCircle2,
  Loader2,
  AlertTriangle,
  Pencil,
  Trash2,
} from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { kruApi } from "@/lib/kru-api";

// ── Types ──────────────────────────────────────────────────────────────────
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

// ── Helpers ────────────────────────────────────────────────────────────────
const SUBJECT_TH: Record<string, string> = {
  mathematics: "คณิตศาสตร์",
  science: "วิทยาศาสตร์",
  language_arts: "ภาษาไทย",
  social_studies: "สังคมศึกษา",
  physical_education: "พลศึกษา",
  arts: "ศิลปะ",
  music: "ดนตรี",
  technology: "เทคโนโลยี",
  foreign_language: "ภาษาต่างประเทศ",
};

const SUBJECT_ICON: Record<string, string> = {
  mathematics: "📘",
  science: "🔬",
  language_arts: "📕",
  social_studies: "🌍",
  physical_education: "⚽",
  arts: "🎨",
  music: "🎵",
  technology: "💻",
  foreign_language: "🌐",
};

const THIS_YEAR_BE = (new Date().getFullYear() + 543).toString();
const YEAR_OPTIONS = Array.from({ length: 5 }, (_, i) =>
  (parseInt(THIS_YEAR_BE) - i).toString()
);

const GRADE_MAP: Record<string, { academic_level: string; grade_level: number }> = {
  "อ.1": { academic_level: "kindergarten", grade_level: 1 },
  "อ.2": { academic_level: "kindergarten", grade_level: 2 },
  "อ.3": { academic_level: "kindergarten", grade_level: 3 },
  "ป.1": { academic_level: "primary", grade_level: 1 },
  "ป.2": { academic_level: "primary", grade_level: 2 },
  "ป.3": { academic_level: "primary", grade_level: 3 },
  "ป.4": { academic_level: "primary", grade_level: 4 },
  "ป.5": { academic_level: "primary", grade_level: 5 },
  "ป.6": { academic_level: "primary", grade_level: 6 },
  "ม.1": { academic_level: "lower_secondary", grade_level: 7 },
  "ม.2": { academic_level: "lower_secondary", grade_level: 8 },
  "ม.3": { academic_level: "lower_secondary", grade_level: 9 },
  "ม.4": { academic_level: "upper_secondary", grade_level: 10 },
  "ม.5": { academic_level: "upper_secondary", grade_level: 11 },
  "ม.6": { academic_level: "upper_secondary", grade_level: 12 },
};

// ── Main Page ──────────────────────────────────────────────────────────────
export default function StudentClassroomPickerPage() {
  const router = useRouter();
  const [classrooms, setClassrooms] = useState<Course[]>([]);
  const [classroomsLoading, setClassroomsLoading] = useState(true);
  const [classroomsError, setClassroomsError] = useState<string | null>(null);
  const [showNewClassroomModal, setShowNewClassroomModal] = useState(false);
  const [creating, setCreating] = useState(false);
  const [createError, setCreateError] = useState<string | null>(null);
  const [newClassroom, setNewClassroom] = useState({
    name: "",
    subject: "mathematics",
    grade: "ม.1",
    year: THIS_YEAR_BE,
    semester: "1",
    studentCount: 35,
  });

  // Edit / Delete state
  const [showEditModal, setShowEditModal] = useState(false);
  const [editing, setEditing] = useState(false);
  const [editError, setEditError] = useState<string | null>(null);
  const [editForm, setEditForm] = useState({
    id: "",
    name: "",
    subject: "mathematics",
    grade: "ม.1",
    year: THIS_YEAR_BE,
    semester: "1",
    studentCount: 35,
  });

  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState<Course | null>(null);

  // Load classrooms from API
  useEffect(() => {
    async function load() {
      try {
        setClassroomsLoading(true);
        const res = await kruApi.getAcademicContexts();
        const items = (res as any)?.data?.items || [];
        const colors = ["#3b82f6", "#10b981", "#f59e0b", "#8b5cf6", "#ef4444", "#06b6d4"];
        const mapped: Course[] = items.map((item: any, idx: number) => ({
          id: item.id,
          name: item.name,
          subject: item.subject_area,
          grade: item.grade_level ? `ม.${item.grade_level - 6}` : "ม.1",
          year: item.academic_year || THIS_YEAR_BE,
          semester: item.semester || "1",
          studentCount: item.class_size || 0,
          color: colors[idx % colors.length],
        }));
        setClassrooms(mapped);
      } catch (err: any) {
        setClassroomsError(err?.message || "โหลดข้อมูลไม่สำเร็จ");
      } finally {
        setClassroomsLoading(false);
      }
    }
    load();
  }, []);

  const handleSelectCourse = (course: Course) => {
    router.push(`/plugins/kru/workspace/${course.id}/${course.year}/students`);
  };

  const handleCreateClassroom = async () => {
    setCreateError(null);
    if (!newClassroom.name.trim()) {
      setCreateError("กรุณาระบุชื่อวิชาเรียน");
      return;
    }
    setCreating(true);
    try {
      const gradeInfo = GRADE_MAP[newClassroom.grade] ?? { academic_level: "lower_secondary", grade_level: 7 };
      await kruApi.createAcademicContext({
        name: newClassroom.name,
        academic_level: gradeInfo.academic_level,
        subject_area: newClassroom.subject,
        grade_level: gradeInfo.grade_level,
        semester: newClassroom.semester,
        academic_year: newClassroom.year,
        class_size: newClassroom.studentCount,
      });
      // Refetch after create
      const res = await kruApi.getAcademicContexts();
      const items = (res as any)?.data?.items || [];
      const colors = ["#3b82f6", "#10b981", "#f59e0b", "#8b5cf6", "#ef4444", "#06b6d4"];
      const mapped: Course[] = items.map((item: any, idx: number) => ({
        id: item.id,
        name: item.name,
        subject: item.subject_area,
        grade: item.grade_level ? `ม.${item.grade_level - 6}` : "ม.1",
        year: item.academic_year || THIS_YEAR_BE,
        semester: item.semester || "1",
        studentCount: item.class_size || 0,
        color: colors[idx % colors.length],
      }));
      setClassrooms(mapped);
      setShowNewClassroomModal(false);
      setNewClassroom({
        name: "",
        subject: "mathematics",
        grade: "ม.1",
        year: THIS_YEAR_BE,
        semester: "1",
        studentCount: 35,
      });
    } catch (err: any) {
      setCreateError(err?.message || "สร้างห้องเรียนไม่สำเร็จ");
    } finally {
      setCreating(false);
    }
  };

  const handleOpenEdit = (course: Course) => {
    setEditForm({
      id: course.id,
      name: course.name,
      subject: course.subject,
      grade: course.grade,
      year: course.year,
      semester: course.semester,
      studentCount: course.studentCount,
    });
    setEditError(null);
    setShowEditModal(true);
  };

  const handleUpdateClassroom = async () => {
    setEditError(null);
    if (!editForm.name.trim()) {
      setEditError("กรุณาระบุชื่อวิชาเรียน");
      return;
    }
    setEditing(true);
    try {
      const gradeInfo = GRADE_MAP[editForm.grade] ?? { academic_level: "lower_secondary", grade_level: 7 };
      await kruApi.updateAcademicContext(editForm.id, {
        name: editForm.name,
        academic_level: gradeInfo.academic_level,
        subject_area: editForm.subject,
        grade_level: gradeInfo.grade_level,
        semester: editForm.semester,
        academic_year: editForm.year,
        class_size: editForm.studentCount,
      });
      // Refetch
      const res = await kruApi.getAcademicContexts();
      const items = (res as any)?.data?.items || [];
      const colors = ["#3b82f6", "#10b981", "#f59e0b", "#8b5cf6", "#ef4444", "#06b6d4"];
      const mapped: Course[] = items.map((item: any, idx: number) => ({
        id: item.id,
        name: item.name,
        subject: item.subject_area,
        grade: item.grade_level ? `ม.${item.grade_level - 6}` : "ม.1",
        year: item.academic_year || THIS_YEAR_BE,
        semester: item.semester || "1",
        studentCount: item.class_size || 0,
        color: colors[idx % colors.length],
      }));
      setClassrooms(mapped);
      setShowEditModal(false);
    } catch (err: any) {
      setEditError(err?.message || "แก้ไขไม่สำเร็จ");
    } finally {
      setEditing(false);
    }
  };

  const handleOpenDelete = (course: Course) => {
    setDeleteTarget(course);
    setShowDeleteConfirm(true);
  };

  const handleDeleteClassroom = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      await kruApi.deleteAcademicContext(deleteTarget.id);
      setClassrooms((prev) => prev.filter((c) => c.id !== deleteTarget.id));
      setShowDeleteConfirm(false);
      setDeleteTarget(null);
    } catch (err: any) {
      alert(err?.message || "ลบไม่สำเร็จ");
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50">
      <div className="max-w-7xl mx-auto px-5 py-6">
        {/* Title Row */}
        <div className="flex items-center justify-between mb-6">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <Users className="w-6 h-6 text-indigo-600" />
              <h1 className="text-2xl font-bold text-gray-900">
                จัดการรายชื่อนักเรียน
              </h1>
            </div>
            <p className="text-sm text-gray-500">
              เลือกห้องเรียนเพื่อจัดการรายชื่อนักเรียน อัปโหลด CSV และสร้างรหัสอนิรนาม
            </p>
          </div>
          <button
            onClick={() => router.push("/plugins/kru")}
            className="flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-slate-900 bg-white border border-slate-200 hover:border-slate-300 px-4 py-2 rounded-xl transition-all"
          >
            <ArrowLeft className="w-4 h-4" />
            กลับสู่หน้าจัดการวิชา
          </button>
        </div>

        {/* Course Grid */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
          {/* Add New Classroom Card */}
          <Card
            onClick={() => setShowNewClassroomModal(true)}
            className="cursor-pointer border-2 border-dashed border-indigo-200 hover:border-indigo-400 hover:bg-indigo-50/20 transition-all group"
          >
            <CardContent className="flex flex-col items-center justify-center py-12">
              <div className="w-14 h-14 bg-indigo-50 group-hover:bg-indigo-100 rounded-2xl flex items-center justify-center mb-3 transition-colors">
                <Plus className="w-7 h-7 text-indigo-500" />
              </div>
              <p className="font-semibold text-gray-700">เพิ่มรายชื่อนักเรียน</p>
              <p className="text-xs text-gray-400 mt-1">สร้างห้องเรียนใหม่ / อัปโหลด CSV</p>
            </CardContent>
          </Card>

          {classroomsLoading && (
            <div className="col-span-full flex items-center justify-center py-12 text-gray-400">
              <Loader2 className="w-5 h-5 animate-spin mr-2" /> กำลังโหลด...
            </div>
          )}

          {classroomsError && (
            <div className="col-span-full flex items-center gap-2 py-8 px-4 bg-red-50 border border-red-200 rounded-xl text-red-700 text-sm">
              <AlertTriangle className="w-4 h-4 shrink-0" />
              {classroomsError}
            </div>
          )}

          {!classroomsLoading && classrooms.length === 0 && !classroomsError && (
            <div className="col-span-full text-center py-12 text-gray-400 text-sm">
              ยังไม่มีห้องเรียนในระบบ กรุณาสร้างห้องเรียนใหม่
            </div>
          )}

          {classrooms.map((course: Course) => (
            <Card
              key={course.id}
              onClick={() => handleSelectCourse(course)}
              className="cursor-pointer hover:shadow-lg transition-all group overflow-hidden"
            >
              <div className="p-5">
                <div className="flex items-start justify-between mb-4">
                  <div className="flex items-center gap-3">
                    <div
                      className="w-10 h-10 rounded-xl flex items-center justify-center text-lg"
                      style={{ backgroundColor: `${course.color}15` }}
                    >
                      {SUBJECT_ICON[course.subject] || "📚"}
                    </div>
                    <div>
                      <h3 className="font-bold text-gray-900 group-hover:text-indigo-600 transition-colors">
                        {course.name}
                      </h3>
                      <p className="text-xs text-gray-500">
                        {SUBJECT_TH[course.subject]} · {course.grade}
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={(e) => { e.stopPropagation(); handleOpenEdit(course); }}
                      className="opacity-0 group-hover:opacity-100 transition-opacity p-1.5 rounded-lg bg-gray-100 hover:bg-indigo-100 text-gray-500 hover:text-indigo-600"
                      title="แก้ไข"
                    >
                      <Pencil className="w-3.5 h-3.5" />
                    </button>
                    <button
                      onClick={(e) => { e.stopPropagation(); handleOpenDelete(course); }}
                      className="opacity-0 group-hover:opacity-100 transition-opacity p-1.5 rounded-lg bg-gray-100 hover:bg-red-100 text-gray-500 hover:text-red-600"
                      title="ลบ"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>

                <div className="text-xs text-gray-500 mb-4">
                  <p>ปีการศึกษา {course.year} เทอม {course.semester}</p>
                  <p className="mt-0.5">นักเรียน {course.studentCount} คน</p>
                </div>

                <div className="flex items-center justify-between mt-4 pt-3 border-t">
                  <span className="text-xs text-gray-400 flex items-center gap-1">
                    <GraduationCap className="w-3.5 h-3.5" />
                    จัดการรายชื่อ
                  </span>
                  <ChevronRight className="w-4 h-4 text-gray-400 group-hover:text-indigo-600 transition-colors" />
                </div>
              </div>
            </Card>
          ))}
        </div>
      </div>

      {/* New Classroom Modal */}
      {showNewClassroomModal && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <Card className="w-full max-w-lg">
            <div className="p-6">
              <div className="flex items-center justify-between mb-6">
                <h2 className="text-lg font-bold text-gray-900">สร้างห้องเรียนใหม่</h2>
                <button
                  onClick={() => setShowNewClassroomModal(false)}
                  className="text-gray-400 hover:text-gray-600"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>

              <div className="space-y-4">
                <div>
                  <label className="text-xs font-medium text-gray-600 mb-1 block">ชื่อวิชาเรียน</label>
                  <input
                    type="text"
                    value={newClassroom.name}
                    onChange={(e) => setNewClassroom({ ...newClassroom, name: e.target.value })}
                    placeholder="เช่น คณิตศาสตร์ ม.1"
                    className="w-full border rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-400"
                  />
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="text-xs font-medium text-gray-600 mb-1 block">กลุ่มสาระ</label>
                    <select
                      value={newClassroom.subject}
                      onChange={(e) => setNewClassroom({ ...newClassroom, subject: e.target.value })}
                      className="w-full border rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-400"
                    >
                      {Object.entries(SUBJECT_TH).map(([key, value]) => (
                        <option key={key} value={key}>{value}</option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="text-xs font-medium text-gray-600 mb-1 block">ชั้น</label>
                    <select
                      value={newClassroom.grade}
                      onChange={(e) => setNewClassroom({ ...newClassroom, grade: e.target.value })}
                      className="w-full border rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-400"
                    >
                      <optgroup label="อนุบาล">
                        <option value="อ.1">อนุบาล 1</option>
                        <option value="อ.2">อนุบาล 2</option>
                        <option value="อ.3">อนุบาล 3</option>
                      </optgroup>
                      <optgroup label="ประถมศึกษา">
                        <option value="ป.1">ป.1</option>
                        <option value="ป.2">ป.2</option>
                        <option value="ป.3">ป.3</option>
                        <option value="ป.4">ป.4</option>
                        <option value="ป.5">ป.5</option>
                        <option value="ป.6">ป.6</option>
                      </optgroup>
                      <optgroup label="มัธยมศึกษาตอนต้น">
                        <option value="ม.1">ม.1</option>
                        <option value="ม.2">ม.2</option>
                        <option value="ม.3">ม.3</option>
                      </optgroup>
                      <optgroup label="มัธยมศึกษาตอนปลาย">
                        <option value="ม.4">ม.4</option>
                        <option value="ม.5">ม.5</option>
                        <option value="ม.6">ม.6</option>
                      </optgroup>
                    </select>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="text-xs font-medium text-gray-600 mb-1 block">ปีการศึกษา</label>
                    <select
                      value={newClassroom.year}
                      onChange={(e) => setNewClassroom({ ...newClassroom, year: e.target.value })}
                      className="w-full border rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-400"
                    >
                      {YEAR_OPTIONS.map((y) => (
                        <option key={y} value={y}>{y}</option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="text-xs font-medium text-gray-600 mb-1 block">ภาคเรียน</label>
                    <select
                      value={newClassroom.semester}
                      onChange={(e) => setNewClassroom({ ...newClassroom, semester: e.target.value })}
                      className="w-full border rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-400"
                    >
                      <option value="1">ภาคเรียนที่ 1</option>
                      <option value="2">ภาคเรียนที่ 2</option>
                      <option value="3">ภาคฤดูร้อน</option>
                    </select>
                  </div>
                </div>

                <div>
                  <label className="text-xs font-medium text-gray-600 mb-1 block">จำนวนนักเรียน</label>
                  <input
                    type="number"
                    value={newClassroom.studentCount}
                    onChange={(e) => setNewClassroom({ ...newClassroom, studentCount: parseInt(e.target.value) })}
                    className="w-full border rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-400"
                  />
                </div>

                {createError && (
                  <div className="bg-red-50 border border-red-200 rounded-lg p-3 flex items-start gap-2">
                    <AlertTriangle className="w-4 h-4 text-red-600 shrink-0 mt-0.5" />
                    <p className="text-xs text-red-700">{createError}</p>
                  </div>
                )}
              </div>

              <div className="flex gap-3 mt-6">
                <Button
                  variant="outline"
                  className="flex-1"
                  onClick={() => setShowNewClassroomModal(false)}
                  disabled={creating}
                >
                  ยกเลิก
                </Button>
                <Button
                  className="flex-1 bg-indigo-600 hover:bg-indigo-700 disabled:opacity-60"
                  onClick={handleCreateClassroom}
                  disabled={creating}
                >
                  {creating ? (
                    <><Loader2 className="w-4 h-4 mr-2 animate-spin" /> กำลังสร้าง…</>
                  ) : (
                    <><CheckCircle2 className="w-4 h-4 mr-2" /> สร้างห้องเรียน</>
                  )}
                </Button>
              </div>
            </div>
          </Card>
        </div>
      )}

      {/* Edit Classroom Modal */}
      {showEditModal && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <Card className="w-full max-w-lg">
            <div className="p-6">
              <div className="flex items-center justify-between mb-6">
                <h2 className="text-lg font-bold text-gray-900">แก้ไขห้องเรียน</h2>
                <button
                  onClick={() => setShowEditModal(false)}
                  className="text-gray-400 hover:text-gray-600"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>

              <div className="space-y-4">
                <div>
                  <label className="text-xs font-medium text-gray-600 mb-1 block">ชื่อวิชาเรียน</label>
                  <input
                    type="text"
                    value={editForm.name}
                    onChange={(e) => setEditForm({ ...editForm, name: e.target.value })}
                    placeholder="เช่น คณิตศาสตร์ ม.1"
                    className="w-full border rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-400"
                  />
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="text-xs font-medium text-gray-600 mb-1 block">กลุ่มสาระ</label>
                    <select
                      value={editForm.subject}
                      onChange={(e) => setEditForm({ ...editForm, subject: e.target.value })}
                      className="w-full border rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-400"
                    >
                      {Object.entries(SUBJECT_TH).map(([key, value]) => (
                        <option key={key} value={key}>{value}</option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="text-xs font-medium text-gray-600 mb-1 block">ชั้น</label>
                    <select
                      value={editForm.grade}
                      onChange={(e) => setEditForm({ ...editForm, grade: e.target.value })}
                      className="w-full border rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-400"
                    >
                      <optgroup label="อนุบาล">
                        <option value="อ.1">อนุบาล 1</option>
                        <option value="อ.2">อนุบาล 2</option>
                        <option value="อ.3">อนุบาล 3</option>
                      </optgroup>
                      <optgroup label="ประถมศึกษา">
                        <option value="ป.1">ป.1</option>
                        <option value="ป.2">ป.2</option>
                        <option value="ป.3">ป.3</option>
                        <option value="ป.4">ป.4</option>
                        <option value="ป.5">ป.5</option>
                        <option value="ป.6">ป.6</option>
                      </optgroup>
                      <optgroup label="มัธยมศึกษาตอนต้น">
                        <option value="ม.1">ม.1</option>
                        <option value="ม.2">ม.2</option>
                        <option value="ม.3">ม.3</option>
                      </optgroup>
                      <optgroup label="มัธยมศึกษาตอนปลาย">
                        <option value="ม.4">ม.4</option>
                        <option value="ม.5">ม.5</option>
                        <option value="ม.6">ม.6</option>
                      </optgroup>
                    </select>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="text-xs font-medium text-gray-600 mb-1 block">ปีการศึกษา</label>
                    <select
                      value={editForm.year}
                      onChange={(e) => setEditForm({ ...editForm, year: e.target.value })}
                      className="w-full border rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-400"
                    >
                      {YEAR_OPTIONS.map((y) => (
                        <option key={y} value={y}>{y}</option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="text-xs font-medium text-gray-600 mb-1 block">ภาคเรียน</label>
                    <select
                      value={editForm.semester}
                      onChange={(e) => setEditForm({ ...editForm, semester: e.target.value })}
                      className="w-full border rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-400"
                    >
                      <option value="1">ภาคเรียนที่ 1</option>
                      <option value="2">ภาคเรียนที่ 2</option>
                      <option value="3">ภาคฤดูร้อน</option>
                    </select>
                  </div>
                </div>

                <div>
                  <label className="text-xs font-medium text-gray-600 mb-1 block">จำนวนนักเรียน</label>
                  <input
                    type="number"
                    value={editForm.studentCount}
                    onChange={(e) => setEditForm({ ...editForm, studentCount: parseInt(e.target.value) })}
                    className="w-full border rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-400"
                  />
                </div>

                {editError && (
                  <div className="bg-red-50 border border-red-200 rounded-lg p-3 flex items-start gap-2">
                    <AlertTriangle className="w-4 h-4 text-red-600 shrink-0 mt-0.5" />
                    <p className="text-xs text-red-700">{editError}</p>
                  </div>
                )}
              </div>

              <div className="flex gap-3 mt-6">
                <Button
                  variant="outline"
                  className="flex-1"
                  onClick={() => setShowEditModal(false)}
                  disabled={editing}
                >
                  ยกเลิก
                </Button>
                <Button
                  className="flex-1 bg-indigo-600 hover:bg-indigo-700 disabled:opacity-60"
                  onClick={handleUpdateClassroom}
                  disabled={editing}
                >
                  {editing ? (
                    <><Loader2 className="w-4 h-4 mr-2 animate-spin" /> กำลังบันทึก…</>
                  ) : (
                    <><Pencil className="w-4 h-4 mr-2" /> บันทึก</>
                  )}
                </Button>
              </div>
            </div>
          </Card>
        </div>
      )}

      {/* Delete Confirm Modal */}
      {showDeleteConfirm && deleteTarget && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <Card className="w-full max-w-sm">
            <div className="p-6 text-center">
              <div className="w-12 h-12 bg-red-100 rounded-full flex items-center justify-center mx-auto mb-4">
                <Trash2 className="w-6 h-6 text-red-600" />
              </div>
              <h2 className="text-lg font-bold text-gray-900 mb-2">ยืนยันการลบ</h2>
              <p className="text-sm text-gray-500 mb-6">
                ต้องการลบ <strong>{deleteTarget.name}</strong> ใช่หรือไม่?<br />
                การกระทำนี้ไม่สามารถย้อนกลับได้
              </p>
              <div className="flex gap-3">
                <Button
                  variant="outline"
                  className="flex-1"
                  onClick={() => setShowDeleteConfirm(false)}
                  disabled={deleting}
                >
                  ยกเลิก
                </Button>
                <Button
                  className="flex-1 bg-red-600 hover:bg-red-700 disabled:opacity-60"
                  onClick={handleDeleteClassroom}
                  disabled={deleting}
                >
                  {deleting ? (
                    <><Loader2 className="w-4 h-4 mr-2 animate-spin" /> กำลังลบ…</>
                  ) : (
                    "ลบ"
                  )}
                </Button>
              </div>
            </div>
          </Card>
        </div>
      )}
    </div>
  );
}
