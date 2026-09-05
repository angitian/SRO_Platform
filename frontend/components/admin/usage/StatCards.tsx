"use client";

import { Database, Cpu, Activity, ShieldCheck } from "lucide-react";
import type { LLMUsageSummary } from "./types";

interface StatCardsProps {
  llmSummary: LLMUsageSummary | null;
  consentCount: number;
}

export function StatCards({ llmSummary, consentCount }: StatCardsProps) {
  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
      <StatCard
        label="จำนวนคำขอ LLM"
        value={llmSummary?.total_requests?.toLocaleString() || "—"}
        icon={Cpu}
        color="text-sky-600"
      />
      <StatCard
        label="โทเคนรวม"
        value={llmSummary?.total_tokens?.toLocaleString() || "—"}
        icon={Activity}
        color="text-indigo-600"
      />
      <StatCard
        label="ค่าใช้จ่ายรวม (฿)"
        value={llmSummary?.total_cost_thb?.toFixed(2) || "—"}
        icon={Database}
        color="text-amber-600"
      />
      <StatCard
        label="บันทึก Consent"
        value={consentCount.toLocaleString()}
        icon={ShieldCheck}
        color="text-emerald-600"
      />
    </div>
  );
}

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
    <div className="bg-white dark:bg-gray-800 border border-border rounded-xl p-5 shadow-sm">
      <div className="flex items-center gap-2 mb-2">
        <Icon className={`w-4 h-4 ${color}`} aria-hidden />
        <span className="text-xs font-medium text-muted-foreground">{label}</span>
      </div>
      <p className="text-2xl font-bold text-foreground">{value}</p>
    </div>
  );
}
