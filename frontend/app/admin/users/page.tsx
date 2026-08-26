"use client";

import { useState, useEffect } from "react";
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
import { Plus, Pencil, Trash2, AlertCircle, Users, Eye, EyeOff } from "lucide-react";
import { toast } from "@/lib/store/toast-store";

interface User {
  id: string;
  email: string;
  username: string;
  full_name: string;
  role: string;
  is_active: boolean;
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

  return (
    <div className="p-6 max-w-6xl mx-auto">
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-2">
          <Users className="w-6 h-6 text-indigo-600" />
          <h1 className="text-2xl font-bold">จัดการผู้ใช้</h1>
        </div>
        <Button onClick={handleOpenAdd} className="bg-indigo-600 hover:bg-indigo-700">
          <Plus className="w-4 h-4 mr-2" />
          เพิ่มผู้ใช้
        </Button>
      </div>

      {error && (
        <div className="bg-destructive/10 border border-destructive/30 text-destructive rounded-lg p-4 mb-6">
          {error}
        </div>
      )}

      <div className="bg-card rounded-xl shadow-sm border border-border overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-muted/50 border-b border-border">
                <th className="text-left p-4 font-medium text-muted-foreground">ชื่อ</th>
                <th className="text-left p-4 font-medium text-muted-foreground">ชื่อผู้ใช้</th>
                <th className="text-left p-4 font-medium text-muted-foreground">อีเมล</th>
                <th className="text-left p-4 font-medium text-muted-foreground">บทบาท</th>
                <th className="text-left p-4 font-medium text-muted-foreground">สถานะ</th>
                <th className="text-left p-4 font-medium text-muted-foreground">การจัดการ</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={6} className="p-8 text-center text-muted-foreground">
                    <div className="animate-spin inline-block w-6 h-6 border-2 border-indigo-500 border-t-transparent rounded-full mb-2" />
                    <p>กำลังโหลด...</p>
                  </td>
                </tr>
              ) : users.length === 0 ? (
                <tr>
                  <td colSpan={6} className="p-8 text-center text-muted-foreground">
                    ไม่พบข้อมูลผู้ใช้
                  </td>
                </tr>
              ) : (
                users.map((user) => (
                  <tr key={user.id} className="border-b border-border/50 hover:bg-muted/30">
                    <td className="p-4">
                      <div className="font-medium text-foreground">{user.full_name}</div>
                    </td>
                    <td className="p-4 text-muted-foreground">@{user.username}</td>
                    <td className="p-4 text-muted-foreground">{user.email}</td>
                    <td className="p-4">
                      <span className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-medium border ${
                        user.role === 'admin' ? 'bg-purple-100 text-purple-700 border-purple-200 dark:bg-purple-950/60 dark:text-purple-300 dark:border-purple-800' :
                        user.role === 'school_admin' ? 'bg-blue-100 text-blue-700 border-blue-200 dark:bg-blue-950/60 dark:text-blue-300 dark:border-blue-800' :
                        user.role === 'teacher' ? 'bg-emerald-100 text-emerald-700 border-emerald-200 dark:bg-emerald-950/60 dark:text-emerald-300 dark:border-emerald-800' :
                        'bg-muted text-muted-foreground border-border'
                      }`}>
                        {ROLE_LABELS[user.role] || user.role}
                      </span>
                    </td>
                    <td className="p-4">
                      <span className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-medium ${
                        user.is_active ? 'bg-green-100 text-green-700 dark:bg-green-950/60 dark:text-green-300' : 'bg-red-100 text-red-700 dark:bg-red-950/60 dark:text-red-300'
                      }`}>
                        {user.is_active ? 'ใช้งาน' : 'ปิดใช้งาน'}
                      </span>
                    </td>
                    <td className="p-4">
                      <div className="flex items-center gap-2">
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
