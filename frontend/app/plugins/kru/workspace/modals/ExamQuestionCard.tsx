"use client";

import React, { useState } from "react";

export interface ExamQuestionCardProps {
  item: any;
  idx: number;
  /** Document id used to build image asset URLs (P13-followup). */
  documentId?: string;
  updateItem: (idx: number, field: string, val: any) => void;
  setEditedItems: React.Dispatch<React.SetStateAction<any[]>>;
  duplicateQuestion: (idx: number) => void;
  deleteQuestion: (idx: number) => void;
  insertQuestionAfter: (afterIdx: number) => void;
  detailMicroSkills: string[];
  detailCoverage: any;
}

/**
 * Build a proxied image URL for an asset path returned by the backend.
 *
 * Backend stores paths like ``uploads/images/<doc8>-<hash12>.webp``; the
 * frontend serves them through the Next.js proxy at
 * ``/api/v1/kru/documents/<docId>/assets/<basename>`` so cookie auth + CSP
 * ``img-src 'self'`` work without any special handling.
 */
function buildAssetUrl(documentId: string | undefined, rawPath: string): string | null {
  if (!documentId || !rawPath) return null;
  // Extract basename defensively (handles both forward slashes and Windows
  // backslashes that may sneak in from the backend).
  const basename = rawPath.split(/[\\/]/).pop();
  if (!basename) return null;
  return `/api/v1/kru/documents/${documentId}/assets/${basename}`;
}

export function ExamQuestionCard(props: ExamQuestionCardProps) {
  const {
    item,
    idx,
    documentId,
    updateItem,
    setEditedItems,
    duplicateQuestion,
    deleteQuestion,
    insertQuestionAfter,
    detailMicroSkills,
    detailCoverage,
  } = props;

  // P13-followup: collect all image URLs for this item (parent_image_url +
  // images[]). Dedup while preserving order.
  const imageUrls: string[] = (() => {
    const raws: string[] = [];
    if (Array.isArray(item.images)) raws.push(...item.images);
    if (item.parent_image_url) raws.push(item.parent_image_url);
    const urls: string[] = [];
    const seen = new Set<string>();
    for (const r of raws) {
      const u = buildAssetUrl(documentId, r);
      if (u && !seen.has(u)) { seen.add(u); urls.push(u); }
    }
    return urls;
  })();
  const [lightboxOpen, setLightboxOpen] = useState(false);

  const qType = (item.question_type || "").toLowerCase();
  const typeBadgeClass =
    qType === "multiple_choice" ? "bg-blue-100 dark:bg-blue-950 text-blue-700 dark:text-blue-300" :
    qType === "short_answer" ? "bg-purple-100 dark:bg-purple-950 text-purple-700 dark:text-purple-300" :
    qType === "essay" ? "bg-amber-100 dark:bg-amber-950 text-amber-700 dark:text-amber-300" :
    "bg-muted text-muted-foreground";
  const typeLabel =
    qType === "multiple_choice" ? "ปรนัย" :
    qType === "short_answer" ? "เติมคำ" :
    qType === "essay" ? "อัตนัย" :
    qType === "true_false" ? "ถูก/ผิด" : "ไม่ระบุ";

  return (
    <>
      <div className="bg-muted/30 border border-border rounded-xl p-4">
        {/* ── Card Header ── */}
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-2">
            <span className="text-xs font-bold text-muted-foreground">ข้อ {idx + 1}</span>
            {item.part_no != null && (
              <span
                className="px-1.5 py-0.5 rounded text-xxs font-medium bg-violet-100 dark:bg-violet-950 text-violet-700 dark:text-violet-300"
                title={item.part_instruction || undefined}
              >
                {item.part_title || `Part ${item.part_no}`}
              </span>
            )}
          </div>
          <div className="flex items-center gap-2">
            <span className={`px-2 py-0.5 rounded text-xs font-medium ${typeBadgeClass}`}>
              {typeLabel}
            </span>
            {/* P13-followup: real image thumbnails (replaces the placeholder). */}
            {imageUrls.length > 0 ? (
              <span
                className="text-xs text-indigo-600 dark:text-indigo-400 flex items-center gap-1 cursor-pointer hover:underline"
                title="ดูภาพต้นฉบับ"
                onClick={() => setLightboxOpen(true)}
              >
                🖼️ ดูภาพต้นฉบับ ({imageUrls.length})
              </span>
            ) : (
              <span
                className="text-xs text-muted-foreground flex items-center gap-1 opacity-50"
                title="ไม่มีรูปประกอบสำหรับข้อนี้"
              >
                🖼️ ไม่มีรูป
              </span>
            )}
            {/* Duplicate */}
            <button
              onClick={() => duplicateQuestion(idx)}
              className="p-1 rounded-md text-muted-foreground hover:text-blue-600 hover:bg-blue-50 dark:hover:bg-blue-950/40 transition-colors"
              title="คัดลอกข้อนี้"
            >
              📋
            </button>
            {/* Delete */}
            <button
              onClick={() => {
                if (confirm(`ลบข้อ ${idx + 1}? การกระทำนี้ไม่สามารถย้อนกลับได้`)) {
                  deleteQuestion(idx);
                }
              }}
              className="p-1 rounded-md text-muted-foreground hover:text-red-600 hover:bg-red-50 dark:hover:bg-red-950/40 transition-colors"
              title="ลบข้อนี้"
            >
              🗑️
            </button>
          </div>
        </div>

        {/* ── Card Body ── */}
        <div className="grid grid-cols-12 gap-4">
          {/* Left Column - Content Area (55%) */}
          <div className="col-span-7 space-y-3">
            <textarea
              value={item.question_text || ""}
              onChange={(e) => updateItem(idx, "question_text", e.target.value)}
              className="w-full border border-input bg-background text-foreground rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400"
              placeholder="โจทย์คำถาม"
              rows={3}
            />
            {/* P13-followup: image thumbnails from the original DOCX. */}
            {imageUrls.length > 0 && (
              <div className="flex flex-wrap gap-2">
                {imageUrls.map((url, i) => (
                  <button
                    key={i}
                    type="button"
                    onClick={() => setLightboxOpen(true)}
                    className="relative w-20 h-20 rounded-lg overflow-hidden border border-border hover:border-indigo-400 transition-colors"
                    title="คลิกเพื่อดูภาพใหญ่"
                  >
                    {/* eslint-disable-next-line @next/next/no-img-element */}
                    <img
                      src={url}
                      alt={`ภาพประกอบข้อ ${idx + 1}-${i + 1}`}
                      className="w-full h-full object-cover"
                      loading="lazy"
                    />
                  </button>
                ))}
              </div>
            )}
            {((item.question_type || "").toLowerCase() === "multiple_choice" || (item.question_type || "").toLowerCase() === "true_false") && item.choices && typeof item.choices === "object" && Object.keys(item.choices).length > 0 && (
              <div className="space-y-1">
                {Object.entries(item.choices).map(([key, val]) => (
                  <div
                    key={key}
                    className={`flex items-center gap-2 px-2 py-1 rounded text-xs border ${
                      item.correct_answer === key
                        ? "bg-green-50 dark:bg-green-950/40 border-green-200 dark:border-green-800 text-green-700 dark:text-green-300 font-semibold"
                        : "bg-card border-border text-muted-foreground"
                    }`}
                  >
                    <span className="font-bold shrink-0 w-5">{key}.</span>
                    <input
                      type="text"
                      value={val as string}
                      onChange={(e) => updateItem(idx, "choices", { ...item.choices, [key]: e.target.value })}
                      className="flex-1 bg-transparent border-none outline-none text-xs"
                    />
                    {item.correct_answer === key && (
                      <span className="text-green-600 shrink-0">✓</span>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
          {/* Right Column - Analysis Settings (45%) */}
          <div className="col-span-5 space-y-3">
            <div>
              <label className="block text-xs text-muted-foreground mb-1">ลักษณะข้อสอบ{item.question_type && <span className="ml-1 px-1 py-0.5 rounded text-3xs bg-violet-100 dark:bg-violet-950 text-violet-600 dark:text-violet-400 font-medium">🤖 AI</span>}</label>
              <select
                value={item.question_type || "multiple_choice"}
                onChange={(e) => {
                  const newType = e.target.value;
                  const updates: any = { question_type: newType };
                  if (newType === "multiple_choice") {
                    const existingKeys = Object.keys(item.choices || {});
                    const isCompatible = existingKeys.length > 0 && existingKeys.every(k => /^[A-Za-z]$/.test(k));
                    if (!isCompatible) updates.choices = { A: "", B: "", C: "", D: "" };
                  } else if (newType === "true_false") {
                    updates.choices = { ถูก: "ถูก", ผิด: "ผิด" };
                  } else {
                    updates.choices = {};
                  }
                  setEditedItems(prev => prev.map((it, i) => i === idx ? { ...it, ...updates } : it));
                }}
                className="w-full border border-input bg-background text-foreground rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400"
              >
                <option value="multiple_choice">ปรนัย (MCQ)</option>
                <option value="short_answer">เติมคำ/ตอบสั้น</option>
                <option value="essay">แสดงวิธีทำ/อัตนัย</option>
                <option value="true_false">ถูก/ผิด</option>
              </select>
            </div>
            <div>
              <label className="block text-xs text-muted-foreground mb-1">คะแนนเต็ม</label>
              <input
                type="number"
                value={item.max_score ?? 1}
                onChange={(e) => updateItem(idx, "max_score", parseFloat(e.target.value) || 1)}
                className="w-full border border-input bg-background text-foreground rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400"
              />
            </div>
            <div>
              <label className="block text-xs text-muted-foreground mb-1">🧠 ระดับทางปัญญา (Bloom's){item.bloom_level && <span className="ml-1 px-1 py-0.5 rounded text-3xs bg-violet-100 dark:bg-violet-950 text-violet-600 dark:text-violet-400 font-medium">🤖 AI</span>}</label>
              <select
                value={item.bloom_level || ""}
                onChange={(e) => updateItem(idx, "bloom_level", e.target.value)}
                className="w-full border border-input bg-background text-foreground rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-violet-400"
              >
                <option value="">— เลือก —</option>
                <option value="remember">จำ (Remember)</option>
                <option value="understand">เข้าใจ (Understand)</option>
                <option value="apply">ประยุกต์ (Apply)</option>
                <option value="analyze">วิเคราะห์ (Analyze)</option>
                <option value="evaluate">ประเมิน (Evaluate)</option>
                <option value="create">สร้างสรรค์ (Create)</option>
              </select>
            </div>
            <div>
              <label className="block text-xs text-muted-foreground mb-1">🔬 ทักษะย่อย (Domain Skills){(item.language_skills?.length > 0) && <span className="ml-1 px-1 py-0.5 rounded text-3xs bg-indigo-100 dark:bg-indigo-950 text-indigo-600 dark:text-indigo-400 font-medium">🤖 แนะนำ</span>}</label>
              <div className="flex flex-wrap gap-1">
                {detailMicroSkills.map((skill) => {
                  const selected: string[] = item.language_skills || [];
                  const isSelected = selected.includes(skill);
                  return (
                    <button
                      key={skill}
                      onClick={() => {
                        const current = item.language_skills || [];
                        updateItem(idx, "language_skills", isSelected
                          ? current.filter((s: string) => s !== skill)
                          : [...current, skill]);
                      }}
                      className={`px-2 py-1 rounded-full text-xxs font-medium transition-all ${
                        isSelected
                          ? "bg-indigo-500 text-white shadow-sm"
                          : "bg-muted hover:bg-accent text-muted-foreground"
                      }`}
                    >
                      {skill}
                    </button>
                  );
                })}
              </div>
            </div>
            <div>
              <label className="block text-xs text-muted-foreground mb-1">📊 ระดับความยาก{item.difficulty_level && <span className="ml-1 px-1 py-0.5 rounded text-3xs bg-violet-100 dark:bg-violet-950 text-violet-600 dark:text-violet-400 font-medium">🤖 AI</span>}</label>
              <div className="flex gap-1.5">
                {[
                  { val: "easy", label: "ง่าย", color: "bg-green-500" },
                  { val: "medium", label: "ปานกลาง", color: "bg-amber-500" },
                  { val: "hard", label: "ยาก", color: "bg-red-500" },
                ].map((lvl) => (
                  <button
                    key={lvl.val}
                    onClick={() => updateItem(idx, "difficulty_level", lvl.val)}
                    className={`flex-1 px-2 py-1.5 rounded-lg text-xs font-medium transition-all ${
                      (item.difficulty_level || "") === lvl.val
                        ? `${lvl.color} text-white shadow-md`
                        : "bg-muted hover:bg-accent text-muted-foreground"
                    }`}
                  >
                    {lvl.label}
                  </button>
                ))}
              </div>
            </div>
            <div>
              <label className="block text-xs text-muted-foreground mb-1">ตัวชี้วัดจากแผน{(item.suggested_indicators?.length > 0) && <span className="ml-1 px-1 py-0.5 rounded text-3xs bg-violet-100 dark:bg-violet-950 text-violet-600 dark:text-violet-400 font-medium">🤖 AI</span>}</label>
              <div className="border rounded-lg px-2 py-1.5 text-xs bg-card">
                {detailCoverage?.indicators?.length > 0 ? (
                  <div className="space-y-1">
                    {detailCoverage.indicators.map((ind: any, ti: number) => (
                      <label key={ti} className="flex items-start gap-2 text-xs py-1 hover:bg-muted/30 rounded px-1 cursor-pointer">
                        <input
                          type="checkbox"
                          checked={
                            (item.suggested_indicators || []).includes(ind.id) ||
                            (item.suggested_indicators || []).includes(ind.indicator_group_id) ||
                            (item.suggested_indicators || []).includes(ind.indicator_number)
                          }
                          onChange={(e) => {
                            const current = item.suggested_indicators || [];
                            const targetId = ind.id || ind.indicator_group_id || ind.indicator_number;
                            if (e.target.checked) {
                              updateItem(idx, "suggested_indicators", [...current, targetId]);
                            } else {
                              updateItem(idx, "suggested_indicators", current.filter((x: string) =>
                                x !== ind.id && x !== ind.indicator_group_id && x !== ind.indicator_number
                              ));
                            }
                          }}
                          className="text-indigo-600 mt-0.5"
                        />
                        <span className="text-foreground">
                          <strong>
                            {ind.standard_code || ""} {ind.grade || ""}/{ind.indicator_number}:
                          </strong>{" "}
                          {ind.indicator_description}
                        </span>
                      </label>
                    ))}
                  </div>
                ) : (
                  <span className="text-muted-foreground">ไม่มีตัวชี้วัดจากแผน</span>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* ── Inline Insert Button — ใต้การ์ดข้อนี้ ── */}
      <div className="flex justify-center py-1">
        <button
          onClick={() => insertQuestionAfter(idx)}
          className="w-full max-w-md py-1.5 border border-dashed border-muted-foreground/30 hover:border-blue-400 dark:hover:border-blue-500 text-muted-foreground hover:text-blue-600 dark:hover:text-blue-400 rounded-lg text-xs font-medium transition-all hover:bg-blue-50/50 dark:hover:bg-blue-950/30 flex items-center justify-center gap-1.5 opacity-60 hover:opacity-100"
        >
          <span className="text-sm">➕</span>
          แทรกข้อต่อจากข้อ {idx + 1}
        </button>
      </div>

      {/* P13-followup: image lightbox */}
      {lightboxOpen && imageUrls.length > 0 && (
        <div
          className="fixed inset-0 bg-black/70 backdrop-blur-sm z-50 flex items-center justify-center p-4"
          onClick={() => setLightboxOpen(false)}
        >
          <div
            className="bg-card rounded-2xl shadow-2xl w-full max-w-3xl mx-4 max-h-[90vh] overflow-hidden flex flex-col"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="p-4 border-b border-border flex items-center justify-between">
              <h3 className="text-sm font-bold text-foreground">
                🖼️ ภาพต้นฉบับข้อ {idx + 1}
              </h3>
              <button
                onClick={() => setLightboxOpen(false)}
                className="text-muted-foreground hover:text-foreground"
                aria-label="ปิด"
              >
                ✕
              </button>
            </div>
            <div className="p-4 overflow-auto flex flex-wrap gap-4 justify-center">
              {imageUrls.map((url, i) => (
                /* eslint-disable-next-line @next/next/no-img-element */
                <img
                  key={i}
                  src={url}
                  alt={`ภาพประกอบข้อ ${idx + 1}-${i + 1}`}
                  className="max-w-full max-h-[70vh] rounded-lg border border-border object-contain"
                />
              ))}
            </div>
          </div>
        </div>
      )}
    </>
  );
}
