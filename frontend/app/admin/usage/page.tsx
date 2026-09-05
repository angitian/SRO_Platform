"use client";

import { useState, useEffect, useCallback, useRef, useMemo } from "react";
import {
  Database,
  Loader2,
  AlertCircle,
  RefreshCw,
} from "lucide-react";
import { postgresApi } from "@/lib/api";
import { useAuthStore } from "@/lib/store/auth-store";
import { showApiErrorToast, toast } from "@/lib/store/toast-store";
import { Button } from "@/components/ui/button";
import { StatCards } from "@/components/admin/usage/StatCards";
import { LlmCostsTab } from "@/components/admin/usage/LlmCostsTab";
import { SchoolsTab } from "@/components/admin/usage/SchoolsTab";
import { TeachersTab } from "@/components/admin/usage/TeachersTab";
import { UserUsageDrawer } from "@/components/admin/usage/UserUsageDrawer";
import { FileActivityTab } from "@/components/admin/usage/FileActivityTab";
import { SecurityTab } from "@/components/admin/usage/SecurityTab";
import type {
  LLMUsageSummary,
  ConsentLog,
  KeyMigrationLog,
  PerUserResponse,
  PerSchoolUsage,
  PerSchoolResponse,
  AuthAuditResponse,
  FileActivityResponse,
  UsageTabKey,
} from "@/components/admin/usage/types";
import type {
  UsageTimeSeriesResponse,
  FileActivitySummaryResponse,
  AuthAuditSummaryResponse,
} from "@/components/admin/overview/types";

const TAB_STORAGE_KEY = "admin-usage-tab";
// All known tabs. The "schools" tab is admin-only — school_admin sees a
// filtered list (see visibleTabs below) because they manage a single school
// and a "school overview" of one row is meaningless; what they need is the
// teacher list (Tab "teachers"), which the backend already scopes to their
// own school via /admin/usage/per-user.
const ALL_TABS: { key: UsageTabKey; label: string; adminOnly?: boolean }[] = [
  { key: "llm", label: "LLM & Costs" },
  { key: "schools", label: "โรงเรียน", adminOnly: true },
  { key: "teachers", label: "ครู" },
  { key: "files", label: "File Activity" },
  { key: "security", label: "Security & Compliance" },
];

// Legacy "users" tab was split into "schools" + "teachers" in this version.
// Map any persisted "users" value to the closest new tab so a returning user
// doesn't land on a non-existent tab. admin → "schools" (overview first),
// school_admin → "teachers" (their only meaningful view).
function migrateSavedTab(saved: string | null, role: string | undefined): UsageTabKey {
  if (!saved) return "llm";
  if (saved === "users") {
    return role === "school_admin" ? "teachers" : "schools";
  }
  // Reject tabs the user's role can't see (e.g. school_admin with saved "schools").
  if (saved === "schools" && role === "school_admin") {
    return "teachers";
  }
  return ALL_TABS.some((t) => t.key === saved) ? (saved as UsageTabKey) : "llm";
}

// ── Component ────────────────────────────────────────────────────────────────
export default function UsageAuditPage() {
  const userRole = useAuthStore((state) => state.user?.role);
  const canAdmin = userRole === "admin" || userRole === "school_admin";

  const [llmSummary, setLlmSummary] = useState<LLMUsageSummary | null>(null);
  const [consentLogs, setConsentLogs] = useState<ConsentLog[]>([]);
  const [keyMigrationLogs, setKeyMigrationLogs] = useState<KeyMigrationLog[]>([]);
  const [perUser, setPerUser] = useState<PerUserResponse | null>(null);
  const [perSchool, setPerSchool] = useState<PerSchoolUsage[]>([]);
  // Full per-school response (items + unassigned block) for the Tab 2
  // school overview table's "ยังไม่ระบุโรงเรียน/อิสระ" row.
  const [perSchoolResponse, setPerSchoolResponse] = useState<PerSchoolResponse | null>(null);
  // Tab 2 drill-down state: when drillSchoolId is set, the tab shows the
  // teacher list for that school (fetched via per-user?school_id=...).
  const [drillSchoolId, setDrillSchoolId] = useState<string | null>(null);
  const [drillSchoolName, setDrillSchoolName] = useState<string | null>(null);
  const [schoolUsers, setSchoolUsers] = useState<PerUserResponse | null>(null);
  const [schoolUsersLoading, setSchoolUsersLoading] = useState(false);
  // User Usage Inspector Drawer state: when selectedUserId is non-null
  // the drawer opens and fetches the breakdown endpoint.
  const [selectedUserId, setSelectedUserId] = useState<string | null>(null);
  const [authAudit, setAuthAudit] = useState<AuthAuditResponse | null>(null);
  const [auditEventFilter, setAuditEventFilter] = useState<string>("");
  const [auditPage, setAuditPage] = useState(1);
  const [fileActivity, setFileActivity] = useState<FileActivityResponse | null>(null);
  const [fileActionFilter, setFileActionFilter] = useState<string>("");
  const [filePage, setFilePage] = useState(1);
  const [userPage, setUserPage] = useState(1);
  // New chart data sources (Phase 3 — visual analytics above the raw tables).
  const [timeSeries, setTimeSeries] = useState<UsageTimeSeriesResponse | null>(null);
  const [fileSummary, setFileSummary] = useState<FileActivitySummaryResponse | null>(null);
  const [authSummary, setAuthSummary] = useState<AuthAuditSummaryResponse | null>(null);
  // Note: the old combined "Users & Schools" tab had a `selectedSchool` chart
  // drill-down filter that overlapped with `drillSchoolId`. It was removed when
  // the tab was split — SchoolsTab now drives drill-down via drillSchoolId only.
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [days, setDays] = useState(30);
  const [activeTab, setActiveTab] = useState<UsageTabKey>(() => {
    if (typeof window === "undefined") return "llm";
    const saved = window.localStorage.getItem(TAB_STORAGE_KEY);
    // role isn't available in the initializer; we re-validate in an effect
    // below once we know the role. Default to admin migration path.
    return migrateSavedTab(saved, undefined);
  });
  // Guards the one-shot auto-retry so a transient blip (e.g. backend restart
  // mid-load) self-heals without spamming retries on a persistent outage.
  const retriedRef = useRef(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [llmRes, consentRes, keyMigRes, perUserRes, perSchoolRes, auditRes, fileRes, tsRes, fileSumRes, authSumRes] = await Promise.allSettled([
        postgresApi.get("/kru/llm-usage-summary", { params: { days } }),
        postgresApi.get("/teacher-consents", { params: { limit: 50 } }),
        postgresApi.get("/encryption/key-migration-logs", { params: { limit: 50 } }),
        postgresApi.get("/admin/usage/per-user", { params: { days, page: userPage, size: 50 } }),
        postgresApi.get("/admin/usage/per-school", { params: { days } }),
        postgresApi.get("/admin/auth-audit-logs", {
          params: { page: auditPage, size: 50, ...(auditEventFilter ? { event: auditEventFilter } : {}) },
        }),
        postgresApi.get("/admin/file-activity-logs", {
          params: { page: filePage, size: 50, ...(fileActionFilter ? { action: fileActionFilter } : {}) },
        }),
        // New chart-data endpoints (Phase 3).
        postgresApi.get("/admin/usage/time-series", { params: { days } }),
        postgresApi.get("/admin/usage/file-activity-summary", { params: { days } }),
        postgresApi.get("/admin/usage/auth-audit-summary", { params: { days } }),
      ]);

      if (llmRes.status === "fulfilled") {
        setLlmSummary((llmRes.value as any)?.data || null);
      }
      if (consentRes.status === "fulfilled") {
        const items = (consentRes.value as any)?.data?.items || (consentRes.value as any)?.data || [];
        setConsentLogs(items);
      }
      if (keyMigRes.status === "fulfilled") {
        const items = (keyMigRes.value as any)?.data?.items || [];
        setKeyMigrationLogs(items);
      }
      if (perUserRes.status === "fulfilled") {
        setPerUser((perUserRes.value as any)?.data || null);
      }
      if (perSchoolRes.status === "fulfilled") {
        const psData = (perSchoolRes.value as any)?.data;
        setPerSchool(psData?.items || []);
        setPerSchoolResponse(psData ?? null);
      }
      if (auditRes.status === "fulfilled") {
        setAuthAudit((auditRes.value as any)?.data || null);
      }
      if (fileRes.status === "fulfilled") {
        setFileActivity((fileRes.value as any)?.data || null);
      }
      if (tsRes.status === "fulfilled") {
        setTimeSeries((tsRes.value as any)?.data || null);
      }
      if (fileSumRes.status === "fulfilled") {
        setFileSummary((fileSumRes.value as any)?.data || null);
      }
      if (authSumRes.status === "fulfilled") {
        setAuthSummary((authSumRes.value as any)?.data || null);
      }

      // Surface rejected promises — allSettled doesn't throw.
      // Distinguish total outage (scary "server unreachable" toast) from a
      // partial failure (gentle warning naming the failed sections + one-shot
      // auto-retry) so a transient blip like a backend restart mid-load
      // doesn't look like a total outage and the user knows what's missing.
      const results = [
        { label: "LLM Summary", res: llmRes },
        { label: "Consent", res: consentRes },
        { label: "Key Migration", res: keyMigRes },
        { label: "Per-User", res: perUserRes },
        { label: "Per-School", res: perSchoolRes },
        { label: "Security Log", res: auditRes },
        { label: "File Activity", res: fileRes },
        { label: "Time-Series", res: tsRes },
        { label: "File Summary", res: fileSumRes },
        { label: "Auth Summary", res: authSumRes },
      ];
      const failedLabels = results
        .filter((r) => r.res.status === "rejected")
        .map((r) => r.label);
      if (failedLabels.length === results.length) {
        // Total outage — every request failed. Show the full error path.
        const err = (results[0]?.res as { status: "rejected"; reason: any } | undefined)?.reason;
        setError(err?.message || "โหลดข้อมูลไม่สำเร็จ");
        showApiErrorToast(err);
      } else if (failedLabels.length > 0) {
        // Partial failure — some sections loaded, some didn't. Avoid the
        // misleading "check your internet" toast; warn gently (naming the
        // failed sections) and auto-retry once so the page self-heals from
        // a restart/deploy blip.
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
  }, [days, userPage, auditPage, auditEventFilter, filePage, fileActionFilter]);

  useEffect(() => {
    // Reset the one-shot auto-retry budget whenever the data slice changes
    // (new day window, filter, page, etc.) so each user-driven load gets a
    // fresh retry. The auto-retry's direct loadData() call bypasses this,
    // keeping the ref armed during the retry itself.
    retriedRef.current = false;
    if (canAdmin) loadData();
    else { setLoading(false); setError("ไม่มีสิทธิ์เข้าถึงหน้านี้"); }
  }, [canAdmin, loadData]);

  // Re-validate the persisted active tab once we know the user's role.
  // The initializer can't see the role (zustand selector runs after render
  // starts), so a school_admin with a stale "users"/"schools" in localStorage
  // would otherwise land on a hidden tab. Re-migrate using the real role and
  // also persist the corrected value.
  useEffect(() => {
    if (!userRole) return;
    const saved = typeof window !== "undefined" ? window.localStorage.getItem(TAB_STORAGE_KEY) : null;
    const corrected = migrateSavedTab(saved, userRole);
    setActiveTab((cur) => (cur === corrected ? cur : corrected));
  }, [userRole]);

  // Tabs visible to the current role. school_admin doesn't see "schools".
  const visibleTabs = useMemo(
    () => ALL_TABS.filter((t) => !t.adminOnly || userRole === "admin"),
    [userRole],
  );

  // ── Tab 2 drill-down: fetch teachers for the selected school ────────────
  // Triggered when the user clicks a school row in the overview table.
  // Uses the per-user endpoint with school_id=... (or "unassigned") and a
  // large page size so the whole school is fetched in one request.
  const fetchSchoolUsers = useCallback(async (schoolId: string) => {
    setSchoolUsersLoading(true);
    try {
      const res = await postgresApi.get("/admin/usage/per-user", {
        params: { days, page: 1, size: 100, school_id: schoolId },
      });
      setSchoolUsers((res as any)?.data ?? null);
    } catch (err: any) {
      showApiErrorToast(err);
      setSchoolUsers(null);
    } finally {
      setSchoolUsersLoading(false);
    }
  }, [days]);

  useEffect(() => {
    if (drillSchoolId) {
      fetchSchoolUsers(drillSchoolId);
    } else {
      setSchoolUsers(null);
    }
  }, [drillSchoolId, fetchSchoolUsers]);

  // Reset drill-down + drawer when the days window changes so stale
  // school-scoped data doesn't persist across time-range switches.
  useEffect(() => {
    setDrillSchoolId(null);
    setDrillSchoolName(null);
    setSelectedUserId(null);
  }, [days]);

  // Persist active tab across reloads.
  useEffect(() => {
    if (typeof window !== "undefined") {
      window.localStorage.setItem(TAB_STORAGE_KEY, activeTab);
    }
  }, [activeTab]);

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
            <div className="flex items-center gap-2 mb-1">
              <Database className="w-6 h-6 text-sky-600" aria-hidden />
              <h1 className="text-2xl font-bold text-foreground">การใช้งานและ Log <span className="text-base font-medium text-muted-foreground">(Usage &amp; Audit)</span></h1>
            </div>
            <p className="text-sm text-muted-foreground">
              ติดตามการใช้งาน LLM, ประวัติ PDPA consent, การเปลี่ยนแปลงกุญแจเข้ารหัส และผู้ใช้ที่ active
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
            <Button variant="outline" size="sm" onClick={() => { retriedRef.current = false; loadData(); }} disabled={loading}>
              <RefreshCw className={`w-4 h-4 mr-1 ${loading ? "animate-spin" : ""}`} />
              รีเฟรช
            </Button>
          </div>
        </div>

        {loading && (
          <div className="flex items-center justify-center py-12">
            <Loader2 className="w-6 h-6 animate-spin text-sky-600" />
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
            {/* Summary cards + tab bar — normal DOM flow (no sticky/floating).
                Why: a previous sticky+backdrop-blur wrapper caused scrolling
                tables to ghost through the translucent bar and visually
                overlap the stat cards. Keep cards/tabs as plain siblings
                above the tab content so nothing can float over the tables. */}
            <div className="mb-6">
              <StatCards llmSummary={llmSummary} consentCount={consentLogs.length} />
              <div
                className="flex gap-1 bg-muted/30 rounded-lg p-1 overflow-x-auto"
                role="tablist"
                aria-label="ส่วนการใช้งาน"
              >
                {visibleTabs.map((tab) => (
                  <button
                    key={tab.key}
                    type="button"
                    role="tab"
                    aria-selected={activeTab === tab.key}
                    onClick={() => setActiveTab(tab.key)}
                    className={`px-4 py-2 text-sm font-medium rounded-md transition-all whitespace-nowrap ${
                      activeTab === tab.key
                        ? "bg-card text-foreground shadow-sm"
                        : "text-muted-foreground hover:text-foreground"
                    }`}
                  >
                    {tab.label}
                  </button>
                ))}
              </div>
            </div>

            <div>
              {activeTab === "llm" && (
                <LlmCostsTab
                  llmSummary={llmSummary}
                  timeSeries={timeSeries?.series ?? []}
                />
              )}
              {activeTab === "schools" && userRole === "admin" && (
                <SchoolsTab
                  perSchool={perSchool}
                  perSchoolResponse={perSchoolResponse}
                  drillSchoolId={drillSchoolId}
                  drillSchoolName={drillSchoolName}
                  schoolUsers={schoolUsers}
                  schoolUsersLoading={schoolUsersLoading}
                  onOpenUser={setSelectedUserId}
                  onDrillSchool={(sid, sname) => {
                    setDrillSchoolId(sid);
                    setDrillSchoolName(sname);
                  }}
                  onClearDrill={() => {
                    setDrillSchoolId(null);
                    setDrillSchoolName(null);
                  }}
                />
              )}
              {activeTab === "teachers" && (
                <TeachersTab
                  perUser={perUser}
                  setUserPage={setUserPage}
                  onOpenUser={setSelectedUserId}
                />
              )}
              {activeTab === "files" && (
                <FileActivityTab
                  fileActivity={fileActivity}
                  fileActionFilter={fileActionFilter}
                  setFileActionFilter={setFileActionFilter}
                  setFilePage={setFilePage}
                  filePage={filePage}
                  fileSummary={fileSummary}
                />
              )}
              {activeTab === "security" && (
                <SecurityTab
                  authAudit={authAudit}
                  auditEventFilter={auditEventFilter}
                  setAuditEventFilter={setAuditEventFilter}
                  auditPage={auditPage}
                  setAuditPage={setAuditPage}
                  consentLogs={consentLogs}
                  keyMigrationLogs={keyMigrationLogs}
                  authSummary={authSummary}
                />
              )}
            </div>
          </>
        )}
      </div>

      {/* User Usage Inspector Drawer — rendered at the page level so it
          overlays regardless of which tab is active (driven by
          selectedUserId). Closes via ✕ / Esc / backdrop. */}
      <UserUsageDrawer
        userId={selectedUserId}
        days={days}
        onClose={() => setSelectedUserId(null)}
      />
    </div>
  );
}
