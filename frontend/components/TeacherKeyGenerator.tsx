"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { postgresApi } from "@/lib/api";
import { keyring } from "@/lib/keyring";
import { keyStorage } from "@/lib/keyStorage";

interface TeacherKeyError {
  message?: string;
  action?: string;
  link?: string;
  requires_profile?: boolean;
}

export function TeacherKeyGenerator() {
  const router = useRouter();
  const [key, setKey] = useState<string | null>(null);
  const [keyVersion, setKeyVersion] = useState<number | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [errorData, setErrorData] = useState<TeacherKeyError | null>(null);
  const [exportPassword, setExportPassword] = useState("");
  const [exportLoading, setExportLoading] = useState(false);

  const handleGenerate = async () => {
    setError("");
    setErrorData(null);
    setLoading(true);
    try {
      const response = await postgresApi.post("/encryption/teacher-key/generate");
      const data = response.data;
      setKey(data.key);
      setKeyVersion(data.key_version);

      // Fetch teacher profile to get the real teacher ID
      const profileResponse = await postgresApi.post("/kru/teacher-profile");
      const teacherId = profileResponse.data.id;

      // Save to versioned keyring
      keyring.storeKey(teacherId, data.key_version, data.key);
    } catch (err: any) {
      console.error("Failed to generate key:", err);
      const data = err.response?.data;
      const errorInfo: TeacherKeyError = {
        message: data?.message || data?.detail || "ไม่สามารถสร้าง key ได้",
        action: data?.action,
        link: data?.link,
        requires_profile: data?.requires_profile
      };
      setError(errorInfo.message || "ไม่สามารถสร้าง key ได้");
      setErrorData(errorInfo);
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
        `teacher-key-v${keyVersion || 1}.json`,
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
        Key สำหรับเข้ารหัสข้อมูลนักเรียนแบบครูประจำชั้น (Teacher Mode)
        เฉพาะครูที่สร้าง key เท่านั้นที่จะ decrypt ข้อมูลได้
      </p>

      {error && (
        <div className={`border rounded-lg p-3 text-sm ${errorData?.requires_profile === false ? "bg-blue-50 dark:bg-blue-950/40 border-blue-200 dark:border-blue-800 text-blue-700 dark:text-blue-300" : "bg-destructive/10 border-destructive/30 text-destructive"}`}>
          <p className="mb-2">{error}</p>
          {errorData?.link && (
            <button
              onClick={() => errorData.link && router.push(errorData.link)}
              className="w-full bg-emerald-600 hover:bg-emerald-700 text-white font-medium text-sm py-2 rounded-lg transition-colors"
            >
              {errorData.action || "สร้าง Teacher Profile"}
            </button>
          )}
          {errorData?.link === undefined && errorData?.action && (
            <button
              onClick={handleGenerate}
              disabled={loading}
              className="w-full bg-indigo-600 hover:bg-indigo-700 disabled:opacity-60 text-white font-medium text-sm py-2 rounded-lg transition-colors"
            >
              {errorData.action}
            </button>
          )}
        </div>
      )}

      <button
        onClick={handleGenerate}
        disabled={loading}
        className="w-full bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-700 hover:to-purple-700 text-white font-semibold text-sm py-2.5 rounded-xl flex items-center justify-center gap-2 transition-all disabled:opacity-60"
      >
        {loading ? (
          <>
            <span className="animate-spin inline-block w-4 h-4 border-2 border-white border-t-transparent rounded-full" />
            กำลังสร้าง...
          </>
        ) : (
          "สร้าง Teacher Key ใหม่"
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
