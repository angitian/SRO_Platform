"use client";

import { Suspense, useState } from "react";
import StaffStudioShell, { StaffView } from "@/components/staff/StaffStudioShell";
import StaffDirectoryContainer from "@/components/staff/StaffDirectoryContainer";

/**
 * /plugins/kru/staff — ทะเบียนบุคลากร & บทบาท (ADR-0020)
 * Standalone fullscreen workspace (AppShell hides the main sidebar via
 * FULLSCREEN_PREFIXES); the only chrome is a back link to คลังแอปพลิเคชัน
 * plus the local side-nav ported from prototype kru-staff.
 * School-scope admin surface: App Directory gates the entry (SCHOOL_LICENSE +
 * school_admin/academic_head/admin); the backend RBAC is the real enforcement.
 */
export default function StaffDirectoryPage() {
  const [view, setView] = useState<StaffView>("home");
  return (
    <Suspense fallback={<div className="p-6 text-center">กำลังโหลดทะเบียนบุคลากร...</div>}>
      <StaffStudioShell view={view} onViewChange={setView}>
        <StaffDirectoryContainer view={view} onViewChange={setView} />
      </StaffStudioShell>
    </Suspense>
  );
}
