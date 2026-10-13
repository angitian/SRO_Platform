"use client";

/**
 * NavSections — unified role-based sidebar navigation (ux-ui-v2 §7.4 redesign).
 *
 * 6 หมวด (แสดงตาม role, หมวดที่ role ไม่เห็นจะถูกซ่อนทั้งหมวด):
 *   ① ภาพรวม          — ภาพรวมวันนี้ / Workspace Selector
 *   ② งานวันนี้        — ตารางสอน · Mission Control · GovDoc
 *   ③ การจัดการเรียนรู้ — KRU หน้าแรก (+คลังวิชาเรียน) · นักเรียน (+ห้องเรียน)
 *                        · สมุดคะแนน · วิเคราะห์ผล (SRO Hub) · รายงานห้องเรียน
 *                        · วิเคราะห์ข้อสอบ · ตรวจหลักสูตร OBEC
 *   ④ วิชาการ/บริหาร   — ภาพรวมโรงเรียน (Executive)
 *   ⑤ ระบบ            — admin 7 หน้า (role-gated)
 *   ⑥ แพลตฟอร์ม/งานวิจัย — PAPER · เอกสาร · วิเคราะห์ · Agents · ตั้งค่า
 *
 * ไม่สลับโหมดตาม activePlugin อีกต่อไป — sidebar เดียวตลอด
 */
import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  Activity,
  BarChart2,
  BookOpen,
  Building2,
  CalendarRange,
  ChevronDown,
  FileSearch,
  FileText,
  FolderOpen,
  GraduationCap,
  Home,
  LayoutGrid,
  Radar,
  Settings,
  Shield,
  Table2,
  Upload,
  Users,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { kruApi } from "@/lib/kru-api";
import { loadCoursesWithFallback } from "@/lib/course-source";

// ── role helpers ────────────────────────────────────────────────────────────
const TEACHER_PLUS = ["teacher", "mep_head", "school_admin", "academic_head", "admin"];
const MANAGER = ["school_admin", "academic_head", "director", "admin"];
const ADMIN = ["admin", "school_admin"];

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

// ── SRO Hub analytics tabs (sub-menu ของ "วิเคราะห์ผล") ─────────────────────
const SRO_HUB_ITEMS = [
  { tab: "overview", label: "ภาพรวมระบบ", emoji: "🏠" },
  { tab: "data-browser", label: "เรียกดูข้อมูล", emoji: "📋",
    subItems: [
      { sub: "classrooms", label: "ห้องเรียน", emoji: "🏫" },
      { sub: "students", label: "นักเรียน", emoji: "👥" },
      { sub: "lesson-plans", label: "แผนการสอน", emoji: "📝" },
      { sub: "assessment-items", label: "ข้อสอบ", emoji: "❓" },
      { sub: "report-cards", label: "รายงานผล", emoji: "📊" },
    ] },
  { tab: "single-factor", label: "วิเคราะห์ปัจจัยเดี่ยว", emoji: "📊",
    subItems: [
      { sub: "lesson", label: "แผนการสอน", emoji: "📝" },
      { sub: "exam", label: "ข้อสอบ", emoji: "❓" },
      { sub: "score", label: "คะแนนสอบ", emoji: "📊" },
    ] },
  { tab: "multi-factor", label: "วิเคราะห์หลายปัจจัย", emoji: "🔬",
    subItems: [
      { sub: "overview", label: "ภาพรวมห้องเรียน", emoji: "🏫" },
      { sub: "progress", label: "พัฒนาการนักเรียน", emoji: "📈" },
      { sub: "bloom", label: "Bloom Analysis", emoji: "🧠" },
      { sub: "remedial", label: "กลุ่มซ่อมเสริม", emoji: "🔄" },
    ] },
  { tab: "ai-analysis", label: "AI วิเคราะห์เชิงลึก", emoji: "🤖",
    subItems: [
      { sub: "summary", label: "AI ภาพรวม", emoji: "🤖" },
      { sub: "student", label: "AI รายบุคคล", emoji: "🧑‍🎓" },
      { sub: "crossclass", label: "AI เปรียบเทียบ", emoji: "📊" },
    ] },
];

// ── Nav model ────────────────────────────────────────────────────────────────
type NavKind = "link" | "section-header" | "course-lib" | "students-mgmt" | "sro-hub";

interface NavEntry {
  kind: NavKind;
  href?: string;
  label: string;
  sublabel?: string;
  icon?: typeof Home;
  roles?: string[];           // undefined = ทุก role
  active?: (pathname: string, ctx: NavCtx) => boolean;
}

interface NavCtx {
  activeCourse: string;
  activeTab: string;
  activeSub: string;
}

const isActiveLink = (href: string, pathname: string) =>
  pathname === href || pathname.startsWith(`${href}/`);

const NAV_SECTIONS: { title: string; en: string; roles?: string[]; entries: NavEntry[] }[] = [
  {
    title: "ภาพรวม", en: "Overview",
    entries: [
      { kind: "link", href: "/", label: "ภาพรวมวันนี้", sublabel: "Home / Personal Portal", icon: Home },
      { kind: "link", href: "/legacy", label: "Workspace Selector", sublabel: "ระบบเดิม / Legacy", icon: LayoutGrid },
    ],
  },
  {
    title: "งานวันนี้", en: "Today",
    roles: TEACHER_PLUS,
    entries: [
      { kind: "link", href: "/plugins/kru/timetable", label: "ตารางสอน", sublabel: "จัดตาราง + สอนแทน", icon: Table2 },
      { kind: "link", href: "/plugins/kru/mission-control", label: "Mission Control", sublabel: "ปฏิทิน/งาน/pacing", icon: Radar },
      { kind: "link", href: "/plugins/kru/govdoc", label: "GovDoc", sublabel: "สกัดคำสั่ง/หนังสือเวียน", icon: FileText },
    ],
  },
  {
    title: "การจัดการเรียนรู้", en: "Teaching",
    roles: TEACHER_PLUS,
    entries: [
      { kind: "course-lib", label: "คลังวิชาเรียน", sublabel: "Course Asset", icon: GraduationCap,
        active: (p) => p === "/plugins/kru" || p === "/plugins/kru/workspace" || p.startsWith("/plugins/kru/courses") },
      { kind: "students-mgmt", label: "จัดการห้องเรียนและรายชื่อ", sublabel: "Student Identity", icon: Users,
        active: (p) => p.startsWith("/plugins/kru/workspace") && p.includes("/students") },
      { kind: "link", href: "/plugins/kru/students", label: "นักเรียน", sublabel: "รายชื่อนักเรียน", icon: Users },
      { kind: "link", href: "/plugins/kru/gradebook", label: "สมุดคะแนน", sublabel: "คะแนนตามตัวชี้วัด", icon: GraduationCap },
      { kind: "sro-hub", label: "วิเคราะห์ผลการเรียนรู้", sublabel: "Analytics", icon: BarChart2,
        active: (p) => p.startsWith("/plugins/kru/analytics") },
      { kind: "link", href: "/plugins/kru/classroom-report", label: "รายงานห้องเรียน", sublabel: "Classroom Report", icon: FileText },
      { kind: "link", href: "/plugins/kru/exam-analyzer", label: "วิเคราะห์ข้อสอบ", sublabel: "AI ตรวจความครอบคลุม", icon: BookOpen },
      { kind: "link", href: "/plugins/kru/curriculum-auditor", label: "ตรวจสอบหลักสูตร", sublabel: "ตัวชี้วัด OBEC", icon: BookOpen },
    ],
  },
  {
    title: "วิชาการ/บริหาร", en: "Academic Admin",
    roles: MANAGER,
    entries: [
      { kind: "link", href: "/plugins/kru/executive", label: "ภาพรวมโรงเรียน", sublabel: "Executive Dashboard", icon: Building2 },
    ],
  },
  {
    title: "ระบบ", en: "System",
    roles: ADMIN,
    entries: [
      { kind: "link", href: "/admin", label: "ภาพรวมระบบ", sublabel: "System Overview", icon: Home },
      { kind: "link", href: "/admin/users", label: "จัดการผู้ใช้", sublabel: "User Management", icon: Users },
      { kind: "link", href: "/admin/rbac-management", label: "โครงสร้างและสิทธิ์", sublabel: "Structure & Access", icon: Shield },
      { kind: "link", href: "/admin/usage", label: "การใช้งานและ Log", sublabel: "Usage & Audit", icon: FileText },
      { kind: "link", href: "/admin/key-management", label: "จัดการกุญแจ", sublabel: "Key Management", icon: Shield },
      { kind: "link", href: "/admin/health", label: "สุขภาพระบบ", sublabel: "System Health", icon: Activity },
      { kind: "link", href: "/admin/curriculum-import", label: "นำเข้าหลักสูตร", sublabel: "Curriculum Import", icon: BookOpen, roles: ["admin"] },
    ],
  },
  {
    title: "แพลตฟอร์ม/งานวิจัย", en: "Platform",
    entries: [
      { kind: "link", href: "/plugins/paper", label: "PAPER Plugin", sublabel: "ระบบวิเคราะห์งานวิจัย", icon: FileSearch },
      { kind: "link", href: "/documents", label: "เอกสาร", sublabel: "Documents Library", icon: FolderOpen },
      { kind: "link", href: "/analysis", label: "วิเคราะห์", sublabel: "Analysis", icon: BarChart2 },
      { kind: "link", href: "/agents", label: "AI Agents", sublabel: "Agents", icon: Users },
      { kind: "link", href: "/settings", label: "ตั้งค่า", sublabel: "Settings", icon: Settings },
    ],
  },
];

const LINK_COLORS: Record<string, { bg: string; text: string }> = {
  indigo: { bg: "bg-indigo-50 dark:bg-indigo-950/60", text: "text-indigo-700 dark:text-indigo-300" },
  blue: { bg: "bg-blue-50 dark:bg-blue-950/60", text: "text-blue-700 dark:text-blue-300" },
  emerald: { bg: "bg-emerald-50 dark:bg-emerald-950/60", text: "text-emerald-700 dark:text-emerald-300" },
  rose: { bg: "bg-rose-50 dark:bg-rose-950/60", text: "text-rose-700 dark:text-rose-300" },
  amber: { bg: "bg-amber-50 dark:bg-amber-950/60", text: "text-amber-700 dark:text-amber-300" },
};

interface NavSectionsProps {
  collapsed: boolean;
  pathname: string;
  userRole?: string | null;
  activeCourse: string;
  activeTab: string;
  activeSub: string;
}

export function NavSections({ collapsed, pathname, userRole, activeCourse, activeTab, activeSub }: NavSectionsProps) {
  const router = useRouter();
  const [courseLibOpen, setCourseLibOpen] = useState(true);
  const [studentMgmtOpen, setStudentMgmtOpen] = useState(false);
  const [sroHubOpen, setSroHubOpen] = useState(false);
  const [courseLibItems, setCourseLibItems] = useState<SidebarCourse[]>([]);
  const [classroomItems, setClassroomItems] = useState<SidebarClassroom[]>([]);

  // Dynamic data (shown for teacher+ regardless of activePlugin now)
  useEffect(() => {
    loadCoursesWithFallback()
      .then((items) =>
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
        )
      )
      .catch(() => setCourseLibItems([]));
  }, []);

  useEffect(() => {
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
      .catch(() => setClassroomItems([]));
  }, []);

  const isAnalyticsPage = pathname.startsWith("/plugins/kru/analytics");
  useEffect(() => { if (isAnalyticsPage) setSroHubOpen(true); }, [isAnalyticsPage]);

  const role = userRole ?? "teacher";
  const ctx: NavCtx = { activeCourse, activeTab, activeSub };

  const renderEntry = (entry: NavEntry, key: string) => {
    switch (entry.kind) {
      case "link": {
        if (entry.roles && !entry.roles.includes(role)) return null;
        const Icon = entry.icon ?? Home;
        const isActive = entry.active ? entry.active(pathname, ctx) : isActiveLink(entry.href!, pathname);
        const color = LINK_COLORS.indigo!;
        return (
          <Link
            key={key}
            href={entry.href!}
            title={collapsed ? entry.label : undefined}
            className={cn(
              "flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-all duration-150",
              collapsed ? "justify-center" : "",
              isActive
                ? `${color.bg} ${color.text} border-l-[3px] border-indigo-500 pl-[9px]`
                : "text-foreground/70 hover:bg-accent hover:text-foreground"
            )}
          >
            <Icon className="h-4.5 w-4.5 flex-shrink-0" />
            {!collapsed && (
              <span className="leading-tight text-left">
                {entry.label}
                {entry.sublabel && (
                  <span className="block text-xxs font-normal text-muted-foreground mt-0.5">{entry.sublabel}</span>
                )}
              </span>
            )}
          </Link>
        );
      }
      case "course-lib":
        return (
          <div key={key}>
            <button
              onClick={() => setCourseLibOpen((v) => !v)}
              title={collapsed ? entry.label : undefined}
              className={cn(
                "w-full flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-all duration-150",
                collapsed ? "justify-center" : "justify-between",
                entry.active?.(pathname, ctx)
                  ? "bg-indigo-50 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300 border-l-[3px] border-indigo-500 pl-[9px]"
                  : "text-foreground/70 hover:bg-accent hover:text-foreground"
              )}
            >
              <span className="flex items-center gap-3">
                <GraduationCap className="h-4 w-4 flex-shrink-0" />
                {!collapsed && (
                  <span className="leading-tight text-left">
                    {entry.label}
                    <span className="block text-xxs font-normal text-muted-foreground mt-0.5">{entry.sublabel}</span>
                  </span>
                )}
              </span>
              {!collapsed && (
                <ChevronDown className={cn("h-3.5 w-3.5 flex-shrink-0 transition-transform duration-200 text-muted-foreground", courseLibOpen ? "rotate-180" : "")} />
              )}
            </button>
            {courseLibOpen && !collapsed && (
              <div className="ml-3 mt-1 pl-3 border-l-2 border-border space-y-0.5">
                {courseLibItems.map((course) => {
                  const isActive = pathname === "/plugins/kru/workspace" && activeCourse === course.id;
                  return (
                    <button
                      key={course.id}
                      onClick={() => router.push(`/plugins/kru/workspace?course=${course.id}`)}
                      className={cn(
                        "w-full flex items-center gap-2 rounded-md px-2.5 py-2 text-xs font-medium transition-all duration-150 text-left",
                        isActive ? "bg-indigo-50 text-indigo-700" : "text-muted-foreground hover:bg-accent/50 hover:text-foreground"
                      )}
                    >
                      <span className="w-5 h-5 rounded flex items-center justify-center text-xs flex-shrink-0" style={{ backgroundColor: `${course.color}18` }}>
                        {course.icon}
                      </span>
                      <span className="flex-1 min-w-0">
                        <span className="block truncate">{course.name}</span>
                        <span className="block text-xxs text-muted-foreground">{course.grade} · เทอม {course.semester}</span>
                      </span>
                    </button>
                  );
                })}
                <Link href="/plugins/kru/courses" className="flex items-center gap-2 rounded-md px-2.5 py-2 text-xs font-medium text-blue-600 dark:text-blue-400 hover:bg-blue-50 border border-dashed border-blue-200 dark:border-blue-800 mt-1">
                  <GraduationCap className="h-3 w-3 flex-shrink-0" />
                  <span>ดูทุกวิชาเรียน</span>
                </Link>
                <Link href="/plugins/kru/students" className="flex items-center gap-2 rounded-md px-2.5 py-2 text-xs font-medium text-emerald-600 dark:text-emerald-400 hover:bg-emerald-50 border border-dashed border-emerald-200 dark:border-emerald-800 mt-1">
                  <Users className="h-3 w-3 flex-shrink-0" />
                  <span>เปิดเรียนวิชาใหม่</span>
                </Link>
              </div>
            )}
            {courseLibOpen && collapsed && (
              <div className="mt-1 space-y-0.5">
                {courseLibItems.map((course) => (
                  <button
                    key={course.id}
                    onClick={() => router.push(`/plugins/kru/workspace?course=${course.id}`)}
                    title={course.name}
                    className="flex items-center justify-center rounded-md p-2 w-full text-sm text-muted-foreground hover:bg-accent"
                  >
                    {course.icon}
                  </button>
                ))}
              </div>
            )}
          </div>
        );
      case "students-mgmt":
        return (
          <div key={key}>
            <button
              onClick={() => setStudentMgmtOpen((v) => !v)}
              title={collapsed ? entry.label : undefined}
              className={cn(
                "w-full flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-all duration-150",
                collapsed ? "justify-center" : "justify-between",
                entry.active?.(pathname, ctx)
                  ? "bg-indigo-50 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300 border-l-[3px] border-indigo-500 pl-[9px]"
                  : "text-foreground/70 hover:bg-accent hover:text-foreground"
              )}
            >
              <span className="flex items-center gap-3">
                <Users className="h-4 w-4 flex-shrink-0" />
                {!collapsed && (
                  <span className="leading-tight text-left">
                    {entry.label}
                    <span className="block text-xxs font-normal text-muted-foreground mt-0.5">{entry.sublabel}</span>
                  </span>
                )}
              </span>
              {!collapsed && (
                <ChevronDown className={cn("h-3.5 w-3.5 flex-shrink-0 transition-transform duration-200 text-muted-foreground", studentMgmtOpen ? "rotate-180" : "")} />
              )}
            </button>
            {studentMgmtOpen && !collapsed && (
              <div className="ml-3 mt-1 pl-3 border-l-2 border-border space-y-0.5">
                {classroomItems.map((classroom) => (
                  <button
                    key={classroom.id}
                    onClick={() => router.push(`/plugins/kru/workspace/${classroom.id}/${classroom.academic_year}/students`)}
                    className={cn(
                      "w-full flex items-center gap-2 rounded-md px-2.5 py-2 text-xs font-medium text-left",
                      pathname === `/plugins/kru/workspace/${classroom.id}/${classroom.academic_year}/students`
                        ? "bg-indigo-50 text-indigo-700"
                        : "text-muted-foreground hover:bg-accent/50 hover:text-foreground"
                    )}
                  >
                    <span className="truncate">{classroom.name}</span>
                    <span className="ml-auto text-xxs text-muted-foreground">{classroom.grade_level}</span>
                  </button>
                ))}
              </div>
            )}
            {studentMgmtOpen && collapsed && (
              <div className="mt-1 space-y-0.5">
                {classroomItems.map((classroom) => (
                  <button
                    key={classroom.id}
                    onClick={() => router.push(`/plugins/kru/workspace/${classroom.id}/${classroom.academic_year}/students`)}
                    title={classroom.name}
                    className="flex items-center justify-center rounded-md p-2 w-full text-sm text-muted-foreground hover:bg-accent"
                  >
                    🏫
                  </button>
                ))}
              </div>
            )}
          </div>
        );
      case "sro-hub":
        return (
          <div key={key}>
            <button
              onClick={() => setSroHubOpen((v) => !v)}
              title={collapsed ? entry.label : undefined}
              className={cn(
                "w-full flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-all duration-150",
                collapsed ? "justify-center" : "justify-between",
                entry.active?.(pathname, ctx)
                  ? "bg-indigo-50 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300 border-l-[3px] border-indigo-500 pl-[9px]"
                  : "text-foreground/70 hover:bg-accent hover:text-foreground"
              )}
            >
              <span className="flex items-center gap-3">
                <BarChart2 className="h-4.5 w-4.5 flex-shrink-0" />
                {!collapsed && (
                  <span className="leading-tight text-left">
                    {entry.label}
                    <span className="block text-xxs font-normal text-muted-foreground mt-0.5">{entry.sublabel}</span>
                  </span>
                )}
              </span>
              {!collapsed && (
                <ChevronDown className={cn("h-3.5 w-3.5 flex-shrink-0 transition-transform duration-200 text-muted-foreground", sroHubOpen ? "rotate-180" : "")} />
              )}
            </button>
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
                          "flex items-center gap-2 rounded-md px-2.5 py-2 text-xs font-semibold transition-all duration-150",
                          isMainActive ? "bg-indigo-50 text-indigo-700" : "text-foreground/70 hover:bg-accent/50 hover:text-foreground"
                        )}
                      >
                        <span>{item.emoji} {item.label}</span>
                      </Link>
                      {item.subItems && isMainActive && (
                        <div className="ml-3 mt-0.5 pl-3 border-l border-border space-y-0.5">
                          {item.subItems.map((sub) => {
                            const isSubActive = activeSub === sub.sub || (!activeSub && sub.sub === item.subItems![0]?.sub);
                            return (
                              <Link
                                key={sub.sub}
                                href={`/plugins/kru/analytics?tab=${item.tab}&sub=${sub.sub}`}
                                className={cn(
                                  "flex items-center gap-2 rounded-md px-2 py-1 text-xs font-medium transition-all duration-150",
                                  isSubActive ? "text-blue-700 font-bold bg-blue-50" : "text-muted-foreground hover:text-foreground"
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
            {sroHubOpen && collapsed && (
              <div className="mt-1 space-y-0.5">
                {SRO_HUB_ITEMS.map((item) => (
                  <Link
                    key={item.tab}
                    href={`/plugins/kru/analytics?tab=${item.tab}`}
                    title={item.label}
                    className="flex items-center justify-center rounded-md p-2 text-muted-foreground hover:bg-accent"
                  >
                    <span className="text-sm">{item.emoji}</span>
                  </Link>
                ))}
              </div>
            )}
          </div>
        );
      default:
        return null;
    }
  };

  return (
    <>
      {NAV_SECTIONS.map((section, si) => {
        if (section.roles && !section.roles.includes(role)) return null;
        const visibleEntries = section.entries.filter(
          (e) => !e.roles || e.roles.includes(role)
        );
        if (visibleEntries.length === 0) return null;
        return (
          <div key={section.title} className="mt-1">
            {!collapsed && (
              <p className="text-xxs font-bold uppercase tracking-widest text-muted-foreground px-3 pt-3 pb-1">
                {section.title}{" "}
                <span className="font-normal normal-case tracking-normal text-muted-foreground/60">
                  / {section.en}
                </span>
              </p>
            )}
            <div className="space-y-0.5">
              {visibleEntries.map((entry, ei) => renderEntry(entry, `${si}-${ei}`))}
            </div>
          </div>
        );
      })}
    </>
  );
}
