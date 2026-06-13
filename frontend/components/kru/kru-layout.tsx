"use client";

import { ReactNode } from "react";

interface KruLayoutProps {
  children: ReactNode;
}

export function KruLayout({ children }: KruLayoutProps) {
  return (
    <div className="h-screen bg-slate-50">
      {children}
    </div>
  );
}
