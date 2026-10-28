"use client";

// กิจกรรมพิเศษ & คาบล็อก — school_activities registry (GradeGroup convention
// ตรง timetable_lesson_blocks.grade_group เพื่อ solver อ่านต่อได้ภายหลัง)
// + modal add/edit + Excel upload (reuse staff-activities-parse)
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Loader2, Pencil, Plus, RefreshCw, Trash2, Upload } from "lucide-react";
import { kruApi } from "@/lib/kru-api";
import { GRADE_BAND_LABELS, GradeBand } from "@/lib/staff-tsv";
import { parseActivityAoa, parseActivityCsv, ActivityImportRow } from "@/lib/staff-activities-parse";
import { SchoolActivity, TeacherRosterItem } from "@/types/staff-assignment";
import TeacherNameCombobox from "@/components/staff/TeacherNameCombobox";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Modal, ModalContent, ModalHeader, ModalTitle, ModalDescription } from "@/components/ui/modal";

const DAY_LABELS: Record<number, string> = {
  1: "จันทร์", 2: "อังคาร", 3: "พุธ", 4: "พฤหัส", 5: "ศุกร์", 6: "เสาร์", 7: "อาทิตย์",
};

const BANDS: GradeBand[] = ["primary_low", "primary_high", "lower_secondary", "upper_secondary"];

type ActForm = { name: string; band: string; day: number; periods: string; teacherId: string; teacherName: string };
const EMPTY_FORM: ActForm = { name: "", band: "", day: 1, periods: "", teacherId: "", teacherName: "" };

const parsePeriods = (s: string) =>
  s.split(",").map((p) => parseInt(p.trim(), 10)).filter((n) => !isNaN(n) && n > 0);

export default function ActivitiesView({ academicYear, term }: { academicYear: string; term: string }) {
  const [items, setItems] = useState<SchoolActivity[]>([]);
  const [teachers, setTeachers] = useState<TeacherRosterItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  // undefined = closed · null = add · activity = edit
  const [editing, setEditing] = useState<SchoolActivity | null | undefined>(undefined);
  const [form, setForm] = useState<ActForm>(EMPTY_FORM);
  const [importRows, setImportRows] = useState<ActivityImportRow[] | null>(null);
  const [importMsg, setImportMsg] = useState<string | null>(null);
  const [deduping, setDeduping] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await kruApi.getStaffActivities({ academic_year: academicYear, term });
      setItems(res.data.items ?? []);
      const tRes = await kruApi.getStaffTeachers();
      setTeachers(tRes.data?.items ?? tRes.data ?? []);
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? "โหลดกิจกรรมไม่สำเร็จ");
    } finally {
      setLoading(false);
    }
  }, [academicYear, term]);

  useEffect(() => { load(); }, [load]);

  const byBand = useMemo(() => {
    const m = new Map<string, SchoolActivity[]>();
    for (const a of items) {
      const k = a.band ?? "_all";
      m.set(k, [...(m.get(k) ?? []), a]);
    }
    return m;
  }, [items]);

  const BAND_ORDER = ["_all", "primary_low", "primary_high", "lower_secondary", "upper_secondary"];
  const orderedBands = useMemo(
    () => [...BAND_ORDER.filter((b) => byBand.has(b)), ...[...byBand.keys()].filter((b) => !BAND_ORDER.includes(b))],
    [byBand]
  );

  const openAdd = () => { setForm(EMPTY_FORM); setFormError(null); setEditing(null); };
  const openEdit = (a: SchoolActivity) => {
    setForm({ name: a.name ?? "", band: a.band ?? "", day: a.day ?? 1, periods: (a.periods ?? []).join(","), teacherId: a.teacher_id ?? "", teacherName: a.teacher_name ?? "" });
    setFormError(null);
    setEditing(a);
  };

  const save = async () => {
    if (!form.name.trim()) { setFormError("กรอกชื่อกิจกรรมก่อน"); return; }
    setSaving(true); setFormError(null);
    try {
      const periods = parsePeriods(form.periods);
      await kruApi.saveStaffActivity({
        academic_year: academicYear,
        term,
        activity: {
          ...(editing ? { id: editing.id } : {}),
          name: form.name.trim(),
          band: form.band || null,
          day: form.day,
          periods: periods.length ? periods : null,
          teacher_id: form.teacherId || null,
          teacher_name: form.teacherName.trim() || null,
        },
      });
      setEditing(undefined);
      load();
    } catch (e: any) {
      setFormError(e?.response?.data?.detail ?? e?.message ?? "บันทึกกิจกรรมไม่สำเร็จ");
    } finally {
      setSaving(false);
    }
  };

  const remove = async (id: string) => {
    try {
      await kruApi.deleteStaffActivity(id);
      load();
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? "ลบกิจกรรมไม่สำเร็จ");
    }
  };

  const onFile = async (f: File | null) => {
    if (!f) return;
    setImportMsg(null); setImportRows(null);
    try {
      if (/\.(xlsx|xls)$/i.test(f.name)) {
        const XLSX = await import("xlsx");
        const buf = await f.arrayBuffer();
        const wb = XLSX.read(buf, { type: "array" });
        const ws = wb.Sheets[wb.SheetNames[0] ?? ""];
        const aoa = (ws ? XLSX.utils.sheet_to_json(ws, { header: 1 }) : []) as unknown[][];
        setImportRows(parseActivityAoa(aoa));
      } else {
        setImportRows(parseActivityCsv(await f.text()));
      }
    } catch (e: any) {
      setImportMsg(`อ่านไฟล์ไม่สำเร็จ — ${e?.message ?? "ไฟล์ผิดรูปแบบ"}`);
    }
    if (fileRef.current) fileRef.current.value = "";
  };

  const TITLE_PAT = /^(?:ว่าที่ ร\.ต\.|ร\.ต\.|พ\.ต\.|นาย|นางสาว|นาง|อาจารย์|ดร\.|ผศ\.|รศ\.|ศ\.|เด็กชาย|เด็กหญิง|ด\.ช\.|ด\.ญ\.|ครู|อ\.|mr\.?|mrs\.?|ms\.?|miss|prof\.?|dr\.?)\s*/i;
  const stripTitle = (s: string) => s.replace(TITLE_PAT, "").replace(/\s+/g, " ").trim();
  const resolveImportTeacher = (raw?: string | null) => {
    const s = (raw ?? "").trim();
    if (!s) return {};
    const norm = stripTitle(s).toLowerCase();
    const hit = teachers.find(
      (t) =>
        stripTitle(t.full_name ?? "").toLowerCase() === norm ||
        t.teacher_code?.trim().toLowerCase() === s.toLowerCase()
    );
    return hit ? { teacher_id: hit.id } : { teacher_name: s };
  };

  const runImport = async () => {
    if (!importRows?.length) return;
    setSaving(true); setImportMsg(null);
    let ok = 0; let dup = 0; let filled = 0; let unresolved = 0; const fails: string[] = [];
    for (const r of importRows) {
      try {
        const res = await kruApi.saveStaffActivity({
          academic_year: academicYear, term,
          activity: {
            name: r.name, band: r.band || null, day: r.day,
            periods: r.periods?.length ? r.periods : null,
            ...resolveImportTeacher(r.teacher),
            ...(r.teacher_names?.length ? { teacher_names: r.teacher_names } : {}),
          },
        });
        if (res?.data?.filled_teacher) filled++;
        else if (res?.data?.duplicate) dup++;
        else ok++;
        if (res?.data?.teacher_unresolved) unresolved++;
      } catch (e: unknown) {
        fails.push(`${r.name}${(e as { response?: { data?: { detail?: string } } })?.response?.data?.detail ? ` (${(e as { response?: { data?: { detail?: string } } }).response!.data!.detail})` : ""}`);
      }
    }
    setSaving(false); setImportRows(null);
    setImportMsg(
      `นำเข้าสำเร็จ ${ok} รายการ` +
      `${filled ? ` · เติมครูผู้สอน ${filled}` : ""}` +
      `${unresolved ? ` · ไม่พบครู ${unresolved} (ครูว่าง — เลือกทีหลังได้)` : ""}` +
      `${dup ? ` · ข้ามรายการซ้ำ ${dup}` : ""}` +
      `${fails.length ? ` · ล้มเหลว ${fails.length}: ${fails.join(", ")}` : ""}`
    );
    load();
  };

  const runDedupe = async () => {
    if (!confirm("ลบรายการที่ซ้ำกัน (ชื่อ/ช่วงชั้น/วัน/คาบ ซ้ำ) เหลือกลุ่มละ 1 รายการ?")) return;
    setDeduping(true); setError(null);
    try {
      const res = await kruApi.dedupeStaffActivities({ academic_year: academicYear, term });
      setImportMsg(`ลบรายการซ้ำแล้ว ${res.data?.removed ?? 0} รายการ (${res.data?.groups ?? 0} กลุ่ม)`);
      load();
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? "ลบรายการซ้ำไม่สำเร็จ");
    } finally {
      setDeduping(false);
    }
  };

  const runClear = async () => {
    if (!confirm("ล้างข้อมูลกิจกรรมพิเศษ/คาบล็อกทั้งหมดของปี/เทอมนี้? (ลบแล้วต้องอัปโหลดใหม่)")) return;
    setDeduping(true); setError(null);
    try {
      const res = await kruApi.clearStaffActivities({ academic_year: academicYear, term });
      setImportMsg(`เคลียร์ข้อมูลแล้ว ${res.data?.removed ?? 0} รายการ`);
      load();
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? "เคลียร์ข้อมูลไม่สำเร็จ");
    } finally {
      setDeduping(false);
    }
  };

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold">กิจกรรมพิเศษ &amp; คาบล็อก</h2>
          <p className="text-xs text-muted-foreground">
            ปี {academicYear} · เทอม {term} — กิจกรรมที่ล็อกคาบทั้งโรงเรียนตามช่วงชั้น (ลูกเสือ/ชุมนุม/โฮมรูม)
          </p>
        </div>
        <div className="flex items-center gap-2">
          <input ref={fileRef} type="file" accept=".xlsx,.xls,.csv,.tsv,.txt" className="hidden" onChange={(e) => onFile(e.target.files?.[0] ?? null)} />
          <Button variant="outline" size="sm" onClick={() => fileRef.current?.click()}>
            <Upload className="mr-1.5 h-4 w-4" /> อัปโหลด Excel
          </Button>
          <Button variant="outline" size="sm" onClick={load} disabled={loading}>
            <RefreshCw className={loading ? "mr-1.5 h-4 w-4 animate-spin" : "mr-1.5 h-4 w-4"} /> รีเฟรช
          </Button>
          <Button variant="outline" size="sm" onClick={runDedupe} disabled={deduping}>
            <Trash2 className="mr-1.5 h-4 w-4" /> {deduping ? "กำลังลบ..." : "ลบรายการซ้ำ"}
          </Button>
          <Button variant="outline" size="sm" className="text-destructive hover:text-destructive" onClick={runClear} disabled={deduping}>
            <Trash2 className="mr-1.5 h-4 w-4" /> เคลียร์ข้อมูล
          </Button>
          <Button variant="kru" size="sm" onClick={openAdd}>
            <Plus className="mr-1.5 h-4 w-4" /> เพิ่มกิจกรรม
          </Button>
        </div>
      </div>

      {error && <div className="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">{error}</div>}
      {importMsg && <div className="rounded-md border border-green-200 bg-green-50 px-3 py-2 text-sm text-green-800">{importMsg}</div>}

      {/* import preview */}
      {importRows && (
        <div className="rounded-md border border-blue-200 bg-blue-50 p-3 text-sm">
          <div className="font-medium">พร้อมนำเข้า {importRows.length} รายการ</div>
          <div className="mt-1 max-h-40 overflow-y-auto text-xs text-muted-foreground">
            {importRows.slice(0, 20).map((r, i) => (
              <div key={i}>{r.name} · {r.band || "ทุกช่วงชั้น"} · {DAY_LABELS[r.day ?? 0] ?? "—"} {r.periods?.length ? `คาบ ${r.periods.join(",")}` : ""}{r.teacher ? ` · ครู ${r.teacher}` : ""}</div>
            ))}
            {importRows.length > 20 && <div>… และอีก {importRows.length - 20} รายการ</div>}
          </div>
          <div className="mt-2 flex gap-2">
            <Button variant="kru" size="sm" onClick={runImport} disabled={saving}>{saving ? "กำลังนำเข้า..." : "ยืนยันนำเข้า"}</Button>
            <Button variant="ghost" size="sm" onClick={() => setImportRows(null)}>ยกเลิก</Button>
          </div>
        </div>
      )}

      {loading ? (
        <div className="flex items-center justify-center py-16 text-sm text-muted-foreground">
          <Loader2 className="mr-2 h-4 w-4 animate-spin" /> กำลังโหลด...
        </div>
      ) : items.length === 0 ? (
        <div className="rounded-md border px-4 py-10 text-center text-sm text-muted-foreground">
          ยังไม่มีกิจกรรมในเทอมนี้ — กด "เพิ่มกิจกรรม" หรือ "อัปโหลด Excel"
        </div>
      ) : (
        <div className="space-y-3">
          {orderedBands.map((band) => {
            const list = byBand.get(band) ?? [];
            return (
            <div key={band} className="overflow-hidden rounded-md border bg-card">
              <div className="flex items-center border-b bg-muted/40 px-4 py-2 text-sm font-medium">
                {band === "_all" ? "ทุกช่วงชั้น" : GRADE_BAND_LABELS[band as GradeBand] ?? band}
                <Badge variant="secondary" className="ml-2 text-[10px]">{list.length}</Badge>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full min-w-[680px] border-collapse text-sm">
                  <thead>
                    <tr className="border-b bg-muted/30 text-left text-xs text-muted-foreground">
                      <th className="px-4 py-2 font-medium">ชื่อกิจกรรม</th>
                      <th className="px-4 py-2 font-medium">วัน/คาบ</th>
                      <th className="px-4 py-2 font-medium">จำนวนคาบ</th>
                      <th className="px-4 py-2 font-medium">ครูผู้สอน</th>
                      <th className="w-20 px-2 py-2 font-medium text-right">จัดการ</th>
                    </tr>
                  </thead>
                  <tbody>
                    {list.map((a) => (
                      <tr key={a.id} className="border-b last:border-0">
                        <td className="px-4 py-1.5 font-medium">{a.name}</td>
                        <td className="px-4 py-1.5 text-xs text-muted-foreground">
                          {DAY_LABELS[a.day ?? 0] ?? "—"}
                          {a.periods?.length ? <span className="ml-1">คาบ {a.periods.join(",")}</span> : null}
                        </td>
                        <td className="px-4 py-1.5 tabular-nums">{a.periods?.length ?? 0} คาบ</td>
                        <td className="px-4 py-1.5 text-xs text-muted-foreground">
                          {a.teacher_names?.length ? a.teacher_names.join(", ") : (a.teacher_name ?? "—")}
                        </td>
                        <td className="px-2 py-1.5">
                          <div className="flex justify-end gap-1">
                            <Button variant="ghost" size="sm" className="h-7 w-7 p-0" title="แก้ไข" onClick={() => openEdit(a)}>
                              <Pencil className="h-3.5 w-3.5 text-muted-foreground" />
                            </Button>
                            <Button variant="ghost" size="sm" className="h-7 w-7 p-0" title="ลบ" onClick={() => remove(a.id)}>
                              <Trash2 className="h-3.5 w-3.5 text-muted-foreground hover:text-destructive" />
                            </Button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
            );
          })}
        </div>
      )}

      {editing !== undefined && (
        <Modal open onOpenChange={(v) => { if (!v) setEditing(undefined); }}>
          <ModalContent className="max-w-md">
            <ModalHeader>
              <ModalTitle>{editing ? "แก้ไขกิจกรรม" : "เพิ่มกิจกรรมใหม่"}</ModalTitle>
              <ModalDescription>กิจกรรมล็อกคาบทั้งโรงเรียนตามช่วงชั้น</ModalDescription>
            </ModalHeader>
            <div className="space-y-3">
              <div>
                <label className="mb-1 block text-xs font-medium">ชื่อกิจกรรม <span className="text-destructive">*</span></label>
                <Input placeholder="เช่น ลูกเสือ" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="mb-1 block text-xs font-medium">ช่วงชั้น</label>
                  <select className="w-full rounded-md border bg-transparent px-2 py-2 text-sm"
                    value={form.band} onChange={(e) => setForm({ ...form, band: e.target.value })}>
                    <option value="">ทุกช่วงชั้น</option>
                    {BANDS.map((b) => <option key={b} value={b}>{GRADE_BAND_LABELS[b]}</option>)}
                  </select>
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium">วัน</label>
                  <select className="w-full rounded-md border bg-transparent px-2 py-2 text-sm"
                    value={form.day} onChange={(e) => setForm({ ...form, day: parseInt(e.target.value, 10) })}>
                    {Object.entries(DAY_LABELS).map(([v, l]) => <option key={v} value={v}>{l}</option>)}
                  </select>
                </div>
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium">คาบที่ล็อก</label>
                <Input placeholder="เช่น 7,8 (เว้นว่าง = ไม่ล็อกคาบ)" value={form.periods} onChange={(e) => setForm({ ...form, periods: e.target.value })} />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium">ครูผู้สอน</label>
                <TeacherNameCombobox
                  teachers={teachers}
                  value={form.teacherName}
                  onChange={(name) => setForm({ ...form, teacherName: name })}
                  onSelect={(t) => setForm((f) => ({ ...f, teacherId: t.id, teacherName: t.full_name }))}
                  placeholder="เลือกหรือพิมพ์ชื่อครู (เว้นว่างได้)"
                />
              </div>
              {formError && (
                <div className="rounded-md border border-destructive/40 bg-destructive/10 px-3 py-2 text-xs text-destructive">{formError}</div>
              )}
              <div className="flex justify-end gap-2 pt-1">
                <Button variant="ghost" onClick={() => setEditing(undefined)} disabled={saving}>ยกเลิก</Button>
                <Button variant="kru" onClick={save} disabled={saving}>
                  {saving ? "กำลังบันทึก..." : editing ? "บันทึกการแก้ไข" : "เพิ่มกิจกรรม"}
                </Button>
              </div>
            </div>
          </ModalContent>
        </Modal>
      )}
    </div>
  );
}
