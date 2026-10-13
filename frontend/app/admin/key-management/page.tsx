"use client";

import { useState, useEffect } from "react";
import { TeacherKeyGenerator } from "@/components/TeacherKeyGenerator";
import { SchoolKeyGenerator } from "@/components/SchoolKeyGenerator";
import { KeyMigrationTool } from "@/components/KeyMigrationTool";
import { KeyUploadForm } from "@/components/KeyUploadForm";
import { ExistingTeacherKeys } from "@/components/ExistingTeacherKeys";
import { postgresApi } from "@/lib/api";
import { Shield, AlertCircle } from "lucide-react";

type UserRole = "admin" | "school_admin" | "teacher" | "viewer" | "mep_head" | "academic_head" | "director";

export default function KeyManagementPage() {
  const [userRole, setUserRole] = useState<UserRole>("teacher");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchUserRole();
  }, []);

  const fetchUserRole = async () => {
    try {
      // Phase 2.1: token is in httpOnly cookie; postgresApi sends it via withCredentials.
      const response = await postgresApi.get("/auth/me");
      console.log("Auth response:", response.data);
      
      let role: UserRole = "teacher"; // default fallback
      
      if (response.data.role && ["admin", "school_admin", "teacher", "viewer"].includes(response.data.role)) {
        role = response.data.role as UserRole;
      } else if (response.data.is_superuser) {
        role = "admin";
      }
      
      console.log("Determined role:", role);
      setUserRole(role);
    } catch (error) {
      console.error("Failed to fetch user role:", error);
      setUserRole("teacher");
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="p-6 max-w-6xl mx-auto flex items-center justify-center min-h-[400px]">
        <div className="text-muted-foreground">กำลังโหลด...</div>
      </div>
    );
  }

  const canGenerateSchoolKey = userRole === "admin" || userRole === "school_admin";
  const canMigrateToSchoolMode = userRole === "admin" || userRole === "school_admin";

  return (
    <div className="p-6 max-w-6xl mx-auto">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">🔐 จัดการกุญแจ <span className="text-base font-medium text-muted-foreground">(Key Management)</span></h1>
        <div className="flex items-center gap-2 px-3 py-1.5 bg-muted rounded-lg text-sm">
          <Shield className="h-4 w-4 text-muted-foreground" />
          <span className="font-medium text-foreground">
            Role: {userRole === "admin" ? "Admin (Master)" : userRole === "school_admin" ? "School Admin" : userRole === "teacher" ? "Teacher" : "Viewer"}
          </span>
        </div>
      </div>

      {/* Role-based info banner */}
      {userRole === "teacher" && (
        <div className="mb-6 bg-blue-50 dark:bg-blue-950/40 border border-blue-200 dark:border-blue-800 rounded-lg p-4 flex items-start gap-3">
          <AlertCircle className="h-5 w-5 text-blue-600 dark:text-blue-400 flex-shrink-0 mt-0.5" />
          <div className="text-sm text-blue-800 dark:text-blue-200">
            <p className="font-medium mb-1">Teacher Mode</p>
            <p>คุณสามารถสร้าง Teacher Key ของตัวเองเพื่อเข้าถึงข้อมูลนักเรียนในห้องเรียนที่สอน</p>
          </div>
        </div>
      )}

      {userRole === "school_admin" && (
        <div className="mb-6 bg-purple-50 dark:bg-purple-950/40 border border-purple-200 dark:border-purple-800 rounded-lg p-4 flex items-start gap-3">
          <AlertCircle className="h-5 w-5 text-purple-600 dark:text-purple-400 flex-shrink-0 mt-0.5" />
          <div className="text-sm text-purple-800 dark:text-purple-200">
            <p className="font-medium mb-1">School Admin Mode</p>
            <p>คุณสามารถสร้าง School Key สำหรับโรงเรียนของคุณ และย้ายข้อมูลไปเป็น School Mode</p>
          </div>
        </div>
      )}

      {userRole === "admin" && (
        <div className="mb-6 bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 rounded-lg p-4 flex items-start gap-3">
          <AlertCircle className="h-5 w-5 text-emerald-600 dark:text-emerald-400 flex-shrink-0 mt-0.5" />
          <div className="text-sm text-emerald-800 dark:text-emerald-200">
            <p className="font-medium mb-1">Admin (Master) Mode</p>
            <p>คุณมีสิทธิ์เข้าถึงทุกโรงเรียน สามารถสร้าง School Key และย้ายข้อมูลได้ทุกโรงเรียน</p>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        {/* Teacher Key - Available for all roles */}
        <div className="bg-card rounded-xl p-6 shadow-sm border border-border space-y-4">
          <h2 className="text-lg font-semibold">🔑 Teacher Key ในเครื่องนี้</h2>
          <ExistingTeacherKeys />
          <div className="pt-2 border-t border-border">
            <h2 className="text-lg font-semibold mb-4">👨‍🏫 สร้าง Teacher Key ใหม่</h2>
            <TeacherKeyGenerator />
          </div>
        </div>

        {/* School Key - Admin and School Admin only */}
        <div className="bg-card rounded-xl p-6 shadow-sm border border-border">
          <h2 className="text-lg font-semibold mb-4">🏫 สร้าง School Key</h2>
          {canGenerateSchoolKey ? (
            <SchoolKeyGenerator />
          ) : (
            <div className="text-center py-8 text-muted-foreground">
              <Shield className="h-12 w-12 mx-auto mb-3 text-muted-foreground/40" />
              <p className="text-sm">ต้องการสิทธิ์ School Admin หรือ Admin</p>
            </div>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Key Upload - Available for all */}
        <div className="bg-card rounded-xl p-6 shadow-sm border border-border">
          <h2 className="text-lg font-semibold mb-4">📥 นำเข้า Key File</h2>
          <KeyUploadForm />
        </div>

        {/* Migration - Admin and School Admin only */}
        <div className="bg-card rounded-xl p-6 shadow-sm border border-border">
          <h2 className="text-lg font-semibold mb-4">🔄 ย้ายเป็น School Mode</h2>
          {canMigrateToSchoolMode ? (
            <KeyMigrationTool />
          ) : (
            <div className="text-center py-8 text-muted-foreground">
              <Shield className="h-12 w-12 mx-auto mb-3 text-muted-foreground/40" />
              <p className="text-sm">ต้องการสิทธิ์ School Admin หรือ Admin</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
