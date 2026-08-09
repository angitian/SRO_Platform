"use client";

import { useEffect, useState, ReactNode } from "react";
import { usePathname, useRouter } from "next/navigation";
import { postgresApi } from "@/lib/api";
import { Loader2 } from "lucide-react";

interface ProfileGuardProps {
  children: ReactNode;
}

export function ProfileGuard({ children }: ProfileGuardProps) {
  const router = useRouter();
  const pathname = usePathname();
  const [checking, setChecking] = useState(true);

  useEffect(() => {
    // If already on profile page, bypass redirection check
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
          setChecking(false);
        } else {
          setChecking(false);
          router.replace("/plugins/kru/profile?required=true");
        }
      } catch (err) {
        console.warn("ProfileGuard check failed or user profile incomplete:", err);
        if (!isMounted) return;
        setChecking(false);
        router.replace("/plugins/kru/profile?required=true");
      }
    };

    checkProfile();

    return () => {
      isMounted = false;
    };
  }, [pathname, router]);

  // Show a full-height centered loading spinner while checking on non-profile pages
  if (checking && pathname !== "/plugins/kru/profile") {
    return (
      <div className="min-h-screen flex flex-col items-center justify-center bg-slate-50 text-slate-600 gap-3">
        <Loader2 className="w-8 h-8 animate-spin text-indigo-600" />
        <p className="text-sm font-medium">กำลังตรวจสอบข้อมูลประวัติผู้ใช้งาน...</p>
      </div>
    );
  }

  return <>{children}</>;
}

export default ProfileGuard;
