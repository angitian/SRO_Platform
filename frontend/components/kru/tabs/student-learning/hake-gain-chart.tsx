"use client";

import { useState, useEffect } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine,
  Cell,
} from "recharts";
import { Loader2, AlertCircle } from "lucide-react";
import { SrcBadge } from "../../shared";
import { kruApi } from "@/lib/kru-api";
import { useChartFont } from "@/lib/accessibility/chart-font";
import { saveMappings, getMappingsCount, StudentMapping } from "@/lib/lookup-matrix";
import { keyring } from "@/lib/keyring";
import { useAuthStore } from "@/lib/store/auth-store";
import { formatStudentFallbackLabel } from "@/lib/token-utils";
import { resolveStudentName } from "@/lib/decryption-helper";
import { traceDecryptionFlow } from "@/lib/decryption-trace";

function hakeColor(g: number) {
  if (g >= 0.7) return "#10b981";
  if (g >= 0.3) return "#f59e0b";
  return "#ef4444";
}

function resolveTeacherId(user: any): string {
  let teacherId = user?.id || user?.teacher_id || "";
  if (!teacherId && typeof window !== "undefined") {
    try {
      const rawUser = localStorage.getItem("sro_user") || localStorage.getItem("user") || localStorage.getItem("auth-storage");
      if (rawUser) {
        const parsed = JSON.parse(rawUser);
        const u = parsed.state?.user || parsed.user || parsed;
        teacherId = u?.id || u?.teacher_id || "";
      }
    } catch (e) {}
  }
  return teacherId;
}

interface HakeRow {
  studentId: string;
  pre: number;
  post: number;
  gain: number;
  encrypted_name?: string | null;
  encryption_key_version?: number;
}

interface HakeGainChartProps {
  data: HakeRow[];
  loading: boolean;
  courseId?: string;
  classroomTokens?: string[];
}

export function HakeGainChart({ data, loading, courseId, classroomTokens }: HakeGainChartProps) {
  const { chartFont } = useChartFont();
  const { user } = useAuthStore();
  const [studentNameMap, setStudentNameMap] = useState<Record<string, string>>({});
  const [isKeyMissing, setIsKeyMissing] = useState(false);
  const classroomKey = (classroomTokens || []).join(",");

  useEffect(() => {
    if (data.length === 0) return;
    let cancelled = false;

    async function resolveNames() {
      const teacherId = resolveTeacherId(user);
      const map: Record<string, string> = {};

      // 1. Check Keyring status for alert banner
      const hasEncryptedData = data.some((item) => item.encrypted_name);
      const maxKeyVersion = data.reduce((max, item) => Math.max(max, item.encryption_key_version ?? 1), 1);
      const sampleKeyData = teacherId ? keyring.getKeyWithFallback(teacherId, maxKeyVersion) : null;
      if (hasEncryptedData && (!sampleKeyData || !sampleKeyData.key)) {
        setIsKeyMissing(true);
      } else {
        setIsKeyMissing(false);
      }

      // 2. Auto-sync IndexedDB Lookup Matrix if Size === 0
      try {
        const count = await getMappingsCount();
        if (count === 0 && teacherId) {
          const targetClassrooms = (classroomTokens && classroomTokens.length > 0) ? classroomTokens : ["ป.2/1", "CU.2/1", ""];
          const newMappings: StudentMapping[] = [];
          for (const cls of targetClassrooms) {
            if (cancelled) break;
            try {
              const res = await kruApi.getStudentsByClassroom(cls);
              const items = (res as any)?.data?.items || [];
              for (const s of items) {
                const anonId = s.anonymized_id || s.id || "";
                if (!anonId) continue;
                const resolved = await resolveStudentName(
                  { anonymized_id: anonId, encrypted_name: s.encrypted_name, encryption_key_version: s.encryption_key_version || 1 },
                  teacherId
                );
                if (resolved.isDecrypted && resolved.realName) {
                  newMappings.push({
                    compositeToken: anonId,
                    realName: resolved.realName,
                    masterToken: cls,
                    gradeLevel: 1,
                    classroom: cls,
                    academicYear: "2569",
                    subjectCode: "",
                    timestamp: Date.now(),
                  });
                }
              }
            } catch (e) {}
          }
          if (newMappings.length > 0) {
            await saveMappings(newMappings);
          }
        }
      } catch (e) {}

      // 3. Run trace for each data item
      for (const item of data) {
        if (item.studentId) {
          traceDecryptionFlow(item.studentId, item.encrypted_name, item.encryption_key_version || 1, teacherId);
        }
      }

      // 4. Resolve student names directly via decryption pipeline (supporting direct API encrypted_name payload)
      for (const item of data) {
        if (cancelled) break;
        const sid = item.studentId;
        if (!sid) continue;

        const resolved = await resolveStudentName(
          {
            anonymized_id: sid,
            encrypted_name: item.encrypted_name,
            encryption_key_version: item.encryption_key_version || 1,
          },
          teacherId
        );

        map[sid] = resolved.displayName;
      }

      if (!cancelled) setStudentNameMap(map);
    }
    resolveNames();
    return () => { cancelled = true; };
  }, [data, user, courseId, classroomKey]);

  const chartData = data.map((r) => ({
    name: studentNameMap[r.studentId] || formatStudentFallbackLabel(r.studentId),
    "g-value": parseFloat(r.gain.toFixed(2)),
    fill: hakeColor(r.gain),
  }));

  return (
    <div className="bg-card border border-border rounded-2xl p-5 shadow-sm">
      <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
        <div>
          <p className="text-sm font-bold text-foreground">📈 ดัชนีพัฒนาการเรียนรู้แท้จริง (Hake's Normalized Gain)</p>
          <p className="text-xs text-muted-foreground mt-0.5">g = (post − pre) / (100 − pre) · clamped to [-1, 1] · per student</p>
        </div>
        <SrcBadge type="db" />
      </div>

      {isKeyMissing && (
        <div className="mb-4 p-3 bg-amber-500/10 border border-amber-500/20 rounded-xl flex items-center gap-2.5 text-xs font-medium text-amber-600 dark:text-amber-400">
          <AlertCircle className="w-4 h-4 flex-shrink-0" />
          <span>กรุณาปลดล็อกกุญแจถอดรหัส (Encryption Key) ในเมนูความปลอดภัย เพื่อแสดงชื่อจริงของนักเรียน</span>
        </div>
      )}

      {loading ? (
        <div className="flex items-center justify-center h-[200px] text-muted-foreground text-sm">
          <Loader2 className="w-4 h-4 animate-spin inline mr-2" /> กำลังโหลด...
        </div>
      ) : chartData.length === 0 ? (
        <div className="flex items-center justify-center h-[200px] text-muted-foreground text-sm">ไม่มีข้อมูล Hake's Gain (ต้องมีอย่างน้อย 2 ครั้งการทดสอบ)</div>
      ) : (
        <ResponsiveContainer width="100%" height={200}>
          <BarChart data={chartData} barSize={28}>
            <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
            <XAxis dataKey="name" tick={{ fontSize: chartFont(10) }} />
            <YAxis domain={[-1, 1]} tick={{ fontSize: chartFont(11) }} tickFormatter={(v) => v.toFixed(1)} />
            <Tooltip
              contentStyle={{ borderRadius: 12, fontSize: chartFont(12) }}
              formatter={(v: number) => [v.toFixed(2), "g-value"]}
            />
            <ReferenceLine y={0} stroke="hsl(var(--border))" />
            <ReferenceLine y={0.7} stroke="#10b981" strokeDasharray="4 4" label={{ value: "สูง (0.7)", fontSize: chartFont(10), fill: "#10b981" }} />
            <ReferenceLine y={0.3} stroke="#f59e0b" strokeDasharray="4 4" label={{ value: "ต่ำ (0.3)", fontSize: chartFont(10), fill: "#f59e0b" }} />
            <Bar dataKey="g-value" radius={[4, 4, 0, 0]}>
              {chartData.map((entry, index) => (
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
  );
}
