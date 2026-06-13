"use client";

import { useEffect, Suspense, useState } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import { kruApi } from "@/lib/kru-api";

// ── Redirect Component ───────────────────────────────────────────────────────
function StudentsRedirect() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const courseId = searchParams.get("course");

  useEffect(() => {
    async function redirect() {
      if (!courseId) {
        router.replace("/plugins/kru/students");
        return;
      }
      try {
        const res = await kruApi.getAcademicContexts();
        const items = (res as any)?.data?.items || [];
        const found = items.find((c: any) => c.id === courseId);
        if (found) {
          const year = found.academic_year || "2567";
          router.replace(`/plugins/kru/workspace/${found.id}/${year}/students`);
        } else {
          router.replace("/plugins/kru/students");
        }
      } catch {
        router.replace("/plugins/kru/students");
      }
    }
    redirect();
  }, [router, courseId]);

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
