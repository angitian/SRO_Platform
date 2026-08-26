"use client";

import React from "react";
import { X } from "lucide-react";

export interface PlanSelectorModalProps {
  showPlanSelectorModal: boolean;
  planSortMode: "date" | "name";
  setPlanSortMode: (v: "date" | "name") => void;
  modalSelectedPlan: string | null;
  setModalSelectedPlan: (v: string | null) => void;
  lessonPlansRaw: any[];
  setShowPlanSelectorModal: (v: boolean) => void;
  setLinkedPlanId: (v: string | null) => void;
  applyPlanAutoFill: (planId: string) => void;
}

export function PlanSelectorModal(props: PlanSelectorModalProps) {
  const {
    showPlanSelectorModal,
    planSortMode,
    setPlanSortMode,
    modalSelectedPlan,
    setModalSelectedPlan,
    lessonPlansRaw,
    setShowPlanSelectorModal,
    setLinkedPlanId,
    applyPlanAutoFill,
  } = props;

  if (!showPlanSelectorModal) return null;

  return (
    <div
      className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4"
      onClick={() => setShowPlanSelectorModal(false)}
      role="dialog"
      aria-modal="true"
      aria-labelledby="plan-selector-title"
    >
      <div className="bg-card rounded-2xl shadow-2xl w-full max-w-2xl mx-4 max-h-[80vh] overflow-y-auto" onClick={e => e.stopPropagation()}>
        <div className="p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 id="plan-selector-title" className="text-base font-bold text-foreground">📌 เลือกแผนการสอนหลัก</h2>
            <button onClick={() => setShowPlanSelectorModal(false)} className="text-muted-foreground hover:text-foreground" aria-label="ปิดหน้าต่าง"><X className="w-5 h-5" /></button>
          </div>

          {/* Sort buttons */}
          <div className="flex items-center gap-2 mb-4">
            <button
              onClick={() => setPlanSortMode("date")}
              className={`px-3 py-1.5 text-xs font-medium rounded-lg transition-all ${
                planSortMode === "date" ? "bg-blue-100 dark:bg-blue-950 text-blue-700 dark:text-blue-300 border border-blue-200 dark:border-blue-800" : "bg-muted text-muted-foreground hover:bg-accent"
              }`}
            >
              📅 เรียงตามเวลาอัปโหลดล่าสุด
            </button>
            <button
              onClick={() => setPlanSortMode("name")}
              className={`px-3 py-1.5 text-xs font-medium rounded-lg transition-all ${
                planSortMode === "name" ? "bg-blue-100 dark:bg-blue-950 text-blue-700 dark:text-blue-300 border border-blue-200 dark:border-blue-800" : "bg-muted text-muted-foreground hover:bg-accent"
              }`}
            >
              🔤 เรียงตามรายชื่อแผน/สัปดาห์
            </button>
          </div>

          {/* Plan card list */}
          <div className="space-y-2 max-h-[50vh] overflow-y-auto">
            {[...lessonPlansRaw]
              .sort((a: any, b: any) => {
                if (planSortMode === "date") {
                  return new Date(b.created_at || 0).getTime() - new Date(a.created_at || 0).getTime();
                }
                return (a.title || a.unit_title || "").localeCompare(b.title || b.unit_title || "");
              })
              .map((lp: any) => {
                const selected = modalSelectedPlan === lp.id;
                const title = lp.title || lp.unit_title || "ไม่มีชื่อ";
                const objectives = lp.description || lp.learning_objectives_text || "";
                const objLines = objectives.split("\n").filter((s: string) => s.trim()).slice(0, 3);
                return (
                  <div
                    key={lp.id}
                    onClick={() => setModalSelectedPlan(lp.id)}
                    className={`flex items-start gap-3 p-4 rounded-xl border cursor-pointer transition-all ${
                      selected ? "border-blue-400 bg-blue-50 dark:bg-blue-950/40 ring-2 ring-blue-200 dark:ring-blue-800" : "border-border hover:border-blue-300 dark:hover:border-blue-700 hover:bg-muted/30"
                    }`}
                  >
                    <div className={`w-5 h-5 mt-0.5 rounded-full border-2 flex items-center justify-center shrink-0 transition-all ${
                      selected ? "bg-blue-600 border-blue-600" : "border-muted-foreground"
                    }`}>
                      {selected && <div className="w-2 h-2 bg-white rounded-full" />}
                    </div>
                    <div className="min-w-0 flex-1">
                      <p className="text-sm font-medium text-foreground">{title}</p>
                      {objLines.length > 0 && (
                        <div className="mt-1 space-y-0.5">
                          {objLines.map((line: string, i: number) => (
                            <p key={i} className="text-xs text-muted-foreground line-clamp-1">{line.trim()}</p>
                          ))}
                        </div>
                      )}
                      {lp.obec_strand_name && (
                        <p className="text-xs text-blue-500 mt-1">📌 {lp.obec_strand_name}</p>
                      )}
                    </div>
                  </div>
                );
              })}
            {lessonPlansRaw.length === 0 && (
              <div className="text-center py-8 text-muted-foreground text-sm">ยังไม่มีแผนการสอนในระบบ</div>
            )}
          </div>

          {/* Footer */}
          <div className="flex gap-3 mt-5">
            <button
              onClick={() => setShowPlanSelectorModal(false)}
              className="flex-1 bg-muted hover:bg-accent text-muted-foreground font-semibold text-sm py-2.5 rounded-xl transition-all"
            >
              ยกเลิก
            </button>
            <button
              onClick={() => {
                if (modalSelectedPlan) {
                  setLinkedPlanId(modalSelectedPlan);
                  applyPlanAutoFill(modalSelectedPlan);
                }
                setShowPlanSelectorModal(false);
              }}
              disabled={!modalSelectedPlan}
              className="flex-1 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed text-white font-semibold text-sm py-2.5 rounded-xl transition-all hover:scale-105 active:scale-95 shadow-md"
            >
              ตกลง
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
