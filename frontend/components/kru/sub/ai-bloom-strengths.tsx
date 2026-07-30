"use client";

import { cn } from "@/lib/utils";
import { SrcBadge } from "../shared";

export interface BloomBreakdown {
  cognitive: { [key: string]: number };
  psychomotor: { [key: string]: number };
  affective: { [key: string]: number };
}

function cellColor(v: number) {
  if (v >= 80) return "bg-emerald-100/80 dark:bg-emerald-950/50 text-emerald-800 dark:text-emerald-300 border border-emerald-250 dark:border-emerald-800";
  if (v >= 60) return "bg-yellow-100/80 dark:bg-yellow-950/50 text-yellow-800 dark:text-yellow-300 border border-yellow-250 dark:border-yellow-800";
  return "bg-red-100/80 dark:bg-red-950/50 text-red-700 dark:text-red-300 border border-red-250 dark:border-red-800";
}

function cellIcon(v: number) {
  if (v >= 80) return "🟢";
  if (v >= 60) return "🟡";
  return "🔴";
}

interface AiBloomStrengthsProps {
  bloomBreakdown: BloomBreakdown;
  bloomDomain: "cognitive" | "psychomotor" | "affective";
  onDomainChange: (d: "cognitive" | "psychomotor" | "affective") => void;
  strengths: string[];
  weaknesses: string[];
  suggestions: string[];
  nextSteps: string[];
  failedObjective: any;
}

export function AiBloomStrengths({
  bloomBreakdown, bloomDomain, onDomainChange,
  strengths, weaknesses, suggestions, nextSteps, failedObjective,
}: AiBloomStrengthsProps) {
  const currentBloomData = bloomBreakdown[bloomDomain];

  return (
    <>
      {/* Bloom Breakdown */}
      <div className="bg-purple-50/40 dark:bg-purple-950/30 border border-purple-100/80 dark:border-purple-900/50 rounded-2xl p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
          <p className="text-sm font-bold text-foreground">📊 Bloom Breakdown — 3 พิสัย</p>
          <SrcBadge type="db" />
        </div>
        <div className="flex gap-1 mb-4 border-b pb-1">
          {[
            { key: "cognitive", label: "พุทธิพิสัย", icon: "🧠" },
            { key: "psychomotor", label: "ทักษะพิสัย", icon: "🖐" },
            { key: "affective", label: "จิตพิสัย", icon: "❤️" },
          ].map((d) => (
            <button
              key={d.key}
              onClick={() => onDomainChange(d.key as any)}
              className={cn(
                "px-3 py-1.5 text-xs font-semibold rounded-t-lg transition-all",
                bloomDomain === d.key
                  ? "border-b-2 border-indigo-600 dark:border-indigo-400 text-indigo-700 dark:text-indigo-400 font-bold"
                  : "text-muted-foreground hover:text-foreground"
              )}
            >
              {d.icon} {d.label}
            </button>
          ))}
        </div>
        <div className="grid grid-cols-2 md:grid-cols-3 gap-2">
          {Object.keys(currentBloomData).length === 0 ? (
            <p className="text-xs text-muted-foreground col-span-full text-center py-2">ยังไม่มีข้อมูล Bloom Breakdown</p>
          ) : (
            Object.entries(currentBloomData).map(([level, value]) => (
              <div key={level} className={cn("min-w-[100px] text-center px-2 py-2 rounded-lg text-xs-minus font-bold cursor-default", cellColor(value as number))}>
                {cellIcon(value as number)} {level}: {value}%
              </div>
            ))
          )}
        </div>
      </div>

      {/* AI 4-block */}
      <div className="grid grid-cols-2 gap-3">
        <div className="bg-green-50 dark:bg-green-950/30 border border-green-200 dark:border-green-800 rounded-xl p-3">
          <p className="text-xs font-bold text-green-700 dark:text-green-400 mb-2">💪 จุดแข็ง (Strengths)</p>
          <ul className="text-xs text-green-800 dark:text-green-300 space-y-1">
            {strengths.map((s, i) => <li key={i}>• {s}</li>)}
          </ul>
        </div>
        <div className="bg-red-50 dark:bg-red-950/30 border border-red-200 dark:border-red-800 rounded-xl p-3">
          <p className="text-xs font-bold text-red-700 dark:text-red-400 mb-2">⚠️ จุดอ่อน (Weaknesses)</p>
          <ul className="text-xs text-red-800 dark:text-red-300 space-y-1">
            {weaknesses.map((s, i) => <li key={i}>• {s}</li>)}
          </ul>
        </div>
        <div className="bg-blue-50 dark:bg-blue-950/30 border border-blue-200 dark:border-blue-800 rounded-xl p-3">
          <p className="text-xs font-bold text-blue-700 dark:text-blue-400 mb-2">💡 ข้อเสนอแนะ (Suggestions)</p>
          <ul className="text-xs text-blue-800 dark:text-blue-300 space-y-1">
            {suggestions.map((s, i) => <li key={i}>• {s}</li>)}
          </ul>
        </div>
        <div className="bg-purple-50 dark:bg-purple-950/30 border border-purple-200 dark:border-purple-800 rounded-xl p-3">
          <p className="text-xs font-bold text-purple-700 dark:text-purple-400 mb-2">🚀 ขั้นตอนถัดไป (Next Steps)</p>
          <ul className="text-xs text-purple-800 dark:text-purple-300 space-y-1">
            {nextSteps.map((s, i) => <li key={i}>• {s}</li>)}
          </ul>
        </div>
      </div>

      {/* Failed Objective Detail */}
      <div className="bg-purple-50/40 dark:bg-purple-950/30 border border-purple-100/80 dark:border-purple-900/50 rounded-2xl p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4">
          <p className="text-sm font-bold text-foreground">📋 Failed Objective Detail</p>
          <SrcBadge type="db" />
        </div>
        {failedObjective ? (
          <div className="bg-red-50/80 dark:bg-red-950/30 border border-red-200 dark:border-red-800 rounded-xl p-4">
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-sm">
              <div><p className="text-xs text-muted-foreground">LO</p><p className="font-bold text-foreground">{failedObjective.lo}</p></div>
              <div><p className="text-xs text-muted-foreground">Title</p><p className="font-bold text-foreground">{failedObjective.title}</p></div>
              <div><p className="text-xs text-muted-foreground">Type</p><p className="font-bold text-foreground">{failedObjective.objectiveType}</p></div>
              <div><p className="text-xs text-muted-foreground">Bloom</p><p className="font-bold text-foreground">{failedObjective.bloomLevel}</p></div>
              <div><p className="text-xs text-muted-foreground">Difficulty</p><p className="font-bold text-foreground">{"⭐".repeat(failedObjective.difficulty || 0)}</p></div>
              <div><p className="text-xs text-muted-foreground">Unit</p><p className="font-bold text-foreground">{failedObjective.unit}</p></div>
              <div><p className="text-xs text-muted-foreground">Exam Item</p><p className="font-bold text-foreground">{failedObjective.examItem}</p></div>
              <div><p className="text-xs text-muted-foreground">Time</p><p className="font-bold text-foreground">{failedObjective.timeTaken} นาที</p></div>
            </div>
            <div className="mt-3 pt-3 border-t border-red-200 dark:border-red-800">
              <p className="text-xs text-muted-foreground">Feedback</p>
              <p className="text-sm text-foreground">{failedObjective.feedback}</p>
            </div>
          </div>
        ) : (
          <p className="text-xs text-muted-foreground text-center py-4">ยังไม่มีข้อมูล Failed Objective</p>
        )}
      </div>
    </>
  );
}
