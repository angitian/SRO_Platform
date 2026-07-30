"use client";

import { useState, useEffect, useCallback } from "react";
import {
  LineChart, Line, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend,
  ResponsiveContainer, ReferenceLine, Cell,
} from "recharts";
import { Loader2 } from "lucide-react";
import { Skeleton } from "../shared";
import { kruApi } from "@/lib/kru-api";
import { FilterContext } from "../analytics-dashboard";
import { SrcBadge } from "../shared";

import { keyring } from "@/lib/keyring";
import { importAesKey, aesGcmDecrypt } from "@/lib/aes-gcm";
import { getMapping } from "@/lib/lookup-matrix";
import { useAuthStore } from "@/lib/store/auth-store";
import { useChartFont } from "@/lib/accessibility/chart-font";

const CHART_COLORS = ["#6366f1", "#10b981", "#f59e0b", "#ec4899", "#8b5cf6", "#06b6d4", "#f97316", "#84cc16"];

function hakeColor(g: number) {
  if (g >= 0.7) return "#10b981";
  if (g >= 0.3) return "#f59e0b";
  return "#ef4444";
}

interface MfWeeklyTrendsProps {
  courseId: string;
  filter?: FilterContext | null;
}

export function MfWeeklyTrends({ courseId, filter }: MfWeeklyTrendsProps) {
  const { user } = useAuthStore();
  const { chartFont } = useChartFont();
  const classroomTokens: string[] = filter?.classrooms?.filter(Boolean) ?? [];
  const classroomKey = classroomTokens.join(",");
  const dimension = filter?.dimension || "classroom";

  const [weeklyData, setWeeklyData] = useState<{ weeks: string[]; classrooms: string[]; data: any[] }>({ weeks: [], classrooms: [], data: [] });
  const [hakeData, setHakeData] = useState<Array<{ studentId: string; pre: number; post: number; gain: number }>>([]);
  const [studentNameMap, setStudentNameMap] = useState<Record<string, string>>({});
  const [loadingWeekly, setLoadingWeekly] = useState(false);
  const [loadingHake, setLoadingHake] = useState(false);

  const fetchAll = useCallback(async () => {
    if (!courseId) return;

    setLoadingWeekly(true);
    try {
      const res = await kruApi.getWeeklyTrends(courseId, classroomTokens, dimension);
      const d = (res as any)?.data || {};
      setWeeklyData({ weeks: d.weeks || [], classrooms: d.classrooms || [], data: d.data || [] });
    } catch { setWeeklyData({ weeks: [], classrooms: [], data: [] }); }
    finally { setLoadingWeekly(false); }

    setLoadingHake(true);
    try {
      const res = await kruApi.getHakeGain(courseId, classroomTokens, dimension);
      setHakeData((res as any)?.data?.data || []);
    } catch { setHakeData([]); }
    finally { setLoadingHake(false); }
  }, [courseId, classroomKey, dimension]);

  useEffect(() => { fetchAll(); }, [fetchAll]);

  useEffect(() => {
    if (hakeData.length === 0) return;
    let cancelled = false;
    async function resolveNames() {
      const teacherId = user?.id || (user as any)?.teacher_id || "";
      const map: Record<string, string> = {};

      for (const item of hakeData) {
        const sid = item.studentId;
        if (!sid || map[sid]) continue;

        try {
          const mapping = await getMapping(sid);
          if (mapping?.realName) {
            map[sid] = mapping.realName;
            continue;
          }
        } catch (e) {}
      }

      if (!cancelled) {
        setStudentNameMap(map);
      }
    }
    resolveNames();
    return () => { cancelled = true; };
  }, [hakeData, user]);

  const hakeChartData = hakeData.map((r) => ({
    name: studentNameMap[r.studentId] || r.studentId,
    "g-value": parseFloat(r.gain.toFixed(2)),
    fill: hakeColor(r.gain),
  }));

  return (
    <div className="space-y-5">
      {/* Weekly Trends Line Chart */}
      <div className="bg-card border border-border rounded-2xl p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
          <div>
            <p className="text-sm font-bold text-foreground">📈 แนวโน้มคะแนนเฉลี่ยรายสัปดาห์</p>
            <p className="text-xs text-muted-foreground mt-0.5">student_performances GROUP BY week · per classroom</p>
          </div>
          <SrcBadge type="db" />
        </div>
        {loadingWeekly ? (
          <div className="h-[200px] pt-4 flex items-end gap-3 animate-pulse">
            <Skeleton className="h-[40%] w-full" />
            <Skeleton className="h-[70%] w-full" />
            <Skeleton className="h-[55%] w-full" />
            <Skeleton className="h-[90%] w-full" />
            <Skeleton className="h-[75%] w-full" />
          </div>
        ) : weeklyData.data.length === 0 ? (
          <div className="flex items-center justify-center h-[200px] text-muted-foreground text-sm">ไม่มีข้อมูลแนวโน้มรายสัปดาห์</div>
        ) : (
          <ResponsiveContainer width="100%" height={200}>
            <LineChart data={weeklyData.data}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
              <XAxis dataKey="week" tick={{ fontSize: chartFont(11), fill: "#64748b" }} />
              <YAxis domain={[0, 100]} tick={{ fontSize: chartFont(11), fill: "#64748b" }} tickFormatter={(v) => `${v}%`} />
              <Tooltip contentStyle={{ borderRadius: 12, fontSize: chartFont(12) }} formatter={(v: number) => [`${v}%`, ""]} />
              <Legend wrapperStyle={{ fontSize: chartFont(12) }} />
              {weeklyData.classrooms.map((cls, i) => (
                <Line key={cls} type="monotone" dataKey={cls} stroke={CHART_COLORS[i % CHART_COLORS.length]} strokeWidth={2.5} dot={{ r: 3 }} />
              ))}
              <ReferenceLine y={60} stroke="#ef4444" strokeDasharray="4 4" label={{ value: "เกณฑ์", fontSize: chartFont(10), fill: "#ef4444" }} />
            </LineChart>
          </ResponsiveContainer>
        )}
      </div>

      {/* Hake's Gain Index */}
      <div className="bg-card border border-border rounded-2xl p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
          <div>
            <p className="text-sm font-bold text-foreground">📈 ดัชนีพัฒนาการเรียนรู้แท้จริง (Hake's Normalized Gain)</p>
            <p className="text-xs text-muted-foreground mt-0.5">g = (post − pre) / (100 − pre) · per student</p>
          </div>
          <SrcBadge type="db" />
        </div>
        {loadingHake ? (
          <div className="h-[200px] pt-4 flex items-end gap-3 animate-pulse">
            <Skeleton className="h-[60%] w-full" />
            <Skeleton className="h-[40%] w-full" />
            <Skeleton className="h-[80%] w-full" />
            <Skeleton className="h-[30%] w-full" />
            <Skeleton className="h-[95%] w-full" />
          </div>
        ) : hakeChartData.length === 0 ? (
          <div className="flex items-center justify-center h-[200px] text-muted-foreground text-sm">ไม่มีข้อมูล Hake's Gain (ต้องมีอย่างน้อย 2 ครั้งการทดสอบ)</div>
        ) : (
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={hakeChartData} barSize={28}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
              <XAxis dataKey="name" tick={{ fontSize: chartFont(10), fill: "#64748b" }} />
              <YAxis domain={[0, 1]} tick={{ fontSize: chartFont(11), fill: "#64748b" }} tickFormatter={(v) => v.toFixed(1)} />
              <Tooltip contentStyle={{ borderRadius: 12, fontSize: chartFont(12) }} formatter={(v: number) => [v.toFixed(2), "g-value"]} />
              <ReferenceLine y={0.7} stroke="#10b981" strokeDasharray="4 4" label={{ value: "สูง (0.7)", fontSize: chartFont(10), fill: "#10b981" }} />
              <ReferenceLine y={0.3} stroke="#f59e0b" strokeDasharray="4 4" label={{ value: "ต่ำ (0.3)", fontSize: chartFont(10), fill: "#f59e0b" }} />
              <Bar dataKey="g-value" radius={[4, 4, 0, 0]}>
                {hakeChartData.map((entry, index) => (
                  <Cell key={`bar-${index}`} fill={entry.fill} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        )}
        <div className="flex items-center gap-5 mt-3 text-xs text-muted-foreground flex-wrap">
          <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded-full bg-emerald-500 inline-block" />g ≥ 0.7 = พัฒนาการสูง</span>
          <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded-full bg-amber-400 inline-block" />g 0.3–0.7 = ปานกลาง</span>
          <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded-full bg-red-400 inline-block" />g &lt;0.3 = ต้องช่วยเหลือเร่งด่วน</span>
        </div>
      </div>
    </div>
  );
}
