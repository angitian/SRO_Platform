"use client";

/**
 * AdminSchoolProvider — โรงเรียนที่ super admin เลือกทำงานอยู่ (school switcher).
 *
 * ปัญหาเดิม: backend resolver นับ admin เป็น manager ผูกโรงเรียน — ไม่มี
 * Teacher profile + มีหลายโรงเรียนที่เปิดโหมด → 403 "โปรดผูก Teacher profile".
 * แทนที่จะบังคับ admin สร้างโปรไฟล์ admin สามารถเลือกโรงเรียนที่ต้องการจัดการ
 * ได้ที่นี่ — ค่าถูก propagate เป็น ?school_id= ในทุก request (lib/api.ts);
 * backend honors it for role=admin เท่านั้น (non-admin ถูก ignore เสมอ).
 *
 * persist ที่ localStorage["sro-admin-school"] — เคารพตัวเลือกข้ามเซสชัน
 * แต่ไม่มีผลกับผู้ใช้ที่ไม่ใช่ admin (scope ถูก clear จาก interceptor).
 */
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { useAuthStore } from "@/lib/store/auth-store";
import { setAdminSchoolScope } from "@/lib/api";

const STORAGE_ID = "sro-admin-school-id";
const STORAGE_NAME = "sro-admin-school-name";

interface AdminSchoolContextState {
  /** Real role is "admin" — the selector should render. */
  isAdmin: boolean;
  adminSchoolId: string | null;
  adminSchoolName: string | null;
  /** Admin must pick a school before school-bound modules can render data. */
  needsSchoolSelection: boolean;
  selectSchool: (id: string | null, name?: string | null) => void;
}

const AdminSchoolContext = createContext<AdminSchoolContextState | null>(null);

export function AdminSchoolProvider({ children }: { children: ReactNode }) {
  // ใช้ role จริง (ไม่ใช่ effective/preview) — backend เห็น role จริงเสมอ
  const isAdmin = useAuthStore((s) => s.user?.role === "admin");
  const [adminSchoolId, setAdminSchoolId] = useState<string | null>(null);
  const [adminSchoolName, setAdminSchoolName] = useState<string | null>(null);

  // hydrate persisted selection (mount only)
  useEffect(() => {
    try {
      setAdminSchoolId(localStorage.getItem(STORAGE_ID));
      setAdminSchoolName(localStorage.getItem(STORAGE_NAME));
    } catch {
      // storage unavailable (private mode) — session-only selection
    }
  }, []);

  // push the selection into the axios interceptor; clear it for non-admins
  useEffect(() => {
    setAdminSchoolScope(isAdmin ? adminSchoolId : null);
    return () => setAdminSchoolScope(null);
  }, [isAdmin, adminSchoolId]);

  const selectSchool = useCallback((id: string | null, name: string | null = null) => {
    setAdminSchoolId(id);
    setAdminSchoolName(name);
    try {
      if (id) {
        localStorage.setItem(STORAGE_ID, id);
        if (name) localStorage.setItem(STORAGE_NAME, name);
        else localStorage.removeItem(STORAGE_NAME);
      } else {
        localStorage.removeItem(STORAGE_ID);
        localStorage.removeItem(STORAGE_NAME);
      }
    } catch {
      // storage unavailable — keep in-memory state
    }
  }, []);

  const value = useMemo<AdminSchoolContextState>(
    () => ({
      isAdmin,
      adminSchoolId,
      adminSchoolName,
      needsSchoolSelection: isAdmin && !adminSchoolId,
      selectSchool,
    }),
    [isAdmin, adminSchoolId, adminSchoolName, selectSchool]
  );

  return (
    <AdminSchoolContext.Provider value={value}>
      {children}
    </AdminSchoolContext.Provider>
  );
}

export function useAdminSchool(): AdminSchoolContextState {
  const ctx = useContext(AdminSchoolContext);
  if (!ctx) throw new Error("useAdminSchool ต้องใช้ภายใน <AdminSchoolProvider>");
  return ctx;
}
