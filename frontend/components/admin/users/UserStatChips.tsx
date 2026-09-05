"use client";

import { Users, UserCheck, UserX, Shield } from "lucide-react";

interface UserStatChipsProps {
  users: Array<{ role: string; is_active: boolean }>;
}

const ROLE_LABELS: Record<string, string> = {
  admin: "ผู้ดูแลระบบ",
  school_admin: "ผู้ดูแลโรงเรียน",
  teacher: "ครู",
  viewer: "ผู้ชม",
};

/** Stat chips above the users table: total / active / inactive / by-role. */
export function UserStatChips({ users }: UserStatChipsProps) {
  const total = users.length;
  const active = users.filter((u) => u.is_active).length;
  const inactive = total - active;
  const byRole = users.reduce<Record<string, number>>((acc, u) => {
    acc[u.role] = (acc[u.role] ?? 0) + 1;
    return acc;
  }, {});

  return (
    <div className="flex flex-wrap gap-2">
      <Chip icon={Users} label="ทั้งหมด" value={total} color="text-indigo-600" />
      <Chip icon={UserCheck} label="Active" value={active} color="text-emerald-600" />
      {inactive > 0 && (
        <Chip icon={UserX} label="Inactive" value={inactive} color="text-amber-600" />
      )}
      {Object.entries(byRole).map(([role, count]) => (
        <Chip
          key={role}
          icon={Shield}
          label={ROLE_LABELS[role] ?? role}
          value={count}
          color="text-sky-600"
        />
      ))}
    </div>
  );
}

function Chip({
  icon: Icon,
  label,
  value,
  color,
}: {
  icon: React.ComponentType<{ className?: string }>;
  label: string;
  value: number;
  color: string;
}) {
  return (
    <div className="inline-flex items-center gap-2 bg-card border border-border rounded-full px-3 py-1.5 text-sm">
      <Icon className={`w-3.5 h-3.5 ${color}`} aria-hidden />
      <span className="text-muted-foreground">{label}</span>
      <span className="font-bold text-foreground tabular-nums">{value.toLocaleString("th-TH")}</span>
    </div>
  );
}
