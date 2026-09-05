"use client";

import { AreaChart } from "@/components/charts/area-chart";
import type { UsageTimeSeriesPoint } from "@/components/admin/overview/types";

interface UsageTrendChartProps {
  series: UsageTimeSeriesPoint[];
}

/** Area chart: daily LLM requests + cost trend (usage page Tab 1). */
export function UsageTrendChart({ series }: UsageTrendChartProps) {
  return (
    <div className="bg-card border border-border rounded-xl p-5 shadow-sm mb-6">
      <div className="mb-3">
        <p className="text-sm font-bold text-foreground">📈 แนวโน้มการใช้ LLM รายวัน</p>
        <p className="text-xs text-muted-foreground mt-0.5">
          จำนวนคำขอและค่าใช้จ่ายตามวัน (เวลาท้องถิ่น Asia/Bangkok)
        </p>
      </div>
      <AreaChart
        data={series}
        xKey="date"
        height={250}
        areas={[
          { dataKey: "requests", name: "คำขอ", color: "#6366f1" },
          { dataKey: "failed", name: "ล้มเหลว", color: "#ef4444" },
        ]}
        emptyMessage="ยังไม่มีข้อมูลการใช้ LLM ในช่วงเวลานี้"
      />
    </div>
  );
}
