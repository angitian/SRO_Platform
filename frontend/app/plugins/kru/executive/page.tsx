"use client";

import { useState, useEffect, useCallback } from "react";
import {
  BarChart2,
  GraduationCap,
  Users,
  TrendingUp,
  AlertTriangle,
  BookOpen,
  Loader2,
  AlertCircle,
  RefreshCw,
  Download,
} from "lucide-react";
import { postgresApi } from "@/lib/api";
import { kruApi } from "@/lib/kru-api";
import { useAuthStore } from "@/lib/store/auth-store";
import { showApiErrorToast } from "@/lib/store/toast-store";
import { Button } from "@/components/ui/button";
import { OBECAlignmentMatrix } from "@/components/kru/obec-alignment-matrix";

// ── Types ────────────────────────────────────────────────────────────────────
interface ExecutiveStats {
  totalTeachers: number;
  totalClassrooms: number;
  totalStudents: number;
  totalCourses: number;
  totalLessonPlans: number;
  totalExams: number;
  avgScore: number | null;
  redZoneCount: number;
}

interface LLMUsage {
  totalRequests: number;
  totalTokens: number;
  totalCostThb: number;
  byTaskType: Record<string, { requests: number; tokens: number; cost_usd: number }>;
}

interface OBECAlignmentRow {
  subjectArea: string;
  totalIndicators: number;
  matchedIndicators: number;
  coverage: number; // percentage
}

// ── Component ────────────────────────────────────────────────────────────────
export default function ExecutiveDashboardPage() {
  const userRole = useAuthStore((state) => state.user?.role);
  const canAdmin = userRole === "admin" || userRole === "school_admin";

  const [stats, setStats] = useState<ExecutiveStats | null>(null);
  const [llmUsage, setLlmUsage] = useState<LLMUsage | null>(null);
  const [obecAlignment, setObecAlignment] = useState<OBECAlignmentRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [days, setDays] = useState(30);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      // Fetch school-wide stats from academic contexts
      const [ctxRes, classroomRes, llmRes] = await Promise.allSettled([
        kruApi.getAcademicContexts(),
        kruApi.getClassrooms(),
        postgresApi.get("/kru/llm-usage-summary", { params: { days } }),
      ]);

      const newStats: ExecutiveStats = {
        totalTeachers: 0, // Would need a users-list API
        totalClassrooms: 0,
        totalStudents: 0,
        totalCourses: 0,
        totalLessonPlans: 0,
        totalExams: 0,
        avgScore: null,
        redZoneCount: 0,
      };

      if (ctxRes.status === "fulfilled") {
        const items = (ctxRes.value as any)?.data?.items || [];
        newStats.totalCourses = items.length;
        newStats.totalLessonPlans = items.reduce(
          (sum: number, c: any) => sum + (c.lesson_plan_count || c.plans || 0), 0
        );
        newStats.totalExams = items.reduce(
          (sum: number, c: any) => sum + (c.exam_count || c.exams || 0), 0
        );
        newStats.totalStudents = items.reduce(
          (sum: number, c: any) => sum + (c.class_size || c.student_count || 0), 0
        );
      }

      if (classroomRes.status === "fulfilled") {
        const items = (classroomRes.value as any)?.data?.items || [];
        newStats.totalClassrooms = items.length;
        // P16-audit (C2.6): when academic_contexts is empty (production state
        // for the primary student-creation flow), fall back to classrooms for
        // course/student counts so the exec dashboard doesn't show 0/0.
        if (newStats.totalCourses === 0) {
          newStats.totalCourses = items.length;
        }
        if (newStats.totalStudents === 0) {
          newStats.totalStudents = items.reduce(
            (sum: number, c: any) => sum + (c.student_count ?? c.class_size ?? 0), 0
          );
        }
      }

      if (llmRes.status === "fulfilled") {
        const d = (llmRes.value as any)?.data;
        if (d) {
          setLlmUsage({
            totalRequests: d.total_requests || 0,
            totalTokens: d.total_tokens || 0,
            totalCostThb: d.total_cost_thb || 0,
            byTaskType: d.by_task_type || {},
          });
        }
      }

      setStats(newStats);

      // Surface rejected promises — allSettled doesn't throw, so check manually
      const rejected = [ctxRes, classroomRes, llmRes].filter(
        (r) => r.status === "rejected"
      ) as Array<{ status: "rejected"; reason: any }>;
      if (rejected.length === 3) {
        // All failed — show error
        const err = rejected[0]?.reason;
        setError(err?.message || "โหลดข้อมูลไม่สำเร็จ");
        showApiErrorToast(err);
      } else if (rejected.length > 0) {
        // Partial failure — show a warning toast for the first rejection
        const err = rejected[0]?.reason;
        showApiErrorToast(err);
      }
    } catch (err: any) {
      setError(err?.message || "โหลดข้อมูลไม่สำเร็จ");
      showApiErrorToast(err);
    } finally {
      setLoading(false);
    }
  }, [days]);

  useEffect(() => {
    if (canAdmin) loadData();
    else { setLoading(false); setError("ไม่มีสิทธิ์เข้าถึงหน้านี้"); }
  }, [canAdmin, loadData]);

  if (!canAdmin) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background">
        <div className="text-center">
          <AlertTriangle className="w-12 h-12 text-amber-500 mx-auto mb-3" />
          <h1 className="text-xl font-bold text-foreground mb-1">ไม่มีสิทธิ์เข้าถึง</h1>
          <p className="text-sm text-muted-foreground">หน้านี้สำหรับผู้ดูแลระบบหรือผู้บริหารโรงเรียนเท่านั้น</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background text-foreground">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
        {/* Header */}
        <div className="mb-6 flex items-center justify-between flex-wrap gap-3">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <BarChart2 className="w-6 h-6 text-violet-600" aria-hidden />
              <h1 className="text-2xl font-bold text-foreground">ภาพรวมโรงเรียน</h1>
            </div>
            <p className="text-sm text-muted-foreground">
              มุมมองรวมทั้งโรงเรียนสำหรับผู้บริหาร — ติดตาม OBEC compliance, Red Zone, และการใช้งานของครู
            </p>
          </div>
          <div className="flex items-center gap-2">
            <select
              value={days}
              onChange={(e) => setDays(parseInt(e.target.value, 10))}
              className="h-9 px-3 rounded-md border border-input bg-background text-sm"
              aria-label="ช่วงเวลา"
            >
              <option value={7}>7 วัน</option>
              <option value={30}>30 วัน</option>
              <option value={90}>90 วัน</option>
            </select>
            <Button variant="outline" size="sm" onClick={loadData} disabled={loading}>
              <RefreshCw className={`w-4 h-4 mr-1 ${loading ? "animate-spin" : ""}`} />
              รีเฟรช
            </Button>
          </div>
        </div>

        {loading && (
          <div className="flex items-center justify-center py-12">
            <Loader2 className="w-6 h-6 animate-spin text-violet-600" />
            <span className="ml-2 text-sm text-muted-foreground">กำลังโหลด...</span>
          </div>
        )}

        {error && (
          <div className="mb-6 flex items-center gap-2 py-3 px-4 bg-destructive/10 border border-destructive/30 rounded-xl text-destructive text-sm">
            <AlertCircle className="w-4 h-4 shrink-0" /> {error}
          </div>
        )}

        {!loading && stats && (
          <>
            {/* Quick stats */}
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
              <StatCard label="วิชาทั้งหมด" value={stats.totalCourses} icon={BookOpen} color="text-indigo-600" />
              <StatCard label="ห้องเรียน" value={stats.totalClassrooms} icon={GraduationCap} color="text-emerald-600" />
              <StatCard label="นักเรียน" value={stats.totalStudents} icon={Users} color="text-blue-600" />
              <StatCard label="Red Zone" value={stats.redZoneCount} icon={AlertTriangle} color="text-red-600" />
              <StatCard label="แผนการสอน" value={stats.totalLessonPlans} icon={BookOpen} color="text-purple-600" />
              <StatCard label="ชุดข้อสอบ" value={stats.totalExams} icon={TrendingUp} color="text-violet-600" />
              {llmUsage && (
                <>
                  <StatCard
                    label="LLM Requests"
                    value={llmUsage.totalRequests}
                    icon={TrendingUp}
                    color="text-sky-600"
                  />
                  <StatCard
                    label="ค่าใช้จ่าย LLM (฿)"
                    value={llmUsage.totalCostThb.toFixed(2)}
                    icon={TrendingUp}
                    color="text-amber-600"
                  />
                </>
              )}
            </div>

            {/* LLM Usage breakdown */}
            {llmUsage && Object.keys(llmUsage.byTaskType).length > 0 && (
              <div className="mb-8">
                <h2 className="text-lg font-bold text-foreground mb-3">การใช้งาน LLM รายประเภทงาน</h2>
                <div className="bg-card border border-border rounded-xl overflow-hidden">
                  <table className="w-full text-sm" role="table">
                    <thead className="bg-muted/50">
                      <tr>
                        <th scope="col" className="text-left p-3 font-medium text-muted-foreground">ประเภทงาน</th>
                        <th scope="col" className="text-right p-3 font-medium text-muted-foreground">Requests</th>
                        <th scope="col" className="text-right p-3 font-medium text-muted-foreground">Tokens</th>
                        <th scope="col" className="text-right p-3 font-medium text-muted-foreground">Cost (USD)</th>
                      </tr>
                    </thead>
                    <tbody>
                      {Object.entries(llmUsage.byTaskType).map(([task, data]) => (
                        <tr key={task} className="border-t border-border">
                          <td className="p-3 font-medium text-foreground">{task}</td>
                          <td className="p-3 text-right text-foreground">{data.requests.toLocaleString()}</td>
                          <td className="p-3 text-right text-foreground">{data.tokens.toLocaleString()}</td>
                          <td className="p-3 text-right text-foreground">${data.cost_usd.toFixed(2)}</td>
                        </tr>
                      ))}
                    </tbody>
                </table>
                </div>
              </div>
            )}

            {/* OBEC alignment matrix (R8) */}
            <div className="mb-8">
              <h2 className="text-lg font-bold text-foreground mb-3">OBEC Alignment รายกลุ่มสาระ</h2>
              <OBECAlignmentMatrix />
            </div>
          </>
        )}
      </div>
    </div>
  );
}

// ── Stat Card ────────────────────────────────────────────────────────────────
function StatCard({
  label,
  value,
  icon: Icon,
  color,
}: {
  label: string;
  value: number | string;
  icon: React.ComponentType<{ className?: string }>;
  color: string;
}) {
  return (
    <div className="bg-card rounded-xl border border-border p-4 shadow-sm">
      <div className="flex items-center gap-2 mb-2">
        <Icon className={`w-4 h-4 ${color}`} aria-hidden />
        <span className="text-xs font-medium text-muted-foreground">{label}</span>
      </div>
      <p className="text-2xl font-bold text-foreground">{value}</p>
    </div>
  );
}
