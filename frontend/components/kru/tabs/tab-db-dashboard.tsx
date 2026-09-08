"use client";

import { useState, useEffect, useMemo } from "react";
import { postgresApi } from "@/lib/api";
import { kruApi } from "@/lib/kru-api";
import { FilterContext } from "../analytics-dashboard";
import { useAuthStore } from "@/lib/store/auth-store";
import { getEffectiveTeacherId, resolveTeacherProfile, getCachedTeacherId } from "@/lib/teacher-utils";
import { resolveStudentName } from "@/lib/decryption-helper";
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
  // P16-audit (W1.3): resolve authoritative Teacher.id via API if cache empty.
  const [teacherId, setTeacherId] = useState<string>(() => getEffectiveTeacherId(user));
  useEffect(() => {
    if (teacherId) return;
    let cancelled = false;
    async function loadTeacher() {
      const cached = getCachedTeacherId();
      if (cached) { if (!cancelled) setTeacherId(cached); return; }
      const id = await resolveTeacherProfile();
      if (!cancelled) setTeacherId(id);
    }
    loadTeacher();
    return () => { cancelled = true; };
  }, [teacherId]);

  const [filterAttempts, setFilterAttempts] = useState<"all" | "1" | ">1">("all");
  const [viewMode, setViewMode] = useState<"grouped" | "raw">("grouped");
  const [showStudentNames, setShowStudentNames] = useState<boolean>(true);
  const [studentNameMap, setStudentNameMap] = useState<Record<string, string>>({});
  const [classroomRoster, setClassroomRoster] = useState<any[]>([]);

  const [stats, setStats] = useState<HardStats | null>(null);
  const [statsLoading, setStatsLoading] = useState(true);
  const [statsError, setStatsError] = useState("");
  const [hasTriedStatsLoad, setHasTriedStatsLoad] = useState(false);
  // P16-audit (C3.7): surface performance + roster load failures so the
  // dashboard doesn't silently show 0 students / 0% when the API failed.
  const [perfError, setPerfError] = useState<string | null>(null);
  const [rosterError, setRosterError] = useState<string | null>(null);
  const [hasTriedPerfLoad, setHasTriedPerfLoad] = useState(false);
  const [perfRes, setPerfRes] = useState<any>(null);
  const [perfLoading, setPerfLoading] = useState(false);

  // State Reset on courseId / filter change to prevent cross-contamination data leakage
  useEffect(() => {
    setStudentNameMap({});
    setClassroomRoster([]);
    setPerfRes(null);
    setStats(null);
  }, [courseId, filter]);

  useEffect(() => {
    if (!courseId) return;
    let cancelled = false;
    setHasTriedPerfLoad(true);
    setPerfLoading(true);
    setPerfError(null);
    kruApi.getStudentPerformances(undefined, { academicContextId: courseId, size: 500 })
      .then((res) => { if (!cancelled) setPerfRes(res); })
      .catch((err: any) => {
        if (!cancelled) {
          setPerfRes(null);
          setPerfError(err?.response?.data?.detail || err?.message || "โหลดข้อมูลผลการเรียนไม่สำเร็จ");
        }
      })
      .finally(() => { if (!cancelled) setPerfLoading(false); });
    return () => { cancelled = true; };
  }, [courseId]);

  useEffect(() => {
    if (!courseId) return;
    let cancelled = false;
    async function loadRoster() {
      try {
        setRosterError(null);
        const clsRes = await kruApi.getClassrooms();
        const classrooms = (clsRes as any)?.data?.items || (clsRes as any)?.data || [];
        let targetClsId = filter?.classrooms?.[0];
        if (!targetClsId && classrooms.length > 0) {
          // P16-audit (W2.4): classrooms schema doesn't have academic_context_id
          // or course_id fields — match by classroom.id directly. Fall back to
          // the first classroom only when no direct match exists.
          const matched = classrooms.find((c: any) => c.id === courseId) || classrooms[0];
          targetClsId = matched.id;
        }
        if (targetClsId) {
          const stRes = await kruApi.getStudentsByClassroom(targetClsId);
          const stItems = (stRes as any)?.data?.items || [];
          if (!cancelled) setClassroomRoster(stItems);
        }
      } catch (e: any) {
        // P16-audit (C3.7): surface the error instead of console.warn only.
        if (!cancelled) {
          setRosterError(e?.response?.data?.detail || e?.message || "โหลดรายชื่อนักเรียนไม่สำเร็จ");
        }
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
    setStatsError(""); // clear previous error on retry
    const timeoutId = setTimeout(() => {
      setStatsLoading(false);
      setHasTriedStatsLoad(true);
    }, 5000);

    postgresApi.get(`/analytics/hard-stats/${courseId}`)
      .then(res => { setStats(res.data); clearTimeout(timeoutId); })
      .catch((err: any) => {
        // P16-audit (C3.7): set the actual error message, not an empty string.
        setStatsError(err?.response?.data?.detail || err?.message || "โหลดสถิติไม่สำเร็จ");
        clearTimeout(timeoutId);
      })
      .finally(() => { setStatsLoading(false); setHasTriedStatsLoad(true); clearTimeout(timeoutId); });
  }, [courseId]);

  useEffect(() => {
    let cancelled = false;
    async function resolveNames() {
      const map: Record<string, string> = {};
      const rawItems = (perfRes as any)?.data?.items || [];
      const allEntities = [...classroomRoster, ...rawItems];

      for (const item of allEntities) {
        const studentId = item.anonymized_id || item.student_id || item.id;
        const rawId = item.raw_student_id || item.id;
        if (!studentId) continue;

        const resolved = await resolveStudentName(item, teacherId);
        if (resolved.isDecrypted && resolved.realName) {
          map[studentId] = resolved.realName;
          if (rawId) map[rawId] = resolved.realName;
          if (item.student_id) map[item.student_id] = resolved.realName;
          if (item.anonymized_id) map[item.anonymized_id] = resolved.realName;
        }
      }
      if (!cancelled) setStudentNameMap(map);
    }
    resolveNames();
    return () => { cancelled = true; };
  }, [perfRes, classroomRoster, teacherId]);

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

