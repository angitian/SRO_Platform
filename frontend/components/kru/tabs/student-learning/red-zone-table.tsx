"use client";

import { Loader2 } from "lucide-react";
import { SrcBadge } from "../../shared";

interface RedZoneRow {
  classroom: string;
  normal: number;
  watch: number;
  risk: number;
  total: number;
}

interface RedZoneTableProps {
  rows: RedZoneRow[];
  loading: boolean;
}

export function RedZoneTable({ rows, loading }: RedZoneTableProps) {
  return (
    <div className="bg-card border border-border rounded-2xl p-5 shadow-sm">
      <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
        <div>
          <p className="text-sm font-bold text-foreground">🚦 สรุปนักเรียนกลุ่มเสี่ยงรายห้องเรียน (Red Zone Aggregate)</p>
          <p className="text-xs text-muted-foreground mt-0.5">student_performances GROUP BY classroom · performance buckets</p>
        </div>
        <SrcBadge type="db" />
      </div>
      {loading ? (
        <div className="flex items-center justify-center h-20 text-muted-foreground text-sm">
          <Loader2 className="w-4 h-4 animate-spin inline mr-2" /> กำลังโหลด...
        </div>
      ) : rows.length === 0 ? (
        <div className="flex items-center justify-center h-20 text-muted-foreground text-sm">ไม่มีข้อมูลนักเรียนกลุ่มเสี่ยง</div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-muted/50">
                <th className="text-left px-3 py-2.5 font-semibold text-muted-foreground text-xs">ห้องเรียน</th>
                <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs">🟢 ปกติ</th>
                <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs">🟡 เฝ้าระวัง</th>
                <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs">🔴 เสี่ยงสูง</th>
                <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs">รวม</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.classroom} className="border-t border-border/50 hover:bg-muted/30 transition-colors">
                  <td className="px-3 py-2.5 font-semibold text-foreground">{row.classroom}</td>
                  <td className="px-3 py-2.5 text-center font-semibold text-emerald-700 dark:text-emerald-400">{row.normal}</td>
                  <td className="px-3 py-2.5 text-center font-semibold text-amber-700 dark:text-amber-400">{row.watch}</td>
                  <td className="px-3 py-2.5 text-center font-semibold text-red-700 dark:text-red-400">{row.risk}</td>
                  <td className="px-3 py-2.5 text-center text-muted-foreground">{row.total}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
