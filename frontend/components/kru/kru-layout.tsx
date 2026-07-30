"use client";

import { ReactNode } from "react";

interface KruLayoutProps {
  children: ReactNode;
}

export function KruLayout({ children }: KruLayoutProps) {
  return (
    <div className="min-h-screen bg-background text-foreground transition-colors duration-200">
      {children}
    </div>
  );
}
