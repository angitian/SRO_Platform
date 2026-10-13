"use client";

import { useState, useEffect } from "react";
import { usePathname, useRouter } from "next/navigation";
import Link from "next/link";
import { Sidebar } from "./sidebar";
import { Footer } from "./footer";
import { NotificationBell } from "./notification-bell";
import { Button } from "@/components/ui/button";
import {
  Moon,
  Sun,
  User,
  ChevronDown,
  LogOut,
  Settings,
  Shield,
  Menu,
  X,
} from "lucide-react";
import { isAuthenticated, getUser, clearAuthData } from "@/lib/auth";
import { postgresApi } from "@/lib/api";
import { useAuthStore } from "@/lib/store/auth-store";
import { useFontSize } from "@/lib/accessibility/font-size-provider";
import { useUIStore } from "@/lib/store/ui-store";
import { useLocale } from "@/lib/i18n/locale-provider";
import { localeNames } from "@/lib/i18n/config";

const PUBLIC_ROUTES = ["/login", "/register"];

const PAGE_TITLES: Record<string, string> = {
  "/": "ภาพรวมวันนี้",
  "/dashboard": "Dashboard",
  "/upload": "Upload Documents",
  "/analysis": "Analysis",
  "/agents": "Agents",
  "/settings": "Settings",
  "/documents": "Documents",
  "/plugins/kru": "KRU Platform — ระบบวิเคราะห์การเรียนรู้",
  "/plugins/paper": "PAPER Plugin — ระบบวิเคราะห์งานวิจัย",
  "/admin/users": "จัดการผู้ใช้",
  "/admin/rbac-management": "ระบบจัดการสิทธิ์ (RBAC)",
  "/admin/curriculum-import": "นำเข้าหลักสูตร",
  "/admin/usage": "การใช้งานและ Log",
  "/admin/health": "System Health",
  "/admin/key-management": "Key Management",
};

function getBreadcrumbs(pathname: string) {
  const parts = pathname.split("/").filter(Boolean);
  const breadcrumbs = [];

  for (let i = 0; i < parts.length; i++) {
    const part = parts[i];
    if (!part) continue;
    
    const href = "/" + parts.slice(0, i + 1).join("/");
    
    // Skip /plugins intermediate route since it redirects to root
    if (href === "/plugins" && parts.length > 1) {
      continue;
    }
    
    // Special handling for plugin dashboard pages
    if (href === "/plugins/kru" || href === "/plugins/paper") {
      // Add Plugins as a parent breadcrumb
      breadcrumbs.push({
        label: "Plugins",
        href: "/",
      });
    }
    
    breadcrumbs.push({
      label: part.charAt(0).toUpperCase() + part.slice(1),
      href: href,
    });
  }
  
  return breadcrumbs;
}

function AppHeader() {
  const { systemScale, setSystemScale, contentScale, setContentScale } = useFontSize();
  const [fontMenuOpen, setFontMenuOpen] = useState(false);
  const { theme: storedTheme, setTheme: setStoredTheme } = useUIStore();
  const { locale, setLocale } = useLocale();
  const [userMenuOpen, setUserMenuOpen] = useState(false);
  const [userName, setUserName] = useState("User");
  const [showProfileAlert, setShowProfileAlert] = useState(false);
  const pathname = usePathname();
  const router = useRouter();
  const breadcrumbs = getBreadcrumbs(pathname);
  const pageTitle =
    PAGE_TITLES[pathname] ??
    breadcrumbs[breadcrumbs.length - 1]?.label ??
    "Dashboard";

  useEffect(() => {
    const u = getUser();
    if (u) {
      setUserName(u.full_name || u.username || "User");
    } else {
      setUserName("User");
    }
  }, [pathname]);

  useEffect(() => {
    if (PUBLIC_ROUTES.includes(pathname)) return;

    async function syncProfile() {
      const stored = localStorage.getItem('kru_teacher_profile');
      if (stored) {
        try {
          const profile = JSON.parse(stored);
          setShowProfileAlert(!profile.school_id || profile.school_id.trim() === '');
          return;
        } catch {
          // ignore
        }
      }
      
      // If not stored in localStorage, try fetching from backend
      try {
        const res = await postgresApi.get("/teacher-profile/me");
        if (res.data) {
          const fetchedProfile = {
            full_name: res.data.full_name || "",
            teacher_code: res.data.teacher_code || "",
            school_name: res.data.school_name || "",
            school_id: res.data.school_id || "",
            department: res.data.department || "",
            academic_rank: res.data.academic_rank || "",
          };
          localStorage.setItem('kru_teacher_profile', JSON.stringify(fetchedProfile));
          setShowProfileAlert(!fetchedProfile.school_id || fetchedProfile.school_id.trim() === '');
          return;
        }
      } catch (err) {
        console.error("Failed to sync teacher profile on mount:", err);
      }
      setShowProfileAlert(true);
    }
    syncProfile();
  }, [pathname]);

  useEffect(() => {
    const isDark = storedTheme === "dark" || (storedTheme === "system" && window.matchMedia("(prefers-color-scheme: dark)").matches);
    document.documentElement.classList.toggle("dark", isDark);
  }, [storedTheme]);

  const toggleTheme = () => {
    const isDark = document.documentElement.classList.contains("dark");
    setStoredTheme(isDark ? "light" : "dark");
  };

  return (
    <header className="sticky top-0 z-30 border-b bg-background px-6 py-3 flex items-center justify-between">
      {/* Breadcrumb + Title */}
      <div className="flex flex-col gap-0.5">
        <nav className="flex items-center gap-1 text-xs text-muted-foreground">
          <Link href="/" className="hover:text-foreground">
            Home
          </Link>
          {breadcrumbs.map((crumb, i) => (
            <span key={crumb.href} className="flex items-center gap-1">
              <span>/</span>
              <Link
                href={crumb.href}
                className={
                  i === breadcrumbs.length - 1
                    ? "text-foreground font-medium"
                    : "hover:text-foreground"
                }
              >
                {crumb.label}
              </Link>
            </span>
          ))}
        </nav>
        <h1 className="text-lg font-semibold leading-none">{pageTitle}</h1>
      </div>

      {/* Actions */}
      <div className="flex items-center gap-2">
        {/* Locale switcher — TH/EN toggle */}
        <Button
          variant="ghost"
          size="sm"
          onClick={() => setLocale(locale === "th" ? "en" : "th")}
          aria-label={`Switch to ${locale === "th" ? "English" : "Thai"}`}
          title={`สลับภาษา / Switch language`}
          className="text-xs font-medium text-muted-foreground hover:text-foreground"
        >
          {locale === "th" ? "ไทย" : "EN"}
        </Button>

        <NotificationBell />

        <Button
          variant="ghost"
          size="icon"
          onClick={toggleTheme}
          aria-label="Toggle theme"
        >
          {storedTheme === "dark" ? (
            <Sun className="h-4 w-4" />
          ) : (
            <Moon className="h-4 w-4" />
          )}
        </Button>

        {/* Accessibility Font Size Control */}
        <div className="relative">
          <Button
            variant="ghost"
            size="icon"
            onClick={() => setFontMenuOpen((v) => !v)}
            aria-label="ปรับขนาดตัวอักษร"
            title="ปรับขนาดตัวอักษร"
            className="flex items-center justify-center font-bold text-sm text-muted-foreground hover:text-foreground"
          >
            กA
          </Button>

          {fontMenuOpen && (
            <>
              <div
                className="fixed inset-0 z-40"
                onClick={() => setFontMenuOpen(false)}
              />
              <div className="absolute right-0 mt-2 w-72 bg-background border rounded-lg shadow-xl p-4 z-50 space-y-4">
                <div>
                  <h4 className="text-xs font-bold text-muted-foreground mb-2">
                    ขนาดเมนูและปุ่มกด (ระบบหลัก)
                  </h4>
                  <div className="grid grid-cols-3 gap-1 bg-muted p-0.5 rounded-md text-xs">
                    {(["normal", "large", "extra"] as const).map((level) => (
                      <button
                        key={level}
                        onClick={() => {
                          setSystemScale(level);
                          setFontMenuOpen(false);
                        }}
                        className={`py-1 rounded-sm transition-all font-medium ${
                          systemScale === level
                            ? "bg-background text-foreground shadow-sm font-semibold"
                            : "text-muted-foreground hover:text-foreground"
                        }`}
                      >
                        {level === "normal" && "ปกติ"}
                        {level === "large" && "ใหญ่"}
                        {level === "extra" && "ใหญ่พิเศษ"}
                      </button>
                    ))}
                  </div>
                </div>

                <div>
                  <h4 className="text-xs font-bold text-muted-foreground mb-2">
                    ขนาดเอกสารและผลสกัด (ข้อสอบ/แผนการสอน)
                  </h4>
                  <div className="grid grid-cols-3 gap-1 bg-muted p-0.5 rounded-md text-xs">
                    {(["normal", "large", "extra"] as const).map((level) => (
                      <button
                        key={level}
                        onClick={() => {
                          setContentScale(level);
                          setFontMenuOpen(false);
                        }}
                        className={`py-1 rounded-sm transition-all font-medium ${
                          contentScale === level
                            ? "bg-background text-foreground shadow-sm font-semibold"
                            : "text-muted-foreground hover:text-foreground"
                        }`}
                      >
                        {level === "normal" && "ปกติ"}
                        {level === "large" && "ใหญ่"}
                        {level === "extra" && "ใหญ่พิเศษ"}
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            </>
          )}
        </div>

        <div className="relative">
          <Button
            variant="outline"
            size="sm"
            onClick={() => setUserMenuOpen((v) => !v)}
            className="flex items-center gap-2"
          >
            <User className="h-4 w-4" />
            <span className="hidden sm:inline max-w-[120px] truncate">{userName}</span>
            <ChevronDown className="h-3 w-3" />
          </Button>
          {showProfileAlert && (
            <span className="absolute -top-1 -right-1 h-2 w-2 bg-red-500 rounded-full animate-pulse" />
          )}

          {userMenuOpen && (
            <>
              <div
                className="fixed inset-0 z-40"
                onClick={() => setUserMenuOpen(false)}
              />
              <div className="absolute right-0 mt-2 w-48 bg-background border rounded-md shadow-lg z-50">
                <div className="p-1">
                  <Link
                    href="/settings"
                    className="flex items-center gap-2 px-3 py-2 text-sm hover:bg-accent rounded-sm"
                    onClick={() => setUserMenuOpen(false)}
                  >
                    <Settings className="h-4 w-4" />
                    Settings
                  </Link>
                  <Link
                    href="/plugins/kru/profile"
                    className="flex items-center gap-2 px-3 py-2 text-sm hover:bg-accent rounded-sm"
                    onClick={() => setUserMenuOpen(false)}
                  >
                    <User className="h-4 w-4" />
                    <span>ประวัติส่วนตัวและการตั้งค่า</span>
                    {showProfileAlert && <span className="w-2 h-2 bg-red-500 rounded-full ml-2" />}
                  </Link>
                  <Link
                    href="/admin/key-management"
                    className="flex items-center gap-2 px-3 py-2 text-sm hover:bg-accent rounded-sm text-amber-600 hover:text-amber-700"
                    onClick={() => setUserMenuOpen(false)}
                  >
                    <Shield className="h-4 w-4" />
                    <span>🔐 จัดการ Encryption Keys</span>
                  </Link>
                  <button
                    className="flex w-full items-center gap-2 px-3 py-2 text-sm hover:bg-accent rounded-sm text-destructive"
                    onClick={() => {
                      setUserMenuOpen(false);
                      clearAuthData();
                      router.push("/login");
                    }}
                  >
                    <LogOut className="h-4 w-4" />
                    Logout
                  </button>
                </div>
              </div>
            </>
          )}
        </div>
      </div>
    </header>
  );
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const isPublic = PUBLIC_ROUTES.includes(pathname);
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
