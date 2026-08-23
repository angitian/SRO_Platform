"use client";

/**
 * SessionTimeoutWarning (Phase 2.5)
 *
 * Tracks user activity (mouse/keyboard/scroll/touch) and shows a warning
 * modal before the idle timeout expires. On timeout, clears auth data and
 * redirects to /login.
 *
 * Idle timeout: 30 minutes (configurable via prop).
 * Warning shown: 5 minutes before timeout.
 */

import { useEffect, useRef, useState, useCallback } from "react";
import { clearAuthData, logoutApi } from "@/lib/auth";

interface SessionTimeoutWarningProps {
  idleTimeoutMs?: number;       // total idle time before logout
  warningBeforeMs?: number;     // show warning this long before logout
  onTimeout?: () => void;
}

const ACTIVITY_EVENTS: Array<keyof WindowEventMap> = [
  "mousedown",
  "keydown",
  "scroll",
  "touchstart",
  "mousemove",
];

export default function SessionTimeoutWarning({
  idleTimeoutMs = 30 * 60 * 1000,        // 30 min
  warningBeforeMs = 5 * 60 * 1000,       // 5 min
  onTimeout,
}: SessionTimeoutWarningProps) {
  const [showWarning, setShowWarning] = useState(false);
  const [remainingMs, setRemainingMs] = useState(0);
  const lastActivityRef = useRef<number>(Date.now());
  const countdownRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const resetActivity = useCallback(() => {
    lastActivityRef.current = Date.now();
    setShowWarning(false);
  }, []);

  const triggerLogout = useCallback(async () => {
    try {
      await logoutApi();
    } finally {
      clearAuthData();
      onTimeout?.();
      if (typeof window !== "undefined") {
        window.location.href = "/login?reason=session_timeout";
      }
    }
  }, [onTimeout]);

  useEffect(() => {
    // Only activate when the user is authenticated (cached user present).
    if (typeof window === "undefined") return;
    const hasUser = !!localStorage.getItem("sro_user");
    if (!hasUser) return;

    for (const evt of ACTIVITY_EVENTS) {
      window.addEventListener(evt, resetActivity, { passive: true });
    }

    countdownRef.current = setInterval(() => {
      const idle = Date.now() - lastActivityRef.current;
      const remaining = idleTimeoutMs - idle;
      if (remaining <= 0) {
        triggerLogout();
        return;
      }
      if (remaining <= warningBeforeMs) {
        setRemainingMs(remaining);
        setShowWarning(true);
      } else {
        setShowWarning(false);
      }
    }, 1000);

    return () => {
      for (const evt of ACTIVITY_EVENTS) {
        window.removeEventListener(evt, resetActivity);
      }
      if (countdownRef.current) clearInterval(countdownRef.current);
    };
  }, [idleTimeoutMs, warningBeforeMs, resetActivity, triggerLogout]);

  const extendSession = useCallback(() => {
    resetActivity();
    setShowWarning(false);
  }, [resetActivity]);

  if (!showWarning) return null;

  const minutes = Math.floor(remainingMs / 60000);
  const seconds = Math.floor((remainingMs % 60000) / 1000);

  return (
    <div
      role="alertdialog"
      aria-live="assertive"
      className="fixed inset-0 z-[100] flex items-center justify-center bg-black/50 p-4"
    >
      <div className="w-full max-w-md rounded-xl border border-amber-300 bg-white p-6 shadow-2xl dark:bg-zinc-900">
        <h2 className="text-lg font-semibold text-amber-700 dark:text-amber-400">
          เซสชันกำลังจะหมดเวลา
        </h2>
        <p className="mt-2 text-sm text-muted-foreground">
          คุณไม่ได้ทำกิจกรรมมาสักพัก เซสชันจะหมดอายุในอีก{" "}
          <strong>
            {minutes}:{seconds.toString().padStart(2, "0")}
          </strong>{" "}
          นาที คุณต้องการขยายเวลาหรือไม่?
        </p>
        <div className="mt-5 flex justify-end gap-2">
          <button
            type="button"
            onClick={triggerLogout}
            className="rounded-lg border border-input bg-background px-4 py-2 text-sm font-medium hover:bg-muted"
          >
            ออกจากระบบ
          </button>
          <button
            type="button"
            onClick={extendSession}
            className="rounded-lg bg-amber-600 px-4 py-2 text-sm font-semibold text-white hover:bg-amber-700"
          >
            ขยายเวลา
          </button>
        </div>
      </div>
    </div>
  );
}
