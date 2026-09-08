"use client";

import { useState, useMemo, useEffect, useRef, useCallback } from "react";
import {
  X,
  Loader2,
  AlertTriangle,
  CheckCircle,
  ArrowRight,
  UserCheck,
  ListChecks,
  FileSpreadsheet,
  Search,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { useAuthStore } from "@/lib/store/auth-store";
import { resolveStudentName } from "@/lib/decryption-helper";
import { formatStudentFallbackLabel } from "@/lib/token-utils";
import { resolveTeacherProfile, getCachedTeacherId } from "@/lib/teacher-utils";

export interface PreviewMatch {
  row: number;
  excel_name: string;
  excel_no: string;
  matched_student_id: string;
  matched_name: string;
  anonymized_id: string;
  confidence: number;
  scores: number[];
}

export interface UnmatchedRow {
  row: number;
  excel_name: string;
  excel_no: string;
  scores: number[];
}

export interface DbStudent {
  id: string;
  anonymized_id: string;
  name: string;
  teacher_id?: string;
  encryption_key_version?: number;
}

export interface AssessmentItemInfo {
  id: string;
  question_no: number;
  title: string;
  max_points: number;
  bloom_level?: string | null;
  obec_indicators?: string[];
}

export interface ScoreMappingModalProps {
  open: boolean;
  onClose: () => void;
  previewData: {
    columns_detected: { student_no: string | null; student_name: string | null; scores: string[]; all_columns?: string[] };
    matches: PreviewMatch[];
    unmatched: UnmatchedRow[];
    match_rate: number;
    warning: string | null;
    db_students: DbStudent[];
    total_rows: number;
    assessment_items?: AssessmentItemInfo[];
    suggested_mappings?: Record<string, string>;
    all_score_columns?: string[];
    /** P14-followup: metadata parsed from the template file's info sheet */
    file_metadata?: {
      classroom_id?: string;
      exam_batch_id?: string;
      title?: string;
      assessment_type?: string;
      exam_date?: string;
      exam_name?: string;
      total_items?: number | string;
      is_template_file?: boolean;
    };
  } | null;
  loading: boolean;
  onConfirm: (overrides: Record<string, string>, itemColumnMappings: Record<string, string>) => void;
  uploading: boolean;
}

/**
 * Strip Thai/English honorific titles and all whitespace from names
 * (e.g. "ด.ช. กวินทร์ ใจดี" -> "กวินทร์ใจดี")
 */
function cleanThaiName(str: string): string {
  if (!str) return "";
  return str
    .replace(/^(ด\.ช\.|ด\.ญ\.|นาย|นางสาว|นาง|เด็กชาย|เด็กหญิง|Mr\.|Mrs\.|Ms\.|Miss|Master)\s*/i, "")
    .replace(/\s+/g, "")
    .trim();
}

/**
 * Normalize student numbers (e.g., "P2001" -> "2001", "P01" -> "1", "STD-01" -> "1")
 */
function normalizeStudentNumber(val: string): string {
  if (!val) return "";
  const digits = val.replace(/\D+/g, "");
  if (!digits) return val.trim().toLowerCase();
  const num = parseInt(digits, 10);
  return isNaN(num) ? digits : String(num);
}

function resolveTeacherId(user: any): string {
  // Prefer cached authoritative Teacher.id; fall back to user.teacher_id only.
  // NEVER fall back to user.id — that is a different identity scope and would
  // cause cross-teacher keyring lookups (audit C1.3).
  const cached = getCachedTeacherId();
  if (cached) return cached;
  if (user && typeof user !== "string" && user.teacher_id) return user.teacher_id;
  if (typeof user === "string") return user;
  return "";
}

export function ScoreMappingModal({
  open,
  onClose,
  previewData,
  loading,
  onConfirm,
  uploading,
}: ScoreMappingModalProps) {
  const [overrides, setOverrides] = useState<Record<string, string>>({});
  const overridesRef = useRef(overrides);
  overridesRef.current = overrides;
  const [itemMappings, setItemMappings] = useState<Record<string, string>>({});
  const [studentSearch, setStudentSearch] = useState<string>("");
  const [decryptedDbStudents, setDecryptedDbStudents] = useState<DbStudent[]>([]);
  const [showFullReview, setShowFullReview] = useState(false);
  const modalRef = useRef<HTMLDivElement>(null);
  const previouslyFocused = useRef<HTMLElement | null>(null);

  // Focus trap: focus the modal on open, restore focus on close, cycle Tab within
  useEffect(() => {
    if (!open) return;
    previouslyFocused.current = document.activeElement as HTMLElement;
    const modal = modalRef.current;
    if (!modal) return;
    // Focus first focusable element
    const focusables = modal.querySelectorAll<HTMLElement>(
      'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
    );
    focusables[0]?.focus();

    const handleKey = (e: KeyboardEvent) => {
      if (e.key !== "Tab") return;
      const els = modal.querySelectorAll<HTMLElement>(
        'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
      );
      if (els.length === 0) return;
      const first = els[0];
      const last = els[els.length - 1];
      if (e.shiftKey && document.activeElement === first && last) {
        e.preventDefault();
        last.focus();
      } else if (!e.shiftKey && document.activeElement === last && first) {
        e.preventDefault();
        first.focus();
      }
    };
    document.addEventListener("keydown", handleKey);
    return () => {
      document.removeEventListener("keydown", handleKey);
      previouslyFocused.current?.focus?.();
    };
  }, [open]);

  useEffect(() => {
    if (previewData?.suggested_mappings) {
      setItemMappings(previewData.suggested_mappings);
    } else {
      setItemMappings({});
    }
  }, [previewData?.suggested_mappings]);

  useEffect(() => {
    if (open) {
      setOverrides({});
      setStudentSearch("");
    }
  }, [open]);

  // 1. Decrypt active system roster asynchronously passing teacher_id & key_version
  useEffect(() => {
    if (!open || !previewData?.db_students) return;
    let cancelled = false;

    async function decryptRoster() {
      const user = useAuthStore.getState().user;
      let defaultTeacherId = resolveTeacherId(user);
      // If no cached Teacher.id yet, resolve authoritative id via profile API.
      if (!defaultTeacherId) {
        defaultTeacherId = await resolveTeacherProfile();
      }
      const list: DbStudent[] = [];

      for (const s of previewData!.db_students) {
        if (cancelled) break;
        let displayName = s.name || "";
        const studentTeacherId = s.teacher_id || (s as any).teacherId || defaultTeacherId;
        const keyVersion = s.encryption_key_version || (s as any).key_version || 1;

        if ((!displayName || displayName.startsWith("{") || displayName.startsWith("STD-")) && studentTeacherId) {
          const resolved = await resolveStudentName(
            {
              id: s.id,
              anonymized_id: s.anonymized_id,
              encrypted_name: (s as any).encrypted_name || (displayName.startsWith("{") ? displayName : null),
              encryption_key_version: keyVersion,
            },
            studentTeacherId
          );
          if (resolved.displayName) {
            displayName = resolved.displayName;
          }
        }

        list.push({
          id: s.id,
          anonymized_id: s.anonymized_id,
          name: displayName || formatStudentFallbackLabel(s.anonymized_id),
          teacher_id: studentTeacherId,
          encryption_key_version: keyVersion,
        });
      }

      if (!cancelled) {
        setDecryptedDbStudents(list);
      }
    }

    decryptRoster();
    return () => { cancelled = true; };
  }, [open, previewData]);

  const activeDbStudents = decryptedDbStudents.length > 0 ? decryptedDbStudents : (previewData?.db_students || []);

  const allRows = useMemo(() => {
    if (!previewData) return [];
    const matched = previewData.matches.map((m) => ({
      ...m,
      status: "matched" as const,
    }));
    const unmatched = previewData.unmatched.map((u) => ({
      ...u,
      status: "unmatched" as const,
    }));
    return [...matched, ...unmatched].sort((a, b) => a.row - b.row);
  }, [previewData]);

  // 2. Pre-select Matched Items & Auto-Matcher String Normalization
  useEffect(() => {
    if (!open || !previewData || activeDbStudents.length === 0 || allRows.length === 0) return;
    const newOverrides: Record<string, string> = {};

    allRows.forEach((row) => {
      // Check existing manual override or server match
      let matchedStudentId = overridesRef.current[String(row.row)] || (row as any).matched_student_id || "";

      if (!matchedStudentId) {
        const excelNameClean = cleanThaiName(row.excel_name);
        const excelNoNorm = normalizeStudentNumber(row.excel_no);

        for (const s of activeDbStudents) {
          const sNameClean = cleanThaiName(s.name);
          const sAnonNorm = normalizeStudentNumber(s.anonymized_id);
          const sIdNorm = normalizeStudentNumber(s.id);

          // Rule 1: Normalized Student Number Match
          if (excelNoNorm && (excelNoNorm === sAnonNorm || excelNoNorm === sIdNorm)) {
            matchedStudentId = s.id;
            break;
          }

          // Rule 2: Title-Stripped Clean Name Match (cleanExcelName === cleanSystemName)
          if (excelNameClean && sNameClean && excelNameClean === sNameClean) {
            matchedStudentId = s.id;
            break;
          }

          // Rule 3: Substring Partial Match
          if (
            excelNameClean &&
            sNameClean &&
            excelNameClean.length >= 3 &&
            (sNameClean.includes(excelNameClean) || excelNameClean.includes(sNameClean))
          ) {
            matchedStudentId = s.id;
            break;
          }
        }
      }

      if (matchedStudentId) {
        newOverrides[String(row.row)] = matchedStudentId;
      }
    });

    if (Object.keys(newOverrides).length > 0) {
      setOverrides((prev) => ({ ...newOverrides, ...prev }));
    }
  }, [open, previewData, activeDbStudents, allRows]);

  const filteredDbStudents = useMemo(() => {
    if (!activeDbStudents) return [];
    if (!studentSearch.trim()) return activeDbStudents;
    const q = studentSearch.toLowerCase().trim();
    const cleanQ = cleanThaiName(q);
    return activeDbStudents.filter(
      (s) =>
        (s.name || "").toLowerCase().includes(q) ||
        (s.anonymized_id || "").toLowerCase().includes(q) ||
        (cleanQ && cleanThaiName(s.name || "").toLowerCase().includes(cleanQ))
    );
  }, [activeDbStudents, studentSearch]);

  if (!open) return null;

  const handleOverride = (row: number, studentId: string) => {
    setOverrides((prev) => ({ ...prev, [String(row)]: studentId }));
  };

  const getEffectiveStudentId = (row: { row: number; matched_student_id?: string }) => {
    return overrides[String(row.row)] || row.matched_student_id || "";
  };

  // Compute effective match count
  const effectiveMatchedCount = allRows.filter((r) => !!getEffectiveStudentId(r)).length;
  const effectiveMatchRate = allRows.length > 0 ? Math.round((effectiveMatchedCount / allRows.length) * 100) : 0;

  const rateColor =
    effectiveMatchRate >= 80 ? "bg-emerald-500" : effectiveMatchRate >= 60 ? "bg-amber-500" : "bg-red-500";
  const rateTextColor =
    effectiveMatchRate >= 80 ? "text-emerald-600 font-bold" : effectiveMatchRate >= 60 ? "text-amber-600 font-bold" : "text-red-600 font-bold";
  const rateBgColor =
    effectiveMatchRate >= 80 ? "bg-emerald-50 border-emerald-200" : effectiveMatchRate >= 60 ? "bg-amber-50 border-amber-200" : "bg-red-50 border-red-200";

  const mappedItemCount = Object.values(itemMappings).filter((v) => v).length;
  const totalItems = previewData?.assessment_items?.length || 0;
  const itemMappingRate = totalItems > 0 ? Math.round((mappedItemCount / totalItems) * 100) : 0;

  // Fast path: 100% student match AND 100% item mapping (or no items to map)
  const allItemsMapped = totalItems === 0 || mappedItemCount === totalItems;
  const isFastPath = !showFullReview
    && effectiveMatchRate === 100
    && allItemsMapped
    && allRows.length > 0;

  return (
    <div
      className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="score-mapping-modal-title"
      onClick={onClose}
    >
      <div
        ref={modalRef}
        className="bg-card text-card-foreground rounded-2xl shadow-2xl w-full max-w-5xl mx-4 max-h-[92vh] overflow-y-auto"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="sticky top-0 bg-card border-b border-border px-6 py-4 flex items-center justify-between z-10">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-indigo-100 dark:bg-indigo-950/60 rounded-xl flex items-center justify-center text-indigo-600 dark:text-indigo-400">
              <FileSpreadsheet className="w-5 h-5" />
            </div>
            <div>
              <h3 id="score-mapping-modal-title" className="text-base font-bold text-foreground">ตรวจสอบและจับคู่ข้อมูลคะแนนสอบ</h3>
              <p className="text-xs text-muted-foreground">
                ตรวจสอบการจับคู่ชื่อนักเรียนและคอลัมน์ข้อสอบก่อนบันทึกลงระบบ SRO
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-2 text-muted-foreground hover:text-foreground rounded-lg hover:bg-muted/50 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {loading ? (
          <div className="p-12 flex flex-col items-center justify-center gap-3">
            <Loader2 className="w-8 h-8 animate-spin text-indigo-600" />
            <p className="text-sm font-medium text-muted-foreground">กำลังวิเคราะห์ไฟล์คะแนน...</p>
          </div>
        ) : !previewData ? (
          <div className="p-8 text-center text-sm text-muted-foreground">ไม่มีข้อมูลพรีวิว</div>
        ) : (
          <div className="p-6 space-y-6">
            {/* Match Rate Overview Card */}
            <div className={cn("p-4 rounded-2xl border flex items-center justify-between flex-wrap gap-4", rateBgColor)}>
              <div className="flex items-center gap-4">
                <div className="flex flex-col items-center justify-center">
                  <span className={cn("text-2xl font-extrabold", rateTextColor)}>
                    {effectiveMatchRate}%
                  </span>
                  <span className="text-xxs text-muted-foreground">อัตราการจับคู่</span>
                </div>
                <div className="h-8 w-px bg-border" />
                <div className="space-y-1">
                  <div className="flex items-center gap-2 text-xs font-semibold text-foreground">
                    <span>จับคู่สำเร็จ {effectiveMatchedCount} / {previewData.total_rows} รายการ</span>
                  </div>
                  {effectiveMatchRate < 80 && (
                    <p className="text-xs text-amber-600 dark:text-amber-400 flex items-center gap-1">
                      <AlertTriangle className="w-3.5 h-3.5 inline" /> อัตราการจับคู่ต่ำ ({effectiveMatchRate}%) กรุณาตรวจสอบการจับคู่ในตาราง
                    </p>
                  )}
                </div>
              </div>

              {totalItems > 0 && (
                <div className="flex items-center gap-3 bg-card px-3.5 py-2 rounded-xl border border-border">
                  <ListChecks className="w-4 h-4 text-indigo-500" />
                  <div className="text-xs">
                    <span className="font-bold text-foreground">แมปข้อสอบ: {mappedItemCount}/{totalItems} ข้อ</span>
                    <span className="text-muted-foreground ml-1.5">({itemMappingRate}%)</span>
                  </div>
                </div>
              )}
            </div>

            {/* ════════════════ Fast-Path Summary (100% match) ════════════════ */}
            {isFastPath && (
              <div className="bg-emerald-50 dark:bg-emerald-950/30 border border-emerald-200 dark:border-emerald-800 rounded-2xl p-5 space-y-3">
                <div className="flex items-center gap-3">
                  <CheckCircle className="w-8 h-8 text-emerald-600 dark:text-emerald-400 shrink-0" />
                  <div>
                    <p className="text-sm font-bold text-emerald-800 dark:text-emerald-300">
                      จับคู่ครบ 100% — ยืนยันเพื่อบันทึก
                    </p>
                    <p className="text-xs text-emerald-700 dark:text-emerald-400 mt-0.5">
                      จับคู่นักเรียน {effectiveMatchedCount}/{previewData.total_rows} รายการ
                      {totalItems > 0 && ` · แมปข้อสอบ ${mappedItemCount}/${totalItems} ข้อ`} — พร้อมบันทึก
                    </p>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => setShowFullReview(true)}
                  className="text-xs font-medium text-emerald-700 dark:text-emerald-400 hover:text-emerald-900 dark:hover:text-emerald-200 underline underline-offset-2"
                >
                  ตรวจสอบการจับคู่อีกครั้ง
                </button>
              </div>
            )}

            {/* ════════════════ P14-followup: Template file metadata chips ════════════════ */}
            {previewData.file_metadata?.is_template_file && (
              <div className="bg-sky-50 dark:bg-sky-950/30 border border-sky-200 dark:border-sky-800 rounded-xl p-3">
                <div className="flex items-center gap-1.5 text-xs font-bold text-sky-700 dark:text-sky-300 mb-2">
                  <FileSpreadsheet className="w-3.5 h-3.5" />
                  ข้อมูลจากไฟล์แบบฟอร์ม (อัตโนมัติ)
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {previewData.file_metadata.exam_name && (
                    <span className="text-xxs bg-white dark:bg-card border border-sky-200 dark:border-sky-800 text-sky-700 dark:text-sky-300 rounded-full px-2 py-0.5">
                      ข้อสอบ: {previewData.file_metadata.exam_name}
                    </span>
                  )}
                  {previewData.file_metadata.total_items != null && previewData.file_metadata.total_items !== "" && (
                    <span className="text-xxs bg-white dark:bg-card border border-sky-200 dark:border-sky-800 text-sky-700 dark:text-sky-300 rounded-full px-2 py-0.5">
                      {previewData.file_metadata.total_items} ข้อ
                    </span>
                  )}
                  {previewData.file_metadata.title && (
                    <span className="text-xxs bg-white dark:bg-card border border-sky-200 dark:border-sky-800 text-sky-700 dark:text-sky-300 rounded-full px-2 py-0.5">
                      ชื่อชุด: {previewData.file_metadata.title}
                    </span>
                  )}
                  {previewData.file_metadata.assessment_type && (
                    <span className="text-xxs bg-white dark:bg-card border border-sky-200 dark:border-sky-800 text-sky-700 dark:text-sky-300 rounded-full px-2 py-0.5">
                      ประเภท: {previewData.file_metadata.assessment_type}
                    </span>
                  )}
                  {previewData.file_metadata.exam_date && (
                    <span className="text-xxs bg-white dark:bg-card border border-sky-200 dark:border-sky-800 text-sky-700 dark:text-sky-300 rounded-full px-2 py-0.5">
                      วันที่: {previewData.file_metadata.exam_date}
                    </span>
                  )}
                </div>
              </div>
            )}

            {/* ════════════════ Zone 1: Assessment Item Mapping Panel ════════════════ */}
            {!isFastPath && previewData.assessment_items && previewData.assessment_items.length > 0 && (
              <div className="bg-gradient-to-br from-indigo-50/50 to-purple-50/30 dark:from-indigo-950/20 dark:to-purple-950/10 border border-indigo-100 dark:border-indigo-900/40 rounded-2xl p-4 space-y-3">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <div className="w-7 h-7 bg-indigo-600 rounded-lg flex items-center justify-center">
                      <ListChecks className="w-4 h-4 text-white" />
                    </div>
                    <div>
                      <p className="text-sm font-bold text-indigo-950 dark:text-indigo-200">โซนที่ 1: แมปรายข้อกับคอลัมน์คะแนนในไฟล์</p>
                      <p className="text-xxs text-indigo-600/70 dark:text-indigo-400">ระบุว่าคอลัมน์ใดในไฟล์ Excel ตรงกับข้อสอบข้อใด</p>
                    </div>
                  </div>
                  <span className="text-xs font-semibold text-indigo-700 dark:text-indigo-300 bg-indigo-100 dark:bg-indigo-900/60 px-2.5 py-1 rounded-full">
                    คะแนน: {(previewData.all_score_columns || previewData.columns_detected.scores).length} คอลัมน์
                  </span>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5 max-h-48 overflow-y-auto pr-1">
                  {previewData.assessment_items.map((item) => (
                    <div
                      key={item.id}
                      className="flex items-center justify-between p-2.5 bg-card rounded-xl border border-border text-xs gap-2"
                    >
                      <div className="min-w-0 flex-1">
                        <p className="font-bold text-foreground truncate">
                          ข้อ {item.question_no}: {item.title || `ข้อที่ ${item.question_no}`}
                        </p>
                        <div className="flex items-center gap-1.5 mt-0.5 text-xxs text-muted-foreground flex-wrap">
                          <span className="bg-muted px-1.5 py-0.5 rounded font-mono">{item.max_points} คะแนน</span>
                          {item.bloom_level && (
                            <span className="bg-indigo-50 dark:bg-indigo-950/60 text-indigo-600 dark:text-indigo-400 px-1.5 py-0.5 rounded">
                              {item.bloom_level}
                            </span>
                          )}
                        </div>
                      </div>
                      <ArrowRight className="w-4 h-4 text-muted-foreground/50 shrink-0" />
                      <select
                        value={itemMappings[item.id] || ""}
                        onChange={(e) =>
                          setItemMappings((prev) => ({ ...prev, [item.id]: e.target.value }))
                        }
                        className={cn(
                          "border border-input rounded-lg px-2.5 py-1.5 text-xs focus:ring-2 focus:ring-indigo-300 outline-none bg-transparent min-w-[160px] max-w-[200px] transition-all",
                          itemMappings[item.id]
                            ? "border-indigo-300 text-indigo-900 dark:text-indigo-300 font-medium"
                            : "border-border text-muted-foreground"
                        )}
                      >
                        <option value="">— ไม่เลือก —</option>
                        {(previewData.all_score_columns || previewData.columns_detected.scores).map((col) => (
                          <option key={col} value={col}>
                            {col}
                          </option>
                        ))}
                      </select>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* ════════════════ Zone 2: Student Score Mapping Table ════════════════ */}
            {!isFastPath && <div className="bg-gradient-to-br from-slate-50/80 to-blue-50/30 dark:from-muted/30 dark:to-blue-950/20 border border-slate-200 dark:border-border rounded-2xl p-4 space-y-3">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <div className="w-7 h-7 bg-slate-700 dark:bg-slate-800 rounded-lg flex items-center justify-center">
                    <UserCheck className="w-4 h-4 text-white" />
                  </div>
                  <div>
                    <p className="text-sm font-bold text-slate-800 dark:text-foreground">โซนที่ 2: ตารางรายชื่อนักเรียนและคะแนน</p>
                    <p className="text-xxs text-slate-500 dark:text-muted-foreground">เปรียบเทียบข้อมูลจากไฟล์กับระบบ SRO</p>
                  </div>
                </div>
                {activeDbStudents.length > 10 && (
                  <div className="relative">
                    <Search className="w-3.5 h-3.5 text-muted-foreground absolute left-2.5 top-1/2 -translate-y-1/2" />
                    <input
                      type="text"
                      value={studentSearch}
                      onChange={(e) => setStudentSearch(e.target.value)}
                      placeholder="ค้นหานักเรียน..."
                      className="pl-8 pr-3 py-1.5 text-xs border border-border rounded-lg focus:ring-2 focus:ring-indigo-300 outline-none bg-transparent w-40"
                    />
                  </div>
                )}
              </div>

              <div className="overflow-x-auto border border-border rounded-xl">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="bg-muted/50">
                      <th className="text-center px-2 py-2.5 font-semibold text-muted-foreground text-xs w-10">#</th>
                      <th className="text-left px-3 py-2.5 font-semibold text-muted-foreground text-xs">ชื่อในไฟล์ Excel</th>
                      <th className="text-center px-2 py-2.5 font-semibold text-muted-foreground text-xs w-16">เลขที่</th>
                      <th className="text-center px-2 py-2.5 font-semibold text-muted-foreground text-xs w-8"></th>
                      <th className="text-left px-3 py-2.5 font-semibold text-muted-foreground text-xs">นักเรียนในระบบ SRO</th>
                      <th className="text-center px-2 py-2.5 font-semibold text-muted-foreground text-xs w-20">ความมั่นใจ</th>
                      <th className="text-center px-2 py-2.5 font-semibold text-muted-foreground text-xs w-10">สถานะ</th>
                    </tr>
                  </thead>
                  <tbody>
                    {allRows.map((row) => {
                      const effectiveId = getEffectiveStudentId(row);
                      const isOverridden = !!overrides[String(row.row)];
                      const isMatched = !!effectiveId;

                      return (
                        <tr
                          key={row.row}
                          className={cn(
                            "border-t border-border hover:bg-muted/30 transition-colors",
                            !isMatched && "bg-red-50/40 dark:bg-red-950/20"
                          )}
                        >
                          <td className="text-center px-2 py-2 text-xs text-muted-foreground">{row.row + 1}</td>
                          <td className="px-3 py-2 text-foreground font-medium text-xs">{row.excel_name || "-"}</td>
                          <td className="text-center px-2 py-2 text-xs text-muted-foreground">{row.excel_no || "-"}</td>
                          <td className="text-center px-2 py-2">
                            <ArrowRight className="w-3.5 h-3.5 text-muted-foreground/50 mx-auto" />
                          </td>
                          <td className="px-3 py-2">
                            <select
                              value={effectiveId}
                              onChange={(e) => handleOverride(row.row, e.target.value)}
                              className={cn(
                                "w-full border rounded-lg px-2.5 py-1.5 text-xs focus:ring-2 focus:ring-emerald-300 outline-none bg-transparent transition-all",
                                isMatched
                                  ? "border-emerald-500 ring-1 ring-emerald-200 dark:ring-emerald-900 font-medium text-emerald-900 dark:text-emerald-300 bg-emerald-50/30 dark:bg-emerald-950/20"
                                  : "border-red-300 dark:border-red-800 bg-red-50/30 dark:bg-red-950/20"
                              )}
                            >
                              <option value="">— ไม่จับคู่ —</option>
                              {filteredDbStudents.map((s) => (
                                <option key={s.id} value={s.id}>
                                  {s.name} ({s.anonymized_id})
                                </option>
                              ))}
                            </select>
                          </td>
                          <td className="text-center px-2 py-2">
                            {isMatched ? (
                              <span className="text-xs font-bold px-2 py-0.5 rounded-full inline-block min-w-[42px] bg-emerald-100 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300">
                                {isOverridden ? "100%" : `${(row as any).confidence || 100}%`}
                              </span>
                            ) : (
                              <span className="text-xs text-red-400 dark:text-red-500 font-medium">—</span>
                            )}
                          </td>
                          <td className="text-center px-2 py-2">
                            {isMatched ? (
                              <CheckCircle className="w-4 h-4 text-emerald-500 mx-auto" />
                            ) : (
                              <AlertTriangle className="w-4 h-4 text-red-400 mx-auto" />
                            )}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>}

            {/* Action Buttons */}
            <div className="flex items-center justify-between pt-2 sticky bottom-0 bg-card pb-2">
              <p className="text-xs text-muted-foreground">
                สามารถเปลี่ยนการจับคู่ได้โดยคลิกที่ dropdown ในตารางด้านบน
              </p>
              <div className="flex items-center gap-3">
                <button
                  onClick={onClose}
                  className="px-4 py-2 text-sm font-medium text-muted-foreground hover:text-foreground border border-border rounded-xl hover:bg-muted/30 transition-all"
                >
                  ยกเลิก
                </button>
                <button
                  onClick={() => onConfirm(overrides, itemMappings)}
                  disabled={uploading}
                  className="px-6 py-2 text-sm font-bold text-white bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 disabled:cursor-not-allowed rounded-xl transition-all shadow-md flex items-center gap-2"
                >
                  {uploading ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin" />
                      กำลังบันทึก...
                    </>
                  ) : (
                    <>
                      <CheckCircle className="w-4 h-4" />
                      ยืนยันการนำเข้าข้อมูล
                    </>
                  )}
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
