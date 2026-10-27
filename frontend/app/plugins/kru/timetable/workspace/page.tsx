import { Suspense } from "react";
import { TimetableWorkspace } from "@/components/timetable/TimetableWorkspace";

/**
 * /plugins/kru/timetable/workspace — Timetable Studio
 * Full-screen timetable workspace (AppShell hides the global sidebar for this
 * route — see FULLSCREEN_PREFIXES in components/layout/AppShell.tsx).
 */
export default function TimetableWorkspacePage() {
  return (
    <Suspense fallback={<div className="flex h-screen items-center justify-center text-sm text-muted-foreground">กำลังโหลดตารางสอน...</div>}>
      <TimetableWorkspace />
    </Suspense>
  );
}
