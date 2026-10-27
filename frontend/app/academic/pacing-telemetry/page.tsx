import { Suspense } from "react";
import { PacingTelemetryPage } from "@/components/academic/pacing-telemetry-page";

export default function PacingTelemetryRoute() {
  return (
    <Suspense fallback={<div className="p-6 text-center">กำลังโหลด pacing...</div>}>
      <PacingTelemetryPage />
    </Suspense>
  );
}
