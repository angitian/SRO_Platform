"use client";

/**
 * ModularAppCard — การ์ดแอปในคลัง (tier badge + ปุ่มเปิด/🔒)
 * - เข้าถึงได้ → [เปิดใช้งาน] ลิงก์ไป route จริง
 * - ถูก lock (School License ในโหมดอิสระ / บทบาทไม่ถึง) → ปุ่ม 🔒 เปิด dialog
 */
import Link from "next/link";
import { ArrowUpRight, Lock, Sparkles } from "lucide-react";
import { cn } from "@/lib/utils";
import { APP_ICONS } from "@/lib/constants/app-directory";
import { TIER_LABELS, type ModularAppMeta } from "@/types/app-directory";
import type { AccessResolution } from "@/lib/constants/app-directory";

const TIER_BADGE: Record<string, string> = {
  FREE: "bg-emerald-100 text-emerald-700",
  PRO: "bg-violet-100 text-violet-700",
  SCHOOL_LICENSE: "bg-amber-100 text-amber-700",
};

const CATEGORY_COLOR: Record<string, string> = {
  TEACHING: "bg-blue-50 text-blue-600 dark:bg-blue-950/60 dark:text-blue-400",
  TIMETABLE: "bg-emerald-50 text-emerald-600 dark:bg-emerald-950/60 dark:text-emerald-400",
  ADMIN: "bg-violet-50 text-violet-600 dark:bg-violet-950/60 dark:text-violet-400",
  COMPLIANCE: "bg-amber-50 text-amber-600 dark:bg-amber-950/60 dark:text-amber-400",
};

export function ModularAppCard({
  app,
  access,
  onLockedClick,
}: {
  app: ModularAppMeta;
  access: AccessResolution;
  onLockedClick: (app: ModularAppMeta) => void;
}) {
  const Icon = APP_ICONS[app.icon] ?? Sparkles;
  const allowed = access.allowed;

  return (
    <div className="flex h-full flex-col rounded-xl border bg-card p-4 shadow-sm transition-all hover:border-primary/40 hover:shadow-md">
      <div className="mb-3 flex items-start justify-between gap-2">
        <div className={cn("rounded-lg p-2.5", CATEGORY_COLOR[app.category] ?? "bg-slate-100")}>
          <Icon className="h-5 w-5" />
        </div>
        <span className={cn("rounded-full px-2 py-0.5 text-[10px] font-semibold", TIER_BADGE[app.tier_access])}>
          {TIER_LABELS[app.tier_access]}
        </span>
      </div>

      <h3 className="text-sm font-semibold leading-tight">{app.name}</h3>
      <p className="mt-1 flex-1 text-xs leading-relaxed text-muted-foreground">{app.description}</p>

      {app.stats_summary && (
        <p className="mt-2 text-[11px] font-medium text-muted-foreground/70">{app.stats_summary}</p>
      )}

      <div className="mt-3">
        {allowed ? (
          <Link
            href={app.route}
            className="flex w-full items-center justify-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-2 text-xs font-semibold text-white transition-colors hover:bg-indigo-700"
          >
            เปิดใช้งาน <ArrowUpRight className="h-3.5 w-3.5" />
          </Link>
        ) : (
          <button
            onClick={() => onLockedClick(app)}
            className="flex w-full items-center justify-center gap-1.5 rounded-lg border border-amber-300 bg-amber-50 px-3 py-2 text-xs font-semibold text-amber-700 transition-colors hover:bg-amber-100"
            title={access.reason}
          >
            <Lock className="h-3.5 w-3.5" /> {access.reason}
          </button>
        )}
      </div>
    </div>
  );
}
