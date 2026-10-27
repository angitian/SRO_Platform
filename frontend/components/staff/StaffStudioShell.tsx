"use client";

/**
 * StaffStudioShell — standalone fullscreen workspace for ทะเบียนบุคลากร & บทบาท.
 *
 * Rendered inside AppShell's FULLSCREEN_PREFIXES ("/plugins/kru/staff"), so the
 * main system sidebar/header/footer are hidden — same pattern as
 * /plugins/kru/timetable/workspace (TimetableRail).
 *
 * Top bar: [← คลังแอปพลิเคชัน] + ☰ + title + school selector.
 * Left rail (port จาก prototype #side-nav): 2 กลุ่มเมนู —
 *   📂 ฐานข้อมูลโรงเรียน: ห้องเรียน / คลังวิชา / กิจกรรมพิเศษ
 *   👥 จัดสรรบุคลากร:  ทะเบียนครู / ภาระงาน / ครูเวร / ประวัติเวอร์ชัน
 * Internal views switch via `view`; external sections are real Links.
 */
import { useState } from "react";
import {
  ArrowLeft,
  BookOpen,
  ClipboardCheck,
  DoorOpen,
  Grid3X3,
  History,
  Home,
  PanelLeftClose,
  PanelLeftOpen,
  Pin,
  Sparkles,
  UserRound,
} from "lucide-react";
import Link from "next/link";
import { cn } from "@/lib/utils";
import { AdminSchoolSelector } from "@/components/admin/AdminSchoolSelector";

/** Internal views rendered by StaffDirectoryContainer; "subjects" เป็น Link ออกไปหน้าเดิม */
export type StaffView =
  | "home"
  | "subjects"
  | "roster"
  | "grid"
  | "duty"
  | "history"
  | "rooms"
  | "activities"
  | "pending_subjects";

const NAV_GROUPS: Array<{
  label: string;
  items: Array<{ key: StaffView | "subjects"; icon: React.ReactNode; label: string; href?: string }>;
}> = [
  {
    label: "ฐานข้อมูลโรงเรียน",
    items: [
      { key: "rooms", icon: <DoorOpen className="h-4 w-4" />, label: "ทะเบียนห้องเรียน" },
      { key: "subjects", icon: <BookOpen className="h-4 w-4" />, label: "คลังวิชาเรียน" },
      { key: "activities", icon: <Sparkles className="h-4 w-4" />, label: "กิจกรรมพิเศษ & คาบล็อก" },
      { key: "pending_subjects", icon: <ClipboardCheck className="h-4 w-4" />, label: "วิชารอตรวจ" },
    ],
  },
  {
    label: "จัดสรรบุคลากร & ภาระงาน",
    items: [
      { key: "roster", icon: <UserRound className="h-4 w-4" />, label: "ทะเบียนครู & บทบาท" },
      { key: "grid", icon: <Grid3X3 className="h-4 w-4" />, label: "ตารางภาระงานสอน" },
      { key: "duty", icon: <Pin className="h-4 w-4" />, label: "ตารางครูเวร" },
      { key: "history", icon: <History className="h-4 w-4" />, label: "ประวัติเวอร์ชัน" },
    ],
  },
];

export default function StaffStudioShell({
  view,
  onViewChange,
  children,
}: {
  view: StaffView;
  onViewChange: (v: StaffView) => void;
  children: React.ReactNode;
}) {
  const [collapsed, setCollapsed] = useState(false);
  return (
    <div className="flex h-screen flex-col overflow-hidden bg-background">
      {/* top bar — replaces the main system chrome */}
      <header className="flex h-14 shrink-0 items-center gap-3 border-b bg-background px-4">
        <Link
          href="/apps"
          className="inline-flex h-9 shrink-0 items-center gap-1.5 rounded-md border border-input bg-transparent px-3 text-sm font-medium hover:bg-accent hover:text-accent-foreground"
          title="กลับไปหน้าคลังแอปพลิเคชัน"
        >
          <ArrowLeft className="h-4 w-4" />
          <span className="hidden sm:inline">คลังแอปพลิเคชัน</span>
          <span className="sm:hidden">กลับ</span>
        </Link>
        <button
          onClick={() => setCollapsed((c) => !c)}
          className="inline-flex h-9 w-9 items-center justify-center rounded-md text-muted-foreground hover:bg-accent hover:text-accent-foreground"
          title={collapsed ? "ขยายเมนู" : "พับเมนู"}
          aria-label={collapsed ? "ขยายเมนู" : "พับเมนู"}
        >
          {collapsed ? <PanelLeftOpen className="h-4 w-4" /> : <PanelLeftClose className="h-4 w-4" />}
        </button>
        <div className="min-w-0">
          <h1 className="truncate text-sm font-semibold leading-tight">
            ทะเบียนบุคลากร &amp; บทบาท
          </h1>
        </div>
        <div className="ml-auto flex items-center">
          <AdminSchoolSelector />
        </div>
      </header>

      <div className="flex min-h-0 flex-1">
        {/* side nav — prototype #side-nav */}
        <aside
          className={cn(
            "shrink-0 overflow-y-auto border-r bg-white py-3 transition-all dark:bg-card",
            collapsed ? "w-14" : "w-56",
          )}
        >
          <nav className="px-2">
            <button
              onClick={() => onViewChange("home")}
              title="หน้าแรก"
              className={cn(
                "flex w-full items-center gap-2 rounded-md px-2 py-2 text-sm",
                view === "home"
                  ? "bg-primary/10 font-medium text-primary"
                  : "text-muted-foreground hover:bg-accent hover:text-accent-foreground",
              )}
            >
              <Home className="h-4 w-4" />
              {!collapsed && <span className="truncate">หน้าแรก</span>}
            </button>
          </nav>
          {NAV_GROUPS.map((g) => (
            <div key={g.label}>
              {!collapsed && (
                <p className="px-4 pb-1 pt-3 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
                  {g.label}
                </p>
              )}
              {collapsed && <div className="mx-2 my-2 border-t" />}
              <nav className="space-y-0.5 px-2">
                {g.items.map((it) =>
                  it.href ? (
                    <Link
                      key={it.key}
                      href={it.href}
                      title={it.label}
                      className="flex items-center gap-2 rounded-md px-2 py-2 text-sm text-muted-foreground hover:bg-accent hover:text-accent-foreground"
                    >
                      {it.icon}
                      {!collapsed && <span className="truncate">{it.label}</span>}
                    </Link>
                  ) : (
                    <button
                      key={it.key}
                      onClick={() => onViewChange(it.key as StaffView)}
                      title={it.label}
                      className={cn(
                        "flex w-full items-center gap-2 rounded-md px-2 py-2 text-sm",
                        view === it.key
                          ? "bg-primary/10 font-medium text-primary"
                          : "text-muted-foreground hover:bg-accent hover:text-accent-foreground",
                      )}
                    >
                      {it.icon}
                      {!collapsed && <span className="truncate">{it.label}</span>}
                    </button>
                  ),
                )}
              </nav>
            </div>
          ))}
        </aside>

        {/* scrollable content area */}
        <main className="min-w-0 flex-1 overflow-y-auto px-4 py-4 md:px-6">
          {children}
        </main>
      </div>
    </div>
  );
}
