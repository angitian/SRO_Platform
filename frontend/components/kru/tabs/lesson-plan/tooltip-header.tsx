"use client";

import { cn } from "@/lib/utils";
import { HelpCircle } from "lucide-react";

export function TooltipHeader({ label, tooltip, align = "center" }: { label: string; tooltip: string; align?: "left" | "center" | "right" }) {
  return (
    <div
      className={cn(
        "inline-flex items-center gap-1 group relative cursor-help whitespace-nowrap py-0.5",
        align === "left" && "justify-start",
        align === "center" && "justify-center",
        align === "right" && "justify-end"
      )}
    >
      <span className="font-semibold text-muted-foreground text-xs">{label}</span>
      <HelpCircle className="w-3.5 h-3.5 text-muted-foreground group-hover:text-indigo-600 dark:group-hover:text-indigo-400 transition-colors shrink-0" />
      <div
        className={cn(
          "absolute top-full mt-1.5 hidden group-hover:block w-56 p-2.5 bg-slate-900 text-slate-50 text-xs-minus font-normal leading-relaxed rounded-xl shadow-2xl z-[999] pointer-events-none text-center whitespace-normal border border-slate-700/80 drop-shadow-2xl",
          align === "left" && "left-0 translate-x-0 text-left",
          align === "center" && "left-1/2 -translate-x-1/2 text-center",
          align === "right" && "right-0 translate-x-0 text-right"
        )}
      >
        <div
          className={cn(
            "absolute bottom-full border-4 border-transparent border-b-slate-900",
            align === "left" && "left-4",
            align === "center" && "left-1/2 -translate-x-1/2",
            align === "right" && "right-4"
          )}
        />
        {tooltip}
      </div>
    </div>
  );
}
