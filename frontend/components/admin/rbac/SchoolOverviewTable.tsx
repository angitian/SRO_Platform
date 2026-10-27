"use client";

import { useState, useMemo } from "react";
import { AlertTriangle, ChevronRight, ArrowUp, ArrowDown, Pencil, ShieldCheck } from "lucide-react";
import { sortRows, toggleSortState, type SortState } from "@/lib/sort-utils";

type SortKey = "name" | "code" | "teacher_count" | "linked_user_count" | "admin_count";

interface SchoolItem {
  id: string;
  name: string;
  code: string;
  school_mode_enabled: boolean;
  teacher_count: number;
  linked_user_count: number;
  admin_count: number;
}

/**
 * School overview table — table card only (no header).
 *
 * The title "ภาพรวมโรงเรียน (N)" and the school search input live in the
 * parent (SchoolHierarchyPanel) on a single row, matching the /admin/users
 * density. This component renders only the table card with its body states
 * (loading / no-match / empty / table) and keeps the sortable,
 * keyboard-navigable rows. UNASSIGNED is pinned to the top when sort is
 * null or by name; otherwise it follows the active sort.
 */
export function SchoolOverviewTable({
  schools,
  loading,
  onSelectSchool,
  searchValue,
  onSearchChange,
  isSuperAdmin = false,
  onEditSchool,
  onManageAdmins,
}: {
  schools: SchoolItem[];
  loading: boolean;
  onSelectSchool: (s: SchoolItem) => void;
  searchValue: string;
  onSearchChange: (v: string) => void;
  isSuperAdmin?: boolean;
  onEditSchool?: (s: SchoolItem) => void;
  onManageAdmins?: (s: SchoolItem) => void;
}) {
  const [sortState, setSortState] = useState<SortState<SortKey>>({ key: null, dir: "asc" });

  const accessors = useMemo(
    () =>
      ({
        name: (s: SchoolItem) => s.name,
        code: (s: SchoolItem) => s.code,
        teacher_count: (s: SchoolItem) => s.teacher_count,
        linked_user_count: (s: SchoolItem) => s.linked_user_count,
        admin_count: (s: SchoolItem) => s.admin_count,
      }) as const,
    []
  );

  // When no sort is active, pin UNASSIGNED to the top then sort by name.
  // When sorting, apply the user's sort (UNASSIGNED follows the sort).
  const sorted = useMemo(() => {
    if (sortState.key === null) {
      return [...schools].sort((a, b) => {
        if (a.code === "UNASSIGNED") return -1;
        if (b.code === "UNASSIGNED") return 1;
        return a.name.localeCompare(b.name, "th");
      });
    }
    return sortRows(schools, sortState.key, sortState.dir, accessors);
  }, [schools, sortState, accessors]);

  const handleSort = (key: SortKey) => setSortState((p) => toggleSortState(p, key));
  const renderSortIcon = (key: SortKey) => {
    if (sortState.key !== key) return null;
    return sortState.dir === "asc"
      ? <ArrowUp className="w-3.5 h-3.5" aria-hidden />
      : <ArrowDown className="w-3.5 h-3.5" aria-hidden />;
  };
  const ariaSort = (key: SortKey): "ascending" | "descending" | "none" =>
    sortState.key === key ? (sortState.dir === "asc" ? "ascending" : "descending") : "none";

  const hasActiveSearch = searchValue.trim() !== "";

  return (
    <div className="bg-card rounded-xl shadow-sm border border-border overflow-hidden">
      {loading ? (
        <div className="p-8 text-center text-muted-foreground text-sm">
          กำลังโหลดข้อมูลโรงเรียน...
        </div>
      ) : hasActiveSearch && schools.length === 0 ? (
        <div className="p-8 text-center text-muted-foreground text-sm space-y-2">
          <p>ไม่พบโรงเรียนที่ตรงกับเงื่อนไขการค้นหา</p>
          <button
            type="button"
            onClick={() => onSearchChange("")}
            className="text-indigo-600 dark:text-indigo-400 hover:underline text-sm"
          >
            ล้างตัวค้นหา
          </button>
        </div>
      ) : schools.length === 0 ? (
        <div className="p-8 text-center text-muted-foreground text-sm">
          ยังไม่มีโรงเรียนในระบบ
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full table-fixed divide-y divide-slate-200 dark:divide-slate-800">
            <thead>
              <tr className="bg-slate-50 dark:bg-slate-900/50 text-xs font-semibold text-slate-500 uppercase tracking-wider">
                <th aria-sort={ariaSort("name")} className={`${isSuperAdmin ? "w-[26%]" : "w-[32%]"} px-4 py-3 text-left`}>
                  <button type="button" onClick={() => handleSort("name")}
                    className="inline-flex items-center gap-1 hover:text-slate-700 dark:hover:text-slate-300 transition-colors">
                    โรงเรียน
                    {renderSortIcon("name")}
                  </button>
                </th>
                <th aria-sort={ariaSort("code")} className={`${isSuperAdmin ? "w-[11%]" : "w-[14%]"} px-4 py-3 text-left`}>
                  <button type="button" onClick={() => handleSort("code")}
                    className="inline-flex items-center gap-1 hover:text-slate-700 dark:hover:text-slate-300 transition-colors">
                    รหัส
                    {renderSortIcon("code")}
                  </button>
                </th>
                <th className="w-[9%] px-4 py-3 text-left">โหมดโรงเรียน</th>
                <th aria-sort={ariaSort("teacher_count")} className="w-[8%] px-4 py-3 text-right">
                  <button type="button" onClick={() => handleSort("teacher_count")}
                    className="inline-flex items-center gap-1 hover:text-slate-700 dark:hover:text-slate-300 transition-colors">
                    ครู
                    {renderSortIcon("teacher_count")}
                  </button>
                </th>
                <th aria-sort={ariaSort("linked_user_count")} className="w-[9%] px-4 py-3 text-right">
                  <button type="button" onClick={() => handleSort("linked_user_count")}
                    className="inline-flex items-center gap-1 hover:text-slate-700 dark:hover:text-slate-300 transition-colors">
                    ผูก user
                    {renderSortIcon("linked_user_count")}
                  </button>
                </th>
                <th aria-sort={ariaSort("admin_count")} className="w-[8%] px-4 py-3 text-right">
                  <button type="button" onClick={() => handleSort("admin_count")}
                    className="inline-flex items-center gap-1 hover:text-slate-700 dark:hover:text-slate-300 transition-colors">
                    admin
                    {renderSortIcon("admin_count")}
                  </button>
                </th>
                <th className={`${isSuperAdmin ? "w-[6%]" : "w-[14%]"} px-4 py-3 text-right`}>ดูรายละเอียด</th>
                {isSuperAdmin && (
                  <th className="w-[23%] px-4 py-3 text-right">จัดการ</th>
                )}
              </tr>
            </thead>
            <tbody>
              {sorted.map((s) => {
                const isUnassigned = s.code === "UNASSIGNED";
                return (
                  <tr
                    key={s.id}
                    role="button"
                    tabIndex={0}
                    aria-label={`เปิดรายละเอียดโรงเรียน ${s.name}`}
                    className={`border-b border-slate-200 dark:border-slate-800 hover:bg-slate-50/80 dark:hover:bg-slate-800/50 cursor-pointer transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 focus-visible:ring-inset ${isUnassigned ? "bg-amber-50 dark:bg-amber-950/30" : ""}`}
                    onClick={() => onSelectSchool(s)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" || e.key === " ") {
                        e.preventDefault();
                        onSelectSchool(s);
                      }
                    }}
                  >
                    <td className="px-4 py-2 font-medium">
                      <div className="flex items-center gap-2">
                        <span className="truncate" title={s.name}>{s.name}</span>
                        {isUnassigned && (
                          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-amber-100 text-amber-900 dark:bg-amber-950 dark:text-amber-300 border border-amber-300 dark:border-amber-800 whitespace-nowrap">
                            <AlertTriangle className="w-3 h-3" aria-hidden />
                            ยังไม่ระบุโรงเรียน
                          </span>
                        )}
                      </div>
                    </td>
                    <td className="px-4 py-2 text-muted-foreground truncate" title={s.code}>{s.code}</td>
                    <td className="px-4 py-2">
                      <span className={`inline-flex items-center whitespace-nowrap px-2 py-1 rounded-full text-xs font-medium ${
                        s.school_mode_enabled
                          ? "bg-emerald-100 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300"
                          : "bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300"
                      }`}>
                        {s.school_mode_enabled ? "เปิด" : "ปิด"}
                      </span>
                    </td>
                    <td className="px-4 py-2 text-right tabular-nums">{s.teacher_count}</td>
                    <td className="px-4 py-2 text-right tabular-nums">{s.linked_user_count}</td>
                    <td className="px-4 py-2 text-right tabular-nums">{s.admin_count}</td>
                    <td className="px-4 py-2 text-right">
                      <ChevronRight className="w-4 h-4 text-muted-foreground inline" aria-hidden />
                    </td>
                    {isSuperAdmin && (
                      <td className="px-4 py-2 text-right" onClick={(e) => e.stopPropagation()}>
                        {!isUnassigned && (
                          <div className="inline-flex gap-1.5">
                            <button
                              type="button"
                              onClick={() => onEditSchool?.(s)}
                              className="inline-flex items-center gap-1 px-2 py-1 text-xs rounded-md border border-border text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
                            >
                              <Pencil className="w-3 h-3" aria-hidden />
                              แก้ไข
                            </button>
                            <button
                              type="button"
                              onClick={() => onManageAdmins?.(s)}
                              className="inline-flex items-center gap-1 px-2 py-1 text-xs rounded-md border border-indigo-200 dark:border-indigo-800 text-indigo-600 dark:text-indigo-300 hover:bg-indigo-50 dark:hover:bg-indigo-950/40 transition-colors"
                            >
                              <ShieldCheck className="w-3 h-3" aria-hidden />
                              จัดการ admin
                            </button>
                          </div>
                        )}
                      </td>
                    )}
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
