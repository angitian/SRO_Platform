"use client";

import React, { useState } from "react";
import { Modal, ModalContent, ModalHeader, ModalTitle } from "@/components/ui/modal";
import { FileText, Loader2, X, AlertTriangle } from "lucide-react";
import { useFontSize } from "@/lib/accessibility/font-size-provider";

interface ExamDetailModalProps {
  isOpen: boolean;
  onClose: () => void;
  examId: string | null;
  examData: any;
  editedMetadata: any;
  setEditedMetadata: React.Dispatch<React.SetStateAction<any>>;
  lessonPlans: { id: string; title: string; status: string }[];
  editedItems: any[];
  setEditedItems: React.Dispatch<React.SetStateAction<any[]>>;
  onSave: () => void;
  saving: boolean;
  onPreview: () => void;
  detailCoverage: any;
}

const BLOOM_LEVELS: Record<string, string> = {
  remember: "Remember (จดจำ)",
  understand: "Understand (ความเข้าใจ)",
  apply: "Apply (การประยุกต์ใช้)",
  analyze: "Analyze (การวิเคราะห์)",
  evaluate: "Evaluate (การประเมิน)",
  create: "Create (การสร้างสรรค์)",
};

export const ExamDetailModal: React.FC<ExamDetailModalProps> = ({
  isOpen,
  onClose,
  examId,
  examData,
  editedMetadata,
  setEditedMetadata,
  lessonPlans,
  editedItems,
  setEditedItems,
  onSave,
  saving,
  onPreview,
  detailCoverage,
}) => {
  const [currentPage, setCurrentPage] = useState(1);
  const [itemsPerPage, setItemsPerPage] = useState(10);

  const { contentScaleValue } = useFontSize();

  if (!isOpen || !examData) return null;

  const updateItem = (idx: number, field: string, val: any) =>
    setEditedItems(prev => prev.map((it, i) => i === idx ? { ...it, [field]: val } : it));

  const totalPages = Math.ceil(editedItems.length / itemsPerPage);
  const pageStart = (currentPage - 1) * itemsPerPage;
  const pagedItems = editedItems.slice(pageStart, pageStart + itemsPerPage);

  return (
    <Modal open={isOpen} onOpenChange={onClose}>
      <ModalContent 
        className="max-w-4xl bg-card rounded-2xl shadow-xl overflow-hidden border border-border text-card-foreground"
        style={{ "--text-scale": contentScaleValue } as React.CSSProperties}
      >
        <ModalHeader className="bg-muted/50 border-b border-border p-4 flex items-center justify-between">
          <ModalTitle className="text-sm font-bold text-foreground flex items-center gap-2">
            <FileText className="w-5 h-5 text-muted-foreground" />
            ตรวจสอบรายละเอียดข้อสอบ: {examData.filename}
          </ModalTitle>
        </ModalHeader>

        <div className="p-6 space-y-5 max-h-[70vh] overflow-y-auto">
          {/* Editable metadata fields */}
          <div className="bg-violet-50 dark:bg-violet-950/40 border border-violet-200 dark:border-violet-800 rounded-xl p-4">
            <h3 className="text-xs font-bold text-violet-700 dark:text-violet-400 mb-3">ข้อมูลชุดข้อสอบ (แก้ไขได้)</h3>
            <div className="grid grid-cols-3 gap-3">
              <div>
                <label className="block text-xs text-muted-foreground mb-1">สาระ</label>
                <input
                  type="text"
                  value={editedMetadata.subject_area || ""}
                  onChange={(e) => setEditedMetadata((prev: any) => ({ ...prev, subject_area: e.target.value }))}
                  className="w-full border border-input bg-transparent rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400"
                />
              </div>
              <div>
                <label className="block text-xs text-muted-foreground mb-1">ระดับชั้น</label>
                <input
                  type="text"
                  value={editedMetadata.grade_label || ""}
                  onChange={(e) => setEditedMetadata((prev: any) => ({ ...prev, grade_label: e.target.value }))}
                  className="w-full border border-input bg-transparent rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400"
                />
              </div>
              <div>
                <label className="block text-xs text-muted-foreground mb-1">จำนวนข้อ</label>
                <input
                  type="number"
                  value={editedMetadata.total_items || ""}
                  onChange={(e) => setEditedMetadata((prev: any) => ({ ...prev, total_items: parseFloat(e.target.value) || 0 }))}
                  className="w-full border border-input bg-transparent rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400"
                />
              </div>
              <div className="col-span-3">
                <label className="block text-xs text-muted-foreground mb-1">ชื่อข้อสอบ</label>
                <input
                  type="text"
                  value={editedMetadata.exam_title || ""}
                  onChange={(e) => setEditedMetadata((prev: any) => ({ ...prev, exam_title: e.target.value }))}
                  className="w-full border border-input bg-transparent rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400"
                />
              </div>
              <div>
                <label className="block text-xs text-muted-foreground mb-1">ปีการศึกษา</label>
                <input
                  type="text"
                  value={editedMetadata.academic_year || ""}
                  onChange={(e) => setEditedMetadata((prev: any) => ({ ...prev, academic_year: e.target.value }))}
                  className="w-full border border-input bg-transparent rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400"
                />
              </div>
              <div>
                <label className="block text-xs text-muted-foreground mb-1">ภาคเรียน</label>
                <input
                  type="text"
                  value={editedMetadata.semester || ""}
                  onChange={(e) => setEditedMetadata((prev: any) => ({ ...prev, semester: e.target.value }))}
                  className="w-full border border-input bg-transparent rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400"
                />
              </div>
              <div className="col-span-3">
                <label className="block text-xs text-muted-foreground mb-1">ผูกกับแผนการสอน</label>
                <select
                  value={editedMetadata.linkedPlanId || ""}
                  onChange={(e) => {
                    const planId = e.target.value || null;
                    setEditedMetadata((prev: any) => ({ ...prev, linkedPlanId: planId || undefined }));
                  }}
                  className="w-full border border-input bg-transparent rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400"
                >
                  <option value="">-- เลือกแผนการสอน --</option>
                  {lessonPlans.map((lp) => (
                    <option key={lp.id} value={lp.id}>
                      {lp.title} ({lp.status})
                    </option>
                  ))}
                </select>
              </div>
            </div>
          </div>

          {/* OBEC Coverage Analysis */}
          {detailCoverage && (
            <div className="bg-blue-50 dark:bg-blue-950/40 border border-blue-200 dark:border-blue-800 rounded-xl p-4">
              <h3 className="text-xs font-bold text-blue-700 dark:text-blue-400 mb-3">📊 ความครอบคลุมตัวชี้วัด OBEC</h3>
              <div className="flex gap-4 mb-3 text-xs">
                <span className="text-emerald-600 font-semibold">✅ ครอบคลุม: {detailCoverage.covered}</span>
                <span className="text-amber-600 font-semibold">⚠️ บางส่วน: {detailCoverage.partial}</span>
                <span className="text-red-600 font-semibold">❌ ไม่พบ: {detailCoverage.missing}</span>
                <span className="text-muted-foreground">รวมตัวชี้วัด: {detailCoverage.total}</span>
              </div>
              <div className="space-y-1.5 max-h-48 overflow-y-auto">
                {detailCoverage.indicators.map((ind: any, idx: number) => (
                  <div key={idx} className="flex items-start gap-2 text-xs">
                    <span className={`shrink-0 px-1.5 py-0.5 rounded font-medium ${
                      ind.status === "covered" ? "bg-emerald-100 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-400" :
                      ind.status === "partial" ? "bg-amber-100 dark:bg-amber-950/60 text-amber-700 dark:text-amber-400" :
                      "bg-red-100 dark:bg-red-950/60 text-red-700 dark:text-red-400"
                    }`}>
                      {ind.status === "covered" ? "✅" : ind.status === "partial" ? "⚠️" : "❌"}
                    </span>
                    <div className="flex-1">
                      <span className="font-medium text-foreground">{ind.indicator_number}</span>
                      <span className="text-muted-foreground"> ({ind.standard_code})</span>
                      <span className="text-muted-foreground"> — {ind.indicator_description}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Questions Editor */}
          {editedItems.length > 0 && (
            <div className="space-y-4">
              <h3 className="text-xs font-bold text-muted-foreground uppercase tracking-wider">📝 รายโจทย์ข้อสอบ (แก้ไขได้)</h3>

              <div className="flex items-center justify-between py-2 px-1 bg-muted/50 rounded-lg">
                <div className="flex items-center gap-1.5">
                  <span className="text-xs text-muted-foreground">ข้อต่อหน้า:</span>
                  {[5, 10, 20].map(n => (
                    <button key={n}
                      onClick={() => {
                        setItemsPerPage(n);
                        setCurrentPage(1);
                      }}
                      className={`px-2 py-1 rounded text-xs font-medium transition-all ${itemsPerPage === n ? "bg-blue-600 text-white" : "bg-muted hover:bg-muted/80 text-muted-foreground"}`}
                    >{n}</button>
                  ))}
                  <span className="text-xs text-muted-foreground ml-2">รวม {editedItems.length} ข้อ · หน้า {currentPage}/{totalPages}</span>
                </div>
                {totalPages > 1 && (
                  <div className="flex items-center gap-1">
                    <button disabled={currentPage === 1}
                      onClick={() => setCurrentPage(p => Math.max(1, p - 1))}
                      className="px-2.5 py-1.5 rounded-lg text-xs font-medium bg-muted hover:bg-muted/80 disabled:opacity-40 disabled:cursor-not-allowed transition-all"
                    >◀</button>
                    <button disabled={currentPage === totalPages}
                      onClick={() => setCurrentPage(p => Math.min(totalPages, p + 1))}
                      className="px-2.5 py-1.5 rounded-lg text-xs font-medium bg-muted hover:bg-muted/80 disabled:opacity-40 disabled:cursor-not-allowed transition-all"
                    >▶</button>
                  </div>
                )}
              </div>

              {pagedItems.map((item: any, pageIdx: number) => {
                const idx = pageStart + pageIdx;
                return (
                  <div key={idx} className="bg-muted/50 border border-border rounded-xl p-4 space-y-3">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-bold text-foreground">ข้อ {idx + 1}</span>
                      <select
                        value={item.question_type || "multiple_choice"}
                        onChange={e => updateItem(idx, "question_type", e.target.value)}
                        className="text-xs rounded border border-input bg-transparent px-2 py-1"
                      >
                        <option value="multiple_choice">ปรนัย (ช้อยส์)</option>
                        <option value="true_false">ถูก/ผิด</option>
                        <option value="short_answer">เติมคำตอบสั้น</option>
                        <option value="essay">อัตนัย</option>
                      </select>
                    </div>

                    <div className="grid grid-cols-12 gap-4">
                      <div className="col-span-8 space-y-2">
                        <textarea
                          value={item.question_body || ""}
                          onChange={e => updateItem(idx, "question_body", e.target.value)}
                          className="w-full border border-input bg-transparent rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400"
                          rows={3}
                          placeholder="โจทย์คำถาม..."
                        />
                      </div>
                      <div className="col-span-4 space-y-2">
                        <div>
                          <label className="block text-xxs text-muted-foreground mb-1">Bloom Level</label>
                          <select
                            value={item.bloom_level || "understand"}
                            onChange={e => updateItem(idx, "bloom_level", e.target.value)}
                            className="w-full border border-input bg-transparent rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-blue-400"
                          >
                            {Object.entries(BLOOM_LEVELS).map(([k, v]) => (
                              <option key={k} value={k}>{v}</option>
                            ))}
                          </select>
                        </div>
                        <div>
                          <label className="block text-xxs text-muted-foreground mb-1">ความยาก</label>
                          <select
                            value={item.difficulty_level || "medium"}
                            onChange={e => updateItem(idx, "difficulty_level", e.target.value)}
                            className="w-full border border-input bg-transparent rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-blue-400"
                          >
                            <option value="easy">Easy (ง่าย)</option>
                            <option value="medium">Medium (ปานกลาง)</option>
                            <option value="hard">Hard (ยาก)</option>
                          </select>
                        </div>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        <div className="p-4 border-t border-border bg-muted/50 flex gap-2 justify-between items-center">
          <button
            onClick={onPreview}
            className="px-4 py-2 border border-border rounded-xl text-xs font-semibold text-muted-foreground hover:bg-muted transition-all"
          >
            👁️ พรีวิวตัวข้อสอบ
          </button>
          <div className="flex gap-2">
            <button
              onClick={onClose}
              className="px-4 py-2 bg-muted hover:bg-muted/80 text-foreground font-semibold text-xs rounded-xl transition-all"
            >
              ยกเลิก
            </button>
            <button
              onClick={onSave}
              disabled={saving}
              className="px-4 py-2 bg-purple-600 hover:bg-purple-700 text-white rounded-xl text-xs font-semibold shadow-md transition-all disabled:opacity-50"
            >
              {saving ? "⏳ กำลังบันทึก..." : "💾 บันทึกการแก้ไข"}
            </button>
          </div>
        </div>
      </ModalContent>
    </Modal>
  );
};
