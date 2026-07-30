"use client";

import { cn } from "@/lib/utils";
import { SrcBadge } from "../shared";

interface AiNarrativeProps {
  narrativeText: string;
  narrativeEditable: boolean;
  onTextChange: (text: string) => void;
  onToggleEdit: () => void;
  onRunAI: () => void;
}

export function AiNarrative({
  narrativeText, narrativeEditable, onTextChange, onToggleEdit, onRunAI,
}: AiNarrativeProps) {
  return (
    <div className="bg-purple-50/40 dark:bg-purple-950/20 border border-purple-100/80 dark:border-purple-800/60 rounded-2xl p-5 shadow-sm">
      <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
        <div>
          <p className="text-sm font-bold text-foreground">🤖 AI Narrative (performance_analysis)</p>
          <p className="text-xs text-muted-foreground mt-0.5">วิเคราะห์ผลการเรียน จุดแข็ง/ปรับปรุง/แนวโน้ม</p>
        </div>
        <div className="flex items-center gap-2 flex-wrap">
          <SrcBadge type="ai" />
          <SrcBadge type="edit" />
          <button
            onClick={onRunAI}
            className="bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-bold px-3 py-2 rounded-xl flex items-center gap-1.5 transition-all shadow-sm"
          >
            ▶ สร้าง AI Narrative
          </button>
          <button
            onClick={onToggleEdit}
            className="bg-muted hover:bg-muted/80 text-foreground text-xs font-bold px-3 py-2 rounded-xl transition-all"
          >
            ✍️ {narrativeEditable ? "ปิดแก้ไข" : "Edit"}
          </button>
        </div>
      </div>
      <textarea
        value={narrativeText}
        onChange={(e) => onTextChange(e.target.value)}
        readOnly={!narrativeEditable}
        rows={4}
        className={cn(
          "w-full border rounded-xl p-4 text-sm text-foreground resize-none outline-none transition-all mb-4",
          narrativeEditable ? "bg-background border-input focus:ring-2 focus:ring-purple-300 border-purple-300 dark:border-purple-700" : "bg-muted/50 border-purple-100/30 dark:border-purple-800/40"
        )}
      />
    </div>
  );
}
