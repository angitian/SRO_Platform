"use client";

import { ReactNode } from "react";
import { ProfileGuard } from "./profile-guard";

interface KruLayoutProps {
  children: ReactNode;
}

export function KruLayout({ children }: KruLayoutProps) {
  return (
    <div className="min-h-screen bg-background text-foreground transition-colors duration-200">
      <ProfileGuard>{children}</ProfileGuard>
    </div>
  );
}

export default KruLayout;
