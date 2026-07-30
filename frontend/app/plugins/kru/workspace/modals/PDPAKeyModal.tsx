"use client";

import React from "react";
import { Lock, X, AlertTriangle } from "lucide-react";
import { Card } from "@/components/ui/card";

export interface PDPAKeyModalProps {
  showKeyModal: boolean;
  setShowKeyModal: (v: boolean) => void;
  keyInput: string;
  setKeyInput: (v: string) => void;
  handleUnlock: () => void;
}

export function PDPAKeyModal(props: PDPAKeyModalProps) {
  const { showKeyModal, setShowKeyModal, keyInput, setKeyInput, handleUnlock } = props;

  if (!showKeyModal) return null;

  return (
    <div className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4">
      <Card className="w-full max-w-sm p-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="font-bold text-foreground flex items-center gap-2">
            <Lock className="w-5 h-5 text-red-500" />ปลดล็อกชื่อนักเรียน
          </h3>
          <button onClick={() => setShowKeyModal(false)} className="text-muted-foreground hover:text-foreground"><X className="w-5 h-5" /></button>
        </div>
        <input type="password" value={keyInput} onChange={(e) => setKeyInput(e.target.value)} placeholder="กรอกรหัสลับ..."
          className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400 mb-4"
          onKeyDown={(e) => e.key === "Enter" && handleUnlock()} />
        <button onClick={handleUnlock} disabled={!keyInput.trim()}
          className="w-full bg-blue-600 hover:bg-blue-700 disabled:bg-muted text-white font-semibold text-sm py-2.5 rounded-xl transition-all">
          🔓 ปลดล็อก
        </button>
        <div className="mt-3 flex items-center gap-1.5 text-xs text-amber-600 dark:text-amber-400 bg-amber-50 dark:bg-amber-950/40 rounded-lg p-2">
          <AlertTriangle className="w-3.5 h-3.5 shrink-0" />
          <span>ระบบนี้เป็นไปตามมาตรฐาน PDPA · ข้อมูลถูกเข้ารหัสใน localStorage</span>
        </div>
      </Card>
    </div>
  );
}
