"use client";

import { cn } from "@/lib/utils";

export interface SubTabItem {
  key: string;
  label: string;
  icon?: string;
}

export function SubTabBar({
  tabs,
  activeKey,
  onChange,
}: {
  tabs: SubTabItem[];
  activeKey: string;
  onChange: (key: string) => void;
}) {
  return (
    <div className="flex items-center gap-1 mb-5 border-b border-border overflow-x-auto">
      {tabs.map((t) => (
        <button
          key={t.key}
          onClick={() => onChange(t.key)}
          className={cn(
            "px-4 py-2.5 text-sm font-medium border-b-2 transition-all whitespace-nowrap",
            activeKey === t.key
              ? "border-indigo-600 dark:border-indigo-400 text-indigo-700 dark:text-indigo-400"
              : "border-transparent text-muted-foreground hover:text-foreground hover:border-muted-foreground/30"
          )}
        >
          {t.icon && <span className="mr-1.5">{t.icon}</span>}
          {t.label}
        </button>
      ))}
    </div>
  );
}
