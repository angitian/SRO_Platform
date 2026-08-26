"use client";

import { useEffect } from "react";
import { useToastStore, Toast } from "@/lib/store/toast-store";
import { AccessibleNotification } from "@/components/accessibility/accessible-notification";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

/**
 * ToastProvider — renders all active toasts in a fixed container.
 *
 * Place this once in the root layout (app/layout.tsx) so toasts are available
 * app-wide. Toasts are added/removed via the `toast` helpers in toast-store.ts.
 *
 * Accessibility:
 *   - Uses AccessibleNotification (role="alert", aria-live, focus management)
 *   - Error/warning toasts use aria-live="assertive"
 *   - Info/success toasts use aria-live="polite"
 *   - Each toast is keyboard-dismissible
 */
export function ToastProvider() {
  const { toasts, removeToast } = useToastStore();

  // Offline/online detection — shows a persistent banner when offline
  useEffect(() => {
    const handleOffline = () => {
      useToastStore.getState().addToast({
        type: "warning",
        title: "ออฟไลน์",
        message: "คุณกำลังใช้งานแบบออฟไลน์ — การเปลี่ยนแปลงอาจไม่ถูกบันทึก",
        duration: 0,
      });
    };
    const handleOnline = () => {
      // Clear offline toasts and show a brief "back online" message
      const state = useToastStore.getState();
      state.toasts
        .filter((t) => t.title === "ออฟไลน์")
        .forEach((t) => state.removeToast(t.id));
      state.addToast({
        type: "success",
        title: "กลับมาออนไลน์",
        message: "การเชื่อมต่อกลับมาปกติแล้ว",
        duration: 3000,
      });
    };

    window.addEventListener("offline", handleOffline);
    window.addEventListener("online", handleOnline);

    return () => {
      window.removeEventListener("offline", handleOffline);
      window.removeEventListener("online", handleOnline);
    };
  }, []);

  if (toasts.length === 0) return null;

  return (
    <div
      className="fixed bottom-4 right-4 z-[100] flex flex-col gap-2 max-w-sm w-full pointer-events-none"
      aria-label="การแจ้งเตือน"
    >
      {toasts.map((t) => (
        <ToastItem key={t.id} toast={t} onClose={() => removeToast(t.id)} />
      ))}
    </div>
  );
}

function ToastItem({ toast, onClose }: { toast: Toast; onClose: () => void }) {
  const colorMap = {
    info: "bg-blue-50 dark:bg-blue-950/80 border-blue-200 dark:border-blue-800",
    success: "bg-emerald-50 dark:bg-emerald-950/80 border-emerald-200 dark:border-emerald-800",
    warning: "bg-amber-50 dark:bg-amber-950/80 border-amber-200 dark:border-amber-800",
    error: "bg-red-50 dark:bg-red-950/80 border-red-200 dark:border-red-800",
  };

  const iconColorMap = {
    info: "text-blue-600",
    success: "text-emerald-600",
    warning: "text-amber-600",
    error: "text-red-600",
  };

  const icons = {
    info: "ℹ️",
    success: "✅",
    warning: "⚠️",
    error: "❌",
  };

  const ariaLive = toast.type === "error" || toast.type === "warning" ? "assertive" : "polite";

  return (
    <div
      role="alert"
      aria-live={ariaLive}
      aria-atomic="true"
      tabIndex={-1}
      className={cn(
        "pointer-events-auto flex items-start gap-3 p-4 rounded-lg border shadow-lg",
        colorMap[toast.type]
      )}
    >
      <span className={cn("text-lg flex-shrink-0", iconColorMap[toast.type])} aria-hidden>
        {icons[toast.type]}
      </span>
      <div className="flex-1 min-w-0">
        <h4 className="font-semibold text-sm text-foreground">{toast.title}</h4>
        <p className="text-xs mt-1 text-foreground/80">{toast.message}</p>
        {toast.action && (
          <button
            onClick={() => {
              toast.action!.onClick();
              onClose();
            }}
            className="mt-2 text-xs font-medium text-indigo-600 hover:text-indigo-700"
          >
            {toast.action.label}
          </button>
        )}
      </div>
      <button
        onClick={onClose}
        className="text-muted-foreground hover:text-foreground flex-shrink-0"
        aria-label="ปิดการแจ้งเตือน"
      >
        ✕
      </button>
      {toast.duration && toast.duration > 0 && (
        <AutoDismiss duration={toast.duration} onClose={onClose} />
      )}
    </div>
  );
}

function AutoDismiss({ duration, onClose }: { duration: number; onClose: () => void }) {
  useEffect(() => {
    const timer = setTimeout(onClose, duration);
    return () => clearTimeout(timer);
  }, [duration, onClose]);
  return null;
}

export default ToastProvider;
