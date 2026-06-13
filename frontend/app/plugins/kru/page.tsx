"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import {
  Plus,
  Search,
  GraduationCap,
  ArrowRight,
  X,
  BookOpen,
  BarChart3,
  FileText,
  Users,
  CheckCircle2,
  Building2,
  TrendingUp,
  School,
  Loader2,
  AlertTriangle,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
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
  plans: number;
  verifiedPlans: number;
  exams: number;
  scores: number;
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

// ── Traffic-light status helper ────────────────────────────────────────────
function getCourseStatus(course: Course): { label: string; color: string; bg: string } {
  const total = course.plans + course.exams + course.scores;
  const verified = course.verifiedPlans + course.exams + course.scores; // exams & scores count as verified if present
  if (total === 0) return { label: "ยังไม่มีข้อมูล", color: "text-gray-500", bg: "bg-gray-100" };
  if (verified === total) return { label: "ครบถ้วน", color: "text-emerald-600", bg: "bg-emerald-50" };
  if (verified >= total / 2) return { label: "กำลังดำเนินการ", color: "text-amber-600", bg: "bg-amber-50" };
  return { label: "เริ่มต้น", color: "text-red-600", bg: "bg-red-50" };
}


// ── Main Page ────────────────────────────────────────────────────────────────
export default function KRUPage() {
  const router = useRouter();
  const [searchQuery, setSearchQuery] = useState("");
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

  // Load courses from API
  useEffect(() => {
    async function load() {
      try {
        setCoursesLoading(true);
        const res = await kruApi.getAcademicContexts();
        const items = (res as any)?.data?.items || [];
        const mapped: Course[] = items.map((item: any) => ({
          id: item.id,
          name: item.name,
          subject: item.subject_area,
          grade: item.grade_level ? `ม.${item.grade_level - 6}` : "ม.1",
          year: item.academic_year || THIS_YEAR_BE,
          semester: item.semester || "1",
          studentCount: item.class_size || 0,
          plans: 0,
          verifiedPlans: 0,
          exams: 0,
          scores: 0,
          color: "#3b82f6",
        }));
        setCourses(mapped);
      } catch (err: any) {
        setCoursesError(err?.message || "โหลดข้อมูลไม่สำเร็จ");
      } finally {
        setCoursesLoading(false);
      }
    }
    load();
  }, []);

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
      // Refetch
      const res = await kruApi.getAcademicContexts();
      const items = (res as any)?.data?.items || [];
      const mapped: Course[] = items.map((item: any) => ({
        id: item.id,
        name: item.name,
        subject: item.subject_area,
        grade: item.grade_level ? `ม.${item.grade_level - 6}` : "ม.1",
        year: item.academic_year || THIS_YEAR_BE,
        semester: item.semester || "1",
        studentCount: item.class_size || 0,
        plans: 0,
        verifiedPlans: 0,
        exams: 0,
        scores: 0,
        color: "#3b82f6",
      }));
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

  return (
    <div className="min-h-screen bg-slate-50">
      <div className="max-w-7xl mx-auto px-5 py-6">
        {/* Title Row */}
            <div className="flex items-center justify-between mb-6">
              <div>
                <h1 className="text-2xl font-bold text-gray-900">จัดการวิชาเรียน</h1>
                <p className="text-sm text-gray-500 mt-1">
                  เลือกวิชาเรียนเพื่อจัดการข้อมูลแผนการสอน ข้อสอบ และคะแนน
                </p>
              </div>
            </div>

            {/* Search Bar */}
            <div className="bg-white rounded-2xl border shadow-sm p-4 mb-5">
              <div className="flex gap-3">
                <div className="relative flex-1">
                  <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
                  <input
                    type="text"
                    placeholder="ค้นหาวิชา, กลุ่มสาระ, ชั้น, ปีการศึกษา…"
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    className="w-full pl-10 pr-4 py-2.5 border rounded-xl text-sm bg-gray-50 focus:bg-white focus:ring-2 focus:ring-blue-400 transition-all"
                  />
                </div>
                <Button
                  onClick={() => setShowNewCourseModal(true)}
                  className="flex items-center gap-2 bg-blue-600 hover:bg-blue-700 text-white text-sm font-semibold px-5 py-2.5 rounded-xl transition-colors shrink-0"
                >
                  <Plus className="w-4 h-4" />
                  เปิดวิชาเรียนใหม่
                </Button>
              </div>
            </div>

            {/* Telemetry Counters */}
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-6">
              <Card className="bg-white border border-gray-200 shadow-sm">
                <CardContent className="p-5">
                  <div className="flex items-center gap-3">
                    <div className="w-12 h-12 bg-blue-50 rounded-xl flex items-center justify-center">
                      <Building2 className="w-6 h-6 text-blue-600" />
                    </div>
                    <div>
                      {coursesLoading ? (
                        <div className="h-8 w-16 bg-gray-200 rounded animate-pulse" />
                      ) : (
                        <p className="text-2xl font-bold text-gray-900">{courses.length}</p>
                      )}
                      <p className="text-xs text-gray-500">ห้องเรียนทั้งหมด</p>
                    </div>
                  </div>
                </CardContent>
              </Card>

              <Card className="bg-white border border-gray-200 shadow-sm">
                <CardContent className="p-5">
                  <div className="flex items-center gap-3">
                    <div className="w-12 h-12 bg-emerald-50 rounded-xl flex items-center justify-center">
                      <BookOpen className="w-6 h-6 text-emerald-600" />
                    </div>
                    <div>
                      {coursesLoading ? (
                        <div className="h-8 w-16 bg-gray-200 rounded animate-pulse" />
                      ) : (
                        <p className="text-2xl font-bold text-gray-900">{courses.length}</p>
                      )}
                      <p className="text-xs text-gray-500">วิชาเรียนทั้งหมด</p>
                    </div>
                  </div>
                </CardContent>
              </Card>

              <Card className="bg-white border border-gray-200 shadow-sm">
                <CardContent className="p-5">
                  <div className="flex items-center gap-3">
                    <div className="w-12 h-12 bg-purple-50 rounded-xl flex items-center justify-center">
                      <TrendingUp className="w-6 h-6 text-purple-600" />
                    </div>
                    <div>
                      {coursesLoading ? (
                        <div className="h-8 w-16 bg-gray-200 rounded animate-pulse" />
                      ) : (
                        <p className="text-2xl font-bold text-gray-900">
                          {courses.reduce((sum: number, c: Course) => sum + c.studentCount, 0)}
                        </p>
                      )}
                      <p className="text-xs text-gray-500">นักเรียน SRO</p>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </div>

            {coursesError && (
              <div className="mb-6 flex items-center gap-2 py-4 px-4 bg-red-50 border border-red-200 rounded-xl text-red-700 text-sm">
                <AlertTriangle className="w-4 h-4 shrink-0" />
                {coursesError}
              </div>
            )}

            {/* OBEC Curriculum Tools */}
            <div className="mb-6">
              <h2 className="text-sm font-semibold text-gray-500 mb-3 uppercase tracking-wider">เครื่องมือหลักสูตร OBEC</h2>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div
                  onClick={() => router.push("/plugins/kru/curriculum-auditor")}
                  className="bg-white border border-gray-200 rounded-xl p-4 cursor-pointer hover:shadow-md hover:border-blue-300 transition-all group"
                >
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 bg-blue-50 rounded-lg flex items-center justify-center shrink-0 group-hover:bg-blue-100 transition-colors">
                      <BookOpen className="w-5 h-5 text-blue-600" />
                    </div>
                    <div>
                      <h3 className="text-sm font-semibold text-gray-800">ตรวจสอบหลักสูตร</h3>
                      <p className="text-xs text-gray-400">ดูตัวชี้วัด OBEC ตามสาระและชั้น</p>
                    </div>
                    <ArrowRight className="w-4 h-4 text-gray-300 ml-auto group-hover:text-blue-500 group-hover:translate-x-1 transition-all" />
                  </div>
                </div>

                <div
                  onClick={() => router.push("/plugins/kru/exam-analyzer")}
                  className="bg-white border border-gray-200 rounded-xl p-4 cursor-pointer hover:shadow-md hover:border-violet-300 transition-all group"
                >
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 bg-violet-50 rounded-lg flex items-center justify-center shrink-0 group-hover:bg-violet-100 transition-colors">
                      <BarChart3 className="w-5 h-5 text-violet-600" />
                    </div>
                    <div>
                      <h3 className="text-sm font-semibold text-gray-800">วิเคราะห์ข้อสอบ</h3>
                      <p className="text-xs text-gray-400">AI ตรวจความครอบคลุมตัวชี้วัด</p>
                    </div>
                    <ArrowRight className="w-4 h-4 text-gray-300 ml-auto group-hover:text-violet-500 group-hover:translate-x-1 transition-all" />
                  </div>
                </div>

                <div
                  onClick={() => router.push("/plugins/kru/gradebook")}
                  className="bg-white border border-gray-200 rounded-xl p-4 cursor-pointer hover:shadow-md hover:border-teal-300 transition-all group"
                >
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 bg-teal-50 rounded-lg flex items-center justify-center shrink-0 group-hover:bg-teal-100 transition-colors">
                      <GraduationCap className="w-5 h-5 text-teal-600" />
                    </div>
                    <div>
                      <h3 className="text-sm font-semibold text-gray-800">สมุดคะแนน</h3>
                      <p className="text-xs text-gray-400">คะแนนตามตัวชี้วัดรายนักเรียน</p>
                    </div>
                    <ArrowRight className="w-4 h-4 text-gray-300 ml-auto group-hover:text-teal-500 group-hover:translate-x-1 transition-all" />
                  </div>
                </div>
              </div>
            </div>

            {/* Main Action Cards (3-Column Layout) */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">

              {/* Card 1: จัดการห้องเรียนและรายชื่อนักเรียน */}
              <div
                onClick={() => router.push("/plugins/kru/students")}
                className="bg-gradient-to-br from-indigo-500 to-purple-600 rounded-2xl p-6 cursor-pointer hover:shadow-xl transition-all group"
              >
                <div className="flex flex-col h-full">
                  <div className="w-16 h-16 bg-white/20 backdrop-blur-sm rounded-2xl flex items-center justify-center mb-4 group-hover:scale-110 transition-transform">
                    <Users className="w-8 h-8 text-white" />
                  </div>
                  <h3 className="text-xl font-bold text-white mb-2">จัดการห้องเรียน</h3>
                  <p className="text-sm text-indigo-100 mb-4">และรายชื่อนักเรียน</p>
                  <div className="mt-auto">
                    <div className="flex items-center gap-2 text-xs text-white/80">
                      <span className="bg-white/20 px-2 py-1 rounded-lg">{courses.length} ห้องเรียน</span>
                      <span className="bg-white/20 px-2 py-1 rounded-lg">
                        {courses.reduce((sum: number, c: Course) => sum + c.studentCount, 0)} นักเรียน
                      </span>
                    </div>
                    <div className="mt-4 flex items-center text-white text-sm font-medium">
                      <span>จัดการ Identity Gate</span>
                      <ArrowRight className="w-4 h-4 ml-auto group-hover:translate-x-1 transition-transform" />
                    </div>
                  </div>
                </div>
              </div>

              {/* Card 2: จัดการวิชาเรียน */}
              <div
                onClick={() => router.push("/plugins/kru/courses")}
                className="bg-gradient-to-br from-blue-500 to-cyan-600 rounded-2xl p-6 cursor-pointer hover:shadow-xl transition-all group"
              >
                <div className="flex flex-col h-full">
                  <div className="w-16 h-16 bg-white/20 backdrop-blur-sm rounded-2xl flex items-center justify-center mb-4 group-hover:scale-110 transition-transform">
                    <School className="w-8 h-8 text-white" />
                  </div>
                  <h3 className="text-xl font-bold text-white mb-2">จัดการวิชาเรียน</h3>
                  <p className="text-sm text-blue-100 mb-4">แผนการสอน ข้อสอบ คะแนน</p>
                  <div className="mt-auto">
                    <div className="flex items-center gap-2 text-xs text-white/80">
                      <span className="bg-white/20 px-2 py-1 rounded-lg">{courses.length} วิชาเรียน</span>
                      <span className="bg-white/20 px-2 py-1 rounded-lg">ครบถ้วน {courses.filter((c: Course) => getCourseStatus(c).label === "ครบถ้วน").length}/{courses.length}</span>
                    </div>
                    <div className="mt-4 flex items-center text-white text-sm font-medium">
                      <span>จัดการ Course Assets</span>
                      <ArrowRight className="w-4 h-4 ml-auto group-hover:translate-x-1 transition-transform" />
                    </div>
                  </div>
                </div>
              </div>

              {/* Card 3: ศูนย์วิเคราะห์ผลการเรียน */}
              <div
                onClick={() => router.push("/plugins/kru/analytics")}
                className="bg-gradient-to-br from-emerald-500 to-teal-600 rounded-2xl p-6 cursor-pointer hover:shadow-xl transition-all group"
              >
                <div className="flex flex-col h-full">
                  <div className="w-16 h-16 bg-white/20 backdrop-blur-sm rounded-2xl flex items-center justify-center mb-4 group-hover:scale-110 transition-transform">
                    <BarChart3 className="w-8 h-8 text-white" />
                  </div>
                  <h3 className="text-xl font-bold text-white mb-2">ศูนย์วิเคราะห์ผลการเรียน</h3>
                  <p className="text-sm text-emerald-100 mb-4">SRO Analytics Dashboard</p>
                  <div className="mt-auto">
                    <div className="flex items-center gap-2 text-xs text-white/80">
                      <span className="bg-white/20 px-2 py-1 rounded-lg">แผนการสอน</span>
                      <span className="bg-white/20 px-2 py-1 rounded-lg">ข้อสอบ</span>
                      <span className="bg-white/20 px-2 py-1 rounded-lg">พฤติกรรม</span>
                    </div>
                    <div className="mt-4 flex items-center text-white text-sm font-medium">
                      <span>ดูรายงานวิเคราะห์</span>
                      <ArrowRight className="w-4 h-4 ml-auto group-hover:translate-x-1 transition-transform" />
                    </div>
                  </div>
                </div>
              </div>

            </div>
      </div>

      {/* New Course Modal */}
      {showNewCourseModal && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <Card className="w-full max-w-lg">
            <div className="p-6">
              <div className="flex items-center justify-between mb-6">
                <h2 className="text-lg font-bold text-gray-900">เปิดวิชาเรียนใหม่</h2>
                <button
                  onClick={() => setShowNewCourseModal(false)}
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
                    value={newCourse.name}
                    onChange={(e) => setNewCourse({ ...newCourse, name: e.target.value })}
                    placeholder="เช่น คณิตศาสตร์ ม.1"
                    className="w-full border rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-blue-400"
                  />
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="text-xs font-medium text-gray-600 mb-1 block">กลุ่มสาระ</label>
                    <select
                      value={newCourse.subject}
                      onChange={(e) => setNewCourse({ ...newCourse, subject: e.target.value })}
                      className="w-full border rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-blue-400"
                    >
                      {Object.entries(SUBJECT_TH).map(([key, value]) => (
                        <option key={key} value={key}>{value}</option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="text-xs font-medium text-gray-600 mb-1 block">ชั้น</label>
                    <select
                      value={newCourse.grade}
                      onChange={(e) => setNewCourse({ ...newCourse, grade: e.target.value })}
                      className="w-full border rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-blue-400"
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
                      value={newCourse.year}
                      onChange={(e) => setNewCourse({ ...newCourse, year: e.target.value })}
                      className="w-full border rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-blue-400"
                    >
                      {YEAR_OPTIONS.map((y) => (
                        <option key={y} value={y}>{y}</option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="text-xs font-medium text-gray-600 mb-1 block">ภาคเรียน</label>
                    <select
                      value={newCourse.semester}
                      onChange={(e) => setNewCourse({ ...newCourse, semester: e.target.value })}
                      className="w-full border rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-blue-400"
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
                    value={newCourse.studentCount}
                    onChange={(e) => setNewCourse({ ...newCourse, studentCount: parseInt(e.target.value) })}
                    className="w-full border rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-blue-400"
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
    </div>
  );
}
