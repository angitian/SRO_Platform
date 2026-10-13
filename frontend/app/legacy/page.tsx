import { Suspense } from "react";
import WorkspaceSelectorClient from "../workspace-selector-client";

/**
 * ระบบเดิม (dual-path ตาม ux-ui-v2 §7.3) — workspace cards KRU/PAPER/SMS +
 * Core Features เดิม ย้ายมาอยู่ที่นี่ หลัง login role admin จะไปที่หน้านี้
 * ฟังก์ชันเดิมยังเข้าได้ครบจนกว่า adoption ระบบใหม่ครบ
 */
export default function LegacyPage() {
  return (
    <Suspense fallback={<div className="p-6 text-center">Loading workspace...</div>}>
      <div className="p-6">
        <div className="mb-6 flex items-center justify-between">
          <div>
            <h1 className="text-xl font-bold text-slate-800">ระบบเดิม / Legacy Workspaces</h1>
            <p className="text-sm text-slate-500">
              เข้าถึง plugin workspace และฟีเจอร์หลักแบบเดิม (เปลี่ยนผ่านช่วง dual-path)
            </p>
          </div>
        </div>
        <WorkspaceSelectorClient />
      </div>
    </Suspense>
  );
}
