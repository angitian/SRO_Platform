"use client";

import { ReactNode } from "react";

export interface ResponsiveGridProps {
  children: ReactNode;
  cols?: {
    mobile?: number;
    tablet?: number;
    desktop?: number;
    large?: number;
    ultraWide?: number;
  };
  gap?: string;
  className?: string;
}

export function ResponsiveGrid({
  children,
  cols = { mobile: 1, tablet: 2, desktop: 3, large: 4, ultraWide: 6 },
  gap = "gap-4",
  className = "",
}: ResponsiveGridProps) {
  // Map column counts to Tailwind grid classes
  const getGridCols = (n: number) => {
    const colMap: Record<number, string> = {
      1: "grid-cols-1",
      2: "grid-cols-2",
      3: "grid-cols-3",
      4: "grid-cols-4",
      5: "grid-cols-5",
      6: "grid-cols-6",
      12: "grid-cols-12",
    };
    return colMap[n] || `grid-cols-${Math.min(n, 12)}`;
  };

  const gridClasses = [
    "grid",
    getGridCols(cols.mobile ?? 1),
    `sm:${getGridCols(cols.tablet ?? 2)}`,
    `lg:${getGridCols(cols.desktop ?? 3)}`,
    `xl:${getGridCols(cols.large ?? 4)}`,
    `2xl:${getGridCols(cols.ultraWide ?? 6)}`,
    gap,
    className,
  ].filter(Boolean).join(" ");

  return (
    <div className={gridClasses}>
      {children}
    </div>
  );
}
