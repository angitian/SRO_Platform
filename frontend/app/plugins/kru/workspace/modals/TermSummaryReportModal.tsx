"use client";

import React, { useCallback, useMemo, useState } from "react";
import {
  X, Copy, Check, Download, Loader2, Sparkles, AlertCircle,
  ChevronDown, ChevronRight, FileText, FileSpreadsheet, Users,
} from "lucide-react";
import type { TermSummaryPayload, TermSummaryStudent } from "@/lib/kru-api";
import { kruApi } from "@/lib/kru-api";

export interface TermSummaryReportModalProps {
  open: boolean;
  onClose: () => void;
  payload: TermSummaryPayload | null;
}

type TabKey = "overview" | "individual";
type FilterKey = "all" | "high" | "medium" | "low";

export function TermSummaryReportModal({ open, onClose, payload }: TermSummaryReportModalProps) {
  const [activeTab, setActiveTab] = useState<TabKey>("overview");
  const [copied, setCopied] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [downloadError, setDownloadError] = useState<string | null>(null);
  const [filter, setFilter] = useState<FilterKey>("all");
  const [expanded, setExpanded] = useState<Set<string>>(new Set());

  const handleCopy = useCallback(async () => {
    if (!payload) return;
    const text = buildCopyText(payload);
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // Fallback for older browsers
      const ta = document.createElement("textarea");
      ta.value = text;
      document.body.appendChild(ta);
      ta.select();
      try {
        document.execCommand("copy");
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
      } catch {
        // silent
      }
      document.body.removeChild(ta);
    }
  }, [payload]);

  const handleDownloadPdf = useCallback(async () => {
    if (!payload) return;
    setDownloading(true);
    setDownloadError(null);
    try {
      const res = await kruApi.downloadTermSummaryPdf({
        course_id: payload.meta.course_id,
        academic_year: payload.meta.academic_year || undefined,
        semester: payload.meta.semester || undefined,
        class_id: payload.meta.class_id || undefined,
      });
      const blob = new Blob([res.data as any], { type: "application/pdf" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      const courseName = (payload.meta.course_name || "course").replace(/\s+/g, "_");
      a.download = `term_summary_${courseName}_T${payload.meta.semester || "x"}_${payload.meta.academic_year || "x"}.pdf`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } catch (err: any) {
      const msg = err?.response?.data?.detail || err?.message || "ดาวน์โหลด PDF ไม่สำเร็จ";
      setDownloadError(msg);
    } finally {
      setDownloading(false);
    }
  }, [payload]);

  const handleDownloadStudents = useCallback(async (format: "excel" | "pdf") => {
    if (!payload) return;
    setDownloading(true);
    setDownloadError(null);
    try {
      const res = await kruApi.downloadTermSummaryStudents(
        {
          course_id: payload.meta.course_id,
          academic_year: payload.meta.academic_year || undefined,
          semester: payload.meta.semester || undefined,
          class_id: payload.meta.class_id || undefined,
        },
        format,
      );
      const mime = format === "excel"
        ? "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        : "application/pdf";
      const blob = new Blob([res.data as any], { type: mime });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      const courseName = (payload.meta.course_name || "course").replace(/\s+/g, "_");
      const ext = format === "excel" ? "xlsx" : "pdf";
      a.download = `term_students_${courseName}_T${payload.meta.semester || "x"}_${payload.meta.academic_year || "x"}.${ext}`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } catch (err: any) {
      const msg = err?.response?.data?.detail || err?.message || `ดาวน์โหลด${format === "excel" ? " Excel" : " PDF"} ไม่สำเร็จ`;
      setDownloadError(msg);
    } finally {
      setDownloading(false);
    }
  }, [payload]);

  const students = useMemo(() => payload?.students ?? [], [payload]);
  const counts = useMemo(() => ({
    all: students.length,
    high: students.filter((s) => s.status === "high").length,
    medium: students.filter((s) => s.status === "medium").length,
    low: students.filter((s) => s.status === "low").length,
  }), [students]);

  const filteredStudents = useMemo(() => {
    if (filter === "all") return students;
    return students.filter((s) => s.status === filter);
  }, [students, filter]);

  const toggleExpand = useCallback((id: string) => {
    setExpanded((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }, []);

  if (!open || !payload) return null;

  const meta = payload.meta;
  const fmtDate = (iso?: string | null) => {
    if (!iso) return "-";
    try {
      return new Date(iso).toLocaleString("th-TH", { dateStyle: "long", timeStyle: "short" });
    } catch {
      return iso;
    }
  };

  const tabBtn = (key: TabKey, label: string, gradient: string) => (
    <button
      onClick={() => { setActiveTab(key); setDownloadError(null); }}
      className={`flex items-center gap-1.5 px-4 py-2 text-xs font-semibold rounded-xl border transition-all ${
        activeTab === key
          ? `${gradient} text-white border-transparent shadow-sm`
          : "text-muted-foreground bg-muted/40 hover:bg-muted border-border"
      }`}
    >
      {label}
    </button>
  );

  return (
    <div
      className="fixed inset-0 bg-black/70 backdrop-blur-sm z-50 flex items-center justify-center p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="term-summary-title"
    >
      <div
        className="bg-card text-card-foreground border border-border rounded-2xl shadow-2xl w-full max-w-5xl mx-4 max-h-[95vh] overflow-y-auto"
        onClick={(e) => e.stopPropagation()}
      >
        {/* ── Header ── */}
        <div className="sticky top-0 bg-card border-b border-border px-6 py-4 z-10">
          <div className="flex items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-gradient-to-br from-purple-100 to-indigo-100 dark:from-purple-950/60 dark:to-indigo-950/60 rounded-xl flex items-center justify-center border border-purple-200 dark:border-purple-800">
                <Sparkles className="w-5 h-5 text-purple-600 dark:text-purple-400" aria-hidden />
              </div>
              <div>
                <h2 id="term-summary-title" className="text-base font-bold text-foreground">รายงานสรุปผลรายเทอมด้วย AI</h2>
                <p className="text-xs text-muted-foreground">
                  {meta.course_name || "-"} · ภาคเรียนที่ {meta.semester || "-"} ปีการศึกษา {meta.academic_year || "-"}
                  {meta.class_name ? ` · ${meta.class_name}` : " · ทุกห้องเรียน"}
                </p>
              </div>
            </div>
            <button
              onClick={onClose}
              className="text-muted-foreground hover:text-foreground p-1.5 rounded-lg hover:bg-muted transition-all"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          {/* Tab navigation */}
          <div className="flex items-center gap-2 mt-3">
            {tabBtn("overview", "📊 ภาพรวมห้องเรียน", "bg-gradient-to-r from-purple-600 to-indigo-600")}
            {tabBtn(
              "individual",
              `👤 วินิจฉัยรายบุคคล (${meta.total_students ?? 0} คน)`,
              "bg-gradient-to-r from-emerald-600 to-teal-600",
            )}
          </div>
        </div>

        <div className="px-6 py-5 space-y-6">
          {downloadError && (
            <div className="flex items-center gap-2 text-xs text-red-700 dark:text-red-300 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 rounded-lg p-3">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{downloadError}</span>
            </div>
          )}

          {activeTab === "overview" && (
            <OverviewTab
              payload={payload}
              copied={copied}
              downloading={downloading}
              onCopy={handleCopy}
              onDownloadPdf={handleDownloadPdf}
              fmtDate={fmtDate}
            />
          )}

          {activeTab === "individual" && (
            <IndividualTab
              students={filteredStudents}
              counts={counts}
              filter={filter}
              setFilter={setFilter}
              expanded={expanded}
              toggleExpand={toggleExpand}
              downloading={downloading}
              onExportPdf={() => handleDownloadStudents("pdf")}
              onExportExcel={() => handleDownloadStudents("excel")}
            />
          )}
        </div>
      </div>
    </div>
  );
}

// ─────────────────────────────────────────────────────────────────────────────
// Tab 1: Class Overview
// ─────────────────────────────────────────────────────────────────────────────

function OverviewTab({
  payload, copied, downloading, onCopy, onDownloadPdf, fmtDate,
}: {
  payload: TermSummaryPayload;
  copied: boolean;
  downloading: boolean;
  onCopy: () => void;
  onDownloadPdf: () => void;
  fmtDate: (iso?: string | null) => string;
}) {
  const meta = payload.meta;
  const summary = payload.summary;

  return (
    <>
      {/* Action controls */}
      <div className="flex items-center justify-end gap-2">
        <button
          onClick={onCopy}
          className="flex items-center gap-1.5 px-3 py-2 text-xs font-semibold text-foreground bg-muted hover:bg-accent border border-border rounded-xl transition-all"
        >
          {copied ? <Check className="w-3.5 h-3.5 text-emerald-600" /> : <Copy className="w-3.5 h-3.5" />}
          {copied ? "คัดลอกแล้ว" : "คัดลอกรายงาน"}
        </button>
        <button
          onClick={onDownloadPdf}
          disabled={downloading}
          className="flex items-center gap-1.5 px-3 py-2 text-xs font-semibold text-white bg-purple-600 hover:bg-purple-700 dark:bg-purple-600 dark:hover:bg-purple-500 border border-purple-700 rounded-xl disabled:opacity-50 transition-all shadow-sm"
        >
          {downloading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Download className="w-3.5 h-3.5" />}
          ส่งออก PDF สรุปภาพรวม
        </button>
      </div>

      {/* Header stats */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <HeaderStat label="นักเรียนที่ประเมิน" value={String(meta.total_students ?? 0)} />
        <HeaderStat label="ค่าเฉลี่ยรวม" value={(meta.class_mean ?? 0).toFixed(2)} />
        <HeaderStat label="อัตราสอบผ่าน" value={`${(meta.pass_rate ?? 0).toFixed(1)}%`} />
        <HeaderStat label="ประมวลผลล่าสุด" value={fmtDate(meta.generated_at || meta.last_evaluated_at)} small />
      </div>

      {summary._error && (
        <div className="flex items-center gap-2 text-xs text-amber-700 dark:text-amber-300 bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 rounded-lg p-3">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>AI แจ้งเตือน: {summary._error}</span>
        </div>
      )}

      {/* Section 1: Overall narrative + วPA action plan */}
      <section className="space-y-3">
        <h3 className="text-sm font-bold text-foreground flex items-center gap-2">
          <span className="w-1.5 h-4 bg-purple-600 rounded-full" />
          ภาพรวมผลสัมฤทธิ์และพฤติกรรมการเรียนรู้
        </h3>
        <p className="text-sm text-foreground/90 leading-relaxed whitespace-pre-line">
          {summary.overall_narrative || "-"}
        </p>

        {summary.pa_action_plan && summary.pa_action_plan.length > 0 && (
          <div className="bg-purple-50 dark:bg-purple-950/40 border border-purple-200 dark:border-purple-800 rounded-xl p-4">
            <p className="text-xs font-bold text-purple-800 dark:text-purple-300 mb-2">
              📝 ข้อตกลงและแผนปฏิบัติการ วPA
            </p>
            <ol className="space-y-2">
              {summary.pa_action_plan.map((item, i) => (
                <li key={i} className="text-sm text-purple-900 dark:text-purple-200 flex gap-2">
                  <span className="font-bold text-purple-600 dark:text-purple-400 shrink-0">{i + 1}.</span>
                  <span>{item.action || "-"}</span>
                </li>
              ))}
            </ol>
          </div>
        )}
      </section>

      {/* Section 2: Strengths & Critical gaps (two-column) */}
      <section className="space-y-3">
        <h3 className="text-sm font-bold text-foreground flex items-center gap-2">
          <span className="w-1.5 h-4 bg-emerald-600 rounded-full" />
          จุดแข็งและจุดวิกฤตที่ต้องพัฒนา
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {/* Strengths */}
          <div className="bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 rounded-xl p-4">
            <p className="text-sm font-bold text-emerald-800 dark:text-emerald-300 mb-3">🟢 จุดแข็ง</p>
            <div className="space-y-3">
              {(summary.strengths || []).length === 0 && (
                <p className="text-xs text-muted-foreground">ไม่พบจุดแข็งที่บันทึกไว้</p>
              )}
              {(summary.strengths || []).map((s, i) => (
                <div key={i} className="space-y-1">
                  <span className="inline-block text-xxs font-semibold text-emerald-700 dark:text-emerald-300 bg-emerald-100 dark:bg-emerald-900/50 rounded-full px-2 py-0.5">
                    {s.title || `จุดแข็ง ${i + 1}`}
                  </span>
                  <p className="text-xs text-emerald-900 dark:text-emerald-200 leading-relaxed">
                    {s.description || "-"}
                  </p>
                </div>
              ))}
            </div>
          </div>

          {/* Critical gaps */}
          <div className="bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 rounded-xl p-4">
            <p className="text-sm font-bold text-red-800 dark:text-red-300 mb-3">🔴 จุดวิกฤตที่ต้องพัฒนา</p>
            <div className="space-y-3">
              {(summary.critical_gaps || []).length === 0 && (
                <p className="text-xs text-muted-foreground">ไม่พบจุดวิกฤตที่บันทึกไว้</p>
              )}
              {(summary.critical_gaps || []).map((g, i) => (
                <div key={i} className="space-y-1">
                  <span className="inline-block text-xxs font-semibold text-red-700 dark:text-red-300 bg-red-100 dark:bg-red-900/50 rounded-full px-2 py-0.5">
                    {g.indicator || `จุดวิกฤต ${i + 1}`}
                  </span>
                  <p className="text-xs text-red-900 dark:text-red-200 leading-relaxed">
                    {g.description || "-"}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* Section 3: Remedial suggestions */}
      {summary.remedial_suggestions && summary.remedial_suggestions.length > 0 && (
        <section className="space-y-3">
          <h3 className="text-sm font-bold text-foreground flex items-center gap-2">
            <span className="w-1.5 h-4 bg-amber-600 rounded-full" />
            หัวข้อซ่อมเสริมสำหรับนักเรียนกลุ่มเสี่ยง (Red zone: {meta.red_zone_count ?? 0} คน)
          </h3>
          <div className="space-y-2">
            {summary.remedial_suggestions.map((r, i) => (
              <div
                key={i}
                className="bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 rounded-xl p-3"
              >
                <p className="text-sm font-semibold text-amber-800 dark:text-amber-300">{r.topic || "-"}</p>
                <p className="text-xs text-amber-900 dark:text-amber-200 mt-1 leading-relaxed">
                  {r.focus || "-"}
                </p>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Section 4: Indicator & Bloom mastery (optional) */}
      {meta.indicator_mastery && meta.indicator_mastery.length > 0 && (
        <section className="space-y-3">
          <h3 className="text-sm font-bold text-foreground flex items-center gap-2">
            <span className="w-1.5 h-4 bg-indigo-600 rounded-full" />
            ตัวชี้วัด OBEC (เรียงจากอ่อนไปแข็ง)
          </h3>
          <div className="flex flex-wrap gap-2">
            {meta.indicator_mastery.map((ind, i) => (
              <span
                key={i}
                className={`text-xxs font-medium rounded-full px-2.5 py-1 border ${
                  ind.struggling
                    ? "bg-red-50 dark:bg-red-950/40 text-red-700 dark:text-red-300 border-red-200 dark:border-red-800"
                    : "bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 border-emerald-200 dark:border-emerald-800"
                }`}
                title={`p=${ind.avg_p} · ${ind.item_count} ข้อ${ind.bloom ? ` · Bloom: ${ind.bloom}` : ""}`}
              >
                {ind.code} (p={ind.avg_p.toFixed(2)})
              </span>
            ))}
          </div>
        </section>
      )}
    </>
  );
}

// ─────────────────────────────────────────────────────────────────────────────
// Tab 2: Individual Diagnosis
// ─────────────────────────────────────────────────────────────────────────────

const STATUS_BADGE: Record<TermSummaryStudent["status"], { label: string; cls: string }> = {
  high: { label: "🟢 เก่ง", cls: "text-emerald-700 dark:text-emerald-300 bg-emerald-100 dark:bg-emerald-900/50" },
  medium: { label: "🟡 ปานกลาง", cls: "text-amber-700 dark:text-amber-300 bg-amber-100 dark:bg-amber-900/50" },
  low: { label: "🟠 ปรับปรุง", cls: "text-orange-700 dark:text-orange-300 bg-orange-100 dark:bg-orange-900/50" },
};

function IndividualTab({
  students, counts, filter, setFilter, expanded, toggleExpand,
  downloading, onExportPdf, onExportExcel,
}: {
  students: TermSummaryStudent[];
  counts: { all: number; high: number; medium: number; low: number };
  filter: FilterKey;
  setFilter: (f: FilterKey) => void;
  expanded: Set<string>;
  toggleExpand: (id: string) => void;
  downloading: boolean;
  onExportPdf: () => void;
  onExportExcel: () => void;
}) {
  const pills: Array<{ key: FilterKey; label: string; n: number }> = [
    { key: "all", label: "ทั้งหมด", n: counts.all },
    { key: "high", label: "กลุ่มเก่ง", n: counts.high },
    { key: "medium", label: "ปานกลาง", n: counts.medium },
    { key: "low", label: "กลุ่มเสี่ยง", n: counts.low },
  ];

  return (
    <>
      {/* Filter pills + export controls */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          {pills.map((p) => (
            <button
              key={p.key}
              onClick={() => setFilter(p.key)}
              className={`text-xxs font-semibold rounded-full px-3 py-1.5 border transition-all ${
                filter === p.key
                  ? "bg-gradient-to-r from-emerald-600 to-teal-600 text-white border-transparent shadow-sm"
                  : "text-muted-foreground bg-muted/40 hover:bg-muted border-border"
              }`}
            >
              {p.label} ({p.n})
            </button>
          ))}
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={onExportPdf}
            disabled={downloading || counts.all === 0}
            className="flex items-center gap-1.5 px-3 py-2 text-xs font-semibold text-white bg-rose-600 hover:bg-rose-700 dark:bg-rose-600 dark:hover:bg-rose-500 border border-rose-700 rounded-xl disabled:opacity-50 transition-all shadow-sm"
            title="ส่งออกรายงานรายบุคคลทุกคนเป็น PDF"
          >
            {downloading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <FileText className="w-3.5 h-3.5" />}
            ส่งออก PDF
          </button>
          <button
            onClick={onExportExcel}
            disabled={downloading || counts.all === 0}
            className="flex items-center gap-1.5 px-3 py-2 text-xs font-semibold text-white bg-emerald-600 hover:bg-emerald-700 dark:bg-emerald-600 dark:hover:bg-emerald-500 border border-emerald-700 rounded-xl disabled:opacity-50 transition-all shadow-sm"
            title="ส่งออกรายงานรายบุคคลทุกคนเป็น Excel"
          >
            {downloading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <FileSpreadsheet className="w-3.5 h-3.5" />}
            ส่งออก Excel
          </button>
        </div>
      </div>

      {/* Student list */}
      {students.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-12 text-center">
          <Users className="w-10 h-10 text-muted-foreground/40 mb-3" />
          <p className="text-sm text-muted-foreground">
            ไม่พบนักเรียนในกลุ่มที่เลือก หรือยังไม่มีข้อมูลรายบุคคลสำหรับรายเทอมนี้
          </p>
          <p className="text-xxs text-muted-foreground/70 mt-1">
            ลองเปลี่ยนตัวกรอง หรือกำหนดการวิเคราะห์สรุปผลรายเทอมใหม่อีกครั้ง
          </p>
        </div>
      ) : (
        <div className="space-y-2 max-h-[60vh] overflow-y-auto pr-1">
          {students.map((s, i) => {
            const id = s.anonymized_id || `__idx_${i}`;
            const isOpen = expanded.has(id);
            const badge = STATUS_BADGE[s.status] || STATUS_BADGE.low;
            const no = s.student_no ?? i + 1;
            return (
              <StudentCard
                key={id}
                student={s}
                no={no}
                isOpen={isOpen}
                badge={badge}
                onToggle={() => toggleExpand(id)}
              />
            );
          })}
        </div>
      )}
    </>
  );
}

function StudentCard({
  student, no, isOpen, badge, onToggle,
}: {
  student: TermSummaryStudent;
  no: number;
  isOpen: boolean;
  badge: { label: string; cls: string };
  onToggle: () => void;
}) {
  return (
    <div className="border border-border rounded-xl bg-card overflow-hidden transition-all hover:border-emerald-300 dark:hover:border-emerald-700">
      {/* Card header */}
      <button
        onClick={onToggle}
        className="w-full flex items-center gap-3 px-4 py-3 text-left hover:bg-muted/40 transition-colors"
      >
        {isOpen ? <ChevronDown className="w-4 h-4 text-muted-foreground shrink-0" /> : <ChevronRight className="w-4 h-4 text-muted-foreground shrink-0" />}
        <span className="text-xs font-bold text-muted-foreground w-10 shrink-0">เลขที่ {no}</span>
        <span className="text-sm font-semibold text-foreground flex-1 truncate">
          {student.student_name || `รหัส ${student.anonymized_id}`}
        </span>
        <span className={`text-xxs font-semibold rounded-full px-2 py-0.5 ${badge.cls}`}>
          {badge.label}
        </span>
        <span className="text-xxs text-muted-foreground shrink-0">
          เฉลี่ย {student.avg_pct.toFixed(1)}% · {student.assessment_count} ครั้ง
        </span>
      </button>

      {/* Expanded content */}
      {isOpen && (
        <div className="px-4 pb-4 space-y-3 border-t border-border bg-muted/10">
          {/* Indicator mastery */}
          <div className="space-y-2">
            <p className="text-xxs font-bold text-foreground/80">ความเชี่ยวชาญตัวชี้วัด</p>
            {student.indicator_mastery.length === 0 ? (
              <p className="text-xxs text-muted-foreground">ไม่มีข้อมูลตัวชี้วัดรายบุคคล</p>
            ) : (
              <div className="space-y-1.5">
                {student.indicator_mastery.map((ind, idx) => {
                  const barColor = ind.pct >= 60 ? "bg-emerald-500" : ind.pct < 50 ? "bg-rose-500" : "bg-amber-500";
                  return (
                    <div key={idx} className="flex items-center gap-2">
                      <span className="text-xxs text-muted-foreground w-32 shrink-0 truncate" title={ind.code}>
                        {ind.code}
                      </span>
                      <div className="flex-1 h-2 bg-muted rounded-full overflow-hidden">
                        <div className={`h-full ${barColor} rounded-full transition-all`} style={{ width: `${Math.min(100, ind.pct)}%` }} />
                      </div>
                      <span className="text-xxs font-semibold text-foreground w-10 text-right">{ind.pct.toFixed(0)}%</span>
                    </div>
                  );
                })}
              </div>
            )}
          </div>

          {/* Bloom mastery */}
          <div className="space-y-2">
            <p className="text-xxs font-bold text-foreground/80">ระดับความคิด Bloom</p>
            {student.bloom_mastery.length === 0 ? (
              <p className="text-xxs text-muted-foreground">ไม่มีข้อมูล Bloom รายบุคคล</p>
            ) : (
              <div className="flex flex-wrap gap-1.5">
                {student.bloom_mastery.map((b, idx) => (
                  <span
                    key={idx}
                    className={`text-xxs font-medium rounded-full px-2 py-0.5 border ${
                      b.passed
                        ? "bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 border-emerald-200 dark:border-emerald-800"
                        : "bg-rose-50 dark:bg-rose-950/40 text-rose-700 dark:text-rose-300 border-rose-200 dark:border-rose-800"
                    }`}
                    title={`${b.pct.toFixed(0)}%`}
                  >
                    {b.bloom} {b.passed ? "🟢 ผ่าน" : "🔴 ปรับปรุง"}
                  </span>
                ))}
              </div>
            )}
          </div>

          {/* AI feedback */}
          <div className="bg-purple-50 dark:bg-purple-950/40 border border-purple-200 dark:border-purple-800 rounded-xl p-3 space-y-2">
            <p className="text-xxs font-bold text-purple-800 dark:text-purple-300">🤖 วินิจฉัย AI รายบุคคล</p>
            {student.feedback ? (
              <>
                <FeedbackLine label="🟢 จุดแข็ง" text={student.feedback.behavioral_strength} color="emerald" />
                <FeedbackLine label="🔴 จุดวิกฤต" text={student.feedback.behavioral_weakness} color="rose" />
                <FeedbackLine label="📝 แนวทางซ่อมเสริม (วPA)" text={student.feedback.wpa_individual_plan} color="amber" />
              </>
            ) : (
              <p className="text-xxs text-muted-foreground italic">
                ยังไม่มีข้อมูลวินิจฉัย AI — รัน AI วินิจฉัยในแท็บรายงานชุดสอบก่อน
              </p>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

function FeedbackLine({ label, text, color }: { label: string; text?: string | null; color: "emerald" | "rose" | "amber" }) {
  const colorCls = {
    emerald: "text-emerald-700 dark:text-emerald-300",
    rose: "text-rose-700 dark:text-rose-300",
    amber: "text-amber-700 dark:text-amber-300",
  }[color];
  return (
    <div className="space-y-0.5">
      <p className={`text-xxs font-bold ${colorCls}`}>{label}</p>
      <p className="text-xs text-foreground/90 leading-relaxed whitespace-pre-line">
        {text || "-"}
      </p>
    </div>
  );
}

// ─────────────────────────────────────────────────────────────────────────────
// Shared helpers
// ─────────────────────────────────────────────────────────────────────────────

function HeaderStat({ label, value, small }: { label: string; value: string; small?: boolean }) {
  return (
    <div className="bg-muted/50 dark:bg-muted/20 rounded-xl p-3 text-center">
      <p className={`${small ? "text-xs" : "text-base"} font-bold text-foreground leading-tight`}>{value}</p>
      <p className="text-xxs text-muted-foreground mt-0.5">{label}</p>
    </div>
  );
}

function buildCopyText(payload: TermSummaryPayload): string {
  const m = payload.meta;
  const s = payload.summary;
  const lines: string[] = [];
  lines.push("=== รายงานสรุปผลรายเทอมด้วย AI ===");
  lines.push(`รายวิชา: ${m.course_name || "-"}`);
  lines.push(`ภาคเรียนที่ ${m.semester || "-"} ปีการศึกษา ${m.academic_year || "-"}`);
  lines.push(`ห้องเรียน: ${m.class_name || "ทุกห้องเรียน"}`);
  lines.push(`นักเรียนที่ประเมิน: ${m.total_students}`);
  lines.push(`ค่าเฉลี่ย: ${(m.class_mean ?? 0).toFixed(2)} | SD: ${(m.class_sd ?? 0).toFixed(2)} | อัตราสอบผ่าน: ${(m.pass_rate ?? 0).toFixed(1)}%`);
  lines.push(`Red zone: ${m.red_zone_count} คน`);
  lines.push("");
  lines.push("=== ภาพรวมผลสัมฤทธิ์และพฤติกรรมการเรียนรู้ ===");
  lines.push(s.overall_narrative || "-");
  lines.push("");
  lines.push("=== ข้อตกลงและแผนปฏิบัติการ วPA ===");
  (s.pa_action_plan || []).forEach((a, i) => lines.push(`${i + 1}. ${a.action || "-"}`));
  lines.push("");
  lines.push("=== จุดแข็ง ===");
  (s.strengths || []).forEach((st, i) => {
    lines.push(`- ${st.title || `จุดแข็ง ${i + 1}`}: ${st.description || "-"}`);
  });
  lines.push("");
  lines.push("=== จุดวิกฤตที่ต้องพัฒนา ===");
  (s.critical_gaps || []).forEach((g, i) => {
    lines.push(`- ${g.indicator || `จุดวิกฤต ${i + 1}`}: ${g.description || "-"}`);
  });
  lines.push("");
  lines.push("=== หัวข้อซ่อมเสริม (Red zone) ===");
  (s.remedial_suggestions || []).forEach((r) => {
    lines.push(`- ${r.topic || "-"}`);
    if (r.focus) lines.push(`  ${r.focus}`);
  });
  return lines.join("\n");
}
