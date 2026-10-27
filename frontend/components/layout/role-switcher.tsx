"use client";

/**
 * RoleSwitcher — dev tool เฉพาะ super admin (role จริง = admin)
 * สลับ "บทบาทที่ใช้แสดงผล" ใน v2 shell (sidebar/cockpit/pacing/apps/mode)
 * โดยไม่ต้อง login/logout — สำหรับทดสอบ/ดู UI ในบทบาทต่างๆ ช่วงพัฒนา (ADR-0019)
 *
 * หมายเหตุ: เป็น UI preview เท่านั้น — backend RBAC ยังบังคับด้วย token จริง
 */
import { useState } from "react";
import { Check, ChevronDown, RotateCcw, UserCog } from "lucide-react";
import { cn } from "@/lib/utils";
import { selectEffectiveRole, useAuthStore } from "@/lib/store/auth-store";
import type { UserRole } from "@/types/app-context";

const ROLE_LABELS: Record<UserRole, string> = {
  admin: "ผู้ดูแลระบบ",
  school_admin: "ผู้ดูแลโรงเรียน",
  academic_head: "หัวหน้าฝ่ายวิชาการ",
  mep_head: "หัวหน้าวิชาการ MEP",
  director: "ผู้อำนวยการ",
  teacher: "ครูผู้สอน",
  viewer: "ผู้ชม",
};

const ROLE_ORDER: UserRole[] = [
  "school_admin",
  "academic_head",
  "mep_head",
  "director",
  "teacher",
  "viewer",
];

export function RoleSwitcher() {
  const realRole = useAuthStore((s) => s.user?.role);
  const effectiveRole = useAuthStore(selectEffectiveRole);
  const setRoleOverride = useAuthStore((s) => s.setRoleOverride);
  const [open, setOpen] = useState(false);

  // super admin เท่านั้นที่สลับบทบาทได้
  if (realRole !== "admin") return null;

  const isOverridden = !!effectiveRole && effectiveRole !== "admin";
  const label = ROLE_LABELS[effectiveRole ?? "admin"] ?? "ผู้ดูแลระบบ";

  const pick = (role: UserRole | null) => {
    setRoleOverride(role); // null = คืนบทบาทจริง
    setOpen(false);
  };

  return (
    <div className="relative">
      <button
        onClick={() => setOpen((v) => !v)}
        className={cn(
          "flex items-center gap-1.5 rounded-md border px-2 py-1.5 text-xs font-medium transition-colors",
          isOverridden
            ? "border-amber-300 bg-amber-50 text-amber-700 hover:bg-amber-100"
            : "border-border text-muted-foreground hover:bg-accent hover:text-foreground"
        )}
        aria-label={`บทบาทที่แสดงผล: ${label} — เปลี่ยนบทบาททดสอบ`}
        title={isOverridden ? "ทดสอบบทบาท (dev) — กดเพื่อเปลี่ยน" : "สลับบทบาททดสอบ (dev)"}
      >
        <UserCog className="h-3.5 w-3.5" />
        <span className="hidden sm:inline">{isOverridden ? `ทดสอบ: ${label}` : `บทบาท: ${label}`}</span>
        <span className="sm:hidden">{isOverridden ? "ทดสอบ" : "บทบาท"}</span>
        <ChevronDown className="h-3 w-3" />
      </button>

      {open && (
        <>
          <div className="fixed inset-0 z-40" onClick={() => setOpen(false)} />
          <div className="absolute right-0 mt-2 w-60 bg-background border rounded-lg shadow-xl z-50 p-1.5">
            <p className="px-2 py-1 text-xs font-semibold text-muted-foreground">
              ทดสอบบทบาท (dev — UI preview เท่านั้น)
            </p>

            <button
              onClick={() => pick(null)}
              className={cn(
                "flex w-full items-center gap-2 rounded-md px-2 py-2 text-left text-sm transition-colors",
                !isOverridden ? "bg-indigo-50 text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300" : "hover:bg-accent"
              )}
            >
              <RotateCcw className="h-4 w-4 flex-shrink-0" />
              <span className="flex-1 font-medium">คืนบทบาทจริง (ผู้ดูแลระบบ)</span>
              {!isOverridden && <Check className="h-3.5 w-3.5" />}
            </button>

            <div className="my-1 border-t border-border/50" />

            {ROLE_ORDER.map((role) => {
              const active = effectiveRole === role;
              return (
                <button
                  key={role}
                  onClick={() => pick(role)}
                  className={cn(
                    "flex w-full items-center gap-2 rounded-md px-2 py-2 text-left text-sm transition-colors",
                    active
                      ? "bg-indigo-50 text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300"
                      : "hover:bg-accent"
                  )}
                >
                  <span className="w-4 flex-shrink-0" />
                  <span className="flex-1">{ROLE_LABELS[role]}</span>
                  {active && <Check className="h-3.5 w-3.5" />}
                </button>
              );
            })}
          </div>
        </>
      )}
    </div>
  );
}
