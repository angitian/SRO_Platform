"use client";

import { useState, useEffect } from "react";
import { GRADE_MAP } from "@/lib/constants/kru-education";
import { type FullScanMetadata } from "@/lib/kru-api";

// ── Types ───────────────────────────────────────────────────────────────────
export interface PreviewFields {
  subject: string;
  grade: string;
  year: string;
  semester: string;
  unitNumber: number | null;
  lessonNumber: number | null;
  unitTitle: string | null;
  lessonTitle: string | null;
}

export interface SmartPreviewPanelProps {
  scannedMeta: FullScanMetadata | null;
  courseFallback: { subject: string; grade: string; year: string; semester: string };
  onChange: (fields: PreviewFields) => void;
  sourceType?: "lesson_plan" | "exam" | "manual";
}

// ── Bilingual Mappings ───────────────────────────────────────────────────────
const BLOOM_LEVELS: Record<string, string> = {
  remember: "Remember (จดจำ)",
  understand: "Understand (ความเข้าใจ)",
  apply: "Apply (การประยุกต์ใช้)",
  analyze: "Analyze (การวิเคราะห์)",
  evaluate: "Evaluate (การประเมิน)",
  create: "Create (การสร้างสรรค์)",
};

const ASSESSMENT_TYPES: Record<string, string> = {
  formative: "Formative (ระหว่างเรียน)",
  summative: "Summative (สรุปผล)",
  diagnostic: "Diagnostic (วินิจฉัย)",
};

const TOOL_TYPES: Record<string, string> = {
  observation_rubric: "Observation Rubric (แบบสังเกตทักษะ)",
  assignment: "Assignment (การตรวจภาระงาน)",
  observation: "Observation (การสังเกตพฤติกรรม)",
  performance: "Performance (การแสดงผล)",
  multiple_choice: "Multiple Choice (ปรนัย)",
  short_answer: "Short Answer (สั้น)",
  essay: "Essay (อัตนัย)",
  portfolio: "Portfolio (ผลงานรวม)",
  project: "Project (โครงงาน)",
};

// ── Internal Helpers (SRP — private to this component) ──────────────────────
function getConfidenceStyle(scannedMeta: FullScanMetadata | null, fieldName: string, value: unknown): string {
  if (!scannedMeta?.confidence) return "border-input bg-background text-foreground";
  const conf = scannedMeta.confidence[fieldName] || 0;
  if (value === null || value === "" || value === undefined) return "border-red-400 bg-red-50 dark:bg-red-950/40 text-foreground";
  if (conf >= 0.85) return "border-emerald-400 bg-emerald-50/30 dark:bg-emerald-950/30 text-foreground";
  if (conf >= 0.60) return "border-amber-400 bg-amber-50/30 dark:bg-amber-950/30 text-foreground";
  return "border-red-400 bg-red-50/30 dark:bg-red-950/30 text-foreground";
}

function getConfidenceBadge(scannedMeta: FullScanMetadata | null, fieldName: string, value: unknown): React.ReactNode {
  if (!scannedMeta?.confidence) return null;
  const conf = scannedMeta.confidence[fieldName] || 0;
  if (value === null || value === "" || value === undefined) {
    return <span className="text-xxs text-red-600 font-medium">กรอกเอง</span>;
  }
  if (conf >= 0.85) return <span className="text-xxs text-emerald-600 font-medium">🤖 AI {Math.round(conf * 100)}%</span>;
  if (conf >= 0.60) return <span className="text-xxs text-amber-600 font-medium">⚠️ {Math.round(conf * 100)}%</span>;
  return <span className="text-xxs text-red-600 font-medium">กรอกเอง</span>;
}

// ── Component ───────────────────────────────────────────────────────────────
export default function SmartPreviewPanel({
  scannedMeta,
  courseFallback,
  onChange,
  sourceType,
}: SmartPreviewPanelProps) {
  const [subject, setSubject] = useState("");
  const [grade, setGrade] = useState("");
  const [year, setYear] = useState("");
  const [semester, setSemester] = useState("");
  const [unitNumber, setUnitNumber] = useState<number | null>(null);
  const [lessonNumber, setLessonNumber] = useState<number | null>(null);
  const [unitTitle, setUnitTitle] = useState<string | null>(null);
  const [lessonTitle, setLessonTitle] = useState<string | null>(null);

  // Initialize from scannedMeta or course fallback when scannedMeta changes
  // Removed auto-fill for lessonTitle to prevent overriding user input
  useEffect(() => {
    const meta = scannedMeta;
    const s = meta?.subject_area || courseFallback.subject;
    const g = meta?.grade_label || courseFallback.grade;
    const y = meta?.academic_year || courseFallback.year;
    const sem = meta?.semester || courseFallback.semester;
    const u = meta?.unit_number ?? null;
    const l = meta?.lesson_number ?? null;
    const ut = meta?.unit_title ?? null;
    // const lt = meta?.lesson_title ?? null; // Removed auto-fill

    setSubject(s);
    setGrade(g);
    setYear(y);
    setSemester(sem);
    setUnitNumber(u);
    setLessonNumber(l);
    setUnitTitle(ut);
    // setLessonTitle(lt); // Removed auto-fill

    onChange({ subject: s, grade: g, year: y, semester: sem, unitNumber: u, lessonNumber: l, unitTitle: ut, lessonTitle: null });
  }, [scannedMeta, courseFallback.subject, courseFallback.grade, courseFallback.year, courseFallback.semester]);

  const emitChange = (patch: Partial<PreviewFields>) => {
    onChange({
      subject: patch.subject ?? subject,
      grade: patch.grade ?? grade,
      year: patch.year ?? year,
      semester: patch.semester ?? semester,
      unitNumber: patch.unitNumber !== undefined ? patch.unitNumber : unitNumber,
      lessonNumber: patch.lessonNumber !== undefined ? patch.lessonNumber : lessonNumber,
      unitTitle: patch.unitTitle !== undefined ? patch.unitTitle : unitTitle,
      lessonTitle: patch.lessonTitle !== undefined ? patch.lessonTitle : lessonTitle,
    });
  };

  return (
    <div className="space-y-3">
      <div className="flex items-center gap-2 text-xs text-muted-foreground">
        <span className="font-semibold">📝 พรีวิวข้อมูลจากเอกสาร</span>
        {scannedMeta?.wave_used === 1 && (
          <span className="bg-emerald-100 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300 px-1.5 py-0.5 rounded-full">Regex 0 บาท</span>
        )}
        {scannedMeta?.wave_used === 2 && (
          <span className="bg-blue-100 dark:bg-blue-950/60 text-blue-700 dark:text-blue-300 px-1.5 py-0.5 rounded-full">AI Wave 2</span>
        )}
      </div>

      {/* Subject Area */}
      <div>
        <div className="flex items-center justify-between mb-1">
          <label className="text-xs font-medium text-muted-foreground">สาระวิชา</label>
          {getConfidenceBadge(scannedMeta, "subject_area", subject)}
        </div>
        <select
          value={subject}
          onChange={e => { setSubject(e.target.value); emitChange({ subject: e.target.value }); }}
          className={`w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-purple-400 ${getConfidenceStyle(scannedMeta, "subject_area", subject)}`}
        >
          <option value="mathematics">คณิตศาสตร์</option>
          <option value="science">วิทยาศาสตร์</option>
          <option value="language_arts">ภาษาไทย</option>
          <option value="social_studies">สังคมศึกษา</option>
          <option value="physical_education">พลศึกษา</option>
          <option value="arts">ศิลปะ</option>
          <option value="music">ดนตรี</option>
          <option value="technology">เทคโนโลยี</option>
          <option value="foreign_language">ภาษาต่างประเทศ</option>
        </select>
      </div>

      {/* Row: Grade | Year | Semester */}
      <div className="flex flex-row gap-3">
        {/* Grade */}
        <div className="flex-1">
          <div className="flex items-center justify-between mb-1">
            <label className="text-xs font-medium text-muted-foreground">ระดับชั้น</label>
            {getConfidenceBadge(scannedMeta, "grade_label", grade)}
          </div>
          <select
            value={grade}
            onChange={e => { setGrade(e.target.value); emitChange({ grade: e.target.value }); }}
            className={`w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-purple-400 ${getConfidenceStyle(scannedMeta, "grade_label", grade)}`}
          >
            {Object.keys(GRADE_MAP).map(g => <option key={g} value={g}>{g}</option>)}
          </select>
        </div>

        {/* Academic Year */}
        <div className="flex-1">
          <div className="flex items-center justify-between mb-1">
            <label className="text-xs font-medium text-muted-foreground">ปีการศึกษา</label>
            {getConfidenceBadge(scannedMeta, "academic_year", year)}
          </div>
          <input
            type="text"
            value={year}
            onChange={e => { setYear(e.target.value); emitChange({ year: e.target.value }); }}
            placeholder="2567"
            className={`w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-purple-400 ${getConfidenceStyle(scannedMeta, "academic_year", year)}`}
          />
        </div>

        {/* Semester */}
        <div className="flex-1">
          <div className="flex items-center justify-between mb-1">
            <label className="text-xs font-medium text-muted-foreground">ภาคเรียน</label>
            {getConfidenceBadge(scannedMeta, "semester", semester)}
          </div>
          <select
            value={semester}
            onChange={e => { setSemester(e.target.value); emitChange({ semester: e.target.value }); }}
            className={`w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-purple-400 ${getConfidenceStyle(scannedMeta, "semester", semester)}`}
          >
            <option value="1">1</option>
            <option value="2">2</option>
          </select>
        </div>
      </div>

      {/* Row: Unit Number | Lesson Number */}
      <div className="flex flex-row gap-3">
        {/* Unit Number */}
        <div className="flex-1">
          <div className="flex items-center justify-between mb-1">
            <label className="text-xs font-medium text-muted-foreground">หน่วยที่</label>
            {getConfidenceBadge(scannedMeta, "unit_number", unitNumber)}
          </div>
          <input
            type="number"
            value={unitNumber ?? ""}
            onChange={e => {
              const val = e.target.value ? parseInt(e.target.value) : null;
              setUnitNumber(val);
              emitChange({ unitNumber: val });
            }}
            placeholder="เช่น 3"
            className={`w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-purple-400 ${getConfidenceStyle(scannedMeta, "unit_number", unitNumber)}`}
          />
        </div>

        {/* Lesson Number */}
        <div className="flex-1">
          <div className="flex items-center justify-between mb-1">
            <label className="text-xs font-medium text-muted-foreground">แผนที่ / คาบที่</label>
            {getConfidenceBadge(scannedMeta, "lesson_number", lessonNumber)}
          </div>
          <input
            type="number"
            value={lessonNumber ?? ""}
            onChange={e => {
              const val = e.target.value ? parseInt(e.target.value) : null;
              setLessonNumber(val);
              emitChange({ lessonNumber: val });
            }}
            placeholder="เช่น 7"
            className={`w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-purple-400 ${getConfidenceStyle(scannedMeta, "lesson_number", lessonNumber)}`}
          />
        </div>
      </div>

      {/* Unit Title */}
      <div>
        <div className="flex items-center justify-between mb-1">
          <label className="text-xs font-medium text-muted-foreground">ชื่อหน่วยการเรียนรู้</label>
          {getConfidenceBadge(scannedMeta, "unit_title", unitTitle)}
        </div>
        <input
          type="text"
          maxLength={150}
          value={unitTitle ?? ""}
          onChange={e => {
            const val = e.target.value || null;
            setUnitTitle(val);
            emitChange({ unitTitle: val });
          }}
          placeholder="เช่น การใช้สำนวนทักทาย"
          className={`w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-purple-400 ${getConfidenceStyle(scannedMeta, "unit_title", unitTitle)}`}
        />
      </div>

      {/* Lesson Title - Removed to prevent confusion with main form input */}
      {/* Users should enter lesson title in the main form (planName field) */}

      {/* Learning Objectives (read-only) */}
      {scannedMeta?.learning_objectives && scannedMeta.learning_objectives.length > 0 && (
        <div className="mt-4 pt-4 border-t border-border">
          <div className="flex items-center gap-2 text-xs text-muted-foreground mb-2">
            <span className="font-semibold">📌 วัตถุประสงค์</span>
            <span className="bg-purple-100 dark:bg-purple-950/60 text-purple-700 dark:text-purple-300 px-1.5 py-0.5 rounded-full">AI</span>
          </div>
          <div className="space-y-2">
            {scannedMeta.learning_objectives.map((obj, idx) => (
              <div key={idx} className="bg-muted/50 rounded-lg p-2 border border-border">
                <div className="flex items-start gap-2">
                  <span className="text-xs font-mono bg-purple-200 dark:bg-purple-900 text-purple-800 dark:text-purple-300 px-1.5 py-0.5 rounded text-xxs mt-0.5">
                    {BLOOM_LEVELS[obj.bloom_level] || obj.bloom_level}
                  </span>
                  <p className="text-xs text-foreground flex-1">{obj.objective_text}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Assessments (read-only) */}
      {scannedMeta?.assessments && scannedMeta.assessments.length > 0 && (
        <div className="mt-4 pt-4 border-t border-border">
          <div className="flex items-center gap-2 text-xs text-muted-foreground mb-2">
            <span className="font-semibold">📝 รายการประเมิน</span>
            <span className="bg-purple-100 dark:bg-purple-950/60 text-purple-700 dark:text-purple-300 px-1.5 py-0.5 rounded-full">AI</span>
          </div>
          <div className="space-y-2">
            {scannedMeta.assessments.map((assess, idx) => (
              <div key={idx} className="bg-muted/50 rounded-lg p-2 border border-border">
                <div className="flex items-center justify-between mb-1">
                  <p className="text-xs font-medium text-foreground">{assess.assessment_name}</p>
                  <span className="text-xs text-muted-foreground">{assess.max_score} คะแนน</span>
                </div>
                <div className="flex items-center gap-2 text-xxs text-muted-foreground">
                  <span className="bg-blue-100 dark:bg-blue-950/60 text-blue-700 dark:text-blue-300 px-1.5 py-0.5 rounded">{ASSESSMENT_TYPES[assess.assessment_type] || assess.assessment_type}</span>
                  <span className="bg-green-100 dark:bg-green-950/60 text-green-700 dark:text-green-300 px-1.5 py-0.5 rounded">{TOOL_TYPES[assess.tool_type] || assess.tool_type}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* ── Lesson Plan Academic Details (lesson_plan only) ─────────── */}
      {sourceType === "lesson_plan" && (
        <div className="mt-4 pt-4 border-t border-purple-100 space-y-3">
          {/* Section Header */}
          <div className="flex items-center gap-2 text-xs text-purple-600 font-semibold">
            <span>📚 รายละเอียดวิชาการของแผน</span>
            <span className="bg-purple-100 text-purple-700 px-1.5 py-0.5 rounded-full text-xxs">
              lesson_plan
            </span>
          </div>

          {/* Duration */}
          {scannedMeta?.duration_minutes != null && (
            <div className="flex items-center gap-2 bg-blue-50 border border-blue-100 rounded-lg px-3 py-2 text-xs">
              <span className="text-blue-500">⏱</span>
              <span className="text-blue-700 font-medium">
                ระยะเวลา: {scannedMeta.duration_minutes} นาที
              </span>
            </div>
          )}

          {/* Teaching Methods */}
          {scannedMeta?.teaching_methods && scannedMeta.teaching_methods.length > 0 && (
            <div>
              <p className="text-xs font-medium text-muted-foreground mb-1.5">🎯 วิธีการสอน</p>
              <div className="flex flex-wrap gap-1.5">
                {scannedMeta.teaching_methods.map((m, i) => (
                  <span key={i} className="bg-indigo-50 dark:bg-indigo-950/40 border border-indigo-200 dark:border-indigo-800 text-indigo-700 dark:text-indigo-300 text-xs-minus px-2 py-0.5 rounded-full">
                    {m}
                  </span>
                ))}
              </div>
            </div>
          )}

          {/* Activities */}
          {scannedMeta?.activities && scannedMeta.activities.length > 0 && (
            <div>
              <p className="text-xs font-medium text-muted-foreground mb-1.5">🏃 กิจกรรมการเรียนรู้</p>
              <ul className="space-y-1">
                {scannedMeta.activities.map((act, i) => (
                  <li key={i} className="flex items-start gap-1.5 text-xs text-foreground">
                    <span className="text-purple-400 dark:text-purple-500 mt-0.5 shrink-0">▸</span>
                    <span>{act}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Resources Needed */}
          {scannedMeta?.resources_needed && scannedMeta.resources_needed.length > 0 && (
            <div>
              <p className="text-xs font-medium text-muted-foreground mb-1.5">📦 สื่อ/วัสดุอุปกรณ์</p>
              <div className="flex flex-wrap gap-1.5">
                {scannedMeta.resources_needed.map((r, i) => (
                  <span key={i} className="bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 text-amber-700 dark:text-amber-300 text-xs-minus px-2 py-0.5 rounded-full">
                    {r}
                  </span>
                ))}
              </div>
            </div>
          )}

          {/* Empty State */}
          {!scannedMeta?.teaching_methods?.length &&
           !scannedMeta?.activities?.length &&
           !scannedMeta?.resources_needed?.length &&
           scannedMeta?.duration_minutes == null && (
            <p className="text-xs text-muted-foreground italic text-center py-1">
              ยังไม่พบรายละเอียดวิชาการจากเอกสาร
            </p>
          )}
        </div>
      )}
    </div>
  );
}
