"use client";

// SubjectModal — create/edit one catalog row in ทะเบียนวิชาเรียน
// (/plugins/kru/subjects). Name is required; leaving รหัสวิชา empty lets the
// backend allocate the next SUBJ-###. Same name across grades is intentional
// — each row keeps its own สพฐ. code (คณิตศาสตร์ ป.1 ≠ ป.2).
import { useEffect, useMemo, useState } from "react";
import { AlertTriangle, CheckCircle2, Loader2, Save } from "lucide-react";
import { kruApi } from "@/lib/kru-api";
import {
  GRADE_LEVEL_OPTIONS,
  SchoolSubject,
  SUBJECT_AREAS_TH,
} from "@/types/subject";
import { TeacherRosterItem } from "@/types/staff-assignment";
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

interface SubjectModalProps {
  open: boolean;
  onClose: () => void;
  onSaved: () => void;
  /** Edit mode when provided; create mode when null. */
  subject?: SchoolSubject | null;
  /** Active teacher roster for the ครูประจำวิชา multi-select. */
  teachers: TeacherRosterItem[];
}

const teacherLabel = (t: TeacherRosterItem) =>
  `${t.teacher_code ?? "ไม่มีรหัส"} · ${t.full_name}`;

export default function SubjectModal({
  open,
  onClose,
  onSaved,
  subject,
  teachers,
}: SubjectModalProps) {
  const editing = Boolean(subject);
  const [name, setName] = useState("");
  const [subjectCode, setSubjectCode] = useState("");
  const [subjectArea, setSubjectArea] = useState("");
  const [gradeLevels, setGradeLevels] = useState<number[]>([]);
  const [subjectTags, setSubjectTags] = useState<string[]>([]);
  const [teacherChips, setTeacherChips] = useState<string[]>([]);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);

  const labelToId = useMemo(() => {
    const m = new Map<string, string>();
    teachers.forEach((t) => m.set(teacherLabel(t), t.id));
    return m;
  }, [teachers]);
  const idToLabel = useMemo(() => {
    const m = new Map<string, string>();
    teachers.forEach((t) => m.set(t.id, teacherLabel(t)));
    return m;
  }, [teachers]);
  const teacherSuggestions = useMemo(
    () => teachers.map(teacherLabel).filter((l) => !teacherChips.includes(l)),
    [teachers, teacherChips],
  );

  useEffect(() => {
    if (!open) return;
    setError(null);
    setSaved(false);
    setName(subject?.name ?? "");
    setSubjectCode(subject?.subject_code ?? "");
    setSubjectArea(subject?.subject_area ?? "");
    setGradeLevels(subject?.grade_levels ?? []);
    setSubjectTags(subject?.tags ?? []);
    // Pool labels: prefer roster label so chips round-trip to ids; fall back
    // to the read-model label for teachers missing from the roster list.
    setTeacherChips(
      (subject?.teachers ?? []).map(
        (t) =>
          idToLabel.get(t.id) ??
          `${t.teacher_code ?? "ไม่มีรหัส"} · ${t.first_name} ${t.last_name ?? ""}`.trim(),
      ),
    );
  }, [open, subject, idToLabel]);

  const toggleGrade = (level: number) =>
    setGradeLevels((prev) =>
      prev.includes(level)
        ? prev.filter((l) => l !== level)
        : [...prev, level].sort((a, b) => a - b),
    );

  const save = async () => {
    const teacherIds = teacherChips
      .map((chip) => labelToId.get(chip))
      .filter((v): v is string => Boolean(v));
    setSaving(true);
    setError(null);
    try {
      if (editing && subject) {
        await kruApi.updateSubject(subject.id, {
          name: name.trim(),
          subject_code: subjectCode.trim() || null,
          subject_area: subjectArea.trim() || null,
          grade_levels: gradeLevels,
          teacher_ids: teacherIds,
          tags: subjectTags,
        });
      } else {
        await kruApi.createSubject({
          name: name.trim(),
          subject_code: subjectCode.trim() || null,
          subject_area: subjectArea.trim() || null,
          grade_levels: gradeLevels,
          teacher_ids: teacherIds,
          tags: subjectTags,
        });
      }
      setSaved(true);
      setTimeout(() => {
        onSaved();
        onClose();
      }, 500);
    } catch (e: any) {
      setError(
        e?.response?.data?.detail ??
          e?.message ??
          "บันทึกไม่สำเร็จ — ลองอีกครั้ง",
      );
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal open={open} onOpenChange={(v) => !v && onClose()}>
      <ModalContent className="max-w-lg max-h-[90vh] overflow-y-auto">
        <ModalHeader>
          <ModalTitle>{editing ? "แก้ไขวิชา" : "เพิ่มวิชาใหม่"}</ModalTitle>
          <ModalDescription>
            วิชาใน ทะเบียนวิชาเรียน ของโรงเรียน — ชื่อเดียวกันคนละชั้นให้สร้างคนละแถว
            (เก็บรหัส สพฐ. เฉพาะชั้น)
          </ModalDescription>
        </ModalHeader>

        <div className="space-y-4">
          <div>
            <label className="mb-1 block text-xs font-medium">
              ชื่อวิชา <span className="text-destructive">*</span>
            </label>
            <Input
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="เช่น คณิตศาสตร์พื้นฐาน"
              autoFocus
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs font-medium">รหัสวิชา</label>
              <Input
                value={subjectCode}
                onChange={(e) => setSubjectCode(e.target.value)}
                placeholder="เช่น ค11101"
              />
              <p className="mt-1 text-[10px] text-muted-foreground">
                ว่าง = สร้าง SUBJ-### ให้อัตโนมัติ
              </p>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">กลุ่มสาระ</label>
              <Input
                value={subjectArea}
                onChange={(e) => setSubjectArea(e.target.value)}
                placeholder="เช่น คณิตศาสตร์"
                list="subject-area-options"
              />
              <datalist id="subject-area-options">
                {SUBJECT_AREAS_TH.map((a) => (
                  <option key={a} value={a} />
                ))}
              </datalist>
            </div>
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium">
              ช่วงชั้นที่ใช้ (เลือกได้หลายชั้น)
            </label>
            <div className="flex flex-wrap gap-1.5">
              {GRADE_LEVEL_OPTIONS.map(({ label, level }) => (
                <label
                  key={level}
                  className={`flex cursor-pointer items-center gap-1 rounded border px-2 py-1 text-xs ${
                    gradeLevels.includes(level)
                      ? "border-primary bg-primary/10 font-medium"
                      : "border-dashed text-muted-foreground hover:border-solid"
                  }`}
                >
                  <input
                    type="checkbox"
                    className="sr-only"
                    checked={gradeLevels.includes(level)}
                    onChange={() => toggleGrade(level)}
                  />
                  {label}
                </label>
              ))}
            </div>
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium">
              โครงการพิเศษ (แท็ก)
            </label>
            <TagInput
              value={subjectTags}
              onChange={setSubjectTags}
              placeholder="เช่น โครงการขยะข้าว, English Program"
            />
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium">
              ครูประจำวิชา (ทีมผู้สอน)
            </label>
            <TagInput
              value={teacherChips}
              onChange={setTeacherChips}
              placeholder="พิมพ์ชื่อครู หรือเลือกจากรายการ"
              suggestions={teacherSuggestions.slice(0, 12)}
            />
          </div>

          {error && (
            <div className="flex items-center gap-2 rounded-md border border-destructive/40 bg-destructive/10 px-3 py-2 text-xs text-destructive">
              <AlertTriangle className="h-3.5 w-3.5 shrink-0" />
              {error}
            </div>
          )}
          {saved && (
            <div className="flex items-center gap-2 rounded-md border border-green-600/40 bg-green-600/10 px-3 py-2 text-xs text-green-700 dark:text-green-400">
              <CheckCircle2 className="h-3.5 w-3.5" /> บันทึกแล้ว
            </div>
          )}
        </div>

        <ModalFooter>
          <Button variant="outline" onClick={onClose} disabled={saving}>
            ยกเลิก
          </Button>
          <Button
            onClick={save}
            disabled={saving || !name.trim()}
          >
            {saving ? (
              <Loader2 className="mr-1.5 h-4 w-4 animate-spin" />
            ) : (
              <Save className="mr-1.5 h-4 w-4" />
            )}
            {editing ? "บันทึก" : "เพิ่มวิชา"}
          </Button>
        </ModalFooter>
      </ModalContent>
    </Modal>
  );
}
