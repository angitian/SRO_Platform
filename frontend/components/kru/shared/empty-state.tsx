"use client";

export function EmptyState({ label }: { label: string }) {
  return (
    <div className="flex items-center justify-center py-16 text-muted-foreground text-sm">
      {label}
    </div>
  );
}
