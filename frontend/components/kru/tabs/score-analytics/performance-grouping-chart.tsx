"use client";

import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip } from "recharts";
import { cn } from "@/lib/utils";

const DONUT_COLORS = {
  high: "#10b981",
  medium: "#f59e0b",
  low: "#ef4444",
};

interface PerformanceGroupingChartProps {
  grouping: any;
}

export function PerformanceGroupingChart({ grouping }: PerformanceGroupingChartProps) {
  if (!grouping) return null;

  const donutData = [
    { name: "เก่ง (80%+)", value: grouping.high?.count || 0, color: DONUT_COLORS.high },
    { name: "ปานกลาง (60-79%)", value: grouping.medium?.count || 0, color: DONUT_COLORS.medium },
    { name: "ต้องปรับปรุง (<60%)", value: grouping.low?.count || 0, color: DONUT_COLORS.low },
  ].filter(d => d.value > 0);

  return (
    <div className="bg-card border border-border rounded-xl p-5 shadow-sm space-y-4 text-card-foreground">
      <h3 className="text-sm font-bold text-foreground">การกระจายผลสัมฤทธิ์ทางการเรียน</h3>
      <div className="flex flex-col sm:flex-row items-center gap-6">
        <div className="w-36 h-36 shrink-0">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={donutData}
                cx="50%"
                cy="50%"
                innerRadius={45}
                outerRadius={60}
                paddingAngle={3}
                dataKey="value"
              >
                {donutData.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={entry.color} />
                ))}
              </Pie>
              <Tooltip formatter={(value) => `${value} คน`} />
            </PieChart>
          </ResponsiveContainer>
        </div>
        <div className="flex-1 space-y-3.5 w-full">
          {[
            { label: "เก่ง (80%+)", data: grouping.high, color: "bg-emerald-500" },
            { label: "ปานกลาง (60-79%)", data: grouping.medium, color: "bg-amber-500" },
            { label: "ต้องปรับปรุง (<60%)", data: grouping.low, color: "bg-red-500" },
          ].map((g) => (
            <div key={g.label} className="flex items-center justify-between text-xs gap-3">
              <span className="text-muted-foreground w-28 shrink-0 flex items-center gap-1.5">
                <span className={cn("w-2.5 h-2.5 rounded-full", g.color)} />
                {g.label}
              </span>
              <div className="flex-1 h-3.5 bg-muted rounded-full overflow-hidden">
                <div className={g.color + " h-full rounded-full"} style={{ width: `${g.data?.pct || 0}%` }} />
              </div>
              <span className="font-bold text-foreground w-20 text-right">{g.data?.count || 0} คน ({g.data?.pct || 0}%)</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
