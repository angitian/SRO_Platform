"use client";

import * as React from "react";
import {
  Pie,
  PieChart as RechartsPieChart,
  Cell,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from "recharts";
import { EmptyChartPlaceholder } from "@/components/admin/EmptyChartPlaceholder";

export interface PieChartProps {
  data: {
    name: string;
    value: number;
    color: string;
  }[];
  height?: number;
  emptyMessage?: string;
}

export function PieChart({ data, height = 300, emptyMessage }: PieChartProps) {
  // Empty-state guard — fixed-height placeholder prevents CLS.
  // Also covers the all-zero case (no slice to render) by filtering first.
  const nonZero = (data || []).filter((d) => d.value > 0);
  if (nonZero.length === 0) {
    return <EmptyChartPlaceholder height={height} message={emptyMessage} />;
  }

  return (
    <ResponsiveContainer width="100%" height={height}>
      <RechartsPieChart>
        <Pie
          data={nonZero}
          cx="50%"
          cy="50%"
          labelLine={false}
          label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
          outerRadius={80}
          fill="#8884d8"
          dataKey="value"
        >
          {nonZero.map((entry, index) => (
            <Cell key={`cell-${index}`} fill={entry.color} />
          ))}
        </Pie>
        <Tooltip
          contentStyle={{
            backgroundColor: "hsl(var(--background))",
            border: "1px solid hsl(var(--border))",
            borderRadius: "0.5rem",
          }}
        />
        <Legend />
      </RechartsPieChart>
    </ResponsiveContainer>
  );
}
