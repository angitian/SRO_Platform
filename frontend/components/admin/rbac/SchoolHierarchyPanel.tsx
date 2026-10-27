"use client";

import { useState, useEffect, useCallback, useMemo } from "react";
import Link from "next/link";
import { postgresApi } from "@/lib/api";
import { useAuthStore } from "@/lib/store/auth-store";
import { useDebounce } from "@/lib/hooks/use-debounce";
import { Input } from "@/components/ui/input";
import { FilterChip } from "@/components/admin/FilterChip";
import {
  AlertTriangle,
  Building2,
  Users,
  Link2,
  Unlink,
  ArrowRightLeft,
  BookOpen,
  ChevronRight,
  X,
  ArrowUp,
  ArrowDown,
  Plus,
} from "lucide-react";
import { sortRows, toggleSortState, type SortState } from "@/lib/sort-utils";
import { SchoolOverviewTable } from "./SchoolOverviewTable";
import {
  LinkUserModal,
  MoveSchoolModal,
  SchoolFormModal,
  SchoolAdminsModal,
} from "./RbacModals";
import { ConfirmDialog } from "./ConfirmDialog";

// ── Types ───────────────────────────────────────────────────────────────────

interface SchoolItem {
  id: string;
  name: string;
  code: string;
  school_mode_enabled: boolean;
  teacher_count: number;
  linked_user_count: number;
  admin_count: number;
}

interface TeacherItem {
  id: string;
  user_id: string | null;
  full_name: string;
  email: string;
  school_id: string | null;
  school_name: string | null;
  username: string | null;
  is_active: boolean;
}

interface UserItem {
  id: string;
  username: string;
  full_name: string;
  email: string;
  role: string;
  school_id: string | null;
  school_name: string | null;
}

// ── Component ───────────────────────────────────────────────────────────────

export function SchoolHierarchyPanel({
  schools,
  schoolsLoading,
  refreshSchools,
}: {
  schools: SchoolItem[];
  schoolsLoading: boolean;
  refreshSchools: () => void;
}) {
  const userRole = useAuthStore((state) => state.user?.role);
  const isSchoolAdmin = userRole === "school_admin";
  const isSuperAdmin = userRole === "admin";

  const [selectedSchool, setSelectedSchool] = useState<SchoolItem | null>(null);

  const [teachers, setTeachers] = useState<TeacherItem[]>([]);
  const [teachersLoading, setTeachersLoading] = useState(false);

  const [allUsers, setAllUsers] = useState<UserItem[]>([]);
  const [usersLoading, setUsersLoading] = useState(false);

  const [actionError, setActionError] = useState("");
  const [actionSuccess, setActionSuccess] = useState("");
  const [actionLoading, setActionLoading] = useState(false);

  // Modal state
  const [linkModalTeacher, setLinkModalTeacher] = useState<TeacherItem | null>(null);
  const [moveModalTeacher, setMoveModalTeacher] = useState<TeacherItem | null>(null);
  const [unlinkConfirmTeacher, setUnlinkConfirmTeacher] = useState<TeacherItem | null>(null);
  // School create/edit + per-school admin management (super admin only)
  const [schoolForm, setSchoolForm] = useState<
    { mode: "create" | "edit"; school: SchoolItem | null } | null
  >(null);
  const [adminsSchool, setAdminsSchool] = useState<SchoolItem | null>(null);

  // Search state — overview (school name/code) + drill-down (teacher fields)
  const [schoolSearch, setSchoolSearch] = useState("");
  const debouncedSchoolSearch = useDebounce(schoolSearch, 300);
  const [teacherSearch, setTeacherSearch] = useState("");
  const debouncedTeacherSearch = useDebounce(teacherSearch, 300);

  // Sort state for the teacher drill-down table
  type TeacherSortKey = "full_name" | "email" | "username" | "is_active";
  const [teacherSort, setTeacherSort] = useState<SortState<TeacherSortKey>>({ key: null, dir: "asc" });

  // Filtered schools for overview (name + code, case-insensitive)
  const schoolQuery = debouncedSchoolSearch.trim().toLowerCase();
  const filteredSchools = schoolQuery
    ? schools.filter(
        (s) =>
          s.name.toLowerCase().includes(schoolQuery) ||
          s.code.toLowerCase().includes(schoolQuery)
      )
    : schools;

  // Filtered teachers for drill-down (full_name + username + email)
  const teacherQuery = debouncedTeacherSearch.trim().toLowerCase();
  const filteredTeachers = teacherQuery
    ? teachers.filter(
        (t) =>
          t.full_name?.toLowerCase().includes(teacherQuery) ||
          t.username?.toLowerCase().includes(teacherQuery) ||
          t.email?.toLowerCase().includes(teacherQuery)
      )
    : teachers;

  // Sorted teachers (client-side) — nulls last for username
  const sortedTeachers = useMemo(() => {
    const accessors = {
      full_name: (t: TeacherItem) => t.full_name,
      email: (t: TeacherItem) => t.email,
      username: (t: TeacherItem) => t.username,
      is_active: (t: TeacherItem) => t.is_active,
    } as const;
    return sortRows(filteredTeachers, teacherSort.key, teacherSort.dir, accessors);
  }, [filteredTeachers, teacherSort]);

  const handleTeacherSort = (key: TeacherSortKey) =>
    setTeacherSort((p) => toggleSortState(p, key));
  const renderTeacherSortIcon = (key: TeacherSortKey) => {
    if (teacherSort.key !== key) return null;
    return teacherSort.dir === "asc"
      ? <ArrowUp className="w-3.5 h-3.5" aria-hidden />
      : <ArrowDown className="w-3.5 h-3.5" aria-hidden />;
  };
  const teacherAriaSort = (key: TeacherSortKey): "ascending" | "descending" | "none" =>
    teacherSort.key === key ? (teacherSort.dir === "asc" ? "ascending" : "descending") : "none";

  // ── Data loading ──────────────────────────────────────────────────────────
  // Note: schools list is owned by the parent page (for header stat chips);
  // we receive it via props and call refreshSchools() after mutations.

  const loadTeachers = useCallback(async (schoolId: string) => {
    setTeachersLoading(true);
    try {
      const res = await postgresApi.get("/admin/teachers", {
        params: { school_id: schoolId },
      });
      setTeachers(res.data);
    } catch (err) {
      console.error("Failed to load teachers:", err);
      setTeachers([]);
    } finally {
      setTeachersLoading(false);
    }
  }, []);

  const loadUsers = useCallback(async () => {
    setUsersLoading(true);
    try {
      const res = await postgresApi.get("/admin/users");
      setAllUsers(res.data);
    } catch (err) {
      console.error("Failed to load users:", err);
    } finally {
      setUsersLoading(false);
    }
  }, []);

  useEffect(() => {
    if (selectedSchool) {
      loadTeachers(selectedSchool.id);
    } else {
      setTeachers([]);
    }
  }, [selectedSchool, loadTeachers]);

  // ── Actions ───────────────────────────────────────────────────────────────

  const clearActionMessages = () => {
    setActionError("");
    setActionSuccess("");
  };

  const handleLinkUser = async (teacher: TeacherItem, userId: string) => {
    clearActionMessages();
    if (!userId) {
      setActionError("กรุณาเลือก user");
      return;
    }
    setActionLoading(true);
    try {
      await postgresApi.put(`/admin/teachers/${teacher.id}`, {
        user_id: userId,
      });
      setActionSuccess(`ผูก user กับ ${teacher.full_name} สำเร็จ`);
      setLinkModalTeacher(null);
      if (selectedSchool) loadTeachers(selectedSchool.id);
    } catch (err: any) {
      setActionError(err.response?.data?.detail || "ไม่สามารถผูก user ได้");
    } finally {
      setActionLoading(false);
    }
  };

  const handleUnlinkUser = async (teacher: TeacherItem) => {
    clearActionMessages();
    setActionLoading(true);
    try {
      await postgresApi.put(`/admin/teachers/${teacher.id}`, {
        user_id: null,
      });
      setActionSuccess(`เลิกผูก user จาก ${teacher.full_name} สำเร็จ`);
      setUnlinkConfirmTeacher(null);
      if (selectedSchool) loadTeachers(selectedSchool.id);
    } catch (err: any) {
      setActionError(err.response?.data?.detail || "ไม่สามารถเลิกผูก user ได้");
    } finally {
      setActionLoading(false);
    }
  };

  const handleMoveSchool = async (teacher: TeacherItem, newSchoolId: string) => {
    clearActionMessages();
    if (!newSchoolId) {
      setActionError("กรุณาเลือกโรงเรียนปลายทาง");
      return;
    }
    setActionLoading(true);
    try {
      await postgresApi.put(`/admin/teachers/${teacher.id}`, {
        school_id: newSchoolId,
      });
      setActionSuccess(`ย้าย ${teacher.full_name} ไปยังโรงเรียนใหม่สำเร็จ`);
      setMoveModalTeacher(null);
      if (selectedSchool) loadTeachers(selectedSchool.id);
      refreshSchools(); // sync header chips + overview counts
    } catch (err: any) {
      setActionError(err.response?.data?.detail || "ไม่สามารถย้ายโรงเรียนได้");
    } finally {
      setActionLoading(false);
    }
  };

  // ── Render: Overview ──────────────────────────────────────────────────────

  if (!selectedSchool) {
    return (
      <div className="space-y-4">
        {/* school_admin notice — scoped to their own school */}
        {isSchoolAdmin && (
          <div className="bg-sky-50 dark:bg-sky-950/30 border border-sky-200 dark:border-sky-800 text-sky-800 dark:text-sky-300 rounded-lg p-3 text-sm">
            มุมมองนี้แสดงเฉพาะโรงเรียนของคุณเท่านั้น
          </div>
        )}

        {/* Title + school search + add-school on the same line */}
        <div className="flex items-center justify-between gap-4 flex-wrap">
          <h2 className="text-base font-semibold text-slate-800 dark:text-slate-200">
            ภาพรวมโรงเรียน ({filteredSchools.length})
          </h2>
          <div className="flex items-center gap-3 flex-wrap">
            {isSuperAdmin && (
              <button
                type="button"
                onClick={() => setSchoolForm({ mode: "create", school: null })}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-sm font-medium bg-indigo-600 text-white hover:bg-indigo-700 transition-colors"
              >
                <Plus className="w-4 h-4" aria-hidden />
                เพิ่มโรงเรียน
              </button>
            )}
            <div className="relative w-72 max-w-full">
              <Input
                type="text"
                value={schoolSearch}
                onChange={(e) => setSchoolSearch(e.target.value)}
                placeholder="ค้นหาโรงเรียน..."
                className="pr-8"
                aria-label="ค้นหาโรงเรียน"
              />
              {schoolSearch && (
                <button
                  type="button"
                  onClick={() => setSchoolSearch("")}
                  className="absolute right-2 text-muted-foreground hover:text-foreground transition-colors"
                  title="ล้างการค้นหา"
                  aria-label="ล้างการค้นหา"
                >
                  <X className="w-4 h-4" />
                </button>
              )}
            </div>
          </div>
        </div>

        {/* School overview table (table card only — header lives above) */}
        <SchoolOverviewTable
          schools={filteredSchools}
          loading={schoolsLoading}
          onSelectSchool={setSelectedSchool}
          searchValue={schoolSearch}
          onSearchChange={setSchoolSearch}
          isSuperAdmin={isSuperAdmin}
          onEditSchool={(s) => setSchoolForm({ mode: "edit", school: s })}
          onManageAdmins={setAdminsSchool}
        />

        {/* Create / edit school popup */}
        {schoolForm && (
          <SchoolFormModal
            school={schoolForm.school}
            onClose={() => setSchoolForm(null)}
            onSaved={(saved) => {
              const wasCreate = schoolForm.mode === "create";
              setSchoolForm(null);
              refreshSchools();
              // สร้างใหม่ → ต่อด้วยเพิ่ม admin ให้โรงเรียนนั้นได้ทันที
              if (wasCreate && saved) {
                setAdminsSchool({
                  id: saved.id,
                  name: saved.name,
                  code: saved.code,
                  school_mode_enabled: saved.school_mode_enabled,
                  teacher_count: 0,
                  linked_user_count: 0,
                  admin_count: 0,
                });
              }
            }}
          />
        )}

        {/* จัดการ admin ต่อโรงเรียน */}
        {adminsSchool && (
          <SchoolAdminsModal
            school={adminsSchool}
            onClose={() => setAdminsSchool(null)}
            onChanged={refreshSchools}
          />
        )}
      </div>
    );
  }

  // ── Render: Drill-down ────────────────────────────────────────────────────

  return (
    <div className="space-y-4">
      {/* Breadcrumb / filter chip */}
      <div className="flex items-center gap-2 flex-wrap">
        <button
          type="button"
          onClick={() => setSelectedSchool(null)}
          className="text-sm text-muted-foreground hover:text-foreground transition-colors"
        >
          ภาพรวมโรงเรียน
        </button>
        <ChevronRight className="w-4 h-4 text-muted-foreground" aria-hidden />
        <FilterChip
          label={selectedSchool.name}
          prefix="โรงเรียน"
          onClear={() => setSelectedSchool(null)}
        />
        {selectedSchool.code === "UNASSIGNED" && (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-amber-100 text-amber-900 dark:bg-amber-950 dark:text-amber-300 border border-amber-300 dark:border-amber-800">
            <AlertTriangle className="w-3 h-3" aria-hidden />
            ครูยังไม่ระบุโรงเรียน
          </span>
        )}
      </div>

      {/* School info card */}
      <div className="bg-card rounded-xl p-4 shadow-sm border border-border">
        <div className="flex items-center gap-3">
          <Building2 className="w-5 h-5 text-indigo-600" aria-hidden />
          <div>
            <h3 className="text-lg font-semibold">{selectedSchool.name}</h3>
            <p className="text-sm text-muted-foreground">
              รหัส: {selectedSchool.code} · ครู: {selectedSchool.teacher_count} · ผูก user: {selectedSchool.linked_user_count}
              {selectedSchool.school_mode_enabled && " · โหมดโรงเรียน: เปิด"}
            </p>
          </div>
        </div>
      </div>

      {/* Action messages */}
      {actionError && (
        <div className="bg-red-50 border border-red-200 text-red-700 rounded-lg p-3 text-sm">
          {actionError}
        </div>
      )}
      {actionSuccess && (
        <div className="bg-emerald-50 border border-emerald-200 text-emerald-700 rounded-lg p-3 text-sm">
          {actionSuccess}
        </div>
      )}

      {/* Teachers table */}
      <div className="bg-card rounded-xl shadow-sm border border-border overflow-hidden">
        <div className="flex items-center justify-between gap-2 p-4 border-b border-border flex-wrap">
          <div className="flex items-center gap-2">
            <Users className="w-5 h-5 text-indigo-600" aria-hidden />
            <h3 className="text-lg font-semibold">
              ครูในโรงเรียน ({filteredTeachers.length}{teacherQuery && `/${teachers.length}`})
            </h3>
            {/* ห้องประจำชั้น/ภาระงาน จัดการที่ทะเบียนบุคลากร (แหล่งเดียว + มีประวัติเทอม) */}
            <Link
              href="/plugins/kru/staff"
              className="inline-flex items-center gap-1 px-2.5 py-1 text-xs rounded-lg border border-indigo-200 dark:border-indigo-800 text-indigo-700 dark:text-indigo-300 hover:bg-indigo-50 dark:hover:bg-indigo-950/40 transition-colors"
              title="จัดการห้องประจำชั้นและภาระงานที่ทะเบียนบุคลากร"
            >
              <BookOpen className="w-3 h-3" aria-hidden />
              ภาระงาน (ทะเบียนบุคลากร)
            </Link>
          </div>
          {/* Teacher search (drill-down) */}
          <div className="relative flex items-center max-w-xs w-full">
            <Input
              type="text"
              value={teacherSearch}
              onChange={(e) => setTeacherSearch(e.target.value)}
              placeholder="ค้นหาชื่อครู, ชื่อผู้ใช้, หรืออีเมล..."
              className="pr-8 text-sm"
              aria-label="ค้นหาครู"
            />
            {teacherSearch && (
              <button
                type="button"
                onClick={() => setTeacherSearch("")}
                className="absolute right-2 text-muted-foreground hover:text-foreground transition-colors"
                title="ล้างการค้นหา"
                aria-label="ล้างการค้นหา"
              >
                <X className="w-4 h-4" />
              </button>
            )}
          </div>
        </div>
        {teachersLoading ? (
          <div className="p-8 text-center text-muted-foreground text-sm">กำลังโหลด...</div>
        ) : teacherQuery && filteredTeachers.length === 0 ? (
          <div className="p-8 text-center text-muted-foreground text-sm space-y-2">
            <p>ไม่พบครูที่ตรงกับเงื่อนไขการค้นหา</p>
            <button
              type="button"
              onClick={() => setTeacherSearch("")}
              className="text-indigo-600 hover:text-indigo-700 text-sm font-medium"
            >
              ล้างตัวค้นหา
            </button>
          </div>
        ) : teachers.length === 0 ? (
          <div className="p-8 text-center text-muted-foreground text-sm">ยังไม่มีครูในโรงเรียนนี้</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full table-fixed divide-y divide-slate-200 dark:divide-slate-800">
              <thead>
                <tr className="bg-slate-50 dark:bg-slate-900/50 text-xs font-semibold text-slate-500 uppercase tracking-wider">
                  <th aria-sort={teacherAriaSort("full_name")} className="w-[22%] px-4 py-3 text-left">
                    <button type="button" onClick={() => handleTeacherSort("full_name")}
                      className="inline-flex items-center gap-1 hover:text-slate-700 dark:hover:text-slate-300 transition-colors">
                      ชื่อครู
                      {renderTeacherSortIcon("full_name")}
                    </button>
                  </th>
                  <th aria-sort={teacherAriaSort("email")} className="w-[26%] px-4 py-3 text-left">
                    <button type="button" onClick={() => handleTeacherSort("email")}
                      className="inline-flex items-center gap-1 hover:text-slate-700 dark:hover:text-slate-300 transition-colors">
                      อีเมล
                      {renderTeacherSortIcon("email")}
                    </button>
                  </th>
                  <th aria-sort={teacherAriaSort("username")} className="w-[18%] px-4 py-3 text-left">
                    <button type="button" onClick={() => handleTeacherSort("username")}
                      className="inline-flex items-center gap-1 hover:text-slate-700 dark:hover:text-slate-300 transition-colors">
                      ชื่อผู้ใช้
                      {renderTeacherSortIcon("username")}
                    </button>
                  </th>
                  <th aria-sort={teacherAriaSort("is_active")} className="w-[12%] px-4 py-3 text-left">
                    <button type="button" onClick={() => handleTeacherSort("is_active")}
                      className="inline-flex items-center gap-1 hover:text-slate-700 dark:hover:text-slate-300 transition-colors">
                      สถานะ
                      {renderTeacherSortIcon("is_active")}
                    </button>
                  </th>
                  <th className="w-[22%] px-4 py-3 text-right">การจัดการ</th>
                </tr>
              </thead>
              <tbody>
                {sortedTeachers.map((t) => (
                  <tr key={t.id} className="border-b border-slate-200 dark:border-slate-800 hover:bg-muted/30">
                    <td className="px-4 py-2 font-medium truncate" title={t.full_name}>{t.full_name}</td>
                    <td className="px-4 py-2 text-muted-foreground truncate" title={t.email}>{t.email}</td>
                    <td className="px-4 py-2">
                      {t.username ? (
                        <span className="inline-flex items-center gap-1 text-foreground">
                          <Link2 className="w-3.5 h-3.5 text-emerald-600" aria-hidden />
                          {t.username}
                        </span>
                      ) : (
                        <span className="inline-flex items-center whitespace-nowrap gap-1 px-2 py-1 rounded-full text-xs font-medium bg-amber-100 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300">
                          <Unlink className="w-3 h-3" aria-hidden />
                          ยังไม่ผูก
                        </span>
                      )}
                    </td>
                    <td className="px-4 py-2">
                      <span className={`inline-flex items-center whitespace-nowrap px-2 py-1 rounded-full text-xs font-medium ${
                        t.is_active
                          ? "bg-green-100 text-green-700 dark:bg-green-950/60 dark:text-green-300"
                          : "bg-red-100 text-red-700 dark:bg-red-950/60 dark:text-red-300"
                      }`}>
                        {t.is_active ? "ใช้งาน" : "ปิดใช้งาน"}
                      </span>
                    </td>
                    <td className="px-4 py-2">
                      <div className="flex items-center justify-end gap-1.5">
                        {t.user_id ? (
                          <button
                            type="button"
                            onClick={() => {
                              clearActionMessages();
                              setUnlinkConfirmTeacher(t);
                            }}
                            disabled={actionLoading}
                            className="inline-flex items-center gap-1 px-2.5 py-1 text-xs rounded-lg border border-border hover:bg-muted transition-colors disabled:opacity-50"
                            title="เลิกผูก user"
                            aria-label={`เลิกผูก user จาก ${t.full_name}`}
                          >
                            <Unlink className="w-3 h-3" aria-hidden />
                            เลิกผูก
                          </button>
                        ) : (
                          <button
                            type="button"
                            onClick={() => {
                              clearActionMessages();
                              loadUsers();
                              setLinkModalTeacher(t);
                            }}
                            disabled={actionLoading}
                            className="inline-flex items-center gap-1 px-2.5 py-1 text-xs rounded-lg bg-indigo-600 text-white hover:bg-indigo-700 transition-colors disabled:opacity-50"
                            title="ผูก user"
                          >
                            <Link2 className="w-3 h-3" aria-hidden />
                            ผูก user
                          </button>
                        )}
                        <button
                          type="button"
                          onClick={() => {
                            clearActionMessages();
                            setMoveModalTeacher(t);
                          }}
                          disabled={actionLoading}
                          className="inline-flex items-center gap-1 px-2.5 py-1 text-xs rounded-lg border border-border hover:bg-muted transition-colors disabled:opacity-50"
                          title="ย้ายโรงเรียน"
                        >
                          <ArrowRightLeft className="w-3 h-3" aria-hidden />
                          ย้าย
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Link user modal */}
      {linkModalTeacher && (
        <LinkUserModal
          teacher={linkModalTeacher}
          users={allUsers}
          usersLoading={usersLoading}
          onClose={() => setLinkModalTeacher(null)}
          onLink={(userId) => handleLinkUser(linkModalTeacher, userId)}
          loading={actionLoading}
        />
      )}

      {/* Move school modal */}
      {moveModalTeacher && (
        <MoveSchoolModal
          teacher={moveModalTeacher}
          schools={schools.filter((s) => s.id !== selectedSchool.id)}
          onClose={() => setMoveModalTeacher(null)}
          onMove={(schoolId) => handleMoveSchool(moveModalTeacher, schoolId)}
          loading={actionLoading}
        />
      )}

      {/* Unlink user confirmation */}
      <ConfirmDialog
        open={!!unlinkConfirmTeacher}
        title="เลิกผูก user"
        description={
          unlinkConfirmTeacher
            ? `ต้องการเลิกผูก user "${unlinkConfirmTeacher.username}" จากครู "${unlinkConfirmTeacher.full_name}" ใช่ไหม?`
            : ""
        }
        confirmLabel="เลิกผูก"
        tone="danger"
        loading={actionLoading}
        onConfirm={() => unlinkConfirmTeacher && handleUnlinkUser(unlinkConfirmTeacher)}
        onCancel={() => setUnlinkConfirmTeacher(null)}
      />
    </div>
  );
}

