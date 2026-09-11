"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { TabDbDashboard } from "./tabs/tab-db-dashboard";
import { MfWeeklyTrends } from "./sub/mf-weekly-trends";
import { MfBloomHeatmap } from "./sub/mf-bloom-heatmap";
import { MfBloomCohort } from "./sub/mf-bloom-cohort";
import { MfRemediation } from "./sub/mf-remediation";
import { SubTabBar } from "./shared/sub-tab-bar";
import type { FilterContext } from "./analytics-dashboard";

import { Filter, Layers } from "lucide-react";

export type BloomDomain = "cognitive" | "psychomotor" | "affective";

const SUB_TABS = [
  { key: "overview", label: "🏫 ภาพรวมห้องเรียน" },
  { key: "progress", label: "📈 พัฒนาการ" },
  { key: "bloom", label: "🧠 Bloom Analysis" },
  { key: "remedial", label: "🔄 กลุ่มซ่อมเสริม" },
];

interface MultiFactorAnalysisProps {
  courseId: string;
  filter?: FilterContext | null;
  subTab: string;
}

export function MultiFactorAnalysis({ courseId, filter, subTab }: MultiFactorAnalysisProps) {
  const router = useRouter();
  // Bloom domain is owned here so the heatmap tabs drive BOTH the heatmap
  // and the cohort chart below it (mirrors the student-learning tab pattern).
  const [bloomDomain, setBloomDomain] = useState<BloomDomain>("cognitive");

  const handleSubTabChange = (key: string) => {
    const params = new URLSearchParams(window.location.search);
    params.set("tab", "multi-factor");
    params.set("sub", key);
    router.push(`/plugins/kru/analytics?${params.toString()}`);
  };

  const selectedClassroomsText = filter?.classrooms?.length
    ? filter.classrooms.join(", ")
    : "ทุกห้องเรียน";

  const dimensionLabel =
    filter?.dimension === "individual" ? "รายบุคคล" :
    filter?.dimension === "grade_level" ? "ระดับชั้น" : "รายห้องเรียน";

  return (
    <div className="space-y-4">
      {/* ── Active Filter Context Bar ──────────────────────────────── */}
      <div className="bg-muted/80 border border-border rounded-2xl p-3.5 flex flex-wrap gap-4 text-xs justify-between items-center text-foreground">
        <div className="flex items-center gap-2 flex-wrap">
          <span className="font-bold text-indigo-800 dark:text-indigo-400 flex items-center gap-1.5 bg-indigo-50 dark:bg-indigo-950/40 border border-indigo-100 dark:border-indigo-800 px-2.5 py-1 rounded-xl">
            <Filter className="w-3.5 h-3.5 text-indigo-600 dark:text-indigo-400" /> เงื่อนไขตัวกรองสถิติ:
          </span>
          {filter?.year && (
            <span className="bg-card border border-border px-2.5 py-1 rounded-xl">
              📅 ปีการศึกษา: <strong>{filter.year}</strong> (ภาคเรียน {filter.semester || "1"})
            </span>
          )}
          <span className="bg-card border border-border px-2.5 py-1 rounded-xl">
            🏫 ห้องเรียน: <strong>{selectedClassroomsText}</strong>
          </span>
          <span className="bg-card border border-border px-2.5 py-1 rounded-xl">
            📐 มิติการวิเคราะห์: <strong>{dimensionLabel}</strong>
          </span>
        </div>
        <span className="text-xxs text-emerald-700 dark:text-emerald-400 font-bold bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 px-2 py-0.5 rounded-full flex items-center gap-1">
          <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-ping" /> ประมวลผลล่าสุดแล้ว
        </span>
      </div>

      <SubTabBar tabs={SUB_TABS} activeKey={subTab || "overview"} onChange={handleSubTabChange} />
      {subTab === "overview" && <TabDbDashboard courseId={courseId} filter={filter} />}
      {subTab === "progress" && <MfWeeklyTrends courseId={courseId} filter={filter} />}
      {subTab === "bloom" && (
        <>
          <MfBloomHeatmap
            courseId={courseId}
            filter={filter}
            bloomDomain={bloomDomain}
            onBloomDomainChange={setBloomDomain}
          />
          <MfBloomCohort courseId={courseId} filter={filter} bloomDomain={bloomDomain} />
        </>
      )}
      {subTab === "remedial" && <MfRemediation courseId={courseId} filter={filter} />}
    </div>
  );
}
