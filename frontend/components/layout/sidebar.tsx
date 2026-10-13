"use client";

/**
 * Sidebar shell — renders NavSections (unified role-based nav, 6 หมวด).
 * Collapse toggle + brand + footer only; all nav lives in nav-sections.tsx.
 */
import { Suspense, useState } from "react";
import { usePathname, useSearchParams } from "next/navigation";
import { ChevronLeft, ChevronRight, GraduationCap } from "lucide-react";
import { cn } from "@/lib/utils";
import { useFontSize } from "@/lib/accessibility/font-size-provider";
import { useAuthStore } from "@/lib/store/auth-store";
import { NavSections } from "./nav-sections";

function SidebarContent({ activeCourse, activeTab, activeSub }: {
  activeCourse: string;
  activeTab: string;
  activeSub?: string;
}) {
  const { systemScale } = useFontSize();
  const parentSize = { normal: "text-sm", large: "text-base", extra: "text-lg" }[systemScale];
  const [collapsed, setCollapsed] = useState(false);
  const pathname = usePathname();
  const userRole = useAuthStore((state) => state.user?.role);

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
              <p className="text-xxs text-muted-foreground">V2 — ระบบโรงเรียน</p>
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
      <nav className="flex-1 overflow-y-auto p-2 space-y-0.5">
        <NavSections
          collapsed={collapsed}
          pathname={pathname}
          userRole={userRole}
          activeCourse={activeCourse}
          activeTab={activeTab}
          activeSub={activeSub ?? ""}
        />
      </nav>

      {/* Footer */}
      {!collapsed && (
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
