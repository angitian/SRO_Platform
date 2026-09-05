"use client";

import type { LLMUsageSummary } from "./types";
import type { UsageTimeSeriesPoint } from "@/components/admin/overview/types";
import { UsageTrendChart } from "./UsageTrendChart";
import { CostDonuts } from "./CostDonuts";

interface LlmCostsTabProps {
  llmSummary: LLMUsageSummary | null;
  timeSeries: UsageTimeSeriesPoint[];
}

export function LlmCostsTab({ llmSummary, timeSeries }: LlmCostsTabProps) {
  // Trend chart + donuts render even when llmSummary is null — they have
  // their own empty-state guards via the reusable chart wrappers.
  const hasTaskType = !!llmSummary?.by_task_type && Object.keys(llmSummary.by_task_type).length > 0;
  const hasProvider = !!llmSummary?.by_provider && Object.keys(llmSummary.by_provider).length > 0;
  const hasRecent = !!llmSummary?.recent_requests && llmSummary.recent_requests.length > 0;

  return (
    <>
      {/* L1 — Trend chart (new in Phase 3) */}
      <UsageTrendChart series={timeSeries} />

      {/* L1 — Donut charts for cost share (new in Phase 3) */}
      {llmSummary && <CostDonuts llmSummary={llmSummary} />}

      {/* L2/L3 — Raw tables (preserved from original) */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
        {/* Usage by Task Type */}
        <section>
          <h2 className="text-lg font-bold text-foreground mb-3">การใช้งาน LLM รายประเภทงาน</h2>
          {hasTaskType && llmSummary ? (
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
                  {Object.entries(llmSummary.by_task_type).map(([task, data]) => (
                    <tr key={task} className="border-t border-border">
                      <td className="p-3 font-medium text-foreground">{task}</td>
                      <td className="p-3 text-right text-foreground">{data.requests.toLocaleString()}</td>
                      <td className="p-3 text-right text-foreground">{data.tokens.toLocaleString()}</td>
                      <td className="p-3 text-right text-foreground">{data.cost_thb.toFixed(2)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <EmptyState label="ยังไม่มีข้อมูลรายประเภทงาน" />
          )}
        </section>

        {/* Usage by Provider */}
        <section>
          <h2 className="text-lg font-bold text-foreground mb-3">การใช้งาน LLM ราย Provider</h2>
          {hasProvider && llmSummary ? (
            <div className="bg-card border border-border rounded-xl overflow-hidden">
              <table className="w-full text-sm" role="table">
                <thead className="bg-muted/50">
                  <tr>
                    <th scope="col" className="text-left p-3 font-medium text-muted-foreground">Provider</th>
                    <th scope="col" className="text-right p-3 font-medium text-muted-foreground">Requests</th>
                    <th scope="col" className="text-right p-3 font-medium text-muted-foreground">Tokens</th>
                    <th scope="col" className="text-right p-3 font-medium text-muted-foreground">Cost (฿)</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(llmSummary.by_provider).map(([provider, data]) => (
                    <tr key={provider} className="border-t border-border">
                      <td className="p-3 font-medium text-foreground">{provider}</td>
                      <td className="p-3 text-right text-foreground">{data.requests.toLocaleString()}</td>
                      <td className="p-3 text-right text-foreground">{data.tokens.toLocaleString()}</td>
                      <td className="p-3 text-right text-foreground">{data.cost_thb.toFixed(2)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <EmptyState label="ยังไม่มีข้อมูลราย Provider" />
          )}
        </section>
      </div>

      {/* Recent LLM Requests — full width below the paired breakdown */}
      <section className="mb-8">
        <h2 className="text-lg font-bold text-foreground mb-3">LLM Requests ล่าสุด</h2>
        {hasRecent && llmSummary ? (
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
                {llmSummary.recent_requests.slice(0, 20).map((req) => (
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
        ) : (
          <EmptyState label="ยังไม่มีประวัติ LLM requests" />
        )}
      </section>
    </>
  );
}

function EmptyState({ label }: { label: string }) {
  return (
    <div className="bg-muted/30 border border-border rounded-xl p-6 text-center text-sm text-muted-foreground">
      {label}
    </div>
  );
}
