"use client";

import { useState, useEffect, useCallback } from "react";
import Link from "next/link";
import { postgresApi } from "@/lib/api";
import { useAuthStore } from "@/lib/store/auth-store";
import { SchoolModeSettings } from "@/components/SchoolModeSettings";
import { SchoolHierarchyPanel } from "@/components/admin/rbac/SchoolHierarchyPanel";
import { FeaturePermissionPanel } from "@/components/admin/rbac/FeaturePermissionPanel";
import { ShieldCheck, Building2, ListChecks, Settings2, KeyRound } from "lucide-react";

type Tab = "hierarchy" | "school-mode" | "feature-permissions";

const TABS: { id: Tab; label: string; sublabel: string; icon: typeof Building2 }[] = [
  { id: "hierarchy", label: "โครงสร้างโรงเรียน", sublabel: "School Hierarchy", icon: Building2 },
  { id: "school-mode", label: "ตั้งค่าโหมดโรงเรียน", sublabel: "School Mode", icon: Settings2 },
  { id: "feature-permissions", label: "สิทธิ์ฟีเจอร์รายระดับ", sublabel: "Feature Permissions", icon: KeyRound },
];

interface SchoolItem {
  id: string;
  name: string;
  code: string;
  school_mode_enabled: boolean;
  teacher_count: number;
  linked_user_count: number;
  admin_count: number;
}

export default function RBACManagementPage() {
  const userRole = useAuthStore((state) => state.user?.role);
  const isSchoolAdmin = userRole === "school_admin";
  const [activeTab, setActiveTab] = useState<Tab>("hierarchy");

  // Schools are fetched at the page level so the header stat chips have data
  // without a duplicate fetch inside SchoolHierarchyPanel. The panel receives
  // the list and a refresh callback (used after move-school mutations).
  const [schools, setSchools] = useState<SchoolItem[]>([]);
  const [schoolsLoading, setSchoolsLoading] = useState(true);

  const fetchSchools = useCallback(async () => {
    setSchoolsLoading(true);
    try {
      const res = await postgresApi.get("/admin/schools");
      setSchools(res.data);
    } catch (err) {
      console.error("Failed to load schools:", err);
    } finally {
      setSchoolsLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchSchools();
  }, [fetchSchools]);

  const totalTeachers = schools.reduce((sum, s) => sum + s.teacher_count, 0);
  const unlinkedCount = schools.reduce(
    (sum, s) => sum + Math.max(0, s.teacher_count - s.linked_user_count),
    0
  );

  return (
    <div className="w-full px-6 py-6 space-y-4">
      {/* Compact header: icon tile + title (left) · stat chips (right) */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-lg bg-indigo-50 text-indigo-600 dark:bg-indigo-950/50 dark:text-indigo-400">
            <ShieldCheck className="w-6 h-6" aria-hidden />
          </div>
          <div>
            <h1 className="text-xl font-bold text-slate-900 dark:text-white">
              โครงสร้างและสิทธิ์ <span className="text-sm font-normal text-slate-500">(Structure & Access)</span>
            </h1>
          </div>
        </div>

        {/* Inline stat chips (matching /admin/users density) */}
        <div className="flex flex-wrap items-center gap-2">
          {isSchoolAdmin ? (
            <span className="px-3 py-1 rounded-full text-xs font-medium bg-sky-100 text-sky-800 dark:bg-sky-950 dark:text-sky-300 border border-sky-200 dark:border-sky-800">
              เฉพาะโรงเรียนของคุณ
            </span>
          ) : (
            <>
              <span className="px-3 py-1 rounded-full text-xs font-medium bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300">
                โรงเรียน <strong className="ml-1 text-slate-900 dark:text-white tabular-nums">{schools.length}</strong>
              </span>
              <span className="px-3 py-1 rounded-full text-xs font-medium bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300">
                ครูทั้งหมด <strong className="ml-1 text-slate-900 dark:text-white tabular-nums">{totalTeachers}</strong>
              </span>
              <span className="px-3 py-1 rounded-full text-xs font-medium bg-amber-50 text-amber-700 dark:bg-amber-950/50 dark:text-amber-300 border border-amber-200 dark:border-amber-800">
                ยังไม่ผูก user <strong className="ml-1 tabular-nums">{unlinkedCount}</strong>
              </span>
            </>
          )}

          {/* Deep-link: ภาระงานครู/ห้องประจำชั้นจัดการที่ทะเบียนบุคลากร (มีประวัติรายเทอม) */}
          <Link
            href="/plugins/kru/staff"
            className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium bg-indigo-50 text-indigo-700 dark:bg-indigo-950/50 dark:text-indigo-300 border border-indigo-200 dark:border-indigo-800 hover:bg-indigo-100 dark:hover:bg-indigo-900/50 transition-colors"
          >
            <ListChecks className="w-3.5 h-3.5" aria-hidden />
            ทะเบียนบุคลากร &amp; ภาระงาน
          </Link>
        </div>
      </div>

      {/* Tab navigation — การเพิ่มโรงเรียน/จัดการ admin อยู่ในแท็บโครงสร้างโรงเรียน (popup) */}
      <div className="flex gap-1 border-b border-border" role="tablist">
        {TABS.map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              type="button"
              role="tab"
              aria-selected={isActive}
              onClick={() => setActiveTab(tab.id)}
              className={`inline-flex items-center gap-2 px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
                isActive
                  ? "border-indigo-600 text-indigo-600"
                  : "border-transparent text-muted-foreground hover:text-foreground"
              }`}
            >
              <Icon className="w-4 h-4" aria-hidden />
              {tab.label}
              <span className="text-xs text-muted-foreground hidden sm:inline">
                ({tab.sublabel})
              </span>
            </button>
          );
        })}
      </div>

      {/* Tab content */}
      <div role="tabpanel">
        {activeTab === "hierarchy" && (
          <SchoolHierarchyPanel
            schools={schools}
            schoolsLoading={schoolsLoading}
            refreshSchools={fetchSchools}
          />
        )}
        {activeTab === "school-mode" && (
          <div className="bg-card rounded-xl p-6 shadow-sm border border-border">
            <div className="flex items-center gap-2 mb-4">
              <Settings2 className="w-5 h-5 text-indigo-600" aria-hidden />
              <h2 className="text-lg font-semibold">ตั้งค่าโหมดโรงเรียน (School Mode)</h2>
            </div>
            <SchoolModeSettings />
          </div>
        )}
        {activeTab === "feature-permissions" && (
          <div className="bg-card rounded-xl p-6 shadow-sm border border-border">
            <div className="flex items-center gap-2 mb-4">
              <KeyRound className="w-5 h-5 text-indigo-600" aria-hidden />
              <h2 className="text-lg font-semibold">สิทธิ์การเข้าถึงฟีเจอร์รายระดับ</h2>
            </div>
            <FeaturePermissionPanel />
          </div>
        )}
      </div>
    </div>
  );
}
