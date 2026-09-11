"use client";

import { useState, useEffect, useCallback } from "react";
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend,
  ResponsiveContainer, ReferenceLine,
} from "recharts";
import { Loader2 } from "lucide-react";
import { kruApi } from "@/lib/kru-api";
import { FilterContext } from "../analytics-dashboard";
import { SrcBadge, Skeleton } from "../shared";
import { useChartFont } from "@/lib/accessibility/chart-font";
import type { BloomDomain } from "../multi-factor-analysis";

const CHART_COLORS = ["#6366f1", "#10b981", "#f59e0b", "#ec4899", "#8b5cf6", "#06b6d4", "#f97316", "#84cc16"];

const DOMAIN_SUBTITLE: Record<BloomDomain, string> = {
  cognitive: "GROUP BY classroom, bloom_taxonomy_level",
  psychomotor: "GROUP BY classroom, psychomotor_domain",
  affective: "GROUP BY classroom, affective_domain",
};

interface MfBloomCohortProps {
  courseId: string;
  filter?: FilterContext | null;
  bloomDomain: BloomDomain;
}

export function MfBloomCohort({ courseId, filter, bloomDomain }: MfBloomCohortProps) {
  const { chartFont } = useChartFont();
  const classroomTokens: string[] = filter?.classrooms?.filter(Boolean) ?? [];
  const classroomKey = classroomTokens.join(",");
  const dimension = filter?.dimension || "classroom";

  const [bloomCohort, setBloomCohort] = useState<{ classrooms: string[]; data: any[] }>({ classrooms: [], data: [] });
  const [loading, setLoading] = useState(false);

  const fetch = useCallback(async () => {
    if (!courseId) return;
    setLoading(true);
    try {
      const res = await kruApi.getBloomCohort(courseId, classroomTokens, dimension, bloomDomain);
      const d = (res as any)?.data || {};
      setBloomCohort({ classrooms: d.classrooms || [], data: d.data || [] });
    } catch { 
      setBloomCohort({ classrooms: [], data: [] }); 
    } finally { 
      setLoading(false); 
    }
  }, [courseId, classroomKey, dimension, bloomDomain]);

  useEffect(() => { 
    fetch(); 
  }, [fetch]);

  return (
    <div className="bg-card border border-border rounded-2xl p-5 shadow-sm">
      <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
        <div>
          <p className="text-sm font-bold text-foreground">📊 Bloom Cohort Analysis — % นักเรียนผ่านแต่ละระดับ (รายห้อง)</p>
          <p className="text-xs text-muted-foreground mt-0.5">{DOMAIN_SUBTITLE[bloomDomain]}</p>
        </div>
        <SrcBadge type="db" />
      </div>
      {loading ? (
        <div className="h-[260px] pt-4 flex items-end gap-3 animate-pulse">
          <Skeleton className="h-[50%] w-full" />
          <Skeleton className="h-[80%] w-full" />
          <Skeleton className="h-[30%] w-full" />
          <Skeleton className="h-[90%] w-full" />
          <Skeleton className="h-[60%] w-full" />
        </div>
      ) : bloomCohort.data.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-10 text-muted-foreground text-xs">
          <div className="max-w-md mx-auto space-y-2 bg-muted/30 border border-border rounded-xl p-4 text-center">
            <p className="font-bold text-foreground text-sm">📊 ยังไม่มีข้อมูลเปรียบเทียบ Bloom Cohort</p>
            <p className="text-muted-foreground leading-relaxed">
              การอัปโหลดไฟล์คะแนนสอบรวม (Total Score Sheet) จะแสดงผลรวมในแท็บวิเคราะห์คะแนนสอบและการ์ดสถิติภาพรวมแล้ว
            </p>
            <p className="text-indigo-600 dark:text-indigo-400 font-medium pt-1">
              * กราฟเปรียบเทียบสัดส่วนนักเรียนผ่านเกณฑ์ Bloom รายห้องจะแสดงผลเมื่อมีการเชื่อมโยง "แผนการจัดการเรียนรู้ (Lesson Plan)"
            </p>
          </div>
        </div>
      ) : (
        <ResponsiveContainer width="100%" height={260}>
          <BarChart data={bloomCohort.data} barGap={3} barCategoryGap="25%">
            <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
            <XAxis dataKey="level" tick={{ fontSize: chartFont(11), fill: "#64748b" }} />
            <YAxis domain={[0, 100]} tick={{ fontSize: chartFont(11), fill: "#64748b" }} tickFormatter={(v) => `${v}%`} />
            <Tooltip contentStyle={{ borderRadius: 12, fontSize: chartFont(12) }} formatter={(v: number) => [`${v}%`, ""]} />
            <Legend wrapperStyle={{ fontSize: chartFont(12) }} />
            <ReferenceLine y={60} stroke="#ef4444" strokeDasharray="4 4" />
            {bloomCohort.classrooms.map((cls, i) => (
              <Bar key={cls} dataKey={cls} fill={CHART_COLORS[i % CHART_COLORS.length]} radius={[3, 3, 0, 0]} />
            ))}
          </BarChart>
        </ResponsiveContainer>
      )}
      <p className="text-xs text-muted-foreground mt-2">* แต่ละแถดคือ % นักเรียนที่ผ่านเกณฑ์ระดับนั้น ต่อห้องเรียน · เส้นแดง = เกณฑ์ 60%</p>
    </div>
  );
}
