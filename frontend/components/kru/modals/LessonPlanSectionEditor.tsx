"use client";

import React, { useState } from "react";
import { Loader2, Save, CheckCircle2 } from "lucide-react";

/**
 * HITL lesson-plan section editor (P4.3).
 *
 * Renders the structured sections (Decision B1) from lesson_plans.sections as
 * editable boxes — one per section (ส่วนหัว / วัตถุประสงค์ / กิจกรรม /
 * การประเมิน / สื่อ ฯลฯ). Teachers edit box-by-box, then:
 *   - "บันทึกการแก้ไข"  → onSaveSections(sections) (PUT /lesson-plans/{id})
 *   - "ผ่านการตรวจสอบ" → onFinalize()              (finalize-review → verified)
 */
const SECTION_LABELS: Record<string, string> = {
  header: "ส่วนหัว",
  objectives: "วัตถุประสงค์",
  activities: "กิจกรรมการเรียนรู้",
  assessment: "การประเมิน",
  resources: "สื่อ/แหล่งเรียนรู้",
  timeline: "กำหนดเวลา",
  introduction: "บทนำ",
  conclusion: "สรุป",
  homework: "การบ้าน",
  differentiation: "การจัดการเรียนรู้ที่แตกต่าง",
};

interface LessonPlanSectionEditorProps {
  sections: any[];
  saving: boolean;
  onSaveSections: (sections: any[]) => Promise<void>;
  onFinalize: () => Promise<void>;
}

export const LessonPlanSectionEditor: React.FC<LessonPlanSectionEditorProps> = ({
  sections,
  saving,
  onSaveSections,
  onFinalize,
}) => {
  const [draft, setDraft] = useState<any[]>(() =>
    sections.map((s, i) => ({ ...s, _idx: i, content: s.content_markdown || "" }))
  );
  const [savingLocal, setSavingLocal] = useState(false);

  const isBusy = saving || savingLocal;

  const updateSection = (idx: number, content: string) => {
    setDraft((prev) => prev.map((s, i) => (i === idx ? { ...s, content } : s)));
  };

  const handleSave = async () => {
    setSavingLocal(true);
    try {
      const normalized = draft.map((s) => ({
        section_key: s.section_key,
        section_type: s.section_type || s.section_key,
        title: s.title,
        content_markdown: s.content,
        order: s.order,
      }));
      await onSaveSections(normalized);
    } finally {
      setSavingLocal(false);
    }
  };

  if (!sections || sections.length === 0) {
    return (
      <div className="text-xs text-muted-foreground bg-muted/40 border border-border rounded-lg px-3 py-2">
        ยังไม่มีโครงสร้าง section ที่สกัดได้ — ใช้ปุ่ม "สกัดข้อมูลใหม่" ก่อน หรือบันทึกผ่านช่องข้อมูลเดิม
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <p className="text-xs font-bold text-muted-foreground uppercase tracking-wider">
        🧱 ส่วนประกอบแผน (แก้ไขทีละกล่องได้)
      </p>
      {draft.map((s, idx) => (
        <div key={s._idx ?? idx} className="border border-border rounded-xl p-3 space-y-1.5">
          <div className="flex items-center justify-between">
            <p className="text-xs font-semibold text-foreground">
              {SECTION_LABELS[s.section_key] || s.section_key} · {s.title || "—"}
            </p>
            <span className="text-[10px] text-muted-foreground">#{s.order ?? idx + 1}</span>
          </div>
          <textarea
            value={s.content}
            onChange={(e) => updateSection(idx, e.target.value)}
            rows={Math.min(8, Math.max(3, Math.ceil((s.content || "").length / 120)))}
            className="w-full border border-input rounded-lg px-2 py-1.5 text-xs bg-background text-foreground font-mono leading-relaxed"
          />
        </div>
      ))}

      <div className="flex flex-wrap items-center gap-2">
        <button
          onClick={handleSave}
          disabled={isBusy}
          className="inline-flex items-center gap-1.5 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white text-sm font-medium px-4 py-2 rounded-lg"
        >
          {isBusy ? <Loader2 className="w-4 h-4 animate-spin" /> : <Save className="w-4 h-4" />}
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

export default LessonPlanSectionEditor;
