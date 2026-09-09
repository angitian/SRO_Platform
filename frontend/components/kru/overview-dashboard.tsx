"use client";

import { useState, useEffect } from "react";
import { cn } from "@/lib/utils";
import { Users, School, FileText, HelpCircle, BarChart3, Loader2, ArrowRight } from "lucide-react";
import { kruApi } from "@/lib/kru-api";
import { SrcBadge } from "./shared";
import { TabSROHub } from "./tabs/tab-sro-hub";
import type { FilterContext } from "./analytics-dashboard";

interface OverviewDashboardProps {
  courseId?: string;
  filter?: FilterContext | null;
  onNavigate: (view: string) => void;
}

export function OverviewDashboard({ courseId = "", filter, onNavigate }: OverviewDashboardProps) {
  const [stats, setStats] = useState<{ students: number; classrooms: number; lessonPlans: number; assessments: number; reports: number } | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    async function loadStats() {
      try {
        const [clsRes, studentRes, lpRes, examRes] = await Promise.allSettled([
          kruApi.getClassrooms(),
          kruApi.getStudentPerformances(undefined, { academicContextId: courseId || undefined }),
          kruApi.getLessonPlans(courseId || undefined),
          kruApi.getExamBatches(courseId || undefined),
        ]);
        if (cancelled) return;
        const clsItems = clsRes.status === "fulfilled" ? ((clsRes.value as any)?.data?.items || []) : [];
        const classrooms = clsItems.length;
        const studentsFromClassrooms = clsItems.reduce((sum: number, c: any) => sum + (c.student_count ?? c.class_size ?? 0), 0);
        const studentItems = studentRes.status === "fulfilled" ? ((studentRes.value as any)?.data?.items || []) : [];
        const uniqueStudents = new Set(studentItems.map((p: any) => p.student_id)).size;
        const lessonPlans = lpRes.status === "fulfilled" ? ((lpRes.value as any)?.data?.total ?? (lpRes.value as any)?.data?.items?.length ?? 0) : 0;
        const assessments = examRes.status === "fulfilled" ? ((examRes.value as any)?.data?.items || []).length : 0;
        setStats({ students: studentsFromClassrooms || uniqueStudents, classrooms, lessonPlans, assessments, reports: 0 });
      } catch {
        if (!cancelled) setStats(null);
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    loadStats();
    return () => { cancelled = true; };
  }, [courseId]);

  const navCards = [
    { view: "data-browser", label: "เรียกดูข้อมูล", icon: "📋", desc: "ห้องเรียน · นักเรียน · แผนการสอน · ข้อสอบ", color: "bg-blue-50 dark:bg-blue-950/30 border-blue-200 dark:border-blue-800 hover:bg-blue-100 dark:hover:bg-blue-900/40" },
    { view: "single-factor", label: "วิเคราะห์ปัจจัยเดี่ยว", icon: "📊", desc: "แผนการสอน · ข้อสอบ · คะแนนสอบ", color: "bg-emerald-50 dark:bg-emerald-950/30 border-emerald-200 dark:border-emerald-800 hover:bg-emerald-100 dark:hover:bg-emerald-900/40" },
    { view: "multi-factor", label: "วิเคราะห์หลายปัจจัย", icon: "🔬", desc: "ภาพรวมห้อง · พัฒนาการ · Bloom · ซ่อมเสริม", color: "bg-amber-50 dark:bg-amber-950/30 border-amber-200 dark:border-amber-800 hover:bg-amber-100 dark:hover:bg-amber-900/40" },
    { view: "ai-analysis", label: "AI วิเคราะห์เชิงลึก", icon: "🤖", desc: "ภาพรวม · รายบุคคล · เปรียบเทียบ", color: "bg-purple-50 dark:bg-purple-950/30 border-purple-200 dark:border-purple-800 hover:bg-purple-100 dark:hover:bg-purple-900/40" },
  ];

  const statCards = [
    { label: "นักเรียน", value: stats?.students, icon: Users, color: "text-indigo-600 dark:text-indigo-400 bg-indigo-50 dark:bg-indigo-950/40" },
    { label: "ห้องเรียน", value: stats?.classrooms, icon: School, color: "text-blue-600 dark:text-blue-400 bg-blue-50 dark:bg-blue-950/40" },
    { label: "แผนการสอน", value: stats?.lessonPlans, icon: FileText, color: "text-emerald-600 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-950/40" },
    { label: "ชุดข้อสอบ", value: stats?.assessments, icon: HelpCircle, color: "text-amber-600 dark:text-amber-400 bg-amber-50 dark:bg-amber-950/40" },
  ];

  return (
    <div className="space-y-5">
      {/* Quick Stats */}
      <div className="bg-card border border-border rounded-2xl p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4">
          <p className="text-sm font-bold text-foreground">📊 ภาพรวมระบบ</p>
          <SrcBadge type="db" />
        </div>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {statCards.map((s) => (
            <div key={s.label} className="bg-muted/30 rounded-xl p-4">
              <div className="flex items-center gap-2 mb-2">
                <div className={cn("w-8 h-8 rounded-lg flex items-center justify-center", s.color)}>
                  <s.icon className="w-4 h-4" />
                </div>
                <span className="text-xs text-muted-foreground">{s.label}</span>
              </div>
              <p className="text-2xl font-bold text-foreground">
                {loading ? <Loader2 className="w-5 h-5 animate-spin inline" /> : (s.value ?? 0)}
              </p>
            </div>
          ))}
        </div>
      </div>

      {/* Navigation Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {navCards.map((card) => (
          <button
            key={card.view}
            onClick={() => onNavigate(card.view)}
            className={cn("border rounded-2xl p-5 text-left transition-all", card.color)}
          >
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <span className="text-2xl">{card.icon}</span>
                <div>
                  <p className="text-sm font-bold text-foreground">{card.label}</p>
                  <p className="text-xs text-muted-foreground mt-0.5">{card.desc}</p>
                </div>
              </div>
              <ArrowRight className="w-5 h-5 text-muted-foreground" />
            </div>
          </button>
        ))}
      </div>

      {/* SRO Knowledge Graph */}
      <TabSROHub courseId={courseId} filter={filter} />
    </div>
  );
}
