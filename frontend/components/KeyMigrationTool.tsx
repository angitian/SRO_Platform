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
      <p className="text-sm text-muted-foreground">
        ย้ายข้อมูลนักเรียนจาก Teacher Key Mode → School Key Mode
        ครูทุกคนจะต้องใช้ School Key ร่วมกัน
      </p>

      {error && (
        <div className="bg-destructive/10 border border-destructive/30 text-destructive rounded-lg p-3 text-sm">
          {error}
        </div>
      )}

      {result && (
        <div className="bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 rounded-xl p-4">
          <p className="text-sm text-emerald-800 dark:text-emerald-300 font-medium">
            ✅ Migration สำเร็จ: {result.students_migrated} คน
          </p>
          <p className="text-xs text-emerald-600 dark:text-emerald-400 mt-2">
            {result.message}
          </p>
        </div>
      )}

      <input
        type="text"
        value={schoolId}
        onChange={(e) => setSchoolId(e.target.value)}
        placeholder="School ID (UUID)"
        className="w-full border border-input bg-transparent rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-ring outline-none"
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
