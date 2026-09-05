"use client";

import * as React from "react";
import {
  Bar,
  BarChart as RechartsBarChart,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  Cell,
} from "recharts";
import { EmptyChartPlaceholder } from "@/components/admin/EmptyChartPlaceholder";

export interface BarChartProps {
  data: any[];
  bars: {
    dataKey: string;
    name: string;
    color: string;
  }[];
  xKey: string;
  height?: number;
  /** Optional click handler for drill-down. Receives the payload of the
   * clicked bar (the original data row). When provided, bars become
   * cursor-pointer and the active bar is highlighted via `activeKey`. */
  onBarClick?: (payload: any) => void;
  /** xKey value of the currently-selected bar — rendered with reduced
   * opacity to make the selection state visible. */
  activeKey?: string;
  /** Override the empty-state message. */
  emptyMessage?: string;
}

export function BarChart({
  data,
  bars,
  xKey,
  height = 300,
  onBarClick,
  activeKey,
  emptyMessage,
}: BarChartProps) {
  // Empty-state guard: render a fixed-height placeholder so the page
  // doesn't reflow when data flips from [] to populated (CLS / axis drift).
  if (!data || data.length === 0) {
    return <EmptyChartPlaceholder height={height} message={emptyMessage} />;
  }

  return (
    <ResponsiveContainer width="100%" height={height}>
      <RechartsBarChart data={data}>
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
        {bars.map((bar) => (
          <Bar
            key={bar.dataKey}
            dataKey={bar.dataKey}
            name={bar.name}
            fill={bar.color}
            radius={[4, 4, 0, 0]}
            cursor={onBarClick ? "pointer" : undefined}
            onClick={onBarClick ? (d: any) => onBarClick(d?.payload) : undefined}
          >
            {/* Highlight the active (selected) bar; dim the rest so the
                drill-down selection is visually obvious. */}
            {onBarClick && activeKey && data.map((entry, idx) => (
              <Cell
                key={`cell-${idx}`}
                fill={entry[xKey] === activeKey ? bar.color : `${bar.color}55`}
              />
            ))}
          </Bar>
        ))}
      </RechartsBarChart>
    </ResponsiveContainer>
  );
}
