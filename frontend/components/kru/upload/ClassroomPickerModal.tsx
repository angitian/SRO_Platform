"use client";

import React, { useMemo, useState } from "react";
import { Loader2, FileSpreadsheet, Download } from "lucide-react";
import { Modal, ModalContent, ModalHeader, ModalTitle } from "@/components/ui/modal";

export interface ClassroomInfo {
  id: string;
  name: string;
  grade_level?: number | null;
  semester?: string | null;
  academic_year?: string | null;
  class_size?: number | null;
  /** Actual student count from the DB (P16-audit). Falls back to
   *  class_size when the backend doesn't return it. */
  student_count?: number | null;
}

interface ClassroomPickerModalProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  classrooms: ClassroomInfo[];
  /** Optional course grade (e.g. "ป.2") used to pre-filter the list. */
  courseGrade?: string;
  /** Exam document name shown in the modal title for context. */
  examName?: string;
  /** Called when the teacher confirms a classroom. */
  onConfirm: (classroomId: string) => Promise<void> | void;
  /** Whether the download is in progress (shows a spinner on the button). */
  downloading?: boolean;
  /** Optional error message to display inside the modal. */
  error?: string | null;
}

/**
 * Modal that lets the teacher pick a classroom before downloading a
 * per-exam score template. The template endpoint needs a classroom_id to
 * resolve the student roster, so the per-exam "ดาวน์โหลดแบบฟอร์ม" button
 * opens this modal first.
 *
 * Classrooms are filtered by the course's grade when available so the
 * teacher isn't presented with unrelated rooms. The filtered list still
 * shows all rooms when no grade match is found (graceful fallback).
 */
export function ClassroomPickerModal({
  open,
  onOpenChange,
  classrooms,
  courseGrade,
  examName,
  onConfirm,
  downloading,
  error,
}: ClassroomPickerModalProps) {
  const [selectedId, setSelectedId] = useState<string>("");

  // Map course grade label (e.g. "ป.2", "ม.4") to a numeric grade_level
  // so we can pre-filter the classroom list. Classrooms store
  // grade_level as an int (1..12).
  const courseGradeLevel = useMemo(() => {
    if (!courseGrade) return null;
    const m = /^([ปม])\.(\d+)$/.exec(courseGrade.trim());
    if (!m || !m[2]) return null;
    const n = parseInt(m[2], 10);
    return m[1] === "ป" ? n : n + 6;
  }, [courseGrade]);

  const filtered = useMemo(() => {
    if (courseGradeLevel == null) return classrooms;
    const matched = classrooms.filter((c) => c.grade_level === courseGradeLevel);
    return matched.length > 0 ? matched : classrooms;
  }, [classrooms, courseGradeLevel]);

  return (
    <Modal open={open} onOpenChange={onOpenChange}>
      <ModalContent className="max-w-md">
        <ModalHeader>
          <ModalTitle className="text-base font-bold flex items-center gap-2">
            <FileSpreadsheet className="w-5 h-5 text-emerald-600" />
            ดาวน์โหลดแบบฟอร์มคะแนน
          </ModalTitle>
          {examName && (
            <p className="text-xs text-muted-foreground mt-1">
              ชุดข้อสอบ: <span className="font-medium text-foreground">{examName}</span>
            </p>
          )}
          <p className="text-xs text-muted-foreground mt-1">
            เลือกห้องเรียนเพื่อกรอกรายชื่อนักเรียนและจำนวนข้อตามชุดข้อสอบในแบบฟอร์มอัตโนมัติ
          </p>
        </ModalHeader>

        <div className="space-y-3">
          <div>
            <label htmlFor="classroom-picker" className="block text-xs font-medium text-muted-foreground mb-1">
              เลือกห้องเรียน
            </label>
            <select
              id="classroom-picker"
              value={selectedId}
              onChange={(e) => setSelectedId(e.target.value)}
              className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-400"
            >
              <option value="">-- เลือกห้องเรียน --</option>
              {filtered.map((cls) => (
                <option key={cls.id} value={cls.id}>
                  {cls.name} ({cls.student_count ?? cls.class_size ?? 0} คน)
                  {cls.academic_year ? ` · ${cls.academic_year}` : ""}
                </option>
              ))}
            </select>
            {courseGrade && filtered.length < classrooms.length && (
              <p className="text-xxs text-muted-foreground mt-1">
                กรองตามระดับชั้น {courseGrade} — แสดง {filtered.length} จาก {classrooms.length} ห้อง
              </p>
            )}
          </div>

          {error && (
            <p role="alert" className="text-xs text-red-600 dark:text-red-400 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 rounded-lg px-3 py-2">
              ⚠️ {error}
            </p>
          )}

          <div className="flex justify-end gap-2 pt-1">
            <button
              type="button"
              onClick={() => onOpenChange(false)}
              className="px-3 py-2 text-xs font-medium text-muted-foreground hover:text-foreground rounded-lg transition-colors"
            >
              ยกเลิก
            </button>
            <button
              type="button"
              onClick={() => selectedId && onConfirm(selectedId)}
              disabled={!selectedId || downloading}
              className="inline-flex items-center gap-2 px-4 py-2 bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 disabled:cursor-not-allowed text-white text-xs font-semibold rounded-lg transition-all"
            >
              {downloading ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  กำลังสร้างแบบฟอร์ม...
                </>
              ) : (
                <>
                  <Download className="w-4 h-4" />
                  ดาวน์โหลด
                </>
              )}
            </button>
          </div>
        </div>
      </ModalContent>
    </Modal>
  );
}
