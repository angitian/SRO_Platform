"use client";

import { useState, useEffect } from "react";
import { postgresApi } from "@/lib/api";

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

  const fetchSchools = async () => {
    try {
      setLoading(true);
      // Note: this endpoint may need to be created in backend
      const response = await postgresApi.get("/kru/schools");
      setSchools(response.data);
    } catch (err) {
      console.error("Failed to fetch schools:", err);
      // Mock data for development
      setSchools([
        { id: "mock-1", name: "โรงเรียนตัวอย่าง A", code: "SCH001", school_mode_enabled: false },
        { id: "mock-2", name: "โรงเรียนตัวอย่าง B", code: "SCH002", school_mode_enabled: true },
      ]);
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
      <p className="text-sm text-gray-500 mb-4">
        โหมดโรงเรียน (School Mode) อนุญาตให้ครูทุกคนในโรงเรียนเข้าถึงข้อมูลนักเรียนทุกคนในโรงเรียนเดียวกัน
        แทนที่จะเห็นเฉพาะห้องเรียนที่รับผิดชอบ
      </p>

      {schools.map((school) => (
        <div
          key={school.id}
          className="flex items-center justify-between p-4 border border-gray-200 rounded-xl hover:bg-gray-50 transition-colors"
        >
          <div>
            <div className="font-medium text-gray-800">{school.name}</div>
            <div className="text-xs text-gray-400">รหัส: {school.code}</div>
          </div>
          <div className="flex items-center gap-3">
            <span
              className={`text-xs font-medium px-2 py-1 rounded-full ${
                school.school_mode_enabled
                  ? "bg-emerald-100 text-emerald-700"
                  : "bg-amber-100 text-amber-700"
              }`}
            >
              {school.school_mode_enabled ? "🟢 School Mode เปิด" : "🟡 Default Mode"}
            </span>
            <button
              onClick={() => toggleSchoolMode(school.id, school.school_mode_enabled)}
              disabled={togglingId === school.id}
              className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2 ${
                school.school_mode_enabled ? "bg-indigo-600" : "bg-gray-200"
              } ${togglingId === school.id ? "opacity-60 cursor-not-allowed" : "cursor-pointer"}`}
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
  );
}
