"use client";

// คลังวิชาเรียน — internal view ของ staff studio (port prototype renderSubjects).
// Area pills + tag dropdown (🏷️ โครงการพิเศษ) + group-by กลุ่มสาระ|โครงการ +
// search + compact rows + SubjectModal (reuse) + soft-delete.
import { useEffect, useMemo, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import SubjectModal from "@/components/subjects/SubjectModal";
import { kruApi } from "@/lib/kru-api";
import { cn } from "@/lib/utils";
import { SchoolSubject } from "@/types/subject";
import { TeacherRosterItem } from "@/types/staff-assignment";
import { BookOpen, ChevronDown, ChevronRight, Pencil, Plus, Tag, Trash2 } from "lucide-react";

const GRADE_LABEL: Record<number, string> = {};
for (let i = 1; i <= 6; i++) { GRADE_LABEL[i] = `ป.${i}`; GRADE_LABEL[i + 6] = `ม.${i}`; }
for (let i = 13; i <= 15; i++) GRADE_LABEL[i] = `อ.${i - 12}`;

const gradeText = (s: SchoolSubject) =>
  s.grade_levels.length ? s.grade_levels.map((g) => GRADE_LABEL[g] ?? g).join(", ") : "ทุกชั้น";

export default function SubjectsView({ teachers }: { teachers: TeacherRosterItem[] }) {
  const [subjects, setSubjects] = useState<SchoolSubject[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [q, setQ] = useState("");
  const [areaSel, setAreaSel] = useState("");
  const [tagSel, setTagSel] = useState<string[]>([]);
  const [tagMenuOpen, setTagMenuOpen] = useState(false);
  const [groupBy, setGroupBy] = useState<"area" | "tag">("area");
  const [collapsed, setCollapsed] = useState<Record<string, boolean>>({});
  const [editSubject, setEditSubject] = useState<SchoolSubject | null | undefined>(undefined);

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

  const areas = useMemo(() =>
    [...new Set(subjects.map((s) => s.subject_area ?? "อื่นๆ"))].sort((a, b) => a.localeCompare(b, "th")),
    [subjects]);
  const tagCount = useMemo(() => {
    const m: Record<string, number> = {};
    subjects.forEach((s) => (s.tags ?? []).forEach((t) => { m[t] = (m[t] ?? 0) + 1; }));
    return m;
  }, [subjects]);
  const allTags = Object.keys(tagCount).sort((a, b) => a.localeCompare(b, "th"));

  const filtered = useMemo(() => subjects.filter((s) => {
    const t = q.trim().toLowerCase();
    if (t && !`${s.name} ${s.subject_code ?? ""} ${s.subject_area ?? ""}`.toLowerCase().includes(t)) return false;
    if (areaSel && (s.subject_area ?? "อื่นๆ") !== areaSel) return false;
    if (tagSel.length && !(s.tags ?? []).some((t2) => tagSel.includes(t2))) return false;
    return true;
  }), [subjects, q, areaSel, tagSel]);

  const groups = useMemo(() => {
    const m = new Map<string, SchoolSubject[]>();
    for (const s of filtered) {
      const keys = groupBy === "area"
        ? [s.subject_area ?? "อื่นๆ"]
        : (s.tags?.length ? s.tags : ["ไม่มีโครงการ"]);
      for (const k of keys) { const arr = m.get(k) ?? []; arr.push(s); m.set(k, arr); }
    }
    return [...m.entries()].sort((a, b) => a[0].localeCompare(b[0], "th"));
  }, [filtered, groupBy]);

  const del = async (s: SchoolSubject) => {
    if (!confirm(`ลบวิชา "${s.name}"?`)) return;
    await kruApi.deleteSubject(s.id);
    load();
  };

  const row = (s: SchoolSubject) => (
    <div key={s.id} className="flex flex-wrap items-center gap-x-4 gap-y-1 border-b px-3 py-2 text-xs last:border-0 hover:bg-accent/40">
      <span className="w-24 font-mono text-muted-foreground">{s.subject_code ?? "—"}</span>
      <span className="min-w-40 flex-1 font-medium">
        {s.name}
        {s.auto_created && <Badge variant="outline" className="ml-2 border-amber-300 text-amber-700" title="วิชาที่ระบบสร้างให้อัตโนมัติตอนอัปโหลดภาระงาน ยังไม่ได้กรอกรายละเอียด — กด ✎ เพื่อยืนยัน">สร้างอัตโนมัติ</Badge>}
      </span>
      <span className="w-28 text-muted-foreground">{gradeText(s)}</span>
      <span className="w-32 truncate text-muted-foreground">{s.subject_area ?? "—"}</span>
      <span className="w-40 truncate text-muted-foreground">
        {s.teachers.map((t) => `${t.first_name} ${t.last_name ?? ""}`.trim()).join(", ") || "—"}
      </span>
      {(s.tags ?? []).length > 0 && (
        <span className="flex flex-wrap gap-1">{s.tags.map((t) => <Badge key={t} variant="secondary" className="text-[10px]">{t}</Badge>)}</span>
      )}
      <span className="ml-auto flex gap-1">
        <button className="rounded p-1 text-muted-foreground hover:bg-accent" title="แก้ไข" onClick={() => setEditSubject(s)}><Pencil className="h-3.5 w-3.5" /></button>
        <button className="rounded p-1 text-muted-foreground hover:bg-accent hover:text-destructive" title="ลบ" onClick={() => del(s)}><Trash2 className="h-3.5 w-3.5" /></button>
      </span>
    </div>
  );

  return (
    <div className="space-y-3">
      <div className="flex items-center gap-2">
        <BookOpen className="h-5 w-5 text-primary" />
        <h2 className="text-lg font-semibold">คลังวิชาเรียน</h2>
        <div className="ml-auto flex items-center gap-2">
          <Input className="h-8 w-56 text-xs" placeholder="ค้นหาวิชา/รหัส/กลุ่มสาระ"
            value={q} onChange={(e) => setQ(e.target.value)} />
          <Button variant="outline" size="sm" className="text-destructive hover:text-destructive"
            onClick={async () => {
              if (!confirm(`ลบวิชาทั้งหมดในคลัง ${subjects.length} รายการ (soft-delete — กู้คืนไม่ได้จากหน้าจอ)?`)) return;
              const res = await kruApi.clearSubjects();
              alert(`เคลียร์วิชาแล้ว ${res.data?.removed ?? 0} รายการ`);
              load();
            }}>
            <Trash2 className="mr-1 h-4 w-4" /> เคลียร์ข้อมูล
          </Button>
          <Button variant="kru" size="sm" onClick={() => setEditSubject(null)}>
            <Plus className="mr-1 h-4 w-4" /> เพิ่มวิชาใหม่
          </Button>
        </div>
      </div>

      {/* filter bar — area pills + tag dropdown + group-by + search */}
      <div className="flex flex-wrap items-center gap-2 rounded-lg border bg-card p-2.5">
        <div className="flex items-center gap-0.5 rounded-md bg-slate-100 p-0.5 text-xs dark:bg-muted">
          {([["area", "กลุ่มสาระ"], ["tag", "โครงการ"]] as const).map(([v, l]) => (
            <button key={v} className={cn("rounded px-2 py-1", groupBy === v && "bg-white shadow dark:bg-card")}
              onClick={() => setGroupBy(v)}>{l}</button>
          ))}
        </div>
        <button className={cn("rounded-full border px-2.5 py-1 text-xs", !areaSel && "bg-primary text-primary-foreground")}
          onClick={() => setAreaSel("")}>ทั้งหมด <span className="opacity-70">{subjects.length}</span></button>
        {areas.map((a) => (
          <button key={a} onClick={() => setAreaSel(a === areaSel ? "" : a)}
            className={cn("rounded-full border px-2.5 py-1 text-xs", areaSel === a && "bg-primary text-primary-foreground")}>
            {a} <span className="opacity-70">{subjects.filter((s) => (s.subject_area ?? "อื่นๆ") === a).length}</span>
          </button>
        ))}
        {allTags.length > 0 && (
          <div className="relative">
            <button className={cn("flex items-center gap-1 rounded-full border px-2.5 py-1 text-xs", tagSel.length && "bg-primary text-primary-foreground")}
              onClick={() => setTagMenuOpen(!tagMenuOpen)}>
              <Tag className="h-3 w-3" /> {tagSel.length ? `โครงการ: ${tagSel.join(", ")}` : "โครงการพิเศษ"} ▾
            </button>
            {tagSel.length > 0 && (
              <button className="ml-0.5 text-xs text-muted-foreground hover:text-foreground" onClick={() => setTagSel([])}>✕</button>
            )}
            {tagMenuOpen && (
              <div className="absolute z-20 mt-1 max-h-56 w-56 overflow-y-auto rounded-md border bg-popover p-1 text-xs shadow-md">
                {allTags.map((t) => (
                  <label key={t} className="flex cursor-pointer items-center gap-2 rounded px-2 py-1.5 hover:bg-accent">
                    <input type="checkbox" checked={tagSel.includes(t)}
                      onChange={() => setTagSel(tagSel.includes(t) ? tagSel.filter((x) => x !== t) : [...tagSel, t])} />
                    <span className="truncate">{t}</span>
                    <span className="ml-auto text-[10px] text-muted-foreground">{tagCount[t]}</span>
                  </label>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      {error && <div className="rounded border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-800">{error}</div>}
      {loading && <p className="text-sm text-muted-foreground">กำลังโหลด…</p>}
      {!loading && !subjects.length && <p className="text-sm text-muted-foreground">ยังไม่มีวิชาในคลัง — กด "เพิ่มวิชาใหม่" หรือนำเข้าผ่านตารางภาระงาน</p>}

      {groups.map(([g, list]) => (
        <div key={g} className="rounded-lg border bg-card">
          <button className="flex w-full items-center gap-2 px-3 py-2 text-sm font-semibold"
            onClick={() => setCollapsed({ ...collapsed, [g]: !collapsed[g] })}>
            {collapsed[g] ? <ChevronRight className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
            {g} <Badge variant="secondary" className="text-[10px]">{list.length}</Badge>
          </button>
          {!collapsed[g] && list.map(row)}
        </div>
      ))}

      {editSubject !== undefined && (
        <SubjectModal
          open
          onClose={() => setEditSubject(undefined)}
          onSaved={load}
          subject={editSubject}
          teachers={teachers}
        />
      )}
    </div>
  );
}
