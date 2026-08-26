"use client";

import React from "react";
import { FileText } from "lucide-react";
import { AccessibleModal } from "@/components/accessibility/accessible-modal";

interface UploadedFile {
  id: string;
  filename: string;
  examName?: string;
  planName?: string;
  scoreName?: string;
  uploadTime: string;
  uploader: string;
  fileSize: string;
  status: "uploaded" | "pending_extract" | "extracted" | "verified" | "completed" | "failed";
  linkedPlanIds?: string[];
  linkedExamIds?: string[];
  className?: string;
  [key: string]: any;
}

interface LessonPlan {
  id: string;
  title: string;
  [key: string]: any;
}

interface Course {
  grade: string;
  [key: string]: any;
}

export interface PopupModalProps {
  popupItem: any;
  popupType: "plan" | "exam" | "score" | null;
  course: Course;
  lessonPlans: LessonPlan[];
  documents: any[];
  closePopup: () => void;
  getStatusBadge: (status: any) => React.ReactNode;
}

export function PopupModal(props: PopupModalProps) {
  const { popupItem, popupType, course, lessonPlans, documents, closePopup, getStatusBadge } = props;

  const title =
    popupType === "plan" ? "รายละเอียดแผนการสอน" :
    popupType === "exam" ? "รายละเอียดข้อสอบ" :
    "รายละเอียดคะแนนสอบ";

  return (
    <AccessibleModal
      open={!!popupItem}
      onOpenChange={(open) => { if (!open) closePopup(); }}
      title={title}
    >
      {popupItem && (
        <div className="space-y-4">
          {/* File info */}
          <div className="bg-muted/30 rounded-xl p-4 space-y-2">
            <div className="flex justify-between text-sm"><span className="text-muted-foreground">ชื่อไฟล์</span><span className="font-medium text-foreground">{popupItem.examName || popupItem.filename}</span></div>
            <div className="flex justify-between text-sm"><span className="text-muted-foreground">อัพโหลดเมื่อ</span><span className="font-medium text-foreground">{popupItem.uploadTime}</span></div>
            <div className="flex justify-between text-sm"><span className="text-muted-foreground">ผู้บันทึก</span><span className="font-medium text-foreground">{popupItem.uploader}</span></div>
            <div className="flex justify-between text-sm"><span className="text-muted-foreground">ขนาดไฟล์</span><span className="font-medium text-foreground">{popupItem.fileSize}</span></div>
            <div className="flex justify-between text-sm items-center"><span className="text-muted-foreground">สถานะ</span>{getStatusBadge(popupItem.status)}</div>
          </div>

          {/* Editable fields */}
          <div className="space-y-3">
            {popupType === "plan" && (
              <>
                <div>
                  <label htmlFor="popup-plan-name" className="block text-xs font-medium text-muted-foreground mb-1">ชื่อแผนการสอน</label>
                  <input id="popup-plan-name" type="text" defaultValue={popupItem.planName} className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-purple-400" />
                </div>
                <div>
                  <label htmlFor="popup-plan-week" className="block text-xs font-medium text-muted-foreground mb-1">สัปดาห์ที่</label>
                  <select id="popup-plan-week" className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-purple-400">
                    {[1,2,3,4,5,6,7,8,9,10].map(w => <option key={w}>สัปดาห์ที่ {w}</option>)}
                  </select>
                </div>
                <div>
                  <label htmlFor="popup-plan-room" className="block text-xs font-medium text-muted-foreground mb-1">ห้องเรียน</label>
                  <select id="popup-plan-room" className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-purple-400">
                    <option>{course.grade}/1</option>
                  </select>
                </div>
              </>
            )}
            {popupType === "exam" && (
              <>
                <div>
                  <label htmlFor="popup-exam-name" className="block text-xs font-medium text-muted-foreground mb-1">ชื่อชุดข้อสอบ</label>
                  <input id="popup-exam-name" type="text" defaultValue={popupItem.examName || popupItem.filename.replace(".pdf","").replace(".docx","")} className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400" />
                </div>
                <div>
                  <label htmlFor="popup-exam-type" className="block text-xs font-medium text-muted-foreground mb-1">ประเภทการสอบ</label>
                  <select id="popup-exam-type" className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400">
                    <option>สอบปลายภาค</option>
                    <option>สอบกลางภาค</option>
                    <option>สอบย่อย</option>
                    <option>แบบฝึกหัด</option>
                    <option>อื่นๆ</option>
                  </select>
                </div>
                <div>
                  <span className="block text-xs font-medium text-muted-foreground mb-1">แผนการสอนที่ผูกไว้</span>
                  <div className="flex flex-wrap gap-1.5">
                    {(popupItem.linkedPlanIds || []).map((pid: string) => {
                      const plan = lessonPlans.find((p: LessonPlan) => p.id === pid);
                      return plan ? <span key={pid} className="px-2 py-0.5 bg-blue-100 dark:bg-blue-950 text-blue-700 dark:text-blue-300 text-xs rounded-full">{plan.title}</span> : null;
                    })}
                  </div>
                </div>
              </>
            )}
            {popupType === "score" && (
              <>
                <div>
                  <label htmlFor="popup-score-name" className="block text-xs font-medium text-muted-foreground mb-1">ชื่อชุดคะแนน</label>
                  <input id="popup-score-name" type="text" defaultValue={popupItem.scoreName} className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-400" />
                </div>
                <div>
                  <label htmlFor="popup-score-room" className="block text-xs font-medium text-muted-foreground mb-1">ห้องเรียน</label>
                  <select id="popup-score-room" className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-400">
                    <option>{popupItem.className}</option>
                    <option>{course.grade}/2</option>
                  </select>
                </div>
                <div>
                  <span className="block text-xs font-medium text-muted-foreground mb-1">ข้อสอบที่ผูกไว้</span>
                  <div className="flex flex-wrap gap-1.5">
                    {(popupItem.linkedExamIds || []).map((eid: string) => {
                      const exam = documents.find((e: any) => e.id === eid);
                      return exam ? <span key={eid} className="px-2 py-0.5 bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300 text-xs rounded-full">{exam.filename}</span> : null;
                    })}
                  </div>
                </div>
              </>
            )}
          </div>

          {/* Action buttons */}
          <div className="flex gap-3">
            <button onClick={closePopup} className="flex-1 bg-muted hover:bg-accent text-muted-foreground font-semibold text-sm py-2.5 rounded-xl transition-all">
              ปิด
            </button>
            <button className={`flex-1 text-white font-semibold text-sm py-2.5 rounded-xl transition-all hover:scale-105 active:scale-95 shadow-md ${
              popupType === "plan" ? "bg-purple-600 hover:bg-purple-700" :
              popupType === "exam" ? "bg-blue-600 hover:bg-blue-700" : "bg-emerald-600 hover:bg-emerald-700"
            }`}>
              ✅ ยืนยันข้อมูล
            </button>
          </div>
        </div>
      )}
    </AccessibleModal>
  );
}
