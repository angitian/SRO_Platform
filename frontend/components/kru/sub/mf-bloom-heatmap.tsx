"use client";

import { useState, useEffect } from "react";
import { cn } from "@/lib/utils";
import { Loader2 } from "lucide-react";
import { kruApi } from "@/lib/kru-api";
import { FilterContext } from "../analytics-dashboard";
import { SrcBadge } from "../shared";
import type { BloomDomain } from "../multi-factor-analysis";

const DOMAIN_TABS: { key: BloomDomain; label: string; icon: string }[] = [
  { key: "cognitive", label: "พุทธิพิสัย", icon: "🧠" },
  { key: "psychomotor", label: "ทักษะพิสัย", icon: "🖐" },
  { key: "affective", label: "จิตพิสัย", icon: "❤️" },
];

function cellColor(v: number) {
  if (v >= 80) return "bg-emerald-100 dark:bg-emerald-950/50 text-emerald-800 dark:text-emerald-300";
  if (v >= 60) return "bg-yellow-100 dark:bg-yellow-950/50 text-yellow-800 dark:text-yellow-300";
  return "bg-red-100 dark:bg-red-950/50 text-red-700 dark:text-red-300";
}

function cellIcon(v: number) {
  if (v >= 80) return "🟢";
  if (v >= 60) return "🟡";
  return "🔴";
}

interface MfBloomHeatmapProps {
  courseId: string;
  filter?: FilterContext | null;
  bloomDomain: BloomDomain;
  onBloomDomainChange: (d: BloomDomain) => void;
}

export function MfBloomHeatmap({ courseId, filter, bloomDomain, onBloomDomainChange }: MfBloomHeatmapProps) {
  const classroomTokens: string[] = filter?.classrooms?.filter(Boolean) ?? [];
  const classroomKey = classroomTokens.join(",");
  const dimension = filter?.dimension || "classroom";

  const [heatmapData, setHeatmapData] = useState<Array<Record<string, any>>>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!courseId) return;
    let cancelled = false;
    setLoading(true);
    kruApi.getBloomHeatmap(courseId, classroomTokens, dimension, bloomDomain)
      .then((res) => {
        if (!cancelled) {
          const body = (res as any)?.data;
          const arr = Array.isArray(body?.data) ? body.data : (Array.isArray(body) ? body : []);
          setHeatmapData(arr);
        }
      })
      .catch(() => { if (!cancelled) setHeatmapData([]); })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [courseId, classroomKey, dimension, bloomDomain]);

  const bloomRows = heatmapData.map((h) => {
    const values = Object.entries(h)
      .filter(([k]) => k !== "level")
      .map(([, v]) => Number(v) || 0);
    const avg = values.length ? Math.round(values.reduce((a, b) => a + b, 0) / values.length) : 0;
    return {
      level: h.level,
      count: avg,
      difficulty: Math.min(Math.ceil(avg / 20), 5),
    };
  });

  return (
    <div className="bg-card border border-border rounded-2xl p-5 shadow-sm">
      <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
        <div>
          <p className="text-sm font-bold text-foreground">🧠 Bloom's Taxonomy Heatmap Matrix</p>
          <p className="text-xs text-muted-foreground mt-0.5">learning_objectives · count per Bloom level</p>
        </div>
        <SrcBadge type="db" />
      </div>
      <div className="flex gap-1 mb-4 border-b pb-1">
        {DOMAIN_TABS.map((d) => (
          <button
            key={d.key}
            onClick={() => onBloomDomainChange(d.key)}
            className={cn(
              "px-3 py-1.5 text-sm font-medium rounded-t-lg transition-all",
              bloomDomain === d.key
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
              <tr>
                <td colSpan={3} className="p-3 animate-pulse">
                  <div className="space-y-2">
                    <div className="h-4 bg-muted rounded w-full" />
                    <div className="h-4 bg-muted/50 rounded w-full" />
                    <div className="h-4 bg-muted/50 rounded w-full" />
                  </div>
                </td>
              </tr>
            )}
            {!loading && (bloomRows.length === 0 || bloomRows.every(r => r.count === 0)) && (
              <tr>
                <td colSpan={3} className="text-center py-6 text-muted-foreground text-xs">
                  <div className="max-w-md mx-auto space-y-2 bg-muted/30 border border-border rounded-xl p-4">
                    <p className="font-bold text-foreground text-sm">💡 ยังไม่มีข้อมูลระดับพฤติกรรม Bloom's Taxonomy</p>
                    <p className="text-muted-foreground leading-relaxed">
                      การอัปโหลดไฟล์ในครั้งนี้เป็นรูปแบบคะแนนสอบรวม (Total Score Sheet) ระบบจึงประมวลผลและแสดงสถิติในแท็บ "วิเคราะห์คะแนนสอบ (Single-Factor)" และ "ภาพรวมห้องเรียน" เรียบร้อยแล้ว
                    </p>
                    <p className="text-indigo-600 dark:text-indigo-400 font-medium pt-1">
                      * สามารถเปิดใช้งานกราฟ Bloom ได้เมื่อมีการอัปโหลด "แผนการจัดการเรียนรู้ (Lesson Plan)" หรือพิมพ์ข้อสอบที่มีการแท็กจุดประสงค์ตาม Bloom
                    </p>
                  </div>
                </td>
              </tr>
            )}
            {bloomRows.map((row) => (
              <tr key={row.level} className="border-t border-border hover:bg-muted/30 transition-colors">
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
        <span><span className="inline-block w-3 h-3 rounded bg-emerald-200 mr-1" />🟢 ≥80%</span>
        <span><span className="inline-block w-3 h-3 rounded bg-yellow-200 mr-1" />🟡 60–79%</span>
        <span><span className="inline-block w-3 h-3 rounded bg-red-200 mr-1" />🔴 &lt;60%</span>
      </div>
    </div>
  );
}
