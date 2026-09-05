"use client";

import { useState, useEffect, useMemo } from "react";
import { postgresApi } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Switch } from "@/components/ui/switch";
import {
  Modal,
  ModalContent,
  ModalHeader,
  ModalTitle,
  ModalDescription,
  ModalFooter,
  ModalClose,
} from "@/components/ui/modal";
import { Plus, Pencil, Trash2, AlertCircle, Users, Eye, EyeOff, Download, X, Building2, ArrowUp, ArrowDown } from "lucide-react";
import { toast } from "@/lib/store/toast-store";
import { useAuthStore } from "@/lib/store/auth-store";
import { useDebounce } from "@/lib/hooks/use-debounce";
import { UserStatChips } from "@/components/admin/users/UserStatChips";
import { exportToCsv } from "@/lib/export-csv";
import {
  filterUsers,
  sortUsers,
  toggleSort,
  type SortKey,
  type SortState,
} from "@/lib/user-table-utils";

interface User {
  id: string;
  email: string;
  username: string;
  full_name: string;
  role: string;
  is_active: boolean;
  school_id?: string | null;
  school_name?: string | null;
}

interface UserFormData {
  email: string;
  username: string;
  full_name: string;
  password: string;
  is_active: boolean;
  role: string;
}

const ROLE_LABELS: Record<string, string> = {
  admin: "ผู้ดูแลระบบ",
  school_admin: "ผู้ดูแลโรงเรียน",
  teacher: "ครู",
  viewer: "ผู้ชม",
};

const EMPTY_FORM: UserFormData = {
  email: "",
  username: "",
  full_name: "",
  password: "",
  is_active: true,
  role: "teacher",
};

export default function UsersManagementPage() {
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [modalOpen, setModalOpen] = useState(false);
  const [editingUser, setEditingUser] = useState<User | null>(null);
  const [formData, setFormData] = useState<UserFormData>(EMPTY_FORM);
  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState("");
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [showPassword, setShowPassword] = useState(false);
  const [schoolFilter, setSchoolFilter] = useState<string>("all");
  const [searchQuery, setSearchQuery] = useState<string>("");
  const debouncedQuery = useDebounce(searchQuery, 300);
  const [roleFilter, setRoleFilter] = useState<string>("all");
  const [statusFilter, setStatusFilter] = useState<string>("all");
  const [sortState, setSortState] = useState<SortState>({ key: null, dir: "asc" });

  // Role from auth store — school_admin gets a scoped, read-only view.
  const userRole = useAuthStore((s) => s.user?.role);
  const isSchoolAdmin = userRole === "school_admin";

  // Derive unique school list from the loaded users for the filter dropdown.
  const schoolOptions = Array.from(
    new Map(
      users
        .filter((u) => u.school_id)
        .map((u) => [u.school_id!, u.school_name || "(ไม่มีชื่อ)"])
    ).entries()
  ).map(([id, name]) => ({ id, name }));

  // For school_admin, the scoped school name comes from the first user with a
  // school_id (backend already filters to their own school). Falls back to
  // "(โรงเรียนของคุณ)" if no users have school info.
  const scopedSchoolName = users.find((u) => u.school_id)?.school_name || "(โรงเรียนของคุณ)";

  // Combined filter: school + role + status (AND) + multi-field search
  // (OR across full_name, username, email). Case-insensitive. Then sort.
  const q = debouncedQuery.trim().toLowerCase();
  const filteredUsers = useMemo(
    () => filterUsers(users, { schoolFilter, roleFilter, statusFilter, query: q }),
    [users, schoolFilter, roleFilter, statusFilter, q]
  );
  const sortedUsers = useMemo(
    () => sortUsers(filteredUsers, sortState.key, sortState.dir),
    [filteredUsers, sortState]
  );

  const hasActiveFilters = q !== "" || schoolFilter !== "all" || roleFilter !== "all" || statusFilter !== "all";
  const clearFilters = () => {
    setSearchQuery("");
    setSchoolFilter("all");
    setRoleFilter("all");
    setStatusFilter("all");
  };

  const handleSort = (nextKey: Exclude<SortKey, null>) => {
    setSortState((prev) => toggleSort(prev, nextKey));
  };

  const renderSortIcon = (key: SortKey) => {
    if (sortState.key !== key) return null;
    return sortState.dir === "asc"
      ? <ArrowUp className="w-3.5 h-3.5" aria-hidden />
      : <ArrowDown className="w-3.5 h-3.5" aria-hidden />;
  };

  const ariaSort = (key: SortKey): "ascending" | "descending" | "none" => {
    if (sortState.key !== key) return "none";
    return sortState.dir === "asc" ? "ascending" : "descending";
  };

  const fetchUsers = async () => {
    try {
      setLoading(true);
      const response = await postgresApi.get("/admin/users");
      setUsers(response.data);
      setError("");
    } catch (err: any) {
      setError("ไม่สามารถดึงข้อมูลผู้ใช้ได้");
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchUsers();
  }, []);

  const handleOpenAdd = () => {
    setEditingUser(null);
    setFormData(EMPTY_FORM);
    setFormError("");
    setFieldErrors({});
    setModalOpen(true);
  };

  const handleOpenEdit = (user: User) => {
    setEditingUser(user);
    setFormData({
      email: user.email,
      username: user.username,
      full_name: user.full_name,
      password: "",
      is_active: user.is_active,
      role: user.role,
    });
    setFormError("");
    setFieldErrors({});
    setModalOpen(true);
  };

  const handleClose = () => {
    setModalOpen(false);
    setEditingUser(null);
    setFormData(EMPTY_FORM);
    setFormError("");
    setFieldErrors({});
  };

  const validateForm = (): boolean => {
    const errors: Record<string, string> = {};

    if (!formData.full_name.trim()) {
      errors.full_name = "กรุณากรอกชื่อ-นามสกุล";
    }
    if (!formData.email.trim()) {
      errors.email = "กรุณากรอก email";
    } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(formData.email)) {
      errors.email = "รูปแบบ email ไม่ถูกต้อง";
    }
    if (!formData.username.trim()) {
      errors.username = "กรุณากรอก username";
    }
    if (!editingUser && !formData.password) {
      errors.password = "กรุณากรอกรหัสผ่าน";
    } else if (!editingUser && formData.password.length < 8) {
      errors.password = "รหัสผ่านต้องมีอย่างน้อย 8 ตัวอักษร";
    } else if (!editingUser && formData.password) {
      if (!/[A-Z]/.test(formData.password)) {
        errors.password = "รหัสผ่านต้องมีตัวพิมพ์ใหญ่ (A-Z)";
      } else if (!/[a-z]/.test(formData.password)) {
        errors.password = "รหัสผ่านต้องมีตัวพิมพ์เล็ก (a-z)";
      } else if (!/[0-9]/.test(formData.password)) {
        errors.password = "รหัสผ่านต้องมีตัวเลข (0-9)";
      }
    }

    setFieldErrors(errors);
    return Object.keys(errors).length === 0;
  };

  const handleSubmit = async () => {
    if (!validateForm()) return;

    setSubmitting(true);
    setFormError("");
    setFieldErrors({});

    try {
      if (editingUser) {
        // Update user
        const updateData: Partial<UserFormData> = {
          email: formData.email,
          username: formData.username,
          full_name: formData.full_name,
          is_active: formData.is_active,
        };
        await postgresApi.put(`/admin/users/${editingUser.id}`, updateData);
        // Update role separately
        if (formData.role !== editingUser.role) {
          await postgresApi.put(`/admin/users/${editingUser.id}/role?role=${formData.role}`);
        }
      } else {
        // Create user
        const response = await postgresApi.post("/admin/users", {
          email: formData.email,
          username: formData.username,
          full_name: formData.full_name,
          password: formData.password,
        });
        // Set role if not teacher
        if (formData.role !== "teacher" && response.data?.user_id) {
          await postgresApi.put(`/admin/users/${response.data.user_id}/role?role=${formData.role}`);
        }
      }
      await fetchUsers();
      handleClose();
    } catch (err: any) {
      console.error("Failed to save user:", err);
      const errorMsg = err.response?.data?.error || err.response?.data?.detail || "ไม่สามารถบันทึกข้อมูลได้";
      if (errorMsg.includes("email") || errorMsg.includes("Email")) {
        setFieldErrors({ ...fieldErrors, email: errorMsg });
      } else if (errorMsg.includes("username") || errorMsg.includes("Username")) {
        setFieldErrors({ ...fieldErrors, username: errorMsg });
      } else {
        setFormError(errorMsg);
      }
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (user: User) => {
    if (!window.confirm(`ยืนยันลบผู้ใช้ ${user.full_name} (@${user.username})?`)) {
      return;
    }
    try {
      await postgresApi.delete(`/admin/users/${user.id}`);
      await fetchUsers();
    } catch (err: any) {
      console.error("Failed to delete user:", err);
      toast.error("ลบผู้ใช้ไม่สำเร็จ", err.response?.data?.error || err.response?.data?.detail || "ไม่สามารถลบผู้ใช้ได้");
    }
  };

  const handleInlineRoleChange = async (userId: string, newRole: string) => {
    try {
      await postgresApi.put(`/admin/users/${userId}/role?role=${newRole}`);
      await fetchUsers();
      toast.success("เปลี่ยนบทบาทสำเร็จ", `บทบาทใหม่: ${ROLE_LABELS[newRole] || newRole}`);
    } catch (err: any) {
      console.error("Failed to update role:", err);
      toast.error("เปลี่ยนบทบาทไม่สำเร็จ", err.response?.data?.detail || "ไม่สามารถเปลี่ยน role ได้");
    }
  };

  return (
    <div className="w-full px-6 py-6 space-y-6">
      {/* Row 1: Title + Stat Chips (inline, wrapping) + Primary Actions */}
      <div className="flex flex-wrap items-center gap-3">
        <div className="flex items-center gap-2">
          <Users className="w-6 h-6 text-indigo-600" />
          <h1 className="text-2xl font-bold">จัดการผู้ใช้ <span className="text-base font-medium text-muted-foreground">(User Management)</span></h1>
        </div>
        <UserStatChips users={users} />
        <div className="flex items-center gap-2 ml-auto">
          <Button
            variant="outline"
            onClick={() => exportToCsv(sortedUsers, [
              { header: "ชื่อ", accessor: (u) => u.full_name },
              { header: "ชื่อผู้ใช้", accessor: (u) => u.username },
              { header: "อีเมล", accessor: (u) => u.email },
              { header: "บทบาท", accessor: (u) => ROLE_LABELS[u.role] ?? u.role },
              { header: "โรงเรียน", accessor: (u) => u.school_name ?? "" },
              { header: "สถานะ", accessor: (u) => (u.is_active ? "Active" : "Inactive") },
            ], "users-export")}
            disabled={users.length === 0}
          >
            <Download className="w-4 h-4 mr-2" />
            Export CSV
          </Button>
          {!isSchoolAdmin && (
            <Button onClick={handleOpenAdd} className="bg-indigo-600 hover:bg-indigo-700">
              <Plus className="w-4 h-4 mr-2" />
              เพิ่มผู้ใช้
            </Button>
          )}
        </div>
      </div>

      {/* Row 2: School filter (admin) / scoped badge (school_admin) + Search */}
      <div className="flex flex-wrap items-center gap-3">
        {isSchoolAdmin ? (
          <span className="inline-flex items-center gap-2 px-3 py-1.5 rounded-lg bg-indigo-50 dark:bg-indigo-950/40 border border-indigo-200 dark:border-indigo-800 text-sm text-indigo-700 dark:text-indigo-300">
            <Building2 className="w-4 h-4" />
            {scopedSchoolName}
          </span>
        ) : (
          schoolOptions.length > 0 && (
            <div className="flex items-center gap-2">
              <label className="text-sm text-muted-foreground">กรองตามโรงเรียน:</label>
              <select
                value={schoolFilter}
                onChange={(e) => setSchoolFilter(e.target.value)}
                className="border border-input bg-transparent rounded-lg px-3 py-1.5 text-sm focus:ring-2 focus:ring-ring outline-none"
                aria-label="กรองตามโรงเรียน"
              >
                <option value="all">ทั้งหมด ({users.length})</option>
                {schoolOptions.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name} ({users.filter((u) => u.school_id === s.id).length})
                  </option>
                ))}
              </select>
            </div>
          )
        )}

        {/* Multi-field search (debounced) */}
        <div className="relative flex items-center gap-2 flex-1 min-w-[240px] max-w-md">
          <Input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="ค้นหาชื่อ, ชื่อผู้ใช้, หรืออีเมล..."
            className="pr-8"
            aria-label="ค้นหาผู้ใช้"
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

        {/* Role filter */}
        <select
          value={roleFilter}
          onChange={(e) => setRoleFilter(e.target.value)}
          className="border border-input bg-transparent rounded-lg px-3 py-1.5 text-sm focus:ring-2 focus:ring-ring outline-none"
          aria-label="กรองตามบทบาท"
        >
          <option value="all">บทบาท: ทั้งหมด</option>
          <option value="admin">ผู้ดูแลระบบ</option>
          <option value="school_admin">ผู้ดูแลโรงเรียน</option>
          <option value="teacher">ครู</option>
          <option value="viewer">ผู้ชม</option>
        </select>

        {/* Status filter */}
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="border border-input bg-transparent rounded-lg px-3 py-1.5 text-sm focus:ring-2 focus:ring-ring outline-none"
          aria-label="กรองตามสถานะ"
        >
          <option value="all">สถานะ: ทั้งหมด</option>
          <option value="active">ใช้งาน</option>
          <option value="inactive">ปิดใช้งาน</option>
        </select>

        {/* Clear all filters */}
        {hasActiveFilters && (
          <Button variant="outline" size="sm" onClick={clearFilters}>
            <X className="w-3.5 h-3.5 mr-1" />
            ล้างตัวกรอง
          </Button>
        )}
      </div>

      {error && (
        <div className="bg-destructive/10 border border-destructive/30 text-destructive rounded-lg p-4">
          {error}
        </div>
      )}

      <div className="bg-card rounded-xl shadow-sm border border-border overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full table-fixed divide-y divide-slate-200 dark:divide-slate-800">
            <thead>
              <tr className="bg-slate-50 dark:bg-slate-900/50 text-xs font-semibold text-slate-500 uppercase tracking-wider">
                <th aria-sort={ariaSort("full_name")} className="w-[20%] px-4 py-3 text-left">
                  <button
                    type="button"
                    onClick={() => handleSort("full_name")}
                    className="inline-flex items-center gap-1 hover:text-slate-700 dark:hover:text-slate-300 transition-colors"
                  >
                    ชื่อ-นามสกุล
                    {renderSortIcon("full_name")}
                  </button>
                </th>
                <th aria-sort={ariaSort("username")} className="w-[13%] px-4 py-3 text-left">
                  <button
                    type="button"
                    onClick={() => handleSort("username")}
                    className="inline-flex items-center gap-1 hover:text-slate-700 dark:hover:text-slate-300 transition-colors"
                  >
                    ชื่อผู้ใช้
                    {renderSortIcon("username")}
                  </button>
                </th>
                <th aria-sort={ariaSort("email")} className="w-[22%] px-4 py-3 text-left">
                  <button
                    type="button"
                    onClick={() => handleSort("email")}
                    className="inline-flex items-center gap-1 hover:text-slate-700 dark:hover:text-slate-300 transition-colors"
                  >
                    อีเมล
                    {renderSortIcon("email")}
                  </button>
                </th>
                <th aria-sort={ariaSort("school_name")} className="w-[17%] px-4 py-3 text-left">
                  <button
                    type="button"
                    onClick={() => handleSort("school_name")}
                    className="inline-flex items-center gap-1 hover:text-slate-700 dark:hover:text-slate-300 transition-colors"
                  >
                    โรงเรียน
                    {renderSortIcon("school_name")}
                  </button>
                </th>
                <th aria-sort={ariaSort("role")} className={isSchoolAdmin ? "w-[13%] px-4 py-3 text-left" : "w-[12%] px-4 py-3 text-left"}>
                  <button
                    type="button"
                    onClick={() => handleSort("role")}
                    className="inline-flex items-center gap-1 hover:text-slate-700 dark:hover:text-slate-300 transition-colors"
                  >
                    บทบาท
                    {renderSortIcon("role")}
                  </button>
                </th>
                <th aria-sort={ariaSort("status")} className="w-[10%] px-4 py-3 text-center">
                  <button
                    type="button"
                    onClick={() => handleSort("status")}
                    className="inline-flex items-center gap-1 hover:text-slate-700 dark:hover:text-slate-300 transition-colors"
                  >
                    สถานะ
                    {renderSortIcon("status")}
                  </button>
                </th>
                {!isSchoolAdmin && <th className="w-[6%] px-4 py-3 text-center">การจัดการ</th>}
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={isSchoolAdmin ? 6 : 7} className="p-8 text-center text-muted-foreground">
                    <div className="animate-spin inline-block w-6 h-6 border-2 border-indigo-500 border-t-transparent rounded-full mb-2" />
                    <p>กำลังโหลด...</p>
                  </td>
                </tr>
              ) : sortedUsers.length === 0 ? (
                <tr>
                  <td colSpan={isSchoolAdmin ? 6 : 7} className="p-8 text-center text-muted-foreground">
                    {hasActiveFilters ? (
                      <div className="space-y-2">
                        <p>ไม่พบผู้ใช้งานที่ตรงกับเงื่อนไขการค้นหา</p>
                        <Button variant="outline" size="sm" onClick={clearFilters}>
                          ล้างตัวค้นหา
                        </Button>
                      </div>
                    ) : (
                      "ไม่พบข้อมูลผู้ใช้"
                    )}
                  </td>
                </tr>
              ) : (
                sortedUsers.map((user) => (
                  <tr key={user.id} className="border-b border-slate-200 dark:border-slate-800 hover:bg-muted/30">
                    <td className="p-4">
                      <div className="font-medium text-foreground truncate" title={user.full_name}>{user.full_name}</div>
                    </td>
                    <td className="p-4 text-muted-foreground truncate" title={`@${user.username}`}>@{user.username}</td>
                    <td className="p-4 text-muted-foreground">
                      <span className="block truncate" title={user.email}>{user.email}</span>
                    </td>
                    <td className="p-4">
                      {user.school_name ? (
                        <span className="block truncate text-sm text-foreground" title={user.school_name}>{user.school_name}</span>
                      ) : (
                        <span className="text-xs text-amber-700 dark:text-amber-500">ยังไม่ระบุ</span>
                      )}
                    </td>
                    <td className="p-4">
                      {isSchoolAdmin ? (
                        <span className="text-sm text-foreground">{ROLE_LABELS[user.role] ?? user.role}</span>
                      ) : (
                        <select
                          value={user.role}
                          onChange={(e) => {
                            if (window.confirm(`ต้องการเปลี่ยน role ของ ${user.full_name} เป็น ${ROLE_LABELS[e.target.value] || e.target.value}?`)) {
                              handleInlineRoleChange(user.id, e.target.value);
                            }
                          }}
                          className="w-full min-w-[90px] border border-input bg-transparent rounded-lg px-2 py-1 text-xs focus:ring-2 focus:ring-ring outline-none"
                          aria-label={`เปลี่ยนบทบาทของ ${user.full_name}`}
                        >
                          <option value="admin">ผู้ดูแลระบบ</option>
                          <option value="school_admin">ผู้ดูแลโรงเรียน</option>
                          <option value="teacher">ครู</option>
                          <option value="viewer">ผู้ชม</option>
                        </select>
                      )}
                    </td>
                    <td className="p-4 text-center">
                      <span className={`inline-flex items-center whitespace-nowrap px-2 py-1 rounded-full text-xs font-medium ${
                        user.is_active ? 'bg-green-100 text-green-700 dark:bg-green-950/60 dark:text-green-300' : 'bg-red-100 text-red-700 dark:bg-red-950/60 dark:text-red-300'
                      }`}>
                        {user.is_active ? 'ใช้งาน' : 'ปิดใช้งาน'}
                      </span>
                    </td>
                    {!isSchoolAdmin && (
                      <td className="p-4">
                        <div className="flex items-center justify-center gap-2">
                          <button
                            onClick={() => handleOpenEdit(user)}
                            className="p-2 text-blue-600 dark:text-blue-400 hover:bg-blue-50 dark:hover:bg-blue-950/60 rounded-lg transition-colors"
                            title="แก้ไข"
                          >
                            <Pencil className="w-4 h-4" />
                          </button>
                          <button
                            onClick={() => handleDelete(user)}
                            className="p-2 text-red-600 dark:text-red-400 hover:bg-red-50 dark:hover:bg-red-950/60 rounded-lg transition-colors"
                            title="ลบ"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </div>
                      </td>
                    )}
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      <Modal open={modalOpen} onOpenChange={setModalOpen}>
        <ModalContent>
          <ModalHeader>
            <ModalTitle>{editingUser ? "แก้ไขผู้ใช้" : "เพิ่มผู้ใช้"}</ModalTitle>
            <ModalDescription>
              {editingUser ? "แก้ไขข้อมูลผู้ใช้" : "สร้างผู้ใช้ใหม่"}
            </ModalDescription>
          </ModalHeader>

          <div className="space-y-4 py-4">
            {formError && (
              <div className="bg-destructive/10 border border-destructive/30 text-destructive rounded-lg p-3 text-sm flex items-center gap-2">
                <AlertCircle className="w-4 h-4" />
                {formError}
              </div>
            )}

            <div className="space-y-2">
              <label className="text-sm font-medium text-foreground">ชื่อ-นามสกุล</label>
              <Input
                value={formData.full_name}
                onChange={(e) => {
                  setFormData({ ...formData, full_name: e.target.value });
                  if (fieldErrors.full_name) setFieldErrors({ ...fieldErrors, full_name: "" });
                }}
                placeholder="เช่น สมชาย ใจดี"
                error={!!fieldErrors.full_name}
              />
              {fieldErrors.full_name && (
                <p className="text-xs text-red-500">{fieldErrors.full_name}</p>
              )}
            </div>

            <div className="space-y-2">
              <label className="text-sm font-medium text-foreground">Username</label>
              <Input
                value={formData.username}
                onChange={(e) => {
                  setFormData({ ...formData, username: e.target.value });
                  if (fieldErrors.username) setFieldErrors({ ...fieldErrors, username: "" });
                }}
                placeholder="username"
                disabled={!!editingUser}
                error={!!fieldErrors.username}
              />
              {fieldErrors.username && (
                <p className="text-xs text-red-500">{fieldErrors.username}</p>
              )}
            </div>

            <div className="space-y-2">
              <label className="text-sm font-medium text-foreground">Email</label>
              <Input
                type="email"
                value={formData.email}
                onChange={(e) => {
                  setFormData({ ...formData, email: e.target.value });
                  if (fieldErrors.email) setFieldErrors({ ...fieldErrors, email: "" });
                }}
                placeholder="email@example.com"
                error={!!fieldErrors.email}
              />
              {fieldErrors.email && (
                <p className="text-xs text-red-500">{fieldErrors.email}</p>
              )}
            </div>

            <div className="space-y-2">
              <label className="text-sm font-medium text-foreground">บทบาท</label>
              <select
                value={formData.role}
                onChange={(e) => setFormData({ ...formData, role: e.target.value })}
                className="w-full h-9 rounded-md border border-input bg-transparent px-3 py-1 text-sm focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
              >
                <option value="admin">ผู้ดูแลระบบ</option>
                <option value="school_admin">ผู้ดูแลโรงเรียน</option>
                <option value="teacher">ครู</option>
                <option value="viewer">ผู้ชม</option>
              </select>
            </div>

            {!editingUser && (
              <div className="space-y-2">
                <label className="text-sm font-medium text-foreground">รหัสผ่าน</label>
                <div className="relative">
                  <Input
                    type={showPassword ? "text" : "password"}
                    value={formData.password}
                    onChange={(e) => {
                      setFormData({ ...formData, password: e.target.value });
                      if (fieldErrors.password) setFieldErrors({ ...fieldErrors, password: "" });
                    }}
                    placeholder="รหัสผ่านอย่างน้อย 8 ตัวอักษร"
                    className="pr-10"
                    error={!!fieldErrors.password}
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
                  >
                    {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                  </button>
                </div>
                {fieldErrors.password && (
                  <p className="text-xs text-red-500">{fieldErrors.password}</p>
                )}
                <p className="text-xs text-muted-foreground">
                  อย่างน้อย 8 ตัวอักษร ต้องมี A-Z, a-z, 0-9
                </p>
              </div>
            )}

            {editingUser && (
              <div className="flex items-center justify-between">
                <label className="text-sm font-medium text-foreground">เปิดใช้งาน</label>
                <Switch
                  checked={formData.is_active}
                  onCheckedChange={(checked) => setFormData({ ...formData, is_active: checked })}
                />
              </div>
            )}
          </div>

          <ModalFooter>
            <ModalClose asChild>
              <Button variant="outline" onClick={handleClose}>
                ยกเลิก
              </Button>
            </ModalClose>
            <Button
              onClick={handleSubmit}
              disabled={submitting}
              className="bg-indigo-600 hover:bg-indigo-700"
            >
              {submitting ? "กำลังบันทึก..." : (editingUser ? "บันทึก" : "สร้าง")}
            </Button>
          </ModalFooter>
        </ModalContent>
      </Modal>
    </div>
  );
}
