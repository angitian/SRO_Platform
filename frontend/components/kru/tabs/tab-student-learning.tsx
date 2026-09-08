"use client";

import { useState, useEffect, useCallback } from "react";
import { AlertTriangle } from "lucide-react";
import { kruApi } from "@/lib/kru-api";
import { FilterContext } from "../analytics-dashboard";
import { WeeklyTrendsChart } from "./student-learning/weekly-trends-chart";
import { BloomHeatmap } from "./student-learning/bloom-heatmap";
import { BloomCohortChart } from "./student-learning/bloom-cohort-chart";
import { RemediationGroups } from "./student-learning/remediation-groups";
import { RedZoneTable } from "./student-learning/red-zone-table";
import { HakeGainChart } from "./student-learning/hake-gain-chart";

type BloomDomain = "cognitive" | "psychomotor" | "affective";

interface RedZoneRow {
  classroom: string;
  normal: number;
  watch: number;
  risk: number;
  total: number;
}

interface RemediationGroup {
  lo: string;
  title: string;
  bloomLevel: string;
  studentCount: number;
  students: string[];
}

interface HakeRow {
  studentId: string;
  pre: number;
  post: number;
  gain: number;
  encrypted_name?: string | null;
  encryption_key_version?: number;
}

interface TabStudentLearningProps {
  courseId?: string;
  filter?: FilterContext | null;
}

export function TabStudentLearning({ courseId = "", filter }: TabStudentLearningProps) {
  const [bloomDomain, setBloomDomain] = useState<BloomDomain>("cognitive");

  const classroomTokens: string[] = filter?.classrooms?.filter(Boolean) ?? [];
  const classroomKey = classroomTokens.join(",");
  const dimension = filter?.dimension || "classroom";

  const [heatmapData, setHeatmapData] = useState<Array<Record<string, any>>>([]);
  const [weeklyData, setWeeklyData] = useState<{ weeks: string[]; classrooms: string[]; data: any[] }>({ weeks: [], classrooms: [], data: [] });
  const [bloomCohort, setBloomCohort] = useState<{ classrooms: string[]; data: any[] }>({ classrooms: [], data: [] });
  const [redZone, setRedZone] = useState<RedZoneRow[]>([]);
  const [remediationGroups, setRemediationGroups] = useState<RemediationGroup[]>([]);
  const [hakeData, setHakeData] = useState<HakeRow[]>([]);

  const [loadingHeat, setLoadingHeat] = useState(false);
  const [loadingWeekly, setLoadingWeekly] = useState(false);
  const [loadingCohort, setLoadingCohort] = useState(false);
  const [loadingRedZone, setLoadingRedZone] = useState(false);
  const [loadingRemediation, setLoadingRemediation] = useState(false);
  const [loadingHake, setLoadingHake] = useState(false);
  // P16-audit (C3.5): surface analytics load failures instead of converting
  // every error to an empty array — users saw "ไม่มีข้อมูล" when the API
  // actually returned an error (expired session, 500, etc.).
  const [analyticsError, setAnalyticsError] = useState<string | null>(null);

  const fetchAll = useCallback(async () => {
    if (!courseId) return;
    setAnalyticsError(null);
    const errors: string[] = [];

    setLoadingHeat(true);
    try {
      const res = await kruApi.getBloomHeatmap(courseId, classroomTokens, dimension, bloomDomain);
      const body = (res as any)?.data;
      const arr = Array.isArray(body?.data) ? body.data : (Array.isArray(body) ? body : []);
      setHeatmapData(arr);
    }
    catch (err: any) { setHeatmapData([]); errors.push("Bloom Heatmap"); } finally { setLoadingHeat(false); }

    setLoadingWeekly(true);
    try {
      const res = await kruApi.getWeeklyTrends(courseId, classroomTokens, dimension);
      const d = (res as any)?.data || {};
      setWeeklyData({ weeks: d.weeks || [], classrooms: d.classrooms || [], data: d.data || [] });
    } catch (err: any) { setWeeklyData({ weeks: [], classrooms: [], data: [] }); errors.push("แนวโน้มรายสัปดาห์"); }
    finally { setLoadingWeekly(false); }

    setLoadingCohort(true);
    try {
      const res = await kruApi.getBloomCohort(courseId, classroomTokens, dimension, bloomDomain);
      const d = (res as any)?.data || {};
      setBloomCohort({ classrooms: d.classrooms || [], data: d.data || [] });
    } catch (err: any) { setBloomCohort({ classrooms: [], data: [] }); errors.push("Bloom Cohort"); }
    finally { setLoadingCohort(false); }

    setLoadingRedZone(true);
    try { const res = await kruApi.getRedZone(courseId, classroomTokens, dimension); setRedZone((res as any)?.data?.rows || []); }
    catch (err: any) { setRedZone([]); errors.push("Red Zone"); } finally { setLoadingRedZone(false); }

    setLoadingRemediation(true);
    try { const res = await kruApi.getRemediationGroups(courseId, classroomTokens, dimension); setRemediationGroups((res as any)?.data?.groups || []); }
    catch (err: any) { setRemediationGroups([]); errors.push("กลุ่ม remediation"); } finally { setLoadingRemediation(false); }

    setLoadingHake(true);
    try { const res = await kruApi.getHakeGain(courseId, classroomTokens, dimension); setHakeData((res as any)?.data?.data || []); }
    catch (err: any) { setHakeData([]); errors.push("Hake's Gain"); } finally { setLoadingHake(false); }

    if (errors.length > 0) {
      setAnalyticsError(`โหลดข้อมูลไม่สำเร็จ: ${errors.join(", ")} — ลองเข้าสู่ระบบใหม่หรือรีเฟรชหน้า`);
    }
  }, [courseId, classroomKey, dimension, bloomDomain]);

  useEffect(() => { fetchAll(); }, [fetchAll]);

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
    <div className="space-y-5">
      {analyticsError && (
        <div className="rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 px-4 py-3 flex items-start gap-2">
          <AlertTriangle className="w-4 h-4 text-amber-600 dark:text-amber-400 mt-0.5 shrink-0" />
          <div className="flex-1 text-sm text-amber-800 dark:text-amber-300">
            <p className="font-medium">โหลดข้อมูล analytics ไม่สำเร็จบางส่วน</p>
            <p className="text-xs mt-0.5">{analyticsError}</p>
          </div>
        </div>
      )}
      <WeeklyTrendsChart data={weeklyData.data} classrooms={weeklyData.classrooms} loading={loadingWeekly} />
      <BloomHeatmap rows={bloomRows} loading={loadingHeat} domain={bloomDomain} onDomainChange={setBloomDomain} />
      <BloomCohortChart data={bloomCohort.data} classrooms={bloomCohort.classrooms} loading={loadingCohort} />
      <RemediationGroups groups={remediationGroups} loading={loadingRemediation} />
      <RedZoneTable rows={redZone} loading={loadingRedZone} />
      <HakeGainChart data={hakeData} loading={loadingHake} courseId={courseId} classroomTokens={classroomTokens} />
    </div>
  );
}
