"use client";

import { useState } from "react";
import { postgresApi } from "@/lib/api";

export function KeyMigrationTool() {
  const [schoolId, setSchoolId] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState("");

  const handleMigrate = async () => {
    if (!schoolId) return;
    if (!window.confirm(
      `ยืนยันการย้ายข้อมูลนักเรียนทั้งหมดในโรงเรียน ${schoolId} เป็น School Mode?\n\n` +
      `ครูทุกคนจะต้อง import School Key ใหม่เพื่ออ่านข้อมูลได้`
    )) return;

    setError("");
    setResult(null);
    setLoading(true);

    try {
      const response = await postgresApi.post("/encryption/migrate-to-school-mode", {
        school_id: schoolId,
      });
      setResult(response.data);
    } catch (err: any) {
      console.error("Migration failed:", err);
      setError(err.response?.data?.detail || "Migration ไม่สำเร็จ (ต้องสร้าง School Key ก่อน)");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-4">
      <p className="text-sm text-gray-500">
        ย้ายข้อมูลนักเรียนจาก Teacher Key Mode → School Key Mode
        ครูทุกคนจะต้องใช้ School Key ร่วมกัน
      </p>

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 rounded-lg p-3 text-sm">
          {error}
        </div>
      )}

      {result && (
        <div className="bg-emerald-50 border border-emerald-200 rounded-xl p-4">
          <p className="text-sm text-emerald-800 font-medium">
            ✅ Migration สำเร็จ: {result.students_migrated} คน
          </p>
          <p className="text-xs text-emerald-600 mt-2">
            {result.message}
          </p>
        </div>
      )}

      <input
        type="text"
        value={schoolId}
        onChange={(e) => setSchoolId(e.target.value)}
        placeholder="School ID (UUID)"
        className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-300 outline-none"
      />
      <button
        onClick={handleMigrate}
        disabled={loading || !schoolId}
        className="w-full bg-gradient-to-r from-orange-500 to-red-500 hover:from-orange-600 hover:to-red-600 text-white font-semibold text-sm py-2.5 rounded-xl flex items-center justify-center gap-2 transition-all disabled:opacity-60"
      >
        {loading ? (
          <>
            <span className="animate-spin inline-block w-4 h-4 border-2 border-white border-t-transparent rounded-full" />
            กำลังย้ายข้อมูล...
          </>
        ) : (
          "🔄 ย้ายเป็น School Mode"
        )}
      </button>
    </div>
  );
}
