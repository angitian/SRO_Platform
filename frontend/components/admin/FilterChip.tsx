"use client";

import { X } from "lucide-react";

interface FilterChipProps {
  /** Display label shown inside the chip, e.g. "โรงเรียนสมบูรณ์วิทย์". */
  label: string;
  /** Optional prefix shown before the label, e.g. "ตัวกรอง". */
  prefix?: string;
  /** Called when the user clicks the ✕ button or presses Esc. */
  onClear: () => void;
}

/**
 * Pill-shaped "active filter" indicator shown above a table when the user
 * has drilled down by clicking a bar/slice in a chart above it.
 *
 * Why a real <button> (not a <div>): keyboard + screen-reader users can
 * dismiss the filter with Enter/Space/Esc — same a11y bar as the rest of
 * the admin UI (AGENTS.md accessibility components).
 *
 * Escape handling: the parent page should also clear the filter on Esc
 * via a window listener; this component only emits onClear on click.
 */
export function FilterChip({ label, prefix = "ตัวกรอง", onClear }: FilterChipProps) {
  return (
    <div
      className="inline-flex items-center gap-2 rounded-full bg-primary/10 border border-primary/30 px-3 py-1 text-sm text-foreground"
      role="status"
      aria-live="polite"
    >
      <span className="text-muted-foreground text-xs">{prefix}:</span>
      <span className="font-medium">{label}</span>
      <button
        type="button"
        onClick={onClear}
        className="inline-flex items-center justify-center w-5 h-5 rounded-full hover:bg-primary/20 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
        aria-label={`ปลดตัวกรอง ${label}`}
        title="ปลดตัวกรอง"
      >
        <X className="w-3.5 h-3.5" aria-hidden />
      </button>
    </div>
  );
}
