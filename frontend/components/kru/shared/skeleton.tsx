"use client";

import { cn } from "@/lib/utils";

export function Skeleton({ className, ...props }: React.HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={cn("animate-pulse rounded-md bg-slate-200/80 dark:bg-slate-800/80", className)}
      {...props}
    />
  );
}

export function CardSkeleton() {
  return (
    <div className="border border-border rounded-2xl p-6 bg-card shadow-sm space-y-4">
      <div className="flex justify-between items-center">
        <Skeleton className="h-5 w-1/3" />
        <Skeleton className="h-4 w-12 rounded-full" />
      </div>
      <div className="space-y-2">
        <Skeleton className="h-4 w-full" />
        <Skeleton className="h-4 w-5/6" />
        <Skeleton className="h-4 w-2/3" />
      </div>
    </div>
  );
}

export function GraphSkeleton() {
  return (
    <div className="border border-border rounded-2xl p-6 bg-card shadow-sm space-y-4 h-[300px] flex flex-col justify-between">
      <div className="flex justify-between items-center">
        <Skeleton className="h-5 w-1/4" />
        <Skeleton className="h-4 w-16" />
      </div>
      <div className="flex items-end gap-3 h-full pt-4">
        <Skeleton className="h-[60%] w-full" />
        <Skeleton className="h-[80%] w-full" />
        <Skeleton className="h-[40%] w-full" />
        <Skeleton className="h-[95%] w-full" />
        <Skeleton className="h-[70%] w-full" />
      </div>
    </div>
  );
}

export function TableSkeleton() {
  return (
    <div className="border border-border rounded-2xl p-6 bg-card shadow-sm space-y-4">
      <div className="flex justify-between items-center mb-2">
        <Skeleton className="h-5 w-1/4" />
        <Skeleton className="h-4 w-12" />
      </div>
      <div className="space-y-3">
        <div className="flex gap-4 border-b border-border pb-2">
          <Skeleton className="h-4 w-1/4" />
          <Skeleton className="h-4 w-1/4" />
          <Skeleton className="h-4 w-1/4" />
          <Skeleton className="h-4 w-1/4" />
        </div>
        {Array.from({ length: 5 }).map((_, i) => (
          <div key={i} className="flex gap-4">
            <Skeleton className="h-4 w-1/4" />
            <Skeleton className="h-4 w-1/4" />
            <Skeleton className="h-4 w-1/4" />
            <Skeleton className="h-4 w-1/4" />
          </div>
        ))}
      </div>
    </div>
  );
}
