"use client";

import React from "react";
import { FileText, CheckCircle, Clock, AlertTriangle, Eye, Loader2, ArrowLeft } from "lucide-react";

interface UploadedFile {
  id: string;
  filename: string;
  examName?: string;
  totalItems?: number;
  linkedPlanId?: string;
  uploadTime: string;
  uploader: string;
  fileSize: string;
  status: "uploaded" | "pending_extract" | "extracted" | "verified" | "completed" | "failed";
}

interface ExamDocumentBoardProps {
  examDocs: UploadedFile[];
  onOpenExamDetail: (id: string) => void;
  onOpenAnswerKey: (id: string) => void;
  lessonPlans: { id: string; title: string }[];
}

export const ExamDocumentBoard: React.FC<ExamDocumentBoardProps> = ({
  examDocs,
  onOpenExamDetail,
  onOpenAnswerKey,
  lessonPlans,
}) => {
  const getStatusBadge = (status: UploadedFile["status"]) => {
    switch (status) {
      case "completed":
      case "verified":
        return (
          <span className="flex items-center gap-1 text-xxs px-2 py-0.5 rounded-full bg-emerald-50 dark:bg-emerald-950/50 text-emerald-700 dark:text-emerald-300 font-semibold border border-emerald-200 dark:border-emerald-800">
            <CheckCircle className="w-3 h-3" /> เสร็จสมบูรณ์
          </span>
        );
      case "extracted":
        return (
          <span className="flex items-center gap-1 text-xxs px-2 py-0.5 rounded-full bg-blue-50 dark:bg-blue-950/50 text-blue-700 dark:text-blue-300 font-semibold border border-blue-200 dark:border-blue-800">
            <CheckCircle className="w-3 h-3" /> รอตรวจทาน
          </span>
        );
      case "pending_extract":
        return (
          <span className="flex items-center gap-1 text-xxs px-2 py-0.5 rounded-full bg-purple-50 dark:bg-purple-950/50 text-purple-700 dark:text-purple-300 font-semibold border border-purple-200 dark:border-purple-800 animate-pulse">
            <Clock className="w-3 h-3" /> กำลังประมวลผล...
          </span>
        );
      case "failed":
        return (
          <span className="flex items-center gap-1 text-xxs px-2 py-0.5 rounded-full bg-red-50 dark:bg-red-950/50 text-red-700 dark:text-red-300 font-semibold border border-red-200 dark:border-red-800">
            <AlertTriangle className="w-3 h-3" /> ล้มเหลว
          </span>
        );
      default:
        return (
          <span className="flex items-center gap-1 text-xxs px-2 py-0.5 rounded-full bg-muted text-muted-foreground border border-border">
            <Clock className="w-3 h-3" /> รอวิเคราะห์
          </span>
        );
    }
  };

  if (examDocs.length === 0) {
    return (
      <div className="text-center py-12 text-muted-foreground text-sm">
        📂 ยังไม่มีข้อมูลข้อสอบที่อัปโหลด
      </div>
    );
  }

  return (
    <div className="bg-card rounded-xl border border-border shadow-sm overflow-hidden text-card-foreground">
      <div className="overflow-x-auto">
        <table className="w-full text-left border-collapse">
          <thead>
            <tr className="bg-muted/40 border-b border-border">
              <th className="p-3 text-xs font-bold text-muted-foreground uppercase tracking-wider">ชื่อไฟล์</th>
              <th className="p-3 text-xs font-bold text-muted-foreground uppercase tracking-wider">แผนที่เชื่อมโยง</th>
              <th className="p-3 text-xs font-bold text-muted-foreground uppercase tracking-wider">จำนวนข้อ</th>
              <th className="p-3 text-xs font-bold text-muted-foreground uppercase tracking-wider">สถานะ</th>
              <th className="p-3 text-xs font-bold text-muted-foreground uppercase tracking-wider text-right">การจัดการ</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {examDocs.map((doc) => {
              const linkedPlan = lessonPlans.find(lp => lp.id === doc.linkedPlanId);
              return (
                <tr key={doc.id} className="hover:bg-accent/50 transition-colors">
                  <td className="p-3">
                    <div className="flex items-center gap-2">
                      <FileText className="w-4 h-4 text-amber-500 shrink-0" />
                      <div className="min-w-0">
                        <p className="text-sm font-semibold text-foreground truncate">{doc.examName || doc.filename}</p>
                        <p className="text-xxs text-muted-foreground mt-0.5">{doc.fileSize} • อัปโหลดเมื่อ {doc.uploadTime}</p>
                      </div>
                    </div>
                  </td>
                  <td className="p-3">
                    <span className="text-xs text-muted-foreground font-medium">
                      {linkedPlan ? linkedPlan.title : "—"}
                    </span>
                  </td>
                  <td className="p-3">
                    <span className="text-xs font-semibold text-foreground">
                      {doc.totalItems || 0} ข้อ
                    </span>
                  </td>
                  <td className="p-3">
                    {getStatusBadge(doc.status)}
                  </td>
                  <td className="p-3 text-right">
                    <div className="flex items-center justify-end gap-1.5">
                      <button
                        onClick={() => onOpenExamDetail(doc.id)}
                        className="px-2.5 py-1.5 bg-purple-50 dark:bg-purple-950/40 text-purple-700 dark:text-purple-300 hover:bg-purple-100 rounded-lg text-xs font-semibold transition-all"
                      >
                        🔎 ดูข้อสอบ
                      </button>
                      <button
                        onClick={() => onOpenAnswerKey(doc.id)}
                        className="px-2.5 py-1.5 bg-amber-50 dark:bg-amber-950/40 text-amber-700 dark:text-amber-300 hover:bg-amber-100 rounded-lg text-xs font-semibold transition-all"
                      >
                        🔑 บันทึกเฉลย
                      </button>
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
};
