"use client";

import { useState, useEffect, Suspense } from "react";
import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import {
  ChevronLeft,
  ChevronRight,
  LayoutDashboard,
  Upload,
  FileText,
  Users,
  Settings,
  FolderOpen,
  FileSearch,
  ArrowLeft,
  Inbox,
  BarChart2,
  ChevronDown,
  Database,
  Target,
  RefreshCw,
  Bot,
  User,
  GraduationCap,
  Plus,
  Building2,
  History,
  LayoutGrid,
  Shield,
  BookOpen,
  BarChart3,
  Activity,
  CalendarRange,
  Radar,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { useUIStore } from "@/lib/store/ui-store";
import { useAuthStore } from "@/lib/store/auth-store";
import { kruApi } from "@/lib/kru-api";
import { loadCoursesWithFallback } from "@/lib/course-source";
import { useFontSize } from "@/lib/accessibility/font-size-provider";

// Roles permitted to access admin surfaces (user/key/curriculum/RBAC management
// + executive dashboard). Teachers and viewers never see these nav items.
const ADMIN_ROLES = new Set(["admin", "school_admin"]);
const isAdminRole = (role: string | undefined | null): boolean =>
  !!role && ADMIN_ROLES.has(role);

// Admin nav grouped by function with per-item role gating.
// - admin         : platform-wide (sees all 7 items)
// - school_admin  : school-scoped (sees 5 items; users + curriculum-import
//                   are backend admin-only and hidden to avoid 403 on click)
// Labels are Thai + English (sublabel) per design decision.
type AdminRole = "admin" | "school_admin";
interface AdminNavItem {
  href: string;
  label: string;       // Thai
  sublabel: string;    // English
  icon: typeof LayoutDashboard;
  roles: AdminRole[];
}
interface AdminNavGroup {
  label: string;       // Thai group header
  sublabel: string;    // English group header
  items: AdminNavItem[];
}
const ADMIN_NAV_GROUPS: AdminNavGroup[] = [
  {
    label: "ภาพรวม",
    sublabel: "Overview",
    items: [
      { href: "/admin", label: "ภาพรวมระบบ", sublabel: "System Overview", icon: LayoutDashboard, roles: ["admin", "school_admin"] },
    ],
  },
  {
    label: "ผู้ใช้และสิทธิ์",
    sublabel: "Users & Access",
    items: [
      { href: "/admin/users", label: "จัดการผู้ใช้", sublabel: "User Management", icon: User, roles: ["admin", "school_admin"] },
      { href: "/admin/rbac-management", label: "โครงสร้างและสิทธิ์", sublabel: "Structure & Access", icon: Shield, roles: ["admin", "school_admin"] },
    ],
  },
  {
    label: "การใช้งานและความปลอดภัย",
    sublabel: "Usage & Security",
    items: [
      { href: "/admin/usage", label: "การใช้งานและ Log", sublabel: "Usage & Audit", icon: Database, roles: ["admin", "school_admin"] },
      { href: "/admin/key-management", label: "จัดการกุญแจ", sublabel: "Key Management", icon: Shield, roles: ["admin", "school_admin"] },
    ],
  },
  {
    label: "ระบบ",
    sublabel: "System",
    items: [
      { href: "/admin/health", label: "สุขภาพระบบ", sublabel: "System Health", icon: Activity, roles: ["admin", "school_admin"] },
      { href: "/admin/curriculum-import", label: "นำเข้าหลักสูตร", sublabel: "Curriculum Import", icon: BookOpen, roles: ["admin"] },
    ],
  },
];

// Filter groups to only items visible to the current role; drop empty groups.
function visibleAdminGroups(role: string | undefined | null): AdminNavGroup[] {
  if (!role) return [];
  return ADMIN_NAV_GROUPS
    .map((g) => ({ ...g, items: g.items.filter((it) => it.roles.includes(role as AdminRole)) }))
    .filter((g) => g.items.length > 0);
}

// Active-state check. Root admin path must match EXACTLY — prefix matching
// would highlight ภาพรวมระบบ (/admin) on every /admin/* sub-page.
const isNavItemActive = (href: string, pathname: string): boolean =>
  href === "/admin"
    ? pathname === "/admin"
    : pathname === href || pathname.startsWith(`${href}/`);

const PAPER_NAV = [
  { href: "/plugins/paper", label: "PAPER Dashboard", icon: FileSearch },
  { href: "/upload", label: "Upload", icon: Upload },
  { href: "/documents", label: "Documents", icon: FolderOpen },
  { href: "/analysis", label: "Analysis", icon: FileText },
  { href: "/agents", label: "AI Agents", icon: Users },
  { href: "/settings", label: "Settings", icon: Settings },
];

const PLUGIN_META: Record<string, { label: string; color: string; dot: string }> = {
  kru: { label: "KRU Mode", color: "text-indigo-600", dot: "bg-indigo-500" },
  paper: { label: "PAPER Mode", color: "text-purple-600", dot: "bg-purple-500" },
};

const SUBJECT_ICON: Record<string, string> = {
  mathematics: "📘", science: "🔬", language_arts: "📕",
  social_studies: "🌍", physical_education: "⚽", arts: "🎨",
  music: "🎵", technology: "💻", foreign_language: "🌐",
};
const SUBJECT_COLOR: Record<string, string> = {
  mathematics: "#3b82f6", science: "#10b981", language_arts: "#f59e0b",
  social_studies: "#8b5cf6", physical_education: "#ef4444", arts: "#ec4899",
  music: "#a78bfa", technology: "#06b6d4", foreign_language: "#6366f1",
};
function gradeDisplay(item: { academic_level?: string; grade_level?: number }): string {
  const l = item.academic_level; const g = item.grade_level;
  if (l === "kindergarten" && g) return `อ.${g}`;
  if (l === "primary" && g) return `ป.${g}`;
  if (g) return `ม.${g - 6}`;
  return "ม.1";
}
interface SidebarCourse {
  id: string; name: string; grade: string; year: string;
  semester: string; icon: string; color: string;
}

interface SidebarClassroom {
  id: string; name: string; grade_level: number;
  semester: string; academic_year: string;
}

const SRO_HUB_ITEMS = [
  {
    tab: "overview",
    label: "ภาพรวมระบบ",
    emoji: "🏠",
  },
  {
    tab: "data-browser",
    label: "เรียกดูข้อมูล",
    emoji: "📋",
    subItems: [
      { sub: "classrooms", label: "ห้องเรียน", emoji: "🏫" },
      { sub: "students", label: "นักเรียน", emoji: "👥" },
      { sub: "lesson-plans", label: "แผนการสอน", emoji: "📝" },
      { sub: "assessment-items", label: "ข้อสอบ", emoji: "❓" },
      { sub: "report-cards", label: "รายงานผล", emoji: "📊" },
    ],
  },
  {
    tab: "single-factor",
    label: "วิเคราะห์ปัจจัยเดี่ยว",
    emoji: "📊",
    subItems: [
      { sub: "lesson", label: "แผนการสอน", emoji: "📝" },
      { sub: "exam", label: "ข้อสอบ", emoji: "❓" },
      { sub: "score", label: "คะแนนสอบ", emoji: "📊" },
    ],
  },
  {
    tab: "multi-factor",
    label: "วิเคราะห์หลายปัจจัย",
    emoji: "🔬",
    subItems: [
      { sub: "overview", label: "ภาพรวมห้องเรียน", emoji: "🏫" },
      { sub: "progress", label: "พัฒนาการนักเรียน", emoji: "📈" },
      { sub: "bloom", label: "Bloom Analysis", emoji: "🧠" },
      { sub: "remedial", label: "กลุ่มซ่อมเสริม", emoji: "🔄" },
    ],
  },
  {
    tab: "ai-analysis",
    label: "AI วิเคราะห์เชิงลึก",
    emoji: "🤖",
    subItems: [
      { sub: "summary", label: "AI ภาพรวม", emoji: "🤖" },
      { sub: "student", label: "AI รายบุคคล", emoji: "🧑‍🎓" },
      { sub: "crossclass", label: "AI เปรียบเทียบ", emoji: "📊" },
    ],
  },
];

const OBEC_ITEMS = [
  {
    href: "/plugins/kru/curriculum-auditor",
    label: "ตรวจสอบหลักสูตร",
    sublabel: "ดูตัวชี้วัด OBEC",
    icon: BookOpen,
    color: "blue",
  },
  {
    href: "/plugins/kru/exam-analyzer",
    label: "วิเคราะห์ข้อสอบ",
    sublabel: "AI ตรวจความครอบคลุม",
    icon: BarChart3,
    color: "violet",
  },
  {
    href: "/plugins/kru/gradebook",
    label: "สมุดคะแนน",
    sublabel: "คะแนนตามตัวชี้วัด",
    icon: GraduationCap,
    color: "teal",
  },
  {
    href: "/plugins/kru/timetable",
    label: "ตารางสอน",
    sublabel: "จัดตาราง + สอนแทน",
    icon: CalendarRange,
    color: "emerald",
  },
  {
    href: "/plugins/kru/mission-control",
    label: "Mission Control",
    sublabel: "ปฏิทิน/งาน/pacing",
    icon: Radar,
    color: "rose",
  },
  {
    href: "/plugins/kru/govdoc",
    label: "GovDoc",
    sublabel: "สกัดคำสั่ง/หนังสือเวียน",
    icon: FileText,
    color: "amber",
  },
];

function SidebarContent({ activeCourse, activeTab, activeSub }: { activeCourse: string; activeTab: string; activeSub?: string }) {
  const { systemScale } = useFontSize();
  const parentSize = { normal: "text-xs", large: "text-sm", extra: "text-base" }[systemScale];
  const subSize = { normal: "text-xs-minus", large: "text-sm-minus", extra: "text-sm" }[systemScale];

  // Role-based gating for admin surfaces (Key/User/Curriculum/RBAC management +
  // Executive dashboard). Falls back to false when the user is not yet loaded.
  const userRole = useAuthStore((state) => state.user?.role);
  const canAdmin = isAdminRole(userRole);

  const [collapsed, setCollapsed] = useState(false);
  const [sroHubOpen, setSroHubOpen] = useState(false);
  const [courseLibOpen, setCourseLibOpen] = useState(true);
  const [studentMgmtOpen, setStudentMgmtOpen] = useState(false);
  const [obecToolsOpen, setObecToolsOpen] = useState(false);
  const [courseLibItems, setCourseLibItems] = useState<SidebarCourse[]>([]);
  const [classroomItems, setClassroomItems] = useState<SidebarClassroom[]>([]);
  const pathname = usePathname();
  const router = useRouter();
  const { activePlugin, setActivePlugin } = useUIStore();

  // Load real course/classroom data for sidebar — classrooms first, then
  // academic_contexts fallback (audit C2.8). The primary student-creation
  // flow writes to `classrooms`, so reading only academic_contexts left the
  // "Course Library" sidebar empty in production.
  useEffect(() => {
    if (activePlugin !== "kru") return;
    loadCoursesWithFallback()
      .then((items) => {
        setCourseLibItems(
          items.map((item) => ({
            id: item.id,
            name: item.name,
            grade: item.grade_label || gradeDisplay(item.raw),
            year: item.academic_year || "",
            semester: item.semester || "1",
            icon: SUBJECT_ICON[item.subject_area] || "📚",
            color: SUBJECT_COLOR[item.subject_area] || "#6366f1",
          }))
        );
      })
      .catch(() => {
        setCourseLibItems([]);
      });
  }, [activePlugin]);

  // Load classrooms for student management section
  useEffect(() => {
    if (activePlugin !== "kru") return;
    kruApi.getClassrooms()
      .then((res: any) => {
        const items = res?.data?.items || [];
        setClassroomItems(
          items.map((item: any) => ({
            id: item.id,
            name: item.name,
            grade_level: item.grade_level,
            semester: item.semester,
            academic_year: item.academic_year,
          }))
        );
      })
      .catch(() => {
        setClassroomItems([]); // Fail silently
      });
  }, [activePlugin]);

  const isAnalyticsPage = pathname.startsWith("/plugins/kru/analytics");
  const isStudentMgmtPage = pathname.startsWith("/plugins/kru/workspace") && pathname.includes("/students");
  const isObecPage = pathname.startsWith("/plugins/kru/curriculum-auditor")
    || pathname.startsWith("/plugins/kru/exam-analyzer")
    || pathname.startsWith("/plugins/kru/gradebook");
  // When viewing /admin/* routes, admin nav groups render at the top of the
  // sidebar (above Plugin Workspaces) so admins don't have to scroll past
  // workspace links to reach admin tools. Home ("/") keeps the default order.
  const isInAdminSection = pathname.startsWith("/admin");

  useEffect(() => {
    if (isAnalyticsPage) {
      setSroHubOpen(true);
    }
  }, [isAnalyticsPage]);

  useEffect(() => {
    if (isObecPage) {
      setObecToolsOpen(true);
    }
  }, [isObecPage]);

  const pluginMeta = activePlugin ? PLUGIN_META[activePlugin] : null;

  const handleBackToWorkspace = () => {
    setActivePlugin(null);
    router.push("/");
  };

  // Render the 4 admin nav groups (role-gated). Used in the home branch twice:
  // at the top when viewing /admin/* (admin-priority layout) and at the bottom
  // when on the home workspace (default layout). Extracted to a helper so both
  // call sites stay consistent and the home branch stays readable.
  const renderAdminGroups = () =>
    canAdmin &&
    visibleAdminGroups(userRole).map((group) => (
      <div key={group.label}>
        {!collapsed && (
          <p className="text-xxs font-bold uppercase tracking-widest text-muted-foreground px-3 pt-3 pb-1">
            {group.label} <span className="text-muted-foreground/70 normal-case tracking-normal">/ {group.sublabel}</span>
          </p>
        )}
        {group.items.map((item) => {
          const Icon = item.icon;
          const isActive = isNavItemActive(item.href, pathname);
          return (
            <Link
              key={item.href}
              href={item.href}
              title={collapsed ? `${item.label} (${item.sublabel})` : undefined}
              className={cn(
                "flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-all duration-150",
                collapsed ? "justify-center" : "",
                isActive
                  ? "bg-amber-50 dark:bg-amber-950/60 text-amber-700 dark:text-amber-300 border-l-[3px] border-amber-500 pl-[9px]"
                  : "text-foreground/70 hover:bg-accent hover:text-foreground"
              )}
            >
              <Icon className="h-4.5 w-4.5 flex-shrink-0" />
              {!collapsed && (
                <span className="leading-tight text-left">
                  {item.label}
                  <span className="block text-xxs font-normal text-muted-foreground mt-0.5">
                    {item.sublabel}
                  </span>
                </span>
              )}
            </Link>
          );
        })}
      </div>
    ));

  return (
    <aside
      className={cn(
        "flex flex-col border-r border-border bg-card text-card-foreground shadow-sm transition-all duration-300 sticky top-0 h-screen z-20",
        collapsed ? "w-16" : "w-64"
      )}
    >
      {/* Header */}
      <div className="flex items-center justify-between border-b border-border p-4 h-[57px]">
        {!collapsed && (
          <div className="flex flex-col gap-0.5 min-w-0">
            <span className="font-bold text-base tracking-tight leading-none text-foreground">SRO Platform</span>
            {pluginMeta && (
              <span className={cn("text-xs font-medium flex items-center gap-1.5", pluginMeta.color)}>
                <span className={cn("w-1.5 h-1.5 rounded-full flex-shrink-0", pluginMeta.dot)} />
                {pluginMeta.label}
              </span>
            )}
          </div>
        )}
        <button
          onClick={() => setCollapsed(!collapsed)}
          className="rounded-lg p-1.5 hover:bg-accent text-muted-foreground hover:text-foreground ml-auto flex-shrink-0 transition-colors"
          aria-label="Toggle sidebar"
        >
          {collapsed ? (
            <ChevronRight className="h-4 w-4" />
          ) : (
            <ChevronLeft className="h-4 w-4" />
          )}
        </button>
      </div>

      {/* Nav Items */}
      <nav className="flex-1 overflow-y-auto p-2 space-y-0.5">
        {activePlugin ? (
          <>
            {/* Plugin-specific navigation */}
            {activePlugin === "kru" ? (
              <>
                {/* Section Label */}
                {!collapsed && (
                  <p className="text-xxs font-bold uppercase tracking-widest text-muted-foreground px-3 pt-3 pb-1">
                    KRU Platform
                  </p>
                )}

                {/* ── เมนู 1: จัดการห้องเรียนและรายชื่อ (Dropdown) ── */}
                <div>
                  <button
                    onClick={() => setStudentMgmtOpen((v) => !v)}
                    title={collapsed ? "จัดการห้องเรียนและรายชื่อ" : undefined}
                    className={cn(
                      "w-full flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-all duration-150",
                      collapsed ? "justify-center" : "justify-between",
                      isStudentMgmtPage
                        ? "bg-indigo-50 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300 border-l-[3px] border-indigo-500 pl-[9px]"
                        : "text-foreground/70 hover:bg-accent hover:text-foreground"
                    )}
                  >
                    <span className="flex items-center gap-3">
                      <Users className="h-4 w-4 flex-shrink-0" />
                      {!collapsed && (
                        <span className="leading-tight text-left">
                          จัดการห้องเรียนและรายชื่อ
                          <span className="block text-xxs font-normal text-muted-foreground mt-0.5">
                            Student Identity
                          </span>
                        </span>
                      )}
                    </span>
                    {!collapsed && (
                      <ChevronDown
                        className={cn(
                          "h-3.5 w-3.5 flex-shrink-0 transition-transform duration-200 text-muted-foreground",
                          studentMgmtOpen ? "rotate-180" : ""
                        )}
                      />
                    )}
                  </button>

                  {/* Expanded */}
                  {studentMgmtOpen && !collapsed && (
                    <div className="ml-3 mt-1 pl-3 border-l-2 border-border space-y-0.5">
                      {classroomItems.map((classroom) => {
                        const isActive =
                          pathname === `/plugins/kru/workspace/${classroom.id}/${classroom.academic_year}/students`;
                        return (
                          <button
                            key={classroom.id}
                            onClick={() =>
                              router.push(`/plugins/kru/workspace/${classroom.id}/${classroom.academic_year}/students`)
                            }
                            className={cn(
                              "w-full flex items-center gap-2 rounded-md px-2.5 py-2 text-xs font-medium transition-all duration-150 text-left",
                              isActive
                                ? "bg-indigo-50 text-indigo-700"
                                : "text-muted-foreground hover:bg-accent/50 hover:text-foreground"
                            )}
                          >
                            <span className="flex-1 min-w-0">
                              <span className="block truncate">{classroom.name}</span>
                              <span className="block text-xxs text-muted-foreground">
                                เทอม {classroom.semester} · {classroom.academic_year}
                              </span>
                            </span>
                          </button>
                        );
                      })}

                      <Link
                        href="/plugins/kru/students"
                        className="flex items-center gap-2 rounded-md px-2.5 py-2 text-xs font-medium transition-all duration-150 text-indigo-600 dark:text-indigo-400 hover:bg-indigo-50 dark:hover:bg-indigo-950/60 border border-dashed border-indigo-200 dark:border-indigo-800 mt-1"
                      >
                        <Users className="h-3 w-3 flex-shrink-0" />
                        <span>ดูทุกห้องเรียน</span>
                      </Link>

                      <Link
                        href="/plugins/kru/students"
                        className="flex items-center gap-2 rounded-md px-2.5 py-2 text-xs font-medium transition-all duration-150 text-emerald-600 dark:text-emerald-400 hover:bg-emerald-50 dark:hover:bg-emerald-950/60 border border-dashed border-emerald-200 dark:border-emerald-800 mt-1"
                      >
                        <Plus className="h-3 w-3 flex-shrink-0" />
                        <span>สร้างห้องเรียนใหม่</span>
                      </Link>
                    </div>
                  )}

                  {/* Collapsed — emoji icons only */}
                  {studentMgmtOpen && collapsed && (
                    <div className="mt-1 space-y-0.5">
                      {classroomItems.map((classroom) => (
                        <button
                          key={classroom.id}
                          onClick={() =>
                            router.push(`/plugins/kru/workspace/${classroom.id}/${classroom.academic_year}/students`)
                          }
                          title={classroom.name}
                          className="flex items-center justify-center rounded-md p-2 w-full text-sm transition-all duration-150 text-muted-foreground hover:bg-accent hover:text-foreground/80"
                        >
                          👥
                        </button>
                      ))}
                    </div>
                  )}
                </div>

                {/* ── คลังวิชาเรียน (Dropdown) ── */}
                <div>
                  <button
                    onClick={() => setCourseLibOpen((v) => !v)}
                    title={collapsed ? "คลังวิชาเรียน" : undefined}
                    className={cn(
                      "w-full flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-all duration-150",
                      collapsed ? "justify-center" : "justify-between",
                      pathname === "/plugins/kru" || pathname === "/plugins/kru/workspace"
                        ? "bg-indigo-50 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300 border-l-[3px] border-indigo-500 pl-[9px]"
                        : "text-foreground/70 hover:bg-accent hover:text-foreground"
                    )}
                  >
                    <span className="flex items-center gap-3">
                      <GraduationCap className="h-4 w-4 flex-shrink-0" />
                      {!collapsed && (
                        <span className="leading-tight text-left">
                          คลังวิชาเรียน
                          <span className="block text-xxs font-normal text-muted-foreground mt-0.5">
                            Course Asset
                          </span>
                        </span>
                      )}
                    </span>
                    {!collapsed && (
                      <ChevronDown
                        className={cn(
                          "h-3.5 w-3.5 flex-shrink-0 transition-transform duration-200 text-muted-foreground",
                          courseLibOpen ? "rotate-180" : ""
                        )}
                      />
                    )}
                  </button>

                  {/* Expanded */}
                  {courseLibOpen && !collapsed && (
                    <div className="ml-3 mt-1 pl-3 border-l-2 border-border space-y-0.5">
                      {courseLibItems.map((course) => {
                        const isActive =
                          pathname === "/plugins/kru/workspace" && activeCourse === course.id;
                        return (
                          <button
                            key={course.id}
                            onClick={() =>
                              router.push(`/plugins/kru/workspace?course=${course.id}`)
                            }
                            className={cn(
                              "w-full flex items-center gap-2 rounded-md px-2.5 py-2 text-xs font-medium transition-all duration-150 text-left",
                              isActive
                                ? "bg-indigo-50 text-indigo-700"
                                : "text-muted-foreground hover:bg-accent/50 hover:text-foreground"
                            )}
                          >
                            <span
                              className="w-5 h-5 rounded flex items-center justify-center text-xs flex-shrink-0"
                              style={{ backgroundColor: `${course.color}18` }}
                            >
                              {course.icon}
                            </span>
                            <span className="flex-1 min-w-0">
                              <span className="block truncate">{course.name}</span>
                              <span className="block text-xxs text-muted-foreground">
                                {course.grade} · เทอม {course.semester}
                              </span>
                            </span>
                          </button>
                        );
                      })}

                      <Link
                        href="/plugins/kru/courses"
                        className="flex items-center gap-2 rounded-md px-2.5 py-2 text-xs font-medium transition-all duration-150 text-blue-600 dark:text-blue-400 hover:bg-blue-50 dark:hover:bg-blue-950/60 border border-dashed border-blue-200 dark:border-blue-800 mt-1"
                      >
                        <GraduationCap className="h-3 w-3 flex-shrink-0" />
                        <span>ดูทุกวิชาเรียน</span>
                      </Link>

                      <Link
                        href="/plugins/kru/students"
                        className="flex items-center gap-2 rounded-md px-2.5 py-2 text-xs font-medium transition-all duration-150 text-emerald-600 dark:text-emerald-400 hover:bg-emerald-50 dark:hover:bg-emerald-950/60 border border-dashed border-emerald-200 dark:border-emerald-800 mt-1"
                      >
                        <Plus className="h-3 w-3 flex-shrink-0" />
                        <span>เปิดเรียนวิชาใหม่</span>
                      </Link>
                    </div>
                  )}

                  {/* Collapsed — emoji icons only */}
                  {courseLibOpen && collapsed && (
                    <div className="mt-1 space-y-0.5">
                      {courseLibItems.map((course) => (
                        <button
                          key={course.id}
                          onClick={() =>
                            router.push(`/plugins/kru/workspace?course=${course.id}`)
                          }
                          title={course.name}
                          className="flex items-center justify-center rounded-md p-2 w-full text-sm transition-all duration-150 text-muted-foreground hover:bg-accent hover:text-foreground/80"
                        >
                          {course.icon}
                        </button>
                      ))}
                    </div>
                  )}
                </div>

                {/* ── เมนู 3: ศูนย์สารสนเทศอัจฉริยะ (Dropdown) ── */}
                <div>
                  <button
                    onClick={() => setSroHubOpen((v) => !v)}
                    title={collapsed ? "ศูนย์สารสนเทศอัจฉริยะ" : undefined}
                    className={cn(
                      "w-full flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-all duration-150",
                      collapsed ? "justify-center" : "justify-between",
                      isAnalyticsPage
                        ? "bg-indigo-50 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300 border-l-[3px] border-indigo-500 pl-[9px]"
                        : "text-foreground/70 hover:bg-accent hover:text-foreground"
                    )}
                  >
                    <span className={cn("flex items-center gap-3", collapsed ? "" : "")}>
                      <BarChart2 className="h-4.5 w-4.5 flex-shrink-0" />
                      {!collapsed && (
                        <span className="leading-tight text-left">
                          ศูนย์สารสนเทศอัจฉริยะ
                          <span className="block text-xxs font-normal text-muted-foreground mt-0.5">
                            SRO Hub
                          </span>
                        </span>
                      )}
                    </span>
                    {!collapsed && (
                      <ChevronDown
                        className={cn(
                          "h-3.5 w-3.5 flex-shrink-0 transition-transform duration-200 text-muted-foreground",
                          sroHubOpen ? "rotate-180" : ""
                        )}
                      />
                    )}
                  </button>

                  {/* Sub-items expanded */}
                  {sroHubOpen && !collapsed && (
                    <div className="ml-3 mt-1 pl-3 border-l-2 border-border space-y-0.5">
                      {SRO_HUB_ITEMS.map((item) => {
                        const isMainActive = isAnalyticsPage && activeTab === item.tab;
                        const href = `/plugins/kru/analytics?tab=${item.tab}${item.subItems ? `&sub=${item.subItems[0]?.sub}` : ""}`;
                        return (
                          <div key={item.tab} className="space-y-0.5">
                            <Link
                              href={href}
                              className={cn(
                                "flex items-center gap-2 rounded-md px-2.5 py-2 font-semibold transition-all duration-150",
                                parentSize,
                                isMainActive
                                  ? "bg-indigo-50 text-indigo-700"
                                  : "text-foreground/70 hover:bg-accent/50 hover:text-foreground"
                              )}
                            >
                              <span>
                                {item.emoji} {item.label}
                              </span>
                            </Link>

                            {/* Sub-sub menus */}
                            {item.subItems && isMainActive && (
                              <div className="ml-3 mt-0.5 pl-3 border-l border-border space-y-0.5">
                                {item.subItems.map((sub) => {
                                  const isSubActive = activeSub === sub.sub || (!activeSub && sub.sub === item.subItems[0]?.sub);
                                  return (
                                    <Link
                                      key={sub.sub}
                                      href={`/plugins/kru/analytics?tab=${item.tab}&sub=${sub.sub}`}
                                      className={cn(
                                        "flex items-center gap-2 rounded-md px-2 py-1 font-medium transition-all duration-150",
                                        subSize,
                                        isSubActive
                                          ? "text-blue-700 font-bold bg-blue-50"
                                          : "text-muted-foreground hover:text-foreground"
                                      )}
                                    >
                                      <span>{sub.emoji} {sub.label}</span>
                                    </Link>
                                  );
                                })}
                              </div>
                            )}
                          </div>
                        );
                      })}
                    </div>
                  )}

                  {/* Sub-items collapsed */}
                  {sroHubOpen && collapsed && (
                    <div className="mt-1 space-y-0.5">
                      {SRO_HUB_ITEMS.map((item) => {
                        const isMainActive = isAnalyticsPage && activeTab === item.tab;
                        const href = `/plugins/kru/analytics?tab=${item.tab}${item.subItems ? `&sub=${item.subItems[0]?.sub}` : ""}`;
                        return (
                          <Link
                            key={item.tab}
                            href={href}
                            title={item.label}
                            className={cn(
                              "flex items-center justify-center rounded-md p-2 transition-all duration-150",
                              isMainActive
                                ? "bg-indigo-50 text-indigo-700"
                                : "text-muted-foreground hover:bg-accent hover:text-foreground/80"
                            )}
                          >
                            <span className="text-sm">{item.emoji}</span>
                          </Link>
                        );
                      })}
                    </div>
                  )}
                </div>

                {/* ── เมนู 4: เครื่องมือหลักสูตร OBEC ── */}
                <div>
                  <button
                    onClick={() => setObecToolsOpen((v) => !v)}
                    title={collapsed ? "เครื่องมือหลักสูตร OBEC" : undefined}
                    className={cn(
                      "w-full flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-all duration-150",
                      collapsed ? "justify-center" : "justify-between",
                      isObecPage
                        ? "bg-indigo-50 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300 border-l-[3px] border-indigo-500 pl-[9px]"
                        : "text-foreground/70 hover:bg-accent hover:text-foreground"
                    )}
                  >
                    <span className="flex items-center gap-3">
                      <BookOpen className="h-4 w-4 flex-shrink-0" />
                      {!collapsed && (
                        <span className="leading-tight text-left">
                          เครื่องมือหลักสูตร OBEC
                          <span className="block text-xxs font-normal text-muted-foreground mt-0.5">
                            Curriculum Tools
                          </span>
                        </span>
                      )}
                    </span>
                    {!collapsed && (
                      <ChevronDown
                        className={cn(
                          "h-3.5 w-3.5 flex-shrink-0 transition-transform duration-200 text-muted-foreground",
                          obecToolsOpen ? "rotate-180" : ""
                        )}
                      />
                    )}
                  </button>

                  {/* Expanded */}
                  {obecToolsOpen && !collapsed && (
                    <div className="ml-3 mt-1 pl-3 border-l-2 border-border space-y-0.5">
                      {OBEC_ITEMS.map((item) => {
                        const isActive = pathname === item.href;
                        const colorMap: Record<string, { bg: string; text: string; border: string; hoverBg: string }> = {
                          blue: { bg: "bg-blue-50 dark:bg-blue-950/60", text: "text-blue-700 dark:text-blue-300", border: "border-blue-200 dark:border-blue-800", hoverBg: "hover:bg-blue-50 dark:hover:bg-blue-950/60" },
                          violet: { bg: "bg-violet-50 dark:bg-violet-950/60", text: "text-violet-700 dark:text-violet-300", border: "border-violet-200 dark:border-violet-800", hoverBg: "hover:bg-violet-50 dark:hover:bg-violet-950/60" },
                          teal: { bg: "bg-teal-50 dark:bg-teal-950/60", text: "text-teal-700 dark:text-teal-300", border: "border-teal-200 dark:border-teal-800", hoverBg: "hover:bg-teal-50 dark:hover:bg-teal-950/60" },
                          emerald: { bg: "bg-emerald-50 dark:bg-emerald-950/60", text: "text-emerald-700 dark:text-emerald-300", border: "border-emerald-200 dark:border-emerald-800", hoverBg: "hover:bg-emerald-50 dark:hover:bg-emerald-950/60" },
                          rose: { bg: "bg-rose-50 dark:bg-rose-950/60", text: "text-rose-700 dark:text-rose-300", border: "border-rose-200 dark:border-rose-800", hoverBg: "hover:bg-rose-50 dark:hover:bg-rose-950/60" },
                          amber: { bg: "bg-amber-50 dark:bg-amber-950/60", text: "text-amber-700 dark:text-amber-300", border: "border-amber-200 dark:border-amber-800", hoverBg: "hover:bg-amber-50 dark:hover:bg-amber-950/60" },
                        };
                        const c = (colorMap[item.color] || colorMap.blue) as { bg: string; text: string };
                        const Icon = item.icon;
                        return (
                          <Link
                            key={item.href}
                            href={item.href}
                            className={cn(
                              "flex items-center gap-2 rounded-md px-2.5 py-2 text-xs font-medium transition-all duration-150",
                              isActive
                                ? `${c.bg} ${c.text}`
                                : "text-muted-foreground hover:bg-accent/50 hover:text-foreground"
                            )}
                          >
                            <Icon className="h-3.5 w-3.5 flex-shrink-0" />
                            <span>
                              {item.label}
                              <span className="block text-xxs text-muted-foreground">
                                {item.sublabel}
                              </span>
                            </span>
                          </Link>
                        );
                      })}
                    </div>
                  )}

                  {/* Collapsed */}
                  {obecToolsOpen && collapsed && (
                    <div className="mt-1 space-y-0.5">
                      {OBEC_ITEMS.map((item) => {
                        const isActive = pathname === item.href;
                        return (
                          <Link
                            key={item.href}
                            href={item.href}
                            title={item.label}
                            className={cn(
                              "flex items-center justify-center rounded-md p-2 transition-all duration-150",
                              isActive
                                ? "bg-indigo-50 text-indigo-700"
                                : "text-muted-foreground hover:bg-accent hover:text-foreground/80"
                            )}
                          >
                            <item.icon className="h-4 w-4" />
                          </Link>
                        );
                      })}
                    </div>
                  )}
                </div>

                {/* ── Admin control plane (admin/school_admin only) ──
                    In plugin mode we surface ONLY the KRU-specific Executive
                    Dashboard (a plugin page, not a platform admin route).
                    The 4 shared admin nav groups live exclusively on the home
                    workspace (!activePlugin) to keep plugin sidebars focused.
                    Admins can jump back to /admin via the amber "แผงควบคุมระบบ"
                    shortcut button at the bottom of the sidebar. */}
                {!collapsed && canAdmin && (
                  <div className="border-t border-border/50 mt-2 pt-2" />
                )}
                {canAdmin && (
                  <>
                    {/* Executive dashboard — KRU plugin school-wide aggregate view */}
                    <Link
                      href="/plugins/kru/executive"
                      title={collapsed ? "ภาพรวมโรงเรียน" : undefined}
                      className={cn(
                        "flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-all duration-150",
                        collapsed ? "justify-center" : "",
                        pathname === "/plugins/kru/executive"
                          ? "bg-violet-50 dark:bg-violet-950/60 text-violet-700 dark:text-violet-300 border-l-[3px] border-violet-500 pl-[9px]"
                          : "text-foreground/70 hover:bg-accent hover:text-foreground"
                      )}
                    >
                      <BarChart2 className="h-4 w-4 flex-shrink-0" />
                      {!collapsed && (
                        <span className="leading-tight text-left">
                          🏛️ ภาพรวมโรงเรียน
                          <span className="block text-xxs font-normal text-muted-foreground mt-0.5">
                            Executive Dashboard
                          </span>
                        </span>
                      )}
                    </Link>
                  </>
                )}
              </>
            ) : activePlugin === "paper" ? (
              /* PAPER Plugin Navigation */
              <>
                {!collapsed && (
                  <p className="text-xxs font-bold uppercase tracking-widest text-muted-foreground px-3 pt-3 pb-1">
                    PAPER Plugin
                  </p>
                )}
                {PAPER_NAV.map((item) => {
                  const Icon = item.icon;
                  const isActive = isNavItemActive(item.href, pathname);
                  return (
                    <Link
                      key={item.href}
                      href={item.href}
                      title={collapsed ? item.label : undefined}
                      className={cn(
                        "flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-all duration-150",
                        collapsed ? "justify-center" : "",
                        isActive
                          ? "bg-purple-50 dark:bg-purple-950/60 text-purple-700 dark:text-purple-300 border-l-[3px] border-purple-500 pl-[9px]"
                          : "text-foreground/70 hover:bg-accent hover:text-foreground"
                      )}
                    >
                      <Icon className="h-4.5 w-4.5 flex-shrink-0" />
                      {!collapsed && <span>{item.label}</span>}
                    </Link>
                  );
                })}
              </>
            ) : null}
          </>
        ) : (
          /* ── Plugin Selection (Home) ──
             When viewing /admin/* routes, admin nav groups render at the top
             (admin-priority layout) so admins don't scroll past workspace links.
             On the home workspace ("/"), the default order is used: workspaces
             on top, admin tools below. */
          <>
            {/* Admin section FIRST when in /admin/* (admin-priority layout) */}
            {isInAdminSection && renderAdminGroups()}
            {isInAdminSection && !collapsed && (
              <div className="border-t border-border my-3" />
            )}

            {/* Workspaces — header changes based on context */}
            {!collapsed && (
              <p className="text-xxs font-bold uppercase tracking-widest text-muted-foreground px-3 pt-3 pb-1">
                {isInAdminSection ? (
                  <>ไปยังพื้นที่ทำงาน <span className="text-muted-foreground/70 normal-case tracking-normal">/ Switch to Apps</span></>
                ) : (
                  "Plugin Workspaces"
                )}
              </p>
            )}

            {/* KRU Plugin */}
            <Link
              href="/plugins/kru"
              onClick={() => setActivePlugin("kru")}
              className={cn(
                "flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-all duration-150",
                collapsed ? "justify-center" : "",
                pathname === "/plugins/kru" || pathname.startsWith("/plugins/kru/")
                  ? "bg-indigo-50 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300 border-l-[3px] border-indigo-500 pl-[9px]"
                  : "text-foreground/70 hover:bg-accent hover:text-foreground"
              )}
            >
              <GraduationCap className="h-4.5 w-4.5 flex-shrink-0" />
              {!collapsed && (
                <span className="leading-tight text-left">
                  KRU Platform
                  <span className="block text-xxs font-normal text-muted-foreground mt-0.5">
                    ระบบวิเคราะห์การเรียนรู้
                  </span>
                </span>
              )}
            </Link>

            {/* PAPER Plugin */}
            <Link
              href="/plugins/paper"
              onClick={() => setActivePlugin("paper")}
              className={cn(
                "flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-all duration-150",
                collapsed ? "justify-center" : "",
                pathname === "/plugins/paper" || pathname.startsWith("/plugins/paper/")
                  ? "bg-purple-50 dark:bg-purple-950/60 text-purple-700 dark:text-purple-300 border-l-[3px] border-purple-500 pl-[9px]"
                  : "text-foreground/70 hover:bg-accent hover:text-foreground"
              )}
            >
              <FileSearch className="h-4.5 w-4.5 flex-shrink-0" />
              {!collapsed && (
                <span className="leading-tight text-left">
                  PAPER Plugin
                  <span className="block text-xxs font-normal text-muted-foreground mt-0.5">
                    ระบบวิเคราะห์งานวิจัย
                  </span>
                </span>
              )}
            </Link>

            {/* SMS Plugin (Coming Soon) */}
            <div
              className={cn(
                "flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-all duration-150 opacity-50 cursor-not-allowed",
                collapsed ? "justify-center" : ""
              )}
            >
              <Building2 className="h-4.5 w-4.5 flex-shrink-0 text-muted-foreground" />
              {!collapsed && (
                <span className="leading-tight text-left">
                  SMS Module
                  <span className="block text-xxs font-normal text-muted-foreground mt-0.5">
                    Coming Soon
                  </span>
                </span>
              )}
            </div>

            {/* Workspace Selector (dual-path — ux-ui-v2 §7.3) */}
            <Link
              href="/legacy"
              className={cn(
                "flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-all duration-150",
                collapsed ? "justify-center" : "",
                pathname === "/legacy"
                  ? "bg-slate-100 dark:bg-slate-800 text-foreground border-l-[3px] border-slate-400 pl-[9px]"
                  : "text-foreground/60 hover:bg-accent hover:text-foreground"
              )}
            >
              <LayoutGrid className="h-4.5 w-4.5 flex-shrink-0" />
              {!collapsed && (
                <span className="leading-tight text-left">
                  Workspace Selector
                  <span className="block text-xxs font-normal text-muted-foreground mt-0.5">
                    ระบบเดิม / Legacy
                  </span>
                </span>
              )}
            </Link>

            {/* Default layout (home "/"): divider + admin groups at bottom */}
            {!isInAdminSection && !collapsed && (
              <div className="border-t border-border my-3" />
            )}
            {!isInAdminSection && renderAdminGroups()}
          </>
        )}
      </nav>

      {/* Back to Workspace (plugin mode only) */}
      {activePlugin && (
        <div className="border-t border-border/50 p-2">
          {canAdmin && (
            <Link
              href="/admin"
              onClick={() => setActivePlugin(null)}
              title={collapsed ? "แผงควบคุมระบบ (Admin Console)" : undefined}
              className={cn(
                "flex items-center px-3.5 py-2.5 mb-2 text-xs font-medium rounded-lg border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 text-slate-700 dark:text-slate-200 shadow-sm hover:bg-slate-50 dark:hover:bg-slate-800 hover:border-slate-300 transition-all group",
                collapsed ? "justify-center px-2" : "justify-between"
              )}
            >
              <div className="flex items-center gap-2.5">
                <Shield className="w-4 h-4 text-indigo-600 dark:text-indigo-400" />
                {!collapsed && <span className="font-semibold">แผงควบคุมระบบ</span>}
              </div>
              {!collapsed && (
                <span className="text-[10px] uppercase font-mono px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-500 group-hover:text-slate-700">
                  Admin
                </span>
              )}
            </Link>
          )}
          <Link
            href="/legacy"
            onClick={() => setActivePlugin(null)}
            title={collapsed ? "Workspace Selector" : undefined}
            className={cn(
              "flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium w-full transition-all duration-150",
              "text-muted-foreground hover:bg-accent hover:text-foreground",
              collapsed ? "justify-center" : ""
            )}
          >
            <LayoutGrid className="h-4 w-4 flex-shrink-0" />
            {!collapsed && <span>Workspace Selector</span>}
          </Link>
          <button
            onClick={handleBackToWorkspace}
            title={collapsed ? "Back to Workspace" : undefined}
            className={cn(
              "flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium w-full transition-all duration-150",
              "text-muted-foreground hover:bg-accent hover:text-foreground",
              collapsed ? "justify-center" : ""
            )}
          >
            <ArrowLeft className="h-4 w-4 flex-shrink-0" />
            {!collapsed && <span>กลับหน้าหลัก</span>}
          </button>
        </div>
      )}

      {/* Footer */}
      {!collapsed && !activePlugin && (
        <div className="border-t border-border/50 p-3 text-xs-minus text-muted-foreground">
          SRO Platform V2 &mdash; v2.0.0
        </div>
      )}
    </aside>
  );
}

function SidebarWithSearchParams() {
  const searchParams = useSearchParams();
  const activeCourse = searchParams.get("course") || "";
  const activeTab = searchParams.get("tab") || "";
  const activeSub = searchParams.get("sub") || "";
  return <SidebarContent activeCourse={activeCourse} activeTab={activeTab} activeSub={activeSub} />;
}

export function Sidebar() {
  return (
    <Suspense fallback={<aside className="w-16 border-r bg-card" />}>
      <SidebarWithSearchParams />
    </Suspense>
  );
}
