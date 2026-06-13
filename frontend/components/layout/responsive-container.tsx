"use client";

import { ReactNode } from "react";

export interface ResponsiveContainerProps {
  children: ReactNode;
  maxWidth?: string;
  padding?: string;
  className?: string;
}

export function ResponsiveContainer({
  children,
  maxWidth = "max-w-7xl",
  padding = "p-4 sm:p-6 lg:p-8 xl:p-10 2xl:p-12",
  className = "",
}: ResponsiveContainerProps) {
  const containerClasses = [
    "mx-auto",
    maxWidth,
    padding,
    className,
  ].filter(Boolean).join(" ");

  return (
    <div className={containerClasses}>
      {children}
    </div>
  );
}
