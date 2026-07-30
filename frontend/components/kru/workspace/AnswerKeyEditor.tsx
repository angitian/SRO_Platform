"use client";

import React, { useRef } from "react";
import { CheckCircle } from "lucide-react";

interface AnswerKeyEditorProps {
  answerKeyExamId: string | null;
  answerKeyMap: Record<number, string>;
  setAnswerKeyMap: React.Dispatch<React.SetStateAction<Record<number, string>>>;
  answerKeyDbItems: any[];
  answerKeyTypeOverrides: Record<number, string>;
  setAnswerKeyTypeOverrides: React.Dispatch<React.SetStateAction<Record<number, string>>>;
  answerKeySaved: boolean;
  setAnswerKeySaved: (saved: boolean) => void;
  setEditedItems: React.Dispatch<React.SetStateAction<any[]>>;
  onSave: () => void;
}

export const AnswerKeyEditor: React.FC<AnswerKeyEditorProps> = ({
  answerKeyExamId,
  answerKeyMap,
  setAnswerKeyMap,
  answerKeyDbItems,
  answerKeyTypeOverrides,
  setAnswerKeyTypeOverrides,
  answerKeySaved,
  setAnswerKeySaved,
  setEditedItems,
  onSave,
}) => {
  const answerKeyRefs = useRef<Array<HTMLElement | null>>([]);

  const setAnswerKey = (idx: number, val: string) => {
    setAnswerKeyMap(prev => ({ ...prev, [idx]: val }));
    setAnswerKeySaved(false);
  };

  const focusNextAnswerKey = (idx: number) => {
    const next = answerKeyRefs.current[idx + 1];
    if (next) {
      next.focus();
    }
  };

  if (!answerKeyExamId) {
    return (
      <div className="text-center py-12 text-muted-foreground text-sm bg-muted/30 rounded-xl border border-border">
        🔑 เลือกชุดข้อสอบด้านบนเพื่อเริ่มบันทึกเฉลย
      </div>
    );
  }

  // prefer DB items, fallback to mock size of 20 if none
  const items = answerKeyDbItems.length > 0 ? answerKeyDbItems : Array.from({ length: 20 }, (_, i) => ({ question_type: "multiple_choice", choices: { A: "", B: "", C: "", D: "" } }));

  const half = Math.ceil(items.length / 2);
  const col1 = items.slice(0, half);
  const col2 = items.slice(half);

  const renderAnswerInput = (item: any, idx: number) => {
    const qType = answerKeyTypeOverrides[idx] || item.question_type || "multiple_choice";
    const val = answerKeyMap[idx] || "";
    if (qType === "multiple_choice") {
      const keys = ["A", "B", "C", "D"];
      return (
        <div className="flex gap-1.5" ref={(el) => { answerKeyRefs.current[idx] = el; }} tabIndex={0}
          onKeyDown={(e) => {
            const upper = e.key.toUpperCase();
            if (keys.includes(upper)) { setAnswerKey(idx, upper); focusNextAnswerKey(idx); }
          }}
        >
          {keys.map((k) => (
            <button
              key={k}
              onClick={() => { setAnswerKey(idx, k); focusNextAnswerKey(idx); }}
              className={`w-9 h-9 rounded-lg text-xs font-bold transition-all ${
                val === k
                  ? "bg-green-500 text-white shadow-md scale-110"
                  : "bg-muted hover:bg-muted/80 text-muted-foreground"
              }`}
            >
              {k}
            </button>
          ))}
        </div>
      );
    }
    if (qType === "true_false") {
      return (
        <div className="flex gap-1.5" ref={(el) => { answerKeyRefs.current[idx] = el; }} tabIndex={0}
          onKeyDown={(e) => {
            if (e.key === "1" || e.key.toLowerCase() === "t") { setAnswerKey(idx, "true"); focusNextAnswerKey(idx); }
            if (e.key === "0" || e.key.toLowerCase() === "f") { setAnswerKey(idx, "false"); focusNextAnswerKey(idx); }
          }}
        >
          <button
            onClick={() => { setAnswerKey(idx, "true"); focusNextAnswerKey(idx); }}
            className={`px-3 h-9 rounded-lg text-xs font-bold transition-all ${
              val === "true" ? "bg-green-500 text-white shadow-md scale-110" : "bg-muted hover:bg-muted/80 text-muted-foreground"
            }`}
          >ถูก</button>
          <button
            onClick={() => { setAnswerKey(idx, "false"); focusNextAnswerKey(idx); }}
            className={`px-3 h-9 rounded-lg text-xs font-bold transition-all ${
              val === "false" ? "bg-red-500 text-white shadow-md scale-110" : "bg-muted hover:bg-muted/80 text-muted-foreground"
            }`}
          >ผิด</button>
        </div>
      );
    }
    if (qType === "short_answer") {
      return (
        <input
          ref={(el) => { answerKeyRefs.current[idx] = el; }}
          type="text"
          value={val}
          onChange={(e) => setAnswerKey(idx, e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter") focusNextAnswerKey(idx); }}
          className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-xs focus:outline-none focus:ring-2 focus:ring-amber-400"
          placeholder="พิมพ์คำตอบ..."
        />
      );
    }
    const maxScore = Math.floor(item.max_score || 3);
    const scoreBtns = Array.from({ length: maxScore + 1 }, (_, i) => i);
    return (
      <div className="flex flex-wrap gap-1" ref={(el) => { answerKeyRefs.current[idx] = el; }} tabIndex={0}
        onKeyDown={(e) => {
          const n = parseInt(e.key, 10);
          if (!isNaN(n) && n >= 0 && n <= maxScore) { setAnswerKey(idx, String(n)); focusNextAnswerKey(idx); }
        }}
      >
        {scoreBtns.map((n) => (
          <button
            key={n}
            onClick={() => { setAnswerKey(idx, String(n)); focusNextAnswerKey(idx); }}
            className={`w-8 h-8 rounded-lg text-xs font-bold transition-all ${
              val === String(n)
                ? "bg-green-500 text-white shadow-md scale-110"
                : "bg-muted hover:bg-muted/80 text-muted-foreground"
            }`}
          >
            {n}
          </button>
        ))}
      </div>
    );
  };

  const renderColumn = (colItems: any[], startIdx: number) => (
    <div className="space-y-2">
      {colItems.map((item, ci) => {
        const idx = startIdx + ci;
        const effectiveType = answerKeyTypeOverrides[idx] || item.question_type || "multiple_choice";
        const typeLabel = { multiple_choice: "ปรนัย", true_false: "ถูก/ผิด", short_answer: "เติมคำ", essay: "อัตนัย" };
        const typeColor = {
          multiple_choice: "bg-blue-50 dark:bg-blue-950/40 text-blue-700 dark:text-blue-400 border-blue-200 dark:border-blue-800",
          true_false: "bg-muted text-muted-foreground border-border",
          short_answer: "bg-purple-50 dark:bg-purple-950/40 text-purple-700 dark:text-purple-400 border-purple-200 dark:border-purple-800",
          essay: "bg-amber-50 dark:bg-amber-950/40 text-amber-700 dark:text-amber-400 border-amber-200 dark:border-amber-800",
        };
        return (
          <div key={idx} className="flex items-center gap-3 bg-card border border-border rounded-lg px-3 py-2 text-card-foreground">
            <span className="text-xs font-bold text-muted-foreground shrink-0 w-6 text-right">{idx + 1}</span>
            <select
              value={effectiveType}
              onChange={(e) => setAnswerKeyTypeOverrides(prev => ({ ...prev, [idx]: e.target.value }))}
              className={`shrink-0 text-xxs rounded px-1 py-0.5 border outline-none focus:ring-1 focus:ring-amber-400 ${typeColor[effectiveType as keyof typeof typeColor] || typeColor.multiple_choice}`}
            >
              <option value="multiple_choice">{typeLabel.multiple_choice}</option>
              <option value="true_false">{typeLabel.true_false}</option>
              <option value="short_answer">{typeLabel.short_answer}</option>
              <option value="essay">{typeLabel.essay}</option>
            </select>
            <div className="flex-1 min-w-0">
              {renderAnswerInput(item, idx)}
            </div>
          </div>
        );
      })}
    </div>
  );

  return (
    <>
      <div className="grid grid-cols-2 gap-4">
        {renderColumn(col1, 0)}
        {renderColumn(col2, half)}
      </div>
      <div className="flex items-center justify-between bg-card border border-border rounded-xl px-4 py-3 mt-4 shadow-sm text-card-foreground">
        <span className="text-xs text-muted-foreground">
          {Object.keys(answerKeyMap).length} / {items.length} ข้อที่กรอกแล้ว
          {answerKeySaved && <span className="text-emerald-600 dark:text-emerald-400 ml-2 font-semibold">✅ บันทึกแล้ว</span>}
        </span>
        <button
          onClick={() => {
            setAnswerKeySaved(true);
            setEditedItems(prev => prev.map((it, i) => answerKeyMap[i] !== undefined ? { ...it, correct_answer: answerKeyMap[i] } : it));
            onSave();
          }}
          className="bg-amber-600 hover:bg-amber-700 text-white font-semibold text-sm px-5 py-2 rounded-xl transition-all"
        >
          💾 บันทึกเฉลย
        </button>
      </div>
    </>
  );
};
