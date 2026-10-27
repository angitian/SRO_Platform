"use client";

// A single lesson-block chip (draggable) used in grid cells, unplaced trays
// and the variant-day editor.

import { Lock, Scissors, Sparkles } from "lucide-react";
import { cn } from "@/lib/utils";
import { subjectStyle } from "./subjectColors";

export type BlockMode = "master" | "pinned" | "solved" | "cut" | "draft";

interface BlockCardProps {
  subject?: string | null;
  teacher?: string | null;
  room?: string | null;
  isHomeroom?: boolean;
  isDoublePeriod?: boolean;
  isOutdoorPe?: boolean;
  isHeavySubject?: boolean;
  mode?: BlockMode;
  compact?: boolean;
  draggable?: boolean;
  onDragStart?: () => void;
  onClick?: () => void;
  className?: string;
  title?: string;
}

export function BlockCard({
  subject,
  teacher,
  room,
  isHomeroom,
  isDoublePeriod,
  isOutdoorPe,
  isHeavySubject,
  mode = "master",
  compact,
  draggable,
  onDragStart,
  onClick,
  className,
  title,
}: BlockCardProps) {
  const style = subjectStyle(subject, isHomeroom) ?? { bg: "bg-slate-100", border: "border-slate-300", text: "text-slate-700" };
  const muted = mode === "cut";
  return (
    <div
      draggable={draggable}
      onDragStart={onDragStart}
      onClick={onClick}
      title={title}
      className={cn(
        "group cursor-grab select-none rounded-md border px-1.5 py-1 text-left transition-shadow hover:shadow-sm",
        style.bg,
        style.border,
        style.text,
        muted && "opacity-45 grayscale",
        mode === "pinned" && "ring-1 ring-violet-400",
        mode === "solved" && "ring-1 ring-sky-400",
        className
      )}
    >
      <div className={cn("flex items-start justify-between gap-1", compact ? "text-xs" : "text-sm")}>
        <span className="line-clamp-2 font-semibold leading-tight">
          {subject || "—"}
          {isDoublePeriod && <span className="ml-0.5 text-xs opacity-60">×2</span>}
        </span>
        {mode === "pinned" && <Lock className="h-3 w-3 shrink-0 text-violet-600" aria-label="ตรึง" />}
        {mode === "solved" && <Sparkles className="h-3 w-3 shrink-0 text-sky-600" aria-label="จัดใหม่" />}
        {mode === "cut" && <Scissors className="h-3 w-3 shrink-0 text-slate-500" aria-label="ตัดออก" />}
      </div>
      <div className={cn("truncate opacity-70", compact ? "text-xs" : "text-xs")}>
        {teacher || "—"}
      </div>
      {(room || isOutdoorPe || isHeavySubject) && (
        <div className={cn("mt-0.5 flex flex-wrap gap-0.5", compact ? "text-xs" : "text-xs")}>
          {room && <span className="rounded bg-black/5 px-1">{room}</span>}
          {isOutdoorPe && <span className="rounded bg-orange-200/70 px-1 text-orange-700">กลางแจ้ง</span>}
          {isHeavySubject && <span className="rounded bg-sky-200/70 px-1 text-sky-700">หนัก</span>}
        </div>
      )}
    </div>
  );
}
