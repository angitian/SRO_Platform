import { Suspense } from "react";
import { AppDirectoryGrid } from "@/components/app-directory/AppDirectoryGrid";

export default function AppsPage() {
  return (
    <Suspense fallback={<div className="p-6 text-center">กำลังโหลดคลังแอป...</div>}>
      <AppDirectoryGrid />
    </Suspense>
  );
}
