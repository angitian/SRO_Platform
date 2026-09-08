"use client";

import { useState, useEffect, useCallback } from "react";
import {
  Clock,
  FileText,
  ClipboardCheck,
  BarChart3,
  ChevronRight,
  AlertCircle,
  Loader2,
  CheckCircle2,
} from "lucide-react";
import { kruApi } from "@/lib/kru-api";
import { postgresApi } from "@/lib/api";
import { loadCoursesWithFallback } from "@/lib/course-source";

// ── Types ────────────────────────────────────────────────────────────────────
interface PendingItem {
  id: string;
  type: "lesson-plan" | "exam" | "score" | "consent";
  label: string;
  context: string; // course/subject name
  href: string;
  status: string;
  priority: "high" | "medium" | "low";
}

interface PendingTasksProps {
  /** Optional: limit the number of items shown. Default: 8 */
  maxItems?: number;
}

// ── Component ────────────────────────────────────────────────────────────────
export function PendingTasks({ maxItems = 8 }: PendingTasksProps) {
  const [items, setItems] = useState<PendingItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadPending = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const collected: PendingItem[] = [];

      // 1. Pending lesson plans (status = pending or needs_review)
      // Skip plans with no resolvable academic_context_id — otherwise the link
      // becomes `?course=` (empty) and the workspace shows a misleading
      // "ไม่พบห้องเรียน (id: )" error. Backend serializes null as the string
      // "None", so guard against both empty string and "None".
      try {
        const lpRes = await kruApi.getLessonPlans();
        const lpItems = (lpRes as any)?.data?.items || (lpRes as any)?.data || [];
        for (const lp of lpItems) {
          const status = (lp.status || "").toLowerCase();
          const ctxId = lp.academic_context_id;
          const hasCtx = ctxId && ctxId !== "None" && ctxId !== "null";
          if (
            (status === "pending" || status === "needs_review" || status === "processing" || status === "uploaded") &&
            hasCtx
          ) {
            collected.push({
              id: lp.id,
              type: "lesson-plan",
              label: lp.title || `แผนการสอน ${lp.lesson_number || ""}`.trim() || "แผนการสอน (ไม่มีชื่อ)",
              context: lp.academic_context_name || lp.subject_area || "—",
              href: `/plugins/kru/workspace?course=${ctxId}&tab=lesson-plan`,
              status,
              priority: status === "processing" ? "medium" : "high",
            });
          }
        }
      } catch {
        // lesson plans endpoint may fail if no courses yet — ignore
      }

      // 2. Pending assessment items / exams (status = pending or needs_review)
      // Skip items with no academic_context_id — otherwise the link becomes
      // `?course=` (empty) and the workspace shows a misleading
      // "ไม่พบห้องเรียน (id: )" error.
      try {
        const assessRes = await kruApi.getAssessmentItems();
        const assessItems = (assessRes as any)?.data?.items || (assessRes as any)?.data || [];
        const seenBatch = new Set<string>();
        for (const a of assessItems) {
          const status = (a.status || a.review_status || "").toLowerCase();
          const ctxId = a.academic_context_id;
          const hasCtx = ctxId && ctxId !== "None" && ctxId !== "null";
          if ((status === "pending" || status === "needs_review") && hasCtx) {
            const batchKey = a.batch_id || a.id;
            if (seenBatch.has(batchKey)) continue;
            seenBatch.add(batchKey);
            collected.push({
              id: a.id,
              type: "exam",
              label: a.title || `ข้อสอบ ${a.item_number || ""}`.trim() || "ข้อสอบ (ไม่มีชื่อ)",
              context: a.academic_context_name || "—",
              href: `/plugins/kru/workspace?course=${ctxId}&tab=assessment`,
              status,
              priority: "high",
            });
          }
        }
      } catch {
        // ignore
      }

      // 3. Courses with scores not yet analyzed (scores uploaded but no analysis run)
      // P16-audit (C2.9): classrooms first, academic_contexts fallback.
      try {
        const ctxItems = await loadCoursesWithFallback();
        for (const ctx of ctxItems) {
          // If course has exams but no score-analytics run, flag it
          // This is a heuristic — the backend doesn't expose a "needs analysis" flag
          const examCount = (ctx.raw?.exam_count || ctx.raw?.exams || 0) as number;
          const lastAnalysisAt = ctx.raw?.last_analysis_at;
          const scoresCount = (ctx.raw?.scores_count || 0) as number;
          if (examCount > 0 && (!lastAnalysisAt || scoresCount === 0)) {
            collected.push({
              id: ctx.id,
              type: "score",
              label: `วิเคราะห์คะแนน: ${ctx.name}`,
              context: ctx.subject_area || "—",
              href: `/plugins/kru/analytics?courseId=${ctx.id}&tab=single-factor&sub=score-analytics`,
              status: "not_analyzed",
              priority: "medium",
            });
          }
        }
      } catch {
        // ignore
      }

      // 4. Pending consent confirmations (documents without consent decision)
      // TeacherConsent rows are audit-trail records (CONSENT_FOR_MODEL_TRAINING,
      // etc.) and the /teacher-consents endpoint returns no academic_context_id
      // or course_name. A consent with no classroom_token and no
      // academic_context_id cannot resolve to a workspace course — emitting a
      // link here would produce `?course=` (empty) and the workspace would show
      // a misleading "ไม่พบห้องเรียน (id: )" error. Skip such rows; global
      // consents are not classroom-scoped work items.
      try {
        const consentRes = await postgresApi.get("/teacher-consents", {
          params: { status: "pending" },
        });
        const consentItems = (consentRes as any)?.data?.items || (consentRes as any)?.data || [];
        for (const c of consentItems) {
          const ctxId = c.academic_context_id;
          const token = c.classroom_token;
          // Prefer academic_context_id; fall back to classroom_token only when
          // it looks like a UUID (classroom ids are UUIDs). Empty/non-UUID
          // tokens cannot be used as ?course=.
          const courseRef =
            ctxId && ctxId !== "None" && ctxId !== "null"
              ? ctxId
              : token && /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(token)
                ? token
                : null;
          if (!courseRef) continue;
          collected.push({
            id: c.id,
            type: "consent",
            label: `ยืนยัน PDPA consent: ${c.document_title || c.dataset_name || "เอกสาร"}`,
            context: c.course_name || "—",
            href: `/plugins/kru/workspace?course=${courseRef}`,
            status: "pending",
            priority: "low",
          });
        }
      } catch {
        // consent endpoint may not exist yet — ignore
      }

      // Sort by priority (high → medium → low) then by type
      const priorityOrder = { high: 0, medium: 1, low: 2 };
      collected.sort((a, b) => priorityOrder[a.priority] - priorityOrder[b.priority]);

      setItems(collected.slice(0, maxItems));
    } catch (err: any) {
      setError(err?.message || "โหลดงานค้างไม่สำเร็จ");
    } finally {
      setLoading(false);
    }
  }, [maxItems]);

  useEffect(() => {
    loadPending();
  }, [loadPending]);

  // ── Render ─────────────────────────────────────────────────────────────────
  if (loading) {
    return (
      <section aria-labelledby="pending-tasks-title" className="mb-8">
        <div className="flex items-center gap-2 mb-3">
          <Clock className="w-5 h-5 text-amber-600" aria-hidden />
          <h2 id="pending-tasks-title" className="text-lg font-bold text-foreground">
            งานค้างของฉัน
          </h2>
        </div>
        <div className="flex items-center gap-2 text-sm text-muted-foreground py-4">
          <Loader2 className="w-4 h-4 animate-spin" /> กำลังโหลด...
        </div>
      </section>
    );
  }

  if (error) {
    return (
      <section aria-labelledby="pending-tasks-title" className="mb-8">
        <div className="flex items-center gap-2 mb-3">
          <Clock className="w-5 h-5 text-amber-600" aria-hidden />
          <h2 id="pending-tasks-title" className="text-lg font-bold text-foreground">
            งานค้างของฉัน
          </h2>
        </div>
        <div className="flex items-center gap-2 text-sm text-destructive py-2">
          <AlertCircle className="w-4 h-4" /> {error}
        </div>
      </section>
    );
  }

  if (items.length === 0) {
    return (
      <section aria-labelledby="pending-tasks-title" className="mb-8">
        <div className="flex items-center gap-2 mb-3">
          <Clock className="w-5 h-5 text-emerald-600" aria-hidden />
          <h2 id="pending-tasks-title" className="text-lg font-bold text-foreground">
            งานค้างของฉัน
          </h2>
        </div>
        <div className="flex items-center gap-2 text-sm text-emerald-700 dark:text-emerald-300 bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 rounded-lg p-3">
          <CheckCircle2 className="w-4 h-4" />
          ไม่มีงานค้าง — ทุกอย่างเรียบร้อย!
        </div>
      </section>
    );
  }

  const typeIcon = {
    "lesson-plan": FileText,
    exam: ClipboardCheck,
    score: BarChart3,
    consent: CheckCircle2,
  };

  const typeColor = {
    "lesson-plan": "text-blue-600 bg-blue-50 dark:bg-blue-950/40",
    exam: "text-violet-600 bg-violet-50 dark:bg-violet-950/40",
    score: "text-indigo-600 bg-indigo-50 dark:bg-indigo-950/40",
    consent: "text-amber-600 bg-amber-50 dark:bg-amber-950/40",
  };

  const statusLabel: Record<string, string> = {
    pending: "รอดำเนินการ",
    needs_review: "รอตรวจสอบ",
    processing: "กำลังประมวลผล",
    uploaded: "อัปโหลดแล้ว",
    not_analyzed: "ยังไม่วิเคราะห์",
  };

  return (
    <section aria-labelledby="pending-tasks-title" className="mb-8">
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <Clock className="w-5 h-5 text-amber-600" aria-hidden />
          <h2 id="pending-tasks-title" className="text-lg font-bold text-foreground">
            งานค้างของฉัน
          </h2>
          <span
            className="text-xs font-medium text-amber-700 dark:text-amber-300 bg-amber-100 dark:bg-amber-900/40 px-2 py-0.5 rounded-full"
            aria-label={`${items.length} รายการค้าง`}
          >
            {items.length}
          </span>
        </div>
        <button
          onClick={loadPending}
          className="text-xs text-muted-foreground hover:text-foreground"
          aria-label="รีเฟรชงานค้าง"
        >
          รีเฟรช
        </button>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
        {items.map((item) => {
          const Icon = typeIcon[item.type];
          const colorClass = typeColor[item.type];
          return (
            <a
              key={`${item.type}-${item.id}`}
              href={item.href}
              className="flex items-center gap-3 p-3 bg-card border border-border rounded-lg hover:border-indigo-300 hover:shadow-sm transition-all group"
            >
              <div className={`flex-shrink-0 w-9 h-9 rounded-lg flex items-center justify-center ${colorClass}`}>
                <Icon className="w-4 h-4" aria-hidden />
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-foreground truncate">{item.label}</p>
                <p className="text-xs text-muted-foreground truncate">
                  {item.context} · {statusLabel[item.status] || item.status}
                </p>
              </div>
              <ChevronRight
                className="w-4 h-4 text-muted-foreground group-hover:text-indigo-600 flex-shrink-0"
                aria-hidden
              />
            </a>
          );
        })}
      </div>
    </section>
  );
}

export default PendingTasks;
