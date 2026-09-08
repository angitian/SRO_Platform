"use client";

import { useEffect, Suspense, useState } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import { loadCourseByIdWithFallback } from "@/lib/course-source";

// ── Redirect Component ───────────────────────────────────────────────────────
function StudentsRedirect() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const courseId = searchParams.get("course");
  // P16-audit (C2.3): surface lookup failures instead of silently bouncing
  // back to /students — the user couldn't tell why the redirect didn't land.
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function redirect() {
      if (!courseId) {
        router.replace("/plugins/kru/students");
        return;
      }
      try {
        // classrooms first, academic_contexts fallback (audit C2.3)
        const found = await loadCourseByIdWithFallback(courseId);
        if (found) {
          const year = found.academic_year || "2567";
          router.replace(`/plugins/kru/workspace/${found.id}/${year}/students`);
        } else {
          setError(
            `ไม่พบห้องเรียน (id: ${courseId}) — อาจถูกลบ หรือสร้างโดยผู้ใช้อื่น`
          );
        }
      } catch (err: any) {
        setError(
          err?.response?.data?.detail || err?.message || "โหลดข้อมูลห้องเรียนไม่สำเร็จ"
        );
      }
    }
    redirect();
  }, [router, courseId]);

  if (error) {
    return (
      <div className="min-h-screen bg-slate-50 flex items-center justify-center p-6">
        <div className="max-w-md text-center">
          <p className="text-sm font-medium text-amber-700 mb-2">โหลดข้อมูลห้องเรียนไม่สำเร็จ</p>
          <p className="text-xs text-amber-600 mb-4">{error}</p>
          <button
            onClick={() => router.replace("/plugins/kru/students")}
            className="text-xs text-blue-600 hover:underline"
          >
            กลับสู่หน้าจัดการนักเรียน
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50 flex items-center justify-center">
      <div className="text-center">
        <p className="text-sm text-gray-500">กำลังนำทางไปยังหน้าจัดการรายชื่อนักเรียน...</p>
      </div>
    </div>
  );
}

export default function Page() {
  return (
    <Suspense fallback={<div className="p-6 text-center">Loading...</div>}>
      <StudentsRedirect />
    </Suspense>
  );
}
