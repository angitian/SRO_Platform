"use client";

import { useEffect, useState } from "react";
import { keyring } from "@/lib/keyring";
import { keyStorage } from "@/lib/keyStorage";
import { Shield, Download, KeyRound, AlertCircle, RefreshCw } from "lucide-react";

interface LocalKey {
  teacherId: string;
  version: number;
  key: string;
  importedAt: string;
}

/**
 * Surfaces Teacher Keys that already exist in this browser's keyring.
 *
 * Why this exists: the backend stores only a hash of each Teacher Key
 * (zero-knowledge model), so the raw key cannot be re-downloaded from the
 * server after page reload. Previously the key-management page only offered
 * "create new key", which made it look like no key existed even when one was
 * sitting in localStorage — and if the teacher cleared their cache the key
 * was gone forever with no backup. This component lists whatever is in the
 * local keyring and lets the teacher export a password-protected copy.
 */
export function ExistingTeacherKeys() {
  const [keys, setKeys] = useState<LocalKey[]>([]);
  const [loaded, setLoaded] = useState(false);
  const [exportVersion, setExportVersion] = useState<number | null>(null);
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState<string>("");

  const refresh = () => {
    setKeys(keyring.listAvailableKeys());
    setLoaded(true);
  };

  useEffect(() => {
    refresh();
  }, []);

  const handleDownload = async (k: LocalKey) => {
    if (!password || password.length < 8) {
      setStatus("รหัสผ่านต้องมีอย่างน้อย 8 ตัวอักษร");
      return;
    }
    setBusy(true);
    setExportVersion(k.version);
    setStatus("");
    try {
      await keyStorage.exportKeyFileProtected(
        k.key,
        `teacher-key-v${k.version}.json`,
        password
      );
      setPassword("");
      setStatus(`ส่งออก key v${k.version} สำเร็จ`);
    } catch (err: any) {
      setStatus(err?.message || "ส่งออก key ไม่สำเร็จ");
    } finally {
      setBusy(false);
      setExportVersion(null);
    }
  };

  if (!loaded) return null;

  if (keys.length === 0) {
    return (
      <div className="rounded-xl border border-amber-200 dark:border-amber-800 bg-amber-50 dark:bg-amber-950/40 p-4">
        <div className="flex items-start gap-3">
          <AlertCircle className="h-5 w-5 text-amber-600 dark:text-amber-400 shrink-0 mt-0.5" />
          <div className="text-sm text-amber-800 dark:text-amber-300 space-y-1">
            <p className="font-medium">ยังไม่มี Teacher Key ในเครื่องนี้</p>
            <p className="text-xs">
              กด &quot;สร้าง Teacher Key ใหม่&quot ด้านล่างเพื่อสร้าง หรือนำเข้าไฟล์ Key
              ที่สำรองไว้ผ่านช่อง &quot;นำเข้า Key File&quot;
            </p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2 text-sm font-medium text-foreground">
          <Shield className="h-4 w-4 text-emerald-600 dark:text-emerald-400" />
          พบ {keys.length} key ในเครื่องนี้
        </div>
        <button
          onClick={refresh}
          className="text-xs text-muted-foreground hover:text-foreground flex items-center gap-1"
          aria-label="รีเฟรชรายการ key"
        >
          <RefreshCw className="h-3 w-3" /> รีเฟรช
        </button>
      </div>

      <div className="rounded-lg border border-blue-200 dark:border-blue-800 bg-blue-50 dark:bg-blue-950/40 p-3 text-xs text-blue-800 dark:text-blue-300">
        กุญแจเก็บอยู่ในเบราว์เซอร์เครื่องนี้เท่านั้น (localStorage) — เซิร์ฟเวอร์เก็บแค่ hash
        จึงคืนค่า key เดิมไม่ได้ กรุณาส่งออกไฟล์ Key และเก็บรหัสผ่านไว้ปลอดภัย
        หากล้าง Cache/เปลี่ยนเครื่องและไม่มีไฟล์สำรอง key จะสูญหายถาวร
      </div>

      <ul className="space-y-2">
        {keys.map((k) => (
          <li
            key={`${k.teacherId}-${k.version}`}
            className="rounded-lg border border-border bg-card p-3 space-y-2"
          >
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2 min-w-0">
                <KeyRound className="h-4 w-4 text-indigo-600 dark:text-indigo-400 shrink-0" />
                <div className="min-w-0">
                  <p className="text-sm font-medium text-foreground">
                    Key Version {k.version}
                  </p>
                  <p className="text-xs text-muted-foreground truncate">
                    Teacher: <code className="font-mono">{k.teacherId}</code>
                  </p>
                  {k.importedAt && (
                    <p className="text-xs text-muted-foreground">
                      นำเข้าเมื่อ {new Date(k.importedAt).toLocaleString("th-TH")}
                    </p>
                  )}
                </div>
              </div>
            </div>

            <div className="flex flex-col sm:flex-row gap-2">
              <input
                type="password"
                value={exportVersion === k.version ? password : ""}
                onChange={(e) => {
                  setExportVersion(k.version);
                  setPassword(e.target.value);
                }}
                placeholder="รหัสผ่านเพื่อเข้ารหัสไฟล์ Key (≥ 8 ตัว)"
                className="flex-1 border border-border bg-background rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-400 outline-none"
              />
              <button
                onClick={() => handleDownload(k)}
                disabled={
                  busy ||
                  (exportVersion === k.version && password.length < 8)
                }
                className="bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white text-sm font-medium px-4 py-2 rounded-lg transition-colors flex items-center gap-2 justify-center"
              >
                {busy && exportVersion === k.version ? (
                  <>
                    <span className="animate-spin inline-block w-4 h-4 border-2 border-white border-t-transparent rounded-full" />
                    กำลังเข้ารหัส...
                  </>
                ) : (
                  <>
                    <Download className="h-4 w-4" />
                    ดาวน์โหลด
                  </>
                )}
              </button>
            </div>
          </li>
        ))}
      </ul>

      {status && (
        <p className="text-xs text-muted-foreground">{status}</p>
      )}
    </div>
  );
}
