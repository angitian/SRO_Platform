"use client";

import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  ReferenceLine,
} from "recharts";
import { Loader2 } from "lucide-react";
import { SrcBadge } from "../../shared";
import { useChartFont } from "@/lib/accessibility/chart-font";

const CHART_COLORS = ["#6366f1", "#10b981", "#f59e0b", "#ec4899", "#8b5cf6", "#06b6d4", "#f97316", "#84cc16"];

interface BloomCohortChartProps {
  data: any[];
  classrooms: string[];
  loading: boolean;
}

export function BloomCohortChart({ data, classrooms, loading }: BloomCohortChartProps) {
  const { chartFont } = useChartFont();
  return (
    <div className="bg-card border border-border rounded-2xl p-5 shadow-sm">
      <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
        <div>
          <p className="text-sm font-bold text-foreground">📊 Bloom Cohort Analysis — % นักเรียนผ่านแต่ละระดับ (รายห้อง)</p>
          <p className="text-xs text-muted-foreground mt-0.5">GROUP BY classroom, bloom_taxonomy_level</p>
        </div>
        <SrcBadge type="db" />
      </div>
      {loading ? (
        <div className="flex items-center justify-center h-[260px] text-muted-foreground text-sm">
          <Loader2 className="w-4 h-4 animate-spin inline mr-2" /> กำลังโหลด...
        </div>
      ) : data.length === 0 ? (
        <div className="flex items-center justify-center h-[260px] text-muted-foreground text-sm">ไม่มีข้อมูล Bloom Cohort</div>
      ) : (
        <ResponsiveContainer width="100%" height={260}>
          <BarChart data={data} barGap={3} barCategoryGap="25%">
            <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
            <XAxis dataKey="level" tick={{ fontSize: chartFont(11) }} />
            <YAxis domain={[0, 100]} tick={{ fontSize: chartFont(11) }} tickFormatter={(v) => `${v}%`} />
            <Tooltip contentStyle={{ borderRadius: 12, fontSize: chartFont(12) }} formatter={(v: number) => [`${v}%`, ""]} />
            <Legend wrapperStyle={{ fontSize: chartFont(12) }} />
            <ReferenceLine y={60} stroke="#ef4444" strokeDasharray="4 4" />
            {classrooms.map((cls, i) => (
              <Bar key={cls} dataKey={cls} fill={CHART_COLORS[i % CHART_COLORS.length]} radius={[3, 3, 0, 0]} />
            ))}
          </BarChart>
        </ResponsiveContainer>
      )}
      <p className="text-xs text-muted-foreground mt-2">* แต่ละแถดคือ % นักเรียนที่ผ่านเกณฑ์ระดับนั้น ต่อห้องเรียน · เส้นแดง = เกณฑ์ 60%</p>
    </div>
  );
}
