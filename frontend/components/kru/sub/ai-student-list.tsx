"use client";

import { cn } from "@/lib/utils";
import { SrcBadge, RiskBadge, Skeleton } from "../shared";

export interface Student {
  id: string;
  label: string;
  score: number;
  riskLevel: "normal" | "watch" | "risk";
  specialNeeds?: string;
}

interface AiStudentListProps {
  students: Student[];
  selectedStudent: string;
  onSelect: (id: string) => void;
  loading: boolean;
}

export function AiStudentList({ students, selectedStudent, onSelect, loading }: AiStudentListProps) {
  return (
    <div className="lg:col-span-4">
      <div className="bg-card border border-border rounded-2xl p-5 shadow-sm sticky top-20">
        <div className="flex items-center justify-between mb-4">
          <p className="text-sm font-bold text-foreground">📋 รายชื่อนักเรียน</p>
          <SrcBadge type="db" />
        </div>
        <div className="space-y-2">
          {loading ? (
            <div className="space-y-2">
              {Array.from({ length: 4 }).map((_, i) => (
                <div key={i} className="border border-border rounded-xl p-3 bg-card space-y-2 animate-pulse">
                  <div className="flex justify-between">
                    <Skeleton className="h-4 w-1/3" />
                    <Skeleton className="h-4 w-12 rounded-full" />
                  </div>
                  <Skeleton className="h-3 w-2/3" />
                </div>
              ))}
            </div>
          ) : (
            <>
              {students.map((student) => (
                <button
                  key={student.id}
                  onClick={() => onSelect(student.id)}
                  className={cn(
                    "w-full text-left p-3 rounded-xl border transition-all",
                    selectedStudent === student.id
                      ? "bg-indigo-50 dark:bg-indigo-950/30 border-indigo-300 dark:border-indigo-700"
                      : "bg-card border-border hover:border-indigo-200 dark:hover:border-indigo-700 hover:bg-muted/30"
                  )}
                >
                  <div className="flex items-center justify-between mb-1">
                    <span className="font-bold text-foreground text-xs truncate max-w-[120px]">{student.id}</span>
                    <RiskBadge level={student.riskLevel} />
                  </div>
                  <div className="flex items-center justify-between text-xs text-muted-foreground">
                    <span className="truncate max-w-[180px]">{student.label}</span>
                    {student.specialNeeds && <span className="bg-purple-50 dark:bg-purple-950/40 text-purple-700 dark:text-purple-400 px-1.5 py-0.5 rounded">♿</span>}
                  </div>
                </button>
              ))}
              {students.length === 0 && (
                <p className="text-xs text-muted-foreground text-center py-4">ยังไม่มีข้อมูลนักเรียน</p>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
