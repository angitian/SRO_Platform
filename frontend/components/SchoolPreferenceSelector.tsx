"use client";

import { useState, useEffect } from "react";
import { postgresApi } from "@/lib/api";
import { SearchableSelect, type SearchableOption } from "@/components/admin/searchable-select";

const STANDARDS = ["OBEC", "MOE", "Common Core"] as const;

interface SchoolListItem {
  id: string;
  name: string;
  code: string;
}

export function SchoolPreferenceSelector() {
  const [selectedStandards, setSelectedStandards] = useState<string[]>(["OBEC", "MOE"]);
  const [schoolId, setSchoolId] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const [schools, setSchools] = useState<SchoolListItem[]>([]);
  const [schoolsLoading, setSchoolsLoading] = useState(true);

  useEffect(() => {
    let mounted = true;
    (async () => {
      try {
        const res = await postgresApi.get("/admin/schools");
        if (mounted) setSchools(res.data);
      } catch (err) {
        console.error("Failed to fetch schools:", err);
      } finally {
        if (mounted) setSchoolsLoading(false);
      }
    })();
    return () => { mounted = false; };
  }, []);

  const schoolOptions: SearchableOption[] = schools.map((s) => ({
    value: s.id,
    label: s.name,
    subLabel: `รหัส: ${s.code}`,
  }));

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
      const school = schools.find((s) => s.id === schoolId);
      setSuccess(`บันทึกมาตรฐานสำหรับ ${school?.name || "โรงเรียน"} แล้ว: ${selectedStandards.join(", ")}`);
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

      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">โรงเรียน</label>
        <SearchableSelect
          options={schoolOptions}
          value={schoolId}
          onChange={setSchoolId}
          placeholder="เลือกโรงเรียน (ค้นหาด้วยชื่อ / รหัส)"
          loading={schoolsLoading}
          emptyText="ไม่พบโรงเรียน"
          ariaLabel="เลือกโรงเรียน"
        />
      </div>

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

      <div className="flex justify-end">
        <button
          onClick={handleSave}
          disabled={loading || !schoolId}
          className="px-6 bg-gradient-to-r from-indigo-600 to-blue-600 hover:from-indigo-700 hover:to-blue-700 disabled:opacity-50 text-white font-semibold text-sm py-2.5 rounded-xl transition-all flex items-center justify-center gap-2"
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
    </div>
  );
}
