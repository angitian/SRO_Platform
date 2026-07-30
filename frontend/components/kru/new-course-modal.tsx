"use client";

import { useState } from "react";
import { X, AlertTriangle, Loader2, CheckCircle2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { kruApi } from "@/lib/kru-api";
import {
  SUBJECT_TH,
  GRADE_MAP,
  THIS_YEAR_BE,
  YEAR_OPTIONS,
} from "@/lib/constants/kru-education";

interface NewCourseModalProps {
  open: boolean;
  onClose: () => void;
  onCreated: () => void;
}

const GRADE_OPTIONS = [
  { label: "อนุบาล", options: [
    { value: "อ.1", label: "อนุบาล 1" },
    { value: "อ.2", label: "อนุบาล 2" },
    { value: "อ.3", label: "อนุบาล 3" },
  ]},
  { label: "ประถมศึกษา", options: [
    { value: "ป.1", label: "ป.1" },
    { value: "ป.2", label: "ป.2" },
    { value: "ป.3", label: "ป.3" },
    { value: "ป.4", label: "ป.4" },
    { value: "ป.5", label: "ป.5" },
    { value: "ป.6", label: "ป.6" },
  ]},
  { label: "มัธยมศึกษาตอนต้น", options: [
    { value: "ม.1", label: "ม.1" },
    { value: "ม.2", label: "ม.2" },
    { value: "ม.3", label: "ม.3" },
  ]},
  { label: "มัธยมศึกษาตอนปลาย", options: [
    { value: "ม.4", label: "ม.4" },
    { value: "ม.5", label: "ม.5" },
    { value: "ม.6", label: "ม.6" },
  ]},
];

const SEMESTER_OPTIONS = [
  { value: "1", label: "ภาคเรียนที่ 1" },
  { value: "2", label: "ภาคเรียนที่ 2" },
  { value: "3", label: "ภาคฤดูร้อน" },
];

const DEFAULT_COURSE = {
  name: "",
  subject: "mathematics",
  grade: "ม.1",
  year: THIS_YEAR_BE,
  semester: "1",
  studentCount: 35,
};

const inputClass = "w-full border border-input bg-transparent rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-ring";
const labelClass = "text-xs font-medium text-muted-foreground mb-1 block";

export function NewCourseModal({ open, onClose, onCreated }: NewCourseModalProps) {
  const [creating, setCreating] = useState(false);
  const [createError, setCreateError] = useState<string | null>(null);
  const [newCourse, setNewCourse] = useState(DEFAULT_COURSE);

  if (!open) return null;

  const handleCreate = async () => {
    setCreateError(null);
    if (!newCourse.name.trim()) {
      setCreateError("กรุณาระบุชื่อวิชาเรียน");
      return;
    }
    setCreating(true);
    try {
      const gradeInfo = GRADE_MAP[newCourse.grade] ?? { academic_level: "lower_secondary", grade_level: 7 };
      await kruApi.createAcademicContext({
        name: newCourse.name,
        academic_level: gradeInfo.academic_level,
        subject_area: newCourse.subject,
        grade_level: gradeInfo.grade_level,
        semester: newCourse.semester,
        academic_year: newCourse.year,
        class_size: newCourse.studentCount,
      });
      setNewCourse(DEFAULT_COURSE);
      onCreated();
      onClose();
    } catch (err: any) {
      setCreateError(err?.message || "สร้างวิชาเรียนไม่สำเร็จ");
    } finally {
      setCreating(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4">
      <Card className="w-full max-w-lg">
        <div className="p-6">
          <div className="flex items-center justify-between mb-6">
            <h2 className="text-lg font-bold text-foreground">เปิดวิชาเรียนใหม่</h2>
            <button
              onClick={onClose}
              className="text-muted-foreground hover:text-foreground"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          <div className="space-y-4">
            <div>
              <label className={labelClass}>ชื่อวิชาเรียน</label>
              <input
                type="text"
                value={newCourse.name}
                onChange={(e) => setNewCourse({ ...newCourse, name: e.target.value })}
                placeholder="เช่น คณิตศาสตร์ ม.1"
                className={inputClass}
              />
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className={labelClass}>กลุ่มสาระ</label>
                <select
                  value={newCourse.subject}
                  onChange={(e) => setNewCourse({ ...newCourse, subject: e.target.value })}
                  className={inputClass}
                >
                  {Object.entries(SUBJECT_TH).map(([key, value]) => (
                    <option key={key} value={key}>{value}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className={labelClass}>ชั้น</label>
                <select
                  value={newCourse.grade}
                  onChange={(e) => setNewCourse({ ...newCourse, grade: e.target.value })}
                  className={inputClass}
                >
                  {GRADE_OPTIONS.map((group) => (
                    <optgroup key={group.label} label={group.label}>
                      {group.options.map((opt) => (
                        <option key={opt.value} value={opt.value}>{opt.label}</option>
                      ))}
                    </optgroup>
                  ))}
                </select>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className={labelClass}>ปีการศึกษา</label>
                <select
                  value={newCourse.year}
                  onChange={(e) => setNewCourse({ ...newCourse, year: e.target.value })}
                  className={inputClass}
                >
                  {YEAR_OPTIONS.map((y) => (
                    <option key={y} value={y}>{y}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className={labelClass}>ภาคเรียน</label>
                <select
                  value={newCourse.semester}
                  onChange={(e) => setNewCourse({ ...newCourse, semester: e.target.value })}
                  className={inputClass}
                >
                  {SEMESTER_OPTIONS.map((opt) => (
                    <option key={opt.value} value={opt.value}>{opt.label}</option>
                  ))}
                </select>
              </div>
            </div>

            <div>
              <label className={labelClass}>จำนวนนักเรียน</label>
              <input
                type="number"
                value={newCourse.studentCount}
                onChange={(e) => setNewCourse({ ...newCourse, studentCount: parseInt(e.target.value) })}
                className={inputClass}
              />
            </div>

            {createError && (
              <div className="bg-destructive/10 border border-destructive/30 rounded-lg p-3 flex items-start gap-2">
                <AlertTriangle className="w-4 h-4 text-destructive shrink-0 mt-0.5" />
                <p className="text-xs text-destructive">{createError}</p>
              </div>
            )}
          </div>

          <div className="flex gap-3 mt-6">
            <Button
              variant="outline"
              className="flex-1"
              onClick={onClose}
              disabled={creating}
            >
              ยกเลิก
            </Button>
            <Button
              className="flex-1 bg-blue-600 hover:bg-blue-700 disabled:opacity-60"
              onClick={handleCreate}
              disabled={creating}
            >
              {creating ? (
                <><Loader2 className="w-4 h-4 mr-2 animate-spin" /> กำลังสร้าง…</>
              ) : (
                <><CheckCircle2 className="w-4 h-4 mr-2" /> สร้างวิชาเรียน</>
              )}
            </Button>
          </div>
        </div>
      </Card>
    </div>
  );
}
