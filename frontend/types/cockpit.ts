// Today's Cockpit types — mirror backend contracts (AGENTS 5).
// DailyScheduleSlot ตรง GET /kru/calendar/daily (หลัง enrich: classroom_name,
// assigned_teacher_name, actual_teacher_name, room_id)
// CockpitTaskItem ตรง GET /kru/calendar/tasks (+ urgency คำนวณฝั่ง client)

export type DailyOperationalStatus =
  | "SCHEDULED"
  | "SUPPRESSED_BY_EVENT"
  | "SUBSTITUTED"
  | "COMPLETED"
  | "CANCELLED";

export interface DailyScheduleSlot {
  id: string;
  date: string;
  period: number; // 1–8
  class_id: string;
  classroom_name: string;
  subject_id?: string | null; // subject_area key (ดู SUBJECT_TH)
  room_id?: string | null;
  assigned_teacher_id: string;
  assigned_teacher_name: string;
  actual_teacher_id?: string | null;
  actual_teacher_name?: string | null;
  operational_status: DailyOperationalStatus;
  attendance_checked: boolean;
}

// TaskCategory enum จริงจาก backend (plugins/kru/models.py TaskCategory)
export type TaskCategory =
  | "PP5_SUBMISSION"
  | "EXAM_PREP"
  | "PROJECT_REPORT"
  | "DUTY";

export type TaskUrgency = "OVERDUE" | "DUE_TODAY" | "UPCOMING_7D";

export interface CockpitTaskItem {
  id: string;
  title: string;
  task_category: string; // TaskCategory value
  due_datetime: string;
  source_document_title?: string | null;
  is_completed: boolean;
  completed_at?: string | null;
  // computed client-side (ดู computeTaskUrgency)
  urgency: TaskUrgency;
  days_overdue: number;
}

export interface DayHorizonStatus {
  date: string;
  day_label: string; // 'จ.' | 'อ.' | 'พ.' ...
  is_today: boolean;
  is_holiday: boolean;
  event_title?: string;
  suppressed_periods: number[];
}

export type PacingStatus = "ON_TRACK" | "BEHIND" | "AT_RISK_HOURS";

export interface CoursePacingSummary {
  tracker_id: string;
  class_id: string;
  classroom_name: string;
  subject_id: string;
  subject_name: string;
  scheduled: number;
  lost: number;
  taught: number;
  made_up: number;
  mandated: number;
  pacing_status: PacingStatus;
  attendance_pct: number; // taught / mandated * 100
}

export const TASK_CATEGORY_LABELS: Record<string, string> = {
  PP5_SUBMISSION: "ปพ.5",
  EXAM_PREP: "ข้อสอบ/Blueprint",
  PROJECT_REPORT: "โครงการ",
  DUTY: "ภาระงาน/เวร",
};

export const PACING_STATUS_LABELS: Record<PacingStatus, string> = {
  ON_TRACK: "ตามแผน",
  BEHIND: "ช้ากว่าแผน",
  AT_RISK_HOURS: "วิกฤตชั่วโมง",
};

// ── pure helpers (ทดสอบด้วย Jest ได้) ────────────────────────────────────────

export function computeTaskUrgency(
  dueDatetime: string,
  now: Date = new Date(),
): { urgency: TaskUrgency; days_overdue: number } {
  const due = new Date(dueDatetime).getTime();
  const diffMs = due - now.getTime();
  const dayMs = 24 * 3600 * 1000;
  const daysOverdue = Math.ceil((now.getTime() - due) / dayMs);
  if (diffMs < 0) return { urgency: "OVERDUE", days_overdue: Math.max(1, daysOverdue) };
  if (diffMs <= dayMs) return { urgency: "DUE_TODAY", days_overdue: 0 };
  if (diffMs <= 7 * dayMs) return { urgency: "UPCOMING_7D", days_overdue: 0 };
  return { urgency: "UPCOMING_7D", days_overdue: 0 };
}

export function groupTasksByUrgency(
  tasks: Array<Pick<CockpitTaskItem, "id" | "due_datetime">>,
  now: Date = new Date(),
): { overdue: string[]; dueToday: string[]; upcoming: string[] } {
  const groups = { overdue: [] as string[], dueToday: [] as string[], upcoming: [] as string[] };
  for (const t of tasks) {
    const { urgency } = computeTaskUrgency(t.due_datetime, now);
    if (urgency === "OVERDUE") groups.overdue.push(t.id);
    else if (urgency === "DUE_TODAY") groups.dueToday.push(t.id);
    else groups.upcoming.push(t.id);
  }
  return groups;
}

/** สร้าง DayHorizonStatus 5 วันถัดไปจากวันนี้ — ดึง events/daily มา overlay */
export function buildDayHorizon(
  startDate: Date,
  days: number,
  events: Array<{
    title: string;
    event_type: string;
    start_date: string;
    end_date: string;
    start_period_num?: number | null;
    end_period_num?: number | null;
  }>,
  suppressedByDay: Map<string, number[]>,
): DayHorizonStatus[] {
  const THAI_DAYS_SHORT = ["อา.", "จ.", "อ.", "พ.", "พฤ.", "ศ.", "ส."];
  // ใช้ local date (ไม่ใช่ toISOString ซึ่งเป็น UTC — กันวันคลาดเคลื่อนเวลา +07:00)
  const isoLocal = (d: Date) =>
    `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  const result: DayHorizonStatus[] = [];
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const todayIso = isoLocal(today);
  for (let i = 0; i < days; i++) {
    const d = new Date(startDate);
    d.setDate(startDate.getDate() + i);
    const iso = isoLocal(d);
    const matched = events.filter(
      (e) => iso >= e.start_date.slice(0, 10) && iso <= e.end_date.slice(0, 10),
    );
    const isHoliday = matched.some((e) => ["HOLIDAY", "CEREMONY"].includes(e.event_type));
    const isToday = iso === todayIso;
    const suppressed = suppressedByDay.get(iso) ?? [];
    result.push({
      date: iso,
      day_label: THAI_DAYS_SHORT[d.getDay()] ?? "?",
      is_today: isToday,
      is_holiday: isHoliday,
      event_title: matched[0]?.title,
      suppressed_periods: suppressed,
    });
  }
  return result;
}
