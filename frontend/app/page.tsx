import { Suspense } from "react";
import { RoleDashboard } from "@/components/home/role-dashboard";

export default function HomePage() {
  return (
    <Suspense fallback={<div className="p-6 text-center">กำลังโหลดภาพรวม...</div>}>
      <RoleDashboard />
    </Suspense>
  );
}
