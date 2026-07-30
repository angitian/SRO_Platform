"use client";

import { useRouter } from "next/navigation";
import { TabAiWorkspace } from "./tabs/tab-ai-workspace";
import { TabAiSroReport } from "./tabs/tab-ai-sro-report";
import { SubTabBar } from "./shared/sub-tab-bar";
import type { FilterContext } from "./analytics-dashboard";
import { Filter } from "lucide-react";

const SUB_TABS = [
  { key: "summary", label: "🤖 AI ภาพรวม" },
  { key: "student", label: "🧑‍🎓 AI รายบุคคล" },
  { key: "crossclass", label: "📊 AI เปรียบเทียบ" },
];

interface AIAnalysisProps {
  courseId: string;
  filter?: FilterContext | null;
  subTab: string;
}

export function AIAnalysis({ courseId, filter, subTab }: AIAnalysisProps) {
  const router = useRouter();

  const handleSubTabChange = (key: string) => {
    const params = new URLSearchParams(window.location.search);
    params.set("tab", "ai-analysis");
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

      <SubTabBar tabs={SUB_TABS} activeKey={subTab || "summary"} onChange={handleSubTabChange} />
      {subTab === "summary" && <TabAiWorkspace filter={filter} />}
      {subTab === "student" && <TabAiSroReport courseId={courseId} />}
      {subTab === "crossclass" && <TabAiWorkspace filter={filter} />}
    </div>
  );
}

