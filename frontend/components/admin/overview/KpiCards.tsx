"use client";

import {
  Users,
  UserCheck,
  Building2,
  School,
  Cpu,
  Banknote,
  FileUp,
  AlertTriangle,
} from "lucide-react";
import type { AdminOverviewKpi } from "./types";

interface KpiCardsProps {
  kpi: AdminOverviewKpi | null;
}

interface KpiCardConfig {
  key: keyof AdminOverviewKpi;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
  color: string;
  format?: (v: number) => string;
}

const CARDS: KpiCardConfig[] = [
  { key: "total_users", label: "ผู้ใช้ทั้งหมด", icon: Users, color: "text-indigo-600" },
  { key: "active_users", label: "ผู้ใช้ active", icon: UserCheck, color: "text-emerald-600" },
  { key: "total_schools", label: "จำนวนโรงเรียน", icon: Building2, color: "text-sky-600" },
  { key: "total_classrooms", label: "จำนวนห้องเรียน", icon: School, color: "text-violet-600" },
  { key: "llm_requests", label: "จำนวนคำขอ LLM", icon: Cpu, color: "text-amber-600" },
  {
    key: "llm_cost_thb",
    label: "ค่าใช้จ่าย (฿)",
    icon: Banknote,
    color: "text-rose-600",
    format: (v) => v.toLocaleString("th-TH", { minimumFractionDigits: 2, maximumFractionDigits: 2 }),
  },
  { key: "files_uploaded", label: "ไฟล์ที่อัปโหลด", icon: FileUp, color: "text-cyan-600" },
  { key: "queue_failed", label: "งานค้าง/ล้มเหลว", icon: AlertTriangle, color: "text-red-600" },
];

export function KpiCards({ kpi }: KpiCardsProps) {
  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
      {CARDS.map((cfg) => {
        const Icon = cfg.icon;
        const raw = kpi?.[cfg.key];
        const value = raw == null ? "—" : cfg.format ? cfg.format(raw) : raw.toLocaleString("th-TH");
        return (
          <div
            key={cfg.key}
            className="bg-card border border-border rounded-xl p-5 shadow-sm"
          >
            <div className="flex items-center gap-2 mb-2">
              <Icon className={`w-4 h-4 ${cfg.color}`} aria-hidden />
              <span className="text-xs font-medium text-muted-foreground">{cfg.label}</span>
            </div>
            <p className="text-2xl font-bold text-foreground tabular-nums">{value}</p>
          </div>
        );
      })}
    </div>
  );
}
