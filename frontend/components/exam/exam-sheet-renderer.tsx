"use client";

import React, { useState, useEffect } from "react";
import {
  Sliders,
  Shuffle,
  RefreshCw,
  Image as ImageIcon,
  Calculator,
  Check,
  FileText,
  Sparkles
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Switch } from "@/components/ui/switch";
import { Card, CardContent } from "@/components/ui/card";
import { cn } from "@/lib/utils";

interface AssociatedObject {
  type: "image" | "equation";
  id: string;
}

interface Question {
  question_number?: number;
  question_no?: string | number;
  question_text?: string;
  question_body?: string;
  question_body_hash?: string;
  choices?: string[] | Record<string, string> | null;
  options?: string[] | Record<string, string> | null;
  choices_reference?: string | null;
  correct_answer?: string | null;
  question_type?: string;
  question_type_v2?: string;
  associated_objects?: AssociatedObject[] | string[] | null;
  bloom_level?: string | null;
  difficulty_level?: string | null;
  // P13-followup: image paths from the deterministic DOCX parser
  // (e.g. "uploads/images/<doc8>-<hash12>.webp").
  images?: string[] | null;
  parent_image_url?: string | null;
  // Exam section (Part N) — backfilled from ExamBatch.structured_json.parts
  // by the assessment-items API. Used to group questions and render section
  // headings (e.g. "Part 1 : Choose the correct answer.").
  part_no?: number | null;
  part_title?: string | null;
  part_instruction?: string | null;
}

interface ExamSheetRendererProps {
  initialQuestions: Question[];
  examName?: string;
  commonChoices?: Record<string, string[] | Record<string, string>> | null;
  // P13-followup: document id used to build proxied image asset URLs.
  documentId?: string;
  // Optional real extracted metadata shown in the sheet header.
  // When absent, only the question count is shown (no fabricated values).
  subjectArea?: string;
  gradeLabel?: string;
  semester?: string;
  academicYear?: string;
  examType?: string;
  totalScore?: number | null;
}

/**
 * Build a proxied image URL for an asset path returned by the backend.
 * Mirrors ExamQuestionCard.buildAssetUrl so the preview uses the same
 * /api/v1/kru/documents/<docId>/assets/<basename> route (cookie auth + CSP).
 */
function buildAssetUrl(documentId: string | undefined, rawPath: string): string | null {
  if (!documentId || !rawPath) return null;
  const basename = rawPath.split(/[\\/]/).pop();
  if (!basename) return null;
  return `/api/v1/kru/documents/${documentId}/assets/${basename}`;
}

export function ExamSheetRenderer({
  initialQuestions,
  examName = "Exam Sheet",
  commonChoices = null,
  documentId,
  subjectArea,
  gradeLabel,
  semester,
  academicYear,
  examType,
  totalScore,
}: ExamSheetRendererProps) {
  const [questions, setQuestions] = useState<Question[]>([]);
  const [showAnswers, setShowAnswers] = useState(false);
  const [twoColumns, setTwoColumns] = useState(false);

  // Normalize questions on load
  useEffect(() => {
    if (initialQuestions) {
      setQuestions(JSON.parse(JSON.stringify(initialQuestions)));
    }
  }, [initialQuestions]);

  // Shuffle Questions
  const handleShuffleQuestions = () => {
    if (questions.length === 0) return;
    const shuffled = [...questions];
    for (let i = shuffled.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      const tmp = shuffled[i]!;
      shuffled[i] = shuffled[j]!;
      shuffled[j] = tmp;
    }
    setQuestions(shuffled);
  };

  // Shuffle Choices
  const handleShuffleChoices = () => {
    if (questions.length === 0) return;
    const shuffled = questions.map((q) => {
      const qChoices = q.choices || q.options;
      if (!qChoices) return q;

      const newQ = { ...q };
      if (Array.isArray(qChoices)) {
        const arr = [...qChoices];
        for (let i = arr.length - 1; i > 0; i--) {
          const j = Math.floor(Math.random() * (i + 1));
          const tmp = arr[i]!;
          arr[i] = arr[j]!;
          arr[j] = tmp;
        }
        newQ.choices = arr;
      } else if (typeof qChoices === "object") {
        const keys = Object.keys(qChoices);
        const values = Object.values(qChoices);
        // Shuffle values
        for (let i = values.length - 1; i > 0; i--) {
          const j = Math.floor(Math.random() * (i + 1));
          const tmp = values[i]!;
          values[i] = values[j]!;
          values[j] = tmp;
        }
        // Re-assign values to keys
        const newObj: Record<string, string> = {};
        keys.forEach((key, idx) => {
          newObj[key] = values[idx]!;
        });
        newQ.choices = newObj;
      }
      return newQ;
    });
    setQuestions(shuffled);
  };

  // Reset to initial
  const handleReset = () => {
    setQuestions(JSON.parse(JSON.stringify(initialQuestions)));
  };

  // Helper to extract choice text and check correctness
  const checkChoiceCorrectness = (correctAnswer: string | null | undefined, choiceText: string, key?: string) => {
    if (!correctAnswer) return false;
    const cleanCorrect = correctAnswer.trim().toLowerCase().replace(/^[a-eA-E]\.\s*/, "");
    const cleanChoice = choiceText.trim().toLowerCase().replace(/^[a-eA-E]\.\s*/, "");
    
    // Exact match, match without prefix, or key match (e.g. key "A" matches correct "A" or "a")
    return (
      cleanCorrect === cleanChoice ||
      choiceText.toLowerCase().startsWith(correctAnswer.toLowerCase().trim() + ".") ||
      (key && key.toLowerCase() === correctAnswer.toLowerCase().trim())
    );
  };

  // Format question body text replacing blanks with nice styles
  const formatQuestionText = (text?: string) => {
    if (!text) return <span className="text-muted-foreground italic">(ไม่มีเนื้อหาข้อสอบ)</span>;
    
    // Split by underscores, dots or ellipses
    const parts = text.split(/(…{3,}|_{3,}|\.{3,})/g);
    return (
      <>
        {parts.map((part, i) => {
          if (part.match(/(…{3,}|_{3,}|\.{3,})/)) {
            return (
              <span 
                key={i} 
                className="inline-block w-16 mx-1 border-b-2 border-dashed border-primary/50 relative -bottom-1"
              >
                &nbsp;
              </span>
            );
          }
          return <span key={i}>{part}</span>;
        })}
      </>
    );
  };

  return (
    <div className="flex flex-col lg:flex-row gap-6 w-full min-h-[75vh]">
      
      {/* Sidebar Controls */}
      <div className="w-full lg:w-80 flex flex-col gap-4 shrink-0 bg-card border border-border rounded-2xl p-5 shadow-sm text-card-foreground">
        <div className="flex items-center gap-2 pb-3 border-b border-border">
          <Sliders className="h-5 w-5 text-primary" />
          <h3 className="font-bold text-sm uppercase tracking-wider text-foreground">ตั้งค่าการแสดงผล</h3>
        </div>

        {/* Buttons */}
        <div className="flex flex-col gap-2 mt-2">
          <Button 
            variant="secondary" 
            size="sm" 
            className="w-full justify-start gap-2 bg-muted hover:bg-muted/80 text-foreground"
            onClick={handleShuffleQuestions}
            disabled={questions.length === 0}
          >
            <Shuffle className="h-4 w-4 text-primary" />
            สุ่มสลับข้อสอบ
          </Button>
          <Button 
            variant="secondary" 
            size="sm" 
            className="w-full justify-start gap-2 bg-muted hover:bg-muted/80 text-foreground"
            onClick={handleShuffleChoices}
            disabled={questions.length === 0}
          >
            <RefreshCw className="h-4 w-4 text-primary" />
            สุ่มสลับตัวเลือก
          </Button>
          <Button 
            variant="ghost" 
            size="sm" 
            className="w-full justify-start gap-2 hover:bg-muted text-muted-foreground hover:text-foreground"
            onClick={handleReset}
            disabled={questions.length === 0}
          >
            คืนค่าเริ่มต้น
          </Button>
        </div>

        {/* Switches */}
        <div className="flex flex-col gap-4 mt-4 pt-4 border-t border-border">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-foreground">แสดงเฉลย</span>
            <Switch 
              checked={showAnswers} 
              onCheckedChange={setShowAnswers}
            />
          </div>
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-foreground">จัด 2 คอลัมน์</span>
            <Switch 
              checked={twoColumns} 
              onCheckedChange={setTwoColumns}
            />
          </div>
        </div>

        {/* Info Box */}
        <div className="mt-auto pt-4 border-t border-border text-xs-minus text-muted-foreground leading-relaxed">
          <div className="flex items-center gap-1.5 mb-1 text-foreground">
            <Sparkles className="h-3 w-3 text-amber-500" />
            <span>SRO — ตัวอย่างกระดาษข้อสอบจำลอง</span>
          </div>
          <p>แสดงตัวอย่างกระดาษข้อสอบจากการวิเคราะห์ภาพเชิงพื้นที่ โดยรูปภาพและสมการที่ยังไม่ได้สกัดจริงจะแสดงเป็นกล่องสัญลักษณ์ Placeholder เพื่อรอการแนบไฟล์ในภายหลัง</p>
        </div>
      </div>

      {/* Main Sheet Canvas */}
      <div 
        className="flex-1 p-4 rounded-xl border overflow-y-auto max-h-[85vh] flex justify-center items-start transition-colors duration-300 bg-muted/30 border-border"
      >
        <div 
          className="w-full max-w-[800px] min-h-[70vh] p-8 md:p-12 rounded shadow-2xl border transition-all duration-300 bg-card text-foreground border-border"
        >
          {/* Header */}
          <div className="text-center pb-6 mb-8 border-b border-border">
            <h1 className="text-xl md:text-2xl font-bold tracking-tight mb-2 uppercase">
              {examName.replace(/\.(pdf|json|docx)$/i, "")}
            </h1>
            <p className="text-xs tracking-widest uppercase text-muted-foreground">
              ตัวอย่างกระดาษข้อสอบจำลอง
            </p>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 mt-4 text-xs-minus font-medium py-2 px-4 rounded border bg-muted/50 border-border text-muted-foreground">
              <div>จำนวนข้อ: {questions.length} ข้อ</div>
              {subjectArea && <div>สาระ: {subjectArea}</div>}
              {gradeLabel && <div>ระดับชั้น: {gradeLabel}</div>}
              {examType && <div>ประเภทการสอบ: {examType}</div>}
              {semester && <div>ภาคเรียน: {semester}</div>}
              {academicYear && <div>ปีการศึกษา: {academicYear}</div>}
              {totalScore != null && <div>เต็ม {totalScore} คะแนน</div>}
            </div>
          </div>

          {/* Empty State */}
          {questions.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-20 text-center gap-3">
              <FileText className="h-16 w-16 text-muted-foreground/30 animate-pulse" />
              <div>
                <h4 className="font-semibold text-lg">ยังไม่มีเนื้อหาข้อสอบ</h4>
                <p className="text-sm text-muted-foreground mt-1">กรุณาสกัดเอกสารก่อนเพื่อดูตัวอย่างข้อสอบ</p>
              </div>
            </div>
          ) : (() => {
            // Group questions by part_no. Questions without part info form
            // a single implicit group (no header) so legacy/upload previews
            // are unaffected.
            type Group = { partNo: number | null; partTitle: string; partInstr: string; items: { q: Question; idx: number }[] };
            const groups: Group[] = [];
            const groupByKey = (q: Question): string => (q.part_no != null ? `p${q.part_no}` : "__nopart");
            for (let i = 0; i < questions.length; i++) {
              const q = questions[i];
              if (!q) continue;
              const key = groupByKey(q);
              const last = groups[groups.length - 1];
              const lastItem = last?.items[0];
              if (last && lastItem && groupByKey(lastItem.q) === key) {
                last.items.push({ q, idx: i });
              } else {
                groups.push({
                  partNo: q.part_no ?? null,
                  partTitle: q.part_title || "",
                  partInstr: q.part_instruction || "",
                  items: [{ q, idx: i }],
                });
              }
            }
            const hasAnyPart = groups.some((g) => g.partNo != null);

            const renderQuestion = ({ q, idx }: { q: Question; idx: number }) => {
              const qNumber = q.question_number || q.question_no || (idx + 1);
              const qBody = q.question_body || q.question_text || "";
              const qType = q.question_type_v2 || q.question_type || "MULTIPLE_CHOICE";

              // Resolve choices
                let choicesData = q.choices || q.options || null;
                if (!choicesData && q.choices_reference && commonChoices && commonChoices[q.choices_reference]) {
                  choicesData = commonChoices[q.choices_reference] ?? null;
                }

                // Render specific layout blocks
                return (
                  <div 
                    key={idx} 
                    className="p-4 rounded-lg border transition-all duration-200 border-border hover:bg-muted/30"
                  >
                    {/* Question Header */}
                    <div className="flex items-start gap-2 mb-3">
                      <span className="font-bold text-primary shrink-0 select-none">{qNumber}.</span>
                      <div className="font-medium text-sm leading-relaxed">
                        {formatQuestionText(qBody)}
                      </div>
                    </div>

                    {/* P13-followup: real images from the original DOCX. */}
                    {(() => {
                      const raws: string[] = [];
                      if (Array.isArray(q.images)) raws.push(...q.images);
                      if (q.parent_image_url) raws.push(q.parent_image_url);
                      const urls: string[] = [];
                      const seen = new Set<string>();
                      for (const r of raws) {
                        const u = buildAssetUrl(documentId, r);
                        if (u && !seen.has(u)) { seen.add(u); urls.push(u); }
                      }
                      if (urls.length === 0) return null;
                      return (
                        <div className="flex flex-col gap-2 my-3">
                          {urls.map((url, i) => (
                            /* eslint-disable-next-line @next/next/no-img-element */
                            <img
                              key={i}
                              src={url}
                              alt={`ภาพประกอบข้อ ${qNumber}-${i + 1}`}
                              className="max-w-full max-h-80 rounded-lg border border-border object-contain mx-auto"
                              loading="lazy"
                            />
                          ))}
                        </div>
                      );
                    })()}

                    {/* Associated Objects Placeholders */}
                    {q.associated_objects && q.associated_objects.length > 0 && (
                      <div className="flex flex-col gap-2 my-3">
                        {q.associated_objects.map((obj, oIdx) => {
                          let objType = "image";
                          let objId = "";

                          if (typeof obj === "string") {
                            objType = obj.toLowerCase().includes("equation") ? "equation" : "image";
                            objId = obj.replace(/[\[\]]/g, "");
                          } else if (obj && typeof obj === "object") {
                            objType = obj.type || "image";
                            objId = obj.id || "";
                          }

                          // P13-followup: skip image placeholders when real
                          // images are already rendered above (q.images /
                          // q.parent_image_url). The legacy associated_objects
                          // entry (e.g. "img_0") is a stub from the old
                          // pipeline — showing it alongside the real image is
                          // redundant. Equation placeholders are kept since
                          // equations are not yet rendered as images.
                          const hasRealImages =
                            (Array.isArray(q.images) && q.images.length > 0) ||
                            !!q.parent_image_url;
                          if (objType === "image" && hasRealImages) return null;

                          return (
                            <div
                              key={oIdx}
                              className="flex items-center gap-3 p-3 rounded-lg border border-dashed text-xs transition-colors bg-muted/50 border-border text-muted-foreground"
                            >
                              {objType === "equation" ? (
                                <>
                                  <Calculator className="h-4 w-4 text-emerald-500 shrink-0" />
                                  <span className="font-mono">สมการ (รอแนบไฟล์): {objId}</span>
                                </>
                              ) : (
                                <>
                                  <ImageIcon className="h-4 w-4 text-primary shrink-0" />
                                  <span className="font-mono">ภาพประกอบ (รอแนบไฟล์): {objId}</span>
                                </>
                              )}
                              <span className="ml-auto text-xxs bg-muted text-muted-foreground px-1.5 py-0.5 rounded">
                                รอแนบไฟล์
                              </span>
                            </div>
                          );
                        })}
                      </div>
                    )}

                    {/* Choices rendering */}
                    {choicesData && (
                      <div className="mt-3 space-y-2">
                        {Array.isArray(choicesData) ? (
                          // Array format
                          choicesData.map((choice, cIdx) => {
                            let labelKey = "";
                            let cleanChoice = choice;
                            const match = choice.match(/^\s*([a-eA-E])\s*[\.\)]\s*(.*)/);
                            if (match) {
                              labelKey = match[1]! + ".";
                              cleanChoice = match[2]!;
                            } else {
                              // Auto label keys
                              labelKey = String.fromCharCode(65 + cIdx) + ".";
                            }

                            const isCorrect = showAnswers && checkChoiceCorrectness(q.correct_answer, choice);

                            return (
                              <div 
                                key={cIdx} 
                                className={cn(
                                  "flex items-center gap-2 p-2 rounded-lg text-xs transition-colors border",
                                  isCorrect 
                                    ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-500 font-medium" 
                                    : "border-transparent"
                                )}
                              >
                                <span className="w-5 h-5 flex items-center justify-center shrink-0 border rounded-full text-xxs select-none opacity-60">
                                  {labelKey.replace(".", "")}
                                </span>
                                <span className="flex-1">{cleanChoice}</span>
                                {isCorrect && (
                                  <span className="text-xxs bg-emerald-500/20 text-emerald-600 px-2 py-0.5 rounded flex items-center gap-1">
                                    <Check className="h-3 w-3" /> เฉลย
                                  </span>
                                )}
                              </div>
                            );
                          })
                        ) : (
                          // Dictionary format
                          Object.entries(choicesData).map(([key, choiceText], cIdx) => {
                            const isCorrect = showAnswers && checkChoiceCorrectness(q.correct_answer, choiceText, key);

                            return (
                              <div 
                                key={cIdx} 
                                className={cn(
                                  "flex items-center gap-2 p-2 rounded-lg text-xs transition-colors border",
                                  isCorrect 
                                    ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-500 font-medium" 
                                    : "border-transparent"
                                )}
                              >
                                <span className="w-5 h-5 flex items-center justify-center shrink-0 border rounded-full text-xxs select-none opacity-60">
                                  {key}
                                </span>
                                <span className="flex-1">{choiceText}</span>
                                {isCorrect && (
                                  <span className="text-xxs bg-emerald-500/20 text-emerald-600 px-2 py-0.5 rounded flex items-center gap-1">
                                    <Check className="h-3 w-3" /> เฉลย
                                  </span>
                                )}
                              </div>
                            );
                          })
                        )}
                      </div>
                    )}

                    {/* Question details (Bloom / Difficulty for preview review) */}
                    {showAnswers && (q.bloom_level || q.difficulty_level) && (
                      <div className="flex gap-2 mt-4 pt-2 border-t border-dashed border-border text-xxs opacity-70">
                        {q.bloom_level && (
                          <span className="bg-muted text-muted-foreground px-2 py-0.5 rounded capitalize">
                            พุทธิพิสัย: {q.bloom_level}
                          </span>
                        )}
                        {q.difficulty_level && (
                          <span className="bg-muted text-muted-foreground px-2 py-0.5 rounded capitalize">
                            ความยาก: {q.difficulty_level}
                          </span>
                        )}
                        {q.correct_answer && !choicesData && (
                          <span className="text-emerald-500 font-semibold ml-auto">
                            เฉลย: {q.correct_answer}
                          </span>
                        )}
                      </div>
                    )}
                  </div>
              );
            };

            // Render groups — part header before each group that has part info.
            // When no question carries part info, render flat (legacy behavior).
            if (!hasAnyPart) {
              return (
                <div className={cn(
                  "grid gap-6",
                  twoColumns ? "grid-cols-1 md:grid-cols-2" : "grid-cols-1"
                )}>
                  {groups.flatMap((g) => g.items.map(renderQuestion))}
                </div>
              );
            }
            return (
              <div className="flex flex-col gap-6">
                {groups.map((g, gIdx) => (
                  <div key={gIdx} className="flex flex-col gap-4">
                    {g.partNo != null && (
                      <div className="pt-2">
                        <h3 className="text-base md:text-lg font-bold text-foreground">
                          {g.partTitle || `Part ${g.partNo}`}
                          {g.partInstr && (
                            <span className="text-muted-foreground font-medium"> : {g.partInstr}</span>
                          )}
                        </h3>
                        <div className="mt-1 h-px bg-border" />
                      </div>
                    )}
                    <div className={cn(
                      "grid gap-6",
                      twoColumns ? "grid-cols-1 md:grid-cols-2" : "grid-cols-1"
                    )}>
                      {g.items.map(renderQuestion)}
                    </div>
                  </div>
                ))}
              </div>
            );
          })()}
        </div>
      </div>
    </div>
  );
}
