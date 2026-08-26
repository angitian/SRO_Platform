"use client";

import { useEffect, useState, ReactNode } from "react";
import { usePathname, useRouter } from "next/navigation";
import { postgresApi } from "@/lib/api";
import { Loader2 } from "lucide-react";
import { FirstRunWizard } from "./first-run-wizard";

interface ProfileGuardProps {
  children: ReactNode;
}

/**
 * ProfileGuard — checks whether the teacher has completed first-run setup.
 *
 * UX behavior (R2 of the UX improvement plan):
 *   - If profile is complete → render children normally.
 *   - If profile is incomplete → render children (so the app is usable in
 *     anonymized-only mode) BUT show the FirstRunWizard as a modal overlay.
 *     The user can skip any step; skipped steps leave student names locked 🔒
 *     until they complete setup later from the profile page.
 *   - On the profile page itself, the wizard is not auto-shown (the profile
 *     page has its own form). The user can still launch it manually.
 *
 * This replaces the old behavior of hard-redirecting to /plugins/kru/profile?required=true,
 * which blocked all access until SMIS 10-digit school ID was entered.
 */
export function ProfileGuard({ children }: ProfileGuardProps) {
  const router = useRouter();
  const pathname = usePathname();
  const [checking, setChecking] = useState(true);
  const [profileComplete, setProfileComplete] = useState(true);
  const [wizardDismissed, setWizardDismissed] = useState(false);

  useEffect(() => {
    // Don't auto-show wizard on the profile page itself — it has its own form
    if (pathname === "/plugins/kru/profile") {
      setChecking(false);
      return;
    }

    let isMounted = true;

    const checkProfile = async () => {
      try {
        const res = await postgresApi.get("/teacher-profile/me");
        if (!isMounted) return;

        if (res.data && res.data.is_profile_completed) {
          setProfileComplete(true);
        } else {
          setProfileComplete(false);
        }
      } catch (err) {
        // Backend unreachable or no profile yet — show wizard
        if (!isMounted) return;
        setProfileComplete(false);
      } finally {
        if (isMounted) setChecking(false);
      }
    };

    checkProfile();

    return () => {
      isMounted = false;
    };
  }, [pathname]);

  // Show a loading spinner while checking on non-profile pages
  if (checking && pathname !== "/plugins/kru/profile") {
    return (
      <div className="min-h-screen flex flex-col items-center justify-center bg-slate-50 dark:bg-slate-900 text-slate-600 dark:text-slate-300 gap-3">
        <Loader2 className="w-8 h-8 animate-spin text-indigo-600" />
        <p className="text-sm font-medium">กำลังตรวจสอบข้อมูลประวัติผู้ใช้งาน...</p>
      </div>
    );
  }

  // Render children always — the app is usable in anonymized-only mode.
  // If profile is incomplete and the user hasn't dismissed the wizard, show it.
  const showWizard =
    !profileComplete && !wizardDismissed && pathname !== "/plugins/kru/profile";

  return (
    <>
      {children}
      {showWizard && (
        <FirstRunWizard
          onClose={() => {
            setWizardDismissed(true);
            // Soft-refresh profile state so the wizard doesn't reappear
            setProfileComplete(true);
          }}
        />
      )}
    </>
  );
}

export default ProfileGuard;
