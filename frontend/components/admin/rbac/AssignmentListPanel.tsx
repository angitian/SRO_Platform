"use client";

import { useState, useEffect, useCallback, useMemo } from "react";
import { postgresApi } from "@/lib/api";
import { useAuthStore } from "@/lib/store/auth-store";
import { useDebounce } from "@/lib/hooks/use-debounce";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Trash2, ListChecks, Plus, Download, X, ArrowUp, ArrowDown } from "lucide-react";
import { sortRows, toggleSortState, type SortState } from "@/lib/sort-utils";
import { exportToCsv } from "@/lib/export-csv";
import { AccessibleModal } from "@/components/accessibility/accessible-modal";
import { TeacherClassroomAssignmentForm } from "@/components/TeacherClassroomAssignmentForm";
import { ConfirmDialog } from "./ConfirmDialog";

interface AssignmentItem {
  id: string;
  teacher_id: string;
  teacher_name: string;
  teacher_email: string;
  school_id: string | null;
  school_name: string | null;
  classroom: string;
  grade_level: number;
  academic_year: string;
  semester: string | null;
  is_primary: boolean;
}

type SortKey = "teacher_name" | "school_name" | "classroom" | "academic_year";

/**
 * Assignment list panel — Tab 2 of /admin/rbac-management.
 *
 * Lists all teacher→classroom assignments (enriched with teacher + school
 * names from GET /admin/teacher-classroom-assignments) and lets the admin
 * delete an assignment via the existing DELETE endpoint. Provides search,
 * school filter, sortable headers, Export CSV, and a CTA to add a new
 * assignment (reuses TeacherClassroomAssignmentForm inside AccessibleModal).
 *
 * school_admin sees only their own school's assignments (enforced by the
 * backend via _resolve_school_filter).
 */
export function AssignmentListPanel() {
  const userRole = useAuthStore((state) => state.user?.role);
  const isSchoolAdmin = userRole === "school_admin";

  const [assignments, setAssignments] = useState<AssignmentItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [deletingId, setDeletingId] = useState<string | null>(null);

  // Filters
  const [searchQuery, setSearchQuery] = useState("");
  const debouncedQuery = useDebounce(searchQuery, 300);
  const [schoolFilter, setSchoolFilter] = useState("all");

  // Sort
  const [sortState, setSortState] = useState<SortState<SortKey>>({ key: null, dir: "asc" });

  // Add-assignment modal
  const [addModalOpen, setAddModalOpen] = useState(false);

  // Delete confirmation
  const [deleteTarget, setDeleteTarget] = useState<AssignmentItem | null>(null);

  const loadAssignments = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const res = await postgresApi.get("/admin/teacher-classroom-assignments");
      setAssignments(res.data);
    } catch (err: any) {
      setError(err.response?.data?.detail || "ไม่สามารถโหลดรายการการกำหนดได้");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAssignments();
  }, [loadAssignments]);

  // Derive unique school list for the filter dropdown
  const schoolOptions = useMemo(
    () =>
      Array.from(
        new Map(
          assignments
            .filter((a) => a.school_id)
            .map((a) => [a.school_id!, a.school_name || "(ไม่มีชื่อ)"])
        ).entries()
      ).map(([id, name]) => ({ id, name })),
    [assignments]
  );

  // Combined filter: school (AND) + multi-field search (OR across
  // teacher_name, classroom, school_name). Case-insensitive.
  const q = debouncedQuery.trim().toLowerCase();
  const filtered = useMemo(
    () =>
      assignments.filter((a) => {
        if (schoolFilter !== "all" && a.school_id !== schoolFilter) return false;
        if (!q) return true;
        return (
          a.teacher_name?.toLowerCase().includes(q) ||
          a.classroom?.toLowerCase().includes(q) ||
          a.school_name?.toLowerCase().includes(q)
        );
      }),
    [assignments, schoolFilter, q]
  );

  const accessors = useMemo(
    () =>
      ({
        teacher_name: (a: AssignmentItem) => a.teacher_name,
        school_name: (a: AssignmentItem) => a.school_name,
        classroom: (a: AssignmentItem) => a.classroom,
        academic_year: (a: AssignmentItem) => a.academic_year,
      }) as const,
    []
  );

  const sorted = useMemo(
    () => sortRows(filtered, sortState.key, sortState.dir, accessors),
    [filtered, sortState, accessors]
  );

  const hasActiveFilters = q !== "" || schoolFilter !== "all";
  const clearFilters = () => {
    setSearchQuery("");
    setSchoolFilter("all");
  };

  const handleSort = (key: SortKey) => setSortState((p) => toggleSortState(p, key));
  const renderSortIcon = (key: SortKey) => {
    if (sortState.key !== key) return null;
    return sortState.dir === "asc"
      ? <ArrowUp className="w-3.5 h-3.5" aria-hidden />
      : <ArrowDown className="w-3.5 h-3.5" aria-hidden />;
  };
  const ariaSort = (key: SortKey): "ascending" | "descending" | "none" =>
    sortState.key === key ? (sortState.dir === "asc" ? "ascending" : "descending") : "none";

  const handleDelete = async (assignment: AssignmentItem) => {
    setDeletingId(assignment.id);
    try {
      await postgresApi.delete(
        `/admin/teacher-classroom-assignments/${assignment.id}`
      );
      setAssignments((prev) => prev.filter((a) => a.id !== assignment.id));
      setDeleteTarget(null);
    } catch (err: any) {
      setError(err.response?.data?.detail || "ไม่สามารถลบได้");
    } finally {
      setDeletingId(null);
    }
  };

  return (
    <div className="space-y-4">
      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 rounded-lg p-3 text-sm">
          {error}
        </div>
      )}

      {/* Toolbar: search + school filter (admin) + Export + Add CTA */}
      <div className="flex flex-wrap items-center gap-3">
        <div className="relative flex items-center gap-2 flex-1 min-w-[240px] max-w-md">
          <Input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="ค้นหาครู, โรงเรียน, ห้องเรียน..."
            className="pr-8"
            aria-label="ค้นหาการกำหนด"
          />
          {searchQuery && (
            <button
              type="button"
              onClick={() => setSearchQuery("")}
              className="absolute right-2 text-muted-foreground hover:text-foreground transition-colors"
              title="ล้างการค้นหา"
              aria-label="ล้างการค้นหา"
            >
              <X className="w-4 h-4" />
            </button>
          )}
        </div>

        {!isSchoolAdmin && schoolOptions.length > 0 && (
          <select
            value={schoolFilter}
            onChange={(e) => setSchoolFilter(e.target.value)}
            className="border border-input bg-transparent rounded-lg px-3 py-1.5 text-sm focus:ring-2 focus:ring-ring outline-none"
            aria-label="กรองตามโรงเรียน"
          >
            <option value="all">โรงเรียน: ทั้งหมด</option>
            {schoolOptions.map((s) => (
              <option key={s.id} value={s.id}>{s.name}</option>
            ))}
          </select>
        )}

        {hasActiveFilters && (
          <Button variant="outline" size="sm" onClick={clearFilters}>
            <X className="w-3.5 h-3.5 mr-1" />
            ล้างตัวกรอง
          </Button>
        )}

        <div className="flex items-center gap-2 ml-auto">
          <Button
            variant="outline"
            onClick={() => exportToCsv(sorted, [
              { header: "ครู", accessor: (a) => a.teacher_name },
              { header: "อีเมล", accessor: (a) => a.teacher_email },
              { header: "โรงเรียน", accessor: (a) => a.school_name ?? "" },
              { header: "ห้องเรียน", accessor: (a) => a.classroom },
              { header: "ระดับชั้น", accessor: (a) => `ม.${a.grade_level}` },
              { header: "ปีการศึกษา", accessor: (a) => a.academic_year },
              { header: "เทอม", accessor: (a) => a.semester ?? "" },
              { header: "ประจำชั้น", accessor: (a) => (a.is_primary ? "ใช่" : "ไม่ใช่") },
            ], "assignments-export")}
            disabled={assignments.length === 0}
          >
            <Download className="w-4 h-4 mr-2" />
            Export CSV
          </Button>
          <Button onClick={() => setAddModalOpen(true)} className="bg-indigo-600 hover:bg-indigo-700">
            <Plus className="w-4 h-4 mr-2" />
            เพิ่มการกำหนด
          </Button>
        </div>
      </div>

      <div className="bg-card rounded-xl shadow-sm border border-border overflow-hidden">
        <div className="flex items-center gap-2 p-4 border-b border-border">
          <ListChecks className="w-5 h-5 text-indigo-600" aria-hidden />
          <h3 className="text-lg font-semibold">
            การกำหนดครู-ห้องเรียน ({sorted.length}{hasActiveFilters && `/${assignments.length}`})
            {isSchoolAdmin && (
              <span className="ml-2 text-xs font-normal text-sky-700 dark:text-sky-400">
                — เฉพาะโรงเรียนของคุณ
              </span>
            )}
          </h3>
        </div>

        {loading ? (
          <div className="p-8 text-center text-muted-foreground text-sm">
            กำลังโหลด...
          </div>
        ) : sorted.length === 0 ? (
          <div className="p-8 text-center text-muted-foreground text-sm space-y-3">
            {hasActiveFilters ? (
              <>
                <p>ไม่พบการกำหนดที่ตรงกับเงื่อนไขการค้นหา</p>
                <Button variant="outline" size="sm" onClick={clearFilters}>
                  ล้างตัวกรอง
                </Button>
              </>
            ) : (
              <>
                <p>ยังไม่มีการกำหนดครู→ห้องเรียนในระบบ</p>
                <Button size="sm" onClick={() => setAddModalOpen(true)} className="bg-indigo-600 hover:bg-indigo-700">
                  <Plus className="w-4 h-4 mr-1" />
                  เพิ่มการกำหนด
                </Button>
              </>
            )}
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full table-fixed divide-y divide-slate-200 dark:divide-slate-800">
              <thead>
                <tr className="bg-slate-50 dark:bg-slate-900/50 text-xs font-semibold text-slate-500 uppercase tracking-wider">
                  <th aria-sort={ariaSort("teacher_name")} className="w-[20%] px-4 py-3 text-left">
                    <button type="button" onClick={() => handleSort("teacher_name")}
                      className="inline-flex items-center gap-1 hover:text-slate-700 dark:hover:text-slate-300 transition-colors">
                      ครู
                      {renderSortIcon("teacher_name")}
                    </button>
                  </th>
                  <th aria-sort={ariaSort("school_name")} className="w-[18%] px-4 py-3 text-left">
                    <button type="button" onClick={() => handleSort("school_name")}
                      className="inline-flex items-center gap-1 hover:text-slate-700 dark:hover:text-slate-300 transition-colors">
                      โรงเรียน
                      {renderSortIcon("school_name")}
                    </button>
                  </th>
                  <th aria-sort={ariaSort("classroom")} className="w-[14%] px-4 py-3 text-left">
                    <button type="button" onClick={() => handleSort("classroom")}
                      className="inline-flex items-center gap-1 hover:text-slate-700 dark:hover:text-slate-300 transition-colors">
                      ห้องเรียน
                      {renderSortIcon("classroom")}
                    </button>
                  </th>
                  <th className="w-[10%] px-4 py-3 text-left">ระดับชั้น</th>
                  <th aria-sort={ariaSort("academic_year")} className="w-[14%] px-4 py-3 text-left">
                    <button type="button" onClick={() => handleSort("academic_year")}
                      className="inline-flex items-center gap-1 hover:text-slate-700 dark:hover:text-slate-300 transition-colors">
                      ปี/เทอม
                      {renderSortIcon("academic_year")}
                    </button>
                  </th>
                  <th className="w-[12%] px-4 py-3 text-left">ประจำชั้น</th>
                  <th className="w-[12%] px-4 py-3 text-right">ลบ</th>
                </tr>
              </thead>
              <tbody>
                {sorted.map((a) => (
                  <tr key={a.id} className="border-b border-slate-200 dark:border-slate-800 hover:bg-muted/30">
                    <td className="px-4 py-2">
                      <div className="font-medium truncate" title={a.teacher_name}>{a.teacher_name}</div>
                      <div className="text-xs text-muted-foreground truncate" title={a.teacher_email}>{a.teacher_email}</div>
                    </td>
                    <td className="px-4 py-2 text-muted-foreground truncate" title={a.school_name ?? ""}>
                      {a.school_name || "—"}
                    </td>
                    <td className="px-4 py-2 font-medium truncate" title={a.classroom}>{a.classroom}</td>
                    <td className="px-4 py-2 text-muted-foreground">ม.{a.grade_level}</td>
                    <td className="px-4 py-2 text-muted-foreground">{a.academic_year}/{a.semester || "—"}</td>
                    <td className="px-4 py-2">
                      {a.is_primary ? (
                        <span className="inline-flex items-center whitespace-nowrap px-2 py-1 rounded-full text-xs font-medium bg-emerald-100 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300">
                          ✓ ใช่
                        </span>
                      ) : (
                        <span className="text-muted-foreground text-xs">—</span>
                      )}
                    </td>
                    <td className="px-4 py-2 text-right">
                      <button
                        type="button"
                        onClick={() => setDeleteTarget(a)}
                        disabled={deletingId === a.id}
                        className="inline-flex items-center gap-1 px-2 py-1 text-xs rounded-lg border border-red-200 text-red-700 hover:bg-red-50 dark:border-red-900 dark:text-red-400 dark:hover:bg-red-950/30 transition-colors disabled:opacity-50"
                        title="ลบการกำหนด"
                        aria-label={`ลบการกำหนด ${a.teacher_name} → ${a.classroom}`}
                      >
                        <Trash2 className="w-3 h-3" aria-hidden />
                        {deletingId === a.id ? "กำลังลบ..." : "ลบ"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Add assignment modal */}
      <AccessibleModal
        open={addModalOpen}
        onOpenChange={setAddModalOpen}
        title="เพิ่มการกำหนดครู-ห้องเรียน"
        description="เลือกครูและกรอกข้อมูลห้องเรียน ปีการศึกษา และเทอม"
      >
        <div className="max-h-[70vh] overflow-y-auto">
          <TeacherClassroomAssignmentForm />
        </div>
      </AccessibleModal>

      {/* Delete confirmation */}
      <ConfirmDialog
        open={!!deleteTarget}
        title="ลบการกำหนด"
        description={
          deleteTarget
            ? `ต้องการลบการกำหนด "${deleteTarget.teacher_name} → ${deleteTarget.classroom}" ใช่ไหม?`
            : ""
        }
        confirmLabel="ลบ"
        tone="danger"
        loading={!!deletingId}
        onConfirm={() => deleteTarget && handleDelete(deleteTarget)}
        onCancel={() => setDeleteTarget(null)}
      />
    </div>
  );
}
