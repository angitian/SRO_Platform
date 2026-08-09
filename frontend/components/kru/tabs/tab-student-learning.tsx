"use client";

import { useState, useEffect, useCallback } from "react";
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

  const fetchAll = useCallback(async () => {
    if (!courseId) return;

    setLoadingHeat(true);
    try {
      const res = await kruApi.getBloomHeatmap(courseId, classroomTokens, dimension, bloomDomain);
      const body = (res as any)?.data;
      const arr = Array.isArray(body?.data) ? body.data : (Array.isArray(body) ? body : []);
      setHeatmapData(arr);
    }
    catch { setHeatmapData([]); } finally { setLoadingHeat(false); }

    setLoadingWeekly(true);
    try {
      const res = await kruApi.getWeeklyTrends(courseId, classroomTokens, dimension);
      const d = (res as any)?.data || {};
      setWeeklyData({ weeks: d.weeks || [], classrooms: d.classrooms || [], data: d.data || [] });
    } catch { setWeeklyData({ weeks: [], classrooms: [], data: [] }); }
    finally { setLoadingWeekly(false); }

    setLoadingCohort(true);
    try {
      const res = await kruApi.getBloomCohort(courseId, classroomTokens, dimension, bloomDomain);
      const d = (res as any)?.data || {};
      setBloomCohort({ classrooms: d.classrooms || [], data: d.data || [] });
    } catch { setBloomCohort({ classrooms: [], data: [] }); }
    finally { setLoadingCohort(false); }

    setLoadingRedZone(true);
    try { const res = await kruApi.getRedZone(courseId, classroomTokens, dimension); setRedZone((res as any)?.data?.rows || []); }
    catch { setRedZone([]); } finally { setLoadingRedZone(false); }

    setLoadingRemediation(true);
    try { const res = await kruApi.getRemediationGroups(courseId, classroomTokens, dimension); setRemediationGroups((res as any)?.data?.groups || []); }
    catch { setRemediationGroups([]); } finally { setLoadingRemediation(false); }

    setLoadingHake(true);
    try { const res = await kruApi.getHakeGain(courseId, classroomTokens, dimension); setHakeData((res as any)?.data?.data || []); }
    catch { setHakeData([]); } finally { setLoadingHake(false); }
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
      <WeeklyTrendsChart data={weeklyData.data} classrooms={weeklyData.classrooms} loading={loadingWeekly} />
      <BloomHeatmap rows={bloomRows} loading={loadingHeat} domain={bloomDomain} onDomainChange={setBloomDomain} />
      <BloomCohortChart data={bloomCohort.data} classrooms={bloomCohort.classrooms} loading={loadingCohort} />
      <RemediationGroups groups={remediationGroups} loading={loadingRemediation} />
      <RedZoneTable rows={redZone} loading={loadingRedZone} />
      <HakeGainChart data={hakeData} loading={loadingHake} courseId={courseId} classroomTokens={classroomTokens} />
    </div>
  );
}
