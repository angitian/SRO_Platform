"use client";

import React, { useMemo, useState } from "react";
import { Loader2, CheckCircle2, RotateCcw } from "lucide-react";

/**
 * HITL exam item review editor (P4).
 *
 * Renders the Wave-2 extracted items as editable boxes:
 * - per-question: question body + choices + bloom/difficulty selects
 * - batch-level: title / instructions (rubric) box
 * - per-part: passage / context table preview (read-only until structured_json
 *   editing is wired; body text is editable per question)
 *
 * The teacher edits box-by-box, then either:
 *  - "บันทึกการแก้ไข"  → onSaveItems(draftItems)  (bulk upsert via existing API)
 *  - "ผ่านการตรวจสอบ" → onFinalize()             (batch finalize → verified)
 */
interface ExamItemReviewEditorProps {
  items: any[];
  batchInfo?: {
    title?: string;
    instructions?: string;
    parts?: any[];
  } | null;
  saving: boolean;
  onSaveItems: (items: any[]) => Promise<void>;
  onFinalize: () => Promise<void>;
}

const BLOOM_OPTIONS = ["remember", "understand", "apply", "analyze", "evaluate", "create"];
const DIFFICULTY_OPTIONS = ["easy", "medium", "hard"];

const QUESTION_TYPE_LABELS: Record<string, string> = {
  MULTIPLE_CHOICE: "ปรนัย ตัวเลือก",
  FILL_BLANK: "เติมคำในช่องว่าง",
  MATCHING: "จับคู่",
  UNSCRAMBLE: "เรียงคำ",
  SHORT_ANSWER: "ข้อเขียนสั้น",
};

export const ExamItemReviewEditor: React.FC<ExamItemReviewEditorProps> = ({
  items,
  batchInfo,
  saving,
  onSaveItems,
  onFinalize,
}) => {
  const [draftItems, setDraftItems] = useState<any[]>(() =>
    items.map((it, i) => ({
      ...it,
      _idx: i,
      question_body: it.question_body || it.question_text || "",
      choices: Array.isArray(it.choices)
        ? it.choices
        : it.choices && typeof it.choices === "object"
          ? Object.values(it.choices).map((v) => String(v || ""))
          : [],
    }))
  );
  const [batchTitle, setBatchTitle] = useState(batchInfo?.title || "");
  const [batchInstructions, setBatchInstructions] = useState(batchInfo?.instructions || "");
  const [savingLocal, setSavingLocal] = useState(false);

  const totalQuestions = draftItems.length;

  const updateQuestion = (idx: number, patch: Partial<any>) => {
    setDraftItems((prev) => prev.map((it, i) => (i === idx ? { ...it, ...patch } : it)));
  };

  const updateChoice = (qIdx: number, cIdx: number, value: string) => {
    setDraftItems((prev) =>
      prev.map((it, i) =>
        i === qIdx
          ? { ...it, choices: it.choices.map((c: string, ci: number) => (ci === cIdx ? value : c)) }
          : it
      )
    );
  };

  const addChoice = (qIdx: number) => {
    setDraftItems((prev) =>
      prev.map((it, i) => (i === qIdx ? { ...it, choices: [...it.choices, ""] } : it))
    );
  };

  const removeChoice = (qIdx: number, cIdx: number) => {
    setDraftItems((prev) =>
      prev.map((it, i) =>
        i === qIdx ? { ...it, choices: it.choices.filter((_: string, ci: number) => ci !== cIdx) } : it
      )
    );
  };

  const handleSave = async () => {
    setSavingLocal(true);
    try {
      await onSaveItems(draftItems);
    } finally {
      setSavingLocal(false);
    }
  };

  const isBusy = saving || savingLocal;

  return (
    <div className="space-y-4">
      {/* Batch-level boxes: title + instructions/rubric */}
      <div className="bg-card border border-border rounded-xl p-4 space-y-3">
        <p className="text-xs font-bold text-muted-foreground uppercase tracking-wider">
          📋 ข้อมูลชุดข้อสอบ (แก้ไขได้)
        </p>
        <div>
          <label className="block text-xs text-muted-foreground mb-1">ชื่อชุดข้อสอบ</label>
          <input
            value={batchTitle}
            onChange={(e) => setBatchTitle(e.target.value)}
            className="w-full border border-input rounded-lg px-2 py-1.5 text-sm bg-background text-foreground"
            placeholder="ชื่อชุดข้อสอบ"
          />
        </div>
        <div>
          <label className="block text-xs text-muted-foreground mb-1">คำชี้แจง / Rubric</label>
          <textarea
            value={batchInstructions}
            onChange={(e) => setBatchInstructions(e.target.value)}
            rows={2}
            className="w-full border border-input rounded-lg px-2 py-1.5 text-sm bg-background text-foreground"
            placeholder="คำชี้แจง: จงเลือกคำตอบที่ถูกต้องที่สุดเพียงข้อเดียว"
          />
        </div>
      </div>

      {/* Part / passage preview (from structured_json) */}
      {batchInfo?.parts && batchInfo.parts.length > 0 && (
        <div className="bg-card border border-border rounded-xl p-4 space-y-2">
          <p className="text-xs font-bold text-muted-foreground uppercase tracking-wider">
            🧩 ส่วน / บทความประกอบ
          </p>
          {batchInfo.parts.map((part, pi) => (
            <div key={pi} className="border border-border/60 rounded-lg p-3 bg-muted/30">
              <p className="text-xs font-semibold">{part.part_title || `Part ${part.part_no}`}</p>
              {part.instructions && (
                <p className="text-xs text-muted-foreground italic">{part.instructions}</p>
              )}
              {part.passage_or_context && (
                <p className="text-xs mt-1 whitespace-pre-wrap line-clamp-4">{part.passage_or_context}</p>
              )}
              {part.context_table && part.context_table.length > 0 && (
                <div className="mt-1 overflow-x-auto">
                  <table className="text-[10px] border-collapse">
                    <tbody>
                      {part.context_table.map((row: string[], ri: number) => (
                        <tr key={ri}>
                          {row.map((cell, ci) => (
                            <td key={ci} className="border border-border px-1.5 py-0.5">{cell}</td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {/* Per-question editable boxes */}
      <div className="space-y-3">
        <p className="text-xs font-bold text-muted-foreground uppercase tracking-wider">
          ✏️ รายข้อ ({totalQuestions} ข้อ — แก้ไขทีละกล่องได้)
        </p>
        {draftItems.map((it, idx) => {
          const qno = it.question_no || it.question_number || idx + 1;
          const typeLabel =
            QUESTION_TYPE_LABELS[it.question_type_v2] || it.question_type_v2 || "ปรนัย";
          return (
            <div key={it._idx ?? idx} className="bg-card border border-border rounded-xl p-4 space-y-3">
              <div className="flex items-center justify-between">
                <p className="text-sm font-semibold">
                  ข้อ {qno} <span className="text-xs font-normal text-muted-foreground">({typeLabel})</span>
                </p>
                <div className="flex items-center gap-2 text-[11px]">
                  <select
                    value={it.bloom_level || "understand"}
                    onChange={(e) => updateQuestion(idx, { bloom_level: e.target.value })}
                    className="border border-input rounded px-1.5 py-0.5 bg-background text-foreground"
                    title="Bloom level"
                  >
                    {BLOOM_OPTIONS.map((b) => (
                      <option key={b} value={b}>{b}</option>
                    ))}
                  </select>
                  <select
                    value={it.difficulty_label || it.difficulty_level || "medium"}
                    onChange={(e) => updateQuestion(idx, { difficulty_label: e.target.value })}
                    className="border border-input rounded px-1.5 py-0.5 bg-background text-foreground"
                    title="Difficulty"
                  >
                    {DIFFICULTY_OPTIONS.map((d) => (
                      <option key={d} value={d}>{d}</option>
                    ))}
                  </select>
                </div>
              </div>

              <textarea
                value={it.question_body}
                onChange={(e) => updateQuestion(idx, { question_body: e.target.value })}
                rows={2}
                className="w-full border border-input rounded-lg px-2 py-1.5 text-sm bg-background text-foreground"
                placeholder="ข้อความคำถาม"
              />

              {it.choices.length > 0 && (
                <div className="space-y-1.5">
                  {it.choices.map((choice: string, ci: number) => (
                    <div key={ci} className="flex items-center gap-1.5">
                      <span className="text-xs text-muted-foreground w-4 text-right">
                        {String.fromCharCode(97 + ci)}.
                      </span>
                      <input
                        value={choice}
                        onChange={(e) => updateChoice(idx, ci, e.target.value)}
                        className="flex-1 border border-input rounded px-2 py-1 text-sm bg-background text-foreground"
                      />
                      <button
                        onClick={() => removeChoice(idx, ci)}
                        className="text-[10px] text-red-500 hover:text-red-700"
                        title="ลบตัวเลือก"
                      >
                        ✕
                      </button>
                    </div>
                  ))}
                  <button
                    onClick={() => addChoice(idx)}
                    className="text-[11px] text-blue-600 hover:text-blue-700"
                  >
                    + เพิ่มตัวเลือก
                  </button>
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* Actions */}
      <div className="flex flex-wrap items-center gap-2">
        <button
          onClick={handleSave}
          disabled={isBusy}
          className="inline-flex items-center gap-1.5 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white text-sm font-medium px-4 py-2 rounded-lg"
        >
          {isBusy ? <Loader2 className="w-4 h-4 animate-spin" /> : <RotateCcw className="w-4 h-4" />}
          บันทึกการแก้ไข
        </button>
        <button
          onClick={onFinalize}
          disabled={isBusy}
          className="inline-flex items-center gap-1.5 bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white text-sm font-medium px-4 py-2 rounded-lg"
        >
          {isBusy ? <Loader2 className="w-4 h-4 animate-spin" /> : <CheckCircle2 className="w-4 h-4" />}
          ผ่านการตรวจสอบ (Verified)
        </button>
      </div>
    </div>
  );
};

export default ExamItemReviewEditor;
