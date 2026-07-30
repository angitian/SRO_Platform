"use client";

import { cn } from "@/lib/utils";

export type SrcBadgeType = "db" | "ai" | "edit";

const cfg: Record<SrcBadgeType, string> = {
  db: "bg-blue-100 text-blue-700",
  ai: "bg-purple-100 text-purple-700",
  edit: "bg-teal-100 text-teal-700",
};

const label: Record<SrcBadgeType, string> = {
  db: "🗄️ DB ทันที",
  ai: "🤖 AI วิเคราะห์",
  edit: "✍️ แก้ไขได้",
};

export function SrcBadge({ type }: { type: SrcBadgeType }) {
  return (
    <span className={cn("inline-flex items-center gap-1 text-xs px-2 py-0.5 rounded-full font-medium shrink-0", cfg[type])}>
      {label[type]}
    </span>
  );
}
