"use client";

import { useState, useRef, ChangeEvent } from "react";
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
    const text = await keyStorage.importKeyFile(file);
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
      const keyText = await keyStorage.importKeyFile(teacherKeyFile);

      // Verify key with backend
      const response = await postgresApi.post("/encryption/teacher-key/verify", {
        teacher_id: "current",
        key_b64: keyText,
      });

      if (response.data.valid) {
        keyStorage.storeTeacherKey("current", keyText, response.data.key_version);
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
        <div className="bg-red-50 border border-red-200 text-red-700 rounded-lg p-3 text-sm">
          {error}
        </div>
      )}
      {success && (
        <div className="bg-emerald-50 border border-emerald-200 text-emerald-700 rounded-lg p-3 text-sm">
          {success}
        </div>
      )}

      {/* Teacher Key Upload */}
      <div className="border border-gray-200 rounded-xl p-4">
        <h3 className="text-sm font-medium text-gray-800 mb-2">🔑 นำเข้า Teacher Key</h3>
        <p className="text-xs text-gray-500 mb-3">
          สำหรับครูที่ต้องการเข้าถึงข้อมูลนักเรียน (Teacher Mode)
        </p>
        <input
          ref={teacherInputRef}
          type="file"
          accept=".key"
          onChange={handleTeacherFileChange}
          className="w-full text-sm text-gray-600 file:mr-3 file:py-1.5 file:px-3 file:rounded-lg file:border-0 file:text-xs file:font-medium file:bg-indigo-50 file:text-indigo-700 hover:file:bg-indigo-100 mb-3"
        />
        {teacherKeyPreview && (
          <div className="text-xs text-gray-500 mb-2">Preview: {teacherKeyPreview}</div>
        )}
        <button
          onClick={handleImportTeacherKey}
          disabled={!teacherKeyFile || loading}
          className="w-full bg-indigo-600 hover:bg-indigo-700 disabled:bg-gray-300 text-white text-sm font-medium py-2 rounded-lg transition-colors"
        >
          {loading ? "กำลังตรวจสอบ..." : "นำเข้า Teacher Key"}
        </button>
      </div>

      {/* School Key Upload */}
      <div className="border border-gray-200 rounded-xl p-4">
        <h3 className="text-sm font-medium text-gray-800 mb-2">🏫 นำเข้า School Key</h3>
        <p className="text-xs text-gray-500 mb-3">
          สำหรับโรงเรียนที่เปิด School Mode (ใช้ร่วมกันทั้งโรงเรียน)
        </p>
        <input
          type="text"
          value={schoolId}
          onChange={(e) => setSchoolId(e.target.value)}
          placeholder="School ID"
          className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm mb-3 focus:ring-2 focus:ring-indigo-300 outline-none"
        />
        <input
          ref={schoolInputRef}
          type="file"
          accept=".key"
          onChange={handleSchoolFileChange}
          className="w-full text-sm text-gray-600 file:mr-3 file:py-1.5 file:px-3 file:rounded-lg file:border-0 file:text-xs file:font-medium file:bg-cyan-50 file:text-cyan-700 hover:file:bg-cyan-100 mb-3"
        />
        {schoolKeyPreview && (
          <div className="text-xs text-gray-500 mb-2">Preview: {schoolKeyPreview}</div>
        )}
        <button
          onClick={handleImportSchoolKey}
          disabled={!schoolKeyFile || !schoolId || loading}
          className="w-full bg-cyan-600 hover:bg-cyan-700 disabled:bg-gray-300 text-white text-sm font-medium py-2 rounded-lg transition-colors"
        >
          {loading ? "กำลังตรวจสอบ..." : "นำเข้า School Key"}
        </button>
      </div>
    </div>
  );
}
