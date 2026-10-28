"use client";

// ทะเบียนห้องเรียน — rooms registry เขียน classrooms ตารางเดียวกับ timetable/students
// (port จาก prototype renderRooms — lens filter ระดับชั้น/อาคาร/โครงการ + โหมดจัดกลุ่มย่อ-ขยาย)
import { Fragment, useCallback, useEffect, useMemo, useState } from "react";
import { ChevronDown, ChevronRight, Loader2, Pencil, Plus, RefreshCw, Trash2 } from "lucide-react";
import { kruApi } from "@/lib/kru-api";
import {
  GRADE_BAND_LABELS,
  GradeBand,
  gradeBandFromClassroom,
} from "@/lib/staff-tsv";
import { StaffRoom, TeacherRosterItem } from "@/types/staff-assignment";
import TeacherNameCombobox from "@/components/staff/TeacherNameCombobox";
import { gradeLevelLabel } from "@/types/subject";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Modal, ModalContent, ModalHeader, ModalTitle, ModalDescription } from "@/components/ui/modal";

const ROOM_TYPE_LABELS: Record<string, string> = {
  homeroom: "ห้องเรียน",
  lab: "ปฏิบัติการ",
  special: "พิเศษ",
};

/** ป.1-ป.6 (ช่วงต่อเนื่อง) / ป.1, ป.3 (ไม่ต่อเนื่อง) จากรายการ grade levels */
function gradeRangeLabel(grades: number[]): string {
  const sorted = [...grades].sort((a, b) => a - b);
  if (!sorted.length) return "—";
  const parts: string[] = [];
  let start = sorted[0]!;
  let prev = sorted[0]!;
  for (let i = 1; i <= sorted.length; i++) {
    const g = sorted[i];
    if (g !== undefined && g === prev + 1) { prev = g; continue; }
    parts.push(start === prev ? gradeLevelLabel(start) : `${gradeLevelLabel(start)}-${gradeLevelLabel(prev)}`);
    if (g !== undefined) start = prev = g;
  }
  return parts.join(", ");
}

type RoomForm = { name: string; room_type: string; teacher_name: string; teacher_code: string; building: string; floor: string };
const EMPTY_FORM: RoomForm = { name: "", room_type: "homeroom", teacher_name: "", teacher_code: "", building: "", floor: "" };

const norm = (s: string | null | undefined) => (s ?? "").trim().toLowerCase();

const BANDS: GradeBand[] = ["primary_low", "primary_high", "lower_secondary", "upper_secondary"];

export default function RoomsView({ academicYear, term, teachers = [] }: { academicYear: string; term: string; teachers?: TeacherRosterItem[] }) {
  const [items, setItems] = useState<StaffRoom[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  // lens filters (prototype: roomBandFilter / buildingFilter / roomTagSel / roomTypeFilter)
  const [bandFilter, setBandFilter] = useState<"" | GradeBand | "facilities">("");
  const [buildingFilter, setBuildingFilter] = useState("");
  const [tagSel, setTagSel] = useState<string[]>([]);
  const [tagMenuOpen, setTagMenuOpen] = useState(false);
  const [typeFilter, setTypeFilter] = useState("");
  // mode: "flat" รวมทั้งหมด (ตาราง) | "grouped" จัดกลุ่มย่อ-ขยายตามตัวเลือกหลัก
  const [mode, setMode] = useState<"flat" | "grouped">("flat");
  const [groupKey, setGroupKey] = useState<"band" | "building" | "tag">("band");
  const [collapsed, setCollapsed] = useState<Record<string, boolean>>({});
  const [expanded, setExpanded] = useState<Set<string>>(new Set());
  // undefined = dialog closed · null = add · room = edit
  const [editing, setEditing] = useState<StaffRoom | null | undefined>(undefined);
  const [form, setForm] = useState<RoomForm>(EMPTY_FORM);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await kruApi.getStaffRooms({ academic_year: academicYear, term });
      setItems(res.data.items ?? []);
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? "โหลดทะเบียนห้องไม่สำเร็จ");
    } finally {
      setLoading(false);
    }
  }, [academicYear, term]);

  useEffect(() => { load(); }, [load]);

  const clearAll = async () => {
    if (!confirm("ล้างทะเบียนห้องเรียนทั้งหมดของปี/เทอมนี้? (ลบแล้วต้องอัปโหลดใหม่)")) return;
    setError(null);
    try {
      await kruApi.clearStaffRooms({ academic_year: academicYear, semester: term });
      load();
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? "เคลียร์ข้อมูลไม่สำเร็จ");
    }
  };

  const buildings = useMemo(
    () => [...new Set(items.map((r) => r.building).filter((b): b is string => Boolean(b)))].sort((a, b) => a.localeCompare(b, "th")),
    [items],
  );
  const allTags = useMemo(
    () => [...new Set(items.flatMap((r) => r.tags ?? []))].sort((a, b) => a.localeCompare(b, "th")),
    [items],
  );

  const filtered = useMemo(() => {
    const active = items.filter((r) => r.is_active !== false);
    return active.filter((r) => {
      if (bandFilter === "facilities" && (!r.room_type || r.room_type === "homeroom")) return false;
      if (bandFilter && bandFilter !== "facilities" &&
          (r.room_type === "lab" || r.room_type === "special" || gradeBandFromClassroom(r.name) !== bandFilter)) return false;
      if (buildingFilter && r.building !== buildingFilter) return false;
      if (tagSel.length && !(r.tags ?? []).some((t) => tagSel.includes(t))) return false;
      if (typeFilter && (r.room_type ?? "homeroom") !== typeFilter) return false;
      return true;
    });
  }, [items, bandFilter, buildingFilter, tagSel, typeFilter]);

  const groups = useMemo(() => {
    if (mode !== "grouped") return [];
    const map = new Map<string, StaffRoom[]>();
    for (const r of filtered) {
      const key = groupKey === "band"
        ? (r.room_type === "lab" || r.room_type === "special")
          ? "สถานที่/ปฏิบัติการ"
          : (GRADE_BAND_LABELS[gradeBandFromClassroom(r.name) as GradeBand] ?? "อื่นๆ")
        : groupKey === "building"
          ? r.building ?? "ไม่มีอาคาร"
          : (r.tags && r.tags[0]) ?? "ไม่มีโครงการ";
      map.set(key, [...(map.get(key) ?? []), r]);
    }
    return [...map.entries()].sort(([a], [b]) => a.localeCompare(b, "th"));
  }, [filtered, mode, groupKey]);

  const openAdd = () => { setForm(EMPTY_FORM); setFormError(null); setEditing(null); };
  const openEdit = (r: StaffRoom) => {
    setForm({
      name: r.name ?? "",
      room_type: r.room_type ?? "homeroom",
      teacher_name: r.teacher_name ?? "",
      teacher_code: r.teacher_code ?? "",
      building: r.building ?? "",
      floor: r.floor ?? "",
    });
    setFormError(null);
    setEditing(r);
  };

  const save = async () => {
    if (!form.name.trim()) { setFormError("กรอกชื่อห้องก่อน"); return; }
    setSaving(true);
    setFormError(null);
    try {
      await kruApi.saveStaffRoom({
        academic_year: academicYear,
        term,
        room: {
          ...(editing ? { id: editing.id } : {}),
          name: form.name.trim(),
          room_type: form.room_type,
          teacher_name: form.teacher_name.trim() || null,
          teacher_code: form.teacher_code.trim() || null,
          building: form.building.trim() || null,
          floor: form.floor.trim() || null,
        },
      });
      setEditing(undefined);
      load();
    } catch (e: any) {
      setFormError(e?.response?.data?.detail ?? e?.message ?? "บันทึกห้องไม่สำเร็จ");
    } finally {
      setSaving(false);
    }
  };

  const remove = async (id: string) => {
    try {
      await kruApi.deleteStaffRoom(id);
      load();
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? "ปิดใช้งานห้องไม่สำเร็จ");
    }
  };

  const roomRow = (r: StaffRoom) => {
    const open = expanded.has(r.id);
    const hasUsage = (r.usages?.length ?? 0) > 0;
    const toggle = () => setExpanded((s) => {
      const n = new Set(s);
      if (n.has(r.id)) n.delete(r.id); else n.add(r.id);
      return n;
    });
    return (
      <Fragment key={r.id}>
      <tr className="border-b last:border-0">
      <td className="px-3 py-1.5 font-medium">
        {hasUsage && (
          <button type="button" onClick={toggle} className="mr-1 inline-flex h-5 w-5 items-center justify-center rounded hover:bg-muted"
            title={open ? "ย่อ" : "ขยาย — ดูชั้น/วิชา/ครูที่ใช้ห้อง"}>
            {open ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronRight className="h-3.5 w-3.5" />}
          </button>
        )}
        {r.name}
        {(r.tags ?? []).map((t) => (
          <Badge key={t} variant="outline" className="ml-1.5 text-[10px]">{t}</Badge>
        ))}
        {r.is_active === false && <Badge variant="destructive" className="ml-1.5 text-[10px]">ปิดใช้งาน</Badge>}
      </td>
      <td className="px-3 py-1.5">
        <Badge variant={r.room_type === "lab" || r.room_type === "special" ? "secondary" : "outline"}>
          {ROOM_TYPE_LABELS[r.room_type ?? "homeroom"] ?? r.room_type}
        </Badge>
      </td>
      <td className="px-3 py-1.5 text-muted-foreground">
        {r.used_grades?.length ? (
          <Badge variant="secondary" className="text-[10px]">{gradeRangeLabel(r.used_grades)}</Badge>
        ) : r.grade_level != null ? gradeLevelLabel(r.grade_level) : "—"}
      </td>
      <td className="px-3 py-1.5">
        {r.teacher_name ?? "—"}
        {r.teacher_code && <span className="ml-1 font-mono text-xs text-muted-foreground">{r.teacher_code}</span>}
      </td>
      <td className="px-3 py-1.5 text-muted-foreground">
        {[r.building, r.floor].filter(Boolean).join(" / ") || "—"}
      </td>
      <td className="px-3 py-1.5 text-muted-foreground tabular-nums">{r.class_size ?? "—"}</td>
      <td className="px-1 py-1.5">
        <Button variant="ghost" size="sm" className="h-7 w-7 p-0" title="แก้ไข" onClick={() => openEdit(r)}>
          <Pencil className="h-3.5 w-3.5 text-muted-foreground" />
        </Button>
        <Button variant="ghost" size="sm" className="h-7 w-7 p-0" title="ลบ" onClick={() => remove(r.id)}>
          <Trash2 className="h-3.5 w-3.5 text-muted-foreground hover:text-destructive" />
        </Button>
      </td>
    </tr>
    {open && (
      <tr className="border-b bg-muted/30 last:border-0">
        <td colSpan={7} className="px-4 py-2">
          <div className="text-xs font-semibold text-muted-foreground">การใช้งานห้อง ({r.usages?.length ?? 0})</div>
          <table className="mt-1 w-full text-xs">
            <thead>
              <tr className="text-left text-muted-foreground">
                <th className="py-1 pr-2 font-medium">ชั้น</th>
                <th className="py-1 pr-2 font-medium">วิชา</th>
                <th className="py-1 pr-2 font-medium">ครูผู้สอน</th>
                <th className="py-1 font-medium">คาบ/สัปดาห์</th>
              </tr>
            </thead>
            <tbody>
              {(r.usages ?? []).map((u, i) => (
                <tr key={i} className="border-t border-muted/50">
                  <td className="py-1 pr-2">{u.grade_level != null ? gradeLevelLabel(u.grade_level) : "—"}</td>
                  <td className="py-1 pr-2">{u.subject_name ?? "—"}</td>
                  <td className="py-1 pr-2">
                    {u.teacher_name ?? "—"}
                    {u.teacher_code && <span className="ml-1 font-mono text-muted-foreground">{u.teacher_code}</span>}
                  </td>
                  <td className="py-1 tabular-nums">{u.periods_per_week ?? 0}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </td>
      </tr>
    )}
    </Fragment>
  );
};

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold">ทะเบียนห้องเรียน</h2>
          <p className="text-xs text-muted-foreground">
            ปี {academicYear} · เทอม {term} — ตารางเดียวกับที่ตารางสอน/นักเรียนใช้อยู่
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" size="sm" onClick={load} disabled={loading}>
            <RefreshCw className={loading ? "mr-1.5 h-4 w-4 animate-spin" : "mr-1.5 h-4 w-4"} /> รีเฟรช
          </Button>
          <Button variant="outline" size="sm" className="text-destructive hover:text-destructive" onClick={clearAll}>
            <Trash2 className="mr-1.5 h-4 w-4" /> เคลียร์ข้อมูล
          </Button>
          <Button variant="kru" size="sm" onClick={openAdd}>
            <Plus className="mr-1.5 h-4 w-4" /> เพิ่มห้อง
          </Button>
        </div>
      </div>

      {error && <div className="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">{error}</div>}

      {/* lens filter bar — prototype roomBandFilter + building + tags + type */}
      <div className="flex flex-wrap items-center gap-1.5 rounded-md border bg-muted/30 px-3 py-2 text-xs">
        <Badge
          variant={bandFilter === "" ? "default" : "outline"}
          className="cursor-pointer" onClick={() => setBandFilter("")}
        >ระดับชั้น: ทั้งหมด</Badge>
        {BANDS.map((b) => (
          <Badge
            key={b}
            variant={bandFilter === b ? "default" : "outline"}
            className="cursor-pointer" onClick={() => setBandFilter(b)}
          >{GRADE_BAND_LABELS[b]}</Badge>
        ))}
        <Badge
          variant={bandFilter === "facilities" ? "default" : "outline"}
          className="cursor-pointer" onClick={() => setBandFilter("facilities")}
        >สถานที่/ปฏิบัติการ</Badge>
        <span className="mx-1 text-muted-foreground">|</span>
        <span className="font-medium text-muted-foreground">อาคาร:</span>
        <Badge
          variant={buildingFilter === "" ? "default" : "outline"}
          className="cursor-pointer" onClick={() => setBuildingFilter("")}
        >รวมทั้งหมด</Badge>
        {buildings.map((b) => (
          <Badge key={b} variant={buildingFilter === b ? "default" : "outline"} className="cursor-pointer" onClick={() => setBuildingFilter(b)}>
            {b}
          </Badge>
        ))}
        <span className="mx-1 text-muted-foreground">|</span>
        <span className="font-medium text-muted-foreground">ประเภท:</span>
        {(["", "homeroom", "lab", "special"] as const).map((t) => (
          <Badge key={t} variant={typeFilter === t ? "default" : "outline"} className="cursor-pointer" onClick={() => setTypeFilter(t)}>
            {t === "" ? "ทั้งหมด" : ROOM_TYPE_LABELS[t]}
          </Badge>
        ))}
        <span className="mx-1 text-muted-foreground">|</span>
        <div className="relative">
          <button
            className="rounded border bg-white px-2 py-1 font-medium dark:bg-card"
            onClick={() => setTagMenuOpen((v) => !v)}
          >
            🏷️ โครงการ{tagSel.length ? ` (${tagSel.length})` : ""}
          </button>
          {tagMenuOpen && (
            <div className="absolute left-0 top-full z-10 mt-1 max-h-56 w-56 overflow-y-auto rounded-md border bg-white p-2 shadow-md dark:bg-card">
              {allTags.map((t) => (
                <label key={t} className="flex items-center gap-1.5 py-1 text-xs">
                  <input type="checkbox" checked={tagSel.includes(t)}
                    onChange={() => setTagSel((s) => s.includes(t) ? s.filter((x) => x !== t) : [...s, t])} />
                  {t}
                </label>
              ))}
              {allTags.length === 0 && <div className="py-2 text-center text-muted-foreground">ไม่มีแท็ก</div>}
            </div>
          )}
        </div>
      </div>

      {/* display mode — flat รวมทั้งหมด | grouped ย่อ-ขยาย */}
      <div className="flex items-center gap-1 rounded-md border p-0.5 text-xs">
        <Button size="sm" variant={mode === "flat" ? "kru" : "ghost"} className="h-7 px-2 text-xs" onClick={() => setMode("flat")}>
          รวมทั้งหมด
        </Button>
        <Button size="sm" variant={mode === "grouped" ? "kru" : "ghost"} className="h-7 px-2 text-xs" onClick={() => setMode("grouped")}>
          จัดกลุ่ม
        </Button>
        {mode === "grouped" && (
          <div className="ml-auto flex items-center gap-1">
            <span className="text-muted-foreground">จัดกลุ่มตาม:</span>
            {([["band", "ระดับชั้น"], ["building", "อาคาร"], ["tag", "โครงการ"]] as const).map(([k, l]) => (
              <Badge key={k} variant={groupKey === k ? "default" : "outline"} className="cursor-pointer" onClick={() => setGroupKey(k)}>
                {l}
              </Badge>
            ))}
          </div>
        )}
        <Badge variant="secondary" className="ml-2">แสดง {filtered.length}/{items.length} ห้อง</Badge>
      </div>

      {loading ? (
        <div className="flex items-center justify-center py-16 text-sm text-muted-foreground">
          <Loader2 className="mr-2 h-4 w-4 animate-spin" /> กำลังโหลด...
        </div>
      ) : filtered.length === 0 ? (
        <div className="rounded-md border px-4 py-10 text-center text-sm text-muted-foreground">
          ไม่มีห้องตรงกับตัวกรอง — ล้างตัวกรองหรือกด "เพิ่มห้อง" ด้านบน
        </div>
      ) : mode === "grouped" ? (
        <div className="space-y-2">
          {groups.map(([key, list]) => {
            const open = !collapsed[key];
            return (
              <div key={key} className="overflow-hidden rounded-md border">
                <button
                  className="flex w-full items-center gap-2 bg-muted/40 px-3 py-2 text-left text-sm font-medium"
                  onClick={() => setCollapsed((c) => ({ ...c, [key]: !open }))}
                >
                  {open ? <ChevronDown className="h-4 w-4" /> : <ChevronRight className="h-4 w-4" />}
                  {key}
                  <Badge variant="secondary" className="ml-1 text-[10px]">{list.length} ห้อง</Badge>
                </button>
                {open && (
                  <div className="overflow-x-auto">
                    <table className="w-full min-w-[760px] border-collapse text-sm">
                      <thead>
                        <tr className="border-b bg-muted/50 text-left text-xs text-muted-foreground">
                          <th className="px-3 py-2 font-medium">ห้อง</th>
                          <th className="px-3 py-2 font-medium">ประเภท</th>
                          <th className="px-3 py-2 font-medium">ระดับชั้น</th>
                          <th className="px-3 py-2 font-medium">ครูประจำ</th>
                          <th className="px-3 py-2 font-medium">อาคาร/ชั้น</th>
                          <th className="px-3 py-2 font-medium">นร.</th>
                          <th className="w-20 px-1 py-2" />
                        </tr>
                      </thead>
                      <tbody>{list.map(roomRow)}</tbody>
                    </table>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      ) : (
        <div className="overflow-x-auto rounded-md border">
          <table className="w-full min-w-[760px] border-collapse text-sm">
            <thead>
              <tr className="border-b bg-muted/50 text-left text-xs text-muted-foreground">
                <th className="px-3 py-2 font-medium">ห้อง</th>
                <th className="px-3 py-2 font-medium">ประเภท</th>
                <th className="px-3 py-2 font-medium">ระดับชั้น</th>
                <th className="px-3 py-2 font-medium">ครูประจำ</th>
                <th className="px-3 py-2 font-medium">อาคาร/ชั้น</th>
                <th className="px-3 py-2 font-medium">นร.</th>
                <th className="w-20 px-1 py-2" />
              </tr>
            </thead>
            <tbody>{filtered.map(roomRow)}</tbody>
          </table>
        </div>
      )}

      {editing !== undefined && (
        <Modal open onOpenChange={(v) => { if (!v) setEditing(undefined); }}>
          <ModalContent className="max-w-md">
            <ModalHeader>
              <ModalTitle>{editing ? "แก้ไขห้อง" : "เพิ่มห้องใหม่"}</ModalTitle>
              <ModalDescription>ห้องเขียนลงตารางเดียวกับที่ตารางสอน/นักเรียนใช้อยู่</ModalDescription>
            </ModalHeader>
            <div className="space-y-3">
              <div>
                <label className="mb-1 block text-xs font-medium">ชื่อห้อง <span className="text-destructive">*</span></label>
                <Input placeholder="เช่น ป.4/1" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="mb-1 block text-xs font-medium">ประเภท</label>
                  <select className="w-full rounded-md border bg-transparent px-2 py-2 text-sm"
                    value={form.room_type} onChange={(e) => setForm({ ...form, room_type: e.target.value })}>
                    {Object.entries(ROOM_TYPE_LABELS).map(([v, l]) => <option key={v} value={v}>{l}</option>)}
                  </select>
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium">ครูประจำ</label>
                  <TeacherNameCombobox
                    teachers={teachers}
                    value={form.teacher_name}
                    placeholder="เช่น สมชาย ใจดี"
                    allowNew={false}
                    onChange={(v) => {
                      const m = teachers.find((t) => norm(t.full_name) === norm(v));
                      setForm({ ...form, teacher_name: v, teacher_code: m?.teacher_code ?? "" });
                    }}
                    onSelect={(t) => setForm({ ...form, teacher_name: t.full_name, teacher_code: t.teacher_code ?? "" })}
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium">อาคาร</label>
                  <Input value={form.building} onChange={(e) => setForm({ ...form, building: e.target.value })} />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium">ชั้น</label>
                  <Input value={form.floor} onChange={(e) => setForm({ ...form, floor: e.target.value })} />
                </div>
              </div>
              {formError && (
                <div className="rounded-md border border-destructive/40 bg-destructive/10 px-3 py-2 text-xs text-destructive">{formError}</div>
              )}
              <div className="flex justify-end gap-2 pt-1">
                <Button variant="ghost" onClick={() => setEditing(undefined)} disabled={saving}>ยกเลิก</Button>
                <Button variant="kru" onClick={save} disabled={saving}>
                  {saving ? "กำลังบันทึก..." : editing ? "บันทึกการแก้ไข" : "เพิ่มห้อง"}
                </Button>
              </div>
            </div>
          </ModalContent>
        </Modal>
      )}
    </div>
  );
}