"use client";

import { TableSkeleton } from "./skeleton";

export function LoadingState({ label }: { label: string }) {
  return (
    <div className="space-y-2">
      {label && <p className="text-xs text-muted-foreground font-medium animate-pulse">{label}</p>}
      <TableSkeleton />
    </div>
  );
}
