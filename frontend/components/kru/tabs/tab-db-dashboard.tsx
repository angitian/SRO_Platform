"use client";

import { useState, useEffect, useMemo } from "react";
import { postgresApi } from "@/lib/api";
import { kruApi } from "@/lib/kru-api";
import { FilterContext } from "../analytics-dashboard";
import { keyring } from "@/lib/keyring";
import { importAesKey, aesGcmDecrypt } from "@/lib/aes-gcm";
import { getMapping } from "@/lib/lookup-matrix";
import { useAuthStore } from "@/lib/store/auth-store";
import { StatCards } from "./db-dashboard/stat-cards";
import { BehavioralScatter } from "./db-dashboard/behavioral-scatter";
import { StudentTable } from "./db-dashboard/student-table";

interface StudentRow {
  id: string;
  score: number;
  timeTaken: number;
  attempts: number;
  riskLevel: "normal" | "watch" | "risk";
  specialNeeds?: string;
  recordCount?: number;
  assessmentDate?: string;
}

interface ScatterPoint {
  time: number;
  score: number;
  attempts: number;
  behavior: "guess" | "confused" | "normal";
  studentId: string;
}

interface HardStats {
  mean: number;
  sd: number;
  pass_rate: number;
  red_zone: number;
}

interface TabDbDashboardProps {
  courseId: string;
  filter?: FilterContext | null;
}

export function TabDbDashboard({ courseId, filter }: TabDbDashboardProps) {
  const { user } = useAuthStore();

  const [filterAttempts, setFilterAttempts] = useState<"all" | "1" | ">1">("all");
  const [viewMode, setViewMode] = useState<"grouped" | "raw">("grouped");
  const [showStudentNames, setShowStudentNames] = useState<boolean>(true);
  const [studentNameMap, setStudentNameMap] = useState<Record<string, string>>({});
  const [classroomRoster, setClassroomRoster] = useState<any[]>([]);

  const [stats, setStats] = useState<HardStats | null>(null);
  const [statsLoading, setStatsLoading] = useState(true);
  const [statsError, setStatsError] = useState("");
  const [hasTriedStatsLoad, setHasTriedStatsLoad] = useState(false);
  const [hasTriedPerfLoad, setHasTriedPerfLoad] = useState(false);
  const [perfRes, setPerfRes] = useState<any>(null);
  const [perfLoading, setPerfLoading] = useState(false);

  useEffect(() => {
    if (!courseId) return;
    let cancelled = false;
    setHasTriedPerfLoad(true);
    setPerfLoading(true);
    kruApi.getStudentPerformances(undefined, { academicContextId: courseId, size: 500 })
      .then((res) => { if (!cancelled) setPerfRes(res); })
      .catch(() => { if (!cancelled) setPerfRes(null); })
      .finally(() => { if (!cancelled) setPerfLoading(false); });
    return () => { cancelled = true; };
  }, [courseId]);

  useEffect(() => {
    if (!courseId) return;
    let cancelled = false;
    async function loadRoster() {
      try {
        const clsRes = await kruApi.getClassrooms();
        const classrooms = (clsRes as any)?.data?.items || (clsRes as any)?.data || [];
        let targetClsId = filter?.classrooms?.[0];
        if (!targetClsId && classrooms.length > 0) {
          const matched = classrooms.find((c: any) => c.academic_context_id === courseId || c.course_id === courseId) || classrooms[0];
          targetClsId = matched.id;
        }
        if (targetClsId) {
          const stRes = await kruApi.getStudentsByClassroom(targetClsId);
          const stItems = (stRes as any)?.data?.items || [];
          if (!cancelled) setClassroomRoster(stItems);
        }
      } catch (e) {
        console.warn("Failed to load classroom roster:", e);
      }
    }
    loadRoster();
    return () => { cancelled = true; };
  }, [courseId, filter]);

  useEffect(() => {
    if (!courseId) {
      setStatsLoading(false);
      setHasTriedStatsLoad(true);
      return;
    }
    setStatsLoading(true);
    setStatsError("");
    const timeoutId = setTimeout(() => {
      setStatsLoading(false);
      setHasTriedStatsLoad(true);
    }, 5000);

    postgresApi.get(`/analytics/hard-stats/${courseId}`)
      .then(res => { setStats(res.data); clearTimeout(timeoutId); })
      .catch(() => { setStatsError(""); clearTimeout(timeoutId); })
      .finally(() => { setStatsLoading(false); setHasTriedStatsLoad(true); clearTimeout(timeoutId); });
  }, [courseId]);

  useEffect(() => {
    let cancelled = false;
    async function resolveNames() {
      const teacherId = user?.id || (user as any)?.teacher_id || "";
      const map: Record<string, string> = {};
      const rawItems = (perfRes as any)?.data?.items || [];
      const allEntities = [...classroomRoster, ...rawItems];

      for (const item of allEntities) {
        const studentId = item.anonymized_id || item.student_id || item.id;
        const rawId = item.raw_student_id || item.id;
        if (!studentId) continue;

        try {
          const mapping = await getMapping(studentId);
          if (mapping?.realName) {
            map[studentId] = mapping.realName;
            if (rawId) map[rawId] = mapping.realName;
            if (item.student_id) map[item.student_id] = mapping.realName;
            continue;
          }
        } catch (e) { /* ignore */ }

        if (item.encrypted_name && teacherId) {
          try {
            const keyData = keyring.getKeyWithFallback(teacherId, item.encryption_key_version || 1);
            if (keyData?.key) {
              const cryptoKey = await importAesKey(keyData.key);
              const decryptedVal = await aesGcmDecrypt(item.encrypted_name, cryptoKey);
              if (decryptedVal && decryptedVal.trim()) {
                const cleanName = decryptedVal.trim();
                map[studentId] = cleanName;
                if (rawId) map[rawId] = cleanName;
                if (item.student_id) map[item.student_id] = cleanName;
                if (item.anonymized_id) map[item.anonymized_id] = cleanName;
              }
            }
          } catch (e) { /* ignore */ }
        }
      }
      if (!cancelled) setStudentNameMap(map);
    }
    resolveNames();
    return () => { cancelled = true; };
  }, [perfRes, classroomRoster, user]);

  const rawApiStudents = useMemo(() => {
    return ((perfRes as any)?.data?.items || []).map((p: any) => {
      const pct = p.percentage ?? (p.score && p.max_score ? Math.round((p.score / p.max_score) * 100) : (p.score ?? 0));
      return {
        id: p.anonymized_id || p.student_id || "STD-???",
        rawStudentId: p.raw_student_id || p.student_id,
        anonymizedId: p.anonymized_id || p.student_id,
        score: pct,
        timeTaken: p.time_taken_minutes ?? 0,
        attempts: p.attempts ?? 1,
        riskLevel: pct >= 60 ? "normal" : pct >= 50 ? "watch" : "risk" as const,
        assessmentDate: p.assessment_date ? new Date(p.assessment_date).toLocaleDateString("th-TH") : undefined,
      };
    });
  }, [perfRes]);

  const groupedStudents: StudentRow[] = useMemo(() => {
    const groups: Record<string, { id: string; scores: number[]; times: number[]; attempts: number[]; count: number; specialNeeds?: string }> = {};
    for (const s of classroomRoster) {
      const sid = s.anonymized_id || s.id;
      groups[sid] = { id: sid, scores: [], times: [], attempts: [], count: 0, specialNeeds: s.special_needs };
      if (s.id) groups[s.id] = groups[sid];
    }
    for (const item of rawApiStudents) {
      const sid = item.anonymizedId || item.rawStudentId || item.id;
      if (!groups[sid]) groups[sid] = { id: sid, scores: [], times: [], attempts: [], count: 0 };
      groups[sid].scores.push(item.score);
      groups[sid].times.push(item.timeTaken);
      groups[sid].attempts.push(item.attempts);
      groups[sid].count += 1;
    }
    const uniqueGroups = Array.from(new Set(Object.values(groups)));
    return uniqueGroups.map((g) => {
      const hasScores = g.scores.length > 0;
      const avgScore = hasScores ? Math.round(g.scores.reduce((a, b) => a + b, 0) / g.scores.length) : 0;
      return {
        id: g.id,
        score: avgScore,
        timeTaken: g.times.reduce((a, b) => a + b, 0),
        attempts: g.attempts.reduce((a, b) => a + b, 0),
        riskLevel: !hasScores ? "normal" : avgScore >= 60 ? "normal" : avgScore >= 50 ? "watch" : "risk" as const,
        recordCount: g.count,
        specialNeeds: g.specialNeeds,
      };
    });
  }, [classroomRoster, rawApiStudents]);

  const uniqueStudentCount = groupedStudents.length;
  const displayedStudents = viewMode === "grouped" ? groupedStudents : rawApiStudents;

  const scatterData: ScatterPoint[] = rawApiStudents.map((s: any) => ({
    time: s.timeTaken,
    score: s.score,
    attempts: s.attempts,
    behavior: s.timeTaken < 10 && s.score > 80 ? "guess" : s.timeTaken > 25 && s.score < 50 ? "confused" : "normal",
    studentId: s.id,
  }));

  return (
    <div className="space-y-5">
      <StatCards
        stats={stats}
        loading={statsLoading}
        hasTriedLoad={hasTriedStatsLoad}
        error={statsError}
        uniqueStudentCount={uniqueStudentCount}
      />
      <BehavioralScatter
        data={scatterData}
        filterAttempts={filterAttempts}
        onFilterChange={setFilterAttempts}
      />
      <StudentTable
        students={displayedStudents}
        loading={perfLoading}
        hasTriedLoad={hasTriedPerfLoad}
        viewMode={viewMode}
        onViewModeChange={setViewMode}
        showStudentNames={showStudentNames}
        onToggleNames={() => setShowStudentNames(!showStudentNames)}
        studentNameMap={studentNameMap}
        courseId={courseId}
        uniqueStudentCount={uniqueStudentCount}
        rawCount={rawApiStudents.length}
      />
    </div>
  );
}

