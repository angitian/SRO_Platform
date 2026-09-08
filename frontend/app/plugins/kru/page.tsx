"use client";

import { useState, useEffect, useCallback } from "react";
import { Plus, Search, AlertTriangle } from "lucide-react";
import { Button } from "@/components/ui/button";
import { kruApi } from "@/lib/kru-api";
import { loadCoursesWithFallback } from "@/lib/course-source";
import { THIS_YEAR_BE } from "@/lib/constants/kru-education";
import { OBECTools } from "@/components/kru/obec-tools";
import { TelemetryCounters } from "@/components/kru/telemetry-counters";
import { ActionCards } from "@/components/kru/action-cards";
import { NewCourseModal } from "@/components/kru/new-course-modal";
import { PendingTasks } from "@/components/kru/pending-tasks";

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

function mapApiItem(item: any): Course {
  return {
    id: item.id,
    name: item.name,
    subject: item.subject_area || "",
    grade: item.grade_label || (item.grade_level ? `ม.${item.grade_level - 6}` : "ม.1"),
    year: item.academic_year || THIS_YEAR_BE,
    semester: item.semester || "1",
    // P16-audit (Step 3): prefer real student_count from backend aggregate
    // (matches "แสดงจำนวนจริงเท่านั้น" decision). Falls back to class_size
    // (capacity) only when backend didn't provide a real count.
    studentCount: item.student_count ?? item.class_size ?? 0,
    plans: 0,
    verifiedPlans: 0,
    exams: 0,
    scores: 0,
    color: "#3b82f6",
  };
}

export default function KRUPage() {
  const [searchQuery, setSearchQuery] = useState("");
  const [courses, setCourses] = useState<Course[]>([]);
  const [coursesLoading, setCoursesLoading] = useState(true);
  const [coursesError, setCoursesError] = useState<string | null>(null);
  const [showNewCourseModal, setShowNewCourseModal] = useState(false);

  const loadCourses = useCallback(async () => {
    try {
      setCoursesLoading(true);
      // P16-audit (C2.5): classrooms first, academic_contexts fallback.
      // The primary student-creation flow writes to `classrooms`, so reading
      // only academic_contexts left the KRU landing page empty in production.
      const items = await loadCoursesWithFallback();
      setCourses(items.map(mapApiItem));
    } catch (err: any) {
      setCoursesError(err?.message || "โหลดข้อมูลไม่สำเร็จ");
    } finally {
      setCoursesLoading(false);
    }
  }, []);

  useEffect(() => {
    loadCourses();
  }, [loadCourses]);

  return (
    <div className="min-h-screen bg-background text-foreground">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
        {/* Title Row */}
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-foreground">ภาพรวมระบบ KRU Platform</h1>
          <p className="text-sm text-muted-foreground mt-1">
            ศูนย์ควบคุมภาพรวมวิชาเรียน หลักสูตร และการประมวลผลผลการเรียน
          </p>
        </div>

        {/* 1. Stat Summary Cards */}
        <TelemetryCounters courses={courses} loading={coursesLoading} />

        {/* 1.5. Pending Tasks — "งานค้างของฉัน" (R3) */}
        <PendingTasks />

        {/* Error Banner */}
        {coursesError && (
          <div className="mb-6 flex items-center gap-2 py-4 px-4 bg-destructive/10 border border-destructive/30 rounded-xl text-destructive text-sm">
            <AlertTriangle className="w-4 h-4 shrink-0" />
            {coursesError}
          </div>
        )}

        {/* 2. Main Core Gateways */}
        <div className="mb-8">
          <ActionCards courses={courses} />
        </div>

        {/* 3. OBEC Curriculum Tools */}
        <OBECTools />
      </div>

      {/* New Course Modal */}
      <NewCourseModal
        open={showNewCourseModal}
        onClose={() => setShowNewCourseModal(false)}
        onCreated={loadCourses}
      />
    </div>
  );
}
