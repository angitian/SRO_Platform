"use client";

import { PieChart } from "@/components/charts/pie-chart";

interface QueueDonutProps {
  pending: number;
  processing: number;
  completed: number;
  failed: number;
  title: string;
}

/** Donut chart for pipeline queue status (pending/processing/completed/failed). */
export function QueueDonut({ pending, processing, completed, failed, title }: QueueDonutProps) {
  const data = [
    { name: "Pending", value: pending, color: "#f59e0b" },
    { name: "Processing", value: processing, color: "#6366f1" },
    { name: "Completed", value: completed, color: "#10b981" },
    { name: "Failed", value: failed, color: "#ef4444" },
  ];

  return (
    <div className="bg-card border border-border rounded-xl p-5 shadow-sm">
      <p className="text-sm font-bold text-foreground mb-3">{title}</p>
      <PieChart
        data={data}
        height={180}
        emptyMessage="ยังไม่มีข้อมูลคิว"
      />
    </div>
  );
}
