"use client";

import React from "react";
import { FileText, CheckCircle, Clock, AlertCircle } from "lucide-react";

interface LessonPlan {
  id: string;
  title: string;
  objectives: string;
  status: "pending" | "processing" | "completed" | "extracted" | "verified";
}

interface LessonPlanStatusBoardProps {
  lessonPlans: LessonPlan[];
  onOpenPlan: (id: string) => void;
}

export const LessonPlanStatusBoard: React.FC<LessonPlanStatusBoardProps> = ({
  lessonPlans,
  onOpenPlan,
}) => {
  const getStatusBadge = (status: LessonPlan["status"]) => {
    switch (status) {
      case "verified":
        return (
          <span className="flex items-center gap-1 text-xs px-2.5 py-1 rounded-full bg-emerald-50 dark:bg-emerald-950/50 text-emerald-700 dark:text-emerald-300 font-semibold border border-emerald-200 dark:border-emerald-800">
            <CheckCircle className="w-3.5 h-3.5" /> ตรวจสอบแล้ว
          </span>
        );
      case "completed":
        return (
          <span className="flex items-center gap-1 text-xs px-2.5 py-1 rounded-full bg-blue-50 dark:bg-blue-950/50 text-blue-700 dark:text-blue-300 font-semibold border border-blue-200 dark:border-blue-800">
            <CheckCircle className="w-3.5 h-3.5" /> สกัดสำเร็จ
          </span>
        );
      case "processing":
        return (
          <span className="flex items-center gap-1 text-xs px-2.5 py-1 rounded-full bg-purple-50 dark:bg-purple-950/50 text-purple-700 dark:text-purple-300 font-semibold border border-purple-200 dark:border-purple-800 animate-pulse">
            <Clock className="w-3.5 h-3.5" /> กำลังสกัด...
          </span>
        );
      default:
        return (
          <span className="flex items-center gap-1 text-xs px-2.5 py-1 rounded-full bg-amber-50 dark:bg-amber-950/50 text-amber-700 dark:text-amber-300 font-semibold border border-amber-200 dark:border-amber-800">
            <AlertCircle className="w-3.5 h-3.5" /> รอดำเนินการ
          </span>
        );
    }
  };

  if (lessonPlans.length === 0) {
    return (
      <div className="text-center py-12 text-muted-foreground text-sm">
        📂 ยังไม่มีข้อมูลแผนการสอนที่สกัด
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
      {lessonPlans.map((plan) => (
        <div
          key={plan.id}
          className="bg-card rounded-xl border border-border p-4 shadow-sm hover:shadow-md transition-all flex flex-col justify-between text-card-foreground"
        >
          <div className="flex items-start gap-3">
            <div className="p-2 bg-purple-50 dark:bg-purple-950/40 rounded-lg text-purple-500 shrink-0">
              <FileText className="w-5 h-5" />
            </div>
            <div className="min-w-0">
              <h4 className="font-semibold text-foreground text-sm truncate">{plan.title}</h4>
              <p className="text-xs text-muted-foreground mt-0.5 line-clamp-2">
                วัตถุประสงค์: {plan.objectives || "ไม่ได้ระบุ"}
              </p>
            </div>
          </div>

          <div className="flex items-center justify-between mt-4 pt-3 border-t border-border">
            {getStatusBadge(plan.status)}
            <button
              onClick={() => onOpenPlan(plan.id)}
              className="text-xs text-purple-600 dark:text-purple-400 hover:underline font-semibold transition-colors"
            >
              ดูรายละเอียด →
            </button>
          </div>
        </div>
      ))}
    </div>
  );
};
