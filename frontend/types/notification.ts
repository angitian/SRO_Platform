// Notification types — mirror app/api/v1/notifications.py responses (AGENTS 5)

export interface NotificationItem {
  id: string;
  type: "timetable" | "substitute" | "task" | "event" | "system";
  title: string;
  body?: string | null;
  ref_type?: string | null;
  ref_id?: string | null;
  read: boolean;
  created_at?: string | null;
}

export const NOTIF_TYPE_LABELS: Record<string, string> = {
  timetable: "ตารางสอน",
  substitute: "สอนแทน",
  task: "งาน/เส้นตาย",
  event: "กิจกรรม",
  system: "ระบบ",
};
