"use client";

import { useState, useMemo, useEffect } from "react";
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
  } | null;
  loading: boolean;
  onConfirm: (overrides: Record<string, string>, itemColumnMappings: Record<string, string>) => void;
  uploading: boolean;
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
  const [itemMappings, setItemMappings] = useState<Record<string, string>>({});
  const [studentSearch, setStudentSearch] = useState<string>("");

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

  const filteredDbStudents = useMemo(() => {
    if (!previewData) return [];
    if (!studentSearch.trim()) return previewData.db_students;
    const q = studentSearch.toLowerCase().trim();
    return previewData.db_students.filter(
      (s) =>
        (s.name || "").toLowerCase().includes(q) ||
        (s.anonymized_id || "").toLowerCase().includes(q)
    );
  }, [previewData, studentSearch]);

  if (!open) return null;

  const matchRate = previewData?.match_rate ?? 0;
  const rateColor =
    matchRate >= 80 ? "bg-emerald-500" : matchRate >= 60 ? "bg-amber-500" : "bg-red-500";
  const rateTextColor =
    matchRate >= 80 ? "text-emerald-600" : matchRate >= 60 ? "text-amber-600" : "text-red-600";
  const rateBgColor =
    matchRate >= 80 ? "bg-emerald-50 border-emerald-200" : matchRate >= 60 ? "bg-amber-50 border-amber-200" : "bg-red-50 border-red-200";

  const handleOverride = (row: number, studentId: string) => {
    setOverrides((prev) => ({ ...prev, [String(row)]: studentId }));
  };

  const getEffectiveStudentId = (row: { row: number; matched_student_id?: string }) => {
    return overrides[String(row.row)] || row.matched_student_id || "";
  };

  const mappedItemCount = Object.values(itemMappings).filter((v) => v).length;
  const totalItems = previewData?.assessment_items?.length || 0;
  const itemMappingRate = totalItems > 0 ? Math.round((mappedItemCount / totalItems) * 100) : 0;

  return (
    <div className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4">
      <div
        className="bg-card text-card-foreground rounded-2xl shadow-2xl w-full max-w-5xl mx-4 max-h-[92vh] overflow-y-auto"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="sticky top-0 bg-card border-b border-border px-6 py-4 flex items-center justify-between z-10">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-indigo-100 dark:bg-indigo-950/50 rounded-xl flex items-center justify-center">
              <UserCheck className="w-5 h-5 text-indigo-600 dark:text-indigo-400" />
            </div>
            <div>
              <h2 className="text-base font-bold text-foreground">ตรวจสอบการจับคู่ข้อมูลก่อนนำเข้า</h2>
              <p className="text-xs text-muted-foreground">เปรียบเทียบข้อมูลจากไฟล์กับระบบ และปรับเปลี่ยนได้ก่อนบันทึก</p>
            </div>
          </div>
          <button onClick={onClose} className="text-muted-foreground hover:text-foreground p-1">
            <X className="w-5 h-5" />
          </button>
        </div>

        {loading ? (
          <div className="flex flex-col items-center justify-center py-24">
            <Loader2 className="w-10 h-10 text-indigo-500 animate-spin mb-4" />
            <p className="text-sm font-medium text-muted-foreground">กำลังประมวลผลไฟล์และจับคู่ข้อมูล...</p>
            <p className="text-xs text-muted-foreground mt-1">ระบบกำลังสกัดหัวตาราง ถอดรหัสชื่อนักเรียน และทำ Fuzzy Match</p>
          </div>
        ) : !previewData ? (
          <div className="py-20 text-center text-muted-foreground text-sm">ไม่มีข้อมูลตัวอย่าง</div>
        ) : (
          <div className="px-6 py-4 space-y-5">
            {/* ── Match Rate Indicator Bar ── */}
            <div className={cn("flex items-center justify-between rounded-xl border px-4 py-3", rateBgColor)}>
              <div className="flex items-center gap-3">
                <div className="flex-1 w-56 h-3 bg-white/60 dark:bg-black/30 rounded-full overflow-hidden">
                  <div
                    className={cn("h-full rounded-full transition-all duration-700 ease-out", rateColor)}
                    style={{ width: `${matchRate}%` }}
                  />
                </div>
                <span className={cn("text-lg font-bold", rateTextColor)}>{matchRate}%</span>
              </div>
              <div className="text-right">
                <p className="text-xs font-semibold text-foreground">
                  {previewData.matches.length} จับคู่แล้ว · {previewData.unmatched.length} ยังไม่จับคู่
                </p>
                <p className="text-xxs text-muted-foreground">รวม {previewData.total_rows} แถวในไฟล์</p>
              </div>
            </div>

            {/* Warning */}
            {previewData.warning && (
              <div className="flex items-start gap-2 bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 rounded-xl px-4 py-3">
                <AlertTriangle className="w-4 h-4 text-amber-600 dark:text-amber-400 shrink-0 mt-0.5" />
                <p className="text-xs font-medium text-amber-700 dark:text-amber-400">{previewData.warning}</p>
              </div>
            )}

            {/* Detected Columns Summary */}
            <div className="bg-muted/50 border border-border rounded-xl p-3">
              <div className="flex items-center gap-2 mb-2">
                <FileSpreadsheet className="w-3.5 h-3.5 text-muted-foreground" />
                <p className="text-xs font-semibold text-muted-foreground">คอลัมน์ที่ตรวจพบในไฟล์:</p>
              </div>
              <div className="flex flex-wrap gap-2">
                <span className="text-xs bg-blue-100 dark:bg-blue-950/60 text-blue-700 dark:text-blue-300 px-2.5 py-1 rounded-full font-medium">
                  เลขที่: {previewData.columns_detected.student_no || "ไม่พบ"}
                </span>
                <span className="text-xs bg-indigo-100 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300 px-2.5 py-1 rounded-full font-medium">
                  ชื่อ: {previewData.columns_detected.student_name || "ไม่พบ"}
                </span>
                <span className="text-xs bg-emerald-100 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300 px-2.5 py-1 rounded-full font-medium">
                  คะแนน: {previewData.columns_detected.scores.length} คอลัมน์
                </span>
              </div>
            </div>

            {/* ════════════════ Zone 1: Assessment Item Mapping ════════════════ */}
            {previewData.assessment_items && previewData.assessment_items.length > 0 && (
              <div className="bg-gradient-to-br from-indigo-50/80 to-purple-50/40 dark:from-indigo-950/30 dark:to-purple-950/30 border border-indigo-200 dark:border-indigo-800 rounded-2xl p-4 space-y-3">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <div className="w-7 h-7 bg-indigo-600 rounded-lg flex items-center justify-center">
                      <ListChecks className="w-4 h-4 text-white" />
                    </div>
                    <div>
                      <p className="text-sm font-bold text-indigo-900 dark:text-indigo-300">🎯 จับคู่คอลัมน์คะแนนสอบรายข้อ (Item Mapping)</p>
                      <p className="text-xxs text-indigo-500 dark:text-indigo-400">เลือกคอลัมน์คะแนนจากไฟล์ที่ตรงกับข้อสอบในระบบ</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-bold text-indigo-700 dark:text-indigo-400">{mappedItemCount}/{totalItems}</span>
                    <div className="w-20 h-2 bg-indigo-100 dark:bg-indigo-950/60 rounded-full overflow-hidden">
                      <div
                        className="h-full bg-indigo-500 rounded-full transition-all duration-500"
                        style={{ width: `${itemMappingRate}%` }}
                      />
                    </div>
                  </div>
                </div>

                <div className="space-y-2 max-h-64 overflow-y-auto pr-1">
                  {previewData.assessment_items.map((item) => (
                    <div
                      key={item.id}
                      className="flex items-center gap-3 bg-card rounded-xl px-3 py-2.5 border border-indigo-100 dark:border-indigo-900/50 hover:border-indigo-300 dark:hover:border-indigo-700 transition-colors"
                    >
                      <div className="w-8 h-8 bg-indigo-100 dark:bg-indigo-950/60 rounded-lg flex items-center justify-center shrink-0">
                        <span className="text-xs font-bold text-indigo-700 dark:text-indigo-400">{item.question_no}</span>
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="text-xs font-semibold text-foreground truncate">
                          {item.title || `ข้อที่ ${item.question_no}`}
                        </p>
                        <div className="flex items-center gap-1.5 mt-0.5 flex-wrap">
                          <span className="text-xxs bg-muted text-muted-foreground px-1.5 py-0.5 rounded font-medium">
                            {item.max_points} คะแนน
                          </span>
                          {item.bloom_level && (
                            <span className="text-xxs bg-purple-100 dark:bg-purple-950/60 text-purple-700 dark:text-purple-300 px-1.5 py-0.5 rounded font-medium">
                              Bloom: {item.bloom_level}
                            </span>
                          )}
                          {item.obec_indicators && item.obec_indicators.length > 0 && (
                            item.obec_indicators.slice(0, 3).map((ind, i) => (
                              <span
                                key={i}
                                className="text-xxs bg-teal-100 dark:bg-teal-950/60 text-teal-700 dark:text-teal-300 px-1.5 py-0.5 rounded font-medium"
                              >
                                {ind}
                              </span>
                            ))
                          )}
                          {item.obec_indicators && item.obec_indicators.length > 3 && (
                            <span className="text-xxs text-teal-600 dark:text-teal-400 font-medium">
                              +{item.obec_indicators.length - 3}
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
            <div className="bg-gradient-to-br from-slate-50/80 to-blue-50/30 dark:from-muted/30 dark:to-blue-950/20 border border-slate-200 dark:border-border rounded-2xl p-4 space-y-3">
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
                {previewData.db_students.length > 10 && (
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
                      return (
                        <tr
                          key={row.row}
                          className={cn(
                            "border-t border-border hover:bg-muted/30 transition-colors",
                            row.status === "unmatched" && "bg-red-50/40 dark:bg-red-950/20"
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
                                "w-full border border-input rounded-lg px-2.5 py-1.5 text-xs focus:ring-2 focus:ring-indigo-300 outline-none bg-transparent transition-all",
                                isOverridden
                                  ? "border-indigo-400 ring-1 ring-indigo-200 font-medium text-indigo-900 dark:text-indigo-300"
                                  : row.status === "matched"
                                  ? "border-border"
                                  : "border-red-300 dark:border-red-800 bg-red-50/30 dark:bg-red-950/20"
                              )}
                            >
                              <option value="">— ไม่จับคู่ —</option>
                              {filteredDbStudents.map((s) => (
                                <option key={s.id} value={s.id}>
                                  {s.name || s.anonymized_id} ({s.anonymized_id})
                                </option>
                              ))}
                            </select>
                          </td>
                          <td className="text-center px-2 py-2">
                            {row.status === "matched" ? (
                              <span
                                className={cn(
                                  "text-xs font-bold px-2 py-0.5 rounded-full inline-block min-w-[42px]",
                                  row.confidence >= 90
                                    ? "bg-emerald-100 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300"
                                    : row.confidence >= 70
                                    ? "bg-amber-100 dark:bg-amber-950/60 text-amber-700 dark:text-amber-300"
                                    : "bg-red-100 dark:bg-red-950/60 text-red-700 dark:text-red-300"
                                )}
                              >
                                {row.confidence}%
                              </span>
                            ) : (
                              <span className="text-xs text-red-400 dark:text-red-500 font-medium">—</span>
                            )}
                          </td>
                          <td className="text-center px-2 py-2">
                            {effectiveId ? (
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
            </div>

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
