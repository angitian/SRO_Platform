"use client";

import { useState, useEffect } from "react";
import { School } from "lucide-react";
import { kruApi } from "@/lib/kru-api";
import { LoadingState, EmptyState, SectionHeader } from "../../shared";
import type { FilterContext } from "../../analytics-dashboard";

interface DataClassroomsProps {
  courseId?: string;
  filter?: FilterContext | null;
}

export function DataClassrooms({ courseId, filter }: DataClassroomsProps) {
  const [data, setData] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    const params = filter?.year || filter?.semester ? { academic_year: filter?.year, semester: filter?.semester } : undefined;
    kruApi.getClassrooms(params)
      .then((res) => {
        if (!cancelled) setData((res as any)?.data?.items || []);
      })
      .catch(() => { if (!cancelled) setData([]); })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [filter?.year, filter?.semester]);

  return (
    <div className="bg-card border border-border rounded-2xl p-5 shadow-sm">
      <SectionHeader icon={School} title="รายการห้องเรียน" subtitle="ข้อมูลห้องเรียนทั้งหมดในระบบ" />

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
                </tr>
              </thead>
              <tbody>
                {data.map((c: any, i: number) => (
                  <tr key={c.id || i} className="border-t border-border/50 hover:bg-muted/30 transition-colors">
                    <td className="px-3 py-2.5 font-semibold text-foreground">{c.name || c.classroom_name || "-"}</td>
                    <td className="px-3 py-2.5 text-muted-foreground">{c.grade_level || c.academic_level || "-"}</td>
                    <td className="px-3 py-2.5 text-muted-foreground">{c.academic_year || "-"}</td>
                    <td className="px-3 py-2.5 text-muted-foreground">{c.semester || "-"}</td>
                    <td className="px-3 py-2.5 text-center text-muted-foreground">{c.student_count ?? "-"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
    </div>
  );
}
