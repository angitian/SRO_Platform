"use client";

import {
  ScatterChart,
  Scatter,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ZAxis,
} from "recharts";
import { SrcBadge } from "../../shared";
import { useChartFont } from "@/lib/accessibility/chart-font";

interface ScatterPoint {
  time: number;
  score: number;
  attempts: number;
  behavior: "guess" | "confused" | "normal";
  studentId: string;
}

interface BehavioralScatterProps {
  data: ScatterPoint[];
  filterAttempts: "all" | "1" | ">1";
  onFilterChange: (value: "all" | "1" | ">1") => void;
}

const BEHAVIOR_COLORS = { guess: "#f59e0b", confused: "#ef4444", normal: "#6366f1" };

export function BehavioralScatter({ data, filterAttempts, onFilterChange }: BehavioralScatterProps) {
  const { chartFont } = useChartFont();
  const filtered = data.filter((p) => {
    if (filterAttempts === "all") return true;
    if (filterAttempts === "1") return p.attempts === 1;
    if (filterAttempts === ">1") return p.attempts > 1;
    return true;
  });

  return (
    <div className="bg-card border border-border rounded-2xl p-5 shadow-sm">
      <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
        <div>
          <p className="text-sm font-bold text-foreground">📉 Behavioral Scatter (เวลา vs คะแนน + attempts)</p>
          <p className="text-xs text-muted-foreground mt-0.5">student_performances · time_taken_minutes vs percentage</p>
        </div>
        <div className="flex items-center gap-2 flex-wrap">
          <div className="flex items-center gap-1">
            <label className="text-xs text-muted-foreground">Filter:</label>
            <select
              value={filterAttempts}
              onChange={(e) => onFilterChange(e.target.value as any)}
              className="text-xs border border-input bg-transparent rounded-lg px-2 py-1"
            >
              <option value="all">ทั้งหมด</option>
              <option value="1">attempts=1</option>
              <option value=">1">attempts&gt;1</option>
            </select>
          </div>
          <SrcBadge type="db" />
        </div>
      </div>
      <ResponsiveContainer width="100%" height={300}>
        <ScatterChart margin={{ top: 20, right: 20, bottom: 20, left: 20 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
          <XAxis dataKey="time" name="เวลา (นาที)" unit=" นาที" tick={{ fontSize: chartFont(11) }} />
          <YAxis dataKey="score" name="คะแนน" unit="%" domain={[0, 100]} tick={{ fontSize: chartFont(11) }} />
          <ZAxis dataKey="attempts" range={[50, 200]} />
          <Tooltip
            cursor={{ strokeDasharray: "3 3" }}
            contentStyle={{ borderRadius: 8, fontSize: chartFont(12) }}
            formatter={(value: any, name: string) => {
              if (name === "คะแนน") return [`${value}%`, name];
              if (name === "เวลา (นาที)") return [`${value} นาที`, name];
              return [value, name];
            }}
          />
          <Scatter name="อาจเดา" data={filtered.filter((d) => d.behavior === "guess")} fill={BEHAVIOR_COLORS.guess} shape="circle" />
          <Scatter name="สับสน" data={filtered.filter((d) => d.behavior === "confused")} fill={BEHAVIOR_COLORS.confused} shape="circle" />
          <Scatter name="ปกติ" data={filtered.filter((d) => d.behavior === "normal")} fill={BEHAVIOR_COLORS.normal} shape="circle" />
        </ScatterChart>
      </ResponsiveContainer>
      <div className="flex items-center gap-4 mt-3 text-xs text-muted-foreground flex-wrap">
        <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded-full bg-amber-500 inline-block" />อาจเดา (เวลาน้อย + คะแนนสูง)</span>
        <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded-full bg-red-500 inline-block" />สับสน (เวลามาก + คะแนนต่ำ)</span>
        <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded-full bg-indigo-500 inline-block" />ปกติ</span>
      </div>
    </div>
  );
}
