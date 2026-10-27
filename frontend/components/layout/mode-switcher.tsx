"use client";

/**
 * ModeSwitcher — สลับโหมด SCHOOL ⇄ STANDALONE (header).
 * โหมดเป็น frontend-only concept (ดู lib/context/app-mode-context.tsx).
 */
import { useState } from "react";
import { Building2, UserRound, Check } from "lucide-react";
import { cn } from "@/lib/utils";
import { useAppMode } from "@/lib/context/app-mode-context";
import { MODE_LABELS, type AppMode } from "@/types/app-context";

const MODE_META: Record<AppMode, { icon: typeof Building2; hint: string }> = {
  SCHOOL: { icon: Building2, hint: "เห็นเมนูโรงเรียนครบทุกกลุ่ม" },
  STANDALONE: { icon: UserRound, hint: "ครูอิสระ — ซ่อนงานบริหารโรงเรียน" },
};

export function ModeSwitcher() {
  const { currentMode, setMode, userRole, schoolId, schoolName } = useAppMode();
  const [open, setOpen] = useState(false);
  const meta = MODE_META[currentMode];
  const Icon = meta.icon;
  // โหมดเป็น frontend-only concept (ADR-0019) — เลือกได้เสมอทั้งสองโหมด.
  // ถ้ายังไม่ผูกโรงเรียน (ยังไม่มี profile หรืออยู่ใน UNASSIGNED school) แสดง hint
  // ให้ข้อมูลแทนการบล็อก — backend resolve_school_context (Fix A) จะเลือก
  // โรงเรียนที่เปิดโหมดโรงเรียนให้อัตโนมัติสำหรับบทบาทผู้ดูแล
  const schoolUnbound = !schoolId || !schoolName || schoolName === "ยังไม่ระบุโรงเรียน";

  return (
    <div className="relative">
      <button
        onClick={() => setOpen((v) => !v)}
        className="flex items-center gap-1.5 rounded-md border border-border px-2 py-1.5 text-xs font-medium text-muted-foreground hover:bg-accent hover:text-foreground"
        aria-label={`โหมดปัจจุบัน: ${MODE_LABELS[currentMode]} — เปลี่ยนโหมด`}
        title={`${MODE_LABELS[currentMode]} — ${meta.hint}`}
      >
        <Icon className="h-3.5 w-3.5" />
        <span className="hidden sm:inline">{MODE_LABELS[currentMode]}</span>
        <span className="sm:hidden">{currentMode === "SCHOOL" ? "โรงเรียน" : "อิสระ"}</span>
      </button>

      {open && (
        <>
          <div className="fixed inset-0 z-40" onClick={() => setOpen(false)} />
          <div className="absolute right-0 mt-2 w-60 bg-background border rounded-lg shadow-xl z-50 p-1.5">
            <p className="px-2 py-1 text-xs font-semibold text-muted-foreground">โหมดการใช้งาน</p>
            {(Object.keys(MODE_LABELS) as AppMode[]).map((mode) => {
              const m = MODE_META[mode];
              const MIcon = m.icon;
              const active = mode === currentMode;
              const unboundHint = mode === "SCHOOL" && schoolUnbound;
              return (
                <button
                  key={mode}
                  onClick={() => {
                    setMode(mode);
                    setOpen(false);
                  }}
                  className={cn(
                    "flex w-full items-start gap-2 rounded-md px-2 py-2 text-left text-sm transition-colors",
                    active
                      ? "bg-indigo-50 text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300"
                      : "hover:bg-accent"
                  )}
                >
                  <MIcon className="h-4 w-4 mt-0.5 flex-shrink-0" />
                  <span className="flex-1 leading-tight">
                    <span className="flex items-center gap-1 font-medium">
                      {MODE_LABELS[mode]}
                      {active && <Check className="h-3 w-3" />}
                      {unboundHint && (
                        <span className="text-[10px] font-normal text-muted-foreground">
                          (ยังไม่ผูกโรงเรียน — ระบบเลือกโรงเรียนอัตโนมัติ)
                        </span>
                      )}
                    </span>
                    <span className="block text-xs font-normal text-muted-foreground">{m.hint}</span>
                  </span>
                </button>
              );
            })}
            {userRole && (
              <p className="border-t border-border/50 mt-1 px-2 pt-1.5 text-xxs text-muted-foreground/70">
                บทบาทปัจจุบัน: {userRole}
              </p>
            )}
          </div>
        </>
      )}
    </div>
  );
}
