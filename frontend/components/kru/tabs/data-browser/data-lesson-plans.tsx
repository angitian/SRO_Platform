"use client";

import { useState, useEffect } from "react";
import { FileText, AlertTriangle } from "lucide-react";
import { kruApi } from "@/lib/kru-api";
import { LoadingState, EmptyState, SectionHeader } from "../../shared";
import type { FilterContext } from "../../analytics-dashboard";

interface DataLessonPlansProps {
  courseId?: string;
  filter?: FilterContext | null;
}

export function DataLessonPlans({ courseId, filter }: DataLessonPlansProps) {
  const [data, setData] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    kruApi.getLessonPlans(courseId || undefined)
      .then((res) => { if (!cancelled) setData((res as any)?.data?.items || []); })
      .catch((err) => { if (!cancelled) { setData([]); setError(err?.message || "โหลดข้อมูลแผนการสอนไม่สำเร็จ"); } })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [courseId]);

  return (
    <div className="bg-card border border-border rounded-2xl p-5 shadow-sm">
      <SectionHeader icon={FileText} title="แผนการสอน" subtitle="รายการแผนการสอนทั้งหมด" />

      {error && (
        <div className="mb-4 rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 px-4 py-3 flex items-start gap-2">
          <AlertTriangle className="w-4 h-4 text-amber-600 dark:text-amber-400 mt-0.5 shrink-0" />
          <div className="flex-1 text-sm text-amber-800 dark:text-amber-300">
            <p className="font-medium">โหลดข้อมูลไม่สำเร็จ</p>
            <p className="text-xs mt-0.5">{error}</p>
          </div>
        </div>
      )}

      {loading ? <LoadingState label="กำลังโหลดแผนการสอน..." /> :
        data.length === 0 ? <EmptyState label="ไม่มีข้อมูลแผนการสอน" /> : (
          <div className="space-y-2">
            {data.map((lp: any, i: number) => (
              <div key={lp.id || i} className="border border-border/50 rounded-xl p-3 hover:border-indigo-200 dark:hover:border-indigo-700 transition-colors">
                <div className="flex items-start justify-between flex-wrap gap-2">
                  <div>
                    <p className="text-sm font-semibold text-foreground">{lp.title || lp.name || "ไม่มีชื่อ"}</p>
                    <p className="text-xs text-muted-foreground mt-0.5">{lp.description || lp.subject_area || ""}</p>
                  </div>
                  <div className="flex items-center gap-2">
                    {lp.grade_level && <span className="text-xs bg-muted text-muted-foreground px-2 py-0.5 rounded-full">{lp.grade_level}</span>}
                    {lp.academic_year && <span className="text-xs bg-blue-50 dark:bg-blue-950/60 text-blue-700 dark:text-blue-300 px-2 py-0.5 rounded-full">{lp.academic_year}</span>}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
    </div>
  );
}
