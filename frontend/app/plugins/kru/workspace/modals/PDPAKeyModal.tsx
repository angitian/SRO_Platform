"use client";

import React from "react";
import { Lock, AlertTriangle } from "lucide-react";
import { AccessibleModal } from "@/components/accessibility/accessible-modal";

export interface PDPAKeyModalProps {
  showKeyModal: boolean;
  setShowKeyModal: (v: boolean) => void;
  keyInput: string;
  setKeyInput: (v: string) => void;
  handleUnlock: () => void;
}

export function PDPAKeyModal(props: PDPAKeyModalProps) {
  const { showKeyModal, setShowKeyModal, keyInput, setKeyInput, handleUnlock } = props;

  return (
    <AccessibleModal
      open={showKeyModal}
      onOpenChange={setShowKeyModal}
      title="ปลดล็อกชื่อนักเรียน"
      description="กรอกรหัสลับเพื่อถอดรหัสชื่อนักเรียนที่เข้ารหัสในเบราว์เซอร์ของคุณ"
    >
      <div className="space-y-4">
        <div>
          <label htmlFor="pdpa-key-input" className="sr-only">
            รหัสลับถอดรหัส
          </label>
          <Lock className="w-5 h-5 text-red-500 inline mr-2" aria-hidden />
          <input
            id="pdpa-key-input"
            type="password"
            value={keyInput}
            onChange={(e) => setKeyInput(e.target.value)}
            placeholder="กรอกรหัสลับ..."
            className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400"
            onKeyDown={(e) => e.key === "Enter" && handleUnlock()}
            aria-label="รหัสลับถอดรหัส"
            autoFocus
          />
        </div>
        <button
          onClick={handleUnlock}
          disabled={!keyInput.trim()}
          className="w-full bg-blue-600 hover:bg-blue-700 disabled:bg-muted text-white font-semibold text-sm py-2.5 rounded-xl transition-all"
        >
          🔓 ปลดล็อก
        </button>
        <div className="flex items-center gap-1.5 text-xs text-amber-600 dark:text-amber-400 bg-amber-50 dark:bg-amber-950/40 rounded-lg p-2">
          <AlertTriangle className="w-3.5 h-3.5 shrink-0" aria-hidden />
          <span>ระบบนี้เป็นไปตามมาตรฐาน PDPA · ข้อมูลถูกเข้ารหัสใน localStorage</span>
        </div>
      </div>
    </AccessibleModal>
  );
}
