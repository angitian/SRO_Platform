"use client";

/**
 * AppShell — layout wrapper หลัก (Sidebar + AppHeader + main + footer).
 * เดิมอยู่ใน app-shell.tsx — แยก AppHeader ออก และใช้ Sidebar 4 กลุ่มใหม่.
 */
import { useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { Menu, X } from "lucide-react";
import { isAuthenticated, getUser } from "@/lib/auth";
import { useAuthStore } from "@/lib/store/auth-store";
import { useFontSize } from "@/lib/accessibility/font-size-provider";
import { useUIStore } from "@/lib/store/ui-store";
import { Sidebar } from "./Sidebar";
import { AppHeader } from "./AppHeader";
import { Footer } from "./footer";

const PUBLIC_ROUTES = ["/login", "/register"];
// Public schedule viewer (/s/{token}) — no login required; gated by the
// unguessable share token (ADR-0023), not by the session.
const PUBLIC_PREFIXES = ["/s/"];

/**
 * Immersive full-screen routes: the global sidebar/header/footer are hidden
 * and the page renders its own chrome (e.g. Timetable Studio — its left rail
 * is timetable-specific and only a back-to-menu button remains, maximizing
 * screen space for the schedule grid).
 */
const FULLSCREEN_PREFIXES = [
  "/plugins/kru/timetable/workspace",
  "/plugins/kru/staff",
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const isPublic = PUBLIC_ROUTES.includes(pathname) || PUBLIC_PREFIXES.some((p) => pathname.startsWith(p));
  const isFullscreen = FULLSCREEN_PREFIXES.some((p) => pathname.startsWith(p));
  const { systemScaleValue } = useFontSize();
  const setActivePlugin = useUIStore((s) => s.setActivePlugin);
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false);

  // The dashboard (home "/") always shows the home-mode sidebar (Plugin
  // Workspaces + Workspace Selector). activePlugin is only reset at login —
  // clicking a workspace card leaves it set, which would keep the sidebar in
  // plugin mode even back on the home page (no way to reach the workspace
  // selector). Reset it whenever we land on "/".
  useEffect(() => {
    if (pathname === "/") setActivePlugin(null);
  }, [pathname, setActivePlugin]);

  // Keep the zustand auth store in sync with the cached localStorage user.
  // Login/register flows hydrate the store directly, but on a page reload the
  // persisted store may be empty while `sro_user` is still in localStorage.
  // Without this, role-gated UI (e.g. the sidebar "Administration" section)
  // never renders until the next full login. We refresh from /auth/me so the
  // role is authoritative (in case it changed server-side) and fall back to
  // the cached profile if the network call fails.
  const storeUser = useAuthStore((s) => s.user);
  useEffect(() => {
    if (isPublic) return;
    if (storeUser) return; // already populated
    if (!isAuthenticated()) return;

    // Optimistically hydrate from localStorage so the UI renders immediately,
    // then refresh from the backend for an authoritative role.
    const cached = getUser();
    if (cached) {
      useAuthStore.setState({
        user: cached as any,
        isAuthenticated: true,
        isLoading: false,
        error: null,
      });
    }
    useAuthStore.getState().refreshUser().catch(() => {
      // Network/auth failure — leave the cached profile in place; the API
      // client's 401 interceptor will redirect to /login if needed.
    });
  }, [isPublic, storeUser]);

  useEffect(() => {
    if (!isPublic && !isAuthenticated()) {
      router.replace("/login");
    }
  }, [isPublic, router]);

  // Close mobile sidebar on route change
  useEffect(() => {
    setMobileSidebarOpen(false);
  }, [pathname]);

  if (isPublic) {
    return <>{children}</>;
  }

  // Full-screen workspaces render their own chrome (no global sidebar/header).
  if (isFullscreen) {
    return <>{children}</>;
  }

  return (
    <div
      className="flex h-screen overflow-hidden bg-muted/30"
      style={{ "--text-scale": systemScaleValue } as React.CSSProperties}
    >
      {/* Desktop sidebar — always visible on md+ */}
      <div className="hidden md:flex">
        <Sidebar />
      </div>

      {/* Mobile sidebar drawer — overlay on < md */}
      {mobileSidebarOpen && (
        <>
          <div
            className="fixed inset-0 bg-black/50 z-40 md:hidden"
            onClick={() => setMobileSidebarOpen(false)}
            aria-hidden="true"
          />
          <div
            className="fixed inset-y-0 left-0 z-50 md:hidden"
            role="dialog"
            aria-modal="true"
            aria-label="เมนูนำทาง"
          >
            <div className="relative h-full">
              <Sidebar />
              <button
                onClick={() => setMobileSidebarOpen(false)}
                className="absolute top-2 right-2 z-10 rounded-lg p-1.5 bg-background border border-border text-muted-foreground hover:text-foreground"
                aria-label="ปิดเมนู"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
          </div>
        </>
      )}

      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        {/* Mobile menu button — visible only on < md */}
        <div className="md:hidden flex items-center gap-2 px-4 py-2 border-b border-border bg-background">
          <button
            onClick={() => setMobileSidebarOpen(true)}
            className="rounded-lg p-2 hover:bg-accent text-foreground"
            aria-label="เปิดเมนูนำทาง"
          >
            <Menu className="h-5 w-5" />
          </button>
          <span className="text-sm font-medium text-foreground">SRO Platform</span>
        </div>
        <AppHeader />
        <main className="flex-1 min-h-0 overflow-y-auto p-4 md:p-6">{children}</main>
        <Footer />
      </div>
    </div>
  );
}
