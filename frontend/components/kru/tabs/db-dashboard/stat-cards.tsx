"use client";

import { Skeleton, SrcBadge } from "../../shared";

interface HardStats {
  mean: number;
  sd: number;
  pass_rate: number;
  red_zone: number;
}

interface StatCardsProps {
  stats: HardStats | null;
  loading: boolean;
  hasTriedLoad: boolean;
  error: string;
  uniqueStudentCount: number;
}

export function StatCards({ stats, loading, hasTriedLoad, error, uniqueStudentCount }: StatCardsProps) {
  return (
    <div className="bg-card border border-border rounded-2xl p-5 shadow-sm">
      <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
        <div>
          <p className="text-sm font-bold text-foreground">📊 สถิติภาพรวมประจำห้องเรียน</p>
          <p className="text-xs text-muted-foreground mt-0.5">student_performances + academic_contexts</p>
        </div>
        <SrcBadge type="db" />
      </div>

      {loading && !hasTriedLoad && (
        <div className="grid grid-cols-2 md:grid-cols-5 gap-4 animate-pulse mb-4">
          {Array.from({ length: 5 }).map((_, i) => (
            <div key={i} className="bg-muted/50 border border-border/50 rounded-xl p-4 space-y-2">
              <Skeleton className="h-3 w-1/2 mx-auto" />
              <Skeleton className="h-6 w-2/3 mx-auto" />
            </div>
          ))}
        </div>
      )}
      {error && (
        <div className="bg-destructive/10 border border-destructive/30 text-destructive rounded-xl p-3 text-sm mb-4">
          {error}
        </div>
      )}

      {!loading && stats && (
        <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
          <div className="bg-muted/50 rounded-xl p-4 text-center">
            <p className="text-xs text-muted-foreground mb-1">ค่าเฉลี่ย</p>
            <p className="text-2xl font-bold text-indigo-700 dark:text-indigo-400">{stats.mean}%</p>
          </div>
          <div className="bg-muted/50 rounded-xl p-4 text-center">
            <p className="text-xs text-muted-foreground mb-1">SD</p>
            <p className="text-2xl font-bold text-foreground">{stats.sd}</p>
          </div>
          <div className="bg-muted/50 rounded-xl p-4 text-center">
            <p className="text-xs text-muted-foreground mb-1">ผ่านเกณฑ์%</p>
            <p className="text-2xl font-bold text-green-600 dark:text-green-400">{stats.pass_rate}%</p>
          </div>
          <div className="bg-red-50 dark:bg-red-950/40 rounded-xl p-4 text-center">
            <p className="text-xs text-muted-foreground mb-1">Red Zone</p>
            <p className="text-2xl font-bold text-red-600 dark:text-red-400">{stats.red_zone} คน</p>
          </div>
          <div className="bg-muted/50 rounded-xl p-4 text-center">
            <p className="text-xs text-muted-foreground mb-1">จำนวนนักเรียนจริง</p>
            <p className="text-2xl font-bold text-foreground">{uniqueStudentCount || "-"} คน</p>
          </div>
        </div>
      )}
      {!loading && !stats && (
        <div className="flex items-center justify-center py-6 text-muted-foreground text-sm">ไม่มีข้อมูลสถิติ</div>
      )}
    </div>
  );
}
