"use client";

import { Users, Loader2 } from "lucide-react";
import { SrcBadge } from "../../shared";

interface RemediationGroup {
  lo: string;
  title: string;
  bloomLevel: string;
  studentCount: number;
  students: string[];
}

interface RemediationGroupsProps {
  groups: RemediationGroup[];
  loading: boolean;
}

export function RemediationGroups({ groups, loading }: RemediationGroupsProps) {
  return (
    <div className="bg-card border border-border rounded-2xl p-5 shadow-sm">
      <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
        <div>
          <p className="text-sm font-bold text-foreground">🔄 จัดกลุ่มซ่อมเสริมอัตโนมัติ (Dynamic Remediation Groups)</p>
          <p className="text-xs text-muted-foreground mt-0.5">WHERE percentage &lt; 60 GROUP BY learning_objective_id</p>
        </div>
        <SrcBadge type="db" />
      </div>
      {loading ? (
        <div className="flex items-center justify-center h-20 text-muted-foreground text-sm">
          <Loader2 className="w-4 h-4 animate-spin inline mr-2" /> กำลังโหลด...
        </div>
      ) : groups.length === 0 ? (
        <div className="flex items-center justify-center h-20 text-muted-foreground text-sm">ไม่มีนักเรียนที่ต้องซ่อมเสริม</div>
      ) : (
        <div className="space-y-3">
          {groups.map((group) => (
            <div key={group.lo} className="border border-border/50 rounded-xl p-4 hover:border-indigo-200 dark:hover:border-indigo-700 transition-colors">
              <div className="flex items-start justify-between mb-2 flex-wrap gap-2">
                <div>
                  <span className="font-bold text-indigo-700 dark:text-indigo-400 text-sm mr-2">{group.lo}</span>
                  <span className="text-sm text-foreground">{group.title}</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-xs bg-muted text-muted-foreground px-2 py-0.5 rounded-full">{group.bloomLevel}</span>
                  <span className="text-xs bg-red-100 dark:bg-red-950/60 text-red-700 dark:text-red-300 px-2 py-0.5 rounded-full font-bold flex items-center gap-1">
                    <Users className="w-3 h-3" />{group.studentCount} คน
                  </span>
                </div>
              </div>
              <div className="flex flex-wrap gap-1.5 mt-2">
                {group.students.map((sid) => (
                  <span key={sid} className="text-xs bg-indigo-50 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300 px-2 py-0.5 rounded-full font-mono">{sid}</span>
                ))}
                {group.studentCount > group.students.length && (
                  <span className="text-xs text-muted-foreground">+{group.studentCount - group.students.length} เพิ่มเติม</span>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
