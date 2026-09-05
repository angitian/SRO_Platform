"use client";

import { useState, useEffect, useCallback, useRef } from "react";
import Link from "next/link";
import {
  LayoutDashboard,
  Loader2,
  AlertCircle,
  RefreshCw,
  ChevronRight,
} from "lucide-react";
import { postgresApi } from "@/lib/api";
import { useAuthStore } from "@/lib/store/auth-store";
import { showApiErrorToast, toast } from "@/lib/store/toast-store";
import { Button } from "@/components/ui/button";
import { KpiCards } from "@/components/admin/overview/KpiCards";
import { AttentionAlerts } from "@/components/admin/overview/AttentionAlerts";
import { UsageTrendChart } from "@/components/admin/overview/UsageTrendChart";
import { CostShareCharts } from "@/components/admin/overview/CostShareCharts";
import { SchoolUsageBarChart } from "@/components/admin/overview/SchoolUsageBarChart";
import type {
  AdminOverviewResponse,
  UsageTimeSeriesResponse,
} from "@/components/admin/overview/types";
import type {
  LLMUsageSummary,
  PerSchoolUsage,
} from "@/components/admin/usage/types";

// Quick-link cards to the 6 existing admin sub-pages.
// Role-gated to match the sidebar (school_admin does not see admin-only pages).
type AdminRole = "admin" | "school_admin";
interface QuickLink {
  href: string;
  label: string;
  sublabel: string;
  desc: string;
  roles: AdminRole[];
}
const QUICK_LINKS: QuickLink[] = [
  { href: "/admin/users", label: "จัดการผู้ใช้", sublabel: "User Management", desc: "เพิ่ม/แก้ไข/ลบ ผู้ใช้และบทบาท", roles: ["admin"] },
  { href: "/admin/usage", label: "การใช้งานและ Log", sublabel: "Usage & Audit", desc: "LLM, ไฟล์, security audit", roles: ["admin", "school_admin"] },
  { href: "/admin/health", label: "สุขภาพระบบ", sublabel: "System Health", desc: "สถานะระบบและคิว", roles: ["admin", "school_admin"] },
  { href: "/admin/key-management", label: "จัดการกุญแจ", sublabel: "Key Management", desc: "กุญแจเข้ารหัส PDPA", roles: ["admin", "school_admin"] },
  { href: "/admin/curriculum-import", label: "นำเข้าหลักสูตร", sublabel: "Curriculum Import", desc: "OBEC/MOE standards", roles: ["admin"] },
  { href: "/admin/rbac-management", label: "จัดการสิทธิ์", sublabel: "RBAC Management", desc: "สิทธิ์ระดับห้องเรียน", roles: ["admin", "school_admin"] },
];

export default function AdminOverviewPage() {
  const userRole = useAuthStore((state) => state.user?.role);
  const canAdmin = userRole === "admin" || userRole === "school_admin";

  const [overview, setOverview] = useState<AdminOverviewResponse | null>(null);
  const [timeSeries, setTimeSeries] = useState<UsageTimeSeriesResponse | null>(null);
  const [llmSummary, setLlmSummary] = useState<LLMUsageSummary | null>(null);
  const [perSchool, setPerSchool] = useState<PerSchoolUsage[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [days, setDays] = useState(30);
  // One-shot auto-retry guard (mirrors usage/page.tsx pattern).
  const retriedRef = useRef(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [ovRes, tsRes, llmRes, schoolRes] = await Promise.allSettled([
        postgresApi.get("/admin/overview", { params: { days } }),
        postgresApi.get("/admin/usage/time-series", { params: { days } }),
        postgresApi.get("/kru/llm-usage-summary", { params: { days } }),
        postgresApi.get("/admin/usage/per-school", { params: { days } }),
      ]);

      if (ovRes.status === "fulfilled") setOverview((ovRes.value as any)?.data || null);
      if (tsRes.status === "fulfilled") setTimeSeries((tsRes.value as any)?.data || null);
      if (llmRes.status === "fulfilled") setLlmSummary((llmRes.value as any)?.data || null);
      if (schoolRes.status === "fulfilled")
        setPerSchool((schoolRes.value as any)?.data?.items || []);

      // Surface rejected promises — distinguish total outage from partial.
      const results = [
        { label: "Overview", res: ovRes },
        { label: "Time-Series", res: tsRes },
        { label: "LLM Summary", res: llmRes },
        { label: "Per-School", res: schoolRes },
      ];
      const failedLabels = results
        .filter((r) => r.res.status === "rejected")
        .map((r) => r.label);
      if (failedLabels.length === results.length) {
        const err = (results[0]?.res as { status: "rejected"; reason: any })?.reason;
        setError(err?.message || "โหลดข้อมูลไม่สำเร็จ");
        showApiErrorToast(err);
      } else if (failedLabels.length > 0) {
        toast.warning(
          "โหลดข้อมูลบางส่วนไม่สำเร็จ",
          `ส่วนที่ยังโหลดไม่ได้: ${failedLabels.join(", ")} — ระบบจะลองใหม่อัตโนมัติ`,
        );
        if (!retriedRef.current) {
          retriedRef.current = true;
          setTimeout(() => loadData(), 2500);
        }
      }
    } catch (err: any) {
      setError(err?.message || "โหลดข้อมูลไม่สำเร็จ");
      showApiErrorToast(err);
    } finally {
      setLoading(false);
    }
  }, [days]);

  useEffect(() => {
    retriedRef.current = false;
    if (canAdmin) loadData();
    else {
      setLoading(false);
      setError("ไม่มีสิทธิ์เข้าถึงหน้านี้");
    }
  }, [canAdmin, loadData]);

  if (!canAdmin) {
    return (
      <div className="min-h-full flex items-center justify-center bg-background">
        <div className="text-center">
          <AlertCircle className="w-12 h-12 text-amber-500 mx-auto mb-3" />
          <h1 className="text-xl font-bold text-foreground mb-1">ไม่มีสิทธิ์เข้าถึง</h1>
          <p className="text-sm text-muted-foreground">หน้านี้สำหรับผู้ดูแลระบบเท่านั้น</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-full bg-background text-foreground">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
        {/* Header */}
        <div className="mb-6 flex items-center justify-between flex-wrap gap-3">
          <div>
            <div className="flex items-center gap-2 mb-1 flex-wrap">
              <LayoutDashboard className="w-6 h-6 text-indigo-600" aria-hidden />
              <h1 className="text-2xl font-bold text-foreground">ภาพรวมระบบ</h1>
              <span className="text-base font-medium text-muted-foreground">(System Overview)</span>
              {/* Scope badge — makes data scope explicit per role */}
              {userRole === "school_admin" ? (
                <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-sky-100 text-sky-800 dark:bg-sky-950 dark:text-sky-300 border border-sky-200 dark:border-sky-800">
                  👁️ มุมมอง: เฉพาะโรงเรียนของคุณ
                </span>
              ) : (
                <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800">
                  🌐 มุมมอง: ทั้งระบบ
                </span>
              )}
            </div>
            <p className="text-sm text-muted-foreground">
              สรุปการใช้งานและสิ่งที่ต้องติดตามในช่วง {days} วันที่ผ่านมา
              {userRole === "school_admin" && (
                <span className="block text-xs mt-0.5 text-sky-700 dark:text-sky-400">
                  ตัวเลขนี้เป็นข้อมูลเฉพาะโรงเรียนของคุณเท่านั้น
                </span>
              )}
            </p>
          </div>
          <div className="flex items-center gap-2">
            <select
              value={days}
              onChange={(e) => setDays(parseInt(e.target.value, 10))}
              className="h-9 px-3 rounded-md border border-input bg-background text-sm"
              aria-label="ช่วงเวลา"
            >
              <option value={7}>7 วัน</option>
              <option value={30}>30 วัน</option>
              <option value={90}>90 วัน</option>
            </select>
            <Button
              variant="outline"
              size="sm"
              onClick={() => {
                retriedRef.current = false;
                loadData();
              }}
              disabled={loading}
            >
              <RefreshCw className={`w-4 h-4 mr-1 ${loading ? "animate-spin" : ""}`} />
              รีเฟรช
            </Button>
          </div>
        </div>

        {loading && (
          <div className="flex items-center justify-center py-12">
            <Loader2 className="w-6 h-6 animate-spin text-indigo-600" />
            <span className="ml-2 text-sm text-muted-foreground">กำลังโหลด...</span>
          </div>
        )}

        {error && (
          <div className="mb-6 flex items-center gap-2 py-3 px-4 bg-destructive/10 border border-destructive/30 rounded-xl text-destructive text-sm">
            <AlertCircle className="w-4 h-4 shrink-0" /> {error}
          </div>
        )}

        {!loading && (
          <>
            {/* L0 — KPI cards */}
            <KpiCards kpi={overview?.kpi ?? null} />

            {/* L1 — Charts (2×2 grid) */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 mb-6">
              <UsageTrendChart series={timeSeries?.series ?? []} loading={false} />
              <SchoolUsageBarChart perSchool={perSchool} loading={false} />
            </div>
            <div className="mb-6">
              <CostShareCharts llmSummary={llmSummary} loading={false} />
            </div>

            {/* Attention list */}
            <AttentionAlerts attention={overview?.attention ?? null} />

            {/* Quick links to the admin sub-pages (role-filtered to match sidebar) */}
            <section>
              <h2 className="text-lg font-bold text-foreground mb-3">ลัดไปหน้าจัดการ</h2>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
                {QUICK_LINKS.filter((q) => userRole && q.roles.includes(userRole as AdminRole)).map((q) => (
                  <Link
                    key={q.href}
                    href={q.href}
                    className="flex items-center gap-3 bg-card border border-border rounded-xl p-4 hover:bg-muted/30 transition-colors"
                  >
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium text-foreground">{q.label} <span className="text-muted-foreground font-normal">({q.sublabel})</span></p>
                      <p className="text-xs text-muted-foreground mt-0.5">{q.desc}</p>
                    </div>
                    <ChevronRight className="w-4 h-4 text-muted-foreground shrink-0" aria-hidden />
                  </Link>
                ))}
              </div>
            </section>
          </>
        )}
      </div>
    </div>
  );
}
