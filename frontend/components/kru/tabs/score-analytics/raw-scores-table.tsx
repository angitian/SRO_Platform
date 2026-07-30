"use client";

import { cn } from "@/lib/utils";

interface RawScoresTableProps {
  records: any[];
  studentNameMap: Record<string, string>;
  showStudentNames: boolean;
}

export function RawScoresTable({ records, studentNameMap, showStudentNames }: RawScoresTableProps) {
  if (!records || records.length === 0) return null;

  return (
    <div className="bg-card border border-border rounded-2xl p-5 shadow-sm space-y-4">
      <h3 className="text-sm font-bold text-foreground">ผลคะแนนสอบรายบุคคล</h3>
      <div className="overflow-x-auto max-h-[300px] overflow-y-auto">
        <table className="w-full text-xs">
          <thead className="sticky top-0 bg-muted/50 z-10">
            <tr>
              <th className="text-left px-3 py-2.5 font-semibold text-muted-foreground">
                {showStudentNames ? "ชื่อ-นามสกุล / รหัสนักเรียน" : "รหัสนักเรียน (Anonymized ID)"}
              </th>
              <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground">คะแนนที่ได้</th>
              <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground">คะแนนเต็ม</th>
              <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground">ร้อยละ (%)</th>
            </tr>
          </thead>
          <tbody>
            {records.map((r: any, i: number) => {
              const realName = studentNameMap[r.anonymized_id];
              const hasRealName = Boolean(realName);
              return (
                <tr key={i} className="border-t border-border/50 hover:bg-muted/30">
                  <td className="px-3 py-2.5 text-foreground font-medium">
                    {showStudentNames && hasRealName ? (
                      <div className="flex flex-col">
                        <span className="font-bold text-foreground">{realName}</span>
                        <span className="text-xxs text-muted-foreground font-mono">{r.anonymized_id}</span>
                      </div>
                    ) : (
                      <span className="text-muted-foreground font-mono">{r.anonymized_id || "-"}</span>
                    )}
                  </td>
                  <td className="text-center px-3 py-2.5 text-foreground font-semibold">{r.total_score ?? "-"}</td>
                  <td className="text-center px-3 py-2.5 text-muted-foreground">{r.max_score ?? "-"}</td>
                  <td className="text-center px-3 py-2.5">
                    <span className={cn(
                      "px-2 py-0.5 rounded-full font-bold",
                      ((r.total_score / r.max_score) * 100) >= 80 ? "bg-emerald-50 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300" :
                      ((r.total_score / r.max_score) * 100) >= 60 ? "bg-amber-50 dark:bg-amber-950/60 text-amber-700 dark:text-amber-300" : "bg-red-50 dark:bg-red-950/60 text-red-700 dark:text-red-300"
                    )}>
                      {r.max_score > 0 ? ((r.total_score / r.max_score) * 100).toFixed(0) : "-"}%
                    </span>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
