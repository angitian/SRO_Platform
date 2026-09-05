"use client";

import Link from "next/link";
import {
  UserX,
  FileWarning,
  Cpu,
  ShieldAlert,
  ChevronRight,
} from "lucide-react";
import type { AdminOverviewAttention } from "./types";

interface AttentionAlertsProps {
  attention: AdminOverviewAttention | null;
}

interface AlertConfig {
  key: keyof AdminOverviewAttention;
  label: string;
  href: string;
  icon: React.ComponentType<{ className?: string }>;
  /** Severity drives the left-border color. */
  severity: "high" | "medium" | "low";
}

const ALERTS: AlertConfig[] = [
  {
    key: "failed_logins",
    label: "Login ล้มเหลว",
    href: "/admin/usage",
    icon: ShieldAlert,
    severity: "high",
  },
  {
    key: "failed_llm_calls",
    label: "LLM calls ที่ล้มเหลว",
    href: "/admin/usage",
    icon: Cpu,
    severity: "medium",
  },
  {
    key: "failed_files",
    label: "ไฟล์ failed",
    href: "/admin/usage",
    icon: FileWarning,
    severity: "medium",
  },
  {
    key: "inactive_users_90d",
    label: "ผู้ใช้ inactive >90 วัน",
    href: "/admin/users",
    icon: UserX,
    severity: "low",
  },
];

const SEVERITY_BORDER: Record<AlertConfig["severity"], string> = {
  high: "border-l-red-500",
  medium: "border-l-amber-500",
  low: "border-l-sky-500",
};

const SEVERITY_ICON: Record<AlertConfig["severity"], string> = {
  high: "text-red-600",
  medium: "text-amber-600",
  low: "text-sky-600",
};

export function AttentionAlerts({ attention }: AttentionAlertsProps) {
  // Hide the whole section if every count is zero — no point showing an
  // empty "everything is fine" panel when the KPI cards already say that.
  const hasAny =
    attention &&
    (attention.failed_logins > 0 ||
      attention.failed_llm_calls > 0 ||
      attention.failed_files > 0 ||
      attention.inactive_users_90d > 0);

  if (!hasAny) {
    return (
      <div className="bg-emerald-50 dark:bg-emerald-950/30 border border-emerald-200 dark:border-emerald-900 rounded-xl p-4 mb-6">
        <p className="text-sm text-emerald-700 dark:text-emerald-300 font-medium">
          ✓ ไม่มีสิ่งที่ต้องแอ็กชันในช่วงเวลานี้
        </p>
      </div>
    );
  }

  return (
    <section className="mb-6">
      <h2 className="text-lg font-bold text-foreground mb-3">
        ⚠️ สิ่งที่ต้องแอ็กชัน
      </h2>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
        {ALERTS.map((cfg) => {
          const count = attention?.[cfg.key] ?? 0;
          if (count === 0) return null;
          const Icon = cfg.icon;
          return (
            <Link
              key={cfg.key}
              href={cfg.href}
              className={`flex items-center gap-3 bg-card border border-border border-l-4 ${SEVERITY_BORDER[cfg.severity]} rounded-xl p-4 hover:bg-muted/30 transition-colors`}
            >
              <Icon className={`w-5 h-5 shrink-0 ${SEVERITY_ICON[cfg.severity]}`} aria-hidden />
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-foreground">{cfg.label}</p>
                <p className="text-xs text-muted-foreground">{count.toLocaleString("th-TH")} รายการ</p>
              </div>
              <ChevronRight className="w-4 h-4 text-muted-foreground shrink-0" aria-hidden />
            </Link>
          );
        })}
      </div>
    </section>
  );
}
