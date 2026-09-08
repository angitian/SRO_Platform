"use client";

import { useState, useEffect, useCallback } from "react";
import {
  User,
  Building2,
  Shield,
  CheckCircle2,
  AlertCircle,
  Loader2,
  ChevronRight,
  ChevronLeft,
  X,
  Lock,
  GraduationCap,
  KeyRound,
  ExternalLink,
  Download,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card } from "@/components/ui/card";
import { postgresApi, clearApiCache } from "@/lib/api";
import { kruApi } from "@/lib/kru-api";
import { keyring } from "@/lib/keyring";

// ── Constants (mirrors profile page) ─────────────────────────────────────────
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
];

const THIS_YEAR_BE = (new Date().getFullYear() + 543).toString();

const POWER_BI_URL =
  "https://app.powerbi.com/view?r=eyJrIjoiNTU0MmJkZjYtOTM2My00YzM2LWI4MTYtYzU4ZGM3ZTk5ODI1IiwidCI6IjNlYWFjYjFmLTYzMTMtNDYxNC05NzYzLWI4NDNkODgwZDYwNiIsImMiOjEwfQ%3D%3D";

// ── Types ────────────────────────────────────────────────────────────────────
interface TeacherProfile {
  full_name: string;
  teacher_code: string;
  school_name: string;
  school_id: string;
  department: string;
  academic_rank: string;
}

interface FirstRunWizardProps {
  /** Called when the wizard is dismissed (completed or skipped). */
  onClose: () => void;
  /** Initial step to show (1=profile, 2=classroom, 3=key). Defaults to 1. */
  initialStep?: number;
}

type StepStatus = "pending" | "complete" | "skipped";

// ── Main Wizard Component ────────────────────────────────────────────────────
export function FirstRunWizard({ onClose, initialStep = 1 }: FirstRunWizardProps) {
  const [step, setStep] = useState(initialStep);
  const [profileStatus, setProfileStatus] = useState<StepStatus>("pending");
  const [classroomStatus, setClassroomStatus] = useState<StepStatus>("pending");
  const [keyStatus, setKeyStatus] = useState<StepStatus>("pending");
  const [teacherId, setTeacherId] = useState<string | null>(null);
  // P16-audit (C3.12): surface teacher-profile load failure so the key step
  // doesn't silently break when teacherId is null.
  const [profileError, setProfileError] = useState<string | null>(null);

  // Load teacher id (needed for key step)
  useEffect(() => {
    async function fetchProfile() {
      setProfileError(null);
      try {
        const res = await postgresApi.post("/kru/teacher-profile");
        if (res.data?.id) setTeacherId(res.data.id);
      } catch (err: any) {
        console.error("Failed to load teacher profile:", err);
        setProfileError(
          err?.response?.data?.detail || err?.message || "โหลดข้อมูลโปรไฟล์ครูไม่สำเร็จ — ขั้นตอนสร้าง key จะไม่ทำงานจนกว่าจะแก้ไข"
        );
      }
    }
    fetchProfile();
  }, []);

  const handleStepComplete = useCallback((which: "profile" | "classroom" | "key") => {
    if (which === "profile") setProfileStatus("complete");
    if (which === "classroom") setClassroomStatus("complete");
    if (which === "key") setKeyStatus("complete");
    if (step < 3) setStep(step + 1);
  }, [step]);

  const handleSkip = useCallback(() => {
    if (step === 1) setProfileStatus("skipped");
    if (step === 2) setClassroomStatus("skipped");
    if (step === 3) setKeyStatus("skipped");
    if (step < 3) setStep(step + 1);
    else onClose();
  }, [step, onClose]);

  const canFinish = step === 3 || profileStatus !== "pending";

  return (
    <div
      className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4 overflow-y-auto"
      role="dialog"
      aria-modal="true"
      aria-labelledby="firstrun-title"
    >
      <Card className="w-full max-w-2xl my-8 p-0 overflow-hidden">
        {/* P16-audit (C3.12): surface teacher-profile load failure. */}
        {profileError && (
          <div className="m-4 rounded-lg bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 px-4 py-3 flex items-start gap-2">
            <AlertCircle className="w-4 h-4 text-amber-600 dark:text-amber-400 mt-0.5 shrink-0" />
            <div className="flex-1 text-sm text-amber-800 dark:text-amber-300">
              <p className="font-medium">โหลดข้อมูลโปรไฟล์ครูไม่สำเร็จ</p>
              <p className="text-xs mt-0.5">{profileError}</p>
            </div>
          </div>
        )}
        {/* Header */}
        <div className="bg-gradient-to-r from-indigo-600 to-purple-600 text-white p-6">
          <div className="flex items-start justify-between">
            <div>
              <h2 id="firstrun-title" className="text-xl font-bold flex items-center gap-2">
                <GraduationCap className="w-5 h-5" aria-hidden /> ตั้งค่าระบบครั้งแรก
              </h2>
              <p className="text-sm text-indigo-100 mt-1">
                3 ขั้นตอน — กรอกข้อมูล สร้างห้องเรียน และตั้งค่ากุญแจเข้ารหัส (PDPA)
              </p>
            </div>
            <button
              onClick={onClose}
              className="text-indigo-100 hover:text-white rounded-lg p-1 transition-colors"
              aria-label="ปิด"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          {/* Step indicator */}
          <div className="flex items-center gap-2 mt-4">
            {[
              { n: 1, label: "ประวัติครู", status: profileStatus },
              { n: 2, label: "ห้องเรียน", status: classroomStatus },
              { n: 3, label: "กุญแจเข้ารหัส", status: keyStatus },
            ].map((s, i) => (
              <div key={s.n} className="flex items-center gap-2">
                <div
                  className={`flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium ${
                    step === s.n
                      ? "bg-white text-indigo-700"
                      : s.status === "complete"
                      ? "bg-indigo-400/40 text-white"
                      : s.status === "skipped"
                      ? "bg-amber-400/40 text-white"
                      : "bg-indigo-500/30 text-indigo-100"
                  }`}
                >
                  {s.status === "complete" ? (
                    <CheckCircle2 className="w-3 h-3" aria-hidden />
                  ) : s.status === "skipped" ? (
                    <Lock className="w-3 h-3" aria-hidden />
                  ) : (
                    <span>{s.n}</span>
                  )}
                  <span>{s.label}</span>
                </div>
                {i < 2 && <ChevronRight className="w-3 h-3 text-indigo-200" aria-hidden />}
              </div>
            ))}
          </div>
        </div>

        {/* Step content */}
        <div className="p-6">
          {step === 1 && (
            <StepProfile
              onComplete={() => handleStepComplete("profile")}
              onSkip={handleSkip}
            />
          )}
          {step === 2 && (
            <StepClassroom
              onComplete={() => handleStepComplete("classroom")}
              onSkip={handleSkip}
              onBack={() => setStep(1)}
            />
          )}
          {step === 3 && (
            <StepKey
              teacherId={teacherId}
              onComplete={() => handleStepComplete("key")}
              onSkip={handleSkip}
              onBack={() => setStep(2)}
              onFinish={onClose}
            />
          )}
        </div>
      </Card>
    </div>
  );
}

// ── Step 1: Profile + SMIS ───────────────────────────────────────────────────
function StepProfile({
  onComplete,
  onSkip,
}: {
  onComplete: () => void;
  onSkip: () => void;
}) {
  const [profile, setProfile] = useState<TeacherProfile>({
    full_name: "",
    teacher_code: "",
    school_name: "",
    school_id: "",
    department: "",
    academic_rank: "",
  });
  const [errors, setErrors] = useState<Partial<Record<keyof TeacherProfile, string>>>({});
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);

  // Pre-fill from backend if exists
  useEffect(() => {
    (async () => {
      try {
        const res = await postgresApi.get("/teacher-profile/me");
        if (res.data) {
          setProfile({
            full_name: res.data.full_name || "",
            teacher_code: res.data.teacher_code || "",
            school_name: res.data.school_name || "",
            school_id: res.data.school_id || "",
            department: res.data.department || "",
            academic_rank: res.data.academic_rank || "",
          });
        }
      } catch {
        // ignore — fresh user
      }
    })();
  }, []);

  const validate = (): boolean => {
    const e: Partial<Record<keyof TeacherProfile, string>> = {};
    if (!profile.full_name.trim()) e.full_name = "กรุณากรอกชื่อ-นามสกุล";
    if (!profile.school_name.trim()) e.school_name = "กรุณากรอกชื่อโรงเรียน";
    if (!profile.school_id.trim()) {
      e.school_id = "กรุณากรอกรหัสสถานศึกษา";
    } else if (!/^\d{10}$/.test(profile.school_id.trim())) {
      e.school_id = "รหัสสถานศึกษาต้องเป็นตัวเลข 10 หลัก";
    }
    setErrors(e);
    return Object.keys(e).length === 0;
  };

  const handleSave = async () => {
    if (!validate()) return;
    setSaving(true);
    setSaveError(null);
    try {
      await postgresApi.put("/teacher-profile/me", profile);
      try {
        await postgresApi.post("/kru/teacher-profile");
      } catch {
        // best-effort — KRU profile may already exist
      }
      clearApiCache();
      onComplete();
    } catch (err: any) {
      setSaveError(err?.response?.data?.detail || "บันทึกไม่สำเร็จ กรุณาลองอีกครั้ง");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-4">
      <div className="bg-blue-50 dark:bg-blue-950/40 border border-blue-200 dark:border-blue-800 rounded-lg p-3 flex items-start gap-2">
        <Shield className="w-4 h-4 text-blue-600 flex-shrink-0 mt-0.5" aria-hidden />
        <div className="text-xs text-blue-800 dark:text-blue-200">
          <p className="font-medium mb-1">ทำไมต้องใช้รหัสสถานศึกษา 10 หลัก?</p>
          <p>
            รหัส SMIS สพฐ. ถูกใช้เป็น School Salt ในการแฮชแบบ Zero-Knowledge
            เพื่อให้รหัสนักเรียนของแต่ละโรงเรียนไม่ซ้ำกัน
          </p>
          <a
            href={POWER_BI_URL}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1 mt-1 text-blue-600 hover:underline"
          >
            <ExternalLink className="w-3 h-3" /> ค้นหารหัสโรงเรียน (Power BI สพฐ.)
          </a>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        <Field label="ชื่อ-นามสกุลจริง" icon={User} error={errors.full_name} required>
          <Input
            value={profile.full_name}
            onChange={(e) => setProfile({ ...profile, full_name: e.target.value })}
            placeholder="เช่น สมชาย ใจดี"
            aria-label="ชื่อ-นามสกุลจริง"
          />
        </Field>
        <Field label="รหัสครู/รหัสข้าราชการ" icon={GraduationCap}>
          <Input
            value={profile.teacher_code}
            onChange={(e) => setProfile({ ...profile, teacher_code: e.target.value })}
            placeholder="เช่น T-12345 (ระบุหรือไม่ก็ได้)"
            aria-label="รหัสครู"
          />
        </Field>
        <Field label="ชื่อโรงเรียน" icon={Building2} error={errors.school_name} required>
          <Input
            value={profile.school_name}
            onChange={(e) => setProfile({ ...profile, school_name: e.target.value })}
            placeholder="เช่น โรงเรียนบ้านหนองขอน"
            aria-label="ชื่อโรงเรียน"
          />
        </Field>
        <Field label="รหัสสถานศึกษา 10 หลัก" icon={Shield} error={errors.school_id} required>
          <Input
            value={profile.school_id}
            onChange={(e) =>
              setProfile({ ...profile, school_id: e.target.value.replace(/\D/g, "").slice(0, 10) })
            }
            placeholder="เช่น 1012345678"
            maxLength={10}
            aria-label="รหัสสถานศึกษา 10 หลัก"
          />
          <p className="text-xs text-muted-foreground mt-1">
            ตัวเลข 10 หลัก ({profile.school_id.length}/10)
          </p>
        </Field>
        <Field label="กลุ่มสาระการเรียนรู้">
          <select
            value={profile.department}
            onChange={(e) => setProfile({ ...profile, department: e.target.value })}
            className="w-full h-10 px-3 rounded-md border border-input bg-background text-sm"
            aria-label="กลุ่มสาระการเรียนรู้"
          >
            <option value="">-- เลือกกลุ่มสาระ --</option>
            {DEPARTMENTS.map((d) => (
              <option key={d} value={d}>{d}</option>
            ))}
          </select>
        </Field>
        <Field label="วิทยฐานะ">
          <select
            value={profile.academic_rank}
            onChange={(e) => setProfile({ ...profile, academic_rank: e.target.value })}
            className="w-full h-10 px-3 rounded-md border border-input bg-background text-sm"
            aria-label="วิทยฐานะ"
          >
            <option value="">-- เลือกวิทยฐานะ --</option>
            {ACADEMIC_RANKS.map((r) => (
              <option key={r} value={r}>{r}</option>
            ))}
          </select>
        </Field>
      </div>

      {saveError && (
        <div className="flex items-center gap-2 text-sm text-destructive bg-destructive/10 rounded-lg p-2">
          <AlertCircle className="w-4 h-4" /> {saveError}
        </div>
      )}

      <div className="flex items-center justify-between pt-2 border-t">
        <button
          onClick={onSkip}
          className="text-sm text-muted-foreground hover:text-foreground flex items-center gap-1"
        >
          ข้ามตอนนี้ <Lock className="w-3 h-3" /> ใช้ระบบได้แต่ชื่อนักเรียนจะล็อก
        </button>
        <Button onClick={handleSave} disabled={saving} className="bg-indigo-600 hover:bg-indigo-700">
          {saving ? <Loader2 className="w-4 h-4 animate-spin mr-2" /> : null}
          บันทึกและถัดไป <ChevronRight className="w-4 h-4 ml-1" />
        </Button>
      </div>
    </div>
  );
}

// ── Step 2: Classroom (quick create; full student upload on students page) ──
function StepClassroom({
  onComplete,
  onSkip,
  onBack,
}: {
  onComplete: () => void;
  onSkip: () => void;
  onBack: () => void;
}) {
  const [classroomName, setClassroomName] = useState("");
  const [grade, setGrade] = useState("ม.1");
  const [year, setYear] = useState(THIS_YEAR_BE);
  const [semester, setSemester] = useState("1");
  const [classSize, setClassSize] = useState("");
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [createdClassroomId, setCreatedClassroomId] = useState<string | null>(null);

  const handleSave = async () => {
    if (!classroomName.trim()) {
      setSaveError("กรุณาตั้งชื่อห้องเรียน");
      return;
    }
    setSaving(true);
    setSaveError(null);
    try {
      const GRADE_TO_LEVEL: Record<string, number> = {
        "อ.1": 1, "อ.2": 2, "อ.3": 3,
        "ป.1": 4, "ป.2": 5, "ป.3": 6, "ป.4": 7, "ป.5": 8, "ป.6": 9,
        "ม.1": 10, "ม.2": 11, "ม.3": 12, "ม.4": 13, "ม.5": 14, "ม.6": 15,
      };
      const res = await kruApi.createClassroom({
        name: classroomName,
        grade_level: GRADE_TO_LEVEL[grade] || 10,
        academic_year: year,
        semester,
        class_size: classSize ? parseInt(classSize, 10) : undefined,
      });
      const id = (res as any)?.data?.id;
      if (id) setCreatedClassroomId(id);
      clearApiCache();
      onComplete();
    } catch (err: any) {
      setSaveError(err?.response?.data?.detail || err?.message || "บันทึกไม่สำเร็จ");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        <Field label="ชื่อห้องเรียน" required>
          <Input
            value={classroomName}
            onChange={(e) => setClassroomName(e.target.value)}
            placeholder="เช่น ม.1/1"
            aria-label="ชื่อห้องเรียน"
          />
        </Field>
        <Field label="ระดับชั้น">
          <select
            value={grade}
            onChange={(e) => setGrade(e.target.value)}
            className="w-full h-10 px-3 rounded-md border border-input bg-background text-sm"
            aria-label="ระดับชั้น"
          >
            {["อ.1","อ.2","อ.3","ป.1","ป.2","ป.3","ป.4","ป.5","ป.6","ม.1","ม.2","ม.3","ม.4","ม.5","ม.6"].map((g) => (
              <option key={g} value={g}>{g}</option>
            ))}
          </select>
        </Field>
        <Field label="ปีการศึกษา (พ.ศ.)">
          <Input
            value={year}
            onChange={(e) => setYear(e.target.value)}
            aria-label="ปีการศึกษา"
          />
        </Field>
        <Field label="ภาคเรียน">
          <select
            value={semester}
            onChange={(e) => setSemester(e.target.value)}
            className="w-full h-10 px-3 rounded-md border border-input bg-background text-sm"
            aria-label="ภาคเรียน"
          >
            <option value="1">1</option>
            <option value="2">2</option>
          </select>
        </Field>
        <Field label="จำนวนนักเรียน (โดยประมาณ)">
          <Input
            value={classSize}
            onChange={(e) => setClassSize(e.target.value.replace(/\D/g, ""))}
            placeholder="เช่น 40 (ระบุหรือไม่ก็ได้)"
            aria-label="จำนวนนักเรียน"
          />
        </Field>
      </div>

      {/* Note about student upload */}
      <div className="bg-blue-50 dark:bg-blue-950/40 border border-blue-200 dark:border-blue-800 rounded-lg p-3 flex items-start gap-2">
        <GraduationCap className="w-4 h-4 text-blue-600 flex-shrink-0 mt-0.5" aria-hidden />
        <div className="text-xs text-blue-800 dark:text-blue-200">
          <p className="font-medium mb-1">นำเข้ารายชื่อนักเรียน</p>
          <p>
            หลังสร้างห้องเรียน คุณสามารถนำเข้ารายชื่อนักเรียนแบบ CSV (พร้อมเข้ารหัส PDPA)
            ได้ที่หน้า{" "}
            <a
              href="/plugins/kru/students"
              className="text-blue-600 hover:underline font-medium"
            >จัดการห้องเรียน</a>
          </p>
        </div>
      </div>

      {createdClassroomId && (
        <div className="flex items-center gap-2 text-sm text-emerald-700 dark:text-emerald-300 bg-emerald-50 dark:bg-emerald-950/40 rounded-lg p-2">
          <CheckCircle2 className="w-4 h-4" /> สร้างห้องเรียนแล้ว (ID: {createdClassroomId.slice(0,8)}...)
        </div>
      )}

      {saveError && (
        <div className="flex items-center gap-2 text-sm text-destructive bg-destructive/10 rounded-lg p-2">
          <AlertCircle className="w-4 h-4" /> {saveError}
        </div>
      )}

      <div className="flex items-center justify-between pt-2 border-t">
        <button
          onClick={onBack}
          className="text-sm text-muted-foreground hover:text-foreground flex items-center gap-1"
        >
          <ChevronLeft className="w-4 h-4" /> ย้อนกลับ
        </button>
        <div className="flex items-center gap-3">
          <button
            onClick={onSkip}
            className="text-sm text-muted-foreground hover:text-foreground flex items-center gap-1"
          >
            ข้าม <Lock className="w-3 h-3" />
          </button>
          <Button onClick={handleSave} disabled={saving} className="bg-indigo-600 hover:bg-indigo-700">
            {saving ? <Loader2 className="w-4 h-4 animate-spin mr-2" /> : null}
            บันทึกและถัดไป <ChevronRight className="w-4 h-4 ml-1" />
          </Button>
        </div>
      </div>
    </div>
  );
}

// ── Step 3: Encryption Key ───────────────────────────────────────────────────
function StepKey({
  teacherId,
  onComplete,
  onSkip,
  onBack,
  onFinish,
}: {
  teacherId: string | null;
  onComplete: () => void;
  onSkip: () => void;
  onBack: () => void;
  onFinish: () => void;
}) {
  const [hasKey, setHasKey] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  // Raw key + version captured right after generation so we can show it once
  // and offer a password-protected download. The backend never returns this
  // value again (only its hash is stored), so the only chance to back it up
  // is right here in the wizard.
  const [newKey, setNewKey] = useState<string | null>(null);
  const [newKeyVersion, setNewKeyVersion] = useState<number>(1);
  const [exportPassword, setExportPassword] = useState("");
  const [exporting, setExporting] = useState(false);

  useEffect(() => {
    if (teacherId) setHasKey(keyring.hasKeys(teacherId));
  }, [teacherId]);

  const handleGenerate = async () => {
    if (!teacherId) {
      setError("ยังไม่พบ teacher profile — กรุณากลับไปกรอกประวัติครูก่อน");
      return;
    }
    setGenerating(true);
    setError(null);
    try {
      // Generate a random 32-byte AES key, base64-encode it, store in keyring
      const keyBytes = crypto.getRandomValues(new Uint8Array(32));
      const keyB64 = btoa(String.fromCharCode(...keyBytes));
      // Pick the next version: 1 if none, otherwise latest+1 so re-running
      // the wizard does not silently overwrite an existing key.
      const existing = keyring.getLatestKey(teacherId);
      const version = existing ? existing.version + 1 : 1;
      keyring.storeKey(teacherId, version, keyB64);
      // Verify it was stored
      const stored = keyring.getLatestKey(teacherId);
      if (!stored) throw new Error("เก็บกุญแจในเบราว์เซอร์ไม่สำเร็จ");
      setNewKey(keyB64);
      setNewKeyVersion(version);
      setHasKey(true);
      onComplete();
    } catch (err: any) {
      setError(err?.message || "สร้างกุญแจไม่สำเร็จ");
    } finally {
      setGenerating(false);
    }
  };

  const handleDownload = async () => {
    if (!newKey) return;
    if (!exportPassword || exportPassword.length < 8) {
      setError("รหัสผ่านต้องมีอย่างน้อย 8 ตัวอักษร");
      return;
    }
    setExporting(true);
    setError(null);
    try {
      const { keyStorage } = await import("@/lib/keyStorage");
      await keyStorage.exportKeyFileProtected(
        newKey,
        `teacher-key-v${newKeyVersion}.json`,
        exportPassword
      );
      setExportPassword("");
    } catch (err: any) {
      setError(err?.message || "ส่งออกกุญแจไม่สำเร็จ");
    } finally {
      setExporting(false);
    }
  };

  return (
    <div className="space-y-4">
      <div className="bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 rounded-lg p-3 flex items-start gap-2">
        <Shield className="w-4 h-4 text-amber-600 flex-shrink-0 mt-0.5" aria-hidden />
        <div className="text-xs text-amber-800 dark:text-amber-200">
          <p className="font-medium mb-1">กุญแจเข้ารหัส (PDPA Zero-Knowledge)</p>
          <p>
            กุญแจนี้ใช้ถอดรหัสชื่อนักเรียน เก็บในเบราว์เซอร์ของคุณเท่านั้น
            หากไม่สร้าง ระบบจะแสดงเฉพาะรหัส anonymized (STD-XXX) และชื่อจะล็อก 🔒
          </p>
        </div>
      </div>

      {hasKey ? (
        <div className="space-y-3">
          <div className="flex items-center gap-2 text-sm text-emerald-700 dark:text-emerald-300 bg-emerald-50 dark:bg-emerald-950/40 rounded-lg p-3">
            <CheckCircle2 className="w-5 h-5" /> มีกุญแจเข้ารหัสในเบราว์เซอร์แล้ว — สามารถถอดรหัสชื่อนักเรียนได้
          </div>
          {newKey && (
            <div className="bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 rounded-lg p-3 space-y-2">
              <p className="text-xs font-medium text-amber-800 dark:text-amber-300">
                ⚠️ กุญแจเวอร์ชัน {newKeyVersion} ถูกสร้างแล้ว — เซิร์ฟเวอร์เก็บเฉพาะ hash
                จึงไม่สามารถแสดงค่านี้ซ้ำได้ กรุณาสำรองไฟล์ Key ทันที
              </p>
              <div className="bg-card p-2 rounded border border-border">
                <code className="text-xs break-all font-mono text-muted-foreground">{newKey}</code>
              </div>
              <div className="space-y-2">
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
                <button
                  onClick={handleDownload}
                  disabled={!exportPassword || exportPassword.length < 8 || exporting}
                  className="w-full bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white text-sm font-medium py-2 rounded-lg transition-colors flex items-center justify-center gap-2"
                >
                  {exporting ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin" /> กำลังเข้ารหัส...
                    </>
                  ) : (
                    <>
                      <Download className="w-4 h-4" /> ดาวน์โหลด Key File (เข้ารหัส)
                    </>
                  )}
                </button>
              </div>
            </div>
          )}
        </div>
      ) : (
        <div className="space-y-3">
          <Button
            onClick={handleGenerate}
            disabled={generating || !teacherId}
            className="w-full bg-indigo-600 hover:bg-indigo-700"
          >
            {generating ? <Loader2 className="w-4 h-4 animate-spin mr-2" /> : <KeyRound className="w-4 h-4 mr-2" />}
            สร้างกุญแจเข้ารหัสใหม่
          </Button>
          <p className="text-xs text-center text-muted-foreground">
            หรือนำเข้ากุญแจที่สร้างไว้แล้วได้ที่หน้า{" "}
            <a href="/admin/key-management" className="text-indigo-600 hover:underline">จัดการ Encryption Keys</a>
          </p>
        </div>
      )}

      {error && (
        <div className="flex items-center gap-2 text-sm text-destructive bg-destructive/10 rounded-lg p-2">
          <AlertCircle className="w-4 h-4" /> {error}
        </div>
      )}

      <div className="flex items-center justify-between pt-2 border-t">
        <button
          onClick={onBack}
          className="text-sm text-muted-foreground hover:text-foreground flex items-center gap-1"
        >
          <ChevronLeft className="w-4 h-4" /> ย้อนกลับ
        </button>
        <div className="flex items-center gap-3">
          <button
            onClick={onSkip}
            className="text-sm text-muted-foreground hover:text-foreground flex items-center gap-1"
          >
            ข้าม <Lock className="w-3 h-3" /> ใช้ anonymized ID
          </button>
          <Button onClick={onFinish} className="bg-emerald-600 hover:bg-emerald-700">
            <CheckCircle2 className="w-4 h-4 mr-1" /> เสร็จสิ้น
          </Button>
        </div>
      </div>
    </div>
  );
}

// ── Reusable Field wrapper ───────────────────────────────────────────────────
function Field({
  label,
  icon: Icon,
  error,
  required,
  children,
}: {
  label: string;
  icon?: React.ComponentType<{ className?: string }>;
  error?: string;
  required?: boolean;
  children: React.ReactNode;
}) {
  return (
    <div>
      <label className="flex items-center gap-1.5 text-sm font-medium text-foreground mb-1.5">
        {Icon && <Icon className="w-3.5 h-3.5 text-muted-foreground" />}
        {label}
        {required && <span className="text-destructive">*</span>}
      </label>
      {children}
      {error && (
        <p className="text-xs text-destructive mt-1 flex items-center gap-1">
          <AlertCircle className="w-3 h-3" /> {error}
        </p>
      )}
    </div>
  );
}

export default FirstRunWizard;
