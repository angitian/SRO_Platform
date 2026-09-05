"use client";

import { useState, useMemo } from "react";
import { Search, ChevronRight, AlertTriangle } from "lucide-react";
import { Button } from "@/components/ui/button";
import { BarChart } from "@/components/charts/bar-chart";
import type {
  PerSchoolUsage,
  PerSchoolResponse,
  PerUserResponse,
  UnassignedUsage,
} from "./types";

interface SchoolsTabProps {
  perSchool: PerSchoolUsage[];
  /** Full per-school response (items + unassigned block). */
  perSchoolResponse?: PerSchoolResponse | null;
  /** Active drill-down school id (UUID or "unassigned" sentinel). null = overview. */
  drillSchoolId: string | null;
  /** Drill-down school display name (for breadcrumb). */
  drillSchoolName: string | null;
  /** Per-user rows for the drilled-down school (fetched by parent with school_id). */
  schoolUsers: PerUserResponse | null;
  /** True while the parent is fetching schoolUsers. */
  schoolUsersLoading: boolean;
  /** Open the User Usage Drawer for a specific user. */
  onOpenUser: (userId: string) => void;
  /** Drill into a school (or the unassigned aggregate). */
  onDrillSchool: (schoolId: string, schoolName: string) => void;
  /** Clear the drill-down and return to the school overview. */
  onClearDrill: () => void;
}

export function SchoolsTab({
  perSchool,
  perSchoolResponse,
  drillSchoolId,
  drillSchoolName,
  schoolUsers,
  schoolUsersLoading,
  onOpenUser,
  onDrillSchool,
  onClearDrill,
}: SchoolsTabProps) {
  const [search, setSearch] = useState("");

  const unassigned = perSchoolResponse?.unassigned ?? null;

  // ── Drill-down view (teachers in selected school) ───────────────────────
  if (drillSchoolId) {
    return (
      <DrillDownView
        drillSchoolId={drillSchoolId}
        drillSchoolName={drillSchoolName || "—"}
        schoolUsers={schoolUsers}
        schoolUsersLoading={schoolUsersLoading}
        search={search}
        setSearch={setSearch}
        onClearDrill={onClearDrill}
        onOpenUser={onOpenUser}
      />
    );
  }

  // Bar chart data: top 10 schools by cost.
  const topSchools = [...perSchool]
    .sort((a, b) => b.cost_thb - a.cost_thb)
    .slice(0, 10);

  return (
    <>
      {/* Bar chart: cost per school */}
      <section className="mb-6">
        <div className="bg-card border border-border rounded-xl p-5 shadow-sm">
          <div className="mb-3">
            <p className="text-sm font-bold text-foreground">📊 ค่าใช้จ่ายรายโรงเรียน (Top 10)</p>
            <p className="text-xs text-muted-foreground mt-0.5">
              คลิกแถวในตารางข้างล่างเพื่อดูรายชื่อครูในโรงเรียน
            </p>
          </div>
          <BarChart
            data={topSchools}
            xKey="school_name"
            height={220}
            bars={[{ dataKey: "cost_thb", name: "ค่าใช้จ่าย (฿)", color: "#6366f1" }]}
            emptyMessage="ยังไม่มีข้อมูลรายโรงเรียน"
          />
        </div>
      </section>

      {/* School overview table */}
      <section className="mb-8">
        <h2 className="text-lg font-bold text-foreground mb-3">ภาพรวมรายโรงเรียน</h2>
        <p className="text-xs text-muted-foreground mb-3">
          คลิกแถวโรงเรียนเพื่อดูรายชื่อครูในโรงเรียนนั้น
        </p>
        {perSchool.length === 0 && !unassigned ? (
          <div className="bg-muted/30 border border-border rounded-xl p-6 text-center text-sm text-muted-foreground">
            ยังไม่มีข้อมูลรายโรงเรียน
          </div>
        ) : (
          <div className="bg-card border border-border rounded-xl overflow-hidden overflow-x-auto">
            <table className="w-full text-sm" role="table">
              <thead className="bg-muted/50">
                <tr>
                  <th scope="col" className="text-left p-3 font-medium text-muted-foreground">โรงเรียน</th>
                  <th scope="col" className="text-left p-3 font-medium text-muted-foreground">รหัส</th>
                  <th scope="col" className="text-right p-3 font-medium text-muted-foreground">ครู</th>
                  <th scope="col" className="text-right p-3 font-medium text-muted-foreground">ไฟล์</th>
                  <th scope="col" className="text-right p-3 font-medium text-muted-foreground">Tokens</th>
                  <th scope="col" className="text-right p-3 font-medium text-muted-foreground">Cost (฿)</th>
                  <th scope="col" className="p-3"><span className="sr-only">ดูรายละเอียด</span></th>
                </tr>
              </thead>
              <tbody>
                {perSchool.map((s) => (
                  <SchoolRow key={s.school_id} school={s} onDrill={onDrillSchool} />
                ))}
                {unassigned && (
                  <UnassignedRow unassigned={unassigned} onDrill={onDrillSchool} />
                )}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </>
  );
}

// ── School overview row ─────────────────────────────────────────────────────

function SchoolRow({
  school,
  onDrill,
}: {
  school: PerSchoolUsage;
  onDrill: (schoolId: string, schoolName: string) => void;
}) {
  return (
    <tr
      className="border-t border-border hover:bg-muted/30 cursor-pointer"
      onClick={() => onDrill(school.school_id, school.school_name || "—")}
    >
      <td className="p-3 font-medium text-foreground">{school.school_name || "—"}</td>
      <td className="p-3 text-foreground text-xs">{school.school_code || "—"}</td>
      <td className="p-3 text-right text-foreground">{school.teacher_count.toLocaleString()}</td>
      <td className="p-3 text-right text-foreground">{(school.total_files ?? 0).toLocaleString()}</td>
      <td className="p-3 text-right text-foreground">{school.total_tokens.toLocaleString()}</td>
      <td className="p-3 text-right text-foreground">{school.cost_thb.toFixed(2)}</td>
      <td className="p-3 text-right">
        <ChevronRight className="h-4 w-4 text-muted-foreground" aria-hidden />
      </td>
    </tr>
  );
}

function UnassignedRow({
  unassigned,
  onDrill,
}: {
  unassigned: UnassignedUsage;
  onDrill: (schoolId: string, schoolName: string) => void;
}) {
  return (
    <tr
      className="border-t border-border bg-amber-50/50 dark:bg-amber-950/20 hover:bg-amber-100/50 dark:hover:bg-amber-950/30 cursor-pointer"
      onClick={() => onDrill("unassigned", unassigned.school_name || "ยังไม่ระบุโรงเรียน/อิสระ")}
    >
      <td className="p-3 font-medium text-foreground">
        <div className="flex items-center gap-2">
          <AlertTriangle className="h-4 w-4 text-amber-600" aria-hidden />
          <span>{unassigned.school_name || "ยังไม่ระบุโรงเรียน/อิสระ"}</span>
        </div>
      </td>
      <td className="p-3 text-foreground text-xs">
        <span className="inline-flex items-center rounded-full bg-amber-100 dark:bg-amber-950 px-2 py-0.5 text-[10px] font-medium text-amber-700 dark:text-amber-300">
          UNASSIGNED
        </span>
      </td>
      <td className="p-3 text-right text-foreground">{unassigned.teacher_count.toLocaleString()}</td>
      <td className="p-3 text-right text-foreground">{unassigned.total_files.toLocaleString()}</td>
      <td className="p-3 text-right text-foreground">{unassigned.total_tokens.toLocaleString()}</td>
      <td className="p-3 text-right text-foreground">{unassigned.cost_thb.toFixed(2)}</td>
      <td className="p-3 text-right">
        <ChevronRight className="h-4 w-4 text-muted-foreground" aria-hidden />
      </td>
    </tr>
  );
}

// ── Drill-down view (teachers in a school) ──────────────────────────────────

function DrillDownView({
  drillSchoolId,
  drillSchoolName,
  schoolUsers,
  schoolUsersLoading,
  search,
  setSearch,
  onClearDrill,
  onOpenUser,
}: {
  drillSchoolId: string;
  drillSchoolName: string;
  schoolUsers: PerUserResponse | null;
  schoolUsersLoading: boolean;
  search: string;
  setSearch: (s: string) => void;
  onClearDrill: () => void;
  onOpenUser: (userId: string) => void;
}) {
  const allTeachers = schoolUsers?.items ?? [];
  const filtered = useMemo(() => {
    if (!search.trim()) return allTeachers;
    const q = search.trim().toLowerCase();
    return allTeachers.filter(
      (u) =>
        (u.full_name || "").toLowerCase().includes(q) ||
        (u.email || "").toLowerCase().includes(q) ||
        (u.username || "").toLowerCase().includes(q),
    );
  }, [allTeachers, search]);

  return (
    <>
      {/* Breadcrumb */}
      <div className="mb-4 flex items-center gap-2 text-sm">
        <button
          type="button"
          onClick={onClearDrill}
          className="text-muted-foreground hover:text-foreground focus:outline-none focus-visible:underline"
        >
          ภาพรวมโรงเรียน
        </button>
        <ChevronRight className="h-4 w-4 text-muted-foreground" aria-hidden />
        <span className="font-medium text-foreground">{drillSchoolName}</span>
        <button
          type="button"
          onClick={onClearDrill}
          className="ml-1 inline-flex h-5 w-5 items-center justify-center rounded-full text-muted-foreground hover:bg-muted hover:text-foreground focus:outline-none focus-visible:ring-2 focus-visible:ring-ring"
          aria-label="ปิดการเจาะระดับ"
        >
          ✕
        </button>
      </div>

      {/* Search */}
      <div className="mb-4 relative max-w-sm">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" aria-hidden />
        <input
          type="search"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="ค้นหาครูตามชื่อหรืออีเมล..."
          className="w-full h-9 pl-9 pr-3 rounded-md border border-input bg-background text-sm focus:outline-none focus-visible:ring-2 focus-visible:ring-ring"
        />
      </div>

      {schoolUsersLoading ? (
        <div className="bg-muted/30 border border-border rounded-xl p-6 text-center text-sm text-muted-foreground">
          กำลังโหลดรายชื่อครู...
        </div>
      ) : filtered.length === 0 ? (
        <div className="bg-muted/30 border border-border rounded-xl p-6 text-center text-sm text-muted-foreground">
          {allTeachers.length === 0
            ? "ยังไม่มีครูในโรงเรียนนี้"
            : "ไม่พบครูที่ตรงกับการค้นหา"}
        </div>
      ) : (
        <>
          {search && (
            <p className="text-xs text-muted-foreground mb-2">
              แสดง {filtered.length} จาก {allTeachers.length} คน
            </p>
          )}
          <div className="bg-card border border-border rounded-xl overflow-hidden overflow-x-auto">
            <table className="w-full text-sm" role="table">
              <thead className="bg-muted/50">
                <tr>
                  <th scope="col" className="text-left p-3 font-medium text-muted-foreground">ครู/Email</th>
                  <th scope="col" className="text-right p-3 font-medium text-muted-foreground">ห้อง</th>
                  <th scope="col" className="text-right p-3 font-medium text-muted-foreground">ไฟล์</th>
                  <th scope="col" className="text-right p-3 font-medium text-muted-foreground">Tokens</th>
                  <th scope="col" className="text-right p-3 font-medium text-muted-foreground">Cost (฿)</th>
                  <th scope="col" className="text-center p-3 font-medium text-muted-foreground">สถานะ</th>
                  <th scope="col" className="p-3"><span className="sr-only">ดูรายละเอียด</span></th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((u) => (
                  <tr
                    key={u.user_id}
                    className="border-t border-border hover:bg-muted/30 cursor-pointer"
                    onClick={() => onOpenUser(u.user_id)}
                  >
                    <td className="p-3 font-medium text-foreground">
                      {u.full_name || u.username}
                      <div className="text-xs text-muted-foreground">{u.email}</div>
                    </td>
                    <td className="p-3 text-right text-foreground">{u.classrooms.toLocaleString()}</td>
                    <td className="p-3 text-right text-foreground">{u.uploads.toLocaleString()}</td>
                    <td className="p-3 text-right text-foreground">{u.total_tokens.toLocaleString()}</td>
                    <td className="p-3 text-right text-foreground">{u.cost_thb.toFixed(2)}</td>
                    <td className="p-3 text-center">
                      {u.is_active ? (
                        <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300">
                          Active
                        </span>
                      ) : (
                        <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs bg-red-100 dark:bg-red-950 text-red-700 dark:text-red-300">
                          Suspended
                        </span>
                      )}
                    </td>
                    <td className="p-3 text-right">
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={(e) => { e.stopPropagation(); onOpenUser(u.user_id); }}
                      >
                        ดูรายละเอียด
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {schoolUsers && schoolUsers.total > schoolUsers.size && (
            <p className="text-xs text-muted-foreground mt-2">
              แสดง {allTeachers.length} จาก {schoolUsers.total} คน (จำกัด {schoolUsers.size} รายการต่อหน้า)
            </p>
          )}
        </>
      )}
    </>
  );
}
