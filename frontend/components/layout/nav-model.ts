// Nav model — 4 กลุ่มตาม workflow ครูจริง (ux-ui-v2 §7.4 redesign)
// แยก data ออกจาก Sidebar.tsx เพื่อให้แต่ละไฟล์ ≤600 บรรทัด (AGENTS 13).
import type { LucideIcon } from "lucide-react";
import {
  Activity,
  BarChart2,
  BookOpen,
  CalendarRange,
  FileText,
  FolderOpen,
  GraduationCap,
  Home,
  LayoutGrid,
  Radar,
  ScanSearch,
  Settings,
  Shield,
  Table2,
  Users,
} from "lucide-react";
import type { AppMode } from "@/types/app-context";

// ── role sets ────────────────────────────────────────────────────────────────
export const TEACHER_PLUS = ["teacher", "mep_head", "school_admin", "academic_head", "admin"];
export const ACADEMIC_MANAGER = ["academic_head", "school_admin", "admin"];
export const SCHOOL_ADMIN_ONLY = ["school_admin", "admin"];
export const ADMIN_ONLY = ["admin"];

// ── nav kinds ────────────────────────────────────────────────────────────────
export type NavKind = "link" | "course-lib" | "students-mgmt";

export interface NavEntry {
  kind: NavKind;
  href?: string;
  label: string;
  sublabel?: string;
  icon: LucideIcon;
  roles?: string[]; // undefined = ทุก role
  active?: (pathname: string) => boolean;
}

export interface NavGroup {
  title: string;
  en: string;
  emoji: string;
  roles?: string[]; // undefined = ทุก role
  modes?: AppMode[]; // undefined = ทุกโหมด
  entries: NavEntry[];
}

export const isActiveLink = (href: string, pathname: string) =>
  pathname === href || pathname.startsWith(`${href}/`);

export const NAV_GROUPS: NavGroup[] = [
  // ① 📌 ประจำวัน — ภาพรวมวันนี้ / ตารางสอน / ปฏิทิน
  {
    title: "ประจำวัน",
    en: "Daily Routine",
    emoji: "📌",
    entries: [
      { kind: "link", href: "/", label: "ภาพรวมวันนี้", sublabel: "Today's Cockpit", icon: Home },
      {
        kind: "link",
        href: "/plugins/kru/timetable/workspace",
        label: "ตารางสอน",
        sublabel: "Timetable Studio",
        icon: Table2,
        roles: TEACHER_PLUS,
      },
      {
        kind: "link",
        href: "/plugins/kru/mission-control/calendar",
        label: "กิจกรรมและแจ้งเตือน",
        sublabel: "Calendar & Alerts",
        icon: CalendarRange,
        roles: TEACHER_PLUS,
      },
    ],
  },
  // ② 📚 จัดการเรียนรู้ — แผน / ข้อสอบ / คะแนน / วิเคราะห์
  {
    title: "จัดการเรียนรู้",
    en: "Teaching & Academic",
    emoji: "📚",
    roles: TEACHER_PLUS,
    entries: [
      {
        kind: "course-lib",
        label: "คลังวิชาเรียน",
        sublabel: "Course Asset",
        icon: GraduationCap,
        active: (p) =>
          p === "/plugins/kru" ||
          p === "/plugins/kru/workspace" ||
          p.startsWith("/plugins/kru/courses"),
      },
      {
        kind: "link",
        href: "/plugins/kru/workspace",
        label: "แผนการสอน & ตัวชี้วัด",
        sublabel: "Lesson Plans",
        icon: BookOpen,
      },
      {
        kind: "link",
        href: "/plugins/kru/exam-analyzer",
        label: "สแกนตรวจข้อสอบ",
        sublabel: "Exam Analyzer",
        icon: ScanSearch,
      },
      {
        kind: "link",
        href: "/plugins/kru/gradebook",
        label: "คะแนนสด & ปพ.5",
        sublabel: "Gradebook",
        icon: GraduationCap,
      },
      {
        kind: "link",
        href: "/plugins/kru/analytics",
        label: "วิเคราะห์ผลการเรียนรู้",
        sublabel: "Analytics",
        icon: BarChart2,
      },
      {
        kind: "students-mgmt",
        label: "จัดการห้องเรียนและรายชื่อ",
        sublabel: "Students",
        icon: Users,
        active: (p) => p.startsWith("/plugins/kru/workspace") && p.includes("/students"),
      },
    ],
  },
  // ③ 🏛️ งานบริหาร & วิชาการ — ซ่อนในโหมด STANDALONE
  {
    title: "งานบริหาร & วิชาการ",
    en: "School Operations",
    emoji: "🏛️",
    modes: ["SCHOOL"],
    entries: [
      {
        kind: "link",
        href: "/academic/pacing-telemetry",
        label: "ภารกิจวิชาการ & Telemetry",
        sublabel: "Pacing Radar",
        icon: Radar,
        roles: ACADEMIC_MANAGER,
      },
      {
        kind: "link",
        href: "/plugins/kru/timetable/workspace",
        label: "จัดตารางสอนกลาง",
        sublabel: "Timetable Studio",
        icon: Table2,
        roles: SCHOOL_ADMIN_ONLY,
      },
      {
        kind: "link",
        href: "/plugins/kru/timetable",
        label: "ครูสอนแทน & Ledger",
        sublabel: "Substitute Work",
        icon: Users,
        roles: SCHOOL_ADMIN_ONLY,
        active: (p) => p === "/plugins/kru/timetable",
      },
      {
        kind: "link",
        href: "/plugins/kru/govdoc",
        label: "เอกสาร & คำสั่งราชการ",
        sublabel: "GovDoc",
        icon: FileText,
        roles: TEACHER_PLUS,
      },
    ],
  },
  // ④ 🗂️ เครื่องมือทั้งหมด — คลังแอป + ตั้งค่า + ระบบ (role-gated)
  {
    title: "เครื่องมือทั้งหมด",
    en: "App Directory",
    emoji: "🗂️",
    entries: [
      { kind: "link", href: "/apps", label: "คลังแอปพลิเคชัน", sublabel: "All Apps", icon: LayoutGrid },
      { kind: "link", href: "/settings", label: "ตั้งค่าบัญชี", sublabel: "Settings", icon: Settings },
      {
        kind: "link",
        href: "/legacy",
        label: "Workspace เดิม",
        sublabel: "Legacy (dual-path)",
        icon: FolderOpen,
        roles: TEACHER_PLUS,
      },
      // ── ระบบ — เฉพาะ admin/school_admin ──
      { kind: "link", href: "/admin", label: "ภาพรวมระบบ", sublabel: "System", icon: Home, roles: SCHOOL_ADMIN_ONLY, active: (p) => p === "/admin" },
      { kind: "link", href: "/admin/users", label: "จัดการผู้ใช้", sublabel: "Users", icon: Users, roles: SCHOOL_ADMIN_ONLY },
      { kind: "link", href: "/admin/rbac-management", label: "โครงสร้างและสิทธิ์", sublabel: "RBAC", icon: Shield, roles: SCHOOL_ADMIN_ONLY },
      { kind: "link", href: "/admin/usage", label: "การใช้งานและ Log", sublabel: "Usage & Audit", icon: Activity, roles: SCHOOL_ADMIN_ONLY },
      { kind: "link", href: "/admin/key-management", label: "จัดการกุญแจ", sublabel: "Keys", icon: Shield, roles: SCHOOL_ADMIN_ONLY },
      { kind: "link", href: "/admin/health", label: "สุขภาพระบบ", sublabel: "Health", icon: Activity, roles: SCHOOL_ADMIN_ONLY },
      { kind: "link", href: "/admin/curriculum-import", label: "นำเข้าหลักสูตร", sublabel: "Curriculum", icon: BookOpen, roles: ADMIN_ONLY },
    ],
  },
];
