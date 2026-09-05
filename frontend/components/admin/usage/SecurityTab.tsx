"use client";

import { Button } from "@/components/ui/button";
import type {
  AuthAuditResponse,
  ConsentLog,
  KeyMigrationLog,
} from "./types";
import type { AuthAuditSummaryResponse } from "@/components/admin/overview/types";
import { SecurityCharts } from "./SecurityCharts";

interface SecurityTabProps {
  authAudit: AuthAuditResponse | null;
  auditEventFilter: string;
  setAuditEventFilter: (v: string) => void;
  auditPage: number;
  setAuditPage: (updater: (p: number) => number) => void;
  consentLogs: ConsentLog[];
  keyMigrationLogs: KeyMigrationLog[];
  /** New in Phase 3: aggregated chart data (by_date + by_event). */
  authSummary: AuthAuditSummaryResponse | null;
}

export function SecurityTab({
  authAudit,
  auditEventFilter,
  setAuditEventFilter,
  auditPage,
  setAuditPage,
  consentLogs,
  keyMigrationLogs,
  authSummary,
}: SecurityTabProps) {
  return (
    <>
      {/* L1 — Charts (new in Phase 3) */}
      <SecurityCharts authSummary={authSummary} />

      {/* L3 — Raw tables (preserved) */}
      {/* Security & Auth Audit Log */}
      <section className="mb-8">
        <div className="flex items-center justify-between mb-3 flex-wrap gap-2">
          <h2 className="text-lg font-bold text-foreground">Security Log</h2>
          <select
            value={auditEventFilter}
            onChange={(e) => {
              setAuditEventFilter(e.target.value);
              setAuditPage(() => 1);
            }}
            className="h-8 px-2 rounded-md border border-input bg-background text-sm"
            aria-label="กรองตาม event"
          >
            <option value="">ทุก event</option>
            <option value="login_success">login_success</option>
            <option value="login_failed">login_failed</option>
            <option value="register">register</option>
            <option value="password_change">password_change</option>
            <option value="password_reset">password_reset</option>
            <option value="export_data">export_data</option>
            <option value="delete_account">delete_account</option>
          </select>
        </div>
        {(!authAudit || authAudit.items.length === 0) ? (
          <div className="bg-muted/30 border border-border rounded-xl p-6 text-center text-sm text-muted-foreground">
            ยังไม่มีประวัติ security log
          </div>
        ) : (
          <>
            <div className="bg-card border border-border rounded-xl overflow-hidden">
              <table className="w-full text-sm" role="table">
                <thead className="bg-muted/50">
                  <tr>
                    <th scope="col" className="text-left p-3 font-medium text-muted-foreground">เวลา</th>
                    <th scope="col" className="text-left p-3 font-medium text-muted-foreground">Event</th>
                    <th scope="col" className="text-left p-3 font-medium text-muted-foreground">User ID</th>
                    <th scope="col" className="text-left p-3 font-medium text-muted-foreground">IP</th>
                    <th scope="col" className="text-center p-3 font-medium text-muted-foreground">สถานะ</th>
                  </tr>
                </thead>
                <tbody>
                  {authAudit.items.map((log) => (
                    <tr key={log.id} className={`border-t border-border ${!log.success ? "bg-red-50 dark:bg-red-950/20" : ""}`}>
                      <td className="p-3 text-muted-foreground">
                        {log.created_at ? new Date(log.created_at).toLocaleString("th-TH") : "—"}
                      </td>
                      <td className="p-3 font-medium text-foreground">{log.event}</td>
                      <td className="p-3 text-foreground text-xs font-mono">
                        {log.user_id ? log.user_id.slice(0, 8) + "…" : "—"}
                      </td>
                      <td className="p-3 text-muted-foreground">{log.ip_address || "—"}</td>
                      <td className="p-3 text-center">
                        {log.success ? (
                          <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300">
                            สำเร็จ
                          </span>
                        ) : (
                          <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs bg-red-100 dark:bg-red-950 text-red-700 dark:text-red-300">
                            ล้มเหลว
                          </span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {authAudit.total > authAudit.size && (
              <div className="flex items-center justify-between mt-3 text-sm">
                <span className="text-muted-foreground">
                  หน้า {authAudit.page} จาก {Math.ceil(authAudit.total / authAudit.size)} (ทั้งหมด {authAudit.total.toLocaleString()})
                </span>
                <div className="flex gap-2">
                  <Button variant="outline" size="sm" disabled={auditPage <= 1} onClick={() => setAuditPage((p) => Math.max(1, p - 1))}>
                    ก่อนหน้า
                  </Button>
                  <Button variant="outline" size="sm" disabled={auditPage * authAudit.size >= authAudit.total} onClick={() => setAuditPage((p) => p + 1)}>
                    ถัดไป
                  </Button>
                </div>
              </div>
            )}
          </>
        )}
      </section>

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
                      {log.created_at ? new Date(log.created_at).toLocaleString("th-TH") : "—"}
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
  );
}
