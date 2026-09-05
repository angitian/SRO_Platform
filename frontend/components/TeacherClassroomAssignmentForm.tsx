"use client";

import { useState, useEffect } from "react";
import { postgresApi } from "@/lib/api";
import { SearchableSelect, type SearchableOption } from "@/components/admin/searchable-select";

interface TeacherListItem {
  id: string;
  full_name: string;
  email: string;
  school_name: string | null;
}

export function TeacherClassroomAssignmentForm() {
  const [teacherId, setTeacherId] = useState("");
  const [classroom, setClassroom] = useState("");
  const [gradeLevel, setGradeLevel] = useState("");
  const [academicYear, setAcademicYear] = useState("2567");
  const [semester, setSemester] = useState("1");
  const [isPrimary, setIsPrimary] = useState(false);
  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState("");
  const [error, setError] = useState("");

  const [teachers, setTeachers] = useState<TeacherListItem[]>([]);
  const [teachersLoading, setTeachersLoading] = useState(true);

  useEffect(() => {
    let mounted = true;
    (async () => {
      try {
        const res = await postgresApi.get("/admin/teachers");
        if (mounted) setTeachers(res.data);
      } catch (err) {
        console.error("Failed to fetch teachers:", err);
      } finally {
        if (mounted) setTeachersLoading(false);
      }
    })();
    return () => { mounted = false; };
  }, []);

  const teacherOptions: SearchableOption[] = teachers.map((t) => ({
    value: t.id,
    label: t.full_name,
    subLabel: t.email + (t.school_name ? ` — ${t.school_name}` : ""),
  }));

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSuccess("");

    if (!teacherId || !classroom || !gradeLevel || !academicYear) {
      setError("กรุณากรอกข้อมูลให้ครบถ้วน");
      return;
    }

    try {
      setLoading(true);
      await postgresApi.post("/admin/teacher-classroom-assignments", {
        teacher_id: teacherId,
        classroom,
        grade_level: parseInt(gradeLevel),
        academic_year: academicYear,
        semester,
        is_primary: isPrimary,
      });
      setSuccess("กำหนดครู → ห้องเรียน สำเร็จ");
      setTeacherId("");
      setClassroom("");
      setGradeLevel("");
      setIsPrimary(false);
    } catch (err: any) {
      setError(err.response?.data?.detail || "ไม่สามารถกำหนดได้");
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 rounded-lg p-3 text-sm">
          {error}
        </div>
      )}
      {success && (
        <div className="bg-emerald-50 border border-emerald-200 text-emerald-700 rounded-lg p-3 text-sm">
          {success}
        </div>
      )}

      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">ครู</label>
        <SearchableSelect
          options={teacherOptions}
          value={teacherId}
          onChange={setTeacherId}
          placeholder="เลือกครู (ค้นหาด้วยชื่อ / email)"
          loading={teachersLoading}
          emptyText="ไม่พบครู"
          ariaLabel="เลือกครู"
        />
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">ห้องเรียน</label>
          <input
            type="text"
            value={classroom}
            onChange={(e) => setClassroom(e.target.value)}
            className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-300 outline-none"
            placeholder="ม.1/1"
            required
          />
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">ระดับชั้น (ตัวเลข)</label>
          <input
            type="number"
            value={gradeLevel}
            onChange={(e) => setGradeLevel(e.target.value)}
            className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-300 outline-none"
            placeholder="1"
            required
          />
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">ปีการศึกษา</label>
          <input
            type="text"
            value={academicYear}
            onChange={(e) => setAcademicYear(e.target.value)}
            className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-300 outline-none"
            placeholder="2567"
            required
          />
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">ภาคเรียน</label>
          <select
            value={semester}
            onChange={(e) => setSemester(e.target.value)}
            className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-300 outline-none bg-white"
          >
            <option value="1">1</option>
            <option value="2">2</option>
          </select>
        </div>
      </div>

      <label className="flex items-center gap-2 cursor-pointer">
        <input
          type="checkbox"
          checked={isPrimary}
          onChange={(e) => setIsPrimary(e.target.checked)}
          className="w-4 h-4 accent-indigo-600 rounded"
        />
        <span className="text-sm text-gray-700">ครูประจำชั้น (Primary)</span>
      </label>

      <div className="flex justify-end">
        <button
          type="submit"
          disabled={loading}
          className="px-6 bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-700 hover:to-purple-700 text-white font-semibold text-sm py-2.5 rounded-xl flex items-center justify-center gap-2 transition-all disabled:opacity-60"
        >
          {loading ? (
            <>
              <span className="animate-spin inline-block w-4 h-4 border-2 border-white border-t-transparent rounded-full" />
              กำลังบันทึก...
            </>
          ) : (
            "กำหนดครู → ห้องเรียน"
          )}
        </button>
      </div>
    </form>
  );
}
