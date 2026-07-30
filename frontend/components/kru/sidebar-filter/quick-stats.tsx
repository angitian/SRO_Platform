"use client";

import { cn } from "@/lib/utils";

interface QuickStatsProps {
  courseOptions: Array<{ id: string; name: string }>;
  selectedCourseId: string;
  selClassroomsCount: number;
  selExamsCount: number;
  year: string;
  semester: string;
}

export function QuickStats({
  courseOptions, selectedCourseId, selClassroomsCount, selExamsCount, year, semester,
}: QuickStatsProps) {
  const stats = [
    { label: "วิชาที่เลือก", value: courseOptions.find(c => c.id === selectedCourseId)?.name || (selectedCourseId ? "1 วิชา" : "0") },
    { label: "ห้องเรียนที่เลือก", value: String(selClassroomsCount) },
    { label: "ชุดข้อสอบที่เลือก", value: String(selExamsCount) },
    { label: "ปีการศึกษา", value: `${year} ภาค ${semester}`, hi: true },
  ];

  return (
    <>
      <hr className="my-4 border-border/50" />
      <p className="text-xs font-semibold text-muted-foreground uppercase mb-3">📋 สถิติภาพรวม</p>
      <div className="space-y-2 mb-4">
        {stats.map((s) => (
          <div key={s.label} className="flex items-center justify-between">
            <span className="text-xs text-muted-foreground">{s.label}</span>
            <span className={cn("text-xs font-bold truncate max-w-[120px]", s.hi ? "text-emerald-600 dark:text-emerald-400" : "text-foreground")}>{s.value}</span>
          </div>
        ))}
      </div>
    </>
  );
}
