"use client";

import * as React from "react";
import * as DialogPrimitive from "@radix-ui/react-dialog";
import { X, Loader2, AlertCircle, Mail, Clock, Building2 } from "lucide-react";
import { postgresApi } from "@/lib/api";
import { showApiErrorToast } from "@/lib/store/toast-store";
import { PieChart } from "@/components/charts/pie-chart";
import type {
  UserUsageBreakdown,
  CategoryBreakdownEntry,
} from "./types";

interface UserUsageDrawerProps {
  /** User to inspect. When non-null the drawer opens and fetches. */
  userId: string | null;
  /** Days window (matches the page-level selector). */
  days: number;
  /** Called when the user dismisses the drawer (✕ / Esc / backdrop). */
  onClose: () => void;
}

// Reuse the CostDonuts palette so the drawer's donut matches the LLM tab.
const CATEGORY_COLORS: Record<CategoryBreakdownEntry["key"], string> = {
  exams: "#6366f1",
  scores: "#10b981",
  lesson_plans: "#f59e0b",
  analysis: "#ec4899",
};

/**
 * Right-side slide-over drawer showing a single user's usage breakdown:
 * KPI cards (cost / tokens / files), a cost-distribution donut by
 * functional category, a per-category table, and a bounded recent
 * activity feed.
 *
 * Built on Radix Dialog (already in the project) for accessible
 * semantics (role=dialog, aria-modal, focus trap, Esc to close, body
 * scroll lock). The Content is anchored to the right edge with a
 * translate-x transition for the slide-over effect.
 */
export function UserUsageDrawer({ userId, days, onClose }: UserUsageDrawerProps) {
  const open = userId !== null;
  const [data, setData] = React.useState<UserUsageBreakdown | null>(null);
  const [loading, setLoading] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);

  // Fetch breakdown whenever the target user or days window changes.
  // Refetch on open is intentional so the drawer always shows fresh data.
  React.useEffect(() => {
    if (!userId) {
      setData(null);
      setError(null);
      return;
    }
    let cancelled = false;
    (async () => {
      setLoading(true);
      setError(null);
      try {
        const res = await postgresApi.get(
          `/admin/usage/users/${userId}/breakdown`,
          { params: { days } },
        );
        if (cancelled) return;
        setData((res as any)?.data ?? null);
      } catch (err: any) {
        if (cancelled) return;
        setError(err?.message || "โหลดข้อมูลผู้ใช้ไม่สำเร็จ");
        showApiErrorToast(err);
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [userId, days]);

  // Reset state when the drawer closes so a reopen starts clean.
  React.useEffect(() => {
    if (!open) {
      setData(null);
      setError(null);
    }
  }, [open]);

  const donutData = React.useMemo(() => {
    if (!data) return [];
    return data.category_breakdown
      .filter((c) => c.cost_thb > 0)
      .map((c) => ({
        name: c.category_name,
        value: c.cost_thb,
        color: CATEGORY_COLORS[c.key] ?? "#6366f1",
      }));
  }, [data]);

  return (
    <DialogPrimitive.Root open={open} onOpenChange={(o) => { if (!o) onClose(); }}>
      <DialogPrimitive.Portal>
        <DialogPrimitive.Overlay
          className="fixed inset-0 z-50 bg-black/60 data-[state=open]:animate-in data-[state=closed]:animate-out data-[state=closed]:fade-out-0 data-[state=open]:fade-in-0"
        />
        <DialogPrimitive.Content
          aria-describedby={undefined}
          className="fixed right-0 top-0 z-50 flex h-full w-full max-w-md flex-col border-l border-border bg-background shadow-xl transition-transform duration-300 data-[state=open]:animate-in data-[state=closed]:animate-out data-[state=closed]:slide-out-to-right data-[state=open]:slide-in-from-right sm:max-w-lg"
        >
          {/* Header */}
          <div className="flex items-start justify-between border-b border-border p-5">
            <div className="min-w-0 flex-1 pr-3">
              <DialogPrimitive.Title className="text-lg font-bold text-foreground truncate">
                {data?.user_info.full_name || (loading ? "กำลังโหลด..." : "—")}
              </DialogPrimitive.Title>
              <div className="mt-1 space-y-1 text-xs text-muted-foreground">
                {data?.user_info.school_name && (
                  <div className="flex items-center gap-1.5">
                    <Building2 className="h-3.5 w-3.5 shrink-0" aria-hidden />
                    <span className="truncate">{data.user_info.school_name}</span>
                  </div>
                )}
                {data?.user_info.email && (
                  <div className="flex items-center gap-1.5">
                    <Mail className="h-3.5 w-3.5 shrink-0" aria-hidden />
                    <span className="truncate">{data.user_info.email}</span>
                  </div>
                )}
                {data?.user_info.last_login && (
                  <div className="flex items-center gap-1.5">
                    <Clock className="h-3.5 w-3.5 shrink-0" aria-hidden />
                    <span>เข้าระบบล่าสุด: {formatTimestamp(data.user_info.last_login)}</span>
                  </div>
                )}
              </div>
            </div>
            <DialogPrimitive.Close
              className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-md text-muted-foreground hover:bg-muted hover:text-foreground focus:outline-none focus-visible:ring-2 focus-visible:ring-ring"
              aria-label="ปิด"
            >
              <X className="h-4 w-4" aria-hidden />
            </DialogPrimitive.Close>
          </div>

          {/* Body (scrollable) */}
          <div className="flex-1 overflow-y-auto p-5">
            {loading && (
              <div className="flex items-center justify-center py-12">
                <Loader2 className="h-6 w-6 animate-spin text-sky-600" />
                <span className="ml-2 text-sm text-muted-foreground">กำลังโหลด...</span>
              </div>
            )}

            {!loading && error && (
              <div className="flex items-start gap-2 rounded-lg border border-destructive/30 bg-destructive/10 p-4 text-sm text-destructive">
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                <span>{error}</span>
              </div>
            )}

            {!loading && !error && data && (
              <>
                {/* KPI cards */}
                <div className="mb-6 grid grid-cols-3 gap-3">
                  <KpiCard label="ค่าใช้จ่ายรวม" value={`฿${data.summary.total_cost_thb.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`} />
                  <KpiCard label="โทเคนรวม" value={data.summary.total_tokens.toLocaleString()} />
                  <KpiCard label="จำนวนไฟล์" value={data.summary.total_files.toLocaleString()} />
                </div>

                {/* Cost distribution donut */}
                <section className="mb-6">
                  <p className="mb-2 text-sm font-bold text-foreground">
                    🍩 สัดส่วนค่าใช้จ่ายตามหมวด
                  </p>
                  <div className="rounded-xl border border-border bg-card p-4">
                    <PieChart
                      data={donutData}
                      height={220}
                      emptyMessage="ยังไม่มีข้อมูลค่าใช้จ่ายตามหมวด"
                    />
                  </div>
                </section>

                {/* Category table */}
                <section className="mb-6">
                  <p className="mb-2 text-sm font-bold text-foreground">ตารางสรุปรายหมวด</p>
                  <div className="overflow-hidden rounded-xl border border-border">
                    <table className="w-full text-xs" role="table">
                      <thead className="bg-muted/50">
                        <tr>
                          <th scope="col" className="p-2.5 text-left font-medium text-muted-foreground">หมวด</th>
                          <th scope="col" className="p-2.5 text-right font-medium text-muted-foreground">ไฟล์</th>
                          <th scope="col" className="p-2.5 text-right font-medium text-muted-foreground">โทเคน</th>
                          <th scope="col" className="p-2.5 text-right font-medium text-muted-foreground">ค่าใช้จ่าย (฿)</th>
                        </tr>
                      </thead>
                      <tbody>
                        {data.category_breakdown.map((c) => (
                          <tr key={c.key} className="border-t border-border">
                            <td className="p-2.5 font-medium text-foreground">{c.category_name}</td>
                            <td className="p-2.5 text-right text-foreground">{c.file_count.toLocaleString()}</td>
                            <td className="p-2.5 text-right text-foreground">{c.total_tokens.toLocaleString()}</td>
                            <td className="p-2.5 text-right text-foreground">{c.cost_thb.toFixed(2)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </section>

                {/* Recent activity */}
                <section>
                  <p className="mb-2 text-sm font-bold text-foreground">กิจกรรมล่าสุด</p>
                  {data.recent_activities.length === 0 ? (
                    <div className="rounded-xl border border-border bg-muted/30 p-6 text-center text-xs text-muted-foreground">
                      ยังไม่มีกิจกรรมในช่วงที่เลือก
                    </div>
                  ) : (
                    <ul className="space-y-2">
                      {data.recent_activities.map((a, i) => (
                        <li
                          key={`${a.type}-${i}-${a.created_at ?? ""}`}
                          className="flex items-center justify-between gap-2 rounded-lg border border-border bg-card p-2.5 text-xs"
                        >
                          <div className="min-w-0 flex-1">
                            <div className="truncate font-medium text-foreground">{a.label}</div>
                            <div className="text-muted-foreground">
                              {formatTimestamp(a.created_at)}
                              {a.tokens > 0 && ` · ${a.tokens.toLocaleString()} tokens`}
                              {a.cost_thb > 0 && ` · ฿${a.cost_thb.toFixed(4)}`}
                            </div>
                          </div>
                          <span
                            className={`shrink-0 rounded-full px-2 py-0.5 text-[10px] font-medium ${
                              a.status === "success"
                                ? "bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300"
                                : "bg-red-100 text-red-700 dark:bg-red-950 dark:text-red-300"
                            }`}
                          >
                            {a.status === "success" ? "สำเร็จ" : "ล้มเหลว"}
                          </span>
                        </li>
                      ))}
                    </ul>
                  )}
                </section>
              </>
            )}
          </div>
        </DialogPrimitive.Content>
      </DialogPrimitive.Portal>
    </DialogPrimitive.Root>
  );
}

function KpiCard({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg border border-border bg-card p-3 text-center">
      <div className="text-[11px] text-muted-foreground">{label}</div>
      <div className="mt-1 text-sm font-bold text-foreground">{value}</div>
    </div>
  );
}

function formatTimestamp(iso: string | null): string {
  if (!iso) return "—";
  try {
    const d = new Date(iso);
    if (isNaN(d.getTime())) return iso;
    return d.toLocaleString("th-TH", {
      year: "numeric",
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return iso;
  }
}
