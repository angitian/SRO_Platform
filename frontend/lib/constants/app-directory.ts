// App Directory catalog — แอป/โมดูลทั้งหมด + ไอคอน + กติกาเข้าถึง (roles)
import type { LucideIcon } from "lucide-react";
import {
  BarChart2,
  BookOpen,
  Building2,
  CalendarRange,
  FileText,
  GraduationCap,
  LayoutGrid,
  Radar,
  ScanSearch,
  Settings,
  Table2,
  Users,
} from "lucide-react";
import type { ModularAppMeta } from "@/types/app-directory";

export const APP_ICONS: Record<string, LucideIcon> = {
  grid: LayoutGrid,
  book: BookOpen,
  scan: ScanSearch,
  grade: GraduationCap,
  table: Table2,
  calendar: CalendarRange,
  radar: Radar,
  govdoc: FileText,
  analytics: BarChart2,
  executive: Building2,
  staff: Users,
  settings: Settings,
};

export const APP_CATALOG: ModularAppMeta[] = [
  {
    id: "kru-home",
    name: "คลังวิชาเรียน",
    description: "เปิดวิชาเรียน เข้าสู่พื้นที่ทำงานรายวิชา (แผน/นักเรียน)",
    icon: "grid",
    category: "TEACHING",
    tier_access: "FREE",
    route: "/plugins/kru",
    is_standalone_ready: true,
  },
  {
    id: "lesson-plans",
    name: "แผนการสอน & ตัวชี้วัด",
    description: "สร้าง/อัปโหลดแผนการสอน ตรวจความสอดคล้องตัวชี้วัด OBEC",
    icon: "book",
    category: "TEACHING",
    tier_access: "FREE",
    route: "/plugins/kru/workspace",
    is_standalone_ready: true,
  },
  {
    id: "exam-analyzer",
    name: "สแกนตรวจข้อสอบ",
    description: "AI สกัดข้อสอบ วิเคราะห์ Bloom & ความครอบคลุมตัวชี้วัด",
    icon: "scan",
    category: "TEACHING",
    tier_access: "FREE",
    route: "/plugins/kru/exam-analyzer",
    is_standalone_ready: true,
  },
  {
    id: "gradebook",
    name: "สมุดคะแนน & ปพ.5",
    description: "คะแนนตามตัวชี้วัด ออกรายงาน ปพ.5 อัตโนมัติ",
    icon: "grade",
    category: "TEACHING",
    tier_access: "PRO",
    route: "/plugins/kru/gradebook",
    is_standalone_ready: true,
    stats_summary: "ต้องมีบัญชี Pro",
  },
  {
    id: "analytics",
    name: "วิเคราะห์ผลการเรียนรู้",
    description: "Bloom heatmap, จุดอ่อนรายข้อ, กลุ่มซ่อมเสริม, AI diagnostic",
    icon: "analytics",
    category: "TEACHING",
    tier_access: "PRO",
    route: "/plugins/kru/analytics",
    is_standalone_ready: true,
    stats_summary: "ต้องมีบัญชี Pro",
  },
  {
    id: "timetable",
    name: "ตารางสอนฉัน",
    description: "ดูตารางสอน ขอ/รับสอนแทน ตรวจภาระสะสม",
    icon: "table",
    category: "TIMETABLE",
    tier_access: "FREE",
    route: "/plugins/kru/timetable",
    is_standalone_ready: true,
  },
  {
    id: "mission-calendar",
    name: "ปฏิทินกิจกรรม & งาน",
    description: "กิจกรรมโรงเรียน ปฏิทินรายวัน งานครบกำหนด",
    icon: "calendar",
    category: "TIMETABLE",
    tier_access: "FREE",
    route: "/plugins/kru/mission-control/calendar",
    is_standalone_ready: true,
  },
  {
    id: "mission-control",
    name: "Mission Control วิชาการ",
    description: "จัดการกิจกรรม/วันปิด สร้าง rolling horizon คาบชดเชย",
    icon: "radar",
    category: "TIMETABLE",
    tier_access: "SCHOOL_LICENSE",
    route: "/plugins/kru/mission-control",
    is_standalone_ready: false,
    stats_summary: "ต้องเป็นโหมดโรงเรียน",
  },
  {
    id: "timetable-admin",
    name: "จัดตารางสอนกลาง",
    description: "สร้างบล็อก จัดตารางอัตโนมัติ OR-Tools เผยแพร่คาบ",
    icon: "table",
    category: "TIMETABLE",
    tier_access: "SCHOOL_LICENSE",
    route: "/plugins/kru/timetable/admin",
    is_standalone_ready: false,
    stats_summary: "ผู้ดูแลโรงเรียน",
  },
  {
    id: "pacing",
    name: "Pacing Telemetry",
    description: "เรดาร์ชั่วโมงสอน 80% แจ้งเตือนวิชาที่เสี่ยง คาบที่ต้องชดเชย",
    icon: "radar",
    category: "ADMIN",
    tier_access: "SCHOOL_LICENSE",
    route: "/academic/pacing-telemetry",
    is_standalone_ready: false,
    stats_summary: "หัวหน้าวิชาการ/ผู้ดูแล",
  },
  {
    id: "executive",
    name: "Executive Dashboard",
    description: "ภาพรวมโรงเรียน KPI ผลการเรียนรู้ อ่าน-อนุมัติ",
    icon: "executive",
    category: "ADMIN",
    tier_access: "SCHOOL_LICENSE",
    route: "/plugins/kru/executive",
    is_standalone_ready: false,
    stats_summary: "ผู้บริหาร",
  },
  {
    id: "govdoc",
    name: "เอกสาร & คำสั่งราชการ",
    description: "สกัดคำสั่ง/หนังสือเวียน ลงปฏิทินและงานอัตโนมัติ",
    icon: "govdoc",
    category: "COMPLIANCE",
    tier_access: "SCHOOL_LICENSE",
    route: "/plugins/kru/govdoc",
    is_standalone_ready: false,
    stats_summary: "ต้องเป็นโหมดโรงเรียน",
  },
  {
    id: "staff-directory",
    name: "ทะเบียนบุคลากร & บทบาท",
    description: "จัดการข้อมูลครูทั้งโรงเรียน กำหนดบทบาทประจำชั้น/วิชา และประวัติภาระงานรายเทอม",
    icon: "staff",
    category: "ADMIN",
    tier_access: "SCHOOL_LICENSE",
    route: "/plugins/kru/staff",
    is_standalone_ready: false,
    stats_summary: "ผู้ดูแลโรงเรียน/หัวหน้าวิชาการ",
  },
  {
    id: "settings",
    name: "ตั้งค่าบัญชี",
    description: "โปรไฟล์ ความปลอดภัย การตั้งค่าส่วนตัว",
    icon: "settings",
    category: "ADMIN",
    tier_access: "FREE",
    route: "/settings",
    is_standalone_ready: true,
  },
];

// ── role access rules (undefined = ทุก role ที่ตรงเงื่อนไข tier) ────────────
export const TEACHER_PLUS = ["teacher", "mep_head", "school_admin", "academic_head", "admin"];
export const ACADEMIC_MANAGER = ["academic_head", "school_admin", "admin"];
export const SCHOOL_ADMIN_ONLY = ["school_admin", "admin"];
export const MANAGER = ["school_admin", "academic_head", "director", "admin"];

export const APP_ACCESS: Record<string, string[]> = {
  gradebook: TEACHER_PLUS,
  analytics: TEACHER_PLUS,
  "mission-control": TEACHER_PLUS,
  "timetable-admin": SCHOOL_ADMIN_ONLY,
  pacing: ACADEMIC_MANAGER,
  executive: MANAGER,
  govdoc: TEACHER_PLUS,
  "staff-directory": ACADEMIC_MANAGER, // school_admin + academic_head + admin (ADR-0020)
};

export interface AccessResolution {
  allowed: boolean;
  reason: string;
}

/** กติกาการเข้าถึงแอปตาม mode + role (frontend-only — backend ยังบังคับ RBAC ของตัวเอง)
 *
 * ``effective`` = feature permission registry (ADR-0021) resolved สำหรับ
 * user ปัจจุบัน (role + school) — ถ้ามีให้ชนะ APP_ACCESS hardcode; ถ้าไม่มี
 * (ยังไม่โหลด / error / offline) ใช้ APP_ACCESS เดิมเป็น fallback.
 */
export function resolveAppAccess(
  app: ModularAppMeta,
  ctx: {
    mode: "SCHOOL" | "STANDALONE";
    role: string | null;
    effective?: Record<string, boolean> | null;
  }
): AccessResolution {
  const role = ctx.role ?? "viewer";
  const rule = APP_ACCESS[app.id];
  const roleOk =
    ctx.effective && app.id in ctx.effective
      ? ctx.effective[app.id]
      : !rule || rule.includes(role);

  if (app.tier_access === "SCHOOL_LICENSE") {
    // super admin (effective role = admin) ข้ามโหมด — เข้าถึงทุกอย่าง (ADR-0019)
    if (role === "admin") return { allowed: true, reason: "" };
    if (ctx.mode !== "SCHOOL") return { allowed: false, reason: "🔒 สำหรับโรงเรียน" };
    if (!roleOk) return { allowed: false, reason: "บทบาทไม่มีสิทธิ์เข้าถึง" };
    return { allowed: true, reason: "" };
  }
  if (app.tier_access === "PRO") {
    if (!roleOk) return { allowed: false, reason: "ต้องเป็นบัญชีครู" };
    return { allowed: true, reason: "" };
  }
  return { allowed: true, reason: "" };
}
