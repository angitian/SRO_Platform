// Mission Control types — mirror app/api/v1/kru/calendar.py responses (AGENTS 5)

export interface CalendarEvent {
  id: string;
  title: string;
  event_type: "HOLIDAY" | "CEREMONY" | "EXAM_PERIOD" | "ACTIVITY";
  start_date: string;
  end_date: string;
  start_period_num?: number | null;
  end_period_num?: number | null;
  affects_teaching: boolean;
  affected_grade_levels?: string[] | null;
}

export interface DailySlot {
  id: string;
  date: string;
  period: number;
  class_id: string;
  subject_id?: string | null;
  assigned_teacher_id: string;
  actual_teacher_id?: string | null;
  operational_status:
    | "SCHEDULED"
    | "SUPPRESSED_BY_EVENT"
    | "SUBSTITUTED"
    | "COMPLETED"
    | "CANCELLED";
  attendance_checked: boolean;
}

export interface ActionTask {
  id: string;
  title: string;
  task_category: string;
  due_datetime: string;
  source_document_title?: string | null;
  is_completed: boolean;
  completed_at?: string | null;
}

export interface RiskTracker {
  tracker_id: string;
  class_id: string;
  subject_id: string;
  scheduled: number;
  lost: number;
  taught: number;
  made_up: number;
  mandated: number;
  pacing_status: "ON_TRACK" | "BEHIND" | "AT_RISK_HOURS";
}

export interface MakeupSuggestion {
  lost_period_id: string;
  disrupted_date: string;
  slot_index: number;
  subject_id: string;
  class_id: string;
  reason?: string | null;
  candidates: { date: string; period: number; teacher_free: boolean; classroom_free: boolean }[];
}

export const EVENT_TYPE_LABELS: Record<string, string> = {
  HOLIDAY: "วันหยุด",
  CEREMONY: "พิธีการ",
  EXAM_PERIOD: "ช่วงสอบ",
  ACTIVITY: "กิจกรรม",
};

export const STATUS_LABELS: Record<string, string> = {
  SCHEDULED: "ตามปกติ",
  SUPPRESSED_BY_EVENT: "ถูกงด",
  SUBSTITUTED: "มีครูแทน",
  COMPLETED: "สอนแล้ว",
  CANCELLED: "ยกเลิก",
};
