"use client";

import { useState, useEffect, useMemo } from "react";
import { postgresApi } from "@/lib/api";
import { Input } from "@/components/ui/input";
import { X } from "lucide-react";

interface School {
  id: string;
  name: string;
  code: string;
  school_mode_enabled: boolean;
}

export function SchoolModeSettings() {
  const [schools, setSchools] = useState<School[]>([]);
  const [loading, setLoading] = useState(true);
  const [togglingId, setTogglingId] = useState<string | null>(null);
  const [search, setSearch] = useState("");

  const fetchSchools = async () => {
    try {
      setLoading(true);
      // Why: /admin/schools is the real admin-scoped endpoint (added with
      // AdminSchoolItem schema). The previous /kru/schools call did not
      // exist and silently fell back to mock data — never showing real
      // schools or letting admins toggle actual school_mode_enabled flags.
      const response = await postgresApi.get("/admin/schools");
      setSchools(response.data);
    } catch (err) {
      console.error("Failed to fetch schools:", err);
      setSchools([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSchools();
  }, []);

  const toggleSchoolMode = async (schoolId: string, currentMode: boolean) => {
    try {
      setTogglingId(schoolId);
      await postgresApi.put(`/admin/schools/${schoolId}/mode?enabled=${!currentMode}`);
      setSchools((prev) =>
        prev.map((s) => (s.id === schoolId ? { ...s, school_mode_enabled: !currentMode } : s))
      );
    } catch (err) {
      console.error("Failed to toggle school mode:", err);
      alert("ไม่สามารถเปลี่ยนโหมดโรงเรียนได้");
    } finally {
      setTogglingId(null);
    }
  };

  const q = search.trim().toLowerCase();
  const filtered = useMemo(
    () => (q ? schools.filter((s) => s.name.toLowerCase().includes(q) || s.code.toLowerCase().includes(q)) : schools),
    [schools, q]
  );
  const hasActiveSearch = q !== "";

  if (loading) {
    return (
      <div className="py-8 text-center text-gray-400">
        <div className="animate-spin inline-block w-6 h-6 border-2 border-indigo-500 border-t-transparent rounded-full mb-2" />
        <p className="text-sm">กำลังโหลด...</p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <p className="text-sm text-gray-500">
        โหมดโรงเรียน (School Mode) อนุญาตให้ครูทุกคนในโรงเรียนเข้าถึงข้อมูลนักเรียนทุกคนในโรงเรียนเดียวกัน
        แทนที่จะเห็นเฉพาะห้องเรียนที่รับผิดชอบ
      </p>

      {/* Search filter */}
      <div className="relative flex items-center w-full sm:max-w-xs">
        <Input
          type="text"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="ค้นหาโรงเรียน..."
          className="pr-8"
          aria-label="ค้นหาโรงเรียน"
        />
        {search && (
          <button
            type="button"
            onClick={() => setSearch("")}
            className="absolute right-2 text-muted-foreground hover:text-foreground transition-colors"
            title="ล้างการค้นหา"
            aria-label="ล้างการค้นหา"
          >
            <X className="w-4 h-4" />
          </button>
        )}
      </div>

      {schools.length === 0 ? (
        <div className="py-8 text-center text-gray-400 text-sm">
          ไม่พบโรงเรียนในระบบ
        </div>
      ) : hasActiveSearch && filtered.length === 0 ? (
        <div className="py-8 text-center text-gray-400 text-sm space-y-2">
          <p>ไม่พบโรงเรียนที่ตรงกับเงื่อนไขการค้นหา</p>
          <button
            type="button"
            onClick={() => setSearch("")}
            className="text-indigo-600 dark:text-indigo-400 hover:underline text-sm"
          >
            ล้างตัวค้นหา
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {filtered.map((school) => (
            <div
              key={school.id}
              className="flex items-center justify-between p-4 border border-gray-200 dark:border-slate-800 rounded-xl hover:bg-slate-50/80 dark:hover:bg-slate-800/50 transition-colors"
            >
              <div className="min-w-0">
                <div className="font-medium text-gray-800 dark:text-slate-200 truncate" title={school.name}>{school.name}</div>
                <div className="text-xs text-gray-400">รหัส: {school.code}</div>
              </div>
              <div className="flex items-center gap-3 flex-shrink-0">
                <span
                  className={`inline-flex items-center whitespace-nowrap text-xs font-medium px-2 py-1 rounded-full ${
                    school.school_mode_enabled
                      ? "bg-emerald-100 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300"
                      : "bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300"
                  }`}
                >
                  {school.school_mode_enabled ? "School Mode เปิด" : "Default Mode"}
                </span>
                <button
                  onClick={() => toggleSchoolMode(school.id, school.school_mode_enabled)}
                  disabled={togglingId === school.id}
                  className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2 ${
                    school.school_mode_enabled ? "bg-indigo-600" : "bg-gray-200"
                  } ${togglingId === school.id ? "opacity-60 cursor-not-allowed" : "cursor-pointer"}`}
                  aria-label={`สลับโหมดโรงเรียน ${school.name}`}
                >
                  <span
                    className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                      school.school_mode_enabled ? "translate-x-6" : "translate-x-1"
                    }`}
                  />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
