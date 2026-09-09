"use client";

import { Suspense } from "react";
import { useSearchParams } from "next/navigation";
import { AnalyticsDashboard } from "@/components/kru/analytics-dashboard";

type AnalyticsTab = "overview" | "data-browser" | "single-factor" | "multi-factor" | "ai-analysis";

const VALID_TABS: AnalyticsTab[] = ["overview", "data-browser", "single-factor", "multi-factor", "ai-analysis"];

const LEGACY_TAB_MAP: Record<string, AnalyticsTab> = {
  "lesson-plan": "single-factor",
  "assessment": "single-factor",
  "score-analytics": "single-factor",
  "student-learning": "multi-factor",
  "db-dashboard": "multi-factor",
  "sro-hub": "overview",
  "ai-workspace": "ai-analysis",
  "ai-sro-report": "ai-analysis",
};

const LEGACY_SUB_MAP: Record<string, string> = {
  "lesson-plan": "lesson",
  "assessment": "exam",
  "score-analytics": "score",
  "student-learning": "progress",
  "db-dashboard": "overview",
  "ai-workspace": "summary",
  "ai-sro-report": "student",
};

function isValidTab(t: string | null): t is AnalyticsTab {
  return VALID_TABS.includes(t as AnalyticsTab);
}

function AnalyticsPageContent({ courseId, activeTab, activeSub, initialClassroomId }: { courseId: string; activeTab: AnalyticsTab; activeSub?: string; initialClassroomId?: string }) {
  return (
    <div className="p-0">
      <AnalyticsDashboard courseId={courseId} activeTab={activeTab} activeSub={activeSub} initialClassroomId={initialClassroomId} />
    </div>
  );
}

function AnalyticsPage() {
  const searchParams = useSearchParams();
  const courseId = searchParams.get("courseId") ?? "";
  const rawTab = searchParams.get("tab");
  const rawSub = searchParams.get("sub");
  const initialClassroomId = searchParams.get("classroom") ?? undefined;

  let activeTab: AnalyticsTab = "overview";
  let activeSub: string | undefined;

  if (isValidTab(rawTab)) {
    activeTab = rawTab;
    activeSub = rawSub ?? undefined;
    if (!activeSub) {
      if (activeTab === "single-factor") activeSub = "lesson";
      else if (activeTab === "multi-factor") activeSub = "overview";
      else if (activeTab === "ai-analysis") activeSub = "summary";
    }
  } else if (rawTab && LEGACY_TAB_MAP[rawTab]) {
    activeTab = LEGACY_TAB_MAP[rawTab];
    activeSub = rawSub ?? LEGACY_SUB_MAP[rawTab];
  }

  return <AnalyticsPageContent courseId={courseId} activeTab={activeTab} activeSub={activeSub} initialClassroomId={initialClassroomId} />;
}

export default function Page() {
  return (
    <Suspense fallback={<div className="p-6 text-center">Loading analytics...</div>}>
      <AnalyticsPage />
    </Suspense>
  );
}
