"use client";

import { useEffect } from "react";

export default function GlobalError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  useEffect(() => {
    // Log critical error to error tracking service
    console.error("[Global Error Boundary]", error);
    
    // Integrate with error tracking if available
    if (typeof window !== "undefined" && (window as any).errorTracker) {
      (window as any).errorTracker.captureError(error, { level: "critical" });
    }
  }, [error]);

  return (
    <html lang="th">
      <body className="flex min-h-screen items-center justify-center bg-background p-4">
        <div className="max-w-md rounded-lg border border-destructive/50 bg-destructive/10 p-6 text-center">
          <h2 className="mb-2 text-2xl font-bold text-destructive">
            เกิดข้อผิดพลาดร้ายแรง
          </h2>
          <p className="mb-4 text-muted-foreground">
            {error.message || "มีบางอย่างผิดพลาดในระบบ กรุณาติดต่อผู้ดูแล"}
          </p>
          <button
            onClick={reset}
            className="rounded-md bg-primary px-4 py-2 text-primary-foreground hover:bg-primary/90"
          >
            ลองอีกครั้ง
          </button>
        </div>
      </body>
    </html>
  );
}
