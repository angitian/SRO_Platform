"use client";

import { cn } from "@/lib/utils";
import { ChevronDown, ChevronUp, Loader2 } from "lucide-react";

interface AccordionFilterProps {
  label: string;
  icon: string;
  selectedCount: number;
  isOpen: boolean;
  onToggleOpen: () => void;
  selectedTags: Array<{ key: string; label: string }>;
  onRemoveTag: (key: string) => void;
  options: Array<{ key: string; label: string }>;
  isSelected: (key: string) => boolean;
  onToggle: (key: string) => void;
  loading: boolean;
  hasData: boolean;
  emptyMessage: string;
}

export function AccordionFilter({
  label, icon, selectedCount, isOpen, onToggleOpen,
  selectedTags, onRemoveTag, options, isSelected, onToggle,
  loading, hasData, emptyMessage,
}: AccordionFilterProps) {
  return (
    <div className="mb-2 border border-border rounded-xl overflow-hidden">
      <button
        onClick={onToggleOpen}
        className="w-full flex items-center justify-between px-3 py-2.5 bg-muted/50 hover:bg-muted transition-colors text-left"
      >
        <div className="flex items-center gap-2">
          <span className="text-xs font-semibold text-foreground">{icon} {label}</span>
          <span className="bg-indigo-100 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300 text-xxs px-2 py-0.5 rounded-full font-medium">{selectedCount} เลือก</span>
        </div>
        {isOpen ? <ChevronUp className="w-3.5 h-3.5 text-muted-foreground" /> : <ChevronDown className="w-3.5 h-3.5 text-muted-foreground" />}
      </button>
      <div className="px-3 py-2 bg-card border-t border-border/50 flex flex-wrap gap-1">
        {selectedTags.map((t) => (
          <span key={t.key} className="inline-flex items-center gap-1 bg-indigo-50 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300 text-xxs px-2 py-0.5 rounded-md border border-indigo-200 dark:border-indigo-800">
            {t.label}
            <button onClick={() => onRemoveTag(t.key)} className="hover:text-indigo-900 dark:hover:text-indigo-200 leading-none">×</button>
          </span>
        ))}
        {selectedTags.length === 0 && <span className="text-xs text-muted-foreground italic">ยังไม่เลือก</span>}
      </div>
      {isOpen && (
        <div className="px-3 py-2 bg-card border-t border-border/50 space-y-1 max-h-36 overflow-y-auto">
          {loading ? (
            <div className="flex items-center gap-2 text-muted-foreground text-sm py-2">
              <Loader2 className="w-3.5 h-3.5 animate-spin" /> กำลังโหลด...
            </div>
          ) : (
            options.map((opt) => (
              <label key={opt.key} className="flex items-center gap-2 cursor-pointer hover:bg-muted/50 px-2 py-1 rounded transition-colors">
                <input type="checkbox" checked={isSelected(opt.key)} onChange={() => onToggle(opt.key)} className="w-3.5 h-3.5 accent-indigo-600 rounded" />
                <span className="text-xs text-foreground truncate">{opt.label}</span>
              </label>
            ))
          )}
          {!loading && !hasData && (
            <span className="text-xs text-muted-foreground italic py-2 block">{emptyMessage}</span>
          )}
        </div>
      )}
    </div>
  );
}
