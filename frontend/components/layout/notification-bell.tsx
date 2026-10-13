"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Bell, CheckCheck } from "lucide-react";
import { cn } from "@/lib/utils";
import { kruApi } from "@/lib/kru-api";
import { NotificationItem, NOTIF_TYPE_LABELS } from "@/types/notification";

/**
 * Notification bell hub (Phase 3 — in-app).
 * Polls unread-count every 30s; dropdown lists latest 20 with mark-read.
 * Replaces the legacy in-memory NotificationSystem for server-backed notes.
 */
export function NotificationBell() {
  const [unread, setUnread] = useState(0);
  const [items, setItems] = useState<NotificationItem[]>([]);
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const boxRef = useRef<HTMLDivElement>(null);

  const refresh = useCallback(async () => {
    try {
      const res = await kruApi.getNotificationUnreadCount();
      setUnread(res.data?.count ?? 0);
    } catch {
      /* backend unreachable — keep last value */
    }
  }, []);

  const loadItems = useCallback(async () => {
    setLoading(true);
    try {
      const res = await kruApi.getNotifications({ limit: 20 });
      setItems(res.data ?? []);
      await refresh();
    } finally {
      setLoading(false);
    }
  }, [refresh]);

  useEffect(() => {
    refresh();
    const timer = setInterval(refresh, 30_000);
    return () => clearInterval(timer);
  }, [refresh]);

  // close on outside click
  useEffect(() => {
    const onClick = (e: MouseEvent) => {
      if (boxRef.current && !boxRef.current.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", onClick);
    return () => document.removeEventListener("mousedown", onClick);
  }, []);

  const toggle = async () => {
    setOpen((v) => !v);
    if (!open) await loadItems();
  };

  const markRead = async (id: string) => {
    try {
      await kruApi.markNotificationRead(id);
      setItems((prev) => prev.map((n) => (n.id === id ? { ...n, read: true } : n)));
      await refresh();
    } catch {
      /* non-fatal */
    }
  };

  const markAll = async () => {
    try {
      await kruApi.markAllNotificationsRead();
      setItems((prev) => prev.map((n) => ({ ...n, read: true })));
      setUnread(0);
    } catch {
      /* non-fatal */
    }
  };

  return (
    <div className="relative" ref={boxRef}>
      <button
        onClick={toggle}
        className="relative rounded-full p-2 text-slate-500 hover:bg-slate-100 hover:text-slate-700"
        aria-label="การแจ้งเตือน"
      >
        <Bell className="h-5 w-5" />
        {unread > 0 && (
          <span className="absolute right-0.5 top-0.5 flex h-4 min-w-4 items-center justify-center rounded-full bg-red-500 px-1 text-[10px] font-bold text-white">
            {unread > 99 ? "99+" : unread}
          </span>
        )}
      </button>

      {open && (
        <div className="absolute right-0 top-11 z-50 w-80 rounded-lg border border-slate-200 bg-white shadow-lg">
          <div className="flex items-center justify-between border-b px-3 py-2">
            <span className="text-sm font-medium text-slate-700">การแจ้งเตือน</span>
            {items.some((n) => !n.read) && (
              <button className="flex items-center gap-1 text-xs text-blue-600 hover:underline" onClick={markAll}>
                <CheckCheck className="h-3.5 w-3.5" /> อ่านทั้งหมด
              </button>
            )}
          </div>
          <div className="max-h-96 overflow-y-auto">
            {items.length === 0 && (
              <p className="p-4 text-center text-sm text-slate-400">
                {loading ? "กำลังโหลด..." : "ไม่มีการแจ้งเตือน"}
              </p>
            )}
            {items.map((n) => (
              <button
                key={n.id}
                onClick={() => markRead(n.id)}
                className={cn(
                  "block w-full border-b px-3 py-2 text-left hover:bg-slate-50",
                  !n.read && "bg-blue-50/60"
                )}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className={cn("truncate text-sm", n.read ? "text-slate-500" : "font-medium text-slate-800")}>
                    {n.title}
                  </span>
                  <span className="shrink-0 rounded bg-slate-100 px-1 text-[9px] text-slate-500">
                    {NOTIF_TYPE_LABELS[n.type] ?? n.type}
                  </span>
                </div>
                {n.body && <div className="mt-0.5 line-clamp-2 text-xs text-slate-500">{n.body}</div>}
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
