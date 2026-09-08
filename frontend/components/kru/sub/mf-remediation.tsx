"use client";

import { useState, useEffect, useCallback } from "react";
import { Users, Loader2 } from "lucide-react";
import { Skeleton } from "../shared";
import { kruApi } from "@/lib/kru-api";
import { FilterContext } from "../analytics-dashboard";
import { SrcBadge } from "../shared";

import { keyring } from "@/lib/keyring";
import { importAesKey, aesGcmDecrypt } from "@/lib/encryption";
import { getMapping } from "@/lib/lookup-matrix";
import { useAuthStore } from "@/lib/store/auth-store";
import { resolveTeacherProfile, getCachedTeacherId } from "@/lib/teacher-utils";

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

interface MfRemediationProps {
  courseId: string;
  filter?: FilterContext | null;
}

export function MfRemediation({ courseId, filter }: MfRemediationProps) {
  const { user } = useAuthStore();
  const classroomTokens: string[] = filter?.classrooms?.filter(Boolean) ?? [];
  const classroomKey = classroomTokens.join(",");
  const dimension = filter?.dimension || "classroom";

  const [redZone, setRedZone] = useState<RedZoneRow[]>([]);
  const [remediationGroups, setRemediationGroups] = useState<RemediationGroup[]>([]);
  const [studentNameMap, setStudentNameMap] = useState<Record<string, string>>({});
  const [loadingRedZone, setLoadingRedZone] = useState(false);
  const [loadingRemediation, setLoadingRemediation] = useState(false);

  const fetch = useCallback(async () => {
    if (!courseId) return;

    setLoadingRedZone(true);
    try {
      const res = await kruApi.getRedZone(courseId, classroomTokens, dimension);
      setRedZone((res as any)?.data?.rows || []);
    } catch { setRedZone([]); }
    finally { setLoadingRedZone(false); }

    setLoadingRemediation(true);
    try {
      const res = await kruApi.getRemediationGroups(courseId, classroomTokens, dimension);
      setRemediationGroups((res as any)?.data?.groups || []);
    } catch { setRemediationGroups([]); }
    finally { setLoadingRemediation(false); }
  }, [courseId, classroomKey, dimension]);

  useEffect(() => { fetch(); }, [fetch]);

  useEffect(() => {
    if (remediationGroups.length === 0) return;
    let cancelled = false;
    async function resolveNames() {
      // Prefer cached authoritative Teacher.id; fall back to user.teacher_id.
      // NEVER fall back to user.id (audit C1.5).
      let teacherId = getCachedTeacherId();
      if (!teacherId) teacherId = (user as any)?.teacher_id || "";
      if (!teacherId) teacherId = await resolveTeacherProfile();
      const map: Record<string, string> = {};

      for (const group of remediationGroups) {
        for (const sid of group.students || []) {
          if (!sid || map[sid]) continue;

          try {
            const mapping = await getMapping(sid);
            if (mapping?.realName) {
              map[sid] = mapping.realName;
              continue;
            }
          } catch (e) {}
        }
      }

      if (!cancelled) {
        setStudentNameMap(map);
      }
    }
    resolveNames();
    return () => { cancelled = true; };
  }, [remediationGroups, user]);

  return (
    <div className="space-y-5">
      {/* Dynamic Remediation Groups */}
      <div className="bg-card border border-border rounded-2xl p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
          <div>
            <p className="text-sm font-bold text-foreground">🔄 จัดกลุ่มซ่อมเสริมอัตโนมัติ (Dynamic Remediation Groups)</p>
            <p className="text-xs text-muted-foreground mt-0.5">WHERE percentage &lt; 60 GROUP BY learning_objective_id</p>
          </div>
          <SrcBadge type="db" />
        </div>
        {loadingRemediation ? (
          <div className="space-y-2 animate-pulse">
            <Skeleton className="h-14 w-full" />
            <Skeleton className="h-14 w-full" />
          </div>
        ) : remediationGroups.length === 0 ? (
          <div className="flex items-center justify-center h-20 text-muted-foreground text-sm">ไม่มีนักเรียนที่ต้องซ่อมเสริม</div>
        ) : (
          <div className="space-y-3">
            {remediationGroups.map((group) => (
              <div key={group.lo} className="border border-border rounded-xl p-4 hover:border-indigo-200 dark:hover:border-indigo-800 transition-colors">
                <div className="flex items-start justify-between mb-2 flex-wrap gap-2">
                  <div>
                    <span className="font-bold text-indigo-700 dark:text-indigo-400 text-sm mr-2">{group.lo}</span>
                    <span className="text-sm text-foreground">{group.title}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="text-xs bg-muted text-muted-foreground px-2 py-0.5 rounded-full">{group.bloomLevel}</span>
                    <span className="text-xs bg-red-100 dark:bg-red-950/60 text-red-700 dark:text-red-300 px-2 py-0.5 rounded-full font-bold flex items-center gap-1">
                      <Users className="w-3 h-3" />{group.studentCount} คน
                    </span>
                  </div>
                </div>
                <div className="flex flex-wrap gap-1.5 mt-2">
                  {group.students.map((sid) => (
                    <span key={sid} className="text-xs bg-indigo-50 dark:bg-indigo-950/40 text-indigo-700 dark:text-indigo-300 px-2 py-0.5 rounded-full font-medium">
                      {studentNameMap[sid] || sid}
                    </span>
                  ))}
                  {group.studentCount > group.students.length && (
                    <span className="text-xs text-muted-foreground">+{group.studentCount - group.students.length} เพิ่มเติม</span>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Red Zone Aggregate */}
      <div className="bg-card border border-border rounded-2xl p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
          <div>
            <p className="text-sm font-bold text-foreground">🚦 สรุปนักเรียนกลุ่มเสี่ยงรายห้องเรียน (Red Zone Aggregate)</p>
            <p className="text-xs text-muted-foreground mt-0.5">student_performances GROUP BY classroom · performance buckets</p>
          </div>
          <SrcBadge type="db" />
        </div>
        {loadingRedZone ? (
          <div className="space-y-2 animate-pulse">
            <Skeleton className="h-10 w-full" />
            <Skeleton className="h-10 w-full" />
            <Skeleton className="h-10 w-full" />
          </div>
        ) : redZone.length === 0 ? (
          <div className="flex items-center justify-center h-20 text-muted-foreground text-sm">ไม่มีข้อมูลนักเรียนกลุ่มเสี่ยง</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="bg-muted/50">
                  <th className="text-left px-3 py-2.5 font-semibold text-muted-foreground text-xs">ห้องเรียน</th>
                  <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs">🟢 ปกติ</th>
                  <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs">🟡 เฝ้าระวัง</th>
                  <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs">🔴 เสี่ยงสูง</th>
                  <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs">รวม</th>
                </tr>
              </thead>
              <tbody>
                {redZone.map((row) => (
                  <tr key={row.classroom} className="border-t border-border hover:bg-muted/30 transition-colors">
                    <td className="px-3 py-2.5 font-semibold text-foreground">{row.classroom}</td>
                    <td className="px-3 py-2.5 text-center font-semibold text-emerald-700 dark:text-emerald-400">{row.normal}</td>
                    <td className="px-3 py-2.5 text-center font-semibold text-amber-700 dark:text-amber-400">{row.watch}</td>
                    <td className="px-3 py-2.5 text-center font-semibold text-red-700 dark:text-red-400">{row.risk}</td>
                    <td className="px-3 py-2.5 text-center text-muted-foreground">{row.total}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
