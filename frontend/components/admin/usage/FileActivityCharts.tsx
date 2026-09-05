"use client";

import { BarChart } from "@/components/charts/bar-chart";
import { PieChart as DonutChart } from "@/components/charts/pie-chart";
import type { FileActivitySummaryResponse } from "@/components/admin/overview/types";

const PALETTE = ["#6366f1", "#10b981", "#f59e0b", "#ec4899", "#8b5cf6", "#06b6d4", "#f97316", "#84cc16"];

interface FileActivityChartsProps {
  fileSummary: FileActivitySummaryResponse | null;
}

/** Bar chart (daily file activity) + Donut (share by action) for Tab 3. */
export function FileActivityCharts({ fileSummary }: FileActivityChartsProps) {
  // Pivot by_date → [{date, file_upload, report_export, ...}] for stacked bar.
  const byDateMap = new Map<string, Record<string, number | string>>();
  for (const row of fileSummary?.by_date ?? []) {
    const existing = byDateMap.get(row.date) ?? { date: row.date };
    existing[row.action] = ((existing[row.action] as number) ?? 0) + row.count;
    byDateMap.set(row.date, existing);
  }
  const byDate = Array.from(byDateMap.values()).sort((a, b) =>
    String(a.date) < String(b.date) ? -1 : 1,
  );

  // Collect all action keys for bar segments.
  const actionKeys = Array.from(
    new Set((fileSummary?.by_action ?? []).map((a) => a.action)),
  );
  const bars = actionKeys.map((action, i) => ({
    dataKey: action,
    name: action,
    color: PALETTE[i % PALETTE.length] ?? "#6366f1",
  }));

  // Donut data from by_action.
  const donutData = (fileSummary?.by_action ?? []).map((a, i) => ({
    name: a.action,
    value: a.count,
    color: PALETTE[i % PALETTE.length] ?? "#6366f1",
  }));

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 mb-6">
      {/* Bar: daily file activity by action */}
      <div className="bg-card border border-border rounded-xl p-5 shadow-sm">
        <p className="text-sm font-bold text-foreground mb-3">📊 กิจกรรมไฟล์รายวัน</p>
        <BarChart
          data={byDate}
          xKey="date"
          height={220}
          bars={bars.length > 0 ? bars : [{ dataKey: "count", name: "จำนวน", color: "#6366f1" }]}
          emptyMessage="ยังไม่มีข้อมูลกิจกรรมไฟล์ในช่วงเวลานี้"
        />
      </div>

      {/* Donut: share by action */}
      <div className="bg-card border border-border rounded-xl p-5 shadow-sm">
        <p className="text-sm font-bold text-foreground mb-3">🍩 สัดส่วนตามประเภทกิจกรรม</p>
        <DonutChart
          data={donutData}
          height={220}
          emptyMessage="ยังไม่มีข้อมูลสัดส่วนกิจกรรม"
        />
      </div>
    </div>
  );
}
