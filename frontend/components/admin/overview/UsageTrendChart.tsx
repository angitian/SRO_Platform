"use client";

import { AreaChart } from "@/components/charts/area-chart";
import { Loader2 } from "lucide-react";
import type { UsageTimeSeriesPoint } from "./types";

interface UsageTrendChartProps {
  series: UsageTimeSeriesPoint[];
  loading: boolean;
}

/** Area chart: daily LLM requests + cost trend (overview landing page). */
export function UsageTrendChart({ series, loading }: UsageTrendChartProps) {
  return (
    <div className="bg-card border border-border rounded-xl p-5 shadow-sm">
      <div className="mb-3">
        <p className="text-sm font-bold text-foreground">📈 แนวโน้มการใช้ LLM รายวัน</p>
        <p className="text-xs text-muted-foreground mt-0.5">
          จำนวนคำขอและค่าใช้จ่ายตามวัน (เวลาท้องถิ่น)
        </p>
      </div>
      {loading ? (
        <div className="flex items-center justify-center h-[200px] text-muted-foreground text-sm">
          <Loader2 className="w-4 h-4 animate-spin inline mr-2" /> กำลังโหลด...
        </div>
      ) : (
        <AreaChart
          data={series}
          xKey="date"
          height={200}
          areas={[
            { dataKey: "requests", name: "คำขอ", color: "#6366f1" },
            { dataKey: "failed", name: "ล้มเหลว", color: "#ef4444" },
          ]}
          emptyMessage="ยังไม่มีข้อมูลการใช้ LLMในช่วงเวลานี้"
        />
      )}
    </div>
  );
}
