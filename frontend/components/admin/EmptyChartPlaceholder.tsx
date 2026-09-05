"use client";

import { BarChart2 } from "lucide-react";

interface EmptyChartPlaceholderProps {
  /** Pixel height — must match the chart's height so the page doesn't
   * jump when the data flips from empty to populated (layout-shift guard). */
  height?: number;
  /** Optional Thai message; defaults to a generic "no data in this window". */
  message?: string;
  /** Optional smaller sub-label, e.g. "ลองเปลี่ยนช่วงเวลา" */
  hint?: string;
}

/**
 * Placeholder rendered by the reusable chart wrappers
 * (`components/charts/{bar,line,area,pie}-chart.tsx`) when `data` is empty.
 *
 * Why a dedicated component instead of inline JSX in each chart:
 *  - single source of truth for the empty-state copy + a11y attributes
 *  - height is kept identical to the chart so the surrounding grid/cards
 *    don't reflow when data arrives (prevents CLS / "axis drift" on Recharts)
 *  - screen-reader friendly: role="img" + aria-label, no focusable control
 */
export function EmptyChartPlaceholder({
  height = 300,
  message = "ยังไม่มีข้อมูลในช่วงเวลานี้",
  hint,
}: EmptyChartPlaceholderProps) {
  return (
    <div
      className="flex flex-col items-center justify-center text-center rounded-xl border border-dashed border-border bg-muted/20 text-muted-foreground"
      style={{ height }}
      role="img"
      aria-label={message}
    >
      <BarChart2 className="w-8 h-8 mb-2 opacity-40" aria-hidden />
      <p className="text-sm font-medium">{message}</p>
      {hint && <p className="text-xs mt-1 opacity-80">{hint}</p>}
    </div>
  );
}
