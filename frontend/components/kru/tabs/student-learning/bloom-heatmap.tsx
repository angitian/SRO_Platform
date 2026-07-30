"use client";

import { cn } from "@/lib/utils";
import { Loader2 } from "lucide-react";
import { SrcBadge } from "../../shared";

type BloomDomain = "cognitive" | "psychomotor" | "affective";

const DOMAIN_TABS: { key: BloomDomain; label: string; icon: string }[] = [
  { key: "cognitive", label: "พุทธิพิสัย", icon: "🧠" },
  { key: "psychomotor", label: "ทักษะพิสัย", icon: "🖐" },
  { key: "affective", label: "จิตพิสัย", icon: "❤️" },
];

function cellColor(v: number) {
  if (v >= 80) return "bg-emerald-100 dark:bg-emerald-950/60 text-emerald-800 dark:text-emerald-300";
  if (v >= 60) return "bg-yellow-100 dark:bg-yellow-950/60 text-yellow-800 dark:text-yellow-300";
  return "bg-red-100 dark:bg-red-950/60 text-red-700 dark:text-red-300";
}

function cellIcon(v: number) {
  if (v >= 80) return "🟢";
  if (v >= 60) return "🟡";
  return "🔴";
}

interface BloomHeatmapProps {
  rows: Array<{ level: string; count: number; difficulty: number }>;
  loading: boolean;
  domain: BloomDomain;
  onDomainChange: (d: BloomDomain) => void;
}

export function BloomHeatmap({ rows, loading, domain, onDomainChange }: BloomHeatmapProps) {
  return (
    <div className="bg-card border border-border rounded-xl p-5 shadow-sm text-card-foreground">
      <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
        <div>
          <p className="text-sm font-bold text-foreground">🧠 Bloom's Taxonomy Heatmap Matrix</p>
          <p className="text-xs text-muted-foreground mt-0.5">learning_objectives · count per Bloom level</p>
        </div>
        <SrcBadge type="db" />
      </div>
      <div className="flex gap-1 mb-4 border-b border-border pb-1">
        {DOMAIN_TABS.map((d) => (
          <button
            key={d.key}
            onClick={() => onDomainChange(d.key)}
            className={cn(
              "px-3 py-1.5 text-sm font-medium rounded-t-lg transition-all",
              domain === d.key
                ? "border-b-2 border-indigo-600 dark:border-indigo-400 text-indigo-700 dark:text-indigo-400 font-semibold"
                : "text-muted-foreground hover:text-foreground"
            )}
          >
            {d.icon} {d.label}
          </button>
        ))}
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="text-muted-foreground">
              <th className="text-left px-2 py-2 font-semibold text-xs">Level</th>
              <th className="text-center px-2 py-2 font-semibold text-xs">Count</th>
              <th className="text-center px-2 py-2 font-semibold text-xs">Difficulty</th>
            </tr>
          </thead>
          <tbody>
            {loading && (
              <tr><td colSpan={3} className="text-center py-6 text-muted-foreground text-sm">
                <Loader2 className="w-4 h-4 animate-spin inline mr-2" /> กำลังโหลดข้อมูล Bloom...
              </td></tr>
            )}
            {!loading && rows.length === 0 && (
              <tr><td colSpan={3} className="text-center py-6 text-muted-foreground text-sm">ไม่มีข้อมูล Bloom's Taxonomy</td></tr>
            )}
            {rows.map((row) => (
              <tr key={row.level} className="border-t border-border/50 hover:bg-muted/30 transition-colors">
                <td className="px-2 py-2 font-semibold text-foreground text-sm">{row.level}</td>
                <td className="px-2 py-2 text-center">
                  <span className={cn("inline-block min-w-[60px] text-center px-2 py-1.5 rounded-lg text-xs font-bold", cellColor(row.count * 15))}>
                    {cellIcon(row.count * 15)} {row.count}
                  </span>
                </td>
                <td className="px-2 py-2 text-center text-sm">{"⭐".repeat(row.difficulty)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="flex items-center gap-4 mt-3 text-xs text-muted-foreground">
        <span><span className="inline-block w-3 h-3 rounded bg-emerald-200 dark:bg-emerald-800 mr-1" />🟢 ≥80%</span>
        <span><span className="inline-block w-3 h-3 rounded bg-yellow-200 dark:bg-yellow-800 mr-1" />🟡 60–79%</span>
        <span><span className="inline-block w-3 h-3 rounded bg-red-200 dark:bg-red-800 mr-1" />🔴 &lt;60%</span>
      </div>
    </div>
  );
}
