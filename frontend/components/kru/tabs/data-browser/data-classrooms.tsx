"use client";

import { useState, useEffect } from "react";
import { School, AlertTriangle, ChevronDown, ChevronUp, ExternalLink, Lock, Unlock, ShieldAlert } from "lucide-react";
import { kruApi } from "@/lib/kru-api";
import { LoadingState, EmptyState, SectionHeader } from "../../shared";
import { deriveClassroomGradeLabel } from "@/lib/course-source";
import { keyring } from "@/lib/keyring";
import { useAuthStore } from "@/lib/store/auth-store";
import { getEffectiveTeacherId, resolveTeacherProfile, getCachedTeacherId } from "@/lib/teacher-utils";
import { resolveStudentName } from "@/lib/decryption-helper";
import type { FilterContext } from "../../analytics-dashboard";

interface DataClassroomsProps {
  courseId?: string;
  filter?: FilterContext | null;
}

export function DataClassrooms({ courseId, filter }: DataClassroomsProps) {
  const { user } = useAuthStore();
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

  const [data, setData] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [expandedId, setExpandedId] = useState<string | null>(null);
  const [studentsByClass, setStudentsByClass] = useState<Record<string, { loading: boolean; items: any[]; error?: string }>>({});

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    const params = filter?.year || filter?.semester ? { academic_year: filter?.year, semester: filter?.semester } : undefined;
    kruApi.getClassrooms(params)
      .then((res) => {
        if (!cancelled) setData((res as any)?.data?.items || []);
      })
      .catch((err) => { if (!cancelled) { setData([]); setError(err?.message || "โหลดข้อมูลห้องเรียนไม่สำเร็จ"); } })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [filter?.year, filter?.semester]);

  const hasKey = teacherId ? keyring.hasKeys(teacherId) : false;

  const toggleExpand = async (cls: any) => {
    const id = cls.id;
    if (expandedId === id) {
      setExpandedId(null);
      return;
    }
    setExpandedId(id);
    // Load students if not already loaded
    if (!studentsByClass[id]) {
      setStudentsByClass((prev) => ({ ...prev, [id]: { loading: true, items: [] } }));
      try {
        const res = await kruApi.getStudentsByClassroom(id);
        const items = (res as any)?.data?.items || [];
        const decrypted = await Promise.all(
          items.map(async (s: any) => {
            const resolved = await resolveStudentName(s, teacherId);
            return { ...s, ...resolved };
          })
        );
        setStudentsByClass((prev) => ({ ...prev, [id]: { loading: false, items: decrypted } }));
      } catch (err: any) {
        setStudentsByClass((prev) => ({
          ...prev,
          [id]: { loading: false, items: [], error: err?.message || "โหลดนักเรียนไม่สำเร็จ" },
        }));
      }
    }
  };

  const goToStudentsTab = (cls: any) => {
    const url = `/plugins/kru/analytics?tab=data-browser&sub=students&classroom=${encodeURIComponent(cls.id)}`;
    window.location.href = url;
  };

  return (
    <div className="bg-card border border-border rounded-2xl p-5 shadow-sm">
      <SectionHeader icon={School} title="รายการห้องเรียน" subtitle="ข้อมูลห้องเรียนทั้งหมด — คลิกแถวเพื่อดูรายชื่อนักเรียน" />

      {error && (
        <div className="mb-4 rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 px-4 py-3 flex items-start gap-2">
          <AlertTriangle className="w-4 h-4 text-amber-600 dark:text-amber-400 mt-0.5 shrink-0" />
          <div className="flex-1 text-sm text-amber-800 dark:text-amber-300">
            <p className="font-medium">โหลดข้อมูลไม่สำเร็จ</p>
            <p className="text-xs mt-0.5">{error}</p>
          </div>
        </div>
      )}

      {loading ? <LoadingState label="กำลังโหลดห้องเรียน..." /> :
        data.length === 0 ? <EmptyState label="ไม่มีข้อมูลห้องเรียน" /> : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="bg-muted/50">
                  <th className="text-left px-3 py-2.5 font-semibold text-muted-foreground text-xs">ชื่อห้อง</th>
                  <th className="text-left px-3 py-2.5 font-semibold text-muted-foreground text-xs">ระดับชั้น</th>
                  <th className="text-left px-3 py-2.5 font-semibold text-muted-foreground text-xs">ปีการศึกษา</th>
                  <th className="text-left px-3 py-2.5 font-semibold text-muted-foreground text-xs">ภาคเรียน</th>
                  <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs">นักเรียน</th>
                  <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs w-20"></th>
                </tr>
              </thead>
              <tbody>
                {data.map((c: any, i: number) => {
                  const isExpanded = expandedId === c.id;
                  const studentState = studentsByClass[c.id];
                  return (
                    <>
                      <tr
                        key={c.id || i}
                        className="border-t border-border/50 hover:bg-muted/30 transition-colors cursor-pointer"
                        onClick={() => toggleExpand(c)}
                      >
                        <td className="px-3 py-2.5 font-semibold text-foreground">{c.name || c.classroom_name || "-"}</td>
                        <td className="px-3 py-2.5 text-muted-foreground">
                          {deriveClassroomGradeLabel(c.grade_level) || c.grade_level || c.academic_level || "-"}
                        </td>
                        <td className="px-3 py-2.5 text-muted-foreground">{c.academic_year || "-"}</td>
                        <td className="px-3 py-2.5 text-muted-foreground">{c.semester || "-"}</td>
                        <td className="px-3 py-2.5 text-center text-muted-foreground">{c.student_count ?? "-"}</td>
                        <td className="px-3 py-2.5 text-center">
                          {isExpanded ? (
                            <ChevronUp className="w-4 h-4 text-muted-foreground inline" />
                          ) : (
                            <ChevronDown className="w-4 h-4 text-muted-foreground inline" />
                          )}
                        </td>
                      </tr>
                      {isExpanded && (
                        <tr key={`${c.id}-expand`} className="bg-muted/20">
                          <td colSpan={6} className="px-6 py-4">
                            <div className="flex items-center justify-between mb-3 flex-wrap gap-2">
                              <h4 className="text-xs font-bold text-foreground">รายชื่อนักเรียนในห้อง {c.name || c.classroom_name}</h4>
                              <button
                                onClick={(e) => { e.stopPropagation(); goToStudentsTab(c); }}
                                className="px-3 py-1.5 bg-blue-50 dark:bg-blue-950/40 hover:bg-blue-100 dark:hover:bg-blue-900/40 text-blue-700 dark:text-blue-300 text-xs font-bold rounded-lg border border-blue-200 dark:border-blue-800 flex items-center gap-1.5 transition-colors"
                              >
                                <ExternalLink className="w-3.5 h-3.5" />
                                เปิดแท็บนักเรียน
                              </button>
                            </div>

                            {!hasKey && teacherId && (
                              <div className="mb-3 bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 rounded-xl p-3 flex items-start gap-2 text-amber-800 dark:text-amber-300 text-xs">
                                <ShieldAlert className="w-4 h-4 text-amber-600 dark:text-amber-400 shrink-0 mt-0.5" />
                                <div>
                                  <p className="font-bold mb-0.5">ไม่พบกุญแจถอดรหัส (PDPA)</p>
                                  <p>ชื่อจะแสดงเป็นรหัสเข้ารหัสจนกว่าจะนำเข้ากุญแจ — ไปที่หน้าจัดการนักเรียนเพื่อตั้งค่า</p>
                                </div>
                              </div>
                            )}

                            {studentState?.loading ? (
                              <p className="text-xs text-muted-foreground py-2">กำลังโหลดนักเรียน...</p>
                            ) : studentState?.error ? (
                              <p className="text-xs text-red-600 dark:text-red-400 py-2">{studentState.error}</p>
                            ) : !studentState || studentState.items.length === 0 ? (
                              <p className="text-xs text-muted-foreground py-2">ไม่มีนักเรียนในห้องนี้</p>
                            ) : (
                              <div className="overflow-x-auto">
                                <table className="w-full text-xs">
                                  <thead>
                                    <tr className="bg-muted/40 text-muted-foreground font-semibold border-b border-border/50">
                                      <th className="text-left px-3 py-2">รหัส</th>
                                      <th className="text-left px-3 py-2">ชื่อ-สกุล</th>
                                      <th className="text-left px-3 py-2">ห้อง</th>
                                    </tr>
                                  </thead>
                                  <tbody>
                                    {studentState.items.map((s: any, idx: number) => (
                                      <tr key={s.id || idx} className="border-b border-border/30 hover:bg-muted/30">
                                        <td className="px-3 py-2 font-mono text-muted-foreground">{s.anonymized_id || s.student_id || "-"}</td>
                                        <td className="px-3 py-2 font-semibold text-foreground">
                                          <div className="flex items-center gap-1.5">
                                            <span>{s.displayName}</span>
                                            {s.isDecrypted ? (
                                              <span className="inline-flex items-center gap-0.5 text-xxs bg-green-50 dark:bg-green-950/60 text-green-700 dark:text-green-300 border border-green-200 dark:border-green-800 px-1.5 py-0.5 rounded-full font-normal">
                                                <Unlock className="w-2.5 h-2.5 text-green-600 dark:text-green-400" /> ถอดรหัสแล้ว
                                              </span>
                                            ) : (
                                              <span className="inline-flex items-center gap-0.5 text-xxs bg-amber-50 dark:bg-amber-950/60 text-amber-700 dark:text-amber-300 border border-amber-200 dark:border-amber-800 px-1.5 py-0.5 rounded-full font-normal">
                                                <Lock className="w-2.5 h-2.5 text-amber-600 dark:text-amber-400" /> เข้ารหัส PDPA
                                              </span>
                                            )}
                                          </div>
                                        </td>
                                        <td className="px-3 py-2 text-muted-foreground">{s.classroom || "-"}</td>
                                      </tr>
                                    ))}
                                  </tbody>
                                </table>
                              </div>
                            )}
                          </td>
                        </tr>
                      )}
                    </>
                  );
                })}
              </tbody>
            </table>
          </div>
        )
      }
    </div>
  );
}
