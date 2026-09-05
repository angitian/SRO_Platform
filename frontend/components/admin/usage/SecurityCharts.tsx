"use client";

import { LineChart } from "@/components/charts/line-chart";
import { PieChart as DonutChart } from "@/components/charts/pie-chart";
import type { AuthAuditSummaryResponse } from "@/components/admin/overview/types";

const PALETTE = ["#6366f1", "#10b981", "#f59e0b", "#ec4899", "#8b5cf6", "#06b6d4", "#f97316", "#84cc16"];

interface SecurityChartsProps {
  authSummary: AuthAuditSummaryResponse | null;
}

/** Line chart (login success vs fail per day) + Donut (event mix) for Tab 4. */
export function SecurityCharts({ authSummary }: SecurityChartsProps) {
  // Donut data from by_event (total per event).
  const donutData = (authSummary?.by_event ?? []).map((e, i) => ({
    name: e.event,
    value: e.total,
    color: PALETTE[i % PALETTE.length] ?? "#6366f1",
  }));

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 mb-6">
      {/* Line: login success vs fail per day */}
      <div className="bg-card border border-border rounded-xl p-5 shadow-sm">
        <p className="text-sm font-bold text-foreground mb-3">📈 Login สำเร็จ vs ล้มเหลว รายวัน</p>
        <LineChart
          data={authSummary?.by_date ?? []}
          xKey="date"
          height={220}
          lines={[
            { dataKey: "success_count", name: "สำเร็จ", color: "#10b981", strokeWidth: 2 },
            { dataKey: "failed_count", name: "ล้มเหลว", color: "#ef4444", strokeWidth: 2 },
          ]}
          emptyMessage="ยังไม่มีข้อมูล login ในช่วงเวลานี้"
        />
      </div>

      {/* Donut: event mix */}
      <div className="bg-card border border-border rounded-xl p-5 shadow-sm">
        <p className="text-sm font-bold text-foreground mb-3">🍩 สัดส่วนประเภท Audit Event</p>
        <DonutChart
          data={donutData}
          height={220}
          emptyMessage="ยังไม่มีข้อมูล audit event"
        />
      </div>
    </div>
  );
}
