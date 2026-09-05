"use client";

import { PieChart } from "@/components/charts/pie-chart";
import type { LLMUsageSummary } from "./types";

interface CostDonutsProps {
  llmSummary: LLMUsageSummary | null;
}

const PALETTE = ["#6366f1", "#10b981", "#f59e0b", "#ec4899", "#8b5cf6", "#06b6d4", "#f97316", "#84cc16"];

/** Two donuts side-by-side: cost share by task type + by provider. */
export function CostDonuts({ llmSummary }: CostDonutsProps) {
  const byTask = llmSummary?.by_task_type
    ? Object.entries(llmSummary.by_task_type).map(([task, data], i) => ({
        name: task,
        value: Number(data.cost_thb || 0),
        color: PALETTE[i % PALETTE.length] ?? "#6366f1",
      }))
    : [];

  const byProvider = llmSummary?.by_provider
    ? Object.entries(llmSummary.by_provider).map(([provider, data], i) => ({
        name: provider,
        value: Number(data.cost_thb || 0),
        color: PALETTE[(i + 2) % PALETTE.length] ?? "#6366f1",
      }))
    : [];

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-6">
      <DonutCard
        title="🍩 ค่าใช้จ่ายตามประเภทงาน"
        data={byTask}
        emptyMessage="ยังไม่มีข้อมูลค่าใช้จ่ายรายประเภทงาน"
      />
      <DonutCard
        title="🍩 ค่าใช้จ่ายตาม Provider"
        data={byProvider}
        emptyMessage="ยังไม่มีข้อมูลค่าใช้จ่ายราย Provider"
      />
    </div>
  );
}

function DonutCard({
  title,
  data,
  emptyMessage,
}: {
  title: string;
  data: { name: string; value: number; color: string }[];
  emptyMessage: string;
}) {
  return (
    <div className="bg-card border border-border rounded-xl p-5 shadow-sm">
      <p className="text-sm font-bold text-foreground mb-3">{title}</p>
      <PieChart data={data} height={220} emptyMessage={emptyMessage} />
    </div>
  );
}
