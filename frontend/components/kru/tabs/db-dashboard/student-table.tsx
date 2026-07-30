"use client";

import { useRouter } from "next/navigation";
import { Bot, Eye, EyeOff, Users, ListFilter } from "lucide-react";
import { cn } from "@/lib/utils";
import { SrcBadge, RiskBadge } from "../../shared";

interface StudentRow {
  id: string;
  score: number;
  timeTaken: number;
  attempts: number;
  riskLevel: "normal" | "watch" | "risk";
  specialNeeds?: string;
  recordCount?: number;
  assessmentDate?: string;
}

interface StudentTableProps {
  students: StudentRow[];
  loading: boolean;
  hasTriedLoad: boolean;
  viewMode: "grouped" | "raw";
  onViewModeChange: (mode: "grouped" | "raw") => void;
  showStudentNames: boolean;
  onToggleNames: () => void;
  studentNameMap: Record<string, string>;
  courseId: string;
  uniqueStudentCount: number;
  rawCount: number;
}

export function StudentTable({
  students,
  loading,
  hasTriedLoad,
  viewMode,
  onViewModeChange,
  showStudentNames,
  onToggleNames,
  studentNameMap,
  courseId,
  uniqueStudentCount,
  rawCount,
}: StudentTableProps) {
  const router = useRouter();

  return (
    <div className="bg-card border border-border rounded-2xl p-5 shadow-sm">
      <div className="flex items-center justify-between mb-4 flex-wrap gap-3">
        <div>
          <p className="text-sm font-bold text-foreground">📋 รายชื่อนักเรียน + Risk Badge</p>
          <p className="text-xs text-muted-foreground mt-0.5">
            student_performances · {viewMode === "grouped" ? `สรุปรายคน (${uniqueStudentCount} คน)` : `แสดงทุกแบบทดสอบ (${rawCount} รายการ)`}
          </p>
        </div>
        <div className="flex items-center gap-2 flex-wrap">
          <div className="flex bg-muted p-0.5 rounded-xl text-xs font-bold border border-border">
            <button
              onClick={() => onViewModeChange("grouped")}
              className={cn(
                "px-3 py-1.5 rounded-lg transition-all flex items-center gap-1",
                viewMode === "grouped" ? "bg-card text-indigo-700 dark:text-indigo-400 shadow-sm" : "text-muted-foreground hover:text-foreground"
              )}
            >
              <Users className="w-3.5 h-3.5" /> สรุปรายคน ({uniqueStudentCount})
            </button>
            <button
              onClick={() => onViewModeChange("raw")}
              className={cn(
                "px-3 py-1.5 rounded-lg transition-all flex items-center gap-1",
                viewMode === "raw" ? "bg-card text-indigo-700 dark:text-indigo-400 shadow-sm" : "text-muted-foreground hover:text-foreground"
              )}
            >
              <ListFilter className="w-3.5 h-3.5" /> รายประเมิน ({rawCount})
            </button>
          </div>

          <button
            onClick={onToggleNames}
            className={cn(
              "text-xs border rounded-xl px-3 py-1.5 font-bold flex items-center gap-1.5 transition-colors",
              showStudentNames
                ? "bg-indigo-50 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300 border-indigo-200 dark:border-indigo-800 hover:bg-indigo-100 dark:hover:bg-indigo-900/60"
                : "bg-muted text-muted-foreground border-border hover:bg-muted/80"
            )}
            title={showStudentNames ? "คลิกเพื่อซ่อนชื่อนักเรียน (โหมดแสดงผลสาธารณะ / PDPA Screen Share)" : "คลิกเพื่อแสดงชื่อจริงนักเรียน"}
          >
            {showStudentNames ? (
              <>
                <Eye className="w-3.5 h-3.5" /> แสดงชื่อนักเรียน
              </>
            ) : (
              <>
                <EyeOff className="w-3.5 h-3.5" /> ซ่อนชื่อนักเรียน
              </>
            )}
          </button>

          <SrcBadge type="db" />
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="bg-muted/50 border-b border-border">
              <th className="text-left px-3 py-2.5 font-semibold text-muted-foreground text-xs">
                {showStudentNames ? "ชื่อ-นามสกุล / รหัสนักเรียน" : "รหัสนักเรียน"}
              </th>
              <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs">
                {viewMode === "grouped" ? "คะแนนเฉลี่ย" : "คะแนน"}
              </th>
              <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs">
                {viewMode === "grouped" ? "เวลารวม (นาที)" : "เวลา (นาที)"}
              </th>
              <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs">
                {viewMode === "grouped" ? "Attempts รวม" : "Attempts"}
              </th>
              <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs">
                {viewMode === "grouped" ? "จำนวนชุดทดสอบ" : "Special Needs"}
              </th>
              <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs">Risk Level</th>
              <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs">Action</th>
            </tr>
          </thead>
          <tbody>
            {loading && !hasTriedLoad && (
              <tr>
                <td colSpan={7} className="p-3 animate-pulse">
                  <div className="space-y-2">
                    <div className="h-4 bg-muted rounded w-full" />
                    <div className="h-4 bg-muted/70 rounded w-full" />
                    <div className="h-4 bg-muted/70 rounded w-full" />
                  </div>
                </td>
              </tr>
            )}
            {!loading && students.length === 0 && (
              <tr><td colSpan={7} className="text-center py-6 text-muted-foreground text-sm">ไม่มีข้อมูลนักเรียน</td></tr>
            )}
            {students.map((student, idx) => {
              const realName = studentNameMap[student.id];
              const hasRealName = Boolean(realName);
              return (
                <tr key={`${student.id}-${idx}`} className="border-t border-border/50 hover:bg-muted/30 transition-colors">
                  <td className="px-3 py-2.5">
                    {showStudentNames && hasRealName ? (
                      <div className="flex flex-col">
                        <span className="font-bold text-foreground">{realName}</span>
                        <span className="text-xxs text-muted-foreground font-mono">{student.id}</span>
                      </div>
                    ) : (
                      <span className="font-bold text-indigo-700 dark:text-indigo-400 font-mono">{student.id}</span>
                    )}
                  </td>
                  <td className="px-3 py-2.5 text-center font-bold text-foreground">{student.score}%</td>
                  <td className="px-3 py-2.5 text-center text-muted-foreground">{student.timeTaken}</td>
                  <td className="px-3 py-2.5 text-center text-muted-foreground">{student.attempts}</td>
                  <td className="px-3 py-2.5 text-center text-xs text-muted-foreground">
                    {viewMode === "grouped" ? (
                      <span className="bg-muted text-muted-foreground px-2 py-0.5 rounded-full font-bold">
                        {student.recordCount || 1} ชุด
                      </span>
                    ) : student.specialNeeds ? (
                      <span className="bg-purple-50 dark:bg-purple-950/60 text-purple-700 dark:text-purple-300 px-2 py-0.5 rounded-full">♿ {student.specialNeeds}</span>
                    ) : (
                      student.assessmentDate || "-"
                    )}
                  </td>
                  <td className="px-3 py-2.5 text-center"><RiskBadge level={student.riskLevel} /></td>
                  <td className="px-3 py-2.5 text-center">
                    <button
                      onClick={() => router.push(`/plugins/kru/analytics?tab=ai-analysis&sub=student&student=${student.id}&courseId=${courseId}`)}
                      className="text-xs bg-indigo-50 dark:bg-indigo-950/60 hover:bg-indigo-100 dark:hover:bg-indigo-900/60 text-indigo-700 dark:text-indigo-300 px-2 py-1 rounded-lg transition-colors flex items-center gap-1 mx-auto"
                    >
                      <Bot className="w-3 h-3" /> AI Report
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
