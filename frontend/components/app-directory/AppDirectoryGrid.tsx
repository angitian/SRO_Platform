"use client";

/**
 * AppDirectoryGrid — คลังแอปพลิเคชัน: filter tabs + grid การ์ด
 * เข้าถึงตาม mode (SCHOOL/STANDALONE) + role (resolveAppAccess)
 * role rule เป็น data-driven จาก Feature Permission Registry (ADR-0021)
 * ผ่าน permission-store — fallback เป็น APP_ACCESS hardcode เดิม
 */
import { useEffect, useMemo, useState } from "react";
import { Building2, LayoutGrid, Lock, UserRound } from "lucide-react";
import { cn } from "@/lib/utils";
import { selectEffectiveRole, useAuthStore } from "@/lib/store/auth-store";
import { usePermissionStore } from "@/lib/store/permission-store";
import { useAppMode } from "@/lib/context/app-mode-context";
import {
  APP_CATALOG,
  resolveAppAccess,
  type AccessResolution,
} from "@/lib/constants/app-directory";
import {
  FILTER_TABS,
  TIER_LABELS,
  type AppFilterTab,
  type ModularAppMeta,
} from "@/types/app-directory";
import { Modal, ModalContent, ModalHeader, ModalTitle } from "@/components/ui/modal";
import { ModularAppCard } from "./ModularAppCard";

export function AppDirectoryGrid() {
  const userRole = useAuthStore(selectEffectiveRole);
  const { currentMode, setMode } = useAppMode();
  const effective = usePermissionStore((s) => s.effective);
  const loadPerms = usePermissionStore((s) => s.load);
  const userId = useAuthStore((s) => s.user?.id);
  const [tab, setTab] = useState<AppFilterTab>("ALL");
  const [lockedApp, setLockedApp] = useState<ModularAppMeta | null>(null);

  // โหลด feature permissions ของ user ปัจจุบัน (login/logout → โหลดใหม่)
  useEffect(() => {
    loadPerms();
  }, [loadPerms, userId]);

  const accessMap = useMemo(() => {
    const map = new Map<string, AccessResolution>();
    for (const app of APP_CATALOG) {
      map.set(
        app.id,
        resolveAppAccess(app, { mode: currentMode, role: userRole, effective })
      );
    }
    return map;
  }, [currentMode, userRole, effective]);

  const visible = useMemo(() => {
    if (tab === "ALL") return APP_CATALOG;
    return APP_CATALOG.filter((app) => app.category === tab);
  }, [tab]);

  const lockedCount = useMemo(
    () => APP_CATALOG.filter((app) => !(accessMap.get(app.id)?.allowed ?? true)).length,
    [accessMap]
  );

  return (
    <div className="space-y-5">
      {/* Header */}
      <div>
        <div className="mb-1 flex items-center gap-2">
          <LayoutGrid className="h-5 w-5 text-primary" />
          <span className="text-sm font-medium text-primary">App Directory</span>
        </div>
        <h1 className="text-2xl font-bold tracking-tight">คลังแอปพลิเคชัน</h1>
        <p className="text-sm text-muted-foreground">
          {APP_CATALOG.length} แอปพลิเคชัน · โหมด{" "}
          <span className="font-medium">{currentMode === "SCHOOL" ? "โรงเรียน" : "อิสระ"}</span>
          {lockedCount > 0 && (
            <span className="ml-2 text-amber-600">
              <Lock className="mr-0.5 inline h-3 w-3" /> {lockedCount} รายการต้องใช้โหมดโรงเรียน/สิทธิ์
            </span>
          )}
        </p>
      </div>

      {/* Filter tabs */}
      <div className="flex flex-wrap gap-2" role="tablist" aria-label="กรองหมวดหมู่แอป">
        {FILTER_TABS.map((t) => (
          <button
            key={t.key}
            role="tab"
            aria-selected={tab === t.key}
            onClick={() => setTab(t.key)}
            className={cn(
              "rounded-full border px-3.5 py-1.5 text-xs font-medium transition-colors",
              tab === t.key
                ? "border-indigo-600 bg-indigo-600 text-white"
                : "border-border bg-card text-muted-foreground hover:border-primary/40 hover:text-foreground"
            )}
          >
            {t.label}
          </button>
        ))}
      </div>

      {/* Grid */}
      {visible.length === 0 ? (
        <div className="rounded-xl border bg-card py-12 text-center text-sm text-muted-foreground">
          ไม่พบแอปในหมวดนี้
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {visible.map((app) => (
            <ModularAppCard
              key={app.id}
              app={app}
              access={accessMap.get(app.id) ?? { allowed: true, reason: "" }}
              onLockedClick={setLockedApp}
            />
          ))}
        </div>
      )}

      {/* Locked dialog */}
      <Modal open={!!lockedApp} onOpenChange={(open) => !open && setLockedApp(null)}>
        {lockedApp && (
          <ModalContent>
            <ModalHeader>
              <ModalTitle className="flex items-center gap-2">
                <Lock className="h-4 w-4 text-amber-600" /> {lockedApp.name} — ปลดล็อก
              </ModalTitle>
            </ModalHeader>
            <div className="text-sm text-muted-foreground">
              <p className="mb-2">
                แอป <span className="font-medium text-foreground">{lockedApp.name}</span> ต้องใช้{" "}
                <span className="font-semibold text-amber-700">{TIER_LABELS[lockedApp.tier_access]}</span>.
              </p>
              {currentMode !== "SCHOOL" && (
                <p className="mb-1 flex items-start gap-1.5">
                  <Building2 className="mt-0.5 h-4 w-4 flex-shrink-0" />
                  ฟีเจอร์นี้เป็นของระบบโรงเรียน — สลับไป{" "}
                  <button
                    onClick={() => {
                      setMode("SCHOOL");
                      setLockedApp(null);
                    }}
                    className="font-semibold text-indigo-600 underline hover:text-indigo-700"
                  >
                    โหมดโรงเรียน
                  </button>{" "}
                  เพื่อลองใช้งาน
                </p>
              )}
              <p className="flex items-start gap-1.5">
                <UserRound className="mt-0.5 h-4 w-4 flex-shrink-0" />
                ยังไม่มีสิทธิ์? ติดต่อผู้ดูแลโรงเรียน / ฝ่ายวิชาการเพื่อขอเปิดสิทธิ์
              </p>
            </div>
          </ModalContent>
        )}
      </Modal>
    </div>
  );
}
