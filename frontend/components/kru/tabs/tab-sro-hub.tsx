"use client";

import { useState, useEffect } from "react";
import { cn } from "@/lib/utils";
import { useRouter } from "next/navigation";
import { Loader2 } from "lucide-react";
import { kruApi } from "@/lib/kru-api";
import { FilterContext } from "../analytics-dashboard";
import { SrcBadge } from "../shared";

// ── Types ──────────────────────────────────────────────────────────────────
type SRORelType = "teaches" | "assesses" | "requires" | "builds_on" | "supports" | "demonstrates";

interface SRORelation {
  type: SRORelType;
  source: string;
  target: string;
  strength: number;
  confidence: number;
}

// ── Helpers ────────────────────────────────────────────────────────────────
const REL_STYLE: Record<SRORelType, { badge: string; icon: string }> = {
  teaches:      { badge: "bg-blue-100 dark:bg-blue-950/60 text-blue-800 dark:text-blue-300",   icon: "🔵" },
  assesses:     { badge: "bg-green-100 dark:bg-green-950/60 text-green-800 dark:text-green-300",  icon: "🟢" },
  requires:     { badge: "bg-yellow-100 dark:bg-yellow-950/60 text-yellow-800 dark:text-yellow-300", icon: "🟡" },
  builds_on:    { badge: "bg-orange-100 dark:bg-orange-950/60 text-orange-800 dark:text-orange-300", icon: "🟠" },
  supports:     { badge: "bg-red-100 dark:bg-red-950/60 text-red-800 dark:text-red-300",     icon: "🔴" },
  demonstrates: { badge: "bg-purple-100 dark:bg-purple-950/60 text-purple-800 dark:text-purple-300", icon: "🟣" },
};

// ── Main Component ─────────────────────────────────────────────────────────
interface TabSROHubProps {
  courseId?: string;
  filter?: FilterContext | null;
}

export function TabSROHub({ courseId = "", filter }: TabSROHubProps) {
  const router = useRouter();
  const [hasTriedLoad, setHasTriedLoad] = useState(false);
  const [kmRes, setKmRes] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!courseId) return;
    let cancelled = false;
    setHasTriedLoad(true);
    setLoading(true);
    console.log('[TabSROHub] Fetching knowledge map for courseId:', courseId);
    kruApi.getKnowledgeMap(courseId)
      .then((res) => {
        console.log('[TabSROHub] Knowledge map response:', res);
        if (!cancelled) setKmRes(res);
      })
      .catch((err) => {
        console.error('[TabSROHub] Knowledge map error:', err);
        if (!cancelled) setKmRes(null);
      })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [courseId]);

  const apiEdges = ((kmRes as any)?.data?.edges || []) as Array<{
    source: string; target: string; type: string; strength: number;
  }>;
  const apiNodes = ((kmRes as any)?.data?.nodes || []) as Array<{
    id: string; type: string; name?: string;
  }>;

  const SRO_RELATIONS: SRORelation[] = apiEdges.length > 0
    ? apiEdges
        .map((e) => {
          const srcNode = apiNodes.find((n) => n.id === e.source);
          const tgtNode = apiNodes.find((n) => n.id === e.target);
          const srcLabel = srcNode?.name || `${srcNode?.type || 'unknown'} ${e.source.slice(0, 8)}`;
          const tgtLabel = tgtNode?.name || `${tgtNode?.type || 'unknown'} ${e.target.slice(0, 8)}`;
          return {
            type: (e.type as SRORelType) || "teaches",
            source: srcLabel,
            target: tgtLabel,
            strength: e.strength || 0.75,
            confidence: e.strength || 0.75,
          };
        })
        .filter((rel, idx, arr) =>
          idx === arr.findIndex((r) => r.source === rel.source && r.target === rel.target && r.type === rel.type)
        )
    : [];

  return (
    <div className="space-y-5">

      {/* Header shortcut */}
      <div className="bg-gradient-to-r from-indigo-50 to-purple-50 dark:from-indigo-950/30 dark:to-purple-950/30 border border-indigo-200 dark:border-indigo-800 rounded-2xl p-5">
        <div className="flex items-center justify-between flex-wrap gap-3">
          <div>
            <p className="text-sm font-bold text-indigo-700 dark:text-indigo-400 mb-1">�️ SRO Knowledge Graph (ความสัมพันธ์)</p>
            <p className="text-xs text-muted-foreground">แสดงความสัมพันธ์ระหว่าง Learning Objectives, Activities, Assessments และ Skills</p>
          </div>
          <div className="flex items-center gap-2 flex-wrap">
            <button
              onClick={() => router.push("/plugins/kru/analytics?tab=multi-factor&sub=overview")}
              className="bg-blue-600 hover:bg-blue-700 text-white font-semibold text-sm px-4 py-2 rounded-xl flex items-center gap-2 transition-all shadow-sm"
            >
              📊 สถิติดิบฐานข้อมูล
            </button>
            <button
              onClick={() => router.push("/plugins/kru/analytics?tab=ai-analysis&sub=summary")}
              className="bg-purple-600 hover:bg-purple-700 text-white font-semibold text-sm px-4 py-2 rounded-xl flex items-center gap-2 transition-all shadow-sm"
            >
              🤖 บอร์ดวิเคราะห์ AI
            </button>
            <button
              onClick={() => router.push("/plugins/kru/analytics?tab=single-factor&sub=score")}
              className="bg-emerald-600 hover:bg-emerald-700 text-white font-semibold text-sm px-4 py-2 rounded-xl flex items-center gap-2 transition-all shadow-sm"
            >
              📊 สถิติคะแนนสอบ
            </button>
          </div>
        </div>
      </div>

      {/* SRO Knowledge Graph — Static Node Badges */}
      <div className="bg-card border border-border rounded-2xl p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
          <div>
            <p className="text-sm font-bold text-foreground">🕸️ SRO Knowledge Graph (ความสัมพันธ์)</p>
            <p className="text-xs text-muted-foreground mt-0.5">kru_sro_relationships · strength = relationship_strength · confidence</p>
          </div>
          <SrcBadge type="db" />
        </div>
        {/* Legend */}
        <div className="flex flex-wrap gap-2 mb-4">
          {(Object.keys(REL_STYLE) as SRORelType[]).map((type) => (
            <span key={type} className={cn("text-xs px-2.5 py-1 rounded-full font-semibold", REL_STYLE[type].badge)}>
              {REL_STYLE[type].icon} {type}
            </span>
          ))}
        </div>
        <div className="space-y-3">
          {loading && !hasTriedLoad && (
            <div className="flex items-center gap-2 text-muted-foreground text-sm py-4">
              <Loader2 className="w-4 h-4 animate-spin" /> กำลังโหลดข้อมูลความสัมพันธ์...
            </div>
          )}
          {!loading && SRO_RELATIONS.length === 0 && (
            <div className="text-muted-foreground text-sm py-4 text-center">ไม่มีข้อมูลความสัมพันธ์</div>
          )}
          {SRO_RELATIONS.map((rel, i) => {
            const strPct = Math.round(rel.strength * 100);
            const confWarn = rel.confidence < 0.7;
            return (
              <div key={i} className="border border-border rounded-xl p-3.5 bg-muted/20 hover:bg-card transition-colors">
                <div className="flex items-center justify-between mb-2 flex-wrap gap-2">
                  <span className={cn("text-xs px-2 py-0.5 rounded-full font-semibold", REL_STYLE[rel.type].badge)}>
                    {REL_STYLE[rel.type].icon} {rel.type}
                  </span>
                  <span className={cn("text-xs", confWarn ? "text-amber-600 dark:text-amber-400 font-semibold" : "text-muted-foreground")}>
                    conf: {Math.round(rel.confidence * 100)}%{confWarn && " ⚠️"}
                  </span>
                </div>
                <p className="text-xs text-muted-foreground mb-2 truncate">
                  <span className="font-semibold text-foreground">{rel.source}</span>
                  <span className="mx-1.5 text-muted-foreground/50">→</span>
                  <span className="font-semibold text-foreground">{rel.target}</span>
                </p>
                <div className="flex items-center gap-2">
                  <span className="text-xs text-muted-foreground shrink-0">strength</span>
                  <div className="flex-1 bg-muted rounded-full h-1.5">
                    <div
                      className={cn("h-1.5 rounded-full", strPct >= 80 ? "bg-green-500" : strPct >= 60 ? "bg-yellow-400" : "bg-red-400")}
                      style={{ width: `${strPct}%` }}
                    />
                  </div>
                  <span className="text-xs font-semibold text-foreground shrink-0">{strPct}%</span>
                </div>
              </div>
            );
          })}
        </div>
      </div>

    </div>
  );
}
