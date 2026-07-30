"use client";

import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine,
  Cell,
} from "recharts";
import { Loader2 } from "lucide-react";
import { SrcBadge } from "../../shared";
import { useChartFont } from "@/lib/accessibility/chart-font";

function hakeColor(g: number) {
  if (g >= 0.7) return "#10b981";
  if (g >= 0.3) return "#f59e0b";
  return "#ef4444";
}

interface HakeRow {
  studentId: string;
  pre: number;
  post: number;
  gain: number;
}

interface HakeGainChartProps {
  data: HakeRow[];
  loading: boolean;
}

export function HakeGainChart({ data, loading }: HakeGainChartProps) {
  const { chartFont } = useChartFont();
  const chartData = data.map((r) => ({
    name: r.studentId,
    "g-value": parseFloat(r.gain.toFixed(2)),
    fill: hakeColor(r.gain),
  }));

  return (
    <div className="bg-card border border-border rounded-2xl p-5 shadow-sm">
      <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
        <div>
          <p className="text-sm font-bold text-foreground">📈 ดัชนีพัฒนาการเรียนรู้แท้จริง (Hake's Normalized Gain)</p>
          <p className="text-xs text-muted-foreground mt-0.5">g = (post − pre) / (100 − pre) · per student</p>
        </div>
        <SrcBadge type="db" />
      </div>
      {loading ? (
        <div className="flex items-center justify-center h-[200px] text-muted-foreground text-sm">
          <Loader2 className="w-4 h-4 animate-spin inline mr-2" /> กำลังโหลด...
        </div>
      ) : chartData.length === 0 ? (
        <div className="flex items-center justify-center h-[200px] text-muted-foreground text-sm">ไม่มีข้อมูล Hake's Gain (ต้องมีอย่างน้อย 2 ครั้งการทดสอบ)</div>
      ) : (
        <ResponsiveContainer width="100%" height={200}>
          <BarChart data={chartData} barSize={28}>
            <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
            <XAxis dataKey="name" tick={{ fontSize: chartFont(10) }} />
            <YAxis domain={[0, 1]} tick={{ fontSize: chartFont(11) }} tickFormatter={(v) => v.toFixed(1)} />
            <Tooltip
              contentStyle={{ borderRadius: 12, fontSize: chartFont(12) }}
              formatter={(v: number) => [v.toFixed(2), "g-value"]}
            />
            <ReferenceLine y={0.7} stroke="#10b981" strokeDasharray="4 4" label={{ value: "สูง (0.7)", fontSize: chartFont(10), fill: "#10b981" }} />
            <ReferenceLine y={0.3} stroke="#f59e0b" strokeDasharray="4 4" label={{ value: "ต่ำ (0.3)", fontSize: chartFont(10), fill: "#f59e0b" }} />
            <Bar dataKey="g-value" radius={[4, 4, 0, 0]}>
              {chartData.map((entry, index) => (
                <Cell key={`bar-${index}`} fill={entry.fill} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      )}
      <div className="flex items-center gap-5 mt-3 text-xs text-muted-foreground flex-wrap">
        <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded-full bg-emerald-500 inline-block" />g ≥ 0.7 = พัฒนาการสูง</span>
        <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded-full bg-amber-400 inline-block" />g 0.3–0.7 = ปานกลาง</span>
        <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded-full bg-red-400 inline-block" />g &lt;0.3 = ต้องช่วยเหลือเร่งด่วน</span>
      </div>
    </div>
  );
}
