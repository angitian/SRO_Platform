"use client";

import { useState, useEffect, useCallback } from "react";
import {
  Database,
  Cpu,
  ShieldCheck,
  Activity,
  Loader2,
  AlertCircle,
  RefreshCw,
} from "lucide-react";
import { postgresApi } from "@/lib/api";
import { useAuthStore } from "@/lib/store/auth-store";
import { showApiErrorToast } from "@/lib/store/toast-store";
import { Button } from "@/components/ui/button";

// ── Types ────────────────────────────────────────────────────────────────────
interface LLMUsageSummary {
  totalRequests: number;
  totalPromptTokens: number;
  totalOutputTokens: number;
  totalTokens: number;
  totalCostUsd: number;
  totalCostThb: number;
  byTaskType: Record<string, { requests: number; tokens: number; costUsd: number }>;
  byProvider: Record<string, { requests: number; tokens: number; costUsd: number }>;
  recentRequests: Array<{
    id: string;
    task_type: string;
    provider: string;
    model: string;
    total_tokens: number;
    estimated_cost_thb: number;
    created_at: string;
  }>;
}

interface ConsentLog {
  id: string;
  teacher_id: string;
  document_title: string;
  consent_type: string;
  granted: boolean;
  created_at: string;
}

interface KeyMigrationLog {
  id: string;
  school_id: string;
  migration_type: string | null;
  from_key_type: string | null;
  to_key_type: string | null;
  students_migrated: number | null;
  migrated_by: string | null;
  reason: string | null;
  created_at: string | null;
}

// ── Component ────────────────────────────────────────────────────────────────
export default function UsageAuditPage() {
  const userRole = useAuthStore((state) => state.user?.role);
  const canAdmin = userRole === "admin" || userRole === "school_admin";

  const [llmSummary, setLlmSummary] = useState<LLMUsageSummary | null>(null);
  const [consentLogs, setConsentLogs] = useState<ConsentLog[]>([]);
  const [keyMigrationLogs, setKeyMigrationLogs] = useState<KeyMigrationLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [days, setDays] = useState(30);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [llmRes, consentRes, keyMigRes] = await Promise.allSettled([
        postgresApi.get("/kru/llm-usage-summary", { params: { days } }),
        postgresApi.get("/teacher-consents", { params: { limit: 50 } }),
        postgresApi.get("/encryption/key-migration-logs", { params: { limit: 50 } }),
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

      // Surface rejected promises — allSettled doesn't throw
      const rejected = [llmRes, consentRes, keyMigRes].filter(
        (r) => r.status === "rejected"
      ) as Array<{ status: "rejected"; reason: any }>;
      if (rejected.length === 3) {
        const err = rejected[0]?.reason;
        setError(err?.message || "โหลดข้อมูลไม่สำเร็จ");
        showApiErrorToast(err);
      } else if (rejected.length > 0) {
        showApiErrorToast(rejected[0]?.reason);
      }
    } catch (err: any) {
      setError(err?.message || "โหลดข้อมูลไม่สำเร็จ");
      showApiErrorToast(err);
    } finally {
      setLoading(false);
    }
  }, [days]);

  useEffect(() => {
    if (canAdmin) loadData();
    else { setLoading(false); setError("ไม่มีสิทธิ์เข้าถึงหน้านี้"); }
  }, [canAdmin, loadData]);

  if (!canAdmin) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background">
        <div className="text-center">
          <AlertCircle className="w-12 h-12 text-amber-500 mx-auto mb-3" />
          <h1 className="text-xl font-bold text-foreground mb-1">ไม่มีสิทธิ์เข้าถึง</h1>
          <p className="text-sm text-muted-foreground">หน้านี้สำหรับผู้ดูแลระบบเท่านั้น</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background text-foreground">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
        {/* Header */}
        <div className="mb-6 flex items-center justify-between flex-wrap gap-3">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <Database className="w-6 h-6 text-sky-600" aria-hidden />
              <h1 className="text-2xl font-bold text-foreground">การใช้งานและ Log</h1>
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
            <Button variant="outline" size="sm" onClick={loadData} disabled={loading}>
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
            {/* Quick stats */}
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
              <StatCard
                label="LLM Requests"
                value={llmSummary?.totalRequests?.toLocaleString() || "—"}
                icon={Cpu}
                color="text-sky-600"
              />
              <StatCard
                label="Total Tokens"
                value={llmSummary?.totalTokens?.toLocaleString() || "—"}
                icon={Activity}
                color="text-indigo-600"
              />
              <StatCard
                label="ค่าใช้จ่าย (฿)"
                value={llmSummary?.totalCostThb?.toFixed(2) || "—"}
                icon={Database}
                color="text-amber-600"
              />
              <StatCard
                label="Consent Records"
                value={consentLogs.length}
                icon={ShieldCheck}
                color="text-emerald-600"
              />
            </div>

            {/* LLM Usage by Task Type */}
            {llmSummary && Object.keys(llmSummary.byTaskType).length > 0 && (
              <section className="mb-8">
                <h2 className="text-lg font-bold text-foreground mb-3">การใช้งาน LLM รายประเภทงาน</h2>
                <div className="bg-card border border-border rounded-xl overflow-hidden">
                  <table className="w-full text-sm" role="table">
                    <thead className="bg-muted/50">
                      <tr>
                        <th scope="col" className="text-left p-3 font-medium text-muted-foreground">ประเภทงาน</th>
                        <th scope="col" className="text-right p-3 font-medium text-muted-foreground">Requests</th>
                        <th scope="col" className="text-right p-3 font-medium text-muted-foreground">Tokens</th>
                        <th scope="col" className="text-right p-3 font-medium text-muted-foreground">Cost (฿)</th>
                      </tr>
                    </thead>
                    <tbody>
                      {Object.entries(llmSummary.byTaskType).map(([task, data]) => (
                        <tr key={task} className="border-t border-border">
                          <td className="p-3 font-medium text-foreground">{task}</td>
                          <td className="p-3 text-right text-foreground">{data.requests.toLocaleString()}</td>
                          <td className="p-3 text-right text-foreground">{data.tokens.toLocaleString()}</td>
                          <td className="p-3 text-right text-foreground">{(data.costUsd * 36).toFixed(2)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>
            )}

            {/* LLM Usage by Provider */}
            {llmSummary && Object.keys(llmSummary.byProvider).length > 0 && (
              <section className="mb-8">
                <h2 className="text-lg font-bold text-foreground mb-3">การใช้งาน LLM ราย Provider</h2>
                <div className="bg-card border border-border rounded-xl overflow-hidden">
                  <table className="w-full text-sm" role="table">
                    <thead className="bg-muted/50">
                      <tr>
                        <th scope="col" className="text-left p-3 font-medium text-muted-foreground">Provider</th>
                        <th scope="col" className="text-right p-3 font-medium text-muted-foreground">Requests</th>
                        <th scope="col" className="text-right p-3 font-medium text-muted-foreground">Tokens</th>
                        <th scope="col" className="text-right p-3 font-medium text-muted-foreground">Cost (USD)</th>
                      </tr>
                    </thead>
                    <tbody>
                      {Object.entries(llmSummary.byProvider).map(([provider, data]) => (
                        <tr key={provider} className="border-t border-border">
                          <td className="p-3 font-medium text-foreground">{provider}</td>
                          <td className="p-3 text-right text-foreground">{data.requests.toLocaleString()}</td>
                          <td className="p-3 text-right text-foreground">{data.tokens.toLocaleString()}</td>
                          <td className="p-3 text-right text-foreground">${data.costUsd.toFixed(2)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>
            )}

            {/* Recent LLM Requests */}
            {llmSummary?.recentRequests && llmSummary.recentRequests.length > 0 && (
              <section className="mb-8">
                <h2 className="text-lg font-bold text-foreground mb-3">LLM Requests ล่าสุด</h2>
                <div className="bg-card border border-border rounded-xl overflow-hidden">
                  <table className="w-full text-sm" role="table">
                    <thead className="bg-muted/50">
                      <tr>
                        <th scope="col" className="text-left p-3 font-medium text-muted-foreground">เวลา</th>
                        <th scope="col" className="text-left p-3 font-medium text-muted-foreground">ประเภท</th>
                        <th scope="col" className="text-left p-3 font-medium text-muted-foreground">Provider/Model</th>
                        <th scope="col" className="text-right p-3 font-medium text-muted-foreground">Tokens</th>
                        <th scope="col" className="text-right p-3 font-medium text-muted-foreground">Cost (฿)</th>
                      </tr>
                    </thead>
                    <tbody>
                      {llmSummary.recentRequests.slice(0, 20).map((req) => (
                        <tr key={req.id} className="border-t border-border">
                          <td className="p-3 text-muted-foreground">
                            {new Date(req.created_at).toLocaleString("th-TH")}
                          </td>
                          <td className="p-3 font-medium text-foreground">{req.task_type}</td>
                          <td className="p-3 text-foreground">{req.provider} / {req.model}</td>
                          <td className="p-3 text-right text-foreground">{req.total_tokens?.toLocaleString()}</td>
                          <td className="p-3 text-right text-foreground">{req.estimated_cost_thb?.toFixed(2)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>
            )}

            {/* PDPA Consent Audit Trail */}
            <section className="mb-8">
              <h2 className="text-lg font-bold text-foreground mb-3">PDPA Consent Audit Trail</h2>
              {consentLogs.length === 0 ? (
                <div className="bg-muted/30 border border-border rounded-xl p-6 text-center text-sm text-muted-foreground">
                  ยังไม่มีประวัติ consent
                </div>
              ) : (
                <div className="bg-card border border-border rounded-xl overflow-hidden">
                  <table className="w-full text-sm" role="table">
                    <thead className="bg-muted/50">
                      <tr>
                        <th scope="col" className="text-left p-3 font-medium text-muted-foreground">เวลา</th>
                        <th scope="col" className="text-left p-3 font-medium text-muted-foreground">เอกสาร</th>
                        <th scope="col" className="text-left p-3 font-medium text-muted-foreground">ประเภท</th>
                        <th scope="col" className="text-center p-3 font-medium text-muted-foreground">สถานะ</th>
                      </tr>
                    </thead>
                    <tbody>
                      {consentLogs.slice(0, 30).map((log) => (
                        <tr key={log.id} className="border-t border-border">
                          <td className="p-3 text-muted-foreground">
                            {new Date(log.created_at).toLocaleString("th-TH")}
                          </td>
                          <td className="p-3 font-medium text-foreground">{log.document_title || "—"}</td>
                          <td className="p-3 text-foreground">{log.consent_type || "—"}</td>
                          <td className="p-3 text-center">
                            {log.granted ? (
                              <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300">
                                อนุญาต
                              </span>
                            ) : (
                              <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs bg-red-100 dark:bg-red-950 text-red-700 dark:text-red-300">
                                เพิกถอน
                              </span>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>

            {/* Key Migration Logs */}
            <section className="mb-8">
              <h2 className="text-lg font-bold text-foreground mb-3">ประวัติการเปลี่ยนแปลงกุญแจเข้ารหัส</h2>
              {keyMigrationLogs.length === 0 ? (
                <div className="bg-muted/30 border border-border rounded-xl p-6 text-center text-sm text-muted-foreground">
                  ยังไม่มีประวัติการ migrate กุญแจเข้ารหัส
                </div>
              ) : (
                <div className="bg-card border border-border rounded-xl overflow-hidden">
                  <table className="w-full text-sm" role="table">
                    <thead className="bg-muted/50">
                      <tr>
                        <th scope="col" className="text-left p-3 font-medium text-muted-foreground">เวลา</th>
                        <th scope="col" className="text-left p-3 font-medium text-muted-foreground">ประเภท</th>
                        <th scope="col" className="text-left p-3 font-medium text-muted-foreground">จาก → ไป</th>
                        <th scope="col" className="text-right p-3 font-medium text-muted-foreground">นักเรียนที่ migrate</th>
                        <th scope="col" className="text-left p-3 font-medium text-muted-foreground">เหตุผล</th>
                      </tr>
                    </thead>
                    <tbody>
                      {keyMigrationLogs.slice(0, 30).map((log) => (
                        <tr key={log.id} className="border-t border-border">
                          <td className="p-3 text-muted-foreground">
                            {log.created_at ? new Date(log.created_at).toLocaleString('th-TH') : '—'}
                          </td>
                          <td className="p-3 font-medium text-foreground">{log.migration_type || "—"}</td>
                          <td className="p-3 text-foreground">
                            {log.from_key_type || "—"} → {log.to_key_type || "—"}
                          </td>
                          <td className="p-3 text-right text-foreground">
                            {log.students_migrated?.toLocaleString() ?? "—"}
                          </td>
                          <td className="p-3 text-muted-foreground">{log.reason || "—"}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>
          </>
        )}
      </div>
    </div>
  );
}

// ── Stat Card ────────────────────────────────────────────────────────────────
function StatCard({
  label,
  value,
  icon: Icon,
  color,
}: {
  label: string;
  value: number | string;
  icon: React.ComponentType<{ className?: string }>;
  color: string;
}) {
  return (
    <div className="bg-card rounded-xl border border-border p-4 shadow-sm">
      <div className="flex items-center gap-2 mb-2">
        <Icon className={`w-4 h-4 ${color}`} aria-hidden />
        <span className="text-xs font-medium text-muted-foreground">{label}</span>
      </div>
      <p className="text-2xl font-bold text-foreground">{value}</p>
    </div>
  );
}
