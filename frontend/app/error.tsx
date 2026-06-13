"use client";

import { useEffect } from "react";

export default function Error({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  useEffect(() => {
    // Log error to error tracking service
    console.error("[Error Boundary]", error);
    
    // Integrate with error tracking if available
    if (typeof window !== "undefined" && (window as any).errorTracker) {
      (window as any).errorTracker.captureError(error);
    }
  }, [error]);

  return (
    <div className="flex min-h-screen items-center justify-center p-4">
      <div className="max-w-md rounded-lg border border-destructive/50 bg-destructive/10 p-6 text-center">
        <h2 className="mb-2 text-2xl font-bold text-destructive">
          เกิดข้อผิดพลาด
        </h2>
        <p className="mb-4 text-muted-foreground">
          {error.message || "มีบางอย่างผิดพลาด กรุณาลองอีกครั้ง"}
        </p>
        <button
          onClick={reset}
          className="rounded-md bg-primary px-4 py-2 text-primary-foreground hover:bg-primary/90"
        >
          ลองอีกครั้ง
        </button>
      </div>
    </div>
  );
}
