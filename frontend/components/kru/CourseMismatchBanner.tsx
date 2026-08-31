"use client";

import React from "react";
import { AlertTriangle, X } from "lucide-react";

export interface CourseMismatch {
  field: string;
  label: string; // "ระดับชั้น" | "ปีการศึกษา" | "ภาคเรียน" | "สาระวิชา"
  examValue: string; // value extracted from the exam file
  courseValue: string; // value from the course card
}

interface CourseMismatchBannerProps {
  mismatches: CourseMismatch[];
  onDismiss: () => void;
}

/**
 * Amber alert shown when fields extracted from an uploaded exam file
 * disagree with the bound course card's context (subject / grade / year /
 * semester). The system keeps the course value (course-first) and surfaces
 * the discrepancy so the teacher can spot a wrong-file upload.
 *
 * Dismissal is session-only — the parent resets `mismatchDismissed` when a
 * new file is selected or a different exam detail is opened.
 */
export function CourseMismatchBanner({ mismatches, onDismiss }: CourseMismatchBannerProps) {
  if (!mismatches || mismatches.length === 0) return null;

  return (
    <div className="text-xs text-amber-800 dark:text-amber-300 bg-amber-50 dark:bg-amber-950/40 border border-amber-300 dark:border-amber-700 rounded-lg px-3 py-2 mb-3 flex items-start gap-2">
      <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
      <div className="flex-1 min-w-0 space-y-1">
        <div className="font-semibold">
          ข้อมูลจากข้อสอบไม่ตรงกับการ์ดวิชา — ระบบจะใช้ค่าจากการ์ดวิชาในการบันทึก
        </div>
        <ul className="space-y-0.5">
          {mismatches.map((m) => (
            <li key={m.field}>
              • {m.label}: ข้อสอบระบุ <strong>&ldquo;{m.examValue}&rdquo;</strong> แต่การ์ดวิชา <strong>&ldquo;{m.courseValue}&rdquo;</strong>
            </li>
          ))}
        </ul>
      </div>
      <button
        type="button"
        onClick={onDismiss}
        aria-label="เข้าใจแล้ว ปิดแจ้งเตือน"
        title="เข้าใจแล้ว"
        className="shrink-0 rounded-md px-2 py-1 text-amber-700 dark:text-amber-300 hover:bg-amber-100 dark:hover:bg-amber-900/40 transition-colors font-medium"
      >
        เข้าใจแล้ว
      </button>
    </div>
  );
}
