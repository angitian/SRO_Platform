"use client";

export type RiskLevel = "normal" | "watch" | "risk";

export function RiskBadge({ level }: { level: RiskLevel }) {
  if (level === "normal") return <span className="bg-green-100 text-green-700 px-2 py-0.5 rounded-full text-xs font-bold">🟢 ปกติ</span>;
  if (level === "watch") return <span className="bg-yellow-100 text-yellow-700 px-2 py-0.5 rounded-full text-xs font-bold">🟡 เฝ้าระวัง</span>;
  return <span className="bg-red-100 text-red-700 px-2 py-0.5 rounded-full text-xs font-bold">🔴 เสี่ยงสูง</span>;
}
