"use client";

import { useState } from "react";
import { postgresApi } from "@/lib/api";
import { keyStorage } from "@/lib/keyStorage";

export function SchoolKeyGenerator() {
  const [key, setKey] = useState<string | null>(null);
  const [keyVersion, setKeyVersion] = useState<number | null>(null);
  const [loading, setLoading] = useState(false);
  const [schoolId, setSchoolId] = useState("");
  const [error, setError] = useState("");

  const handleGenerate = async () => {
    if (!schoolId) return;
    setError("");
    setLoading(true);
    try {
      const response = await postgresApi.post(
        `/encryption/school-key/generate?school_id=${encodeURIComponent(schoolId)}`
      );
      const data = response.data;
      setKey(data.key);
      setKeyVersion(data.key_version);

      // Save to localStorage
      keyStorage.storeSchoolKey(schoolId, data.key, data.key_version);
    } catch (err: any) {
      console.error("Failed to generate school key:", err);
      setError(err.response?.data?.detail || "ไม่สามารถสร้าง School Key ได้ (ต้องเป็น Admin หรือ School Admin)");
    } finally {
      setLoading(false);
    }
  };

  const handleDownload = () => {
    if (!key) return;
    const blob = new Blob([key], { type: "text/plain" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `school-key-v${keyVersion || 1}.key`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-4">
      <p className="text-sm text-gray-500">
        Key สำหรับเข้ารหัสข้อมูลนักเรียนแบบโรงเรียน (School Mode)
        เมื่อเปิด School Mode ครูทุกคนต้องใช้ key นี้ร่วมกัน
      </p>

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 rounded-lg p-3 text-sm">
          {error}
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
        onClick={handleGenerate}
        disabled={loading || !schoolId}
        className="w-full bg-gradient-to-r from-blue-600 to-cyan-600 hover:from-blue-700 hover:to-cyan-700 text-white font-semibold text-sm py-2.5 rounded-xl flex items-center justify-center gap-2 transition-all disabled:opacity-60"
      >
        {loading ? (
          <>
            <span className="animate-spin inline-block w-4 h-4 border-2 border-white border-t-transparent rounded-full" />
            กำลังสร้าง...
          </>
        ) : (
          "สร้าง School Key"
        )}
      </button>

      {key && (
        <div className="bg-amber-50 border border-amber-200 rounded-xl p-4">
          <p className="text-sm text-amber-800 mb-2 font-medium">
            ⚠️ บันทึก key นี้อย่างปลอดภัย จะไม่สามารถแสดงได้อีกครั้ง
          </p>
          <div className="bg-white p-3 rounded-lg border mb-3">
            <code className="text-xs break-all font-mono text-gray-700">{key}</code>
          </div>
          <div className="text-xs text-amber-600 mb-3">
            Key Version: {keyVersion} | บันทึกลง browser แล้ว (localStorage)
          </div>
          <button
            onClick={handleDownload}
            className="bg-emerald-600 hover:bg-emerald-700 text-white text-sm font-medium px-4 py-2 rounded-lg transition-colors flex items-center gap-2"
          >
            📥 ดาวน์โหลด Key File
          </button>
        </div>
      )}
    </div>
  );
}
