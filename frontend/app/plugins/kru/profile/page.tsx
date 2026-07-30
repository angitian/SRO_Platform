"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { ArrowLeft, User, Building2, GraduationCap, Shield, Save, ExternalLink, AlertCircle, CheckCircle2 } from "lucide-react";
import { postgresApi } from "@/lib/api";

// ── Types ──────────────────────────────────────────────────────────────────
interface TeacherProfile {
  full_name: string;
  teacher_code: string;
  school_name: string;
  school_id: string;
  department: string;
  academic_rank: string;
}

// ── Constants ────────────────────────────────────────────────────────────────
const DEPARTMENTS = [
  "คณิตศาสตร์",
  "วิทยาศาสตร์",
  "ภาษาไทย",
  "สังคมศึกษา",
  "ภาษาต่างประเทศ",
  "ศิลปะ",
  "สุขศึกษาและพลศึกษา",
  "การงานอาชีพและเทคโนโลยี",
];

const ACADEMIC_RANKS = [
  "ครู",
  "ครูชำนาญการ",
  "ครูชำนาญการพิเศษ",
  "รองผู้อำนวยการ",
  "ผู้อำนวยการ",
  "ศึกษานิเทศก์",
  "รองผู้อำนวยการสำนักงานเขต",
  "ผู้อำนวยการสำนักงานเขต",
];

const STORAGE_KEY = "kru_teacher_profile";
const POWER_BI_URL = "https://app.powerbi.com/view?r=eyJrIjoiNTU0MmJkZjYtOTM2My00YzM2LWI4MTYtYzU4ZGM3ZTk5ODI1IiwidCI6IjNlYWFjYjFmLTYzMTMtNDYxNC05NzYzLWI4NDNkODgwZDYwNiIsImMiOjEwfQ%3D%3D";

// ── Main Page ──────────────────────────────────────────────────────────────
export default function TeacherProfilePage() {
  const router = useRouter();
  const [profile, setProfile] = useState<TeacherProfile>({
    full_name: "",
    teacher_code: "",
    school_name: "",
    school_id: "",
    department: "",
    academic_rank: "",
  });
  const [errors, setErrors] = useState<Partial<Record<keyof TeacherProfile, string>>>({});
  const [saved, setSaved] = useState(false);
  const [isEditing, setIsEditing] = useState(false);

  // Load from backend database (fallback to localStorage) on mount
  useEffect(() => {
    const fetchProfile = async () => {
      try {
        const res = await postgresApi.get("/teacher-profile/me");
        if (res.data) {
          const fetchedProfile: TeacherProfile = {
            full_name: res.data.full_name || "",
            teacher_code: res.data.teacher_code || "",
            school_name: res.data.school_name || "",
            school_id: res.data.school_id || "",
            department: res.data.department || "",
            academic_rank: res.data.academic_rank || "",
          };
          setProfile(fetchedProfile);
          localStorage.setItem(STORAGE_KEY, JSON.stringify(fetchedProfile));
          return;
        }
      } catch (err) {
        console.error("Failed to fetch teacher profile from backend, checking localStorage:", err);
      }

      const stored = localStorage.getItem(STORAGE_KEY);
      if (stored) {
        try {
          const parsed = JSON.parse(stored);
          setProfile(parsed);
        } catch {
          // ignore parse error
        }
      } else {
        setIsEditing(true); // Auto-edit mode if no profile exists
      }
    };

    fetchProfile();
  }, []);

  const validate = (): boolean => {
    const newErrors: Partial<Record<keyof TeacherProfile, string>> = {};

    if (!profile.full_name.trim()) {
      newErrors.full_name = "กรุณากรอกชื่อ-นามสกุล";
    }

    if (!profile.school_name.trim()) {
      newErrors.school_name = "กรุณากรอกชื่อโรงเรียน";
    }

    if (!profile.school_id.trim()) {
      newErrors.school_id = "กรุณากรอกรหัสสถานศึกษา";
    } else if (!/^\d{10}$/.test(profile.school_id.trim())) {
      newErrors.school_id = "รหัสสถานศึกษาต้องเป็นตัวเลข 10 หลักเท่านั้น";
    }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleChange = (field: keyof TeacherProfile, value: string) => {
    setProfile((prev) => ({ ...prev, [field]: value }));
    // Clear error for this field
    if (errors[field]) {
      setErrors((prev) => ({ ...prev, [field]: undefined }));
    }
    setSaved(false);
  };

  const handleSchoolIdChange = (value: string) => {
    // Only allow digits, max 10 characters
    const digitsOnly = value.replace(/\D/g, "").slice(0, 10);
    handleChange("school_id", digitsOnly);
  };

  const handleSave = async () => {
    if (!validate()) return;

    localStorage.setItem(STORAGE_KEY, JSON.stringify(profile));
    setSaved(true);
    setIsEditing(false);

    // Save/Update teacher profile in SRO DB
    try {
      await postgresApi.put("/teacher-profile/me", profile);
      console.log("Teacher profile saved successfully in backend");
    } catch (err) {
      console.error("Failed to save teacher profile in backend:", err);
    }

    // Also create KRU teacher profile
    try {
      await postgresApi.post("/kru/teacher-profile");
      console.log("KRU teacher profile created successfully");
    } catch (err) {
      console.error("Failed to create KRU teacher profile:", err);
    }

    // Auto-hide success message after 3 seconds
    setTimeout(() => setSaved(false), 3000);
  };

  const handleEdit = () => {
    setIsEditing(true);
    setSaved(false);
  };

  return (
    <div className="min-h-screen bg-slate-50">
      <div className="max-w-3xl mx-auto px-5 py-6">
        {/* Title Row */}
        <div className="flex items-center justify-between mb-6">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <User className="w-6 h-6 text-indigo-600" />
              <h1 className="text-2xl font-bold text-gray-900">
                ประวัติส่วนตัวครู
              </h1>
            </div>
            <p className="text-sm text-gray-500">
              จัดเก็บข้อมูลสำหรับ Zero-Knowledge Identity Hashing
            </p>
          </div>
          <button
            onClick={() => router.push("/plugins/kru")}
            className="flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-slate-900 bg-white border border-slate-200 hover:border-slate-300 px-4 py-2 rounded-xl transition-all"
          >
            <ArrowLeft className="w-4 h-4" />
            กลับสู่หน้าหลัก
          </button>
        </div>

        {/* Helper Box — School ID Explanation */}
        <div className="bg-blue-50 border border-blue-200 rounded-xl p-4 mb-6">
          <div className="flex items-start gap-3">
            <Shield className="w-5 h-5 text-blue-600 flex-shrink-0 mt-0.5" />
            <div>
              <h3 className="text-sm font-semibold text-blue-800 mb-1">
                ทำไมต้องใช้รหัสสถานศึกษา 10 หลัก?
              </h3>
              <p className="text-xs text-blue-700 leading-relaxed">
                รหัสสถานศึกษา 10 หลัก (รหัส SMIS สพฐ.) ถูกนำไปใช้เป็น{" "}
                <strong>School Salt</strong> ในฟังก์ชันแฮชแบบ Zero-Knowledge
                เพื่อให้รหัสอนิรนามประจำตัวนักเรียนของแต่ละโรงเรียนไม่ซ้ำกัน
                และป้องกันการถอดรหัสย้อนกลับจากฐานข้อมูลอื่น
              </p>
              <a
                href={POWER_BI_URL}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1.5 mt-2 text-xs font-medium text-blue-600 hover:text-blue-800 hover:underline"
              >
                <ExternalLink className="w-3 h-3" />
                ค้นหารหัสโรงเรียนของท่านได้ที่คลังข้อมูลสถิติ สพฐ. (Power BI)
              </a>
            </div>
          </div>
        </div>

        {/* Profile Form */}
        <Card>
          <CardContent className="p-6 space-y-5">
            {/* Full Name */}
            <div>
              <label className="flex items-center gap-1.5 text-sm font-medium text-gray-700 mb-1.5">
                <User className="w-3.5 h-3.5 text-gray-400" />
                ชื่อ-นามสกุลจริง
              </label>
              {isEditing ? (
                <>
                  <Input
                    type="text"
                    value={profile.full_name}
                    onChange={(e) => handleChange("full_name", e.target.value)}
                    placeholder="เช่น สมชาย ใจดี"
                    className={errors.full_name ? "border-red-300 focus-visible:ring-red-200" : ""}
                  />
                  {errors.full_name && (
                    <p className="text-xs text-red-500 mt-1 flex items-center gap-1">
                      <AlertCircle className="w-3 h-3" />
                      {errors.full_name}
                    </p>
                  )}
                </>
              ) : (
                <p className="text-sm text-gray-900 py-2">{profile.full_name || "-"}</p>
              )}
            </div>

            {/* Teacher Code */}
            <div>
              <label className="flex items-center gap-1.5 text-sm font-medium text-gray-700 mb-1.5">
                <GraduationCap className="w-3.5 h-3.5 text-gray-400" />
                รหัสครู/รหัสข้าราชการ
              </label>
              {isEditing ? (
                <Input
                  type="text"
                  value={profile.teacher_code}
                  onChange={(e) => handleChange("teacher_code", e.target.value)}
                  placeholder="เช่น 12345678"
                />
              ) : (
                <p className="text-sm text-gray-900 py-2">{profile.teacher_code || "-"}</p>
              )}
            </div>

            {/* School Name */}
            <div>
              <label className="flex items-center gap-1.5 text-sm font-medium text-gray-700 mb-1.5">
                <Building2 className="w-3.5 h-3.5 text-gray-400" />
                ชื่อโรงเรียน
              </label>
              {isEditing ? (
                <>
                  <Input
                    type="text"
                    value={profile.school_name}
                    onChange={(e) => handleChange("school_name", e.target.value)}
                    placeholder="เช่น โรงเรียนสมบูรณ์วิทยาคม"
                    className={errors.school_name ? "border-red-300 focus-visible:ring-red-200" : ""}
                  />
                  {errors.school_name && (
                    <p className="text-xs text-red-500 mt-1 flex items-center gap-1">
                      <AlertCircle className="w-3 h-3" />
                      {errors.school_name}
                    </p>
                  )}
                </>
              ) : (
                <p className="text-sm text-gray-900 py-2">{profile.school_name || "-"}</p>
              )}
            </div>

            {/* School ID — 10 digits only */}
            <div>
              <label className="flex items-center gap-1.5 text-sm font-medium text-gray-700 mb-1.5">
                <Shield className="w-3.5 h-3.5 text-gray-400" />
                รหัสสถานศึกษา 10 หลัก
              </label>
              {isEditing ? (
                <>
                  <Input
                    type="text"
                    inputMode="numeric"
                    value={profile.school_id}
                    onChange={(e) => handleSchoolIdChange(e.target.value)}
                    placeholder="1234567890"
                    maxLength={10}
                    className={errors.school_id ? "border-red-300 focus-visible:ring-red-200" : ""}
                  />
                  <div className="flex items-center justify-between mt-1">
                    <span className="text-xxs text-gray-400">
                      ความยาว: {profile.school_id.length}/10 หลัก
                    </span>
                    {errors.school_id && (
                      <p className="text-xs text-red-500 flex items-center gap-1">
                        <AlertCircle className="w-3 h-3" />
                        {errors.school_id}
                      </p>
                    )}
                  </div>
                </>
              ) : (
                <div className="flex items-center gap-2">
                  <p className="text-sm text-gray-900 font-mono py-2">{profile.school_id || "-"}</p>
                  {profile.school_id.length === 10 && (
                    <CheckCircle2 className="w-4 h-4 text-emerald-500" />
                  )}
                </div>
              )}
            </div>

            {/* Department */}
            <div>
              <label className="text-sm font-medium text-gray-700 mb-1.5 block">
                กลุ่มสาระการเรียนรู้
              </label>
              {isEditing ? (
                <select
                  value={profile.department}
                  onChange={(e) => handleChange("department", e.target.value)}
                  className="w-full h-10 rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
                >
                  <option value="">-- เลือกกลุ่มสาระ --</option>
                  {DEPARTMENTS.map((d) => (
                    <option key={d} value={d}>{d}</option>
                  ))}
                </select>
              ) : (
                <p className="text-sm text-gray-900 py-2">{profile.department || "-"}</p>
              )}
            </div>

            {/* Academic Rank */}
            <div>
              <label className="text-sm font-medium text-gray-700 mb-1.5 block">
                วิทยฐานะครู
              </label>
              {isEditing ? (
                <select
                  value={profile.academic_rank}
                  onChange={(e) => handleChange("academic_rank", e.target.value)}
                  className="w-full h-10 rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
                >
                  <option value="">-- เลือกวิทยฐานะ --</option>
                  {ACADEMIC_RANKS.map((r) => (
                    <option key={r} value={r}>{r}</option>
                  ))}
                </select>
              ) : (
                <p className="text-sm text-gray-900 py-2">{profile.academic_rank || "-"}</p>
              )}
            </div>

            {/* Actions */}
            <div className="flex items-center gap-3 pt-2 border-t">
              {saved && (
                <div className="flex items-center gap-1.5 text-sm text-emerald-600">
                  <CheckCircle2 className="w-4 h-4" />
                  บันทึกข้อมูลสำเร็จ
                </div>
              )}
              <div className="ml-auto flex items-center gap-3">
                {isEditing ? (
                  <>
                    <Button
                      variant="outline"
                      onClick={() => {
                        if (profile.full_name) {
                          setIsEditing(false);
                          setErrors({});
                        }
                      }}
                    >
                      ยกเลิก
                    </Button>
                    <Button
                      onClick={handleSave}
                      className="bg-indigo-600 hover:bg-indigo-700"
                    >
                      <Save className="w-4 h-4 mr-2" />
                      บันทึกข้อมูล
                    </Button>
                  </>
                ) : (
                  <Button
                    variant="outline"
                    onClick={handleEdit}
                    className="border-indigo-200 text-indigo-600 hover:bg-indigo-50"
                  >
                    <Save className="w-4 h-4 mr-2" />
                    แก้ไขข้อมูล
                  </Button>
                )}
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
