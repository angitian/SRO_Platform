"use client";

/**
 * ActionTasksZone — Zone 2 ของ Today Cockpit: งานด่วนแบ่ง 3 กลุ่ม
 * 🚨 งานค้างส่ง (OVERDUE) · 📌 ต้องส่งวันนี้ (DUE_TODAY) · ⏳ ล่วงหน้า 7 วัน (UPCOMING_7D)
 */
import { CheckCircle2, ClipboardList } from "lucide-react";
import { cn } from "@/lib/utils";
import { TASK_CATEGORY_LABELS, type CockpitTaskItem, type TaskUrgency } from "@/types/cockpit";

const SECTION_META: Record<
  TaskUrgency,
  { title: string; badge: string; row: string; empty: string }
> = {
  OVERDUE: {
    title: "🚨 งานค้างส่ง",
    badge: "bg-red-100 text-red-700",
    row: "border-red-100 bg-red-50/40",
    empty: "ไม่มีงานค้างส่ง 🎉",
  },
  DUE_TODAY: {
    title: "📌 ต้องส่งวันนี้",
    badge: "bg-amber-100 text-amber-700",
    row: "border-amber-100 bg-amber-50/40",
    empty: "ไม่มีงานครบกำหนดวันนี้",
  },
  UPCOMING_7D: {
    title: "⏳ ล่วงหน้า 7 วัน",
    badge: "bg-slate-100 text-slate-600",
    row: "border-slate-100",
    empty: "ไม่มีงานถัดไปใน 7 วัน",
  },
};

function TaskRow({
  task,
  onComplete,
  completing,
}: {
  task: CockpitTaskItem;
  onComplete: (id: string) => void;
  completing: boolean;
}) {
  const meta = SECTION_META[task.urgency];
  return (
    <div className={cn("flex items-start gap-2 rounded-lg border px-3 py-2", meta.row)}>
      <button
        onClick={() => onComplete(task.id)}
        disabled={completing || task.is_completed}
        aria-label={`ทำเครื่องหมายเสร็จ: ${task.title}`}
        className="mt-0.5 flex-shrink-0 text-slate-300 hover:text-emerald-500 disabled:opacity-40"
        title="ติ๊กเสร็จ"
      >
        <CheckCircle2 className="h-4 w-4" />
      </button>
      <div className="min-w-0 flex-1">
        <p className="text-sm leading-snug text-foreground">{task.title}</p>
        <div className="mt-0.5 flex flex-wrap items-center gap-1.5 text-[11px] text-muted-foreground">
          <span className={cn("rounded-full px-1.5 py-0.5 font-medium", meta.badge)}>
            {TASK_CATEGORY_LABELS[task.task_category] ?? task.task_category}
          </span>
          {task.urgency === "OVERDUE" && (
            <span className="font-semibold text-red-600">เลยกำหนด {task.days_overdue} วัน</span>
          )}
          {task.urgency === "DUE_TODAY" && <span className="font-semibold text-amber-700">ครบกำหนดวันนี้</span>}
          {task.urgency === "UPCOMING_7D" && (
            <span>ถึงกำหนด {new Date(task.due_datetime).toLocaleDateString("th-TH", { day: "numeric", month: "short" })}</span>
          )}
          {task.source_document_title && <span>· {task.source_document_title}</span>}
        </div>
      </div>
    </div>
  );
}

export function ActionTasksZone({
  tasks,
  onComplete,
  completingIds,
}: {
  tasks: CockpitTaskItem[];
  onComplete: (id: string) => void;
  completingIds: string[];
}) {
  const groups: Record<TaskUrgency, CockpitTaskItem[]> = {
    OVERDUE: tasks.filter((t) => t.urgency === "OVERDUE"),
    DUE_TODAY: tasks.filter((t) => t.urgency === "DUE_TODAY"),
    UPCOMING_7D: tasks.filter((t) => t.urgency === "UPCOMING_7D"),
  };

  return (
    <section className="rounded-xl border bg-card shadow-sm">
      <header className="flex items-center gap-2 border-b px-4 py-3">
        <ClipboardList className="h-4 w-4 text-amber-600 dark:text-amber-400" />
        <h2 className="text-sm font-semibold">งานด่วน</h2>
        <span className="ml-auto rounded-full bg-amber-100 px-2 py-0.5 text-xs font-semibold text-amber-700">
          {tasks.length} รายการ
        </span>
      </header>

      <div className="space-y-4 p-4">
        {(Object.keys(SECTION_META) as TaskUrgency[]).map((urgency) => {
          const items = groups[urgency];
          return (
            <div key={urgency}>
              <div className="mb-1.5 flex items-center gap-2">
                <h3 className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                  {SECTION_META[urgency].title}
                </h3>
                <span className={cn("rounded-full px-1.5 py-0.5 text-[10px] font-bold", SECTION_META[urgency].badge)}>
                  {items.length}
                </span>
              </div>
              {items.length === 0 ? (
                <p className="text-xs text-muted-foreground/70">{SECTION_META[urgency].empty}</p>
              ) : (
                <div className="space-y-1.5">
                  {items.slice(0, 8).map((task) => (
                    <TaskRow
                      key={task.id}
                      task={task}
                      onComplete={onComplete}
                      completing={completingIds.includes(task.id)}
                    />
                  ))}
                  {items.length > 8 && (
                    <p className="text-[11px] text-muted-foreground">+ อีก {items.length - 8} รายการ</p>
                  )}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </section>
  );
}
