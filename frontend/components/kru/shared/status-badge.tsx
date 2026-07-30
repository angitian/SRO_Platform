"use client";

export type StatusBadgeStatus = "pass" | "warn" | "fail";

export function StatusBadge({ status }: { status: StatusBadgeStatus }) {
  if (status === "pass") return <span className="bg-green-100 text-green-700 px-2 py-0.5 rounded-full text-xs font-bold">✓ ผ่าน</span>;
  if (status === "warn") return <span className="bg-yellow-100 text-yellow-700 px-2 py-0.5 rounded-full text-xs font-bold">⚠️ ต่ำ</span>;
  return <span className="bg-red-100 text-red-700 px-2 py-0.5 rounded-full text-xs font-bold">✗ ไม่ผ่าน</span>;
}
