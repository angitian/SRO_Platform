"use client";

import * as React from "react";
import {
  Area,
  AreaChart as RechartsAreaChart,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from "recharts";
import { EmptyChartPlaceholder } from "@/components/admin/EmptyChartPlaceholder";

export interface AreaChartProps {
  data: any[];
  areas: {
    dataKey: string;
    name: string;
    color: string;
  }[];
  xKey: string;
  height?: number;
  emptyMessage?: string;
}

export function AreaChart({ data, areas, xKey, height = 300, emptyMessage }: AreaChartProps) {
  // Empty-state guard — fixed-height placeholder prevents CLS / axis drift.
  if (!data || data.length === 0) {
    return <EmptyChartPlaceholder height={height} message={emptyMessage} />;
  }

  return (
    <ResponsiveContainer width="100%" height={height}>
      <RechartsAreaChart data={data}>
        <CartesianGrid strokeDasharray="3 3" className="stroke-muted" />
        <XAxis
          dataKey={xKey}
          className="text-xs"
          stroke="hsl(var(--muted-foreground))"
        />
        <YAxis
          className="text-xs"
          stroke="hsl(var(--muted-foreground))"
        />
        <Tooltip
          contentStyle={{
            backgroundColor: "hsl(var(--background))",
            border: "1px solid hsl(var(--border))",
            borderRadius: "0.5rem",
          }}
        />
        <Legend />
        {areas.map((area) => (
          <Area
            key={area.dataKey}
            type="monotone"
            dataKey={area.dataKey}
            name={area.name}
            stroke={area.color}
            fill={area.color}
            fillOpacity={0.3}
          />
        ))}
      </RechartsAreaChart>
    </ResponsiveContainer>
  );
}
