"use client";

import React, { useRef } from "react";
import { kruApi } from "@/lib/kru-api";
import { getExamTitle } from "@/lib/constants/exam-types";

interface UploadedFile {
  id: string;
  filename: string;
  examName?: string;
  totalItems?: number;
  linkedPlanId?: string;
  uploadTime: string;
  status: "uploaded" | "pending_extract" | "extracted" | "verified" | "completed" | "failed";
  examType?: string;
  exam_title?: string;
  subject_area?: string;
  grade_label?: string;
  academic_year?: string;
  semester?: string;
  obec_coverage?: any;
  [key: string]: any;
}

// P14-followup: Wave-2 extraction produces question_type values beyond the
// 4 UI types the answer-key matrix supports (MULTIPLE_CHOICE, FILL_BLANK,
// MATCHING, UNSCRAMBLE, SHORT_ANSWER, ESSAY, TRUE_FALSE…). Without
// normalization, fill-in/matching/unscramble questions fall through to the
// essay score-button branch and the type <select> shows the wrong option.
// Map any extracted type to one of the 4 supported UIs:
//   fill_blank / matching / unscramble / short_answer → short_answer (text input)
//   essay / writing / long_answer                    → essay (score buttons)
//   true_false                                       → true_false (ถูก/ผิด)
//   everything else                                  → multiple_choice (A/B/C/D)
const normalizeAnswerType = (t?: string | null): string => {
  const v = (t || "").toLowerCase().trim().replace(/[\s-]+/g, "_");
  if (!v) return "multiple_choice";
  if (v.includes("true") || v.includes("tf") || v === "ถูกผิด") return "true_false";
  if (v.includes("essay") || v.includes("writing") || v.includes("long") || v.includes("อัตนัย")) return "essay";
  if (
    v.includes("fill") || v.includes("blank") || v.includes("match") ||
    v.includes("unscramble") || v.includes("short") ||
    v.includes("เติม") || v.includes("จับคู่") || v.includes("เรียง")
  ) {
    return "short_answer";
  }
  return "multiple_choice";
};

export interface TabAnswerKeyProps {
  answerKeyExamId: string | null;
  setAnswerKeyExamId: (v: string | null) => void;
  answerKeyMap: Record<number, string>;
  setAnswerKeyMap: React.Dispatch<React.SetStateAction<Record<number, string>>>;
  answerKeyRefs: React.MutableRefObject<Array<HTMLElement | null>>;
  answerKeySaved: boolean;
  setAnswerKeySaved: (v: boolean) => void;
  answerKeyDbItems: any[];
  setAnswerKeyDbItems: React.Dispatch<React.SetStateAction<any[]>>;
  answerKeyTypeOverrides: Record<number, string>;
  setAnswerKeyTypeOverrides: React.Dispatch<React.SetStateAction<Record<number, string>>>;
  setAnswerKey: (idx: number, val: string) => void;
  focusNextAnswerKey: (idx: number) => void;
  examDocs: UploadedFile[];
  documents: UploadedFile[];
  setExamDetailId: (v: string | null) => void;
  setExamDetailData: React.Dispatch<React.SetStateAction<any>>;
  setWave2Result: React.Dispatch<React.SetStateAction<any>>;
  setEditedItems: React.Dispatch<React.SetStateAction<any[]>>;
}

export function TabAnswerKey(props: TabAnswerKeyProps) {
  const {
    answerKeyExamId,
    setAnswerKeyExamId,
    answerKeyMap,
    setAnswerKeyMap,
    answerKeyRefs,
    answerKeySaved,
    setAnswerKeySaved,
    answerKeyDbItems,
    setAnswerKeyDbItems,
    answerKeyTypeOverrides,
    setAnswerKeyTypeOverrides,
    setAnswerKey,
    focusNextAnswerKey,
    examDocs,
    documents,
    setExamDetailId,
    setExamDetailData,
    setWave2Result,
    setEditedItems,
  } = props;

  return (
    <div className="space-y-4">
      {/* Exam selector */}
      <div className="bg-card border border-border rounded-xl p-4 shadow-sm text-card-foreground">
        <div className="flex items-center gap-3">
          <label className="text-xs font-bold text-muted-foreground uppercase tracking-wider shrink-0">เลือกชุดข้อสอบ:</label>
          <select
            value={answerKeyExamId || ""}
            onChange={(e) => {
              setAnswerKeyExamId(e.target.value || null);
              setAnswerKeyMap({});
              setAnswerKeySaved(false);
              setAnswerKeyTypeOverrides({});
              setAnswerKeyDbItems([]);
            }}
            className="flex-1 border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-amber-400"
          >
            <option value="">— เลือกข้อสอบ —</option>
            {examDocs.map((item) => {
              const sd = (() => { try { return JSON.parse(localStorage.getItem(`examScan_${item.id}`) || "null"); } catch { return null; } })();
              // Prefer the real extracted exam title (doc_metadata) with the
              // filename as a secondary disambiguator: "ชื่อข้อสอบ (ชื่อไฟล์)".
              // When no title was extracted (or it equals the filename), show
              // just the filename to avoid duplication.
              const title = getExamTitle(item, sd?.exam_title || sd?.examName) || item.filename;
              const label = item.filename && title !== item.filename
                ? `${title} (${item.filename})`
                : title;
              return (
                <option key={item.id} value={item.id}>
                  {label}
                </option>
              );
            })}
          </select>
          {answerKeyExamId && (
            <button
              onClick={async () => {
                const sd = (() => {
                  try { return JSON.parse(localStorage.getItem(`examScan_${answerKeyExamId}`) || "null"); }
                  catch { return null; }
                })();
                if (sd) {
                  setExamDetailId(answerKeyExamId);
                  setExamDetailData(sd);
                  setWave2Result(sd?.wave2Result || null);
                  return;
                }
                try {
                  const doc = documents.find((d: any) => d.id === answerKeyExamId);
                  const planId = doc?.linkedPlanId || undefined;
                  const docId = answerKeyExamId || undefined;
                  const assRes = await kruApi.getAssessmentItems(planId, docId);
                  const dbItems = (assRes as any)?.data?.items || [];
                  const dbObecCoverage = (assRes as any)?.data?.obec_coverage || null;
                  
                  console.log("[KRU] Loaded from DB (answer key mode):", {
                    docId,
                    planId,
                    dbItems_count: dbItems.length,
                    dbObecCoverage,
                    sample_item: dbItems[0] || null
                  });
                  
                  if (dbItems.length > 0) {
                    setExamDetailId(answerKeyExamId);
                    const dbDoc = documents.find((d: any) => d.id === answerKeyExamId);
                    setExamDetailData({
                      examName: dbDoc?.examName || dbDoc?.filename || "",
                      examType: dbDoc?.examType || "",
                      subject_area: dbDoc?.subject_area || "",
                      grade_label: dbDoc?.grade_label || "",
                      exam_title: dbDoc?.exam_title || "",
                      academic_year: dbDoc?.academic_year || "",
                      semester: dbDoc?.semester || "",
                      linkedPlanId: planId,
                      wave2Result: { obec_coverage: dbObecCoverage || dbDoc?.obec_coverage || null },
                      exam_items: dbItems.map((it: any) => ({
                        title: it.title,
                        question_text: it.question_text,
                        question_type: it.question_type,
                        options: it.options || {},
                        choices: it.choices || it.options || {},
                        correct_answer: it.correct_answer,
                        assessment_type: it.assessment_type,
                        max_points: it.max_points,
                        difficulty_level: it.difficulty_level,
                        cognitive_demand: it.cognitive_demand,
                        bloom_level: it.bloom_level || it.cognitive_demand,
                        assessed_skills: it.assessed_skills || [],
                        language_skills: it.assessed_skills || [],
                        curriculum_standards: it.curriculum_standards || [],
                        obec_indicators: it.curriculum_standards || [],
                        suggested_indicators: it.curriculum_standards || [],
                      })),
                      total_items: dbItems.length,
                    });
                    setWave2Result({ obec_coverage: dbObecCoverage || dbDoc?.obec_coverage || null });
                  }
                } catch (err) {
                  console.warn("Failed to fetch from DB:", err);
                }
              }}
              className="px-3 py-2 bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold rounded-lg transition-all whitespace-nowrap shrink-0 shadow-sm"
            >
              📝 ตรวจสอบ/แก้ไขข้อสอบ
            </button>
          )}
        </div>
      </div>

      {/* Paywall banner */}
      <div className="bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 rounded-xl p-3 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span className="text-lg">🤖</span>
          <div>
            <p className="text-xs font-semibold text-amber-800 dark:text-amber-300">⚡ ระบบ AI สแกนเฉลยอัตโนมัติ</p>
            <p className="text-xs text-amber-600 dark:text-amber-400">โควต้าใช้งานฟรีรายวันของคุณหมดแล้ว — อัปเกรดเป็นแพ็กเกจรายเดือนเพื่อสแกนเฉลยไร้ขีดจำกัด</p>
          </div>
        </div>
        <button className="bg-orange-500 hover:bg-orange-600 text-white px-4 py-2 rounded-lg text-xs font-semibold transition-all shrink-0">
          อัปเกรด
        </button>
      </div>

      {/* Matrix Grid */}
      {answerKeyExamId ? (
        (() => {
          const sd = (() => { try { return JSON.parse(localStorage.getItem(`examScan_${answerKeyExamId}`) || "null"); } catch { return null; } })();
          const localItems = sd?.wave2Result?.exam_items || sd?.exam_items || [];
          // P14-followup: normalize question_type to one of the 4 UI types
          // (multiple_choice / true_false / short_answer / essay) so the
          // matrix renders the right input and the type <select> value
          // matches an option. Falls back to question_type_v2 (DB rows often
          // store the canonical type there when question_type is empty).
          const items = answerKeyDbItems.length > 0
            ? answerKeyDbItems.map((it: any) => ({
                ...it,
                question_type: normalizeAnswerType(it.question_type || it.question_type_v2),
                choices: it.options || {},
              }))
            : (localItems || []).map((it: any) => ({
                ...it,
                question_type: normalizeAnswerType(it.question_type || it.question_type_v2),
              }));
          if (items.length === 0) {
            return (
              <div className="text-center py-12 text-muted-foreground text-sm bg-card rounded-xl border border-border">
                📋 ยังไม่มีข้อมูลรายข้อสอบ — กรุณาวิเคราะห์ Wave 2 ก่อน
              </div>
            );
          }
          const half = Math.ceil(items.length / 2);
          const col1 = items.slice(0, half);
          const col2 = items.slice(half);
          const renderAnswerInput = (item: any, idx: number) => {
            const qType = answerKeyTypeOverrides[idx] || item.question_type || "multiple_choice";
            const val = answerKeyMap[idx] || "";
            if (qType === "multiple_choice") {
              const rawChoices = item.choices && typeof item.choices === "object" ? item.choices : {};
              const rawKeys = Object.keys(rawChoices);
              const keys = (rawKeys.length > 0 && rawKeys.every(k => /^[A-Za-z]$/.test(k)))
                ? rawKeys
                : ["A", "B", "C", "D"];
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
                          ? "bg-emerald-600 text-white shadow-md scale-110"
                          : "bg-muted hover:bg-accent text-muted-foreground hover:text-foreground border border-border"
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
                  {[
                    { key: "true", label: "ถูก" },
                    { key: "false", label: "ผิด" },
                  ].map((opt) => (
                    <button
                      key={opt.key}
                      onClick={() => { setAnswerKey(idx, opt.key); focusNextAnswerKey(idx); }}
                      className={`px-3 h-9 rounded-lg text-xs font-bold transition-all ${
                        val === opt.key
                          ? "bg-emerald-600 text-white shadow-md scale-105"
                          : "bg-muted hover:bg-accent text-muted-foreground hover:text-foreground border border-border"
                      }`}
                    >
                      {opt.label}
                    </button>
                  ))}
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
            // essay: score buttons 0..max_score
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
                        : "bg-muted hover:bg-accent text-muted-foreground"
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
                  multiple_choice: "bg-blue-50 dark:bg-blue-950/40 text-blue-700 dark:text-blue-300 border-blue-200 dark:border-blue-800",
                  true_false: "bg-muted text-muted-foreground border-border",
                  short_answer: "bg-purple-50 dark:bg-purple-950/40 text-purple-700 dark:text-purple-300 border-purple-200 dark:border-purple-800",
                  essay: "bg-amber-50 dark:bg-amber-950/40 text-amber-700 dark:text-amber-300 border-amber-200 dark:border-amber-800",
                };
                return (
                  <div key={idx} className="flex items-center gap-3 bg-card border border-border rounded-lg px-3 py-2">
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
              {/* Save bar */}
              <div className="flex items-center justify-between bg-card border border-border rounded-xl px-4 py-3">
                <span className="text-xs text-muted-foreground">
                  {Object.keys(answerKeyMap).length} / {items.length} ข้อที่กรอกแล้ว
                  {answerKeySaved && <span className="text-green-600 dark:text-green-400 ml-2">✅ บันทึกแล้ว</span>}
                </span>
                <button
                  onClick={() => {
                    setAnswerKeySaved(true);
                    // Merge answerKeyMap into editedItems
                    setEditedItems(prev => prev.map((it, i) => answerKeyMap[i] !== undefined ? { ...it, correct_answer: answerKeyMap[i] } : it));
                  }}
                  className="bg-amber-600 hover:bg-amber-700 text-white font-semibold text-sm px-5 py-2 rounded-xl transition-all"
                >
                  💾 บันทึกเฉลย
                </button>
              </div>
            </>
          );
        })()
      ) : (
        <div className="text-center py-12 text-muted-foreground text-sm bg-muted/30 rounded-xl border border-border">
          🔑 เลือกชุดข้อสอบด้านบนเพื่อเริ่มบันทึกเฉลย
        </div>
      )}
    </div>
  );
}
