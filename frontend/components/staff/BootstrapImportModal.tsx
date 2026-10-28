"use client";

// Unified bootstrap import — 3 files (workload / activities / duties) into a
// chosen (year, term) scope. Step 1 picks target term (+ optional clone
// strategy); Step 2 provides 3 drag-&-drop slots with template downloads.
// Terms are created implicitly by the first save (snapshot) — the "clean"
// strategy therefore needs no backend call before importing.
import { useEffect, useRef, useState } from "react";
import { AlertTriangle, CheckCircle2, FileUp, Loader2, Rocket } from "lucide-react";
import { kruApi } from "@/lib/kru-api";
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
import { Badge } from "@/components/ui/badge";
import { parseSheetAoa, parseStaffTsv, staffTemplateAoa } from "@/lib/staff-tsv";
import {
  activityTemplateAoa,
  parseActivityAoa,
  parseActivityCsv,
  type ActivityImportRow,
} from "@/lib/staff-activities-parse";
import {
  dutyTemplateAoa,
  enrichDutyRowsFromRoster,
  markDutyRows,
  parseDutyAoa,
  parseDutyCsv,
  type DutyImportRow,
  type DutyRosterTeacher,
} from "@/lib/staff-duty-parse";
import { downloadTemplateXlsx } from "@/lib/xlsx-template";
import { StaffGridRow, TermSnapshot } from "@/types/staff-assignment";

const FILE_ACCEPT = ".xlsx,.xls,.csv,.tsv,.txt";
const YEAR_OPTIONS = ["2570", "2569", "2568", "2567"];

export interface BootstrapImportResult {
  academic_year: string;
  term: string;
  summary: string;
}

interface Props {
  open: boolean;
  onClose: () => void;
  academicYear: string;
  term: string;
  /** master roster — used to validate duty rows against known teachers */
  roster: DutyRosterTeacher[];
  onImported?: (result: BootstrapImportResult) => void;
}

type FileKind = "staff" | "act" | "duty";

const FILE_DEFS: Array<{
  kind: FileKind; icon: string; title: string; desc: string;
}> = [
  { kind: "staff", icon: "📄", title: "ไฟล์ภาระงาน", desc: "ครู · ห้อง · วิชา · ตารางสอน (บันทึกเต็มรูปแบบ)" },
  { kind: "act", icon: "🎯", title: "ไฟล์คาบพิเศษ", desc: "ลูกเสือ/ชุมนุม/โฮมรูม ตรึงคาบ (✨ auto)" },
  { kind: "duty", icon: "📌", title: "ไฟล์ครูเวร", desc: "เวรประจำวัน 5 คอลัมน์ (รหัส/ชื่อครู · จุดเวร · เวลา · วัน · หมายเหตุ)" },
];

async function readSheetAoa(file: File): Promise<unknown[][] | string> {
  const buf = await file.arrayBuffer();
  if (/\.(csv|tsv|txt)$/i.test(file.name)) return new TextDecoder("utf-8").decode(buf);
  const XLSX = await import("xlsx");
  const wb = XLSX.read(buf, { type: "array" });
  const ws = wb.Sheets[wb.SheetNames[0] ?? ""];
  return ws ? (XLSX.utils.sheet_to_json(ws, { header: 1 }) as unknown[][]) : [];
}

export default function BootstrapImportModal({
  open, onClose, academicYear, term, roster, onImported,
}: Props) {
  const [targetYear, setTargetYear] = useState(academicYear);
  const [targetTerm, setTargetTerm] = useState(term);
  const [strategy, setStrategy] = useState<"clean" | "clone">("clean");
  const [terms, setTerms] = useState<TermSnapshot[]>([]);
  const [cloneSource, setCloneSource] = useState<{ year: string; term: string } | null>(null);
  const [staffRows, setStaffRows] = useState<StaffGridRow[] | null>(null);
  const [actRows, setActRows] = useState<ActivityImportRow[] | null>(null);
  const [dutyRows, setDutyRows] = useState<DutyImportRow[] | null>(null);
  const [dragKind, setDragKind] = useState<FileKind | null>(null);
  const [working, setWorking] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);
  const [rowErrors, setRowErrors] = useState<string[]>([]);
  const existingDutyCache = useRef<{ key: string; items: Array<Record<string, unknown>> } | null>(null);
  const inputs = {
    staff: useRef<HTMLInputElement>(null),
    act: useRef<HTMLInputElement>(null),
    duty: useRef<HTMLInputElement>(null),
  };

  useEffect(() => {
    if (!open) return;
    setTargetYear(academicYear);
    setTargetTerm(term);
    setStrategy("clean");
    setStaffRows(null); setActRows(null); setDutyRows(null);
    setError(null); setDone(null); setRowErrors([]);
    existingDutyCache.current = null;
    kruApi.getStaffTerms()
      .then((res) => {
        const items: TermSnapshot[] = res.data?.items ?? [];
        setTerms(items);
        const first = items[0];
        if (first) setCloneSource({ year: first.academic_year, term: first.term });
      })
      .catch(() => setTerms([]));
  }, [open, academicYear, term]);

  const targetExists = terms.some((t) => t.academic_year === targetYear && t.term === targetTerm);
  const sameTarget = !!cloneSource && cloneSource.year === targetYear && cloneSource.term === targetTerm;
  const dutyOk = (dutyRows ?? []).filter((r) => !r._errs?.length && !r._dup).length;
  const dutyBad = (dutyRows ?? []).filter((r) => r._errs?.length).length;
  const dutyDup = (dutyRows ?? []).filter((r) => r._dup).length;
  const hasAnyRows = !!(staffRows?.length || actRows?.length || dutyOk > 0);
  const cloneReady = strategy !== "clone" || (!!cloneSource && !sameTarget);
  const canImport = !working && hasAnyRows && cloneReady;

  async function ensureExistingDuties(year: string, t: string) {
    const key = `${year}/${t}`;
    if (existingDutyCache.current?.key === key) return existingDutyCache.current.items;
    try {
      const res = await kruApi.getStaffDuties({ academic_year: year, term: t });
      const items = (res.data?.items ?? []) as Array<Record<string, unknown>>;
      existingDutyCache.current = { key, items };
      return items;
    } catch {
      existingDutyCache.current = { key, items: [] };
      return [];
    }
  }

  async function pickFile(kind: FileKind, file: File) {
    try {
      const data = await readSheetAoa(file);
      if (kind === "staff") {
        setStaffRows(typeof data === "string" ? parseStaffTsv(data) : parseSheetAoa(data));
      } else if (kind === "act") {
        setActRows(typeof data === "string" ? parseActivityCsv(data) : parseActivityAoa(data));
      } else {
        const rows = typeof data === "string" ? parseDutyCsv(data) : parseDutyAoa(data);
        enrichDutyRowsFromRoster(rows, roster);
        markDutyRows(rows, await ensureExistingDuties(targetYear, targetTerm));
        setDutyRows(rows);
      }
    } catch {
      setError("อ่านไฟล์ไม่สำเร็จ — ตรวจรูปแบบไฟล์");
    }
  }

  async function downloadTemplate(kind: FileKind) {
    if (kind === "staff") await downloadTemplateXlsx("staff_template.xlsx", staffTemplateAoa());
    else if (kind === "act") await downloadTemplateXlsx("activities_template.xlsx", activityTemplateAoa());
    else await downloadTemplateXlsx("duty_template.xlsx", dutyTemplateAoa());
  }

  async function importAll() {
    setWorking(true); setError(null); setDone(null); setRowErrors([]);
    try {
      const parts: string[] = [];
      const errs: string[] = [];
      if (strategy === "clone" && cloneSource) {
        const res = await kruApi.cloneStaffTerm({
          source_year: cloneSource.year, source_term: cloneSource.term,
          target_year: targetYear, target_term: targetTerm,
        });
        const d = res.data ?? {};
        parts.push(`โคลน: ${d.cloned_teachers ?? 0} คน`);
      }
      if (staffRows?.length) {
        const res = await kruApi.saveStaffBatch({
          academic_year: targetYear, term: targetTerm,
          rows: staffRows as unknown as Array<Record<string, unknown>>,
        });
        const d = res.data ?? {};
        const errsArr = (d.errors ?? []) as Array<{ row?: number; message?: string }>;
        errs.push(...errsArr.map((e) => `ภาระงาน แถว ${e.row ?? "?"}: ${e.message ?? "ผิดพลาด"}`));
        parts.push(`ภาระงาน: ${d.saved_assignments ?? 0} แถว${errsArr.length ? ` (ผิดพลาด ${errsArr.length})` : ""}`);
      }
      if (actRows?.length) {
        let ok = 0; let dup = 0;
        for (const a of actRows) {
          try {
            const raw = (a.teacher ?? "").trim();
            const hit = raw
              ? roster.find((t) =>
                  (t.full_name ?? "").trim() === raw ||
                  (t.teacher_code ?? "").trim().toLowerCase() === raw.toLowerCase())
              : null;
            const res = await kruApi.saveStaffActivity({
              academic_year: targetYear, term: targetTerm,
              activity: {
                name: a.name, band: a.band ?? null, day: a.day ?? null, periods: a.periods ?? null,
                ...(raw
                  ? hit?.teacher_code
                    ? { teacher_code: hit.teacher_code }
                    : { teacher_name: raw }
                  : {}),
                ...(a.teacher_names?.length ? { teacher_names: a.teacher_names } : {}),
              },
            });
            if (res?.data?.duplicate) dup++; else ok++;
          } catch (e: any) {
            errs.push(`กิจกรรม "${a.name}": ${e?.response?.data?.detail ?? "ผิดพลาด"}`);
          }
        }
        parts.push(`กิจกรรม: ${ok} แถว${dup ? ` (ข้ามซ้ำ ${dup})` : ""}`);
      }
      const validDuty = (dutyRows ?? []).filter((r) => !r._errs?.length && !r._dup);
      if (validDuty.length) {
        const res = await kruApi.bulkCreateStaffDuties({
          academic_year: targetYear, term: targetTerm,
          items: validDuty.map((r) => ({
            teacher_code: r.teacher_code, teacher_name: r.teacher_name,
            location: r.location, time_slot: r.time_slot,
            duty_date: r.duty_date, day: r.day, notes: r.notes,
          })),
        });
        const d = res.data ?? {};
        ((d.errors ?? []) as Array<{ row?: number; message?: string }>)
          .forEach((e) => errs.push(`เวร แถว ${e.row ?? "?"}: ${e.message ?? "ผิดพลาด"}`));
        parts.push(`เวร: ${d.created ?? 0} รายการ${d.skipped ? ` · ข้าม ${d.skipped}` : ""}${dutyDup ? ` · ซ้ำ ${dutyDup}` : ""}`);
      }
      setRowErrors(errs);
      const summary = parts.join(" · ") || "ไม่มีข้อมูลให้นำเข้า";
      setDone(summary);
      onImported?.({ academic_year: targetYear, term: targetTerm, summary });
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? "นำเข้าไม่สำเร็จ");
    } finally {
      setWorking(false);
    }
  }

  const dropzone = (def: (typeof FILE_DEFS)[number]) => {
    const rows = def.kind === "staff" ? staffRows : def.kind === "act" ? actRows : dutyRows;
    const dragging = dragKind === def.kind;
    return (
      <div
        key={def.kind}
        role="button"
        tabIndex={0}
        className={`rounded-lg border-2 border-dashed p-4 text-center transition
          ${dragging ? "border-primary bg-primary/5" : "border-muted-foreground/25 hover:border-primary/50"}`}
        onDragEnter={(e) => { e.preventDefault(); setDragKind(def.kind); }}
        onDragOver={(e) => e.preventDefault()}
        onDragLeave={() => setDragKind((k) => (k === def.kind ? null : k))}
        onDrop={(e) => {
          e.preventDefault(); setDragKind(null);
          const f = e.dataTransfer.files?.[0];
          if (f) void pickFile(def.kind, f);
        }}
        onClick={() => inputs[def.kind].current?.click()}
        onKeyDown={(e) => { if (e.key === "Enter") inputs[def.kind].current?.click(); }}
      >
        <input
          ref={inputs[def.kind]} type="file" accept={FILE_ACCEPT} className="hidden"
          onChange={async (e) => {
            const f = e.target.files?.[0];
            e.target.value = "";
            if (f) await pickFile(def.kind, f);
          }}
        />
        <div className="text-2xl" aria-hidden>{def.icon}</div>
        <div className="text-sm font-medium">{def.title}</div>
        <div className="text-xs text-muted-foreground">{def.desc}</div>
        <div className="mt-2 flex flex-wrap items-center justify-center gap-2">
          {def.kind === "duty" && rows?.length ? (
            <>
              {dutyOk > 0 && <Badge variant="success">✓ {dutyOk} แถว</Badge>}
              {dutyBad > 0 && <Badge variant="destructive">ผิดพลาด {dutyBad}</Badge>}
              {dutyDup > 0 && <Badge variant="secondary">ซ้ำ {dutyDup}</Badge>}
            </>
          ) : (
            rows && <Badge variant="success">✓ {rows.length} แถว</Badge>
          )}
          <Badge variant="secondary">
            {rows ? "ลากวาง/คลิกเพื่อเปลี่ยนไฟล์" : "ลากวางไฟล์ที่นี่ หรือคลิกเลือก"}
          </Badge>
        </div>
        <div className="mt-2" onClick={(e) => e.stopPropagation()}>
          <Button variant="outline" size="sm" className="h-7 px-2 text-xs" onClick={() => void downloadTemplate(def.kind)}>
            ⬇ เทมเพลต
          </Button>
        </div>
      </div>
    );
  };

  return (
    <Modal open={open} onOpenChange={(v) => !v && onClose()}>
      <ModalContent className="max-w-3xl">
        <ModalHeader>
          <ModalTitle className="flex items-center gap-2">
            <Rocket className="h-5 w-5" /> นำเข้าข้อมูลเริ่มต้น (3 ไฟล์)
          </ModalTitle>
          <ModalDescription>
            เลือกเทอมปลายทาง → ลากวางไฟล์ภาระงาน / คาบพิเศษ / ครูเวร → กดนำเข้า
          </ModalDescription>
        </ModalHeader>

        <div className="max-h-[70vh] space-y-4 overflow-y-auto pr-1">
          {/* Step 1 — target term scope */}
          <div className="rounded-md border p-3">
            <p className="text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
              ขั้นที่ 1 · เทอมปลายทาง
            </p>
            <div className="mt-2 grid grid-cols-2 gap-3 sm:grid-cols-4">
              <div>
                <label className="mb-1 block text-xs font-medium">ปีการศึกษา</label>
                <Input
                  list="bootstrap-years"
                  value={targetYear}
                  onChange={(e) => setTargetYear(e.target.value.replace(/\D/g, "").slice(0, 4))}
                />
                <datalist id="bootstrap-years">
                  {YEAR_OPTIONS.map((y) => <option key={y} value={y} />)}
                </datalist>
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium">เทอม</label>
                <select
                  className="w-full rounded-md border bg-transparent px-3 py-2 text-sm"
                  value={targetTerm}
                  onChange={(e) => setTargetTerm(e.target.value)}
                >
                  <option value="1">เทอม 1</option>
                  <option value="2">เทอม 2</option>
                </select>
              </div>
              <div className="col-span-2">
                <label className="mb-1 block text-xs font-medium">วิธีเริ่มต้น</label>
                <div className="flex flex-wrap gap-3 text-sm">
                  <label className="flex items-center gap-1.5">
                    <input type="radio" checked={strategy === "clean"} onChange={() => setStrategy("clean")} />
                    เริ่มเปล่า
                  </label>
                  <label className="flex items-center gap-1.5">
                    <input
                      type="radio"
                      disabled={terms.length === 0}
                      checked={strategy === "clone"}
                      onChange={() => setStrategy("clone")}
                    />
                    โคลนจากเทอมเดิม
                  </label>
                </div>
              </div>
            </div>
            {strategy === "clone" && (
              <div className="mt-3">
                <label className="mb-1 block text-xs font-medium">เทอมต้นทาง</label>
                <select
                  className="w-full rounded-md border bg-transparent px-3 py-2 text-sm"
                  value={cloneSource ? `${cloneSource.year}-${cloneSource.term}` : ""}
                  onChange={(e) => {
                    const [y = "", t = ""] = e.target.value.split("-");
                    if (y && t) setCloneSource({ year: y, term: t });
                  }}
                >
                  {terms.map((t) => (
                    <option key={`${t.academic_year}-${t.term}`} value={`${t.academic_year}-${t.term}`}>
                      เทอม {t.term}/{t.academic_year} ({t.teacher_count} คน)
                    </option>
                  ))}
                </select>
                {sameTarget && (
                  <p className="mt-1 text-xs text-red-600">เทอมต้นทางและปลายทางต้องไม่ใช่เทอมเดียวกัน</p>
                )}
              </div>
            )}
            {targetExists && (
              <div className="mt-3 flex items-center gap-2 rounded-md border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">
                <AlertTriangle className="h-4 w-4 shrink-0" />
                เทอม {targetTerm}/{targetYear} มีข้อมูลอยู่แล้ว — ข้อมูลที่นำเข้าจะถูกบันทึกทับ/ผสานกับเทอมเดิม
              </div>
            )}
          </div>

          {/* Step 2 — three file slots */}
          <div className="rounded-md border p-3">
            <p className="text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
              ขั้นที่ 2 · ไฟล์นำเข้า (ลากวางได้ทั้ง 3 ช่อง)
            </p>
            <div className="mt-2 grid grid-cols-1 gap-3 sm:grid-cols-3">
              {FILE_DEFS.map(dropzone)}
            </div>
            {dutyBad > 0 && (
              <div className="mt-2 rounded border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-800">
                <div className="font-medium">เวรที่ตรวจไม่ผ่าน ({dutyBad}):</div>
                <ul className="mt-1 max-h-28 list-disc space-y-0.5 overflow-y-auto pl-4">
                  {(dutyRows ?? []).filter((r) => r._errs?.length).map((r, i) => (
                    <li key={i}>
                      {r.teacher_name ?? r.teacher_code ?? "—"} · {r.location ?? "—"}: {r._errs!.join(", ")}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>

          {error && (
            <div className="flex items-center gap-2 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">
              <AlertTriangle className="h-4 w-4" /> {error}
            </div>
          )}
          {rowErrors.length > 0 && (
            <div className="rounded-md border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">
              <div className="font-medium">แถวที่นำเข้าไม่สำเร็จ ({rowErrors.length}):</div>
              <ul className="mt-1 max-h-32 list-disc space-y-0.5 overflow-y-auto pl-4">
                {rowErrors.map((e, i) => <li key={i}>{e}</li>)}
              </ul>
            </div>
          )}
          {done && (
            <div className="flex items-center gap-2 rounded-md border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-800">
              <CheckCircle2 className="h-4 w-4" /> ✓ {done} — บันทึกลงเทอม {targetTerm}/{targetYear}
            </div>
          )}
        </div>

        <ModalFooter>
          <Button variant="outline" onClick={onClose} disabled={working}>
            ปิด
          </Button>
          {done ? (
            <Button variant="kru" onClick={onClose} autoFocus>
              <CheckCircle2 className="mr-1.5 h-4 w-4" /> ตกลง
            </Button>
          ) : (
            <Button variant="kru" onClick={() => void importAll()} disabled={!canImport}>
              {working
                ? <Loader2 className="mr-1.5 h-4 w-4 animate-spin" />
                : <FileUp className="mr-1.5 h-4 w-4" />}
              {working ? "กำลังนำเข้า…" : "นำเข้าทั้งหมด"}
            </Button>
          )}
        </ModalFooter>
      </ModalContent>
    </Modal>
  );
}
