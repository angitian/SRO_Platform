"use client";

// Step 2 — TeacherAssignmentDrawer: right slide-over managing one teacher's
// term workload. Rows support MULTIPLE classrooms via TagInput (one row =
// one subject across many rooms); the backend expands each row into flat
// teacher_subject_assignments records. Live workload badge in the header.
import { useEffect, useMemo, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Copy,
  Loader2,
  Plus,
  Save,
  Trash2,
} from "lucide-react";
import { kruApi } from "@/lib/kru-api";
import {
  computeDraftTotal,
  DEFAULT_MAX_WEEKLY_PERIODS,
  draftRowIsComplete,
  draftRowIsEmpty,
  draftToPayload,
  DraftAssignmentRow,
  EMPTY_DRAFT_ROW,
  workloadStatusFor,
} from "@/lib/staff-assignments";
import {
  AssignmentSaveRequest,
  TeacherRosterItem,
  TermAssignment,
  WORKLOAD_LABELS,
} from "@/types/staff-assignment";
import {
  Drawer,
  DrawerBody,
  DrawerContent,
  DrawerDescription,
  DrawerFooter,
  DrawerHeader,
  DrawerTitle,
} from "@/components/ui/drawer";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { TagInput } from "@/components/ui/tag-input";
import { gradeLevelLabel, SchoolSubject, SubjectListResponse } from "@/types/subject";

interface TeacherAssignmentDrawerProps {
  open: boolean;
  onClose: () => void;
  onSaved: () => void;
  academicYear: string;
  term: string;
  teacher: TeacherRosterItem | null;
  /** current term workload rows for this teacher (prefill) */
  assignment?: TermAssignment | null;
  /** roster for resolving co-teacher names → codes on prefill */
  roster?: TeacherRosterItem[];
  classroomSuggestions?: string[];
}

/** Collapse flat saved rows into drawer drafts: same subject+periods+co-teacher → one row with many classroom tags. */
function assignmentToDrafts(
  assignment: TermAssignment | null | undefined,
  roster: TeacherRosterItem[] = []
): DraftAssignmentRow[] {
  if (!assignment || assignment.subject_assignments.length === 0) {
    return [{ ...EMPTY_DRAFT_ROW }];
  }
  const nameByCode = new Map(
    roster.filter((t) => t.teacher_code).map((t) => [t.teacher_code ?? "", t.full_name])
  );
  const nameById = new Map(
    roster.filter((t) => t.id).map((t) => [t.id, t.full_name])
  );
  const groups = new Map<string, DraftAssignmentRow>();
  for (const s of assignment.subject_assignments) {
    // v5 — prefer the multi list; fall back to the single legacy name/code.
    // drafts keep NAMES (display) — codes are resolved at save time.
    let coNames: string[] = [];
    if (s.secondary_teacher_ids?.length) {
      coNames = s.secondary_teacher_ids
        .map((id, i) => nameById.get(id) ?? s.secondary_teacher_names?.[i] ?? "")
        .filter(Boolean);
    } else if (s.secondary_teacher_name) {
      const n = nameByCode.get(s.secondary_teacher_name) ?? s.secondary_teacher_name;
      if (n) coNames = [n];
    }
    const lab = s.lab_classroom_name ?? "";
    const key = [
      s.subject_code,
      s.subject_name,
      s.periods_per_week,
      s.is_double_period ? "1" : "0",
      coNames.join(","),
      lab,
    ].join("|");
    const existing = groups.get(key);
    if (existing) {
      const room = s.classroom_name?.trim();
      if (room && !existing.classrooms.includes(room)) existing.classrooms.push(room);
    } else {
      groups.set(key, {
        subject_code: s.subject_code,
        subject_name: s.subject_name,
        classrooms: s.classroom_name ? [s.classroom_name] : [],
        periods_per_week: s.periods_per_week,
        is_double_period: s.is_double_period,
        secondary_teacher_code: coNames[0] ?? "",
        secondary_teacher_codes: coNames,
        lab_classroom_name: lab,
      });
    }
  }
  return [...groups.values()];
}

export default function TeacherAssignmentDrawer({
  open,
  onClose,
  onSaved,
  academicYear,
  term,
  teacher,
  assignment,
  roster,
  classroomSuggestions,
}: TeacherAssignmentDrawerProps) {
  const [rows, setRows] = useState<DraftAssignmentRow[]>([{ ...EMPTY_DRAFT_ROW }]);
  const [catalog, setCatalog] = useState<SchoolSubject[]>([]);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setRows(assignmentToDrafts(assignment, roster));
    setError(null);
    setDone(null);
    // ชื่อวิชา suggestions from the subject catalog (advisory — silent).
    kruApi
      .getSubjects()
      .then((res: { data: SubjectListResponse }) =>
        setCatalog((res.data.subjects ?? []).filter((s) => s.is_active)),
      )
      .catch(() => {});
  }, [open, assignment, roster]);

  const maxPeriods = assignment?.max_weekly_periods ?? DEFAULT_MAX_WEEKLY_PERIODS;
  const total = useMemo(() => computeDraftTotal(rows), [rows]);
  const status = workloadStatusFor(total, maxPeriods);

  // v5 — ครูร่วม suggestions: ชื่อครูทั้งโรงเรียน (ยกเว้นครูที่กำลังจัดภาระงาน)
  const coTeacherSuggestions = useMemo(
    () =>
      (roster ?? [])
        .filter((t) => t.id !== teacher?.id)
        .map((t) => t.full_name),
    [roster, teacher?.id]
  );

  const update = (i: number, patch: Partial<DraftAssignmentRow>) =>
    setRows((prev) => prev.map((r, j) => (j === i ? { ...r, ...patch } : r)));

  const duplicate = (i: number) =>
    setRows((prev) => {
      const src = prev[i];
      if (!src) return prev;
      return [
        ...prev.slice(0, i + 1),
        { ...src, classrooms: [] },
        ...prev.slice(i + 1),
      ];
    });

  const remove = (i: number) =>
    setRows((prev) => (prev.length === 1 ? [{ ...EMPTY_DRAFT_ROW }] : prev.filter((_, j) => j !== i)));

  const save = async () => {
    const active = rows.filter((r) => !draftRowIsEmpty(r));
    for (const r of active) {
      if (!draftRowIsComplete(r)) {
        setError("แต่ละแถวต้องกรอกชื่อวิชาและห้องเรียนอย่างน้อย 1 ห้อง");
        return;
      }
    }
    // ครูร่วม: drafts เก็บชื่อ — resolve ชื่อ→รหัส (exact match) ก่อนส่ง payload
    const nameToCode = new Map(
      (roster ?? []).map((t) => [t.full_name.trim().toLowerCase(), t.teacher_code ?? ""])
    );
    const payload: AssignmentSaveRequest = {
      academic_year: academicYear,
      term,
      subjects: draftToPayload(
        active.map((r) => ({
          ...r,
          secondary_teacher_codes: (r.secondary_teacher_codes ?? []).map((n) => {
            const c = nameToCode.get(n.trim().toLowerCase());
            return c || n; // พิมพ์รหัสตรงๆ ก็ผ่านได้
          }),
        }))
      ),
    };
    setSaving(true);
    setError(null);
    try {
      const res = await kruApi.saveTeacherAssignments(
        teacher!.id,
        payload as unknown as Record<string, unknown>
      );
      setDone(`บันทึก ${res.data?.saved_subjects ?? active.length} รายการสอนเรียบร้อย`);
      onSaved();
      setTimeout(onClose, 600);
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? "บันทึกไม่สำเร็จ");
    } finally {
      setSaving(false);
    }
  };

  if (!teacher) return null;

  return (
    <Drawer open={open} onOpenChange={(v) => !v && onClose()}>
      <DrawerContent className="sm:max-w-2xl">
        <DrawerHeader>
          <DrawerTitle className="flex items-center gap-2 text-base">
            {teacher.title ? `${teacher.title} ` : ""}
            {teacher.full_name}
            <Badge variant="secondary">{teacher.teacher_code ?? "ไม่มีรหัส"}</Badge>
          </DrawerTitle>
          <DrawerDescription className="mt-1 flex flex-wrap items-center gap-2">
            <span>{teacher.department ?? "—"}</span>
            <span>•</span>
            <span>เทอม {term}/{academicYear}</span>
            {(teacher.homeroom_classrooms ?? []).length > 0 && (
              <>
                <span>•</span>
                <span className="inline-flex items-center gap-1">
                  ประจำชั้น:
                  {(teacher.homeroom_classrooms ?? []).map((h) => (
                    <Badge key={h} variant="outline" className="text-[10px]">
                      {h}
                    </Badge>
                  ))}
                </span>
              </>
            )}
          </DrawerDescription>
          <div className="mt-2 flex items-center gap-2">
            <Badge
              variant={status === "OVERLOAD" ? "destructive" : "secondary"}
              className="tabular-nums"
            >
              {total}/{maxPeriods} คาบ/สัปดาห์ — {WORKLOAD_LABELS[status]}
            </Badge>
          </div>
        </DrawerHeader>

        <DrawerBody className="space-y-3">
          {rows.map((r, i) => (
            <div key={i} className="space-y-2 rounded-md border bg-muted/20 p-3">
              <div className="flex items-center gap-2">
                <Input
                  className="w-24"
                  value={r.subject_code}
                  placeholder="รหัสวิชา"
                  onChange={(e) => update(i, { subject_code: e.target.value })}
                />
                <Input
                  value={r.subject_name}
                  placeholder="ชื่อวิชา *"
                  list="drawer-subject-catalog"
                  onChange={(e) => {
                    const v = e.target.value;
                    const all = catalog.filter((s) => s.name === v);
                    const matched = all.length === 1 ? all[0] : undefined;
                    update(i, {
                      subject_name: v,
                      ...(matched && !r.subject_code
                        ? { subject_code: matched.subject_code ?? "" }
                        : {}),
                    });
                  }}
                />
                <Input
                  type="number"
                  min={1}
                  max={40}
                  className="w-20"
                  title="คาบ/สัปดาห์ต่อห้อง"
                  value={r.periods_per_week || ""}
                  onChange={(e) =>
                    update(i, { periods_per_week: parseInt(e.target.value, 10) || 0 })
                  }
                />
                <Button
                  variant="ghost"
                  size="sm"
                  className="h-8 w-8 shrink-0 p-0"
                  title="คัดลอกแถว (ตั้งค่าห้องใหม่)"
                  onClick={() => duplicate(i)}
                >
                  <Copy className="h-3.5 w-3.5 text-muted-foreground" />
                </Button>
                <Button
                  variant="ghost"
                  size="sm"
                  className="h-8 w-8 shrink-0 p-0"
                  title="ลบแถว"
                  onClick={() => remove(i)}
                >
                  <Trash2 className="h-3.5 w-3.5 text-muted-foreground hover:text-destructive" />
                </Button>
              </div>
              <TagInput
                value={r.classrooms}
                onChange={(v) => update(i, { classrooms: v })}
                placeholder="ห้องเรียน — พิมพ์แล้วกด Enter เช่น ป.4/1 (ได้หลายห้อง)"
                suggestions={classroomSuggestions}
              />
              <div className="flex items-start gap-3">
                <div className="min-w-0 flex-1 space-y-1.5">
                  {/* v5 — ครูร่วมหลายคน (ชื่อครู หลายคนได้ — resolve เป็นรหัสตอนบันทึก) */}
                  <TagInput
                    value={r.secondary_teacher_codes ?? []}
                    onChange={(v) =>
                      update(i, {
                        secondary_teacher_codes: v,
                        secondary_teacher_code: v[0] ?? "",
                      })
                    }
                    placeholder="ชื่อครูผู้สอนร่วม (ไม่บังคับ — พิมพ์แล้วกด Enter เพิ่มได้หลายคน)"
                    suggestions={coTeacherSuggestions}
                  />
                  {/* v2 — ห้องปฏิบัติการ */}
                  <Input
                    value={r.lab_classroom_name ?? ""}
                    placeholder="ห้องปฏิบัติการ (ไม่บังคับ) เช่น ห้องคอม 1"
                    list="drawer-lab-classrooms"
                    onChange={(e) =>
                      update(i, { lab_classroom_name: e.target.value })
                    }
                  />
                </div>
                <label className="ml-auto flex shrink-0 items-center gap-1.5 pt-1 text-xs text-muted-foreground">
                  <input
                    type="checkbox"
                    checked={r.is_double_period}
                    onChange={(e) => update(i, { is_double_period: e.target.checked })}
                  />
                  คาบคู่
                </label>
              </div>
            </div>
          ))}

          <Button
            variant="outline"
            size="sm"
            className="w-full border-dashed"
            onClick={() => setRows((prev) => [...prev, { ...EMPTY_DRAFT_ROW }])}
          >
            <Plus className="mr-1.5 h-4 w-4" /> เพิ่มวิชาที่สอน
          </Button>

          {error && (
            <div className="flex items-center gap-2 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">
              <AlertTriangle className="h-4 w-4" /> {error}
            </div>
          )}
          {done && (
            <div className="flex items-center gap-2 rounded-md border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-800">
              <CheckCircle2 className="h-4 w-4" /> {done}
            </div>
          )}
          {/* lab classroom suggestions — same pool as subject classrooms */}
          <datalist id="drawer-lab-classrooms">
            {(classroomSuggestions ?? []).map((c) => (
              <option key={c} value={c} />
            ))}
          </datalist>
          {/* subject catalog suggestions — grade-aware labels commit the name */}
          <datalist id="drawer-subject-catalog">
            {catalog.map((s) => {
              const grades = (s.grade_levels ?? []).map(gradeLevelLabel);
              const label =
                s.name +
                (grades.length ? ` (${grades.join(", ")})` : "") +
                (s.subject_code ? ` — ${s.subject_code}` : "");
              return <option key={s.id} value={s.name} label={label} />;
            })}
          </datalist>
        </DrawerBody>

        <DrawerFooter>
          <Button variant="outline" onClick={onClose} disabled={saving}>
            ยกเลิก
          </Button>
          <Button variant="kru" onClick={save} disabled={saving}>
            {saving ? (
              <Loader2 className="mr-1.5 h-4 w-4 animate-spin" />
            ) : (
              <Save className="mr-1.5 h-4 w-4" />
            )}
            บันทึกภาระงาน ({total} คาบ)
          </Button>
        </DrawerFooter>
      </DrawerContent>
    </Drawer>
  );
}
