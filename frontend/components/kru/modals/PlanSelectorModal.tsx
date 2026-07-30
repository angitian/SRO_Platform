"use client";

import React from "react";
import { Modal, ModalContent, ModalHeader, ModalTitle } from "@/components/ui/modal";

interface PlanSelectorModalProps {
  isOpen: boolean;
  onClose: () => void;
  lessonPlans: { id: string; title: string; objectives: string }[];
  onSelectPlan: (id: string) => void;
  planSortMode: "date" | "name";
  setPlanSortMode: (mode: "date" | "name") => void;
  modalSelectedPlan: string | null;
  setModalSelectedPlan: (id: string | null) => void;
}

export const PlanSelectorModal: React.FC<PlanSelectorModalProps> = ({
  isOpen,
  onClose,
  lessonPlans,
  onSelectPlan,
  planSortMode,
  setPlanSortMode,
  modalSelectedPlan,
  setModalSelectedPlan,
}) => {
  const sortedPlans = [...lessonPlans].sort((a, b) => {
    if (planSortMode === "name") return a.title.localeCompare(b.title);
    return 0; // Natural array order
  });

  return (
    <Modal open={isOpen} onOpenChange={onClose}>
      <ModalContent className="max-w-md bg-card rounded-xl shadow-xl overflow-hidden border border-border">
        <ModalHeader className="bg-muted/50 border-b border-border p-4">
          <ModalTitle className="text-sm font-bold text-foreground">📋 เลือกแผนการสอนเพื่อเชื่อมโยง</ModalTitle>
        </ModalHeader>
        <div className="p-4 space-y-4 max-h-[400px] overflow-y-auto">
          <div className="flex gap-2 justify-end mb-2">
            <button
              onClick={() => setPlanSortMode("date")}
              className={`px-2 py-1 text-xxs font-semibold rounded ${
                planSortMode === "date" ? "bg-purple-100 dark:bg-purple-950/60 text-purple-700 dark:text-purple-300" : "bg-muted text-muted-foreground"
              }`}
            >
              เรียงตามวันที่อัปโหลด
            </button>
            <button
              onClick={() => setPlanSortMode("name")}
              className={`px-2 py-1 text-xxs font-semibold rounded ${
                planSortMode === "name" ? "bg-purple-100 dark:bg-purple-950/60 text-purple-700 dark:text-purple-300" : "bg-muted text-muted-foreground"
              }`}
            >
              เรียงตามชื่อแผน
            </button>
          </div>
          {sortedPlans.length === 0 ? (
            <p className="text-center py-6 text-xs text-muted-foreground">ยังไม่มีแผนการสอนในระบบ</p>
          ) : (
            <div className="space-y-2">
              {sortedPlans.map((lp) => (
                <div
                  key={lp.id}
                  onClick={() => setModalSelectedPlan(lp.id)}
                  className={`p-3 border rounded-lg cursor-pointer transition-all ${
                    modalSelectedPlan === lp.id
                      ? "border-purple-500 dark:border-purple-400 bg-purple-50/50 dark:bg-purple-950/30 shadow-sm"
                      : "border-border hover:border-muted-foreground/30"
                  }`}
                >
                  <p className="text-xs font-semibold text-foreground">{lp.title}</p>
                  <p className="text-xxs text-muted-foreground mt-1 line-clamp-1">{lp.objectives}</p>
                </div>
              ))}
            </div>
          )}
        </div>
        <div className="p-4 border-t border-border bg-muted/50 flex gap-2 justify-end">
          <button
            onClick={onClose}
            className="px-3 py-1.5 border border-border rounded-lg text-xs font-semibold text-muted-foreground hover:bg-muted transition-all"
          >
            ยกเลิก
          </button>
          <button
            disabled={!modalSelectedPlan}
            onClick={() => {
              if (modalSelectedPlan) onSelectPlan(modalSelectedPlan);
            }}
            className="px-3 py-1.5 bg-purple-600 hover:bg-purple-700 text-white rounded-lg text-xs font-semibold disabled:opacity-50 transition-all"
          >
            ตกลงเชื่อมโยง
          </button>
        </div>
      </ModalContent>
    </Modal>
  );
};
