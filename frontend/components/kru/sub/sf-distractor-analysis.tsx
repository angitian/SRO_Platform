"use client";

import { useState, useEffect } from "react";
import { AlertTriangle, CheckCircle2, Loader2 } from "lucide-react";
import { kruApi } from "@/lib/kru-api";
import { FilterContext } from "../analytics-dashboard";
import { SrcBadge } from "../shared";

interface OptionDist {
  key: string;
  label: string;
  count: number;
  pct: number;
  is_correct: boolean;
  flag?: string;
}

interface DistractorItem {
  item_id: string;
  question_no: string;
  question_text: string;
  correct_answer: string;
  total_responses: number;
  options: OptionDist[];
  status_message?: string;
}

interface SfDistractorAnalysisProps {
  courseId?: string;
  filter?: FilterContext | null;
}

export function SfDistractorAnalysis({ courseId = "", filter }: SfDistractorAnalysisProps) {
  const [items, setItems] = useState<DistractorItem[]>([]);
  const [loading, setLoading] = useState(() => !!courseId);
  const [hasResponses, setHasResponses] = useState(true);

  useEffect(() => {
    if (!courseId) return;
    let cancelled = false;
    setLoading(true);
    kruApi.getDistractorAnalysis(courseId, filter?.exams)
      .then((res) => {
        if (!cancelled) {
          const list = (res as any)?.data?.items || [];
          setItems(list);
          setHasResponses((res as any)?.data?.has_student_responses !== false);
        }
      })
      .catch((err) => {
        console.error("Error loading distractor analysis:", err);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => { cancelled = true; };
  }, [courseId, filter?.exams, filter?.refreshKey]);

  const isMockData = (items.length === 0 || !hasResponses) && !loading;

  return (
    <div className="bg-card border border-border rounded-2xl p-5 shadow-sm space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between flex-wrap gap-2">
        <div>
          <p className="text-sm font-bold text-foreground">🎭 วิเคราะห์ตัวลวง (Distractor Analysis — MC Items)</p>
          <p className="text-xs text-muted-foreground mt-0.5">การเลือกคำตอบรายตัวเลือก ( Multiple Choice) และประสิทธิภาพของตัวลวง</p>
        </div>
        <SrcBadge type="db" />
      </div>

      {isMockData ? (
        <div className="bg-muted/30 border border-dashed border-border rounded-2xl p-6 text-center space-y-2.5">
          <p className="text-sm font-bold text-foreground">🎭 ยังไม่พบข้อมูลวิเคราะห์ตัวลวงข้อสอบ</p>
          <p className="text-xs text-muted-foreground leading-relaxed max-w-md mx-auto">
            กรุณาอัปโหลดสแกนคำตอบรายข้อเพื่อเปิดใช้งานการวิเคราะห์คุณภาพตัวเลือกและประสิทธิผลของตัวลวง (Distractor Analysis)
          </p>
        </div>
      ) : (
        <>
          {!hasResponses && (
            <div className="bg-muted/30 border border-border rounded-xl p-3 text-xs text-muted-foreground mb-2">
              🎭 <strong>แสดงรายการข้อสอบจากชุดที่สกัดแล้ว:</strong> ขณะนี้ยังไม่มีข้อมูลการเลือกช้อยส์ตอบรายข้อของนักเรียน (ระบบจึงยังไม่พบนับคะแนนเปอร์เซ็นต์ตัวลวง)
            </div>
          )}
          {loading && (
            <div className="py-10 flex flex-col items-center justify-center text-muted-foreground gap-2">
              <Loader2 className="w-6 h-6 animate-spin text-indigo-500" />
              <p className="text-xs">กำลังวิเคราะห์ข้อมูลตัวลวงข้อสอบ...</p>
            </div>
          )}

          {!loading && items.length === 0 && (
            <div className="py-8 text-center text-muted-foreground text-sm">
              ไม่มีข้อมูลการวิเคราะห์ตัวลวงข้อสอบ
            </div>
          )}

          {!loading && (
            <div className="space-y-4">
          {items.map((item) => (
            <div key={item.item_id} className="border border-border rounded-xl p-4 bg-muted/20 hover:bg-card transition-all">
              <div className="flex items-start justify-between gap-3 mb-3">
                <div>
                  <span className="font-bold text-indigo-700 dark:text-indigo-400 mr-2">{item.question_no}</span>
                  <span className="font-medium text-foreground text-sm">{item.question_text}</span>
                </div>
                <div className="flex items-center gap-2 shrink-0">
                  <span className="text-xs font-bold text-emerald-700 dark:text-emerald-400 bg-emerald-100 dark:bg-emerald-950/60 px-2.5 py-1 rounded-full flex items-center gap-1">
                    <CheckCircle2 className="w-3.5 h-3.5" /> เฉลย: {item.correct_answer}
                  </span>
                  <span className="text-xs text-muted-foreground font-mono">({item.total_responses} คน)</span>
                </div>
              </div>

              {/* Option bars */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 mb-3">
                {item.options.map((opt) => (
                  <div
                    key={opt.key}
                    className={`p-2.5 rounded-xl border text-xs transition-all ${
                      opt.is_correct
                        ? "bg-emerald-50/80 dark:bg-emerald-950/40 border-emerald-300 dark:border-emerald-800 font-semibold"
                        : opt.flag === "weak_distractor"
                        ? "bg-amber-50/60 dark:bg-amber-950/30 border-amber-200 dark:border-amber-800"
                        : "bg-card border-border"
                    }`}
                  >
                    <div className="flex justify-between items-center mb-1">
                      <span className="font-bold text-foreground">
                        {opt.key}. {opt.label}
                      </span>
                      <span className="font-mono text-muted-foreground">
                        {opt.count} คน ({opt.pct}%)
                      </span>
                    </div>
                    <div className="w-full bg-muted rounded-full h-1.5 overflow-hidden">
                      <div
                        className={`h-full rounded-full transition-all ${
                          opt.is_correct
                            ? "bg-emerald-500"
                            : opt.flag === "weak_distractor"
                            ? "bg-amber-400"
                            : "bg-muted-foreground/50"
                        }`}
                        style={{ width: `${Math.min(100, Math.max(2, opt.pct))}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>

              {/* Distractor efficiency alert */}
              {item.status_message && (
                <div className="flex items-center gap-2 text-xs text-amber-700 dark:text-amber-400 bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 rounded-lg p-2">
                  <AlertTriangle className="w-3.5 h-3.5 text-amber-600 dark:text-amber-400 shrink-0" />
                  <span>{item.status_message}</span>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
      </>
      )}
    </div>
  );
}
