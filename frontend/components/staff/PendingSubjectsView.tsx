"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import * as XLSX from "xlsx";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { kruApi } from "@/lib/kru-api";
import SubjectModal from "@/components/subjects/SubjectModal";
import type { SchoolSubject } from "@/types/subject";
import type { TeacherRosterItem } from "@/types/staff-assignment";
import { CheckCircle2, ClipboardCheck, Pencil, Upload } from "lucide-react";

interface UploadRow {
  name: string;
  subject_code?: string | null;
  subject_area?: string | null;
  grade_levels?: number[];
  tags?: string[];
}

const GRADE_RE = /(\d+)\s*(?:[-–]\s*(\d+))?/;

function expandGrades(text: string): number[] {
  const out = new Set<number>();
  for (const m of text.matchAll(new RegExp(GRADE_RE, "g"))) {
    const a = Number(m[1]);
    const b = m[2] ? Number(m[2]) : a;
    for (let g = Math.min(a, b); g <= Math.max(a, b); g++) if (g >= 1 && g <= 12) out.add(g);
  }
  return [...out].sort();
}

function headerMap(row: Record<string, unknown>): UploadRow | null {
  const get = (...keys: string[]) => {
    for (const k of Object.keys(row)) {
      const kl = k.trim().toLowerCase();
      if (keys.some((want) => kl === want || kl.includes(want))) return String(row[k] ?? "").trim();
    }
    return "";
  };
  const name = get("ชื่อวิชา", "name", "วิชา");
  if (!name) return null;
  const gradesText = get("ช่วงชั้น", "grade", "ระดับ", "ชั้น");
  const tagsText = get("แท็ก", "tag", "โครงการ");
  return {
    name,
    subject_code: get("รหัสวิชา", "code", "รหัส") || null,
    subject_area: get("กลุ่มสาระ", "area", "สาระ") || null,
    grade_levels: gradesText ? expandGrades(gradesText) : [],
    tags: tagsText ? tagsText.split(/[,;،]/).map((t) => t.trim()).filter(Boolean) : [],
  };
}

export default function PendingSubjectsView({ teachers }: { teachers: TeacherRosterItem[] }) {
  const [subjects, setSubjects] = useState<SchoolSubject[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [editSubject, setEditSubject] = useState<SchoolSubject | null | undefined>(undefined);
  const [uploadRows, setUploadRows] = useState<UploadRow[] | null>(null);
  const [uploading, setUploading] = useState(false);
  const [uploadResult, setUploadResult] = useState<string[]>([]);
  const [areaSel, setAreaSel] = useState("");
  const [teacherSel, setTeacherSel] = useState("");
  const [gradeSel, setGradeSel] = useState("");
  const [checkingAll, setCheckingAll] = useState(false);
  const fileInput = useRef<HTMLInputElement>(null);

  const pending = useMemo(() => subjects.filter((s) => s.auto_created), [subjects]);
  const lensFiltered = useMemo(() => pending.filter((s) =>
    (!areaSel || (s.subject_area ?? "อื่นๆ") === areaSel) &&
    (!teacherSel || (s.teachers ?? []).some((t) => `${t.first_name} ${t.last_name ?? ""}`.trim() === teacherSel)) &&
    (!gradeSel || (s.grade_levels ?? []).includes(Number(gradeSel)))
  ), [pending, areaSel, teacherSel, gradeSel]);
  const areas = useMemo(() => [...new Set(pending.map((s) => s.subject_area ?? "อื่นๆ"))].sort((a, b) => a.localeCompare(b, "th")), [pending]);
  const teachersOf = useMemo(() => [...new Set(pending.flatMap((s) => (s.teachers ?? []).map((t) => `${t.first_name} ${t.last_name ?? ""}`.trim()).filter(Boolean)))].sort((a, b) => a.localeCompare(b, "th")), [pending]);
  const grades = useMemo(() => [...new Set(pending.flatMap((s) => s.grade_levels ?? []))].sort((a, b) => a - b), [pending]);

  const load = async () => {
    setLoading(true); setError(null);
    try {
      const res = await kruApi.getSubjects();
      setSubjects((res.data?.subjects ?? res.data ?? []) as SchoolSubject[]);
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? "โหลดข้อมูลไม่สำเร็จ");
    } finally { setLoading(false); }
  };
  useEffect(() => { load(); }, []);

  const confirm = async (s: SchoolSubject) => {
    // เคลียร์ธงสร้างอัตโนมัติโดยไม่เปลี่ยนข้อมูลอื่น
    await kruApi.updateSubject(s.id, { auto_created: false });
    load();
  };

  const confirmAll = async () => {
    if (!pending.length || !window.confirm(`ยืนยันตรวจทั้งหมด ${pending.length} วิชา (ล้าง "สร้างอัตโนมัติ" ทุกวิชา)?`)) return;
    setCheckingAll(true);
    let ok = 0;
    for (const s of pending) {
      try { await kruApi.updateSubject(s.id, { auto_created: false }); ok++; } catch { /* keep */ }
    }
    setCheckingAll(false);
    load();
    alert(`ตรวจทั้งหมดเสร็จสิ้น: ยืนยัน ${ok}/${pending.length} วิชา`);
  };

  const onFile = async (f: File) => {
    setError(null);
    try {
      const buf = await f.arrayBuffer();
      const wb = XLSX.read(buf, { type: "array" });
      const sheetName = wb.SheetNames[0];
      const sheet = sheetName ? wb.Sheets[sheetName] : undefined;
      if (!sheet) { setError("ไม่พบชีตในไฟล์"); return; }
      const rows = (XLSX.utils.sheet_to_json(sheet) as Record<string, unknown>[])
        .map(headerMap).filter((r): r is UploadRow => r !== null);
      if (!rows.length) { setError("ไม่พบแถววิชา (ต้องมีคอลัมน์ชื่อวิชา)"); return; }
      setUploadRows(rows); setUploadResult([]);
    } catch { setError("อ่านไฟล์ไม่สำเร็จ — รองรับ .xlsx/.csv/.tsv"); }
  };

  const doUpload = async () => {
    if (!uploadRows) return;
    setUploading(true); setUploadResult([]);
    const report: string[] = [];
    const byName = new Map(subjects.map((s) => [s.name.trim().toLowerCase(), s]));
    for (const r of uploadRows) {
      try {
        const existing = byName.get(r.name.trim().toLowerCase());
        if (existing) {
          await kruApi.updateSubject(existing.id, {
            subject_code: r.subject_code ?? undefined,
            subject_area: r.subject_area ?? undefined,
            grade_levels: r.grade_levels?.length ? r.grade_levels : undefined,
            tags: r.tags?.length ? r.tags : undefined,
            auto_created: false,
          });
          report.push(`อัปเดต & ยืนยัน: ${r.name}`);
        } else {
          await kruApi.createSubject({
            name: r.name,
            subject_code: r.subject_code ?? null,
            subject_area: r.subject_area ?? null,
            grade_levels: r.grade_levels ?? [],
            tags: r.tags ?? [],
          });
          report.push(`สร้างใหม่: ${r.name}`);
        }
      } catch (e: any) {
        report.push(`ล้มเหลว ${r.name}: ${e?.response?.data?.detail ?? "ผิดพลาด"}`);
      }
    }
    setUploadResult(report); setUploading(false); setUploadRows(null);
    load();
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-lg font-semibold flex items-center gap-2">
            <ClipboardCheck className="h-5 w-5" /> วิชาที่สร้างอัตโนมัติ รอตรวจ ({pending.length})
          </h2>
          <p className="text-sm text-muted-foreground">
            วิชาที่ระบบสร้างให้ตอนอัปโหลด/วางภาระงาน — กด ✎ เพื่อกรอกรหัส/กลุ่มสาระ/ช่วงชั้นให้ครบ แล้วยืนยัน
          </p>
        </div>
        <div className="ml-auto flex items-center gap-2">
          <Button variant="outline" size="sm" onClick={() => fileInput.current?.click()}>
            <Upload className="mr-1.5 h-4 w-4" /> อัปโหลด Excel วิชา
          </Button>
          <Button variant="kru" size="sm" onClick={confirmAll} disabled={checkingAll || pending.length === 0}>
            {checkingAll ? "กำลังตรวจ…" : `ตรวจทั้งหมด (${pending.length})`}
          </Button>
        </div>
        <input ref={fileInput} type="file" accept=".xlsx,.xls,.csv,.tsv" className="hidden"
          onChange={(e) => { const f = e.target.files?.[0]; if (f) onFile(f); e.target.value = ""; }} />
      </div>

      {/* lens bar — กลุ่มสาระ / ครู / ระดับชั้น */}
      <div className="flex flex-wrap items-center gap-1.5 rounded-md border bg-muted/30 px-3 py-2 text-xs">
        <span className="font-medium text-muted-foreground">กลุ่มสาระ:</span>
        <Badge variant={areaSel === "" ? "default" : "outline"} className="cursor-pointer" onClick={() => setAreaSel("")}>รวมทั้งหมด</Badge>
        {areas.map((a) => (
          <Badge key={a} variant={areaSel === a ? "default" : "outline"} className="cursor-pointer" onClick={() => setAreaSel(a)}>
            {a} <span className="opacity-70">({pending.filter((s) => (s.subject_area ?? "อื่นๆ") === a).length})</span>
          </Badge>
        ))}
        <span className="mx-1 text-muted-foreground">|</span>
        <span className="font-medium text-muted-foreground">ครู:</span>
        <select className="rounded border bg-white px-1.5 py-1 text-xs dark:bg-card" value={teacherSel} onChange={(e) => setTeacherSel(e.target.value)}>
          <option value="">รวมทั้งหมด</option>
          {teachersOf.map((t) => <option key={t} value={t}>{t}</option>)}
        </select>
        <span className="mx-1 text-muted-foreground">|</span>
        <span className="font-medium text-muted-foreground">ระดับชั้น:</span>
        <select className="rounded border bg-white px-1.5 py-1 text-xs dark:bg-card" value={gradeSel} onChange={(e) => setGradeSel(e.target.value)}>
          <option value="">รวมทั้งหมด</option>
          {grades.map((g) => <option key={g} value={String(g)}>ชั้น {g}</option>)}
        </select>
        <Badge variant="secondary" className="ml-auto">แสดง {lensFiltered.length}/{pending.length} วิชา</Badge>
      </div>

      {error && <div className="rounded border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-800">{error}</div>}
      {uploadResult.length > 0 && (
        <div className="rounded border bg-muted/40 px-3 py-2 text-xs">
          <div className="mb-1 font-medium">ผลการนำเข้า ({uploadResult.length} แถว):</div>
          <ul className="max-h-32 list-disc space-y-0.5 overflow-y-auto pl-4">
            {uploadResult.map((r, i) => <li key={i}>{r}</li>)}
          </ul>
        </div>
      )}
      {uploadRows && (
        <div className="rounded border border-amber-300 bg-amber-50 px-3 py-2 text-sm">
          <div className="font-medium">พบ {uploadRows.length} วิชาในไฟล์ — ยืนยันนำเข้า?</div>
          <div className="mt-1 max-h-36 space-y-0.5 overflow-y-auto text-xs text-muted-foreground">
            {uploadRows.map((r, i) => (
              <div key={i}>• {r.name}{r.subject_code ? ` (${r.subject_code})` : ""}{r.subject_area ? ` · ${r.subject_area}` : ""}{r.grade_levels?.length ? ` · ชั้น ${r.grade_levels.join(",")}` : ""}</div>
            ))}
          </div>
          <div className="mt-2 flex gap-2">
            <Button size="sm" onClick={doUpload} disabled={uploading}>{uploading ? "กำลังนำเข้า…" : "นำเข้า"}</Button>
            <Button size="sm" variant="ghost" onClick={() => setUploadRows(null)}>ยกเลิก</Button>
          </div>
        </div>
      )}

      {loading ? (
        <div className="rounded-md border px-4 py-10 text-center text-sm text-muted-foreground">กำลังโหลด…</div>
      ) : pending.length === 0 ? (
        <div className="rounded-md border px-4 py-10 text-center text-sm text-muted-foreground">
          <CheckCircle2 className="mx-auto mb-2 h-6 w-6 text-green-600" />
          ไม่มีวิชารอตรวจ — ทุกวิชาในคลังถูกยืนยันแล้ว
        </div>
      ) : (
        <div className="overflow-x-auto rounded-md border">
          <table className="w-full min-w-[680px] border-collapse text-sm">
            <thead>
              <tr className="border-b bg-muted/50 text-left text-xs text-muted-foreground">
                <th className="px-3 py-2 font-medium">ชื่อวิชา</th>
                <th className="px-3 py-2 font-medium">รหัส</th>
                <th className="px-3 py-2 font-medium">กลุ่มสาระ</th>
                <th className="px-3 py-2 font-medium">ช่วงชั้น</th>
                <th className="px-3 py-2 font-medium">ครูประจำวิชา</th>
                <th className="w-24 px-2 py-2" />
              </tr>
            </thead>
            <tbody>
              {lensFiltered.map((s) => (
                <tr key={s.id} className="border-b">
                  <td className="px-3 py-2">
                    <span className="font-medium">{s.name}</span>
                    <Badge variant="outline" className="ml-2 border-amber-300 text-[10px] text-amber-700">สร้างอัตโนมัติ</Badge>
                  </td>
                  <td className="px-3 py-2 font-mono text-xs">{s.subject_code ?? <span className="text-muted-foreground">—</span>}</td>
                  <td className="px-3 py-2">{s.subject_area ?? <span className="text-muted-foreground">—</span>}</td>
                  <td className="px-3 py-2 text-xs text-muted-foreground">
                    {s.grade_levels?.length ? s.grade_levels.join(", ") : "—"}
                  </td>
                  <td className="px-3 py-2 text-xs text-muted-foreground">
                    {s.teachers?.map((t) => `${t.first_name} ${t.last_name ?? ""}`.trim()).join(", ") || "—"}
                  </td>
                  <td className="px-2 py-2">
                    <div className="flex gap-1">
                      <Button size="sm" variant="ghost" className="h-7 px-2" title="แก้ไขรายละเอียด" onClick={() => setEditSubject(s)}>
                        <Pencil className="h-3.5 w-3.5" />
                      </Button>
                      <Button size="sm" variant="kru" className="h-7 px-2 text-xs" title="ยืนยันวิชานี้ (ข้อมูลครบแล้ว)" onClick={() => confirm(s)}>
                        ยืนยัน
                      </Button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {editSubject !== undefined && (
        <SubjectModal
          open
          onClose={() => setEditSubject(undefined)}
          onSaved={async () => {
            // บันทึกผ่าน modal แล้วเคลียร์ธง auto_created ถ้าเป็นวิชารอตรวจ
            if (editSubject?.auto_created) {
              try { await kruApi.updateSubject(editSubject.id, { auto_created: false }); } catch { /* ignore */ }
            }
            setEditSubject(undefined);
            load();
          }}
          subject={editSubject}
          teachers={teachers}
        />
      )}
    </div>
  );
}
