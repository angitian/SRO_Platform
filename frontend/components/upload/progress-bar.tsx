"use client";

import * as React from "react";
import { cn } from "@/lib/utils";

export interface ProgressBarProps extends React.HTMLAttributes<HTMLDivElement> {
  progress: number;
  color?: string;
}

export function ProgressBar({ progress, color = "bg-primary", className, ...props }: ProgressBarProps) {
  return (
    <div className={cn("w-full bg-secondary rounded-full h-2 overflow-hidden", className)} {...props}>
      <div
        className={cn("h-full transition-all duration-300", color)}
        style={{ width: `${Math.min(100, Math.max(0, progress))}%` }}
      />
    </div>
  );
}
