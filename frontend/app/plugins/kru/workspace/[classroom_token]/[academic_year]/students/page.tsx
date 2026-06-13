"use client";

import { useState, useEffect, Suspense, useMemo } from "react";
import { useParams, useRouter } from "next/navigation";
import {
  GraduationCap,
  ArrowLeft,
  Users,
  CheckCircle,
  Shield,
  AlertTriangle,
} from "lucide-react";
import { StudentUpload } from "@/components/students/student-upload";
import {
  getMappingsByClassroom,
  StudentMapping,
} from "@/lib/lookup-matrix";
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

  const [uploadDone, setUploadDone] = useState(false);
  const [mappings, setMappings] = useState<StudentMapping[]>([]);
  const [loadingMappings, setLoadingMappings] = useState(true);

  useEffect(() => {
    async function load() {
      try {
        const data = await getMappingsByClassroom(classroom, academicYear);
        setMappings(data);
      } catch {
        setMappings([]);
      } finally {
        setLoadingMappings(false);
      }
    }
    load();
  }, [classroom, academicYear, uploadDone]);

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
            onClick={() =>
              router.push(`/plugins/kru/workspace?course=${course.id}`)
            }
            className="bg-white/20 hover:bg-white/30 text-white text-xs font-semibold px-4 py-2 rounded-lg flex items-center gap-1.5 transition-all hover:scale-105 active:scale-95"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            กลับสู่ห้องทำงาน
          </button>
        </div>

        {/* ── Page Title ── */}
        <div className="flex items-center gap-2 mb-4">
          <Users className="w-5 h-5 text-indigo-600" />
          <h1 className="text-lg font-bold text-gray-900">
            จัดการรายชื่อนักเรียน
          </h1>
          {uploadDone && (
            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-emerald-100 text-emerald-700 border border-emerald-200 ml-auto">
              <CheckCircle className="w-3 h-3" /> อัปโหลดแล้ว
            </span>
          )}
        </div>

        {/* ── Student Upload Component ── */}
        <StudentUpload
          classroom={classroom}
          academicYear={academicYear}
          gradeLevel={gradeLevel}
          subjectCode={subjectCode}
          onUploadComplete={() => setUploadDone(true)}
        />

        {/* ── Student List Table ── */}
        <div className="mt-6 bg-white border border-gray-200 rounded-2xl p-5 shadow-sm">
          <div className="flex items-center gap-2 mb-4">
            <Shield className="w-4 h-4 text-indigo-500" />
            <p className="text-sm font-bold text-gray-700">
              รายชื่อนักเรียนในระบบ (ดึงจากเครื่องนี้)
            </p>
          </div>

          {loadingMappings ? (
            <div className="text-sm text-gray-400 text-center py-8">
              กำลังโหลดข้อมูล...
            </div>
          ) : mappings.length === 0 ? (
            <div className="text-center py-8">
              <Users className="w-8 h-8 text-gray-300 mx-auto mb-2" />
              <p className="text-sm text-gray-500">
                ยังไม่มีข้อมูลนักเรียนในระบบ
              </p>
              <p className="text-xs text-gray-400 mt-1">
                อัปโหลดไฟล์ CSV เพื่อสร้างรหัสอนิรนาม
              </p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-gray-200 text-left text-xs text-gray-500 uppercase">
                    <th className="py-2 px-3 font-medium">ชื่อจริง</th>
                    <th className="py-2 px-3 font-medium">รหัสอนิรนาม (Token)</th>
                    <th className="py-2 px-3 font-medium">ห้องเรียน</th>
                    <th className="py-2 px-3 font-medium">ปีการศึกษา</th>
                  </tr>
                </thead>
                <tbody>
                  {mappings.map((m) => (
                    <tr
                      key={m.compositeToken}
                      className="border-b border-gray-100 hover:bg-gray-50"
                    >
                      <td className="py-2.5 px-3 font-medium text-gray-800">
                        {m.realName}
                      </td>
                      <td className="py-2.5 px-3 font-mono text-xs text-indigo-600">
                        {m.compositeToken}
                      </td>
                      <td className="py-2.5 px-3 text-gray-500">{m.classroom}</td>
                      <td className="py-2.5 px-3 text-gray-500">
                        {m.academicYear}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          <div className="mt-4 flex items-start gap-2 text-xs text-amber-600 bg-amber-50 p-3 rounded-lg">
            <AlertTriangle className="h-4 w-4 mt-0.5 shrink-0" />
            <p>
              ข้อมูลชื่อนักเรียนจริงถูกเข้ารหัสและเก็บไว้ในเครื่องนี้เท่านั้น (localStorage / IndexedDB)
              หากสลับเครื่องหรือล้าง Cache ต้องอัปโหลดไฟล์ CSV อีกครั้ง
            </p>
          </div>
        </div>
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
