"use client";

/**
 * AdminSchoolSelector — school switcher สำหรับ super admin ในโมดูลที่ผูกโรงเรียน.
 *
 * Renders nothing for non-admin users. For admin it lists active
 * `school_mode_enabled` schools (from /admin/schools) in a SearchableSelect —
 * the chosen id is stored in AdminSchoolContext → propagated as ?school_id=
 * by the postgresApi interceptor.
 */
import { useCallback, useEffect, useMemo, useState } from "react";
import { School } from "lucide-react";
import { postgresApi } from "@/lib/api";
import { useAdminSchool } from "@/lib/context/admin-school-context";
import { SearchableSelect, type SearchableOption } from "@/components/admin/searchable-select";

interface AdminSchoolItem {
  id: string;
  name: string;
  code?: string;
  school_mode_enabled?: boolean;
  is_active?: boolean;
}

export function AdminSchoolSelector({ className = "" }: { className?: string }) {
  const { isAdmin, adminSchoolId, selectSchool } = useAdminSchool();
  const [options, setOptions] = useState<SearchableOption[]>([]);
  const [loading, setLoading] = useState(false);

  const fetchSchools = useCallback(async () => {
    setLoading(true);
    try {
      const res = await postgresApi.get("/admin/schools");
      const items = (res.data || []) as AdminSchoolItem[];
      setOptions(
        items
          .filter((s) => s.school_mode_enabled !== false && s.is_active !== false)
          .map((s) => ({
            value: s.id,
            label: s.name,
            subLabel: s.code ? `รหัส ${s.code}` : undefined,
          }))
      );
    } catch (err) {
      console.error("Failed to load schools for admin selector:", err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (isAdmin) fetchSchools();
  }, [isAdmin, fetchSchools]);

  const onChange = useCallback(
    (value: string) => {
      const opt = options.find((o) => o.value === value);
      selectSchool(value || null, opt?.label ?? null);
    },
    [options, selectSchool]
  );

  const selectedLabel = useMemo(
    () => options.find((o) => o.value === adminSchoolId)?.label,
    [options, adminSchoolId]
  );

  if (!isAdmin) return null;

  return (
    <div className={`flex items-center gap-2 ${className}`}>
      <School className="w-4 h-4 text-slate-500 dark:text-slate-400 shrink-0" aria-hidden />
      <div className="min-w-[220px]">
        <SearchableSelect
          options={options}
          value={adminSchoolId ?? ""}
          onChange={onChange}
          placeholder="เลือกโรงเรียน…"
          loading={loading}
          emptyText="ไม่พบโรงเรียนที่เปิดโหมดโรงเรียน"
          ariaLabel="เลือกโรงเรียนที่ต้องการจัดการ"
        />
      </div>
      {adminSchoolId && selectedLabel && (
        <span className="hidden sm:inline text-xs text-slate-500 dark:text-slate-400">
          กำลังจัดการ: {selectedLabel}
        </span>
      )}
    </div>
  );
}

/**
 * Gate — เมื่อ admin ยังไม่เลือกโรงเรียน ให้แสดงการ์ดแนะนำแทน error ของ backend.
 * Non-admin renders children (school scope resolves via their Teacher profile).
 */
export function AdminSchoolGate({ children }: { children: React.ReactNode }) {
  const { isAdmin, needsSchoolSelection } = useAdminSchool();
  if (isAdmin && needsSchoolSelection) {
    return (
      <div className="rounded-xl border border-dashed border-indigo-300 dark:border-indigo-800 bg-indigo-50/50 dark:bg-indigo-950/30 p-8 text-center space-y-4">
        <div className="mx-auto w-12 h-12 rounded-full bg-indigo-100 dark:bg-indigo-900/60 flex items-center justify-center">
          <School className="w-6 h-6 text-indigo-600 dark:text-indigo-300" aria-hidden />
        </div>
        <div>
          <h3 className="text-base font-semibold text-slate-900 dark:text-white">
            เลือกโรงเรียนที่ต้องการจัดการ
          </h3>
          <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
            บัญชี super admin จัดการได้หลายโรงเรียน — เลือกโรงเรียนด้านล่างเพื่อเริ่มทำงาน
          </p>
        </div>
        <div className="max-w-sm mx-auto text-left">
          <AdminSchoolSelector />
        </div>
      </div>
    );
  }
  return <>{children}</>;
}
