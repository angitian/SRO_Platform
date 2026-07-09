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
  HelpCircle,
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
}

interface ExamSheetRendererProps {
  initialQuestions: Question[];
  examName?: string;
  commonChoices?: Record<string, string[] | Record<string, string>> | null;
}

export function ExamSheetRenderer({ 
  initialQuestions, 
  examName = "Exam Sheet", 
  commonChoices = null 
}: ExamSheetRendererProps) {
  const [questions, setQuestions] = useState<Question[]>([]);
  const [showAnswers, setShowAnswers] = useState(false);
  const [darkSheet, setDarkSheet] = useState(false);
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
      [shuffled[i], shuffled[j]] = [shuffled[j], shuffled[i]];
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
          [arr[i], arr[j]] = [arr[j], arr[i]];
        }
        newQ.choices = arr;
      } else if (typeof qChoices === "object") {
        const keys = Object.keys(qChoices);
        const values = Object.values(qChoices);
        // Shuffle values
        for (let i = values.length - 1; i > 0; i--) {
          const j = Math.floor(Math.random() * (i + 1));
          [values[i], values[j]] = [values[j], values[i]];
        }
        // Re-assign values to keys
        const newObj: Record<string, string> = {};
        keys.forEach((key, idx) => {
          newObj[key] = values[idx];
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
      <div className="w-full lg:w-80 flex flex-col gap-4 shrink-0 bg-slate-900 text-slate-100 p-5 rounded-xl border border-slate-800 shadow-2xl">
        <div className="flex items-center gap-2 pb-3 border-b border-slate-800">
          <Sliders className="h-5 w-5 text-indigo-400" />
          <h3 className="font-bold text-sm uppercase tracking-wider text-slate-200">Layout Controls</h3>
        </div>

        {/* Buttons */}
        <div className="flex flex-col gap-2 mt-2">
          <Button 
            variant="secondary" 
            size="sm" 
            className="w-full justify-start gap-2 bg-slate-800 hover:bg-slate-700 text-slate-200"
            onClick={handleShuffleQuestions}
            disabled={questions.length === 0}
          >
            <Shuffle className="h-4 w-4 text-indigo-400" />
            Shuffle Questions
          </Button>
          <Button 
            variant="secondary" 
            size="sm" 
            className="w-full justify-start gap-2 bg-slate-800 hover:bg-slate-700 text-slate-200"
            onClick={handleShuffleChoices}
            disabled={questions.length === 0}
          >
            <RefreshCw className="h-4 w-4 text-indigo-400" />
            Shuffle Choices
          </Button>
          <Button 
            variant="ghost" 
            size="sm" 
            className="w-full justify-start gap-2 hover:bg-slate-800 text-slate-400 hover:text-slate-200"
            onClick={handleReset}
            disabled={questions.length === 0}
          >
            Reset Layout
          </Button>
        </div>

        {/* Switches */}
        <div className="flex flex-col gap-4 mt-4 pt-4 border-t border-slate-800">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-slate-300">Show Correct Answers</span>
            <Switch 
              checked={showAnswers} 
              onCheckedChange={setShowAnswers}
            />
          </div>
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-slate-300">Dark Layout Sheet</span>
            <Switch 
              checked={darkSheet} 
              onCheckedChange={setDarkSheet}
            />
          </div>
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-slate-300">Two-Column Layout</span>
            <Switch 
              checked={twoColumns} 
              onCheckedChange={setTwoColumns}
            />
          </div>
        </div>

        {/* Info Box */}
        <div className="mt-auto pt-4 border-t border-slate-800 text-[11px] text-slate-500 leading-relaxed">
          <div className="flex items-center gap-1.5 mb-1 text-slate-400">
            <Sparkles className="h-3 w-3 text-amber-500" />
            <span>SRO Exam Renderer V2 (MVP)</span>
          </div>
          <p>แสดงตัวอย่างกระดาษข้อสอบจากการวิเคราะห์ภาพเชิงพื้นที่ โดยรูปภาพและสมการที่ยังไม่ได้สกัดจริงจะแสดงเป็นกล่องสัญลักษณ์ Placeholder เพื่อรอการแนบไฟล์ในภายหลัง</p>
        </div>
      </div>

      {/* Main Sheet Canvas */}
      <div 
        className={cn(
          "flex-1 p-4 rounded-xl border overflow-y-auto max-h-[85vh] flex justify-center items-start transition-colors duration-300",
          darkSheet 
            ? "bg-slate-950 border-slate-800" 
            : "bg-slate-100 border-slate-200"
        )}
      >
        <div 
          className={cn(
            "w-full max-w-[800px] min-h-[70vh] p-8 md:p-12 rounded shadow-2xl border transition-all duration-300",
            darkSheet 
              ? "bg-slate-900 text-slate-100 border-slate-800" 
              : "bg-white text-slate-900 border-slate-200"
          )}
        >
          {/* Header */}
          <div className={cn(
            "text-center pb-6 mb-8 border-b",
            darkSheet ? "border-slate-800" : "border-slate-200"
          )}>
            <h1 className="text-xl md:text-2xl font-bold tracking-tight mb-2 uppercase">
              {examName.replace(/\.(pdf|json|docx)$/i, "")}
            </h1>
            <p className={cn("text-xs tracking-widest uppercase", darkSheet ? "text-slate-400" : "text-slate-500")}>
              Reconstructed Exam Sheet Template
            </p>
            <div className={cn(
              "grid grid-cols-3 gap-2 mt-4 text-[11px] font-medium py-2 px-4 rounded border",
              darkSheet 
                ? "bg-slate-950/40 border-slate-800/80 text-slate-400" 
                : "bg-slate-50 border-slate-100 text-slate-500"
            )}>
              <div>TOTAL ITEMS: {questions.length} Items</div>
              <div>SUBJECT AREA: English / general</div>
              <div>LIMIT TIME: 60 Mins</div>
            </div>
          </div>

          {/* Empty State */}
          {questions.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-20 text-center gap-3">
              <FileText className="h-16 w-16 text-muted-foreground/30 animate-pulse" />
              <div>
                <h4 className="font-semibold text-lg">No Exam Content Loaded</h4>
                <p className="text-sm text-muted-foreground mt-1">Please process a document first to preview the questions.</p>
              </div>
            </div>
          ) : (
            /* Questions Grid */
            <div className={cn(
              "grid gap-6",
              twoColumns ? "grid-cols-1 md:grid-cols-2" : "grid-cols-1"
            )}>
              {questions.map((q, idx) => {
                const qNumber = q.question_number || q.question_no || (idx + 1);
                const qBody = q.question_body || q.question_text || "";
                const qType = q.question_type_v2 || q.question_type || "MULTIPLE_CHOICE";
                
                // Resolve choices
                let choicesData = q.choices || q.options || null;
                if (!choicesData && q.choices_reference && commonChoices && commonChoices[q.choices_reference]) {
                  choicesData = commonChoices[q.choices_reference];
                }

                // Render specific layout blocks
                return (
                  <div 
                    key={idx} 
                    className={cn(
                      "p-4 rounded-lg border transition-all duration-200",
                      darkSheet 
                        ? "border-slate-800/50 hover:bg-slate-800/20" 
                        : "border-slate-100 hover:bg-slate-50/50"
                    )}
                  >
                    {/* Question Header */}
                    <div className="flex items-start gap-2 mb-3">
                      <span className="font-bold text-primary shrink-0 select-none">{qNumber}.</span>
                      <div className="font-medium text-sm leading-relaxed">
                        {formatQuestionText(qBody)}
                      </div>
                    </div>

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

                          return (
                            <div 
                              key={oIdx} 
                              className={cn(
                                "flex items-center gap-3 p-3 rounded-lg border border-dashed text-xs transition-colors",
                                darkSheet 
                                  ? "bg-slate-950/60 border-slate-800 text-slate-400" 
                                  : "bg-slate-50 border-slate-200 text-slate-500"
                              )}
                            >
                              {objType === "equation" ? (
                                <>
                                  <Calculator className="h-4 w-4 text-emerald-500 shrink-0" />
                                  <span className="font-mono">MATH OBJECT PLACEHOLDER: {objId}</span>
                                </>
                              ) : (
                                <>
                                  <ImageIcon className="h-4 w-4 text-indigo-400 shrink-0" />
                                  <span className="font-mono">IMAGE OBJECT PLACEHOLDER: {objId}</span>
                                </>
                              )}
                              <span className="ml-auto text-[10px] bg-slate-800 text-slate-400 px-1.5 py-0.5 rounded">
                                Pending Upload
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
                              labelKey = match[1] + ".";
                              cleanChoice = match[2];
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
                                <span className="w-5 h-5 flex items-center justify-center shrink-0 border rounded-full text-[10px] select-none opacity-60">
                                  {labelKey.replace(".", "")}
                                </span>
                                <span className="flex-1">{cleanChoice}</span>
                                {isCorrect && (
                                  <span className="text-[10px] bg-emerald-500/20 text-emerald-600 px-2 py-0.5 rounded flex items-center gap-1">
                                    <Check className="h-3 w-3" /> Answer Key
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
                                <span className="w-5 h-5 flex items-center justify-center shrink-0 border rounded-full text-[10px] select-none opacity-60">
                                  {key}
                                </span>
                                <span className="flex-1">{choiceText}</span>
                                {isCorrect && (
                                  <span className="text-[10px] bg-emerald-500/20 text-emerald-600 px-2 py-0.5 rounded flex items-center gap-1">
                                    <Check className="h-3 w-3" /> Answer Key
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
                      <div className="flex gap-2 mt-4 pt-2 border-t border-dashed border-slate-700/20 text-[10px] opacity-70">
                        {q.bloom_level && (
                          <span className="bg-slate-800 text-slate-300 px-2 py-0.5 rounded capitalize">
                            Bloom: {q.bloom_level}
                          </span>
                        )}
                        {q.difficulty_level && (
                          <span className="bg-slate-800 text-slate-300 px-2 py-0.5 rounded capitalize">
                            Diff: {q.difficulty_level}
                          </span>
                        )}
                        {q.correct_answer && !choicesData && (
                          <span className="text-emerald-500 font-semibold ml-auto">
                            Correct: {q.correct_answer}
                          </span>
                        )}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
