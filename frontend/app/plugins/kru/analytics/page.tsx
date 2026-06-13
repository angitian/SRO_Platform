"use client";

import { Suspense } from "react";
import { useSearchParams } from "next/navigation";
import { AnalyticsDashboard } from "@/components/kru/analytics-dashboard";

type AnalyticsTab = "lesson-plan" | "assessment" | "student-learning" | "sro-hub" | "db-dashboard" | "ai-workspace" | "ai-sro-report";

const VALID_TABS: AnalyticsTab[] = ["lesson-plan", "assessment", "student-learning", "sro-hub", "db-dashboard", "ai-workspace", "ai-sro-report"];

function isValidTab(t: string | null): t is AnalyticsTab {
  return VALID_TABS.includes(t as AnalyticsTab);
}

function AnalyticsPageContent({ courseId, activeTab }: { courseId: string; activeTab: AnalyticsTab }) {
  return (
    <div className="p-0">
      <AnalyticsDashboard courseId={courseId} activeTab={activeTab} />
    </div>
  );
}

function AnalyticsPage() {
  const searchParams = useSearchParams();
  const courseId = searchParams.get("courseId") ?? "";
  const rawTab = searchParams.get("tab");
  const activeTab: AnalyticsTab = isValidTab(rawTab) ? rawTab : "lesson-plan";
  return <AnalyticsPageContent courseId={courseId} activeTab={activeTab} />;
}

export default function Page() {
  return (
    <Suspense fallback={<div className="p-6 text-center">Loading analytics...</div>}>
      <AnalyticsPage />
    </Suspense>
  );
}
