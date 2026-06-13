"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";

export default function PluginsPage() {
  const router = useRouter();

  useEffect(() => {
    // Redirect to root page which shows plugin selection
    router.replace("/");
  }, [router]);

  return (
    <div className="min-h-screen flex items-center justify-center">
      <div className="text-center">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent mx-auto mb-4" />
        <p className="text-muted-foreground">Redirecting to plugin selection...</p>
      </div>
    </div>
  );
}
