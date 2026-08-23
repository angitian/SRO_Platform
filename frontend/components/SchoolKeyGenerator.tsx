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
  const [exportPassword, setExportPassword] = useState("");
  const [exportLoading, setExportLoading] = useState(false);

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

  const handleDownload = async () => {
    if (!key) return;
    if (!exportPassword || exportPassword.length < 8) {
      setError("รหัสผ่านต้องมีอย่างน้อย 8 ตัวอักษร");
      return;
    }
    setExportLoading(true);
    setError("");
    try {
      await keyStorage.exportKeyFileProtected(
        key,
        `school-key-v${keyVersion || 1}.json`,
        exportPassword
      );
      setExportPassword("");
    } catch (err: any) {
      setError(err.message || "ไม่สามารถส่งออก key ได้");
    } finally {
      setExportLoading(false);
    }
  };

  return (
    <div className="space-y-4">
      <p className="text-sm text-muted-foreground">
        Key สำหรับเข้ารหัสข้อมูลนักเรียนแบบโรงเรียน (School Mode)
        เมื่อเปิด School Mode ครูทุกคนต้องใช้ key นี้ร่วมกัน
      </p>

      {error && (
        <div className="bg-destructive/10 border border-destructive/30 text-destructive rounded-lg p-3 text-sm">
          {error}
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
        <div className="bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 rounded-xl p-4">
          <p className="text-sm text-amber-800 dark:text-amber-300 mb-2 font-medium">
            ⚠️ บันทึก key นี้อย่างปลอดภัย จะไม่สามารถแสดงได้อีกครั้ง
          </p>
          <div className="bg-card p-3 rounded-lg border border-border mb-3">
            <code className="text-xs break-all font-mono text-muted-foreground">{key}</code>
          </div>
          <div className="text-xs text-amber-600 dark:text-amber-400 mb-3">
            Key Version: {keyVersion} | บันทึกลง browser แล้ว (localStorage)
          </div>
          <div className="space-y-2 mb-3">
            <label className="text-xs text-amber-700 dark:text-amber-400 font-medium">
              รหัสผ่านสำหรับเข้ารหัสไฟล์ Key (อย่างน้อย 8 ตัวอักษร)
            </label>
            <input
              type="password"
              value={exportPassword}
              onChange={(e) => setExportPassword(e.target.value)}
              placeholder="ตั้งรหัสผ่านเพื่อปกป้องไฟล์ Key"
              className="w-full border border-amber-300 dark:border-amber-700 bg-card rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-amber-400 outline-none"
            />
          </div>
          <button
            onClick={handleDownload}
            disabled={!exportPassword || exportPassword.length < 8 || exportLoading}
            className="bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white text-sm font-medium px-4 py-2 rounded-lg transition-colors flex items-center gap-2 w-full justify-center"
          >
            {exportLoading ? (
              <>
                <span className="animate-spin inline-block w-4 h-4 border-2 border-white border-t-transparent rounded-full" />
                กำลังเข้ารหัส...
              </>
            ) : (
              "📥 ดาวน์โหลด Key File (เข้ารหัส)"
            )}
          </button>
        </div>
      )}
    </div>
  );
}
