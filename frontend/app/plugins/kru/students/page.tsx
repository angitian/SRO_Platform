"use client";

import { useState, useEffect, useMemo } from "react";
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
  Upload,
  FileSpreadsheet,
} from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { kruApi } from "@/lib/kru-api";
import { keyring } from "@/lib/keyring";
import { postgresApi } from "@/lib/api";
import { importAesKey, aesGcmEncrypt } from "@/lib/encryption";
import { generateMasterToken, generateCompositeToken } from "@/lib/token-generator";
import { saveMappings, StudentMapping } from "@/lib/lookup-matrix";
import type { BulkStudentItem } from "@/lib/kru-api";

// ── Types ──────────────────────────────────────────────────────────────────
interface Course {
  id: string;
  name: string;
  grade: string;
  year: string;
  semester: string;
  studentCount: number;
  color: string;
  source: "classroom" | "academic_context";
}

// ── Helpers ────────────────────────────────────────────────────────────────
const THIS_YEAR_BE = (new Date().getFullYear() + 543).toString();
const YEAR_OPTIONS = Array.from({ length: 5 }, (_, i) =>
  (parseInt(THIS_YEAR_BE) - i).toString()
);

// Thai grade label → unified level integer (1–15)
const GRADE_TO_LEVEL: Record<string, number> = {
  "อ.1": 1, "อ.2": 2, "อ.3": 3,
  "ป.1": 4, "ป.2": 5, "ป.3": 6, "ป.4": 7, "ป.5": 8, "ป.6": 9,
  "ม.1": 10, "ม.2": 11, "ม.3": 12, "ม.4": 13, "ม.5": 14, "ม.6": 15,
};

// Unified level integer → Thai grade label
const LEVEL_TO_GRADE: Record<number, string> = {
  1: "อ.1", 2: "อ.2", 3: "อ.3",
  4: "ป.1", 5: "ป.2", 6: "ป.3", 7: "ป.4", 8: "ป.5", 9: "ป.6",
  10: "ม.1", 11: "ม.2", 12: "ม.3", 13: "ม.4", 14: "ม.5", 15: "ม.6",
};

/** Parse Thai grade + room number + year from filename */
function parseFilename(filename: string) {
  const base = filename.replace(/\.[^/.]+$/, "");
  const gradeMatch = base.match(/([อปม]\.\d+)(?:[\/_](\d+))?/);
  const yearMatch = base.match(/(25\d{2})/);
  return {
    grade: gradeMatch ? gradeMatch[1] : null,
    room: gradeMatch ? gradeMatch[2] : null,
    year: yearMatch ? yearMatch[1] : null,
  };
}

/** Count data rows in a CSV string, filtering blank lines and optional header */
function countCSVRows(content: string): { count: number; hasHeader: boolean } {
  const lines = content.split("\n").filter((l) => l.trim() !== "");
  if (lines.length === 0) return { count: 0, hasHeader: false };
  const first = lines[0]?.trim().toLowerCase() || "";
  const hasHeader =
    first.includes("student_id") ||
    first.includes("รหัส") ||
    first.includes("เลขที่") ||
    first.includes("name") ||
    first.includes("ชื่อ");
  const count = hasHeader ? Math.max(0, lines.length - 1) : lines.length;
  return { count, hasHeader };
}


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
    grade: "ม.1",
    year: THIS_YEAR_BE,
    semester: "1",
    studentCount: 35,
  });

  // CSV state
  const [csvFile, setCsvFile] = useState<File | null>(null);
  const [csvParsedCount, setCsvParsedCount] = useState(0);
  const [csvDragging, setCsvDragging] = useState(false);

  // Bulk mode state
  const [isBulkMode, setIsBulkMode] = useState(false);
  const [bulkRooms, setBulkRooms] = useState<Array<{
    name: string;
    grade: string;
    studentCount: number;
    students: Array<{ studentId: string; nationalId: string; fullName: string }>;
  }>>([]);
  const [bulkProgress, setBulkProgress] = useState<string | null>(null);

  // Encryption key state
  const [teacherId, setTeacherId] = useState<string | null>(null);
  // P16-audit (C3.12/C3.13): surface teacher-profile and import failures.
  const [teacherProfileError, setTeacherProfileError] = useState<string | null>(null);
  const [importError, setImportError] = useState<string | null>(null);
  const hasKey = useMemo(() => {
    if (!teacherId) return false;
    return keyring.hasKeys(teacherId);
  }, [teacherId]);

  // Load teacher profile to get real teacher ID
  useEffect(() => {
    async function fetchProfile() {
      setTeacherProfileError(null);
      try {
        const res = await postgresApi.post("/kru/teacher-profile");
        if (res.data?.id) {
          setTeacherId(res.data.id);
        }
      } catch (err: any) {
        console.error("Failed to load teacher profile:", err);
        setTeacherProfileError(
          err?.response?.data?.detail || err?.message || "โหลดข้อมูลโปรไฟล์ครูไม่สำเร็จ — การเข้ารหัส/ถอดรหัสจะไม่ทำงาน"
        );
      }
    }
    fetchProfile();
  }, []);

  // Post-create nudge banner
  const [postCreateBanner, setPostCreateBanner] = useState<{
    name: string;
    needsKey: boolean;
  } | null>(null);

  // Edit / Delete state
  const [showEditModal, setShowEditModal] = useState(false);
  const [editing, setEditing] = useState(false);
  const [editError, setEditError] = useState<string | null>(null);
  const [editForm, setEditForm] = useState({
    id: "",
    name: "",
    grade: "ม.1",
    year: THIS_YEAR_BE,
    semester: "1",
    studentCount: 35,
  });

  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState<Course | null>(null);

  // Load classrooms (fallback to academic contexts for cards)
  useEffect(() => {
    async function load() {
      try {
        setClassroomsLoading(true);
        let items: any[] = [];
        let itemSource: "classroom" | "academic_context" = "classroom";
        try {
          const res = await kruApi.getClassrooms();
          items = (res as any)?.data?.items || [];
        } catch {
          // ignore — will fallback to academic contexts
        }

        // Fallback to academic contexts if no Classroom records exist
        if (items.length === 0) {
          const acRes = await kruApi.getAcademicContexts();
          items = (acRes as any)?.data?.items || [];
          itemSource = "academic_context";
        }

        const colors = ["#3b82f6", "#10b981", "#f59e0b", "#8b5cf6", "#ef4444", "#06b6d4"];
        const mapped: Course[] = items.map((item: any, idx: number) => ({
          id: item.id,
          name: item.name,
          grade: item.grade_level
            ? LEVEL_TO_GRADE[item.grade_level] || `ม.${item.grade_level - 6}`
            : (item.grade ? item.grade : "ม.1"),
          year: item.academic_year || THIS_YEAR_BE,
          semester: item.semester || "1",
          studentCount: item.student_count ?? item.class_size ?? 0,
          color: colors[idx % colors.length] || "#3b82f6",
          source: itemSource,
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

  // hasKey is dynamically updated via useMemo when teacherId loads

  const handleSelectCourse = (course: Course) => {
    router.push(`/plugins/kru/workspace/${course.id}/${course.year}/students`);
  };

  // ── CSV handling ───────────────────────────────────────────────────────────
  const handleCSVSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) processCSVFile(file);
  };

  const handleCSVDrop = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setCsvDragging(false);
    const file = e.dataTransfer.files?.[0];
    if (file && (file.type === "text/csv" || file.name.endsWith(".csv"))) {
      processCSVFile(file);
    }
  };

  const downloadTemplate = (type: "single" | "multi" = "single") => {
    const header = type === "multi"
      ? "classroom,student_id,national_id,full_name"
      : "student_id,national_id,full_name";
    const rows = type === "multi"
      ? "\nม.1/1,10001,1234567890101,สมชาย ใจดี\nม.1/1,10002,1234567890102,สมหญิง รักเรียน\nม.1/2,10003,1234567890103,ประเสริฐ มั่นคง"
      : "\n10001,1234567890101,สมชาย ใจดี\n10002,1234567890102,สมหญิง รักเรียน";
    const blob = new Blob(["\uFEFF" + header + rows], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = type === "multi" ? "student-template-multi.csv" : "student-template.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  const processCSVFile = async (file: File) => {
    setCsvFile(file);
    setCreateError(null);
    const content = await file.text();
    const { count } = countCSVRows(content);
    setCsvParsedCount(count);

    const lines = content.split("\n").filter((l) => l.trim() !== "");
    if (lines.length === 0) return;

    // Parse header
    const header = (lines[0] || "").toLowerCase().split(",").map((h) => h.trim());
    const hasClassroomCol = header.includes("classroom") || header.includes("ห้อง") || header.includes("room");

    if (hasClassroomCol) {
      // ── Bulk mode ──
      const roomIdx = header.findIndex((h) => h.includes("classroom") || h.includes("ห้อง") || h.includes("room"));
      const sidIdx = header.findIndex((h) => h.includes("student_id") || h.includes("รหัส"));
      const nidIdx = header.findIndex((h) => h.includes("national") || h.includes("เลข"));
      const nameIdx = header.findIndex((h) => h.includes("full_name") || h.includes("ชื่อ") || h.includes("name"));

      const groups: Record<string, Array<{ studentId: string; nationalId: string; fullName: string }>> = {};
      for (let i = 1; i < lines.length; i++) {
        const line = lines[i] || "";
        const parts = line.split(",");
        if (parts.length < 3) continue;
        const roomName = roomIdx >= 0 ? (parts[roomIdx] || "").trim() || "ไม่ระบุห้อง" : "ไม่ระบุห้อง";
        const sId = sidIdx >= 0 ? (parts[sidIdx] || "").trim() : (parts[0] || "").trim();
        const nId = nidIdx >= 0 ? (parts[nidIdx] || "").trim() : ((parts[1] || "0").trim() || "0");
        const name = nameIdx >= 0 ? (parts[nameIdx] || "").trim() : ((parts[2] || "").trim() || "");
        if (sId && name) {
          if (!groups[roomName]) groups[roomName] = [];
          groups[roomName].push({ studentId: sId, nationalId: nId, fullName: name });
        }
      }

      // Extract grade hint from first room name (e.g. "ม.1/1" → "ม.1")
      const firstRoom = Object.keys(groups)[0] || "";
      const gradeHint = firstRoom.match(/^([อปม]\.\d+)/)?.[1] || null;

      const rooms = Object.entries(groups).map(([name, students]) => ({
        name,
        grade: gradeHint || "ม.1",
        studentCount: students.length,
        students,
      }));

      setIsBulkMode(true);
      setBulkRooms(rooms);
      setNewClassroom((prev) => ({
        ...prev,
        year: parseFilename(file.name).year || prev.year,
        grade: (gradeHint && GRADE_TO_LEVEL[gradeHint]) ? gradeHint : prev.grade,
      }));
    } else {
      // ── Single mode ──
      setIsBulkMode(false);
      setBulkRooms([]);
      setNewClassroom((prev) => ({ ...prev, studentCount: count }));
      const hints = parseFilename(file.name);
      setNewClassroom((prev) => ({
        ...prev,
        grade: hints.grade && GRADE_TO_LEVEL[hints.grade] ? hints.grade : prev.grade,
        year: hints.year || prev.year,
      }));
    }
  };

  // ── Helper: encrypt + dual-save for one room ───────────────────────────────
  async function encryptAndSaveStudents(
    classroomId: string,
    students: Array<{ studentId: string; nationalId: string; fullName: string }>,
    gradeLevel: number,
    classroomName: string,
    academicYear: string
  ) {
    if (!teacherId) throw new Error("Teacher profile not found");
    const stored = keyring.getLatestKey(teacherId);
    if (!stored) throw new Error("Teacher key not found");
    const cryptoKey = await importAesKey(stored.key);

    const mappings: StudentMapping[] = [];
    const bulkItems: BulkStudentItem[] = [];

    for (const s of students) {
      const masterToken = generateMasterToken(s.studentId, s.nationalId);
      const compositeToken = generateCompositeToken(
        masterToken, gradeLevel, classroomName, academicYear, "GEN"
      );
      const encName = await aesGcmEncrypt(s.fullName, cryptoKey);
      const encId = await aesGcmEncrypt(s.studentId, cryptoKey);

      mappings.push({
        compositeToken, realName: s.fullName, masterToken,
        gradeLevel, classroom: classroomName, academicYear,
        subjectCode: "GEN", timestamp: Date.now(),
      });
      bulkItems.push({
        anonymized_id: compositeToken,
        encrypted_name: encName,
        encrypted_student_id: encId,
        classroom_id: classroomId,
        encryption_key_version: stored.version,
      });
    }

    await Promise.all([
      saveMappings(mappings),
      kruApi.bulkCreateStudents({ items: bulkItems }),
    ]);
  }

  // ── Create classroom (single or bulk) ──────────────────────────────────────
  const handleCreateClassroom = async () => {
    setCreateError(null);
    if (isBulkMode) {
      if (bulkRooms.length === 0) {
        setCreateError("ไม่พบข้อมูลห้องเรียนในไฟล์ CSV");
        return;
      }
    } else if (!newClassroom.name.trim()) {
      setCreateError("กรุณาระบุชื่อห้องเรียน");
      return;
    }

    setCreating(true);
    setBulkProgress(null);
    try {
      if (isBulkMode && bulkRooms.length > 0) {
        // ── Bulk mode: create each room + encrypt students ──
        const academicYear = newClassroom.year;
        const semester = newClassroom.semester;

        for (let i = 0; i < bulkRooms.length; i++) {
          const room = bulkRooms[i];
          if (!room) continue;
          setBulkProgress(`กำลังสร้าง ${i + 1}/${bulkRooms.length} — ${room.name}…`);

          const gradeLevel = GRADE_TO_LEVEL[room.grade] || 10;
          const created = await kruApi.createClassroom({
            name: room.name,
            grade_level: gradeLevel,
            semester,
            academic_year: academicYear,
            class_size: room.studentCount,
          });
          const classroomId = (created as any)?.data?.id;

          if (classroomId && hasKey) {
            try {
              await encryptAndSaveStudents(
                classroomId,
                room.students,
                gradeLevel,
                room.name,
                academicYear
              );
            } catch (err: any) {
              console.error(`Student import failed for ${room.name}:`, err);
              // P16-audit (C3.13): surface import failure so the user knows
              // the classroom was created but students weren't imported.
              setImportError(
                `นำเข้านักเรียนไม่สำเร็จสำหรับห้อง ${room.name}: ${err?.response?.data?.detail || err?.message || "ข้อผิดพลาด"}`
              );
            }
          }
        }

        setBulkProgress(null);
        setPostCreateBanner({
          name: `${bulkRooms.length} ห้องเรียน`,
          needsKey: !hasKey,
        });
      } else {
        // ── Single mode ──
        const gradeLevel = GRADE_TO_LEVEL[newClassroom.grade] || 10;
        const created = await kruApi.createClassroom({
          name: newClassroom.name,
          grade_level: gradeLevel,
          semester: newClassroom.semester,
          academic_year: newClassroom.year,
          class_size: newClassroom.studentCount,
        });
        const classroomId = (created as any)?.data?.id;

        if (csvFile && classroomId && hasKey) {
          const content = await csvFile.text();
          const lines = content.split("\n").filter((l) => l.trim() !== "");
          const startIdx =
            lines[0]?.includes("student_id") || lines[0]?.includes("รหัส") ? 1 : 0;
          const students: Array<{ studentId: string; nationalId: string; fullName: string }> = [];
          for (let i = startIdx; i < lines.length; i++) {
            const parts = lines[i]?.split(",");
            if (parts && parts.length >= 3) {
              const sId = parts[0]?.trim();
              const nId = parts[1]?.trim();
              const name = parts[2]?.trim();
              if (sId && nId && name) students.push({ studentId: sId, nationalId: nId, fullName: name });
            }
          }
          await encryptAndSaveStudents(
            classroomId,
            students,
            gradeLevel,
            newClassroom.name,
            newClassroom.year
          );
        }

        setPostCreateBanner({
          name: newClassroom.name || "ห้องเรียนใหม่",
          needsKey: !hasKey,
        });
      }

      // Refetch list
      const res = await kruApi.getClassrooms();
      const items = (res as any)?.data?.items || [];
      const colors = ["#3b82f6", "#10b981", "#f59e0b", "#8b5cf6", "#ef4444", "#06b6d4"];
      const mapped: Course[] = items.map((item: any, idx: number) => ({
        id: item.id,
        name: item.name,
        grade: LEVEL_TO_GRADE[item.grade_level] || "ม.1",
        year: item.academic_year || THIS_YEAR_BE,
        semester: item.semester || "1",
        studentCount: item.student_count ?? item.class_size ?? 0,
        color: colors[idx % colors.length],
        source: "classroom" as const,
      }));
      setClassrooms(mapped);
      setShowNewClassroomModal(false);
      setCsvFile(null);
      setCsvParsedCount(0);
      setIsBulkMode(false);
      setBulkRooms([]);
      setBulkProgress(null);
      setNewClassroom({
        name: "",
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

  const handleCreateEmptyClassroom = async () => {
    setCsvFile(null);
    setCsvParsedCount(0);
    setIsBulkMode(false);
    setBulkRooms([]);
    await handleCreateClassroom();
  };

  const handleOpenEdit = (course: Course) => {
    setEditForm({
      id: course.id,
      name: course.name,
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
      setEditError("กรุณาระบุชื่อห้องเรียน");
      return;
    }
    setEditing(true);
    try {
      const gradeLevel = GRADE_TO_LEVEL[editForm.grade] || 10;
      await kruApi.updateClassroom(editForm.id, {
        name: editForm.name,
        grade_level: gradeLevel,
        semester: editForm.semester,
        academic_year: editForm.year,
        class_size: editForm.studentCount,
      });
      // Refetch
      const res = await kruApi.getClassrooms();
      const items = (res as any)?.data?.items || [];
      const colors = ["#3b82f6", "#10b981", "#f59e0b", "#8b5cf6", "#ef4444", "#06b6d4"];
      const mapped: Course[] = items.map((item: any, idx: number) => ({
        id: item.id,
        name: item.name,
        grade: LEVEL_TO_GRADE[item.grade_level] || "ม.1",
        year: item.academic_year || THIS_YEAR_BE,
        semester: item.semester || "1",
        studentCount: item.student_count ?? item.class_size ?? 0,
        color: colors[idx % colors.length] || "#3b82f6",
        source: "classroom" as const,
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
      if (deleteTarget.source === "academic_context") {
        await kruApi.deleteAcademicContext(deleteTarget.id);
      } else {
        await kruApi.deleteClassroom(deleteTarget.id);
      }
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
    <div className="min-h-screen bg-background text-foreground transition-colors duration-200">
      <div className="max-w-7xl mx-auto px-5 py-6">
        {/* Title Row */}
        <div className="flex items-center justify-between mb-6">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <Users className="w-6 h-6 text-indigo-600 dark:text-indigo-400" />
              <h1 className="text-2xl font-bold text-foreground">
                จัดการรายชื่อนักเรียน
              </h1>
            </div>
            <p className="text-sm text-muted-foreground">
              เลือกห้องเรียนเพื่อจัดการรายชื่อนักเรียน อัปโหลด CSV และสร้างรหัสอนิรนาม
            </p>
          </div>
          <button
            onClick={() => router.push("/plugins/kru")}
            className="flex items-center gap-1.5 text-sm font-medium text-foreground bg-card border border-border hover:bg-accent px-4 py-2 rounded-xl transition-all shadow-sm"
          >
            <ArrowLeft className="w-4 h-4" />
            กลับสู่หน้าจัดการวิชา
          </button>
        </div>

        {/* Post-create nudge banner */}
        {postCreateBanner && (
          <div className="mb-5 rounded-xl border border-emerald-200 dark:border-emerald-800 bg-emerald-50 dark:bg-emerald-950/40 px-4 py-3">
            <div className="flex items-center gap-2 mb-1">
              <CheckCircle2 className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />
              <p className="text-sm font-medium text-emerald-800 dark:text-emerald-300">
                สร้างห้องเรียน "{postCreateBanner.name}" สำเร็จ!
              </p>
            </div>
            {postCreateBanner.needsKey && (
              <div className="mt-2 flex items-center justify-between gap-3 bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 rounded-xl px-3 py-2">
                <div className="flex items-center gap-2 min-w-0">
                  <AlertTriangle className="w-4 h-4 text-amber-600 dark:text-amber-400 shrink-0" />
                  <p className="text-sm text-amber-800 dark:text-amber-300">
                    ยังไม่มี Teacher Key — อัปโหลดรายชื่อนักเรียนยังไม่ได้
                  </p>
                </div>
                <a
                  href="/admin/key-management"
                  onClick={() => setPostCreateBanner(null)}
                  className="shrink-0 text-xs font-semibold text-amber-700 dark:text-amber-300 hover:underline underline-offset-2 whitespace-nowrap"
                >
                  ไปสร้าง Key →
                </a>
              </div>
            )}
          </div>
        )}

        {/* Course Grid */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
          {/* Add New Classroom Card */}
          <Card
            onClick={() => setShowNewClassroomModal(true)}
            className="cursor-pointer border-2 border-dashed border-indigo-200 dark:border-indigo-800 hover:border-indigo-400 dark:hover:border-indigo-600 hover:bg-indigo-50/20 dark:hover:bg-indigo-950/20 transition-all group"
          >
            <CardContent className="flex flex-col items-center justify-center py-12">
              <div className="w-14 h-14 bg-indigo-50 dark:bg-indigo-950/40 group-hover:bg-indigo-100 dark:group-hover:bg-indigo-900/50 rounded-2xl flex items-center justify-center mb-3 transition-colors">
                <Plus className="w-7 h-7 text-indigo-500 dark:text-indigo-400" />
              </div>
              <p className="font-semibold text-foreground">เพิ่มรายชื่อนักเรียน</p>
              <p className="text-xs text-muted-foreground mt-1">สร้างห้องเรียนใหม่ / อัปโหลด CSV</p>
            </CardContent>
          </Card>

          {classroomsLoading && (
            <div className="col-span-full flex items-center justify-center py-12 text-muted-foreground">
              <Loader2 className="w-5 h-5 animate-spin mr-2" /> กำลังโหลด...
            </div>
          )}

          {classroomsError && (
            <div className="col-span-full flex items-center gap-2 py-8 px-4 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 rounded-xl text-red-700 dark:text-red-300 text-sm">
              <AlertTriangle className="w-4 h-4 shrink-0" />
              {classroomsError}
            </div>
          )}

          {/* P16-audit (C3.12/C3.13): surface teacher-profile + import errors. */}
          {teacherProfileError && (
            <div className="col-span-full flex items-center gap-2 py-4 px-4 bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 rounded-xl text-amber-700 dark:text-amber-300 text-sm">
              <AlertTriangle className="w-4 h-4 shrink-0" />
              {teacherProfileError}
            </div>
          )}
          {importError && (
            <div className="col-span-full flex items-center gap-2 py-4 px-4 bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 rounded-xl text-amber-700 dark:text-amber-300 text-sm">
              <AlertTriangle className="w-4 h-4 shrink-0" />
              {importError}
            </div>
          )}

          {!classroomsLoading && classrooms.length === 0 && !classroomsError && (
            <div className="col-span-full text-center py-12 text-muted-foreground text-sm">
              ยังไม่มีห้องเรียนในระบบ กรุณาสร้างห้องเรียนใหม่
            </div>
          )}

          {classrooms.map((course: Course) => (
            <Card
              key={course.id}
              onClick={() => handleSelectCourse(course)}
              className="cursor-pointer hover:shadow-lg transition-all group overflow-hidden border border-border"
            >
              <div className="p-5">
                <div className="flex items-start justify-between mb-4">
                  <div className="flex items-center gap-3">
                    <div
                      className="w-10 h-10 rounded-xl flex items-center justify-center text-lg"
                      style={{ backgroundColor: `${course.color}15` }}
                    >
                      📚
                    </div>
                    <div>
                      <h3 className="font-bold text-foreground group-hover:text-indigo-600 dark:group-hover:text-indigo-400 transition-colors">
                        {course.name}
                      </h3>
                      <p className="text-xs text-muted-foreground">{course.grade}</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={(e) => { e.stopPropagation(); handleOpenEdit(course); }}
                      className="opacity-0 group-hover:opacity-100 transition-opacity p-1.5 rounded-lg bg-muted hover:bg-indigo-100 dark:hover:bg-indigo-950 text-muted-foreground hover:text-indigo-600"
                      title="แก้ไข"
                    >
                      <Pencil className="w-3.5 h-3.5" />
                    </button>
                    <button
                      onClick={(e) => { e.stopPropagation(); handleOpenDelete(course); }}
                      className="opacity-0 group-hover:opacity-100 transition-opacity p-1.5 rounded-lg bg-muted hover:bg-red-100 dark:hover:bg-red-950 text-muted-foreground hover:text-red-600"
                      title="ลบ"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>

                <div className="text-xs text-muted-foreground mb-4">
                  <p>ปีการศึกษา {course.year} เทอม {course.semester}</p>
                  <p className="mt-0.5">นักเรียน {course.studentCount} คน</p>
                </div>

                <div className="flex items-center justify-between mt-4 pt-3 border-t border-border">
                  <span className="text-xs text-muted-foreground flex items-center gap-1">
                    <GraduationCap className="w-3.5 h-3.5" />
                    จัดการรายชื่อ
                  </span>
                  <ChevronRight className="w-4 h-4 text-muted-foreground group-hover:text-indigo-600 dark:group-hover:text-indigo-400 transition-colors" />
                </div>
              </div>
            </Card>
          ))}
        </div>
      </div>

      {/* New Classroom Modal — Two-Column Split V2.8 */}
      {showNewClassroomModal && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-start justify-center p-4 pt-8 overflow-y-auto">
          <Card className="w-full max-w-5xl mb-8">
            <div className="p-6">
              {/* Header */}
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-lg font-bold text-foreground">สร้างห้องเรียนใหม่</h2>
                <button
                  onClick={() => setShowNewClassroomModal(false)}
                  className="text-muted-foreground hover:text-foreground"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>

              {/* Key Banner */}
              {!hasKey && (
                <div className="mb-5 flex items-center justify-between gap-3 bg-amber-50 dark:bg-amber-950/40 border border-amber-300 dark:border-amber-800 rounded-xl px-4 py-3">
                  <div className="flex items-center gap-2 min-w-0">
                    <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0" />
                    <p className="text-sm text-amber-800 dark:text-amber-300">
                      ยังไม่มีคีย์เข้ารหัส — สร้างห้องเรียนเปล่าได้ แต่ยังนำเข้า CSV ไม่ได้
                    </p>
                  </div>
                  <a
                    href="/admin/key-management"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="shrink-0 text-xs font-semibold text-amber-700 dark:text-amber-300 hover:text-amber-900 dark:hover:text-amber-200 underline underline-offset-2 whitespace-nowrap"
                  >
                    ไปสร้างคีย์ →
                  </a>
                </div>
              )}

              {/* Two-Column Body */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-0">

                {/* ── Left Column: Smart Import ── */}
                <div className="md:border-r md:border-border md:pr-6 space-y-4">
                  <p className="text-sm font-semibold text-foreground flex items-center gap-1.5">
                    <FileSpreadsheet className="w-4 h-4 text-indigo-500" />
                    นำเข้ารายชื่อจาก CSV
                  </p>

                  {/* CSV Dropzone */}
                  <div
                    onDragOver={(e) => { e.preventDefault(); setCsvDragging(true); }}
                    onDragLeave={() => setCsvDragging(false)}
                    onDrop={handleCSVDrop}
                    className={`border-2 border-dashed rounded-xl p-6 text-center transition-colors cursor-pointer min-h-[140px] flex items-center justify-center ${
                      csvDragging
                        ? "border-indigo-400 bg-indigo-50 dark:bg-indigo-950/40"
                        : csvFile
                        ? "border-emerald-300 bg-emerald-50 dark:bg-emerald-950/40"
                        : "border-border hover:border-indigo-300 dark:hover:border-indigo-700 hover:bg-muted/50"
                    }`}
                    onClick={() => document.getElementById("csv-upload")?.click()}
                  >
                    <input
                      id="csv-upload"
                      type="file"
                      accept=".csv"
                      className="hidden"
                      onChange={handleCSVSelect}
                    />
                    {csvFile ? (
                      <div className="flex flex-col items-center gap-1">
                        <FileSpreadsheet className="w-8 h-8 text-emerald-500" />
                        <p className="text-sm font-medium text-emerald-700">{csvFile.name}</p>
                        <button
                          className="text-xs text-muted-foreground hover:text-red-500 mt-1"
                          onClick={(e) => {
                            e.stopPropagation();
                            setCsvFile(null);
                            setCsvParsedCount(0);
                          }}
                        >
                          ลบไฟล์
                        </button>
                      </div>
                    ) : (
                      <div className="flex flex-col items-center gap-1">
                        <Upload className="w-8 h-8 text-muted-foreground" />
                        <p className="text-sm font-medium text-foreground">ลากวางหรือคลิกอัปโหลดไฟล์ CSV</p>
                        <p className="text-xs text-muted-foreground">รองรับไฟล์ .csv (รหัส, ชื่อ, นามสกุล)</p>
                      </div>
                    )}
                  </div>

                  {/* Download Template Button */}
                  <button
                    type="button"
                    onClick={() => downloadTemplate("multi")}
                    className="w-full flex items-center justify-center gap-1.5 text-xs font-medium text-emerald-600 dark:text-emerald-400 hover:text-emerald-800 dark:hover:text-emerald-300 bg-emerald-50 dark:bg-emerald-950/40 hover:bg-emerald-100 dark:hover:bg-emerald-900/40 border border-emerald-200 dark:border-emerald-800 rounded-lg px-3 py-2 transition-colors"
                  >
                    <FileSpreadsheet className="w-3.5 h-3.5" />
                    ดาวน์โหลด Template CSV (รองรับหลายห้อง)
                  </button>

                  {/* Preview: single or bulk */}
                  {csvFile && (
                    isBulkMode ? (
                      <div className="bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 rounded-xl p-3">
                        <p className="text-xs font-semibold text-emerald-700 dark:text-emerald-300 mb-2">
                          📊 พบ {bulkRooms.length} ห้องเรียน รวม {csvParsedCount} นักเรียน
                        </p>
                        <div className="bg-background rounded-lg overflow-hidden">
                          <table className="w-full text-xs">
                            <thead className="bg-emerald-100 dark:bg-emerald-950 text-emerald-800 dark:text-emerald-300">
                              <tr>
                                <th className="px-2 py-1.5 text-left">ชื่อห้อง</th>
                                <th className="px-2 py-1.5 text-center">ชั้น</th>
                                <th className="px-2 py-1.5 text-right">นักเรียน</th>
                              </tr>
                            </thead>
                            <tbody>
                              {bulkRooms.map((room, idx) => (
                                <tr key={idx} className="border-b last:border-b-0">
                                  <td className="px-2 py-1.5 text-foreground">{room.name}</td>
                                  <td className="px-2 py-1.5 text-center text-muted-foreground">{room.grade}</td>
                                  <td className="px-2 py-1.5 text-right text-muted-foreground">{room.studentCount} คน</td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      </div>
                    ) : (
                      <div className="bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 rounded-xl p-3">
                        <p className="text-xs font-semibold text-emerald-700 dark:text-emerald-300 mb-2">📊 ข้อมูลจากไฟล์</p>
                        <div className="grid grid-cols-3 gap-2 text-center">
                          <div className="bg-background rounded-lg p-2">
                            <p className="text-lg font-bold text-emerald-700 dark:text-emerald-300">{csvParsedCount}</p>
                            <p className="text-xs text-muted-foreground">นักเรียน</p>
                          </div>
                          <div className="bg-background rounded-lg p-2">
                            <p className="text-sm font-bold text-emerald-700 dark:text-emerald-300">{newClassroom.grade}</p>
                            <p className="text-xs text-muted-foreground">ชั้นเรียน</p>
                          </div>
                          <div className="bg-background rounded-lg p-2">
                            <p className="text-sm font-bold text-emerald-700 dark:text-emerald-300">{newClassroom.year}</p>
                            <p className="text-xs text-muted-foreground">ปีการศึกษา</p>
                          </div>
                        </div>
                      </div>
                    )
                  )}

                  {/* Classroom Name — hide in bulk mode */}
                  {!isBulkMode && (
                    <div>
                      <label className="text-xs font-medium text-muted-foreground mb-1 block">ชื่อห้องเรียน (แก้ไขได้)</label>
                      <input
                        type="text"
                        value={newClassroom.name}
                        onChange={(e) => setNewClassroom({ ...newClassroom, name: e.target.value })}
                        placeholder="เช่น ป.4/1, ม.1/3"
                        className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-400"
                      />
                    </div>
                  )}

                  {/* Progress text for bulk mode */}
                  {bulkProgress && (
                    <p className="text-xs text-indigo-600 font-medium text-center animate-pulse">
                      {bulkProgress}
                    </p>
                  )}

                  {/* Left Submit */}
                  <div>
                    <Button
                      className="w-full bg-indigo-600 hover:bg-indigo-700 disabled:opacity-60"
                      onClick={handleCreateClassroom}
                      disabled={creating}
                    >
                      {creating ? (
                        <><Loader2 className="w-4 h-4 mr-2 animate-spin" /> {bulkProgress || "กำลังสร้าง…"}</>
                      ) : isBulkMode ? (
                        <><CheckCircle2 className="w-4 h-4 mr-2" /> สร้าง {bulkRooms.length} ห้องเรียน ({csvParsedCount} คน)</>
                      ) : (
                        <><CheckCircle2 className="w-4 h-4 mr-2" /> ยืนยันสร้างห้องพร้อมรายชื่อ</>
                      )}
                    </Button>
                    <p className="text-xs text-muted-foreground text-center mt-1.5">
                      {hasKey ? "จะนำเข้า CSV หลังสร้างห้องเรียน" : "ไม่มีคีย์ — CSV จะถูกข้ามไป"}
                    </p>
                  </div>
                </div>

                {/* Mobile divider */}
                <div className="border-t border-border my-5 md:hidden" />

                {/* ── Right Column: Manual Setup ── */}
                <div className="md:pl-6 space-y-4">
                  <p className="text-sm font-semibold text-foreground flex items-center gap-1.5">
                    <Pencil className="w-4 h-4 text-slate-500" />
                    กรอกข้อมูลด้วยตนเอง
                  </p>

                  <div>
                    <label className="text-xs font-medium text-muted-foreground mb-1 block">ชื่อห้องเรียน</label>
                    <input
                      type="text"
                      value={newClassroom.name}
                      onChange={(e) => setNewClassroom({ ...newClassroom, name: e.target.value })}
                      placeholder="เช่น ป.4/1, ม.1/3"
                      className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-400"
                    />
                  </div>

                  <div>
                    <label className="text-xs font-medium text-muted-foreground mb-1 block">ชั้น</label>
                    <select
                      value={newClassroom.grade}
                      onChange={(e) => setNewClassroom({ ...newClassroom, grade: e.target.value })}
                      className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-400"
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

                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <label className="text-xs font-medium text-muted-foreground mb-1 block">ปีการศึกษา</label>
                      <select
                        value={newClassroom.year}
                        onChange={(e) => setNewClassroom({ ...newClassroom, year: e.target.value })}
                        className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-400"
                      >
                        {YEAR_OPTIONS.map((y) => (
                          <option key={y} value={y}>{y}</option>
                        ))}
                      </select>
                    </div>
                    <div>
                      <label className="text-xs font-medium text-muted-foreground mb-1 block">ภาคเรียน</label>
                      <select
                        value={newClassroom.semester}
                        onChange={(e) => setNewClassroom({ ...newClassroom, semester: e.target.value })}
                        className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-400"
                      >
                        <option value="1">ภาคเรียนที่ 1</option>
                        <option value="2">ภาคเรียนที่ 2</option>
                        <option value="3">ภาคฤดูร้อน</option>
                      </select>
                    </div>
                  </div>

                  <div>
                    <label className="text-xs font-medium text-muted-foreground mb-1 block">จำนวนนักเรียน (ประมาณ)</label>
                    <input
                      type="number"
                      value={newClassroom.studentCount}
                      onChange={(e) => setNewClassroom({ ...newClassroom, studentCount: parseInt(e.target.value) || 0 })}
                      className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-400"
                    />
                  </div>

                  {/* Right Submit */}
                  <div className="pt-1">
                    <Button
                      className="w-full bg-slate-700 hover:bg-slate-800 disabled:opacity-60"
                      onClick={handleCreateEmptyClassroom}
                      disabled={creating}
                    >
                      {creating ? (
                        <><Loader2 className="w-4 h-4 mr-2 animate-spin" /> กำลังสร้าง…</>
                      ) : (
                        <><CheckCircle2 className="w-4 h-4 mr-2" /> สร้างห้องเรียนเปล่า</>
                      )}
                    </Button>
                    <p className="text-xs text-muted-foreground text-center mt-1.5">เพิ่มรายชื่อนักเรียนได้ภายหลัง</p>
                  </div>
                </div>
              </div>

              {/* Error */}
              {createError && (
                <div className="mt-4 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 rounded-lg p-3 flex items-start gap-2">
                  <AlertTriangle className="w-4 h-4 text-red-600 shrink-0 mt-0.5" />
                  <p className="text-xs text-red-700 dark:text-red-300">{createError}</p>
                </div>
              )}

              {/* Footer Cancel */}
              <div className="mt-5 flex justify-end">
                <Button
                  variant="outline"
                  onClick={() => setShowNewClassroomModal(false)}
                  disabled={creating}
                >
                  ยกเลิก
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
                <h2 className="text-lg font-bold text-foreground">แก้ไขห้องเรียน</h2>
                <button
                  onClick={() => setShowEditModal(false)}
                  className="text-muted-foreground hover:text-foreground"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>

              <div className="space-y-4">
                <div>
                  <label className="text-xs font-medium text-muted-foreground mb-1 block">ชื่อห้องเรียน</label>
                  <input
                    type="text"
                    value={editForm.name}
                    onChange={(e) => setEditForm({ ...editForm, name: e.target.value })}
                    placeholder="เช่น ป.4/1, ม.1/3"
                    className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-400"
                  />
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="text-xs font-medium text-muted-foreground mb-1 block">ชั้น</label>
                    <select
                      value={editForm.grade}
                      onChange={(e) => setEditForm({ ...editForm, grade: e.target.value })}
                      className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-400"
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
                  <div>
                    <label className="text-xs font-medium text-muted-foreground mb-1 block">ปีการศึกษา</label>
                    <select
                      value={editForm.year}
                      onChange={(e) => setEditForm({ ...editForm, year: e.target.value })}
                      className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-400"
                    >
                      {YEAR_OPTIONS.map((y) => (
                        <option key={y} value={y}>{y}</option>
                      ))}
                    </select>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="text-xs font-medium text-muted-foreground mb-1 block">ภาคเรียน</label>
                    <select
                      value={editForm.semester}
                      onChange={(e) => setEditForm({ ...editForm, semester: e.target.value })}
                      className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-400"
                    >
                      <option value="1">ภาคเรียนที่ 1</option>
                      <option value="2">ภาคเรียนที่ 2</option>
                      <option value="3">ภาคฤดูร้อน</option>
                    </select>
                  </div>
                  <div>
                    <label className="text-xs font-medium text-muted-foreground mb-1 block">จำนวนนักเรียน</label>
                    <input
                      type="number"
                      value={editForm.studentCount}
                      onChange={(e) => setEditForm({ ...editForm, studentCount: parseInt(e.target.value) })}
                      className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-400"
                    />
                  </div>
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
              <div className="w-12 h-12 bg-red-100 dark:bg-red-950/40 rounded-full flex items-center justify-center mx-auto mb-4">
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
