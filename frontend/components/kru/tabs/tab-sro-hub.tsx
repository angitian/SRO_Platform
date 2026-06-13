"use client";

import { useState } from "react";
import { cn } from "@/lib/utils";
import { useRouter } from "next/navigation";
import { Loader2 } from "lucide-react";
import { kruApi } from "@/lib/kru-api";
import { useApi } from "@/lib/hooks/useApi";
import { FilterContext } from "../analytics-dashboard";

// ── Types ──────────────────────────────────────────────────────────────────
type SRORelType = "teaches" | "assesses" | "requires" | "builds_on" | "supports" | "demonstrates";

interface SRORelation {
  type: SRORelType;
  source: string;
  target: string;
  strength: number;
  confidence: number;
}

// ── Mock Data (fallback) ─────────────────────────────────────────────────
const SRO_RELATIONS_DEFAULT: SRORelation[] = [
  { type: "teaches", source: "กิจกรรมกลุ่ม LP001", target: "วัตถุประสงค์ K1.1", strength: 0.92, confidence: 0.95 },
  { type: "assesses", source: "ข้อสอบ Formative 1", target: "วัตถุประสงค์ K1.3", strength: 0.88, confidence: 0.90 },
  { type: "requires", source: "วัตถุประสงค์ S2.1", target: "ความรู้ก่อนหน้า K1.1", strength: 0.75, confidence: 0.83 },
  { type: "builds_on", source: "กิจกรรม LP002", target: "ความรู้ LP001", strength: 0.65, confidence: 0.78 },
  { type: "supports", source: "สื่อวิดีโอ LP002", target: "การเรียนรู้ S2.2", strength: 0.60, confidence: 0.68 },
  { type: "demonstrates", source: "STD-003", target: "ความสามารถ Apply", strength: 0.82, confidence: 0.91 },
];

// ── Helpers ────────────────────────────────────────────────────────────────
const REL_STYLE: Record<SRORelType, { badge: string; icon: string }> = {
  teaches:      { badge: "bg-blue-100 text-blue-800",   icon: "🔵" },
  assesses:     { badge: "bg-green-100 text-green-800",  icon: "🟢" },
  requires:     { badge: "bg-yellow-100 text-yellow-800", icon: "🟡" },
  builds_on:    { badge: "bg-orange-100 text-orange-800", icon: "🟠" },
  supports:     { badge: "bg-red-100 text-red-800",     icon: "🔴" },
  demonstrates: { badge: "bg-purple-100 text-purple-800", icon: "🟣" },
};

function SrcBadge({ type }: { type: "db" | "ai" | "edit" }) {
  const cfg = { db: "bg-blue-100 text-blue-700", ai: "bg-purple-100 text-purple-700", edit: "bg-teal-100 text-teal-700" };
  const label = { db: "🗄️ DB ทันที", ai: "🤖 AI วิเคราะห์", edit: "✍️ แก้ไขได้" };
  return <span className={cn("inline-flex items-center gap-1 text-xs px-2 py-0.5 rounded-full font-medium shrink-0", cfg[type])}>{label[type]}</span>;
}

// ── Main Component ─────────────────────────────────────────────────────────
interface TabSROHubProps {
  courseId?: string;
  filter?: FilterContext | null;
}

export function TabSROHub({ courseId = "", filter }: TabSROHubProps) {
  const router = useRouter();
  const [hasTriedLoad, setHasTriedLoad] = useState(false);
  const { data: kmRes, loading } = useApi(() => {
    if (!courseId) return Promise.resolve(null);
    setHasTriedLoad(true);
    return kruApi.getKnowledgeMap(courseId);
  }, { silent: true, immediate: !!courseId });

  const apiEdges = ((kmRes as any)?.data?.edges || []) as Array<{
    source: string; target: string; type: string; strength: number;
  }>;
  const apiNodes = ((kmRes as any)?.data?.nodes || []) as Array<{
    id: string; type: string;
  }>;

  const SRO_RELATIONS: SRORelation[] = apiEdges.length > 0
    ? apiEdges.map((e) => {
        const srcNode = apiNodes.find((n) => n.id === e.source);
        const tgtNode = apiNodes.find((n) => n.id === e.target);
        return {
          type: (e.type as SRORelType) || "teaches",
          source: srcNode ? `${srcNode.type} ${e.source.slice(0, 8)}` : e.source,
          target: tgtNode ? `${tgtNode.type} ${e.target.slice(0, 8)}` : e.target,
          strength: e.strength || 0.75,
          confidence: e.strength || 0.75,
        };
      })
    : SRO_RELATIONS_DEFAULT;

  return (
    <div className="space-y-5">

      {/* Header shortcut */}
      <div className="bg-gradient-to-r from-indigo-50 to-purple-50 border border-indigo-200 rounded-2xl p-5">
        <div className="flex items-center justify-between flex-wrap gap-3">
          <div>
            <p className="text-sm font-bold text-indigo-700 mb-1">�️ SRO Knowledge Graph (ความสัมพันธ์)</p>
            <p className="text-xs text-gray-500">แสดงความสัมพันธ์ระหว่าง Learning Objectives, Activities, Assessments และ Skills</p>
          </div>
          <div className="flex items-center gap-2 flex-wrap">
            <button
              onClick={() => router.push("/plugins/kru/analytics?tab=db-dashboard")}
              className="bg-blue-600 hover:bg-blue-700 text-white font-semibold text-sm px-4 py-2 rounded-xl flex items-center gap-2 transition-all shadow-sm"
            >
              📊 สถิติดิบฐานข้อมูล
            </button>
            <button
              onClick={() => router.push("/plugins/kru/analytics?tab=ai-workspace")}
              className="bg-purple-600 hover:bg-purple-700 text-white font-semibold text-sm px-4 py-2 rounded-xl flex items-center gap-2 transition-all shadow-sm"
            >
              🤖 บอร์ดวิเคราะห์ AI
            </button>
          </div>
        </div>
      </div>

      {/* SRO Knowledge Graph — Static Node Badges */}
      <div className="bg-white border rounded-2xl p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
          <div>
            <p className="text-sm font-bold text-gray-800">🕸️ SRO Knowledge Graph (ความสัมพันธ์)</p>
            <p className="text-xs text-gray-400 mt-0.5">kru_sro_relationships · strength = relationship_strength · confidence</p>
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
            <div className="flex items-center gap-2 text-gray-400 text-sm py-4">
              <Loader2 className="w-4 h-4 animate-spin" /> กำลังโหลดข้อมูลความสัมพันธ์...
            </div>
          )}
          {!loading && SRO_RELATIONS.length === 0 && (
            <div className="text-gray-400 text-sm py-4 text-center">ไม่มีข้อมูลความสัมพันธ์</div>
          )}
          {SRO_RELATIONS.map((rel, i) => {
            const strPct = Math.round(rel.strength * 100);
            const confWarn = rel.confidence < 0.7;
            return (
              <div key={i} className="border border-gray-100 rounded-xl p-3.5 bg-slate-50/50 hover:bg-white transition-colors">
                <div className="flex items-center justify-between mb-2 flex-wrap gap-2">
                  <span className={cn("text-xs px-2 py-0.5 rounded-full font-semibold", REL_STYLE[rel.type].badge)}>
                    {REL_STYLE[rel.type].icon} {rel.type}
                  </span>
                  <span className={cn("text-xs", confWarn ? "text-amber-600 font-semibold" : "text-gray-400")}>
                    conf: {Math.round(rel.confidence * 100)}%{confWarn && " ⚠️"}
                  </span>
                </div>
                <p className="text-xs text-gray-600 mb-2 truncate">
                  <span className="font-semibold text-gray-800">{rel.source}</span>
                  <span className="mx-1.5 text-gray-400">→</span>
                  <span className="font-semibold text-gray-800">{rel.target}</span>
                </p>
                <div className="flex items-center gap-2">
                  <span className="text-xs text-gray-400 shrink-0">strength</span>
                  <div className="flex-1 bg-gray-200 rounded-full h-1.5">
                    <div
                      className={cn("h-1.5 rounded-full", strPct >= 80 ? "bg-green-500" : strPct >= 60 ? "bg-yellow-400" : "bg-red-400")}
                      style={{ width: `${strPct}%` }}
                    />
                  </div>
                  <span className="text-xs font-semibold text-gray-700 shrink-0">{strPct}%</span>
                </div>
              </div>
            );
          })}
        </div>
      </div>

    </div>
  );
}
