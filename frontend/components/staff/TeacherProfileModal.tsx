"use client";

// Step 1 — TeacherProfileModal: master profile + homeroom duties ONLY.
// Subject load lives in TeacherAssignmentDrawer (Step 2). React Hook Form +
// zod; saves via POST /kru/staff/teachers/profile.
import { useEffect, useMemo, useRef, useState } from "react";
import { Controller, useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { AlertTriangle, CheckCircle2, Loader2, Save } from "lucide-react";
import { kruApi } from "@/lib/kru-api";
import {
  ProfileSaveRequest,
  TeacherRosterItem,
} from "@/types/staff-assignment";
import {
  Modal,
  ModalContent,
  ModalDescription,
  ModalFooter,
  ModalHeader,
  ModalTitle,
} from "@/components/ui/modal";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { TagInput } from "@/components/ui/tag-input";
import TeacherNameCombobox from "@/components/staff/TeacherNameCombobox";

const STATUS_OPTIONS = [
  { value: "active", label: "ปกติ" },
  { value: "on_leave", label: "ลาศึกษาต่อ" },
  { value: "seconded", label: "ช่วยราชการ" },
];

const TITLE_OPTIONS = ["นาย", "นาง", "นางสาว", "ดร.", "พระครู", "อื่นๆ"];

const ROLE_SUGGESTIONS = [
  "หัวหน้ากลุ่มสาระ",
  "ฝ่ายวิชาการ",
  "เจ้าหน้าที่พัสดุ",
  "ครูแนะแนว",
  "ครูเวรประจำวัน",
];

const RANK_SUGGESTIONS = [
  "ครูผู้ช่วย",
  "ครู คศ.1",
  "ครู คศ.2",
  "ครู คศ.3",
  "ครูชำนาญการพิเศษ",
  "ครูเชี่ยวชาญ",
];

const profileSchema = z.object({
  teacher_code: z.string().optional(),
  employee_id: z.string().optional(),
  title: z.string().optional(),
  full_name: z.string().trim().min(3, "กรอกชื่อ-นามสกุลให้ครบ"),
  email: z.string().trim().email("รูปแบบอีเมลไม่ถูกต้อง").or(z.literal("")).optional(),
  department: z.string().optional(),
  program_type: z.string().optional(),
  academic_rank: z.string().optional(),
  status: z.string().optional(),
  academic_roles: z.array(z.string()),
  homeroom_classrooms: z.array(z.string()),
});

type ProfileFormValues = z.infer<typeof profileSchema>;

interface TeacherProfileModalProps {
  open: boolean;
  onClose: () => void;
  onSaved: () => void;
  /** prototype chain — "บันทึก & จัดภาระงานสอนต่อ ➔" opens the assignment drawer */
  onAssignContinue?: (saved: TeacherRosterItem) => void;
  academicYear: string;
  term: string;
  /** Edit mode — prefill from the roster row; null = เพิ่มครูใหม่ */
  teacher?: TeacherRosterItem | null;
  /** ทะเบียนครูของโรงเรียน — ระบบเดาชื่อครู (เลือกชื่อเดิม → เติมฟอร์มอัตโนมัติ) */
  teachers?: TeacherRosterItem[];
  /** known classroom names → TagInput quick-add suggestions */
  classroomSuggestions?: string[];
}

const EMPTY_VALUES: ProfileFormValues = {
  teacher_code: "",
  employee_id: "",
  title: "",
  full_name: "",
  email: "",
  department: "",
  program_type: "regular",
  academic_rank: "",
  status: "active",
  academic_roles: [],
  homeroom_classrooms: [],
};

export default function TeacherProfileModal({
  open,
  onClose,
  onSaved,
  onAssignContinue,
  academicYear,
  term,
  teacher,
  teachers,
  classroomSuggestions,
}: TeacherProfileModalProps) {
  const {
    register,
    control,
    handleSubmit,
    reset,
    setError,
    setValue,
    watch,
    formState: { errors, isSubmitting, isSubmitSuccessful },
  } = useForm<ProfileFormValues>({
    resolver: zodResolver(profileSchema),
    defaultValues: EMPTY_VALUES,
  });
  // prototype chain — บันทึก & จัดภาระงานสอนต่อ ➔ (Step 1 → Step 2)
  const [chainToAssign, setChainToAssign] = useState(false);

  // ระบบเดาชื่อครู — ชื่อที่พิมพ์ตรงกับครูในทะเบียนพอดี (exact match)
  const fullNameValue = watch("full_name");
  const matchedTeacher = useMemo(
    () =>
      (teachers ?? []).find(
        (t) => t.full_name.trim().toLowerCase() === (fullNameValue ?? "").trim().toLowerCase()
      ) ?? null,
    [teachers, fullNameValue]
  );

  /** เลือกครูจากระบบเดา → เติมฟอร์มทั้งหมดอัตโนมัติ (รหัสครูเก็บซ่อนใน form — payload ยังส่ง) */
  const applyTeacher = (t: TeacherRosterItem) => {
    setValue("teacher_code", t.teacher_code ?? "");
    setValue("employee_id", t.employee_id ?? "");
    setValue("title", t.title ?? "");
    setValue("full_name", t.full_name);
    setValue("email", t.email ?? "");
    setValue("department", t.department ?? "");
    setValue("program_type", t.program_type ?? "regular");
    setValue("academic_rank", t.academic_rank ?? "");
    setValue("status", t.status ?? "active");
    setValue("academic_roles", t.academic_roles ?? []);
    setValue("homeroom_classrooms", t.homeroom_classrooms ?? []);
  };

  // เดาชื่อครูต่อให้อัตโนมัติ — พิมพ์ชื่อครบและตรงกับครูในทะเบียนพอดี → เติมฟอร์มทันที (ไม่ต้องคลิก)
  const appliedMatchIdRef = useRef<string | null>(null);
  useEffect(() => {
    const m = matchedTeacher;
    if (m) {
      if (appliedMatchIdRef.current !== m.id) {
        appliedMatchIdRef.current = m.id;
        applyTeacher(m);
      }
    } else {
      appliedMatchIdRef.current = null;
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [matchedTeacher]);

  useEffect(() => {
    if (!open) return;
    if (teacher) {
      reset({
        teacher_code: teacher.teacher_code ?? "",
        employee_id: teacher.employee_id ?? "",
        title: teacher.title ?? "",
        full_name: teacher.full_name,
        email: teacher.email ?? "",
        department: teacher.department ?? "",
        program_type: teacher.program_type ?? "regular",
        academic_rank: teacher.academic_rank ?? "",
        status: teacher.status ?? "active",
        academic_roles: teacher.academic_roles ?? [],
        homeroom_classrooms: teacher.homeroom_classrooms ?? [],
      });
    } else {
      reset(EMPTY_VALUES);
    }
  }, [open, teacher, reset]);

  const onSubmit = async (values: ProfileFormValues) => {
    const parts = values.full_name.trim().split(/\s+/);
    if (parts.length < 2) {
      setError("full_name", { message: "กรอกทั้งชื่อและนามสกุล (เช่น สมชาย ใจดี)" });
      return;
    }
    const payload: ProfileSaveRequest = {
      academic_year: academicYear,
      term,
      teacher: {
        teacher_code: values.teacher_code?.trim() || null,
        employee_id: values.employee_id?.trim() || null,
        title: values.title?.trim() || null,
        first_name: parts[0]!,
        last_name: parts.slice(1).join(" "),
        email: values.email?.trim() || null,
        department: values.department?.trim() || null,
        program_type: values.program_type || "regular",
        academic_rank: values.academic_rank?.trim() || null,
        status: values.status || "active",
        academic_roles: values.academic_roles,
      },
      homeroom_classrooms: values.homeroom_classrooms,
    };
    try {
      const res = await kruApi.saveStaffProfile(payload as unknown as Record<string, unknown>);
      onSaved();
      if (chainToAssign && onAssignContinue) {
        const saved: TeacherRosterItem = {
          id: res.data?.teacher_id ?? teacher?.id ?? "",
          teacher_code: payload.teacher.teacher_code,
          employee_id: payload.teacher.employee_id,
          title: payload.teacher.title,
          first_name: payload.teacher.first_name,
          last_name: payload.teacher.last_name,
          full_name: values.full_name.trim(),
          email: payload.teacher.email,
          department: payload.teacher.department,
          program_type: payload.teacher.program_type,
          academic_rank: payload.teacher.academic_rank,
          academic_roles: payload.teacher.academic_roles,
          status: payload.teacher.status,
          homeroom_classrooms: payload.homeroom_classrooms,
          is_active: true,
        };
        setChainToAssign(false);
        onAssignContinue(saved);
        return;
      }
      setTimeout(onClose, 500);
    } catch (e: any) {
      setError("root", {
        message: e?.response?.data?.detail ?? "บันทึกไม่สำเร็จ",
      });
    }
  };

  const fieldLabel = (text: string, required = false) => (
    <label className="mb-1 block text-xs font-medium text-muted-foreground">
      {text} {required && <span className="text-red-500">*</span>}
    </label>
  );

  return (
    <Modal open={open} onOpenChange={(v) => !v && onClose()}>
      <ModalContent className="max-w-lg max-h-[90vh] overflow-y-auto">
        <ModalHeader>
          <ModalTitle>
            {teacher ? "แก้ไขข้อมูลครู" : "เพิ่มครู"} (เทอม {term}/{academicYear})
          </ModalTitle>
          <ModalDescription>
            ขั้นตอนที่ 1 — ข้อมูลพื้นฐานและห้องประจำชั้น (จัดการภาระงานสอนที่ขั้นตอนถัดไป)
          </ModalDescription>
        </ModalHeader>

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <div className="grid grid-cols-[120px_1fr] gap-3">
            <div>
              {fieldLabel("คำนำหน้า")}
              <Input {...register("title")} placeholder="นางสาว" list="title-options" />
              <datalist id="title-options">
                {TITLE_OPTIONS.map((t) => (
                  <option key={t} value={t} />
                ))}
              </datalist>
            </div>
            <div>
              {fieldLabel("ชื่อ-นามสกุล", true)}
              <Controller
                control={control}
                name="full_name"
                render={({ field }) => (
                  <TeacherNameCombobox
                    teachers={teachers ?? []}
                    value={field.value}
                    onChange={field.onChange}
                    onSelect={applyTeacher}
                    placeholder="สมชาย ใจดี"
                  />
                )}
              />
              {errors.full_name && (
                <p className="mt-1 text-xs text-red-600">{errors.full_name.message}</p>
              )}
              {matchedTeacher && matchedTeacher.id !== teacher?.id && (
                <p className="mt-1 text-xs text-amber-600">
                  เดาได้แล้ว — ข้อมูลถูกเติมให้อัตโนมัติ บันทึกจะอัปเดตทะเบียนเดิม ({matchedTeacher.teacher_code ?? "ไม่มีรหัส"})
                </p>
              )}
            </div>
          </div>

          <div>
            {fieldLabel("รหัสพนักงาน")}
            <Input {...register("employee_id")} placeholder="12345" />
          </div>

          <div>
            {fieldLabel("อีเมล")}
            <Input {...register("email")} placeholder="teacher@school.ac.th" />
            {errors.email && (
              <p className="mt-1 text-xs text-red-600">{errors.email.message}</p>
            )}
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              {fieldLabel("กลุ่มสาระการเรียนรู้")}
              <Input {...register("department")} placeholder="คณิตศาสตร์" />
            </div>
            <div>
              {fieldLabel("แผนการเรียน")}
              <select
                className="w-full rounded-md border bg-transparent px-3 py-2 text-sm"
                {...register("program_type")}
              >
                <option value="regular">regular</option>
                <option value="mep">mep</option>
                <option value="ep">ep</option>
              </select>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              {fieldLabel("ตำแหน่ง/วิทยฐานะ")}
              <Input
                {...register("academic_rank")}
                placeholder="ครู คศ.1"
                list="rank-options"
              />
              <datalist id="rank-options">
                {RANK_SUGGESTIONS.map((r) => (
                  <option key={r} value={r} />
                ))}
              </datalist>
            </div>
            <div>
              {fieldLabel("สถานะการปฏิบัติงาน")}
              <select
                className="w-full rounded-md border bg-transparent px-3 py-2 text-sm"
                {...register("status")}
              >
                {STATUS_OPTIONS.map((s) => (
                  <option key={s.value} value={s.value}>
                    {s.label}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div>
            {fieldLabel("บทบาทพิเศษ")}
            <Controller
              control={control}
              name="academic_roles"
              render={({ field }) => (
                <TagInput
                  value={field.value}
                  onChange={field.onChange}
                  placeholder="พิมพ์แล้วกด Enter เช่น หัวหน้ากลุ่มสาระ"
                  suggestions={ROLE_SUGGESTIONS}
                />
              )}
            />
          </div>

          <div>
            {fieldLabel("ห้องประจำชั้น (รองรับครูประจำชั้นร่วม)")}
            <Controller
              control={control}
              name="homeroom_classrooms"
              render={({ field }) => (
                <TagInput
                  value={field.value}
                  onChange={field.onChange}
                  placeholder="พิมพ์ชื่อห้องแล้วกด Enter เช่น ป.4/1"
                  suggestions={classroomSuggestions}
                />
              )}
            />
          </div>

          {errors.root && (
            <div className="flex items-center gap-2 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">
              <AlertTriangle className="h-4 w-4" /> {errors.root.message}
            </div>
          )}
          {isSubmitSuccessful && !errors.root && (
            <div className="flex items-center gap-2 rounded-md border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-800">
              <CheckCircle2 className="h-4 w-4" /> บันทึกข้อมูลครูเรียบร้อย
            </div>
          )}

          <ModalFooter className="flex-wrap gap-2">
            <Button type="button" variant="outline" onClick={onClose} disabled={isSubmitting}>
              ยกเลิก
            </Button>
            <div className="ml-auto flex items-center gap-2">
              {onAssignContinue && (
                <Button
                  type="submit"
                  variant="secondary"
                  disabled={isSubmitting}
                  onClick={() => setChainToAssign(true)}
                  title="บันทึกโปรไฟล์แล้วเปิด drawer จัดภาระงานสอนต่อทันที"
                >
                  บันทึก &amp; จัดภาระงานต่อ ➔
                </Button>
              )}
              <Button type="submit" disabled={isSubmitting} onClick={() => setChainToAssign(false)}>
                {isSubmitting ? (
                  <Loader2 className="mr-1.5 h-4 w-4 animate-spin" />
                ) : (
                  <Save className="mr-1.5 h-4 w-4" />
                )}
                บันทึก
              </Button>
            </div>
          </ModalFooter>
        </form>
      </ModalContent>
    </Modal>
  );
}
