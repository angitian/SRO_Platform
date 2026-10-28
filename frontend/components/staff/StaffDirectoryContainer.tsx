"use client";

// Staff Directory container — tab controller for the module (ADR-0020):
//   [ทะเบียนครู] master roster · [ตารางภาระงาน] grid paste/upload/save ·
//   [ประวัติเทอม] term snapshots + clone entry points.
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { AlertTriangle, BookOpen, ClipboardList, Copy, GitMerge, History, Loader2, Pencil, Plus, Search, ShieldCheck, Table2, Trash2, UserRound } from "lucide-react";
import { kruApi } from "@/lib/kru-api";
import { useAdminSchool } from "@/lib/context/admin-school-context";
import { AdminSchoolGate, AdminSchoolSelector } from "@/components/admin/AdminSchoolSelector";
import { TeacherRosterItem, TermAssignment, TermSnapshot } from "@/types/staff-assignment";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { cn } from "@/lib/utils";
import StaffGridPasteView from "@/components/staff/StaffGridPasteView";
import TeacherProfileModal from "@/components/staff/TeacherProfileModal";
import TeacherAssignmentDrawer from "@/components/staff/TeacherAssignmentDrawer";
import TeacherDutyDialog from "@/components/staff/TeacherDutyDialog";
import DutyView from "@/components/staff/DutyView";
import StaffHomeView from "@/components/staff/StaffHomeView";
import SubjectsView from "@/components/staff/SubjectsView";
import PendingSubjectsView from "@/components/staff/PendingSubjectsView";
import RoomsView from "@/components/staff/RoomsView";
import ActivitiesView from "@/components/staff/ActivitiesView";
import TermCloneModal from "@/components/staff/TermCloneModal";
import { TeacherMergeModal } from "@/components/staff/TeacherMergeModal";

type Tab = "roster" | "grid" | "history";

export default function StaffDirectoryContainer({
  view,
  onViewChange,
}: {
  /** เมนูจาก sidebar (prototype #side-nav) — ถ้าส่งมา แท็บภายในโดน sidebar คุมแทน */
  view?: "home" | "subjects" | "roster" | "grid" | "duty" | "history" | "rooms" | "activities" | "pending_subjects";
  onViewChange?: (v: "home" | "subjects" | "roster" | "grid" | "duty" | "history" | "rooms" | "activities" | "pending_subjects") => void;
}) {
  // Super admin must pick the school they are operating on (?school_id=);
  // changing it reloads every school-scoped query below.
  const { adminSchoolId, needsSchoolSelection } = useAdminSchool();
  const [year, setYear] = useState("2569");
  const [term, setTerm] = useState("1");
  const [tab, setTab] = useState<Tab>("roster");
  // sidebar drives navigation → view prop คุม tab; ไม่ส่ง = fallback แท็บภายใน
  // ใน sidebar mode (มี view) — inner tab มีแค่ roster/grid/history; view อื่น (home/duty/rooms/...)
  // ต้องไม่ตกกลับไปที่ `tab` มิเช่นนั้นตารางครูจะ render ติดทุก view
  const tab3: Tab | null =
    view === "roster" || view === "grid" || view === "history"
      ? view
      : view
        ? null
        : tab;
  const goTab = (t: Tab) => { setTab(t); onViewChange?.(t); };

  const [roster, setRoster] = useState<TeacherRosterItem[]>([]);
  const [rosterLoading, setRosterLoading] = useState(false);
  const [search, setSearch] = useState("");
  const [dupOnly, setDupOnly] = useState(false);
  const [terms, setTerms] = useState<TermSnapshot[]>([]);
  const [error, setError] = useState<string | null>(null);

  const [teacherModalOpen, setTeacherModalOpen] = useState(false);
  const [editingTeacher, setEditingTeacher] = useState<TeacherRosterItem | null>(null);
  const [drawerTeacher, setDrawerTeacher] = useState<TeacherRosterItem | null>(null);
  const [dutyTeacher, setDutyTeacher] = useState<TeacherRosterItem | null>(null); // ตารางครูเวร (contract v6)
  const [workloadItems, setWorkloadItems] = useState<TermAssignment[]>([]);
  const [cloneModalOpen, setCloneModalOpen] = useState(false);
  const [mergeModalOpen, setMergeModalOpen] = useState(false);
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [pendingDeactivateId, setPendingDeactivateId] = useState<string | null>(null);
  const [pendingDeleteId, setPendingDeleteId] = useState<string | null>(null);
  const [revision, setRevision] = useState<number | null>(null);          // ADR-0020 v4
  const [revisionLabel, setRevisionLabel] = useState<string | null>(null);
  const [openTerm, setOpenTerm] = useState<string | null>(null);          // กลุ่ม (year-term) ที่ขยายในประวัติเทอม

  const deleteTeacher = async (id: string) => {
    setPendingDeleteId(null);
    try {
      await kruApi.deleteStaffTeacher(id);
      loadRoster(search || undefined);
      loadTerms();
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? "ลบถาวรไม่สำเร็จ");
    }
  };

  const deactivateTeacher = async (id: string) => {
    setPendingDeactivateId(null);
    try {
      await kruApi.deactivateStaffTeacher(id);
      loadRoster(search || undefined);
      loadTerms();
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? "ปิดใช้งานครูไม่สำเร็จ");
    }
  };

  const loadRoster = useCallback(async (q?: string) => {
    setRosterLoading(true);
    setError(null);
    try {
      const res = await kruApi.getStaffTeachers({
        ...(q ? { q } : {}),
        academic_year: year,
        term,
      });
      setRoster(res.data?.items ?? []);
    } catch (e: any) {
      setRoster([]);
      setError(e?.response?.data?.detail ?? "โหลดทะเบียนครูไม่สำเร็จ");
    } finally {
      setRosterLoading(false);
    }
  }, [year, term]);

  const loadTerms = useCallback(async () => {
    try {
      const res = await kruApi.getStaffTerms();
      setTerms(res.data?.items ?? []);
    } catch (e: any) {
      setTerms([]);
      setError(e?.response?.data?.detail ?? "โหลดประวัติเทอมไม่สำเร็จ");
    }
  }, []);

  const loadWorkload = useCallback(async () => {
    try {
      const res = await kruApi.getStaffAssignments({ academic_year: year, term });
      setWorkloadItems(res.data?.items ?? []);
    } catch {
      setWorkloadItems([]);
    }
  }, [year, term]);

  useEffect(() => {
    if (needsSchoolSelection) return;
    loadRoster();
    loadTerms();
    loadWorkload();
  }, [loadRoster, loadTerms, loadWorkload, adminSchoolId, needsSchoolSelection]);

  // debounce roster search
  const searchTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const onSearch = (value: string) => {
    setSearch(value);
    if (searchTimer.current) clearTimeout(searchTimer.current);
    searchTimer.current = setTimeout(() => loadRoster(value || undefined), 300);
  };

  const refreshAll = () => {
    loadRoster(search || undefined);
    loadTerms();
    loadWorkload();
  };

  // ตัวกรองซ้ำ — จับกลุ่มครูที่ชื่อเหมือนกัน (ตัดคำนำหน้า/เว้นวรรค) หรือรหัสเหมือนกัน
  const NAME_TITLES = [
    "ว่าที่ ร.ต.อ.", "ว่าที่ ร.ต.ท.", "ว่าที่ ร.ต.ต.", "ว่าที่ ร.ต.",
    "ร.ต.อ.", "ร.ต.ท.", "ร.ต.ต.", "ร.ต.", "ร.ท.", "ร.อ.",
    "พ.ต.อ.", "พ.ต.ท.", "พ.ต.ต.", "พ.ท.", "พ.อ.",
    "อาจารย์", "ดร.", "ผศ.", "รศ.", "ศ.",
    "นางสาว", "นาย", "นาง", "เด็กชาย", "เด็กหญิง",
    "ด.ช.", "ด.ญ.", "ด.ต.", "ส.ต.", "ด.อ.", "ครู", "อ.",
    "mr.", "mrs.", "ms.", "miss", "prof.", "dr.", "mr", "mrs",
  ];
  const normName = (s: string | null | undefined) => {
    let v = (s ?? "").trim().replace(/\s+/g, " ").toLowerCase();
    for (const t of NAME_TITLES) {
      if (v.startsWith(t.toLowerCase())) {
        const rest = v.slice(t.length).replace(/^[ .​]+/, "");
        if (rest) { v = rest; break; }
      }
    }
    return v.replace(/\s+/g, "");
  };
  const dupIds = useMemo(() => {
    const byName = new Map<string, number>();
    const byCode = new Map<string, number>();
    for (const t of roster) {
      const nk = normName(t.full_name || `${t.first_name ?? ""} ${t.last_name ?? ""}`);
      if (nk) byName.set(nk, (byName.get(nk) ?? 0) + 1);
      const ck = (t.teacher_code ?? "").trim().toLowerCase();
      if (ck) byCode.set(ck, (byCode.get(ck) ?? 0) + 1);
    }
    const ids = new Set<string>();
    for (const t of roster) {
      const nk = normName(t.full_name || `${t.first_name ?? ""} ${t.last_name ?? ""}`);
      const ck = (t.teacher_code ?? "").trim().toLowerCase();
      if ((nk && (byName.get(nk) ?? 0) > 1) || (ck && (byCode.get(ck) ?? 0) > 1)) ids.add(t.id);
    }
    return ids;
  }, [roster]);
  const visibleRoster = dupOnly ? roster.filter((t) => dupIds.has(t.id)) : roster;

  /** classroom names known in this term → TagInput quick-add suggestions */
  const classroomSuggestions = useMemo(() => {
    const names = new Set<string>();
    for (const it of workloadItems) {
      for (const h of it.homeroom_assignments) h.classroom_name && names.add(h.classroom_name);
      for (const s of it.subject_assignments) s.classroom_name && names.add(s.classroom_name);
    }
    for (const t of roster) for (const h of t.homeroom_classrooms ?? []) names.add(h);
    return [...names].sort((a, b) => a.localeCompare(b, "th"));
  }, [workloadItems, roster]);

  /** teacher_code → "ชื่อ นามสกุล" — ใช้แสดงชื่อครูแทนรหัสใน summary/ตารางย่อ */
  const nameByCode = useMemo(() => {
    const m: Record<string, string> = {};
    for (const t of roster) {
      if (t.teacher_code) m[t.teacher_code] = `${t.first_name} ${t.last_name}`.trim();
    }
    return m;
  }, [roster]);

  const openAddTeacher = () => {
    setEditingTeacher(null);
    setTeacherModalOpen(true);
  };

  const openEditTeacher = (t: TeacherRosterItem) => {
    setEditingTeacher(t);
    setTeacherModalOpen(true);
  };

  // กลุ่มเวอร์ชันตาม (year, term) — เรียง revision desc (ล่าสุดก่อน)
  const groupedTerms = useMemo(() => {
    const map = new Map<string, TermSnapshot[]>();
    for (const t of terms) {
      const key = `${t.academic_year}-${t.term}`;
      map.set(key, [...(map.get(key) ?? []), t]);
    }
    return [...map.entries()].sort((a, b) => b[0].localeCompare(a[0]));
  }, [terms]);

  const TABS: Array<{ key: Tab; label: string; icon: typeof Table2 }> = [
    { key: "roster", label: "ทะเบียนครู", icon: UserRound },
    { key: "grid", label: "ตารางภาระงาน", icon: Table2 },
    { key: "history", label: "ประวัติเทอม", icon: History },
  ];

  return (
    <div className="space-y-4">
      {/* header — เฉพาะหน้า staff tabs; sidebar views (home/duty/rooms/...) มี header ของตัวเอง */}
      {(!view || tab3) && (
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold">
            {tab3 === "grid" ? "ตารางภาระงานสอน" : tab3 === "history" ? "ประวัติภาระงานรายเทอม" : "ทะเบียนบุคลากร & บทบาท"}
          </h1>
          <p className="text-sm text-muted-foreground">
            {tab3 === "grid"
              ? "ภาระงานสอนรายครู · วิชา × ห้อง × คาบต่อสัปดาห์"
              : tab3 === "history"
                ? "เวอร์ชันภาระงานที่บันทึกในแต่ละเทอม"
                : "ข้อมูลครูทั้งโรงเรียน · ห้องประจำชั้น/รายวิชา · ประวัติภาระงานรายเทอม"}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <AdminSchoolSelector />
          <Input
            list="staff-years-header"
            className="w-28 px-2 py-1.5 text-sm"
            value={year}
            onChange={(e) => { setYear(e.target.value.replace(/\D/g, "").slice(0, 4)); setRevision(null); setRevisionLabel(null); }}
          />
          <datalist id="staff-years-header">
            {["2570", "2569", "2568", "2567"].map((y) => <option key={y} value={y} />)}
          </datalist>
          <select
            className="rounded-md border bg-transparent px-2 py-1.5 text-sm"
            value={term}
            onChange={(e) => { setTerm(e.target.value); setRevision(null); setRevisionLabel(null); }}
          >
            <option value="1">เทอม 1</option>
            <option value="2">เทอม 2</option>
          </select>
          <Link
            href="/plugins/kru/subjects"
            className="inline-flex h-9 items-center gap-1.5 rounded-md border border-input bg-transparent px-3 text-sm font-medium hover:bg-accent hover:text-accent-foreground"
          >
            <BookOpen className="h-4 w-4" /> จัดการวิชาเรียน
          </Link>
          <Button variant="outline" size="sm" onClick={() => setCloneModalOpen(true)}>
            <Copy className="mr-1.5 h-4 w-4" /> โคลนเทอม
          </Button>
          <Button
            variant="outline"
            size="sm"
            className="text-destructive hover:text-destructive"
            title="ปิดใช้งานครูทุกคน (soft-delete) — ภาระงาน/เวร/ตารางที่อ้างถึงจะไม่เจอครู"
            onClick={async () => {
              if (!confirm("ลบครูทุกคนในทะเบียน (soft-delete)?\n\n⚠️ ภาระงานสอน/เวร/ตารางที่อ้างถึงครูจะไม่แสดงครูอีก — ควรอัปโหลดทะเบียนใหม่หลังเคลียร์")) return;
              const res = await kruApi.clearStaffTeachers();
              alert(`เคลียร์ครูแล้ว ${res.data?.removed ?? 0} คน`);
              refreshAll();
            }}
          >
            <Trash2 className="mr-1.5 h-4 w-4" /> เคลียร์ข้อมูล
          </Button>
          <Button variant="kru" size="sm" onClick={openAddTeacher}>
            <Plus className="mr-1.5 h-4 w-4" /> เพิ่มครู
          </Button>
        </div>
      </div>
      )}

      {/* slim context bar — sidebar views ทั้งหมดที่ผูกปี/เทอม (รวมหน้าแรก ให้เห็น/เปลี่ยน scope ก่อนนำเข้า) */}
      {view && !tab3 && (
        <div className="flex items-center gap-2">
          <AdminSchoolSelector />
          <Input
            list="staff-years-bar"
            className="w-28 px-2 py-1.5 text-sm"
            value={year}
            onChange={(e) => { setYear(e.target.value.replace(/\D/g, "").slice(0, 4)); setRevision(null); setRevisionLabel(null); }}
          />
          <datalist id="staff-years-bar">
            {["2570", "2569", "2568", "2567"].map((y) => <option key={y} value={y} />)}
          </datalist>
          <select
            className="rounded-md border bg-transparent px-2 py-1.5 text-sm"
            value={term}
            onChange={(e) => { setTerm(e.target.value); setRevision(null); setRevisionLabel(null); }}
          >
            <option value="1">เทอม 1</option>
            <option value="2">เทอม 2</option>
          </select>
        </div>
      )}

      {/* error banner — e.g. 403 school-context / RBAC จาก backend */}
      {error && (
        <div className="flex items-center gap-2 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">
          <AlertTriangle className="h-4 w-4 flex-shrink-0" />
          <span>{error}</span>
          <Button variant="ghost" size="sm" className="ml-auto h-7" onClick={() => { setError(null); refreshAll(); }}>
            ลองใหม่
          </Button>
        </div>
      )}

      {/* admin must pick a school before the school-bound content loads */}
      <AdminSchoolGate>
      {/* tabs — ซ่อนเมื่อ sidebar (StaffStudioShell) คุมการนำทางแล้ว */}
      {!view && (
      <div className="flex gap-1 border-b">
        {TABS.map(({ key, label, icon: Icon }) => (
          <button
            key={key}
            onClick={() => setTab(key)}
            className={cn(
              "flex items-center gap-1.5 rounded-t-md border-b-2 px-3 py-2 text-sm font-medium transition-colors",
              tab === key
                ? "border-primary text-primary"
                : "border-transparent text-muted-foreground hover:text-foreground"
            )}
          >
            <Icon className="h-4 w-4" /> {label}
          </button>
        ))}
      </div>
      )}

      {/* roster tab */}
      {tab3 === "roster" && (
        <div className="space-y-3">
          <div className="flex flex-wrap items-center gap-2">
            <div className="relative w-full max-w-sm">
              <Search className="absolute left-2.5 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
              <Input
                className="pl-8"
                placeholder="ค้นหาชื่อครู / รหัส / นามสกุล"
                value={search}
                onChange={(e) => onSearch(e.target.value)}
              />
            </div>
            <Badge variant="secondary">{visibleRoster.length} คน</Badge>
            <Button
              variant={dupOnly ? "default" : "outline"}
              size="sm"
              onClick={() => setDupOnly((v) => !v)}
              title="แสดงเฉพาะครูที่ชื่อหรือรหัสซ้ำกัน"
            >
              กรองรายการซ้ำ{dupOnly ? ` (${dupIds.size})` : ""}
            </Button>
            <div className="ml-auto flex items-center gap-2">
              {selectedIds.length >= 2 && (
                <Button variant="destructive" size="sm" onClick={() => setMergeModalOpen(true)}>
                  <GitMerge className="mr-1.5 h-4 w-4" /> รวมครูที่ซ้ำ ({selectedIds.length})
                </Button>
              )}
              {selectedIds.length > 0 && (
                <Button variant="ghost" size="sm" onClick={() => setSelectedIds([])}>
                  ล้างที่เลือก
                </Button>
              )}
            </div>
          </div>
          <div className="overflow-x-auto rounded-md border">
            <table className="w-full min-w-[1100px] text-sm">
              <thead>
                <tr className="border-b bg-muted/50 text-left text-xs text-muted-foreground">
                  <th className="w-8 px-2 py-2">
                    <input
                      type="checkbox"
                      className="accent-indigo-600"
                      checked={selectedIds.length > 0 && selectedIds.length === visibleRoster.length}
                      onChange={(e) => setSelectedIds(e.target.checked ? visibleRoster.map((t) => t.id) : [])}
                    />
                  </th>
                  <th className="px-3 py-2 font-medium">รหัสครู</th>
                  <th className="px-3 py-2 font-medium">ชื่อ-นามสกุล</th>
                  <th className="px-3 py-2 font-medium">กลุ่มสาระ</th>
                  <th className="px-3 py-2 font-medium">ตำแหน่ง</th>
                  <th className="px-3 py-2 font-medium">บทบาทพิเศษ</th>
                  <th className="px-3 py-2 font-medium">ห้องประจำชั้น</th>
                  <th className="px-3 py-2 font-medium">แผนการเรียน</th>
                  <th className="px-3 py-2 font-medium">สถานะ</th>
                  <th className="w-44 px-2 py-2" />
                </tr>
              </thead>
              <tbody>
                {rosterLoading && (
                  <tr>
                    <td colSpan={9} className="px-3 py-8 text-center text-muted-foreground">
                      <Loader2 className="mr-2 inline h-4 w-4 animate-spin" /> กำลังโหลด...
                    </td>
                  </tr>
                )}
                {!rosterLoading && visibleRoster.length === 0 && (
                  <tr>
                    <td colSpan={9} className="px-3 py-8 text-center text-muted-foreground">
                      {dupOnly
                        ? "ไม่พบรายการซ้ำ — ชื่อ/รหัสครูทั้งหมดเป็นคนเดียวต่อรายการ"
                        : "ยังไม่มีครูในทะเบียน — ไปที่ [ตารางภาระงาน] เพื่อวางข้อมูล หรือกด [เพิ่มครู]"}
                    </td>
                  </tr>
                )}
                {!rosterLoading &&
                  visibleRoster.map((t) => (
                    <tr key={t.id} className="border-b last:border-0">
                      <td className="px-2 py-2 text-center">
                        <input
                          type="checkbox"
                          className="accent-indigo-600"
                          checked={selectedIds.includes(t.id)}
                          onChange={(e) =>
                            setSelectedIds((prev) =>
                              e.target.checked ? [...prev, t.id] : prev.filter((id) => id !== t.id)
                            )
                          }
                        />
                      </td>
                      <td className="px-3 py-2 font-mono text-xs">{t.teacher_code ?? "—"}</td>
                      <td className="px-3 py-2">
                        <div>{[t.title, t.full_name].filter(Boolean).join(" ")}</div>
                        {t.email && (
                          <div className="text-xs text-muted-foreground">{t.email}</div>
                        )}
                      </td>
                      <td className="px-3 py-2">{t.department ?? "—"}</td>
                      <td className="px-3 py-2">{t.academic_rank ?? "—"}</td>
                      <td className="px-3 py-2">
                        <div className="flex max-w-[180px] flex-wrap gap-1">
                          {(t.academic_roles ?? []).length === 0 ? (
                            <span className="text-muted-foreground">—</span>
                          ) : (
                            (t.academic_roles ?? []).map((r) => (
                              <Badge key={r} variant="outline" className="text-[10px]">
                                {r}
                              </Badge>
                            ))
                          )}
                        </div>
                      </td>
                      <td className="px-3 py-2">
                        <div className="flex max-w-[160px] flex-wrap gap-1">
                          {(t.homeroom_classrooms ?? []).length === 0 ? (
                            <span className="text-muted-foreground">—</span>
                          ) : (
                            (t.homeroom_classrooms ?? []).map((h) => (
                              <Badge key={h} variant="secondary" className="text-[10px]">
                                {h}
                              </Badge>
                            ))
                          )}
                        </div>
                      </td>
                      <td className="px-3 py-2">
                        <Badge variant={t.program_type === "mep" ? "warning" : "secondary"}>
                          {t.program_type ?? "regular"}
                        </Badge>
                      </td>
                      <td className="px-3 py-2">
                        <Badge variant={t.is_active ? "success" : "destructive"}>
                          {!t.is_active ? "ปิดใช้งาน" : t.status === "on_leave" ? "ลาศึกษาต่อ" : t.status === "seconded" ? "ช่วยราชการ" : "ปกติ"}
                        </Badge>
                      </td>
                      <td className="px-2 py-2 text-right">
                        <div className="flex items-center justify-end gap-1 whitespace-nowrap">
                          <Button
                            variant="ghost"
                            size="sm"
                            className="h-7 w-7 p-0"
                            title="จัดการภาระงานสอน"
                            onClick={() => setDrawerTeacher(t)}
                          >
                            <ClipboardList className="h-3.5 w-3.5" />
                          </Button>
                          <Button
                            variant="ghost"
                            size="sm"
                            className="h-7 w-7 p-0"
                            title="ตารางครูเวร"
                            onClick={() => setDutyTeacher(t)}
                          >
                            <ShieldCheck className="h-3.5 w-3.5" />
                          </Button>
                          <Button
                            variant="ghost"
                            size="sm"
                            className="h-7 w-7 p-0"
                            title="แก้ไขข้อมูลครู"
                            onClick={() => openEditTeacher(t)}
                          >
                            <Pencil className="h-3.5 w-3.5" />
                          </Button>
                          {t.is_active && (
                            <Button
                              variant={pendingDeactivateId === t.id ? "destructive" : "ghost"}
                              size="sm"
                              className="h-7 whitespace-nowrap px-2 text-xs"
                              title="ปิดใช้งานครู"
                              onClick={() => {
                                if (pendingDeactivateId === t.id) {
                                  void deactivateTeacher(t.id);
                                } else {
                                  setPendingDeactivateId(t.id);
                                }
                              }}
                              onBlur={() => setPendingDeactivateId(null)}
                            >
                              {pendingDeactivateId === t.id ? "ยืนยัน?" : "ปิดใช้งาน"}
                            </Button>
                          )}
                          <Button
                            variant={pendingDeleteId === t.id ? "destructive" : "ghost"}
                            size="sm"
                            className={cn("h-7 px-2 text-xs", pendingDeleteId !== t.id && "text-red-600 hover:text-red-700")}
                            onClick={() => {
                              if (pendingDeleteId === t.id) {
                                void deleteTeacher(t.id);
                              } else {
                                setPendingDeleteId(t.id);
                              }
                            }}
                            onBlur={() => setPendingDeleteId(null)}
                          >
                            {pendingDeleteId === t.id ? "ยืนยันลบถาวร?" : "ลบถาวร"}
                          </Button>
                        </div>
                      </td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* workload grid tab */}
      {tab3 === "grid" && (
        <StaffGridPasteView academicYear={year} term={term} revision={revision} revisionLabel={revisionLabel} nameByCode={nameByCode} teachers={roster} />
      )}

      {/* history tab — ประวัติเทอม (ADR-0020 v4): กลุ่ม (ปี/เทอม) + รายการ version พร้อม audit */}
      {tab3 === "history" && (
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <p className="text-sm text-muted-foreground">
              ทุกเวอร์ชันของแต่ละเทอม (การแก้ไขแต่ละครั้ง = เวอร์ชันใหม่) พร้อมวันที่และผู้แก้ไข
            </p>
            <div className="flex items-center gap-2">
              <Button variant="outline" size="sm" onClick={() => setCloneModalOpen(true)}>
                <Copy className="mr-1.5 h-4 w-4" /> โคลนเทอม
              </Button>
              <Button variant="outline" size="sm" onClick={loadTerms}>
                รีเฟรช
              </Button>
            </div>
          </div>
          {terms.length === 0 ? (
            <div className="rounded-md border px-4 py-10 text-center text-sm text-muted-foreground">
              ยังไม่มี snapshot — บันทึกภาระงานเทอมแรกก่อน
            </div>
          ) : (
            <div className="space-y-2">
              {groupedTerms.map(([groupKey, snaps]) => {
                const latest = snaps[0]!;
                const open = openTerm === groupKey;
                return (
                  <div key={groupKey} className="rounded-md border bg-card">
                    <button
                      onClick={() => setOpenTerm(open ? null : groupKey)}
                      className="flex w-full items-center justify-between px-4 py-3 text-left hover:bg-muted/30"
                    >
                      <div className="text-sm font-semibold">
                        ปี {latest.academic_year} · เทอม {latest.term}
                        <Badge variant="secondary" className="ml-2">{snaps.length} เวอร์ชัน</Badge>
                      </div>
                      <span className="text-xs text-muted-foreground">{open ? "▲" : "▼"}</span>
                    </button>
                    {open && (
                      <div className="divide-y border-t">
                        {snaps.map((s) => (
                          <div key={`${s.revision_no}-${s.created_at ?? ""}`} className="flex flex-wrap items-center gap-3 px-4 py-2.5 text-sm">
                            <Badge variant={s.revision_no === latest.revision_no ? "default" : "secondary"}>
                              {s.label}
                              {s.revision_no === latest.revision_no && " (ล่าสุด)"}
                            </Badge>
                            <span className="text-muted-foreground">
                              {s.teacher_count} คน · {s.created_at ? new Date(s.created_at).toLocaleString("th-TH", { dateStyle: "medium", timeStyle: "short" }) : "—"}
                            </span>
                            <span className="text-xs text-muted-foreground">
                              โดย <b>{s.created_by_name ?? "ระบบ (นำเข้าเดิม)"}</b>
                            </span>
                            {s.note && <span className="text-xs text-muted-foreground">· {s.note}</span>}
                            <div className="ml-auto flex items-center gap-1">
                              <Button
                                variant="outline"
                                size="sm"
                                className="h-7 px-2 text-xs"
                                onClick={() => {
                                  setYear(s.academic_year);
                                  setTerm(s.term);
                                  setRevision(s.revision_no);
                                  setRevisionLabel(s.label);
                                  goTab("grid");
                                }}
                              >
                                เปิดดูเวอร์ชันนี้
                              </Button>
                              <Button
                                variant="kru"
                                size="sm"
                                className="h-7 px-2 text-xs"
                                onClick={() => {
                                  setYear(s.academic_year);
                                  setTerm(s.term);
                                  setRevision(null);
                                  setRevisionLabel(null);
                                  goTab("grid");
                                }}
                              >
                                เพิ่ม/ลดครู
                              </Button>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}

      {/* หน้าแรก (prototype view-home) — การ์ดหัวข้อ + สร้างเทอม + นำเข้า 3 ไฟล์ (modal) */}
      {view === "home" && (
        <StaffHomeView
          academicYear={year}
          term={term}
          roster={roster}
          onNavigate={(v) => onViewChange?.(v)}
          onImported={(r) => {
            // สลับ scope ไปเทอมปลายทางที่ import แล้ว refresh
            setYear(r.academic_year);
            setTerm(r.term);
            setRevision(null);
            setRevisionLabel(null);
            refreshAll();
          }}
        />
      )}

      {/* sidebar views — ตารางครูเวร / ทะเบียนห้อง / กิจกรรมพิเศษ (port จาก prototype) */}
      {view === "subjects" && <SubjectsView teachers={roster} />}
      {view === "duty" && <DutyView academicYear={year} term={term} teachers={roster} />}
      {view === "rooms" && <RoomsView academicYear={year} term={term} teachers={roster} />}
      {view === "activities" && <ActivitiesView academicYear={year} term={term} />}
      {view === "pending_subjects" && <PendingSubjectsView teachers={roster} />}

      </AdminSchoolGate>

      <TeacherProfileModal
        open={teacherModalOpen}
        onClose={() => { setTeacherModalOpen(false); setEditingTeacher(null); }}
        onSaved={refreshAll}
        onAssignContinue={(saved) => {
          setTeacherModalOpen(false);
          setEditingTeacher(null);
          setDrawerTeacher(saved);   // prototype chain — Step 1 → Step 2
        }}
        academicYear={year}
        term={term}
        teacher={editingTeacher}
        teachers={roster}
        classroomSuggestions={classroomSuggestions}
      />
      <TeacherAssignmentDrawer
        open={!!drawerTeacher}
        onClose={() => setDrawerTeacher(null)}
        onSaved={refreshAll}
        academicYear={year}
        term={term}
        teacher={drawerTeacher}
        assignment={drawerTeacher ? workloadItems.find((w) => w.teacher_id === drawerTeacher.id) ?? null : null}
        roster={roster}
        classroomSuggestions={classroomSuggestions}
      />
      <TermCloneModal open={cloneModalOpen} onClose={() => setCloneModalOpen(false)} onCloned={refreshAll} />
      <TeacherMergeModal
        open={mergeModalOpen}
        onClose={() => setMergeModalOpen(false)}
        teachers={roster}
        selectedIds={selectedIds}
        onMerged={() => {
          setSelectedIds([]);
          refreshAll();
        }}
      />
      <TeacherDutyDialog
        open={!!dutyTeacher}
        onClose={() => setDutyTeacher(null)}
        academicYear={year}
        term={term}
        teacher={dutyTeacher}
      />
    </div>
  );
}
