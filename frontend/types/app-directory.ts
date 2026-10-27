// App Directory types — catalog ของแอป/โมดูลทั้งหมด + tier licensing model.
//
// tier_access:
//   FREE            — ใช้ได้ทุกคน
//   PRO             — ใช้ได้ teacher+ (badge Pro)
//   SCHOOL_LICENSE  — ต้องเป็นโหมด SCHOOL + role ที่มีสิทธิ์ (🔒 ใน STANDALONE)

export type AppCategory = "TEACHING" | "TIMETABLE" | "ADMIN" | "COMPLIANCE";

export type AppTier = "FREE" | "PRO" | "SCHOOL_LICENSE";

export interface ModularAppMeta {
  id: string;
  name: string;
  description: string;
  icon: string; // lucide icon name (แมปใน catalog constant)
  category: AppCategory;
  tier_access: AppTier;
  route: string; // route จริงในแอป
  is_standalone_ready: boolean; // ใช้ได้ในโหมด STANDALONE หรือไม่
  stats_summary?: string;
}

export const CATEGORY_LABELS: Record<AppCategory, string> = {
  TEACHING: "จัดการเรียนรู้",
  TIMETABLE: "ตารางและเวลา",
  ADMIN: "งานบริหาร",
  COMPLIANCE: "เอกสาร/ราชการ",
};

export const TIER_LABELS: Record<AppTier, string> = {
  FREE: "ใช้ฟรี",
  PRO: "Pro",
  SCHOOL_LICENSE: "School License",
};

// filter tabs ใน AppDirectoryGrid
export type AppFilterTab = "ALL" | AppCategory;

export const FILTER_TABS: Array<{ key: AppFilterTab; label: string }> = [
  { key: "ALL", label: "ทั้งหมด" },
  { key: "TEACHING", label: "จัดการเรียนรู้" },
  { key: "TIMETABLE", label: "ตารางและเวลา" },
  { key: "ADMIN", label: "งานบริหาร" },
  { key: "COMPLIANCE", label: "เอกสาร/ราชการ" },
];
