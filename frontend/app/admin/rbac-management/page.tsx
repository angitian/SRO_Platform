"use client";

import { useState, useEffect } from "react";
import { UserTable } from "@/components/UserTable";
import { TeacherClassroomAssignmentForm } from "@/components/TeacherClassroomAssignmentForm";
import { SchoolModeSettings } from "@/components/SchoolModeSettings";
import { postgresApi } from "@/lib/api";
import { toast } from "@/lib/store/toast-store";

interface User {
  id: string;
  email: string;
  username: string;
  full_name: string;
  role: string;
  is_active: boolean;
}

export default function RBACManagementPage() {
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchUsers = async () => {
    try {
      setLoading(true);
      const response = await postgresApi.get("/admin/users");
      setUsers(response.data);
      setError("");
    } catch (err) {
      setError("ไม่สามารถดึงข้อมูลผู้ใช้ได้");
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchUsers();
  }, []);

  const handleRoleChange = async (userId: string, newRole: string) => {
    try {
      await postgresApi.put(`/admin/users/${userId}/role?role=${newRole}`);
      await fetchUsers();
    } catch (err) {
      console.error("Failed to update role:", err);
      toast.error("เปลี่ยนบทบาทไม่สำเร็จ", "ไม่สามารถเปลี่ยน role ได้");
    }
  };

  return (
    <div className="p-6 max-w-6xl mx-auto">
      <h1 className="text-2xl font-bold mb-6">🔐 จัดการสิทธิ์และโหมดโรงเรียน</h1>

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 rounded-lg p-4 mb-6">
          {error}
        </div>
      )}

      <div className="bg-white rounded-xl p-6 shadow-sm mb-6">
        <h2 className="text-lg font-semibold mb-4">👥 จัดการผู้ใช้</h2>
        <UserTable users={users} onRoleChange={handleRoleChange} loading={loading} />
      </div>

      <div className="bg-white rounded-xl p-6 shadow-sm mb-6">
        <h2 className="text-lg font-semibold mb-4">🏫 กำหนดครู → ห้องเรียน</h2>
        <TeacherClassroomAssignmentForm />
      </div>

      <div className="bg-white rounded-xl p-6 shadow-sm mb-6">
        <h2 className="text-lg font-semibold mb-4">⚙️ ตั้งค่าโหมดโรงเรียน</h2>
        <SchoolModeSettings />
      </div>
    </div>
  );
}
