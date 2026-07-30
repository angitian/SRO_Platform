"use client";

import {
  LineChart,
  Line,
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

interface WeeklyTrendsChartProps {
  data: any[];
  classrooms: string[];
  loading: boolean;
}

export function WeeklyTrendsChart({ data, classrooms, loading }: WeeklyTrendsChartProps) {
  const { chartFont } = useChartFont();
  return (
    <div className="bg-card border border-border rounded-xl p-5 shadow-sm text-card-foreground">
      <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
        <div>
          <p className="text-sm font-bold text-foreground">📈 แนวโน้มคะแนนเฉลี่ยรายสัปดาห์</p>
          <p className="text-xs text-muted-foreground mt-0.5">student_performances GROUP BY week · per classroom</p>
        </div>
        <SrcBadge type="db" />
      </div>
      {loading ? (
        <div className="flex items-center justify-center h-[200px] text-muted-foreground text-sm">
          <Loader2 className="w-4 h-4 animate-spin inline mr-2" /> กำลังโหลด...
        </div>
      ) : data.length === 0 ? (
        <div className="flex items-center justify-center h-[200px] text-muted-foreground text-sm">ไม่มีข้อมูลแนวโน้มรายสัปดาห์</div>
      ) : (
        <ResponsiveContainer width="100%" height={200}>
          <LineChart data={data}>
            <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
            <XAxis dataKey="week" tick={{ fontSize: chartFont(11) }} />
            <YAxis domain={[0, 100]} tick={{ fontSize: chartFont(11) }} tickFormatter={(v) => `${v}%`} />
            <Tooltip contentStyle={{ borderRadius: 12, fontSize: chartFont(12) }} formatter={(v: number) => [`${v}%`, ""]} />
            <Legend wrapperStyle={{ fontSize: chartFont(12) }} />
            {classrooms.map((cls, i) => (
              <Line key={cls} type="monotone" dataKey={cls} stroke={CHART_COLORS[i % CHART_COLORS.length]} strokeWidth={2.5} dot={{ r: 3 }} />
            ))}
            <ReferenceLine y={60} stroke="#ef4444" strokeDasharray="4 4" label={{ value: "เกณฑ์", fontSize: chartFont(10), fill: "#ef4444" }} />
          </LineChart>
        </ResponsiveContainer>
      )}
    </div>
  );
}
