"use client";

import { useState } from "react";
import { postgresApi } from "@/lib/api";

const STANDARDS = ["OBEC", "MOE", "Common Core"] as const;

export function SchoolPreferenceSelector() {
  const [selectedStandards, setSelectedStandards] = useState<string[]>(["OBEC", "MOE"]);
  const [schoolId, setSchoolId] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const handleToggle = (standard: string) => {
    setSelectedStandards(prev =>
      prev.includes(standard)
        ? prev.filter(s => s !== standard)
        : [...prev, standard]
    );
  };

  const handleSave = async () => {
    if (!schoolId) return;
    setError("");
    setSuccess("");
    setLoading(true);

    try {
      await postgresApi.post("/curriculum/school-preferences", {
        school_id: schoolId,
        standards: selectedStandards,
      });
      setSuccess(`บันทึกมาตรฐานสำหรับโรงเรียนแล้ว: ${selectedStandards.join(", ")}`);
    } catch (err: any) {
      console.error("Save failed:", err);
      setError(err.response?.data?.detail || "ไม่สามารถบันทึกได้");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-4">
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

      <input
        type="text"
        value={schoolId}
        onChange={(e) => setSchoolId(e.target.value)}
        placeholder="School ID (UUID)"
        className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-300 outline-none"
      />
      <div className="space-y-2">
        {STANDARDS.map(standard => (
          <label
            key={standard}
            className="flex items-center gap-3 p-2 rounded-lg hover:bg-gray-50 cursor-pointer transition-colors"
          >
            <input
              type="checkbox"
              checked={selectedStandards.includes(standard)}
              onChange={() => handleToggle(standard)}
              className="w-4 h-4 rounded border-gray-300 text-indigo-600 focus:ring-indigo-500"
            />
            <span className="text-sm text-gray-700">{standard}</span>
          </label>
        ))}
      </div>
      <button
        onClick={handleSave}
        disabled={loading || !schoolId}
        className="w-full bg-gradient-to-r from-indigo-600 to-blue-600 hover:from-indigo-700 hover:to-blue-700 disabled:opacity-50 text-white font-semibold text-sm py-2.5 rounded-xl transition-all flex items-center justify-center gap-2"
      >
        {loading ? (
          <>
            <span className="animate-spin inline-block w-4 h-4 border-2 border-white border-t-transparent rounded-full" />
            กำลังบันทึก...
          </>
        ) : (
          "💾 บันทึก Preferences"
        )}
      </button>
    </div>
  );
}
