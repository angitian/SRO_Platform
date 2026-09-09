"use client";

import { useState, useEffect } from "react";
import { Users, ShieldAlert, Unlock, Lock, AlertTriangle } from "lucide-react";
import { kruApi } from "@/lib/kru-api";
import { LoadingState, EmptyState, SectionHeader } from "../../shared";
import { keyring } from "@/lib/keyring";
import { useAuthStore } from "@/lib/store/auth-store";
import { getEffectiveTeacherId, resolveTeacherProfile, getCachedTeacherId } from "@/lib/teacher-utils";
import { resolveStudentName } from "@/lib/decryption-helper";
import type { FilterContext } from "../../analytics-dashboard";

interface DataStudentsProps {
  courseId?: string;
  filter?: FilterContext | null;
  initialClassroomId?: string;
}

export function DataStudents({ courseId, filter, initialClassroomId }: DataStudentsProps) {
  const { user } = useAuthStore();
  // P16-audit (W1.2): getEffectiveTeacherId now reads cached Teacher.id first.
  // If the cache is empty (user landed here directly), resolve via API.
  const [teacherId, setTeacherId] = useState<string>(() => getEffectiveTeacherId(user));

  // Resolve authoritative Teacher.id on mount if not yet cached.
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

  const [classrooms, setClassrooms] = useState<any[]>([]);
  const [selectedCls, setSelectedCls] = useState<string>("");
  const [students, setStudents] = useState<any[]>([]);
  const [loadingCls, setLoadingCls] = useState(true);
  const [loadingStu, setLoadingStu] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoadingCls(true);
    setError(null);
    kruApi.getClassrooms()
      .then((res) => {
        if (!cancelled) {
          const items = (res as any)?.data?.items || [];
          setClassrooms(items);
          if (items.length > 0) {
            // P16-audit (data-browser): pre-select the classroom passed via
            // ?classroom=<id> (from the classrooms tab "เปิดแท็บนักเรียน" link).
            const initial = initialClassroomId && items.find((c: any) => c.id === initialClassroomId);
            setSelectedCls(initial ? initial.id : items[0].id);
          }
        }
      })
      .catch((err) => { if (!cancelled) { setClassrooms([]); setError(err?.message || "โหลดข้อมูลห้องเรียนไม่สำเร็จ"); } })
      .finally(() => { if (!cancelled) setLoadingCls(false); });
    return () => { cancelled = true; };
  }, [initialClassroomId]);

  useEffect(() => {
    if (!selectedCls) { setStudents([]); return; }
    let cancelled = false;
    setLoadingStu(true);
    setError(null);
    kruApi.getStudentsByClassroom(selectedCls)
      .then(async (res) => {
        if (cancelled) return;
        const items = (res as any)?.data?.items || [];

        const decrypted = await Promise.all(
          items.map(async (s: any) => {
            const resolved = await resolveStudentName(s, teacherId);
            return {
              ...s,
              ...resolved
            };
          })
        );

        if (!cancelled) setStudents(decrypted);
      })
      .catch((err) => { if (!cancelled) { setStudents([]); setError(err?.message || "โหลดข้อมูลนักเรียนไม่สำเร็จ"); } })
      .finally(() => { if (!cancelled) setLoadingStu(false); });
    return () => { cancelled = true; };
  }, [selectedCls, teacherId]);

  const hasKey = teacherId ? keyring.hasKeys(teacherId) : false;

  return (
    <div className="bg-card border border-border rounded-2xl p-5 shadow-sm">
      <SectionHeader icon={Users} title="รายชื่อนักเรียน" subtitle="เลือกห้องเรียนเพื่อดูรายชื่อนักเรียน" />
      {error && (
        <div className="mb-4 rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 px-4 py-3 flex items-start gap-2">
          <AlertTriangle className="w-4 h-4 text-amber-600 dark:text-amber-400 mt-0.5 shrink-0" />
          <div className="flex-1 text-sm text-amber-800 dark:text-amber-300">
            <p className="font-medium">โหลดข้อมูลไม่สำเร็จ</p>
            <p className="text-xs mt-0.5">{error}</p>
          </div>
        </div>
      )}
      {loadingCls ? <LoadingState label="กำลังโหลดห้องเรียน..." /> : (
        <>
          {!hasKey && teacherId && (
            <div className="mb-4 bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 rounded-xl p-3.5 flex items-start gap-3 text-amber-800 dark:text-amber-300 text-xs">
              <ShieldAlert className="w-4.5 h-4.5 text-amber-600 dark:text-amber-400 shrink-0 mt-0.5" />
              <div>
                <p className="font-bold mb-0.5">⚠️ ไม่พบกุญแจถอดรหัส (Decryption Key) บนอุปกรณ์นี้</p>
                <p className="text-amber-700 dark:text-amber-400 leading-normal mb-1.5">
                  ชื่อของนักเรียนถูกบันทึกแบบเข้ารหัสเพื่อความปลอดภัยตามมาตรฐาน PDPA คุณสามารถแสดงชื่อจริงของนักเรียนได้โดยนำเข้าไฟล์กุญแจถอดรหัสของครู หรือจัดการในหน้าจัดการนักเรียน
                </p>
                <a
                  href="/plugins/kru/students"
                  className="font-bold text-amber-900 dark:text-amber-200 underline hover:text-amber-950 dark:hover:text-amber-100 transition-colors"
                >
                  ตั้งค่ากุญแจถอดรหัส →
                </a>
              </div>
            </div>
          )}

          <div className="mb-4">
            <select
              value={selectedCls}
              onChange={(e) => setSelectedCls(e.target.value)}
              className="w-full md:w-64 border border-input bg-transparent rounded-xl px-3 py-2 text-sm focus:ring-2 focus:ring-ring outline-none"
            >
              {classrooms.map((c: any) => (
                <option key={c.id} value={c.id}>{c.name || c.classroom_name}</option>
              ))}
            </select>
          </div>
          {loadingStu ? <LoadingState label="กำลังโหลดนักเรียน..." /> :
            students.length === 0 ? <EmptyState label="ไม่มีข้อมูลนักเรียนในห้องนี้" /> : (
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="bg-muted/50">
                      <th className="text-left px-3 py-2.5 font-semibold text-muted-foreground text-xs">รหัส</th>
                      <th className="text-left px-3 py-2.5 font-semibold text-muted-foreground text-xs">ชื่อ-สกุล</th>
                      <th className="text-left px-3 py-2.5 font-semibold text-muted-foreground text-xs">ระดับชั้น</th>
                      <th className="text-left px-3 py-2.5 font-semibold text-muted-foreground text-xs">ห้อง</th>
                    </tr>
                  </thead>
                  <tbody>
                    {students.map((s: any, i: number) => (
                      <tr key={s.id || i} className="border-t border-border/50 hover:bg-muted/30 transition-colors">
                        <td className="px-3 py-2.5 font-mono text-xs text-muted-foreground">{s.anonymized_id || s.student_id || "-"}</td>
                        <td className="px-3 py-2.5 font-semibold text-foreground">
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
                        <td className="px-3 py-2.5 text-muted-foreground">{s.grade_level || s.academic_level || "-"}</td>
                        <td className="px-3 py-2.5 text-muted-foreground">{s.classroom || "-"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
        </>
      )}
    </div>
  );
}
