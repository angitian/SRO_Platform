"use client";

import { BarChart } from "@/components/charts/bar-chart";
import { Loader2 } from "lucide-react";
import type { PerSchoolUsage } from "@/components/admin/usage/types";

interface SchoolUsageBarChartProps {
  perSchool: PerSchoolUsage[];
  loading: boolean;
  /** Currently-selected school_id (drill-down highlight). */
  activeSchoolId?: string;
  /** Called when the user clicks a bar (drill-down). */
  onSchoolClick?: (school: PerSchoolUsage) => void;
}

const PALETTE = ["#6366f1", "#10b981", "#f59e0b", "#ec4899", "#8b5cf6", "#06b6d4", "#f97316", "#84cc16", "#0ea5e9", "#a855f7"];

/** Bar chart: top-10 schools by LLM cost, with drill-down click. */
export function SchoolUsageBarChart({
  perSchool,
  loading,
  activeSchoolId,
  onSchoolClick,
}: SchoolUsageBarChartProps) {
  // Sort by cost desc, take top 10, and attach a stable color per school.
  const top = [...perSchool]
    .sort((a, b) => b.cost_thb - a.cost_thb)
    .slice(0, 10)
    .map((s, i) => ({
      school_id: s.school_id,
      school_name: s.school_name || "—",
      cost_thb: s.cost_thb,
      color: PALETTE[i % PALETTE.length] ?? "#6366f1",
    }));

  // Find the active school's name for highlight matching (BarChart matches
  // on xKey value, which is school_name here).
  const activeName = activeSchoolId
    ? top.find((s) => s.school_id === activeSchoolId)?.school_name
    : undefined;

  return (
    <div className="bg-card border border-border rounded-xl p-5 shadow-sm">
      <div className="mb-3">
        <p className="text-sm font-bold text-foreground">📊 ค่าใช้จ่ายรายโรงเรียน (Top 10)</p>
        <p className="text-xs text-muted-foreground mt-0.5">
          {onSchoolClick ? "คลิกแท่งเพื่อกรองตารางข้างล่าง" : "เรียงตามค่าใช้จ่ายสูงสุด"}
        </p>
      </div>
      {loading ? (
        <div className="flex items-center justify-center h-[200px] text-muted-foreground text-sm">
          <Loader2 className="w-4 h-4 animate-spin inline mr-2" /> กำลังโหลด...
        </div>
      ) : (
        <BarChart
          data={top}
          xKey="school_name"
          height={200}
          bars={[{ dataKey: "cost_thb", name: "ค่าใช้จ่าย (฿)", color: "#6366f1" }]}
          onBarClick={
            onSchoolClick
              ? (payload) => {
                  const school = perSchool.find((s) => s.school_name === payload?.school_name);
                  if (school) onSchoolClick(school);
                }
              : undefined
          }
          activeKey={activeName}
          emptyMessage="ยังไม่มีข้อมูลรายโรงเรียน"
        />
      )}
    </div>
  );
}
