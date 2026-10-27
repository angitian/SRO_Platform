"use client";

/**
 * Sidebar — 4 กลุ่ม navigation (ux-ui-v2 §7.4 redesign).
 * ① 📌 ประจำวัน · ② 📚 จัดการเรียนรู้ · ③ 🏛️ งานบริหาร & วิชาการ (SCHOOL เท่านั้น)
 * · ④ 🗂️ เครื่องมือทั้งหมด (รวม admin/system แบบ role-gated)
 *
 * Mode-aware: กลุ่ม ③ หายอัตโนมัติในโหมด STANDALONE (ยกเว้น super admin — ADR-0019)
 * Role-aware: ใช้ effective role (roleOverride ของ super admin สำหรับ dev preview)
 */
import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useSearchParams, useRouter } from "next/navigation";
import { ChevronDown, ChevronLeft, ChevronRight, GraduationCap } from "lucide-react";
import { cn } from "@/lib/utils";
import { useFontSize } from "@/lib/accessibility/font-size-provider";
import { selectEffectiveRole, useAuthStore } from "@/lib/store/auth-store";
import { useAppMode } from "@/lib/context/app-mode-context";
import { useAdminSchool } from "@/lib/context/admin-school-context";
import { kruApi } from "@/lib/kru-api";
import { loadCoursesWithFallback } from "@/lib/course-source";
import { isActiveLink, NAV_GROUPS, type NavEntry, type NavGroup } from "./nav-model";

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
  const l = item.academic_level;
  const g = item.grade_level;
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

function NavEntryItem({
  entry, collapsed, pathname, role, open, activeCourse, onToggle, onNavigate,
}: {
  entry: NavEntry;
  collapsed: boolean;
  pathname: string;
  role: string;
  open: boolean;
  activeCourse: string;
  onToggle: () => void;
  onNavigate: (href: string) => void;
}) {
  const Icon = entry.icon;
  const isActive = entry.active ? entry.active(pathname) : isActiveLink(entry.href ?? "", pathname);
  const baseCls =
    "w-full flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-all duration-150";
  const activeCls = "bg-indigo-50 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300 border-l-[3px] border-indigo-500 pl-[9px]";
  const idleCls = "text-foreground/70 hover:bg-accent hover:text-foreground";

  if (entry.kind === "link") {
    if (entry.roles && !entry.roles.includes(role)) return null;
    return (
      <Link
        href={entry.href!}
        title={collapsed ? entry.label : undefined}
        className={cn(baseCls, collapsed ? "justify-center" : "", isActive ? activeCls : idleCls)}
      >
        <Icon className="h-4.5 w-4.5 flex-shrink-0" />
        {!collapsed && (
          <span className="leading-tight text-left">
            {entry.label}
            <span className="block text-xxs font-normal text-muted-foreground mt-0.5">{entry.sublabel}</span>
          </span>
        )}
      </Link>
    );
  }

  // course-lib / students-mgmt — collapsible submenu (data ต่างกันที่ parent)
  return (
    <div>
      <button
        onClick={onToggle}
        title={collapsed ? entry.label : undefined}
        className={cn(baseCls, collapsed ? "justify-center" : "justify-between", isActive ? activeCls : idleCls)}
      >
        <span className="flex items-center gap-3">
          <Icon className="h-4 w-4 flex-shrink-0" />
          {!collapsed && (
            <span className="leading-tight text-left">
              {entry.label}
              <span className="block text-xxs font-normal text-muted-foreground mt-0.5">{entry.sublabel}</span>
            </span>
          )}
        </span>
        {!collapsed && (
          <ChevronDown
            className={cn("h-3.5 w-3.5 flex-shrink-0 transition-transform duration-200 text-muted-foreground", open ? "rotate-180" : "")}
          />
        )}
      </button>
      {open && !collapsed && (
        <div className="ml-3 mt-1 pl-3 border-l-2 border-border space-y-0.5">
          {entry.kind === "course-lib" ? (
            <CourseSubmenu collapsed={collapsed} activeCourse={activeCourse} onNavigate={onNavigate} />
          ) : (
            <ClassroomSubmenu collapsed={collapsed} pathname={pathname} onNavigate={onNavigate} />
          )}
        </div>
      )}
    </div>
  );
}

function CourseSubmenu({
  collapsed, activeCourse, onNavigate,
}: {
  collapsed: boolean; activeCourse: string; onNavigate: (href: string) => void;
}) {
  const [items, setItems] = useState<SidebarCourse[]>([]);
  useEffect(() => {
    loadCoursesWithFallback()
      .then((list) =>
        setItems(
          list.map((item) => ({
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
      .catch(() => setItems([]));
  }, []);

  if (collapsed) {
    return (
      <div className="mt-1 space-y-0.5">
        {items.map((c) => (
          <button
            key={c.id}
            onClick={() => onNavigate(`/plugins/kru/workspace?course=${c.id}`)}
            title={c.name}
            className="flex items-center justify-center rounded-md p-2 w-full text-sm text-muted-foreground hover:bg-accent"
          >
            {c.icon}
          </button>
        ))}
      </div>
    );
  }
  return (
    <>
      {items.map((c) => {
        const isActive = activeCourse === c.id;
        return (
          <button
            key={c.id}
            onClick={() => onNavigate(`/plugins/kru/workspace?course=${c.id}`)}
            className={cn(
              "w-full flex items-center gap-2 rounded-md px-2.5 py-2 text-xs font-medium transition-all duration-150 text-left",
              isActive ? "bg-indigo-50 text-indigo-700" : "text-muted-foreground hover:bg-accent/50 hover:text-foreground"
            )}
          >
            <span className="w-5 h-5 rounded flex items-center justify-center text-xs flex-shrink-0" style={{ backgroundColor: `${c.color}18` }}>
              {c.icon}
            </span>
            <span className="flex-1 min-w-0">
              <span className="block truncate">{c.name}</span>
              <span className="block text-xxs text-muted-foreground">{c.grade} · เทอม {c.semester}</span>
            </span>
          </button>
        );
      })}
      <Link href="/plugins/kru/courses" className="flex items-center gap-2 rounded-md px-2.5 py-2 text-xs font-medium text-blue-600 dark:text-blue-400 hover:bg-blue-50 border border-dashed border-blue-200 dark:border-blue-800 mt-1">
        <GraduationCap className="h-3 w-3 flex-shrink-0" />
        <span>ดูทุกวิชาเรียน</span>
      </Link>
      <Link href="/plugins/kru/students" className="flex items-center gap-2 rounded-md px-2.5 py-2 text-xs font-medium text-emerald-600 dark:text-emerald-400 hover:bg-emerald-50 border border-dashed border-emerald-200 dark:border-emerald-800 mt-1">
        <span className="text-xs">👥</span>
        <span>เปิดเรียนวิชาใหม่</span>
      </Link>
    </>
  );
}

function ClassroomSubmenu({
  collapsed, pathname, onNavigate,
}: {
  collapsed: boolean; pathname: string; onNavigate: (href: string) => void;
}) {
  const [items, setItems] = useState<SidebarClassroom[]>([]);
  useEffect(() => {
    kruApi
      .getClassrooms()
      .then((res: any) => {
        const list: any[] = res?.data?.items || [];
        setItems(
          list.map((item) => ({
            id: item.id,
            name: item.name,
            grade_level: item.grade_level,
            semester: item.semester,
            academic_year: item.academic_year,
          }))
        );
      })
      .catch(() => setItems([]));
  }, []);

  if (collapsed) {
    return (
      <div className="mt-1 space-y-0.5">
        {items.map((c) => (
          <button
            key={c.id}
            onClick={() => onNavigate(`/plugins/kru/workspace/${c.id}/${c.academic_year}/students`)}
            title={c.name}
            className="flex items-center justify-center rounded-md p-2 w-full text-sm text-muted-foreground hover:bg-accent"
          >
            🏫
          </button>
        ))}
      </div>
    );
  }
  return (
    <>
      {items.map((c) => {
        const isActive = pathname === `/plugins/kru/workspace/${c.id}/${c.academic_year}/students`;
        return (
          <button
            key={c.id}
            onClick={() => onNavigate(`/plugins/kru/workspace/${c.id}/${c.academic_year}/students`)}
            className={cn(
              "w-full flex items-center gap-2 rounded-md px-2.5 py-2 text-xs font-medium text-left",
              isActive ? "bg-indigo-50 text-indigo-700" : "text-muted-foreground hover:bg-accent/50 hover:text-foreground"
            )}
          >
            <span className="truncate">{c.name}</span>
            <span className="ml-auto text-xxs text-muted-foreground">
              {c.grade_level >= 7 ? `ม.${c.grade_level - 6}` : `ป.${c.grade_level}`}
            </span>
          </button>
        );
      })}
    </>
  );
}

function GroupSection({
  group, collapsed, pathname, role, activeCourse, onNavigate,
}: {
  group: NavGroup;
  collapsed: boolean;
  pathname: string;
  role: string;
  activeCourse: string;
  onNavigate: (href: string) => void;
}) {
  const [openKinds, setOpenKinds] = useState<Record<string, boolean>>({
    "course-lib": true,
    "students-mgmt": false,
  });
  return (
    <div className="mb-1">
      {!collapsed && (
        <p className="px-3 pt-3 pb-1 text-xxs font-semibold uppercase tracking-widest text-muted-foreground/70 flex items-center gap-1">
          <span>{group.emoji}</span> {group.title}
          <span className="hidden lg:inline normal-case tracking-normal text-muted-foreground/50">/ {group.en}</span>
        </p>
      )}
      <div className="space-y-0.5">
        {group.entries.map((entry) => (
          <NavEntryItem
            key={`${group.title}-${entry.label}`}
            entry={entry}
            collapsed={collapsed}
            pathname={pathname}
            role={role}
            open={!!openKinds[entry.kind]}
            activeCourse={activeCourse}
            onToggle={() => setOpenKinds((v) => ({ ...v, [entry.kind]: !v[entry.kind] }))}
            onNavigate={onNavigate}
          />
        ))}
      </div>
    </div>
  );
}

function SidebarContent({ activeCourse }: { activeCourse: string }) {
  const { systemScale } = useFontSize();
  const parentSize = { normal: "text-sm", large: "text-base", extra: "text-lg" }[systemScale];
  const [collapsed, setCollapsed] = useState(false);
  const pathname = usePathname();
  const router = useRouter();
  const userRole = useAuthStore(selectEffectiveRole);
  const { currentMode } = useAppMode();
  const { isAdmin, adminSchoolName } = useAdminSchool();
  const role = userRole ?? "teacher";

  // super admin (effective role = admin) ข้ามโหมด — เห็นทุกกลุ่มแม้ STANDALONE
  const visibleGroups = NAV_GROUPS.filter((g) => {
    if (g.modes && !g.modes.includes(currentMode) && role !== "admin") return false;
    if (g.roles && !g.roles.includes(role)) return false;
    return true;
  });

  const navigate = (href: string) => router.push(href);

  return (
    <aside
      className={cn(
        "flex flex-col h-full border-r border-border bg-card transition-all duration-200",
        collapsed ? "w-16" : "w-64"
      )}
    >
      {/* Brand + collapse */}
      <div className={cn("flex items-center gap-2 border-b border-border/50 px-3 py-3", collapsed ? "justify-center" : "justify-between")}>
        {!collapsed && (
          <div className="flex items-center gap-2 min-w-0">
            <div className="rounded-lg bg-indigo-600 p-1.5 flex-shrink-0">
              <GraduationCap className="h-4 w-4 text-white" />
            </div>
            <div className="leading-tight min-w-0">
              <p className={cn("font-bold text-foreground truncate", parentSize)}>SRO Platform</p>
              <p className="text-xxs text-muted-foreground truncate">
                {isAdmin && adminSchoolName
                  ? `จัดการ: ${adminSchoolName}`
                  : currentMode === "SCHOOL"
                    ? "V2 — ระบบโรงเรียน"
                    : "V2 — โหมดอิสระ"}
              </p>
            </div>
          </div>
        )}
        <button
          onClick={() => setCollapsed((v) => !v)}
          className="rounded-lg p-1.5 text-muted-foreground hover:bg-accent hover:text-foreground"
          aria-label={collapsed ? "ขยายเมนู" : "ย่อเมนู"}
          title={collapsed ? "ขยายเมนู" : "ย่อเมนู"}
        >
          {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
        </button>
      </div>

      {/* Nav */}
      <nav className="flex-1 overflow-y-auto p-2 space-y-1" aria-label="เมนูหลัก">
        {visibleGroups.map((group) => (
          <GroupSection
            key={group.title}
            group={group}
            collapsed={collapsed}
            pathname={pathname}
            role={role}
            activeCourse={activeCourse}
            onNavigate={navigate}
          />
        ))}
      </nav>

      {/* Footer */}
      {!collapsed && (
        <div className="border-t border-border/50 p-3 text-xs-minus text-muted-foreground">
          SRO Platform V2 — v2.0.0
        </div>
      )}
    </aside>
  );
}

function SidebarWithSearchParams() {
  const searchParams = useSearchParams();
  const activeCourse = searchParams.get("course") || "";
  return <SidebarContent activeCourse={activeCourse} />;
}

export function Sidebar() {
  return (
    <Suspense fallback={<aside className="w-16 border-r bg-card" />}>
      <SidebarWithSearchParams />
    </Suspense>
  );
}
