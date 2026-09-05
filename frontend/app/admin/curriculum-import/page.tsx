"use client";

import { useState, useEffect, useCallback } from "react";
import { ImportCard } from "@/components/ImportCard";
import { SchoolPreferenceSelector } from "@/components/SchoolPreferenceSelector";
import { postgresApi } from "@/lib/api";

type UploadType = "obec" | "moe" | "cc";

export default function CurriculumImportPage() {
  const [status, setStatus] = useState<any>(null);
  const [uploadingType, setUploadingType] = useState<UploadType | null>(null);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const fetchStatus = useCallback(async () => {
    try {
      const response = await postgresApi.get("/curriculum/status");
      setStatus(response.data);
    } catch (err) {
      console.error("Failed to fetch status:", err);
    }
  }, []);

  useEffect(() => {
    fetchStatus();
  }, [fetchStatus]);

  const handleUpload = async (file: File, type: UploadType) => {
    setError("");
    setSuccess("");
    setUploadingType(type);

    const formData = new FormData();
    formData.append("file", file);

    try {
      let endpoint = "";
      if (type === "obec" || type === "cc") {
        endpoint = "/curriculum/import/obec";
      } else {
        endpoint = "/curriculum/import/moe";
      }

      const response = await postgresApi.post(endpoint, formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });

      setSuccess(`Import ${type.toUpperCase()} สำเร็จ: เพิ่ม ${response.data.inserted || 0} รายการ`);
      await fetchStatus();
    } catch (err: any) {
      console.error("Upload failed:", err);
      setError(err.response?.data?.detail || `Import ${type.toUpperCase()} ไม่สำเร็จ`);
    } finally {
      setUploadingType(null);
    }
  };

  return (
    <div className="p-6 max-w-6xl mx-auto">
      {/* Breadcrumb */}
      <nav className="text-sm text-muted-foreground mb-2" aria-label="breadcrumb">
        <ol className="flex items-center gap-2">
          <li>Admin</li>
          <li aria-hidden>/</li>
          <li className="text-foreground font-medium">นำเข้าหลักสูตร</li>
        </ol>
      </nav>

      <h1 className="text-2xl font-bold mb-6">นำเข้าหลักสูตร <span className="text-base font-medium text-muted-foreground">(Curriculum Import)</span></h1>

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 rounded-lg p-3 text-sm mb-4">
          {error}
        </div>
      )}
      {success && (
        <div className="bg-emerald-50 border border-emerald-200 text-emerald-700 rounded-lg p-3 text-sm mb-4">
          {success}
        </div>
      )}

      {status && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
          <ImportCard
            title="OBEC"
            status={status.OBEC.count > 0 ? "success" : "none"}
            count={status.OBEC.count}
            lastSync={status.OBEC.last_sync || "Never"}
            fileType="obec"
            uploading={uploadingType === "obec"}
            onUpload={handleUpload}
          />
          <ImportCard
            title="MOE"
            status={status.MOE.count > 0 ? "success" : "none"}
            count={status.MOE.count}
            lastSync={status.MOE.last_sync || "Never"}
            fileType="moe"
            uploading={uploadingType === "moe"}
            onUpload={handleUpload}
          />
          <ImportCard
            title="Common Core"
            status={status["Common Core"].count > 0 ? "success" : "none"}
            count={status["Common Core"].count}
            lastSync={status["Common Core"].last_sync || "Never"}
            fileType="cc"
            uploading={uploadingType === "cc"}
            onUpload={handleUpload}
          />
        </div>
      )}

      <div className="bg-white rounded-xl p-6 shadow-sm">
        <h2 className="text-lg font-semibold mb-4">🏫 ตั้งค่ามาตรฐานต่อโรงเรียน</h2>
        <SchoolPreferenceSelector />
      </div>
    </div>
  );
}
