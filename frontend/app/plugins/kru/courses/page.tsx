"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import {
  GraduationCap,
  ArrowLeft,
  Plus,
  X,
  CheckCircle2,
  ArrowRight,
  FileText,
  Users,
  Loader2,
  AlertTriangle,
  Pencil,
  Trash2,
  Calendar,
} from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { kruApi } from "@/lib/kru-api";
import { loadCoursesWithFallback, type UnifiedCourse } from "@/lib/course-source";
import { SUBJECT_TH, SUBJECT_ICON, GRADE_MAP, THIS_YEAR_BE, YEAR_OPTIONS } from "@/lib/constants/kru-education";

// ── Types ──────────────────────────────────────────────────────────────────
interface Course {
  id: string;
  name: string;
  subject: string;
  grade: string;
  year: string;
  semester: string;
  studentCount: number;
  plans: number;
  verifiedPlans: number;
  exams: number;
  savedExams: number;
  scores: number;
  projectId?: string;
  color: string;
  /** ทะเบียนวิชาเรียน link — renders a "วิชา" chip → /plugins/kru/subjects. */
  subjectId?: string | null;
  /** Source table — "classrooms" or "academic_contexts". Drives which CRUD
   * endpoint the card routes to (deleteClassroom vs deleteAcademicContext). */
  source?: "classrooms" | "academic_contexts";
}

// ── Helpers ────────────────────────────────────────────────────────────────

const gradeLabel = (gl: number | null, al: string | null): string => {
  if (!gl) return "ป.1";
  if (al === "kindergarten") return `อ.${gl}`;
  if (al === "primary") return `ป.${gl}`;
  if (al === "lower_secondary" || al === "upper_secondary") return `ม.${gl - 6}`;
  return `ป.${gl}`;
};

// V2.x: inverse of `course-source.ts` `deriveClassroomGradeLabel` — converts a
// Thai grade label (อ.1-3, ป.1-6, ม.1-6) back to the unified classroom grade_level
// (1-15) used by `classrooms.grade_level`. Used when editing a classroom card.
const gradeLabelToUnified = (label: string): number => {
  const m = label.match(/^([อปม])\.(\d+)$/);
  if (!m || m[1] === undefined || m[2] === undefined) return 4;
  const tier = m[1];
  const n = parseInt(m[2], 10);
  if (tier === "อ") return Math.min(3, Math.max(1, n));
  if (tier === "ป") return Math.min(9, Math.max(4, n + 3));
  return Math.min(15, Math.max(10, n + 9));
};

// P16-audit (C2.4): Map a UnifiedCourse (from classrooms or academic_contexts)
// to the Course shape used by this page. Counts (plans/exams/scores) are only
// present in academic_contexts — classrooms items will show 0, which is
// accurate since those counts come from a different table.
// V2.x: classroom cards use real `student_count` (backend aggregate) instead
// of `class_size` (capacity), per "แสดงจำนวนจริงเท่านั้น".
const COURSE_COLORS = ["#3b82f6", "#10b981", "#f59e0b", "#8b5cf6", "#ef4444", "#06b6d4"];
function mapUnifiedCourse(item: UnifiedCourse, idx: number): Course {
  const raw = item.raw || {};
  return {
    id: item.id,
    name: item.name,
    subject: item.subject_area,
    grade: item.grade_label || gradeLabel(item.grade_level, item.academic_level || null),
    year: item.academic_year || THIS_YEAR_BE,
    semester: item.semester || "1",
    studentCount: item.student_count ?? item.class_size ?? 0,
    plans: raw.lesson_plans_count || 0,
    verifiedPlans: raw.verified_lesson_plans_count || 0,
    exams: raw.assessments_count || 0,
    savedExams: raw.saved_assessments_count || 0,
    scores: raw.student_performances_count || 0,
    projectId: item.project_id,
    color: COURSE_COLORS[idx % COURSE_COLORS.length] ?? "#3b82f6",
    subjectId: item.subject_id ?? null,
    source: item.source,
  };
}

function getCourseStatus(course: Course): { label: string; color: string; bg: string; dot: string } {
  const total = course.plans + course.exams + course.scores;
  const verified = course.verifiedPlans + course.exams + course.scores;
  if (total === 0) return { label: "ยังไม่มีข้อมูล", color: "text-slate-600", bg: "bg-slate-50 border-slate-100", dot: "bg-slate-400" };
  if (verified === total) return { label: "ครบถ้วน", color: "text-emerald-700", bg: "bg-emerald-50/70 border-emerald-100", dot: "bg-emerald-500" };
  if (verified >= total / 2) return { label: "กำลังดำเนินการ", color: "text-amber-700", bg: "bg-amber-50/70 border-amber-100", dot: "bg-amber-500" };
  return { label: "เริ่มต้น", color: "text-red-700", bg: "bg-red-50/70 border-red-100", dot: "bg-red-500" };
}

// ── Main Page ──────────────────────────────────────────────────────────────
export default function CourseLibraryPage() {
  const router = useRouter();
  const [courses, setCourses] = useState<Course[]>([]);
  const [coursesLoading, setCoursesLoading] = useState(true);
  const [coursesError, setCoursesError] = useState<string | null>(null);
  const [showNewCourseModal, setShowNewCourseModal] = useState(false);
  const [creating, setCreating] = useState(false);
  const [createError, setCreateError] = useState<string | null>(null);
  const [newCourse, setNewCourse] = useState({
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
  const [editForm, setEditForm] = useState<{
    id: string;
    name: string;
    subject: string;
    grade: string;
    year: string;
    semester: string;
    studentCount: number;
    source?: "classrooms" | "academic_contexts";
  }>({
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

  // Load courses from API — classrooms first, academic_contexts fallback (audit C2.4)
  useEffect(() => {
    async function load() {
      try {
        setCoursesLoading(true);
        const items = await loadCoursesWithFallback();
        const mapped: Course[] = items.map((item, idx) => mapUnifiedCourse(item, idx));
        console.log("[ID-VALIDATION] courses loaded:", mapped.map(c => ({ id: c.id, name: c.name, projectId: c.projectId })));
        setCourses(mapped);
      } catch (err: any) {
        setCoursesError(err?.message || "โหลดข้อมูลไม่สำเร็จ");
      } finally {
        setCoursesLoading(false);
      }
    }
    load();
  }, []);

  const handleSelectCourse = (course: Course) => {
    router.push(`/plugins/kru/workspace?course=${course.id}`);
  };

  const handleCreateCourse = async () => {
    setCreateError(null);
    if (!newCourse.name.trim()) {
      setCreateError("กรุณาระบุชื่อวิชาเรียน");
      return;
    }
    setCreating(true);
    try {
      const gradeInfo = GRADE_MAP[newCourse.grade] ?? { academic_level: "lower_secondary", grade_level: 7 };
      await kruApi.createAcademicContext({
        name: newCourse.name,
        academic_level: gradeInfo.academic_level,
        subject_area: newCourse.subject,
        grade_level: gradeInfo.grade_level,
        semester: newCourse.semester,
        academic_year: newCourse.year,
        class_size: newCourse.studentCount,
      });
      // Refetch after create — classrooms first, academic_contexts fallback
      const items = await loadCoursesWithFallback();
      const mapped: Course[] = items.map((item, idx) => mapUnifiedCourse(item, idx));
      setCourses(mapped);
      setShowNewCourseModal(false);
      setNewCourse({
        name: "",
        subject: "mathematics",
        grade: "ม.1",
        year: THIS_YEAR_BE,
        semester: "1",
        studentCount: 35,
      });
    } catch (err: any) {
      setCreateError(err?.message || "สร้างวิชาเรียนไม่สำเร็จ");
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
      source: course.source,
    });
    setEditError(null);
    setShowEditModal(true);
  };

  const handleUpdateCourse = async () => {
    setEditError(null);
    if (!editForm.name.trim()) {
      setEditError("กรุณาระบุชื่อวิชาเรียน");
      return;
    }
    setEditing(true);
    try {
      const gradeInfo = GRADE_MAP[editForm.grade] ?? { academic_level: "lower_secondary", grade_level: 7 };
      // V2.x: route to the correct table endpoint by source. Classrooms use
      // the unified grade scale (1-15) and are subject-agnostic.
      if (editForm.source === "classrooms") {
        const unifiedLevel = gradeLabelToUnified(editForm.grade);
        await kruApi.updateClassroom(editForm.id, {
          name: editForm.name,
          grade_level: unifiedLevel,
          semester: editForm.semester,
          academic_year: editForm.year,
          class_size: editForm.studentCount,
        });
      } else {
        await kruApi.updateAcademicContext(editForm.id, {
          name: editForm.name,
          academic_level: gradeInfo.academic_level,
          subject_area: editForm.subject,
          grade_level: gradeInfo.grade_level,
          semester: editForm.semester,
          academic_year: editForm.year,
          class_size: editForm.studentCount,
        });
      }
      // Refetch — classrooms first, academic_contexts fallback
      const items = await loadCoursesWithFallback();
      const mapped: Course[] = items.map((item, idx) => mapUnifiedCourse(item, idx));
      setCourses(mapped);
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

  const handleDeleteCourse = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      // V2.x: route to the correct table endpoint by source. Classroom cards
      // were previously calling deleteAcademicContext(classroom_id) → 404.
      if (deleteTarget.source === "classrooms") {
        await kruApi.deleteClassroom(deleteTarget.id);
      } else {
        await kruApi.deleteAcademicContext(deleteTarget.id);
      }
      setCourses((prev) => prev.filter((c) => c.id !== deleteTarget.id));
      setShowDeleteConfirm(false);
      setDeleteTarget(null);
    } catch (err: any) {
      alert(err?.message || "ลบไม่สำเร็จ");
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div className="min-h-screen bg-background text-foreground transition-colors duration-200">
      <div className="max-w-7xl mx-auto px-5 py-6">
        {/* Title Row */}
        <div className="flex items-center justify-between mb-6">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <GraduationCap className="w-6 h-6 text-blue-600 dark:text-blue-400" />
              <h1 className="text-2xl font-bold text-foreground">คลังวิชาเรียน</h1>
            </div>
            <p className="text-sm text-muted-foreground">
              เลือกวิชาเรียนเพื่อจัดการข้อมูลแผนการสอน ข้อสอบ และคะแนน
            </p>
          </div>
          <button
            onClick={() => router.push("/plugins/kru")}
            className="flex items-center gap-2 text-sm font-semibold text-foreground bg-card border border-border hover:bg-accent px-4 py-2.5 rounded-xl shadow-sm hover:shadow-md transition-all"
          >
            <ArrowLeft className="w-4 h-4" />
            กลับสู่หน้าหลัก
          </button>
        </div>

        {/* Course Grid */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-5">
          {/* Add New Course Card */}
          <Card
            onClick={() => setShowNewCourseModal(true)}
            className="cursor-pointer border-2 border-dashed border-border hover:border-blue-500 dark:hover:border-blue-400 hover:bg-accent/50 hover:-translate-y-1 hover:shadow-lg transition-all duration-300 group flex flex-col justify-center min-h-[240px]"
          >
            <CardContent className="flex flex-col items-center justify-center p-6 text-center">
              <div className="w-12 h-12 bg-muted group-hover:bg-blue-50 dark:group-hover:bg-blue-950/40 group-hover:scale-110 rounded-2xl flex items-center justify-center mb-3 transition-all duration-300 shadow-sm border border-border">
                <Plus className="w-6 h-6 text-muted-foreground group-hover:text-blue-600 dark:group-hover:text-blue-400 transition-colors" />
              </div>
              <p className="font-semibold text-foreground group-hover:text-blue-600 dark:group-hover:text-blue-400 transition-colors">สร้างวิชาเรียนใหม่</p>
              <p className="text-xs text-muted-foreground mt-1">เพิ่มวิชาเรียนลงระบบ</p>
            </CardContent>
          </Card>

          {coursesLoading && (
            <div className="col-span-full flex items-center justify-center py-12 text-muted-foreground">
              <Loader2 className="w-5 h-5 animate-spin mr-2" /> กำลังโหลด...
            </div>
          )}

          {coursesError && (
            <div className="col-span-full flex items-center gap-2 py-8 px-4 bg-red-50 border border-red-200 rounded-xl text-red-700 text-sm">
              <AlertTriangle className="w-4 h-4 shrink-0" />
              {coursesError}
            </div>
          )}

          {!coursesLoading && courses.length === 0 && !coursesError && (
            <div className="col-span-full text-center py-12 text-muted-foreground text-sm">
              ยังไม่มีวิชาเรียนในระบบ กรุณาสร้างวิชาเรียนใหม่
            </div>
          )}

          {/* Course Cards */}
          {courses.map((course: Course) => {
            const status = getCourseStatus(course);
            return (
              <Card
                key={course.id}
                onClick={() => handleSelectCourse(course)}
                className="cursor-pointer hover:shadow-xl hover:-translate-y-1.5 transition-all duration-300 group overflow-hidden border-2 relative flex flex-col justify-between"
                style={{
                  backgroundColor: `${course.color}15`,
                  borderColor: `${course.color}45`,
                }}
              >
                <div className="p-5 flex flex-col h-full justify-between gap-4">
                  <div>
                    {/* Top Row: Icon, Title and Edit/Delete buttons */}
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex items-center gap-3 min-w-0 flex-1">
                        <div
                          className="w-10 h-10 rounded-xl flex items-center justify-center text-lg shrink-0 shadow-sm border border-black/5"
                          style={{ backgroundColor: `${course.color}25` }}
                        >
                          {course.source === "classrooms" ? "🏫" : (SUBJECT_ICON[course.subject] || "📚")}
                        </div>
                        <div className="min-w-0 flex-1">
                          <h3 className="font-bold text-slate-800 group-hover:text-blue-600 transition-colors text-base leading-tight" title={course.name}>
                            {course.name}
                          </h3>
                        </div>
                      </div>
                      
                      {/* Edit/Delete overlay buttons */}
                      <div className="flex items-center gap-1 shrink-0 opacity-0 group-hover:opacity-100 transition-opacity">
                        <button
                          onClick={(e) => { e.stopPropagation(); handleOpenEdit(course); }}
                          className="p-1.5 rounded-lg bg-white/90 hover:bg-blue-50 text-slate-500 hover:text-blue-600 transition-all border border-slate-100 hover:border-blue-200"
                          title="แก้ไข"
                        >
                          <Pencil className="w-3.5 h-3.5" />
                        </button>
                        <button
                          onClick={(e) => { e.stopPropagation(); handleOpenDelete(course); }}
                          className="p-1.5 rounded-lg bg-white/90 hover:bg-red-55 text-slate-500 hover:text-red-600 transition-all border border-slate-100 hover:border-red-200"
                          title="ลบ"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </div>

                    {/* Second Row: Subject Info and Status Badge */}
                    <div className="flex items-center justify-between gap-2 mt-3 flex-wrap">
                      <p className="text-xs text-slate-700 font-semibold">
                        {/* V2.x: classroom cards are subject-agnostic — show "ห้องเรียน" instead of a subject. */}
                        {course.source === "classrooms" ? "ห้องเรียน" : (SUBJECT_TH[course.subject] || course.subject)} · {course.grade}
                        {/* ทะเบียนวิชาเรียน link — chip ไปหน้าจัดการวิชาเรียน */}
                        {course.subjectId && (
                          <a
                            href="/plugins/kru/subjects"
                            onClick={(e) => e.stopPropagation()}
                            title="วิชานี้อยู่ในทะเบียนวิชาเรียน — เปิดจัดการวิชาเรียน"
                            className="ml-1.5 inline-flex items-center rounded-full border border-blue-200 bg-blue-50 px-1.5 py-0.5 text-[10px] font-medium text-blue-700 hover:bg-blue-100"
                          >
                            📋 วิชา
                          </a>
                        )}
                      </p>

                      <Badge className={`text-xs font-semibold px-2 py-0.5 rounded-full border flex items-center gap-1 shadow-sm ${status.bg} ${status.color}`}>
                        <span className={`w-1.5 h-1.5 rounded-full ${status.dot} ${status.label === "กำลังดำเนินการ" ? "animate-pulse" : ""}`} />
                        {status.label}
                      </Badge>
                    </div>

                    {/* Metadata Layout (Academic year, Student count with icons) */}
                    <div className="grid grid-cols-2 gap-2 mt-4 text-xs text-slate-500 bg-white/90 p-2.5 rounded-xl border border-slate-100/50">
                      <div className="flex items-center gap-1.5 min-w-0">
                        <Calendar className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                        <span className="truncate">ภาคเรียน {course.semester}/{course.year}</span>
                      </div>
                      <div className="flex items-center gap-1.5 min-w-0">
                        <Users className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                        <span className="truncate">นักเรียน {course.studentCount} คน</span>
                      </div>
                    </div>
                  </div>

                  {/* Bottom Progress and Entry Link */}
                  <div>
                    {/* Progress Badges */}
                    <div className="flex items-center justify-between gap-1.5 text-xs-minus font-medium pt-1">
                      <span className="flex items-center justify-center gap-1 flex-1 py-1.5 rounded-lg bg-blue-50/60 text-blue-700 border border-blue-100/40">
                        <FileText className="w-3.5 h-3.5 text-blue-500" />
                        แผน {course.verifiedPlans}/{course.plans}
                      </span>
                      <span className="flex items-center justify-center gap-1 flex-1 py-1.5 rounded-lg bg-violet-50/60 text-violet-700 border border-violet-100/40">
                        <GraduationCap className="w-3.5 h-3.5 text-violet-500" />
                        ข้อสอบ {course.savedExams}/{course.exams}
                      </span>
                      <span className="flex items-center justify-center gap-1 flex-1 py-1.5 rounded-lg bg-emerald-50/60 text-emerald-700 border border-emerald-100/40">
                        <Users className="w-3.5 h-3.5 text-emerald-500" />
                        คะแนน {course.scores}
                      </span>
                    </div>

                    <div className="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between">
                      <span className="text-xs text-slate-400 group-hover:text-blue-500 transition-colors font-medium">คลิกเพื่อเข้าทำงาน</span>
                      <ArrowRight className="w-4 h-4 text-slate-400 group-hover:text-blue-600 group-hover:translate-x-1 transition-all" />
                    </div>
                  </div>
                </div>
              </Card>
            );
          })}
        </div>
      </div>

      {/* New Course Modal */}
      {showNewCourseModal && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <Card className="w-full max-w-lg">
            <div className="p-6">
              <div className="flex items-center justify-between mb-6">
                <h2 className="text-lg font-bold text-foreground">สร้างวิชาเรียนใหม่</h2>
                <button
                  onClick={() => setShowNewCourseModal(false)}
                  className="text-muted-foreground hover:text-foreground"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>

              <div className="space-y-4">
                <div>
                  <label className="text-xs font-medium text-muted-foreground mb-1 block">ชื่อวิชาเรียน</label>
                  <input
                    type="text"
                    value={newCourse.name}
                    onChange={(e) => setNewCourse({ ...newCourse, name: e.target.value })}
                    placeholder="เช่น คณิตศาสตร์ ม.1"
                    className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-blue-400"
                  />
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="text-xs font-medium text-muted-foreground mb-1 block">กลุ่มสาระ</label>
                    <select
                      value={newCourse.subject}
                      onChange={(e) => setNewCourse({ ...newCourse, subject: e.target.value })}
                      className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-blue-400"
                    >
                      {Object.entries(SUBJECT_TH).map(([key, value]) => (
                        <option key={key} value={key}>{value}</option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="text-xs font-medium text-muted-foreground mb-1 block">ชั้น</label>
                    <select
                      value={newCourse.grade}
                      onChange={(e) => setNewCourse({ ...newCourse, grade: e.target.value })}
                      className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-blue-400"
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
                    <label className="text-xs font-medium text-muted-foreground mb-1 block">ปีการศึกษา</label>
                    <select
                      value={newCourse.year}
                      onChange={(e) => setNewCourse({ ...newCourse, year: e.target.value })}
                      className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-blue-400"
                    >
                      {YEAR_OPTIONS.map((y) => (
                        <option key={y} value={y}>{y}</option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="text-xs font-medium text-muted-foreground mb-1 block">ภาคเรียน</label>
                    <select
                      value={newCourse.semester}
                      onChange={(e) => setNewCourse({ ...newCourse, semester: e.target.value })}
                      className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-blue-400"
                    >
                      <option value="1">ภาคเรียนที่ 1</option>
                      <option value="2">ภาคเรียนที่ 2</option>
                      <option value="3">ภาคฤดูร้อน</option>
                    </select>
                  </div>
                </div>

                <div>
                  <label className="text-xs font-medium text-muted-foreground mb-1 block">จำนวนนักเรียน</label>
                  <input
                    type="number"
                    value={newCourse.studentCount}
                    onChange={(e) => setNewCourse({ ...newCourse, studentCount: parseInt(e.target.value) })}
                    className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-blue-400"
                  />
                </div>

                {createError && (
                  <div className="bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 rounded-lg p-3 flex items-start gap-2">
                    <AlertTriangle className="w-4 h-4 text-red-600 shrink-0 mt-0.5" />
                    <p className="text-xs text-red-700 dark:text-red-300">{createError}</p>
                  </div>
                )}
              </div>

              <div className="flex gap-3 mt-6">
                <Button
                  variant="outline"
                  className="flex-1"
                  onClick={() => setShowNewCourseModal(false)}
                  disabled={creating}
                >
                  ยกเลิก
                </Button>
                <Button
                  className="flex-1 bg-blue-600 hover:bg-blue-700 disabled:opacity-60"
                  onClick={handleCreateCourse}
                  disabled={creating}
                >
                  {creating ? (
                    <><Loader2 className="w-4 h-4 mr-2 animate-spin" /> กำลังสร้าง…</>
                  ) : (
                    <><CheckCircle2 className="w-4 h-4 mr-2" /> สร้างวิชาเรียน</>
                  )}
                </Button>
              </div>
            </div>
          </Card>
        </div>
      )}

      {/* Edit Course Modal */}
      {showEditModal && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <Card className="w-full max-w-lg">
            <div className="p-6">
              <div className="flex items-center justify-between mb-6">
                <h2 className="text-lg font-bold text-foreground">แก้ไขวิชาเรียน</h2>
                <button
                  onClick={() => setShowEditModal(false)}
                  className="text-muted-foreground hover:text-foreground"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>

              <div className="space-y-4">
                <div>
                  <label className="text-xs font-medium text-muted-foreground mb-1 block">ชื่อวิชาเรียน</label>
                  <input
                    type="text"
                    value={editForm.name}
                    onChange={(e) => setEditForm({ ...editForm, name: e.target.value })}
                    placeholder="เช่น คณิตศาสตร์ ม.1"
                    className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-blue-400"
                  />
                </div>

                <div className="grid grid-cols-2 gap-4">
                  {/* V2.x: classrooms are subject-agnostic — hide subject select for classroom cards. */}
                  {editForm.source === "classrooms" ? (
                    <div>
                      <label className="text-xs font-medium text-muted-foreground mb-1 block">ประเภท</label>
                      <div className="w-full border border-input bg-muted/40 text-muted-foreground rounded-lg px-3 py-2 text-sm">
                        ห้องเรียน (ไม่ผูกสาระ)
                      </div>
                    </div>
                  ) : (
                    <div>
                      <label className="text-xs font-medium text-muted-foreground mb-1 block">กลุ่มสาระ</label>
                      <select
                        value={editForm.subject}
                        onChange={(e) => setEditForm({ ...editForm, subject: e.target.value })}
                        className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-blue-400"
                      >
                        {Object.entries(SUBJECT_TH).map(([key, value]) => (
                          <option key={key} value={key}>{value}</option>
                        ))}
                      </select>
                    </div>
                  )}
                  <div>
                    <label className="text-xs font-medium text-muted-foreground mb-1 block">ชั้น</label>
                    <select
                      value={editForm.grade}
                      onChange={(e) => setEditForm({ ...editForm, grade: e.target.value })}
                      className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-blue-400"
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
                    <label className="text-xs font-medium text-muted-foreground mb-1 block">ปีการศึกษา</label>
                    <select
                      value={editForm.year}
                      onChange={(e) => setEditForm({ ...editForm, year: e.target.value })}
                      className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-blue-400"
                    >
                      {YEAR_OPTIONS.map((y) => (
                        <option key={y} value={y}>{y}</option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="text-xs font-medium text-muted-foreground mb-1 block">ภาคเรียน</label>
                    <select
                      value={editForm.semester}
                      onChange={(e) => setEditForm({ ...editForm, semester: e.target.value })}
                      className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-blue-400"
                    >
                      <option value="1">ภาคเรียนที่ 1</option>
                      <option value="2">ภาคเรียนที่ 2</option>
                      <option value="3">ภาคฤดูร้อน</option>
                    </select>
                  </div>
                </div>

                <div>
                  <label className="text-xs font-medium text-muted-foreground mb-1 block">จำนวนนักเรียน</label>
                  <input
                    type="number"
                    value={editForm.studentCount}
                    onChange={(e) => setEditForm({ ...editForm, studentCount: parseInt(e.target.value) })}
                    className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-blue-400"
                  />
                </div>

                {editError && (
                  <div className="bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 rounded-lg p-3 flex items-start gap-2">
                    <AlertTriangle className="w-4 h-4 text-red-600 shrink-0 mt-0.5" />
                    <p className="text-xs text-red-700 dark:text-red-300">{editError}</p>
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
                  className="flex-1 bg-blue-600 hover:bg-blue-700 disabled:opacity-60"
                  onClick={handleUpdateCourse}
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
              <h2 className="text-lg font-bold text-foreground mb-2">ยืนยันการลบ</h2>
              <p className="text-sm text-muted-foreground mb-6">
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
                  onClick={handleDeleteCourse}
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
