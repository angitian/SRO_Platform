"use client";

import { useState, useRef, ChangeEvent } from "react";
import { keyring } from "@/lib/keyring";
import { keyStorage } from "@/lib/keyStorage";
import { postgresApi } from "@/lib/api";

export function KeyUploadForm() {
  const [teacherKeyFile, setTeacherKeyFile] = useState<File | null>(null);
  const [schoolKeyFile, setSchoolKeyFile] = useState<File | null>(null);
  const [schoolId, setSchoolId] = useState("");
  const [teacherKeyPreview, setTeacherKeyPreview] = useState("");
  const [schoolKeyPreview, setSchoolKeyPreview] = useState("");
  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState("");
  const [error, setError] = useState("");

  const teacherInputRef = useRef<HTMLInputElement>(null);
  const schoolInputRef = useRef<HTMLInputElement>(null);

  const handleTeacherFileChange = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setTeacherKeyFile(file);
    const text = await keyring.importKeyFile(file);
    setTeacherKeyPreview(text.slice(0, 20) + "...");
  };

  const handleSchoolFileChange = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setSchoolKeyFile(file);
    const text = await keyStorage.importKeyFile(file);
    setSchoolKeyPreview(text.slice(0, 20) + "...");
  };

  const handleImportTeacherKey = async () => {
    if (!teacherKeyFile) return;
    setError("");
    setSuccess("");
    setLoading(true);

    try {
      const keyText = await keyring.importKeyFile(teacherKeyFile);

      // Verify key with backend
      const response = await postgresApi.post("/encryption/teacher-key/verify", {
        key_b64: keyText,
      });

      if (response.data.valid) {
        // Fetch teacher profile to get the real teacher ID
        const profileResponse = await postgresApi.post("/kru/teacher-profile");
        const teacherId = profileResponse.data.id;

        // Save to versioned keyring
        keyring.storeKey(teacherId, response.data.key_version, keyText);
        setSuccess(`Teacher Key (v${response.data.key_version}) บันทึกเรียบร้อย`);
        setTeacherKeyFile(null);
        setTeacherKeyPreview("");
        if (teacherInputRef.current) teacherInputRef.current.value = "";
      } else {
        setError("Key ไม่ถูกต้อง หรือหมดอายุแล้ว");
      }
    } catch (err: any) {
      console.error("Teacher key import failed:", err);
      setError(err.response?.data?.detail || "ไม่สามารถ import Teacher Key ได้");
    } finally {
      setLoading(false);
    }
  };

  const handleImportSchoolKey = async () => {
    if (!schoolKeyFile || !schoolId) return;
    setError("");
    setSuccess("");
    setLoading(true);

    try {
      const keyText = await keyStorage.importKeyFile(schoolKeyFile);

      // Verify key with backend
      const response = await postgresApi.post("/encryption/school-key/verify", {
        school_id: schoolId,
        key_b64: keyText,
      });

      if (response.data.valid) {
        keyStorage.storeSchoolKey(schoolId, keyText, response.data.key_version);
        setSuccess(`School Key (v${response.data.key_version}) บันทึกเรียบร้อย`);
        setSchoolKeyFile(null);
        setSchoolKeyPreview("");
        setSchoolId("");
        if (schoolInputRef.current) schoolInputRef.current.value = "";
      } else {
        setError("School Key ไม่ถูกต้อง หรือหมดอายุแล้ว");
      }
    } catch (err: any) {
      console.error("School key import failed:", err);
      setError(err.response?.data?.detail || "ไม่สามารถ import School Key ได้");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      {error && (
        <div className="bg-destructive/10 border border-destructive/30 text-destructive rounded-lg p-3 text-sm">
          {error}
        </div>
      )}
      {success && (
        <div className="bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 text-emerald-700 dark:text-emerald-300 rounded-lg p-3 text-sm">
          {success}
        </div>
      )}

      {/* Teacher Key Upload */}
      <div className="border border-border rounded-xl p-4">
        <h3 className="text-sm font-medium text-foreground mb-2">🔑 นำเข้า Teacher Key</h3>
        <p className="text-xs text-muted-foreground mb-3">
          สำหรับครูที่ต้องการเข้าถึงข้อมูลนักเรียน (Teacher Mode)
        </p>
        <input
          ref={teacherInputRef}
          type="file"
          accept=".key"
          onChange={handleTeacherFileChange}
          className="w-full text-sm text-muted-foreground file:mr-3 file:py-1.5 file:px-3 file:rounded-lg file:border-0 file:text-xs file:font-medium file:bg-indigo-50 dark:file:bg-indigo-950/60 file:text-indigo-700 dark:file:text-indigo-300 hover:file:bg-indigo-100 dark:hover:file:bg-indigo-900/60 mb-3"
        />
        {teacherKeyPreview && (
          <div className="text-xs text-muted-foreground mb-2">Preview: {teacherKeyPreview}</div>
        )}
        <button
          onClick={handleImportTeacherKey}
          disabled={!teacherKeyFile || loading}
          className="w-full bg-indigo-600 hover:bg-indigo-700 disabled:bg-muted text-white text-sm font-medium py-2 rounded-lg transition-colors"
        >
          {loading ? "กำลังตรวจสอบ..." : "นำเข้า Teacher Key"}
        </button>
      </div>

      {/* School Key Upload */}
      <div className="border border-border rounded-xl p-4">
        <h3 className="text-sm font-medium text-foreground mb-2">🏫 นำเข้า School Key</h3>
        <p className="text-xs text-muted-foreground mb-3">
          สำหรับโรงเรียนที่เปิด School Mode (ใช้ร่วมกันทั้งโรงเรียน)
        </p>
        <input
          type="text"
          value={schoolId}
          onChange={(e) => setSchoolId(e.target.value)}
          placeholder="School ID"
          className="w-full border border-input bg-transparent rounded-lg px-3 py-2 text-sm mb-3 focus:ring-2 focus:ring-ring outline-none"
        />
        <input
          ref={schoolInputRef}
          type="file"
          accept=".key"
          onChange={handleSchoolFileChange}
          className="w-full text-sm text-muted-foreground file:mr-3 file:py-1.5 file:px-3 file:rounded-lg file:border-0 file:text-xs file:font-medium file:bg-cyan-50 dark:file:bg-cyan-950/60 file:text-cyan-700 dark:file:text-cyan-300 hover:file:bg-cyan-100 dark:hover:file:bg-cyan-900/60 mb-3"
        />
        {schoolKeyPreview && (
          <div className="text-xs text-muted-foreground mb-2">Preview: {schoolKeyPreview}</div>
        )}
        <button
          onClick={handleImportSchoolKey}
          disabled={!schoolKeyFile || !schoolId || loading}
          className="w-full bg-cyan-600 hover:bg-cyan-700 disabled:bg-muted text-white text-sm font-medium py-2 rounded-lg transition-colors"
        >
          {loading ? "กำลังตรวจสอบ..." : "นำเข้า School Key"}
        </button>
      </div>
    </div>
  );
}
