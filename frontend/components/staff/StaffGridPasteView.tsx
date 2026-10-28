"use client";

// Staff workload grid — Excel clipboard paste + .xlsx upload + editable rows.
// Ingestion path (ADR-0020): client-side SheetJS → JSON → POST batch-save
// (same shape for paste and upload). Client validation highlights missing
// required fields; the server's per-row errors map back to grid rows.
import { Fragment, useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  ClipboardPaste,
  Download,
  FlaskConical,
  History,
  LayoutList,
  Loader2,
  Plus,
  RefreshCw,
  Rows3,
  Save,
  School,
  Trash2,
  Upload,
  Users,
} from "lucide-react";
import * as XLSX from "xlsx";
import { cn } from "@/lib/utils";
import { kruApi } from "@/lib/kru-api";
import {
  computeWorkloadTotals,
  GradeBand,
  gradeBandFromClassroom,
  GRADE_BAND_LABELS,
  parseSheetAoa,
  parseStaffTsv,
  staffTemplateAoa,
  validateStaffRow,
} from "@/lib/staff-tsv";
import {
  STAFF_GRID_HEADERS,
  StaffGridRow,
  SchoolActivity,
  TeacherRosterItem,
  TermAssignment,
  WORKLOAD_LABELS,
} from "@/types/staff-assignment";
import { gradeLevelLabel, SchoolSubject, SubjectListResponse } from "@/types/subject";
import {
  groupRowsByTeacher,
  teacherGroupKey,
  workloadStatusFor,
} from "@/lib/staff-assignments";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { PastePreviewModal } from "@/components/staff/PastePreviewModal";
import TeacherNameCombobox from "@/components/staff/TeacherNameCombobox";

interface StaffGridPasteViewProps {
  academicYear: string;
  term: string;
  /** ADR-0020 v4 — version ที่กำลังดู (null/undefined = ล่าสุด); แก้แล้วบันทึก = สร้างเวอร์ชันใหม่ */
  revision?: number | null;
  revisionLabel?: string | null;
  /** teacher_code → ชื่อครู (จาก roster) — ใช้ในสรุปภาระรวม/ตารางย่อแทนรหัส */
  nameByCode?: Record<string, string>;
  /** ทะเบียนครูของโรงเรียน — ระบบเดาชื่อครูในช่อง ชื่อ นามสกุล / ครูร่วม */
  teachers?: TeacherRosterItem[];
}

/** Flatten a term's assignments back into editable grid rows. */
function assignmentsToRows(items: TermAssignment[]): StaffGridRow[] {
  const out: StaffGridRow[] = [];
  for (const it of items) {
    const parts = it.teacher_name.split(/\s+/);
    const base: StaffGridRow = {
      teacher_code: it.teacher_code ?? null,
      first_name: parts[0] ?? "",
      last_name: parts.slice(1).join(" ") ?? "",
      department: it.department ?? null,
      program_type: it.program_type ?? "regular",
      homeroom_classroom: null,
      subject_code: null,
      subject_name: null,
      classroom_name: null,
      periods_per_week: 0,
      is_double_period: false,
      secondary_teacher_code: null,
      email: it.teacher_email ?? null,
    };
    for (const h of it.homeroom_assignments) {
      out.push({ ...base, homeroom_classroom: h.classroom_name ?? "" });
    }
    for (const s of it.subject_assignments) {
      out.push({
        ...base,
        subject_code: s.subject_code,
        subject_name: s.subject_name,
        classroom_name: s.classroom_name ?? "",
        periods_per_week: s.periods_per_week,
        is_double_period: s.is_double_period,
        secondary_teacher_code: null,
      });
    }
    if (it.homeroom_assignments.length === 0 && it.subject_assignments.length === 0) {
      out.push(base);
    }
  }
  return out;
}

export default function StaffGridPasteView({ academicYear, term, revision, revisionLabel, nameByCode = {}, teachers = [] }: StaffGridPasteViewProps) {
  const [rows, setRows] = useState<StaffGridRow[]>([]);
  const [rowErrors, setRowErrors] = useState<Record<number, string[]>>({});
  const [warnings, setWarnings] = useState<Array<{ row: number; message: string }>>([]);
  const [catalog, setCatalog] = useState<SchoolSubject[]>([]);
  const [activities, setActivities] = useState<SchoolActivity[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [notice, setNotice] = useState<{ kind: "ok" | "err"; text: string } | null>(null);
  const [preview, setPreview] = useState<{ rows: StaffGridRow[]; source: string } | null>(null);
  // prototype kru-staff — lens modes: ตาราง | รายครู | กลุ่มสาระ | ช่วงชั้น
  const [viewMode, setViewMode] = useState<"compact" | "flat" | "grouped" | "department" | "band">("compact");
  const [expandedTeachers, setExpandedTeachers] = useState<Set<string>>(new Set());
  const [showAllWorkload, setShowAllWorkload] = useState(false);
  const [openGroups, setOpenGroups] = useState<Set<string>>(new Set());
  const fileRef = useRef<HTMLInputElement>(null);
  const pasteRef = useRef<HTMLTextAreaElement>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setNotice(null);
    try {
      const res = await kruApi.getStaffAssignments({ academic_year: academicYear, term, revision_no: revision ?? null });
      setRows(assignmentsToRows(res.data?.items ?? []));
      try {
        const actRes = await kruApi.getStaffActivities({ academic_year: academicYear, term });
        setActivities(actRes.data?.items ?? []);
      } catch {
        setActivities([]);
      }
    } catch (e: any) {
      setNotice({ kind: "err", text: e?.response?.data?.detail ?? "โหลดภาระงานไม่สำเร็จ" });
    } finally {
      setLoading(false);
    }
  }, [academicYear, term, revision]);

  useEffect(() => {
    load();
  }, [load]);

  const clearAll = async () => {
    if (!confirm("ล้างข้อมูลภาระงาน/บทบาททั้งหมดของปี/เทอมนี้? (ลบแล้วต้องอัปโหลดใหม่)")) return;
    setNotice(null);
    try {
      const res = await kruApi.clearStaffAssignments({ academic_year: academicYear, term });
      setRows([]);
      setNotice({ kind: "ok", text: `เคลียร์ข้อมูลแล้ว ${res.data?.removed ?? 0} รายการ` });
      load();
    } catch (e: any) {
      setNotice({ kind: "err", text: e?.response?.data?.detail ?? "เคลียร์ข้อมูลไม่สำเร็จ" });
    }
  };

  // Subject catalog for ชื่อวิชา suggestions (advisory — silent on failure).
  useEffect(() => {
    kruApi
      .getSubjects()
      .then((res: { data: SubjectListResponse }) =>
        setCatalog((res.data.subjects ?? []).filter((s) => s.is_active)),
      )
      .catch(() => {});
  }, []);

  /** Same รหัสครู/อีเมล on DIFFERENT names = placeholder identifier — the
   * backend never merges them (falls back to name match) but the operator
   * should know the identifiers are unreliable before saving. */
  const identifierConflicts = useMemo(() => {
    const conflicts: string[] = [];
    const byCode = new Map<string, Set<string>>();
    const byEmail = new Map<string, Set<string>>();
    const full = (r: StaffGridRow) =>
      `${r.first_name ?? ""} ${r.last_name ?? ""}`.trim().toLowerCase();
    rows.forEach((r) => {
      const name = full(r);
      if (!name) return;
      const code = (r.teacher_code ?? "").trim();
      if (code) {
        byCode.set(code, (byCode.get(code) ?? new Set()).add(name));
      }
      const email = (r.email ?? "").trim().toLowerCase();
      if (email) {
        byEmail.set(email, (byEmail.get(email) ?? new Set()).add(name));
      }
    });
    byCode.forEach((names, code) => {
      if (names.size > 1)
        conflicts.push(
          `รหัสครู "${code}" ใช้กับครู ${names.size} คน — ระบบจะออกรหัส T### แยกให้แต่ละคน (รหัสนี้ไม่ควรซ้ำ)`,
        );
    });
    byEmail.forEach((names, email) => {
      if (names.size > 1)
        conflicts.push(
          `อีเมล "${email}" ใช้กับครู ${names.size} คน — ตรวจสอบว่าเป็นข้อมูล placeholder`,
        );
    });
    return conflicts;
  }, [rows]);

  const errorsByRow = useMemo(() => {
    const map: Record<number, string[]> = {};
    rows.forEach((row, i) => {
      const errs = validateStaffRow(row, i + 1);
      if (errs.length) map[i] = errs;
    });
    return map;
  }, [rows]);

  const workload = useMemo(() => computeWorkloadTotals(rows), [rows]);
  const overSet = useMemo(() => new Set(workload.filter((w) => w.over).map((w) => w.teacher_key)), [workload]);
  const workloadErrorCount = workload.filter((w) => w.over).length;

  // แผนที่ teacher_code → กิจกรรม — ผูกทุกคนที่ backend resolve เจอ (teacher_codes)
  const actByTeacherCode = useMemo(() => {
    const codeById = new Map(teachers.map((t) => [t.id, t.teacher_code ?? ""]));
    const m = new Map<string, SchoolActivity[]>();
    for (const a of activities) {
      const codes = new Set<string>();
      for (const c of a.teacher_codes ?? []) if (c) codes.add(c);
      if (a.teacher_id) { const c = codeById.get(a.teacher_id) ?? ""; if (c) codes.add(c); }
      for (const c of codes) m.set(c, [...(m.get(c) ?? []), a]);
    }
    return m;
  }, [activities, teachers]);

  // ── filter bar (Part 2: กรองตามกลุ่มสาระ/ช่วงชั้น/ห้อง/ครู/วิชา) ────────────
  const [filters, setFilters] = useState<{
    department: string;
    band: string;
    classroom: string;
    teacher: string;
    subject: string;
  }>({ department: "", band: "", classroom: "", teacher: "", subject: "" });

  const filterOptions = useMemo(() => {
    const uniq = (arr: string[]) => [...new Set(arr.filter(Boolean))].sort();
    return {
      departments: uniq(rows.map((r) => r.department ?? "")),
      classrooms: uniq(rows.flatMap((r) => [r.homeroom_classroom, r.classroom_name].filter(Boolean) as string[])),
      teachers: uniq(rows.map((r) => `${r.first_name} ${r.last_name}`.trim())),
      subjects: uniq(rows.map((r) => r.subject_name ?? "")),
    };
  }, [rows]);

  const visibleRows = useMemo(() => {
    const setFilter = (v: string) => v !== "";
    return rows
      .map((row, i) => ({ row, i }))
      .filter(({ row }) => {
        if (setFilter(filters.department) && (row.department ?? "") !== filters.department) return false;
        if (setFilter(filters.band)) {
          const band = gradeBandFromClassroom(row.homeroom_classroom) ?? gradeBandFromClassroom(row.classroom_name);
          if (band !== filters.band) return false;
        }
        if (setFilter(filters.classroom)) {
          const rooms = [row.homeroom_classroom, row.classroom_name].filter(Boolean) as string[];
          if (!rooms.includes(filters.classroom)) return false;
        }
        if (setFilter(filters.teacher) && `${row.first_name} ${row.last_name}`.trim() !== filters.teacher) return false;
        if (setFilter(filters.subject) && row.subject_name !== filters.subject) return false;
        return true;
      });
  }, [rows, filters]);

  const filterSel = (
    value: string,
    onChange: (v: string) => void,
    options: string[],
    placeholder: string
  ) => (
    <select
      className="rounded-md border bg-transparent px-2 py-1.5 text-xs"
      value={value}
      onChange={(e) => onChange(e.target.value)}
    >
      <option value="">{placeholder}</option>
      {options.map((o) => (
        <option key={o} value={o}>{o}</option>
      ))}
    </select>
  );

  const updateRow = (index: number, patch: Partial<StaffGridRow>) => {
    setRows((prev) => prev.map((r, i) => (i === index ? { ...r, ...patch } : r)));
  };

  const addRow = () => {
    setRows((prev) => [
      ...prev,
      {
        teacher_code: null,
        first_name: "",
        last_name: "",
        department: null,
        program_type: "regular",
        homeroom_classroom: null,
        subject_code: null,
        subject_name: null,
        classroom_name: null,
        periods_per_week: 0,
        is_double_period: false,
        secondary_teacher_code: null,
        email: null,
      },
    ]);
  };

  const removeRow = (index: number) => {
    setRows((prev) => prev.filter((_, i) => i !== index));
  };

  /** Ctrl/Cmd+V anywhere in the grid → parse TSV from Excel → show preview. */
  const handlePaste = (e: React.ClipboardEvent) => {
    const text = e.clipboardData.getData("text/plain");
    if (!text || !text.includes("\t")) return;
    e.preventDefault();
    const parsed = parseStaffTsv(text);
    if (!parsed.length) return;
    setPreview({ rows: parsed, source: "Clipboard" });
    if (pasteRef.current) pasteRef.current.value = "";
  };

  const handleUpload = async (file: File) => {
    try {
      const buf = await file.arrayBuffer();
      const wb = XLSX.read(buf, { type: "array" });
      const sheetName = wb.SheetNames[0];
      const sheet = sheetName ? wb.Sheets[sheetName] : undefined;
      if (!sheet) {
        setNotice({ kind: "err", text: "ไม่พบชีตข้อมูลในไฟล์ Excel" });
        return;
      }
      const aoa = XLSX.utils.sheet_to_json(sheet, { header: 1, raw: false }) as unknown[][];
      const parsed = parseSheetAoa(aoa);
      if (!parsed.length) {
        setNotice({ kind: "err", text: "ไม่พบแถวข้อมูลในไฟล์ — ตรวจสอบหัวตาราง (ชื่อครู/วิชา/ห้องเรียน...)" });
        return;
      }
      setPreview({ rows: parsed, source: file.name });
    } catch (err) {
      setNotice({ kind: "err", text: "อ่านไฟล์ Excel ไม่สำเร็จ — ตรวจสอบว่าเป็น .xlsx" });
    }
  };

  const confirmPreview = (accepted: StaffGridRow[]) => {
    setRows((prev) => [...prev, ...accepted]);
    setNotice({ kind: "ok", text: `เพิ่ม ${accepted.length} แถวแล้ว` });
    setPreview(null);
  };

  const downloadTemplate = () => {
    const ws = XLSX.utils.aoa_to_sheet(staffTemplateAoa());
    const wb = XLSX.utils.book_new();
    XLSX.utils.book_append_sheet(wb, ws, "ทะเบียนภาระงาน");
    XLSX.writeFile(wb, `staff-template-${academicYear}-${term}.xlsx`);
  };

  const handleSave = async () => {
    const serverErrs: Record<number, string[]> = {};
    const validRows = rows.filter((row, i) => {
      const errs = errorsByRow[i] ?? [];
      if (errs.length) serverErrs[i] = errs;
      return errs.length === 0;
    });
    if (validRows.length === 0) {
      setNotice({ kind: "err", text: "ไม่มีแถวที่บันทึกได้ — แก้ช่องที่ไฮไลต์แดงก่อน" });
      return;
    }
    setSaving(true);
    setNotice(null);
    setWarnings([]);
    try {
      const res = await kruApi.saveStaffBatch({
        academic_year: academicYear,
        term,
        rows: validRows as unknown as Array<Record<string, unknown>>,
      });
      const data = res.data ?? {};
      for (const er of data.errors ?? []) {
        // server row numbers are 1-based within the submitted array
        serverErrs[er.row - 1] = [...(serverErrs[er.row - 1] ?? []), er.message];
      }
      setRowErrors(serverErrs);
      setWarnings(data.warnings ?? []);
      const errCount = (data.errors ?? []).length;
      const warnCount = (data.warnings ?? []).length;
      setNotice(
        errCount > 0
          ? { kind: "err", text: `บันทึก ${data.saved_assignments ?? 0} แถว — มี ${errCount} แถวผิดพลาด (ดูแถวไฮไลต์แดง) — แถวที่ error ยังอยู่ในตาราง แก้แล้วกดบันทึกใหม่ได้` }
          : { kind: "ok", text: `บันทึกสำเร็จ: ครูใหม่ ${data.saved_teachers ?? 0} ราย, ภาระงาน ${data.saved_assignments ?? 0} รายการ${warnCount ? ` — ${warnCount} คำเตือน` : ""}` }
      );
      // หมายเหตุ: ไม่ reload ทับ grid — แถวที่ error จะยังอยู่ (ไฮไลต์แดง) ให้แก้ต่อได้
      // กด [รีเฟรชจากเซิร์ฟเวอร์] เมื่ออยากโหลดสถานะจริงจาก DB
    } catch (e: any) {
      setNotice({ kind: "err", text: e?.response?.data?.detail ?? "บันทึกไม่สำเร็จ" });
    } finally {
      setSaving(false);
    }
  };

  const inputCls = (hasError: boolean) =>
    cn(
      "w-full rounded border bg-transparent px-2 py-1 text-sm outline-none focus:ring-1",
      hasError
        ? "border-red-500 bg-red-50 text-red-900 focus:ring-red-400"
        : "border-input focus:ring-ring"
    );

  return (
    <div className="space-y-4">
      {/* toolbar */}
      <div className="flex flex-wrap items-center justify-end gap-2">
        <Button variant="outline" size="sm" onClick={downloadTemplate}>
          <Download className="mr-1.5 h-4 w-4" /> ดาวน์โหลดเทมเพลต Excel
        </Button>
        <Button variant="outline" size="sm" onClick={() => fileRef.current?.click()}>
          <Upload className="mr-1.5 h-4 w-4" /> อัปโหลดไฟล์ Excel
        </Button>
        <input
          ref={fileRef}
          type="file"
          accept=".xlsx,.xls,.csv"
          className="hidden"
          onChange={(e) => {
            const f = e.target.files?.[0];
            if (f) handleUpload(f);
            e.target.value = "";
          }}
        />
        <Button variant="outline" size="sm" onClick={() => pasteRef.current?.focus()}>
          <ClipboardPaste className="mr-1.5 h-4 w-4" /> วางข้อมูลจาก Clipboard
        </Button>
        <Button variant="kru" size="sm" onClick={handleSave} disabled={saving || loading}>
          {saving ? <Loader2 className="mr-1.5 h-4 w-4 animate-spin" /> : <Save className="mr-1.5 h-4 w-4" />}
          บันทึกทั้งหมด
        </Button>
        <Button variant="outline" size="sm" onClick={load} disabled={loading}>
          <RefreshCw className="mr-1.5 h-4 w-4" /> รีเฟรชจากเซิร์ฟเวอร์
        </Button>
        <Button variant="outline" size="sm" className="text-destructive hover:text-destructive" onClick={clearAll}>
          <Trash2 className="mr-1.5 h-4 w-4" /> เคลียร์ข้อมูล
        </Button>
        <Button variant="ghost" size="sm" onClick={addRow}>
          <Plus className="mr-1.5 h-4 w-4" /> เพิ่มแถว
        </Button>
        <div className="ml-auto flex items-center gap-1 rounded-md border p-0.5">
          <Button
            variant={viewMode === "compact" ? "kru" : "ghost"}
            size="sm"
            className="h-7 px-2 text-xs"
            onClick={() => setViewMode("compact")}
            title="ตารางย่อ — รวมวิชาและห้องใต้ชื่อครู กดเพื่อขยาย"
          >
            <Rows3 className="mr-1 h-3.5 w-3.5" /> ตารางย่อ
          </Button>
          <Button
            variant={viewMode === "flat" ? "kru" : "ghost"}
            size="sm"
            className="h-7 px-2 text-xs"
            onClick={() => setViewMode("flat")}
          >
            <LayoutList className="mr-1 h-3.5 w-3.5" /> แบบตาราง
          </Button>
          <Button
            variant={viewMode === "grouped" ? "kru" : "ghost"}
            size="sm"
            className="h-7 px-2 text-xs"
            onClick={() => setViewMode("grouped")}
          >
            <Users className="mr-1 h-3.5 w-3.5" /> จัดกลุ่มรายครู
          </Button>
          <Button
            variant={viewMode === "department" ? "kru" : "ghost"}
            size="sm"
            className="h-7 px-2 text-xs"
            onClick={() => setViewMode("department")}
            title="มุมมองกลุ่มสาระ — ครู+ภาระงานรวมตามกลุ่มสาระ"
          >
            <FlaskConical className="mr-1 h-3.5 w-3.5" /> กลุ่มสาระ
          </Button>
          <Button
            variant={viewMode === "band" ? "kru" : "ghost"}
            size="sm"
            className="h-7 px-2 text-xs"
            onClick={() => setViewMode("band")}
            title="มุมมองช่วงชั้น — ห้อง/ครู/วิชาจัดกลุ่มตาม ป.ต้น-ม.ปลาย"
          >
            <School className="mr-1 h-3.5 w-3.5" /> ช่วงชั้น
          </Button>
        </div>
        <textarea
          ref={pasteRef}
          className="sr-only"
          aria-label="วางข้อมูลจาก Excel"
          onPaste={handlePaste}
          onChange={(e) => { e.target.value = ""; }}
        />
      </div>

      {/* notices + workload summary */}
      {notice && (
        <div
          className={cn(
            "flex items-center gap-2 rounded-md border px-3 py-2 text-sm",
            notice.kind === "ok"
              ? "border-emerald-200 bg-emerald-50 text-emerald-800"
              : "border-red-200 bg-red-50 text-red-800"
          )}
        >
          {notice.kind === "ok" ? <CheckCircle2 className="h-4 w-4" /> : <AlertTriangle className="h-4 w-4" />}
          {notice.text}
        </div>
      )}

      {/* pre-save warning — placeholder identifiers on different names */}
      {identifierConflicts.length > 0 && (
        <div className="rounded-md border border-amber-300 bg-amber-50 px-3 py-2 text-sm text-amber-800">
          <div className="flex items-center gap-2 font-medium">
            <AlertTriangle className="h-4 w-4 flex-shrink-0" />
            พบตัวระบุซ้ำกับคนละชื่อ ({identifierConflicts.length} จุด) — ระบบจะ match ตามชื่อและออกรหัสแยกให้ ไม่รวมครูเป็นคนเดียว
          </div>
          <ul className="mt-1 list-disc pl-8 text-xs">
            {identifierConflicts.slice(0, 8).map((c, i) => (
              <li key={i}>{c}</li>
            ))}
            {identifierConflicts.length > 8 && (
              <li>…และอีก {identifierConflicts.length - 8} จุด</li>
            )}
          </ul>
        </div>
      )}

      {/* server warnings — identifier mismatches resolved by name match */}
      {warnings.length > 0 && (
        <div className="rounded-md border border-amber-300 bg-amber-50 px-3 py-2 text-sm text-amber-800">
          <div className="flex items-center gap-2 font-medium">
            <AlertTriangle className="h-4 w-4 flex-shrink-0" />
            {warnings.length} คำเตือนจากการบันทึก
          </div>
          <ul className="mt-1 list-disc pl-8 text-xs">
            {warnings.slice(0, 8).map((w, i) => (
              <li key={i}>แถว {w.row}: {w.message}</li>
            ))}
            {warnings.length > 8 && (
              <li>…และอีก {warnings.length - 8} คำเตือน</li>
            )}
          </ul>
        </div>
      )}

      {workload.length > 0 && (
        <div className="space-y-1.5">
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <span className="font-medium text-foreground">เช็คภาระ:</span>
            <Badge variant="secondary">{workload.length} คน</Badge>
            {workloadErrorCount > 0 ? (
              <>
                <Badge variant="destructive">เกินภาระ {workloadErrorCount} คน</Badge>
                {workload.filter((w) => w.over).map((w) => (
                  <Badge key={w.teacher_key} variant="destructive" className="font-normal">
                    {nameByCode[w.teacher_key] ?? w.teacher_key} {w.total}/{w.max} ⚠
                  </Badge>
                ))}
              </>
            ) : (
              <span className="text-muted-foreground">ไม่มีใครเกินภาระ ✓</span>
            )}
            <Button variant="ghost" size="sm" className="h-6 px-2 text-xs" onClick={() => setShowAllWorkload((v) => !v)}>
              {showAllWorkload ? "ซ่อน" : "ดูทั้งหมด"}
            </Button>
          </div>
          {showAllWorkload && (
            <div className="flex flex-wrap items-center gap-1.5 rounded-md border bg-muted/30 p-2 text-xs text-muted-foreground">
              {[...workload].sort((a, b) => b.total - a.total).map((w) => (
                <Badge key={w.teacher_key} variant={w.over ? "destructive" : "secondary"} className="font-normal">
                  {nameByCode[w.teacher_key] ?? w.teacher_key}: {w.total}/{w.max} คาบ{w.over ? " ⚠" : ""}
                </Badge>
              ))}
            </div>
          )}
        </div>
      )}

      {/* filter bar */}
      {rows.length > 0 && (
        <div className="flex flex-wrap items-center gap-2 rounded-md border bg-muted/30 px-3 py-2">
          <span className="text-xs font-medium text-muted-foreground">กรอง:</span>
          {filterSel(filters.department, (v) => setFilters((f) => ({ ...f, department: v })), filterOptions.departments, "กลุ่มสาระ")}
          {filterSel(filters.band, (v) => setFilters((f) => ({ ...f, band: v })), Object.keys(GRADE_BAND_LABELS), "ช่วงชั้น")}
          {filterSel(filters.classroom, (v) => setFilters((f) => ({ ...f, classroom: v })), filterOptions.classrooms, "ห้อง/ชั้น")}
          {filterSel(filters.teacher, (v) => setFilters((f) => ({ ...f, teacher: v })), filterOptions.teachers, "ครู")}
          {filterSel(filters.subject, (v) => setFilters((f) => ({ ...f, subject: v })), filterOptions.subjects, "วิชา")}
          <Badge variant="secondary">แสดง {visibleRows.length}/{rows.length} แถว</Badge>
          {(filters.department || filters.band || filters.classroom || filters.teacher || filters.subject) && (
            <Button
              variant="ghost"
              size="sm"
              className="h-6 px-2 text-xs"
              onClick={() => setFilters({ department: "", band: "", classroom: "", teacher: "", subject: "" })}
            >
              ล้างตัวกรอง
            </Button>
          )}
        </div>
      )}

      {revisionLabel && (
        <div className="flex items-center gap-2 rounded-md border border-amber-300 bg-amber-50 px-3 py-2 text-sm text-amber-800">
          <History className="h-4 w-4 flex-shrink-0" />
          กำลังดูเวอร์ชัน: <b>{revisionLabel}</b> — แก้ไขแล้วกดบันทึกจะสร้างเวอร์ชันใหม่ (ประวัติเก่ายังเก็บไว้)
        </div>
      )}

      {/* editable grid / grouped accordion */}
      {loading ? (
        <div className="flex items-center justify-center py-16 text-sm text-muted-foreground">
          <Loader2 className="mr-2 h-4 w-4 animate-spin" /> กำลังโหลดภาระงาน...
        </div>
      ) : viewMode === "compact" ? (
        <CompactWorkloadView
          rows={visibleRows.map((v) => v.row)}
          nameByCode={nameByCode}
          overSet={overSet}
          expanded={expandedTeachers}
          actByTeacherCode={actByTeacherCode}
          onToggle={(key) =>
            setExpandedTeachers((prev) => {
              const next = new Set(prev);
              if (next.has(key)) next.delete(key);
              else next.add(key);
              return next;
            })
          }
        />
      ) : viewMode === "department" ? (
        <DepartmentLensView rows={visibleRows.map((v) => v.row)} />
      ) : viewMode === "band" ? (
        <BandLensView rows={visibleRows.map((v) => v.row)} />
      ) : viewMode === "grouped" ? (
        <GroupedWorkloadView
          rows={visibleRows.map((v) => v.row)}
          openGroups={openGroups}
          onToggle={(key) =>
            setOpenGroups((prev) => {
              const next = new Set(prev);
              if (next.has(key)) next.delete(key);
              else next.add(key);
              return next;
            })
          }
        />
      ) : (
        <div onPaste={handlePaste} className="overflow-x-auto rounded-md border">
          <table className="w-full min-w-[1250px] border-collapse text-sm">
            <thead>
              <tr className="border-b bg-muted/50 text-left text-xs text-muted-foreground">
                {STAFF_GRID_HEADERS.map((h) => (
                  <th key={h} className="whitespace-nowrap px-2 py-2 font-medium">
                    {h}
                  </th>
                ))}
                <th className="w-10 px-1 py-2" />
              </tr>
            </thead>
            <tbody>
              {rows.length === 0 && (
                <tr>
                  <td colSpan={STAFF_GRID_HEADERS.length + 1} className="px-4 py-10 text-center text-muted-foreground">
                    ยังไม่มีภาระงานสำหรับเทอมนี้ — วางข้อมูลจาก Excel หรือกด [เพิ่มแถว] แล้วคัดลอกวาง
                  </td>
                </tr>
              )}
              {rows.length > 0 && visibleRows.length === 0 && (
                <tr>
                  <td colSpan={STAFF_GRID_HEADERS.length + 1} className="px-4 py-10 text-center text-muted-foreground">
                    ไม่มีแถวตรงกับตัวกรอง — ล้างตัวกรองเพื่อดูทั้งหมด
                  </td>
                </tr>
              )}
              {visibleRows.map(({ row, i }) => {
                const errs = rowErrors[i] ?? errorsByRow[i] ?? [];
                const hasErr = errs.length > 0;
                return (
                  <tr key={i} className={cn("border-b", hasErr && "bg-red-50/60")}>
                    <td className="px-1 py-1">
                      <TeacherNameCombobox
                        inputClassName="h-auto rounded-md border bg-transparent px-2 py-1 text-sm shadow-none"
                        teachers={teachers}
                        value={[row.first_name, row.last_name].filter(Boolean).join(" ")}
                        placeholder="ชื่อ นามสกุล"
                        onChange={(v) => {
                          const parts = v.split(/\s+/);
                          const m = teachers.find((t) => t.full_name.trim().toLowerCase() === v.trim().toLowerCase());
                          updateRow(i, {
                            first_name: parts[0] ?? "",
                            last_name: parts.slice(1).join(" "),
                            ...(m ? { teacher_code: m.teacher_code ?? null } : {}),
                          });
                        }}
                        onSelect={(t) =>
                          updateRow(i, {
                            first_name: t.first_name,
                            last_name: t.last_name,
                            teacher_code: t.teacher_code ?? null,
                          })
                        }
                      />
                    </td>
                    <td className="px-1 py-1">
                      <input className={inputCls(false)} value={row.department ?? ""} placeholder="กลุ่มสาระ"
                        onChange={(e) => updateRow(i, { department: e.target.value || null })} />
                    </td>
                    <td className="px-1 py-1">
                      <select className={inputCls(false)} value={row.program_type ?? "regular"}
                        onChange={(e) => updateRow(i, { program_type: e.target.value })}>
                        <option value="regular">regular</option>
                        <option value="mep">mep</option>
                        <option value="ep">ep</option>
                      </select>
                    </td>
                    <td className="px-1 py-1">
                      <input className={inputCls(false)} value={row.homeroom_classroom ?? ""} placeholder="ป.4/1"
                        onChange={(e) => updateRow(i, { homeroom_classroom: e.target.value || null })} />
                    </td>
                    <td className="px-1 py-1">
                      <input className={inputCls(hasErr)} value={row.subject_code ?? ""} placeholder="ค21101"
                        onChange={(e) => updateRow(i, { subject_code: e.target.value || null })} />
                    </td>
                    <td className="px-1 py-1">
                      <input className={inputCls(hasErr)} value={row.subject_name ?? ""} placeholder="คณิตศาสตร์พื้นฐาน"
                        list="staff-subject-catalog"
                        onChange={(e) => {
                          const v = e.target.value || null;
                          // catalog suggestion picked → auto-fill its รหัสวิชา
                          // (only when the name resolves to exactly one row)
                          const all = v
                            ? catalog.filter((s) => s.name === v)
                            : [];
                          const matched =
                            all.length === 1 ? all[0] : undefined;
                          updateRow(i, {
                            subject_name: v,
                            ...(matched && !row.subject_code
                              ? { subject_code: matched.subject_code }
                              : {}),
                          });
                        }} />
                    </td>
                    <td className="px-1 py-1">
                      <input className={inputCls(hasErr)} value={row.classroom_name ?? ""} placeholder="ม.1/1"
                        onChange={(e) => updateRow(i, { classroom_name: e.target.value || null })} />
                    </td>
                    <td className="px-1 py-1">
                      <input type="number" min={0} max={40} className={inputCls(hasErr)} value={row.periods_per_week || ""}
                        placeholder="3"
                        onChange={(e) => updateRow(i, { periods_per_week: parseInt(e.target.value, 10) || 0 })} />
                    </td>
                    <td className="px-1 py-1">
                      <TeacherNameCombobox
                        className="w-36"
                        inputClassName="h-auto rounded-md border bg-transparent px-2 py-1 text-sm shadow-none"
                        teachers={teachers}
                        value={row.secondary_teacher_name ?? ""}
                        placeholder="ชื่อครูร่วม"
                        allowNew={false}
                        onChange={(v) => {
                          const m = teachers.find((t) => t.full_name.trim().toLowerCase() === v.trim().toLowerCase());
                          updateRow(i, {
                            secondary_teacher_name: v || null,
                            secondary_teacher_code: m?.teacher_code ?? null,
                          });
                        }}
                        onSelect={(t) =>
                          updateRow(i, {
                            secondary_teacher_name: t.full_name,
                            secondary_teacher_code: t.teacher_code ?? null,
                          })
                        }
                      />
                    </td>
                    <td className="px-1 py-1">
                      <input className={inputCls(false)} value={row.email ?? ""} placeholder="teacher@school.ac.th"
                        onChange={(e) => updateRow(i, { email: e.target.value || null })} />
                    </td>
                    <td className="px-1 py-1">
                      <div className="flex items-center justify-end gap-1">
                        <GradeBandChip row={row} />
                        <Button variant="ghost" size="sm" className="h-7 w-7 p-0" onClick={() => removeRow(i)}>
                          <Trash2 className="h-3.5 w-3.5 text-muted-foreground hover:text-destructive" />
                        </Button>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          {/* subject catalog suggestions — label shows per-grade code
              ("คณิตศาสตร์ (ป.1) — ค11101") while committing only the name */}
          <datalist id="staff-subject-catalog">
            {catalog.map((s) => {
              const grades = (s.grade_levels ?? []).map(gradeLevelLabel);
              const label =
                s.name +
                (grades.length ? ` (${grades.join(", ")})` : "") +
                (s.subject_code ? ` — ${s.subject_code}` : "");
              return <option key={s.id} value={s.name} label={label} />;
            })}
          </datalist>
        </div>
      )}

      <PastePreviewModal
        open={!!preview}
        onClose={() => setPreview(null)}
        rows={preview?.rows ?? []}
        source={preview?.source ?? ""}
        existingRows={rows}
        onConfirm={confirmPreview}
      />
    </div>
  );
}

/** ช่วงชั้น (grade band) — derive จากชื่อห้อง ประจำชั้น/ห้องที่สอน (อ่านอย่างเดียว) */
function GradeBandChip({ row }: { row: StaffGridRow }) {
  const band =
    gradeBandFromClassroom(row.homeroom_classroom) ?? gradeBandFromClassroom(row.classroom_name);
  if (!band) return null;
  return (
    <Badge variant="outline" className="mr-1 whitespace-nowrap text-[10px]">
      {GRADE_BAND_LABELS[band]}
    </Badge>
  );
}

/** Grouped view — accordion รายครูแบบ drawer (read-only; แก้ไขในโหมดแบบตาราง) */
function GroupedWorkloadView({
  rows,
  openGroups,
  onToggle,
}: {
  rows: StaffGridRow[];
  openGroups: Set<string>;
  onToggle: (key: string) => void;
}) {
  const groups = useMemo(() => groupRowsByTeacher(rows), [rows]);
  if (groups.length === 0) {
    return (
      <div className="rounded-md border px-4 py-10 text-center text-sm text-muted-foreground">
        ยังไม่มีภาระงานสำหรับเทอมนี้
      </div>
    );
  }
  return (
    <div className="space-y-2">
      {groups.map((g) => {
        const open = openGroups.has(g.key);
        const status = workloadStatusFor(g.total_periods);
        return (
          <div key={g.key} className="rounded-md border bg-card">
            <button
              onClick={() => onToggle(g.key)}
              className="flex w-full flex-wrap items-center gap-2 px-4 py-3 text-left hover:bg-muted/30"
            >
              {open ? <ChevronDown className="h-4 w-4" /> : <ChevronRight className="h-4 w-4" />}
              <span className="font-medium">{g.teacher_name || "—"}</span>
              {g.teacher_code && (
                <Badge variant="outline" className="font-mono text-[10px]">
                  {g.teacher_code}
                </Badge>
              )}
              {g.department && (
                <span className="text-xs text-muted-foreground">{g.department}</span>
              )}
              {g.homeroom_classrooms.map((h) => (
                <Badge key={h} variant="secondary" className="text-[10px]">
                  ประจำชั้น {h}
                </Badge>
              ))}
              <Badge
                variant={status === "OVERLOAD" ? "destructive" : "secondary"}
                className="ml-auto tabular-nums"
              >
                {g.total_periods} คาบ/สัปดาห์ — {WORKLOAD_LABELS[status]}
              </Badge>
            </button>
            {open && (
              <div className="space-y-1.5 border-t px-4 py-3">
                {g.subjects.length === 0 && (
                  <p className="text-xs text-muted-foreground">ยังไม่มีรายวิชาที่สอน</p>
                )}
                {g.subjects.map((s, i) => (
                  <div key={i} className="flex flex-wrap items-center gap-2 text-sm">
                    <span className="font-mono text-xs text-muted-foreground">
                      {s.subject_code || "—"}
                    </span>
                    <span>{s.subject_name || "—"}</span>
                    {s.classroom_name && (
                      <Badge variant="outline" className="text-[10px]">
                        {s.classroom_name}
                      </Badge>
                    )}
                    <span className="text-xs text-muted-foreground tabular-nums">
                      {s.periods_per_week} คาบ
                    </span>
                    {s.secondary_teacher_code && (
                      <span className="text-xs text-muted-foreground">
                        ร่วมสอน: {s.secondary_teacher_code}
                      </span>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}

// ── Lens views (port จาก prototype kru-staff — read-only pivots) ──────────────
/** 🧪 กลุ่มสาระ — dept → teachers → periods (departmentLens) */
function DepartmentLensView({ rows }: { rows: StaffGridRow[] }) {
  const groups = useMemo(() => {
    const map = new Map<
      string,
      {
        department: string;
        teachers: Map<string, { key: string; name: string; code: string | null; total: number }>;
        total: number;
      }
    >();
    for (const r of rows) {
      const dept = (r.department ?? "").trim() || "อื่นๆ";
      let g = map.get(dept);
      if (!g) {
        g = { department: dept, teachers: new Map(), total: 0 };
        map.set(dept, g);
      }
      const key = teacherGroupKey(r);
      if (!g.teachers.has(key)) {
        g.teachers.set(key, {
          key,
          name: `${r.first_name ?? ""} ${r.last_name ?? ""}`.trim(),
          code: r.teacher_code ?? null,
          total: 0,
        });
      }
      if (r.subject_code || r.subject_name) {
        g.teachers.get(key)!.total += r.periods_per_week || 0;
        g.total += r.periods_per_week || 0;
      }
    }
    return [...map.values()].sort((a, b) =>
      a.department.localeCompare(b.department, "th"),
    );
  }, [rows]);

  if (groups.length === 0) {
    return (
      <div className="rounded-md border px-4 py-10 text-center text-sm text-muted-foreground">
        ยังไม่มีภาระงานสำหรับเทอมนี้
      </div>
    );
  }
  return (
    <div className="grid gap-3 md:grid-cols-2">
      {groups.map((g) => (
        <div key={g.department} className="rounded-md border bg-card">
          <div className="flex items-center gap-2 border-b px-4 py-2.5">
            <span className="font-medium">{g.department}</span>
            <Badge variant="secondary" className="text-[10px]">
              {g.teachers.size} คน
            </Badge>
            <Badge variant="outline" className="ml-auto tabular-nums">
              {g.total} คาบ/สัปดาห์
            </Badge>
          </div>
          <div className="flex flex-wrap gap-1.5 px-4 py-3">
            {[...g.teachers.values()].map((t) => (
              <Badge
                key={t.key}
                variant="outline"
                className="whitespace-nowrap text-xs"
                title={t.code ?? undefined}
              >
                {t.name || "—"}
                {t.total > 0 && (
                  <span className="ml-1 text-muted-foreground tabular-nums">
                    {t.total}
                  </span>
                )}
              </Badge>
            ))}
          </div>
        </div>
      ))}
    </div>
  );
}

const LENS_BAND_ORDER: GradeBand[] = [
  "primary_low",
  "primary_high",
  "lower_secondary",
  "upper_secondary",
];

/** 🏫 ช่วงชั้น — band → homerooms/teachers/subjects/periods (bandLens) */
function BandLensView({ rows }: { rows: StaffGridRow[] }) {
  const groups = useMemo(() => {
    const map = new Map<
      GradeBand,
      {
        band: GradeBand;
        homerooms: Map<string, { name: string; room: string }>;
        teachers: Map<string, string>;
        subjects: Map<string, { count: number; periods: number }>;
        periods: number;
      }
    >();
    const ensure = (b: GradeBand) => {
      let g = map.get(b);
      if (!g) {
        g = { band: b, homerooms: new Map(), teachers: new Map(), subjects: new Map(), periods: 0 };
        map.set(b, g);
      }
      return g;
    };
    for (const r of rows) {
      const tKey = teacherGroupKey(r);
      const tName = `${r.first_name ?? ""} ${r.last_name ?? ""}`.trim();
      const hb = gradeBandFromClassroom(r.homeroom_classroom);
      const sb = gradeBandFromClassroom(r.classroom_name);
      for (const b of new Set([hb, sb].filter((x): x is GradeBand => !!x))) {
        const g = ensure(b);
        g.teachers.set(tKey, tName);
        if (hb === b && r.homeroom_classroom) {
          g.homerooms.set(tKey, { name: tName, room: r.homeroom_classroom });
        }
        if (sb === b && (r.subject_name || r.subject_code)) {
          const k = r.subject_name ?? r.subject_code ?? "—";
          const cur = g.subjects.get(k) ?? { count: 0, periods: 0 };
          cur.count += 1;
          cur.periods += r.periods_per_week || 0;
          g.subjects.set(k, cur);
          g.periods += r.periods_per_week || 0;
        }
      }
    }
    return [
      ...LENS_BAND_ORDER.map((b) => map.get(b)).filter(
        (g): g is NonNullable<typeof g> => !!g,
      ),
      ...[...map.values()].filter((g) => !LENS_BAND_ORDER.includes(g.band)),
    ];
  }, [rows]);

  if (groups.length === 0) {
    return (
      <div className="rounded-md border px-4 py-10 text-center text-sm text-muted-foreground">
        ยังไม่มีภาระงานสำหรับเทอมนี้ (หรือชื่อห้องอ่านช่วงชั้นไม่ได้ เช่น ไม่ขึ้นต้น ป./ม.)
      </div>
    );
  }
  return (
    <div className="grid gap-3 md:grid-cols-2">
      {groups.map((g) => (
        <div key={g.band} className="rounded-md border bg-card">
          <div className="flex items-center gap-2 border-b px-4 py-2.5">
            <span className="font-medium">{GRADE_BAND_LABELS[g.band]}</span>
            <Badge variant="secondary" className="text-[10px]">
              {g.teachers.size} คน
            </Badge>
            <Badge variant="outline" className="ml-auto tabular-nums">
              {g.periods} คาบ/สัปดาห์
            </Badge>
          </div>
          <div className="space-y-2 px-4 py-3">
            {g.homerooms.size > 0 && (
              <div className="flex flex-wrap items-center gap-1.5">
                <span className="text-xs text-muted-foreground">ประจำชั้น:</span>
                {[...g.homerooms.values()].map((h) => (
                  <Badge key={h.room + h.name} variant="secondary" className="text-[10px]">
                    {h.room} · {h.name}
                  </Badge>
                ))}
              </div>
            )}
            {g.subjects.size > 0 && (
              <div className="flex flex-wrap items-center gap-1.5">
                <span className="text-xs text-muted-foreground">วิชา:</span>
                {[...g.subjects.entries()].map(([name, s]) => (
                  <Badge key={name} variant="outline" className="text-[10px]">
                    {name}
                    <span className="ml-1 text-muted-foreground tabular-nums">
                      {s.periods} คาบ
                    </span>
                  </Badge>
                ))}
              </div>
            )}
          </div>
        </div>
      ))}
    </div>
  );
}

/** ตารางย่อ (prototype compact table) — รวมวิชา+ห้องไว้ใต้แทบชื่อครู กด ▸ เพื่อขยาย */
function CompactWorkloadView({
  rows,
  nameByCode,
  overSet,
  expanded,
  onToggle,
  actByTeacherCode,
}: {
  rows: StaffGridRow[];
  nameByCode: Record<string, string>;
  overSet: Set<string>;
  expanded: Set<string>;
  onToggle: (key: string) => void;
  actByTeacherCode?: Map<string, SchoolActivity[]>;
}) {
  const byTeacher = useMemo(() => {
    const m = new Map<string, StaffGridRow[]>();
    for (const r of rows) {
      const k = (r.teacher_code ?? "").trim() || "(ไม่ระบุรหัส)";
      m.set(k, [...(m.get(k) ?? []), r]);
    }
    return [...m.entries()].sort(([a], [b]) => a.localeCompare(b));
  }, [rows]);

  if (byTeacher.length === 0) {
    return (
      <div className="rounded-md border px-4 py-10 text-center text-sm text-muted-foreground">
        ยังไม่มีภาระงานสำหรับเทอมนี้ — สลับไป "แบบตาราง" เพื่อวาง/แก้ไขข้อมูล
      </div>
    );
  }

  return (
    <div className="overflow-x-auto rounded-md border">
      <table className="w-full min-w-[720px] border-collapse text-sm">
        <thead>
          <tr className="border-b bg-muted/50 text-left text-xs text-muted-foreground">
            <th className="px-3 py-2 font-medium">ครู</th>
            <th className="px-3 py-2 font-medium">กลุ่มสาระ</th>
            <th className="px-3 py-2 font-medium">ห้องประจำชั้น</th>
            <th className="px-3 py-2 font-medium text-right">รวมคาบ/สัปดาห์</th>
          </tr>
        </thead>
        <tbody>
          {byTeacher.map(([code, list]) => {
            const open = expanded.has(code);
            const t = list[0] ?? ({} as StaffGridRow);
            const fallbackName = [t.first_name, t.last_name].filter(Boolean).join(" ");
            const name = nameByCode[code] ?? (fallbackName || "—");
            const total = list.reduce((s, r) => s + (r.periods_per_week || 0), 0);
            return (
              <Fragment key={code}>
                <tr
                  className="cursor-pointer border-b bg-card hover:bg-muted/40"
                  onClick={() => onToggle(code)}
                >
                  <td className="px-3 py-2">
                    <span className="mr-1.5 inline-block w-4 text-muted-foreground">{open ? "▾" : "▸"}</span>
                    <span className="font-medium">{name}</span>
                    <span className="ml-1.5 font-mono text-xs text-muted-foreground">{code}</span>
                  </td>
                  <td className="px-3 py-2 text-muted-foreground">{t.department ?? "—"}</td>
                  <td className="px-3 py-2 text-muted-foreground">{t.homeroom_classroom ?? "—"}</td>
                  <td className="px-3 py-2 text-right tabular-nums font-medium">
                    <span className={overSet.has(code) ? "text-red-600" : undefined}>{total} คาบ{overSet.has(code) ? " ⚠" : ""}</span>
                    <Badge variant="secondary" className="ml-1.5 text-[10px]">{list.length} แถว</Badge>
                  </td>
                </tr>
                {open &&
                  list.map((r, j) => (
                    <tr key={j} className="border-b bg-muted/20 text-sm">
                      <td className="px-3 py-1.5 pl-10">
                        <span className="font-medium">{r.subject_name ?? r.subject_code ?? "—"}</span>
                        {r.subject_code && r.subject_name && (
                          <span className="ml-1 font-mono text-xs text-muted-foreground">{r.subject_code}</span>
                        )}
                      </td>
                      <td className="px-3 py-1.5 text-muted-foreground" colSpan={2}>
                        {r.classroom_name ?? "—"}
                        {r.secondary_teacher_code && (
                          <span className="ml-2 text-xs">ร่วม: {nameByCode[r.secondary_teacher_code] ?? r.secondary_teacher_code}</span>
                        )}
                        {r.is_double_period && <Badge variant="outline" className="ml-2 text-[10px]">คาบคู่</Badge>}
                      </td>
                      <td className="px-3 py-1.5 text-right tabular-nums">{r.periods_per_week} คาบ</td>
                    </tr>
                  ))}
                {open &&
                  (actByTeacherCode?.get(code) ?? []).map((a) => (
                    <tr key={`act-${a.id}`} className="border-b bg-amber-50/50 text-sm">
                      <td className="px-3 py-1.5 pl-10">
                        <Badge variant="outline" className="mr-2 text-[10px]">กิจกรรม</Badge>
                        <span className="font-medium">{a.name}</span>
                        {a.band && <span className="ml-1.5 text-xs text-muted-foreground">{a.band}</span>}
                      </td>
                      <td className="px-3 py-1.5 text-muted-foreground" colSpan={2}>
                        {a.day != null ? `วัน${["จันทร์","อังคาร","พุธ","พฤหัสบดี","ศุกร์","เสาร์","อาทิตย์"][a.day] ?? a.day}` : "—"}
                        {a.periods?.length ? ` คาบ ${a.periods.join(",")}` : ""}
                      </td>
                      <td className="px-3 py-1.5 text-right tabular-nums">{a.periods?.length ?? 0} คาบ</td>
                    </tr>
                  ))}
              </Fragment>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
