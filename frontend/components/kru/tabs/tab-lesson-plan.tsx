"use client";

import { useState, useEffect } from "react";
import { kruApi } from "@/lib/kru-api";
import { FilterContext } from "../analytics-dashboard";
import { AlignmentTable } from "./lesson-plan/alignment-table";
import { CrossClassComparison } from "./lesson-plan/cross-class-comparison";

interface CurriculumStandard {
  code: string;
  name: string;
  body: string;
  covered: number;
  total: number;
  score: number;
  status: "pass" | "warn" | "fail";
}

interface CrossClassRow {
  classroom: string;
  mean: number;
  sd: number;
  alignmentScore: number;
  passRate: number;
}

interface TabLessonPlanProps {
  courseId?: string;
  filter?: FilterContext | null;
}

export function TabLessonPlan({ courseId = "", filter }: TabLessonPlanProps) {
  const [hasTriedLoad, setHasTriedLoad] = useState(false);
  const [alignRes, setAlignRes] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [crossClassData, setCrossClassData] = useState<CrossClassRow[]>([]);
  const [crossClassLoading, setCrossClassLoading] = useState(false);
  const [mounted, setMounted] = useState(false);

  useEffect(() => { setMounted(true); }, []);

  useEffect(() => {
    if (!courseId) {
      setAlignRes(null);
      setCrossClassData([]);
      return;
    }
    let cancelled = false;
    setLoading(true);
    setHasTriedLoad(true);
    kruApi.getCurriculumAlignment(courseId)
      .then((res) => { if (!cancelled) setAlignRes(res); })
      .catch((err) => console.error("Error loading alignment:", err))
      .finally(() => { if (!cancelled) setLoading(false); });

    setCrossClassLoading(true);
    kruApi.getHardStats(courseId, filter?.classrooms)
      .then((res) => {
        if (!cancelled) {
          const classrooms = (res as any)?.data?.classrooms || [];
          setCrossClassData(classrooms.map((c: any) => ({
            classroom: c.name || "",
            mean: c.mean_score ?? 0,
            sd: c.sd ?? 0,
            alignmentScore: c.alignment_score ?? 0,
            passRate: c.pass_rate ?? 0,
          })));
        }
      })
      .catch((err) => console.error("Error loading hard stats:", err))
      .finally(() => { if (!cancelled) setCrossClassLoading(false); });
    return () => { cancelled = true; };
  }, [courseId, filter?.classrooms]);

  const standards: CurriculumStandard[] = ((alignRes as any)?.data?.standards || []);

  return (
    <div className="space-y-5">
      <AlignmentTable standards={standards} loading={loading} hasTriedLoad={hasTriedLoad} />
      <CrossClassComparison data={crossClassData} loading={crossClassLoading} mounted={mounted} />
    </div>
  );
}
