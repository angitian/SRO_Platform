"use client";

import { useState, useEffect } from "react";
import { SearchableSelect, type SearchableOption } from "@/components/admin/searchable-select";
import { AccessibleModal } from "@/components/accessibility/accessible-modal";
import { Input } from "@/components/ui/input";
import { postgresApi } from "@/lib/api";
import {
  Building2,
  UserPlus,
  Loader2,
  Copy,
  Check,
  AlertTriangle,
  ShieldCheck,
  KeyRound,
  UserMinus,
  Search,
  Database,
} from "lucide-react";
import { ConfirmDialog } from "./ConfirmDialog";

// ── Shared types (mirrors SchoolHierarchyPanel) ─────────────────────────────

interface SchoolItem {
  id: string;
  name: string;
  code: string;
  school_mode_enabled: boolean;
  teacher_count: number;
  linked_user_count: number;
  admin_count: number;
}

interface TeacherItem {
  id: string;
  user_id: string | null;
  full_name: string;
  email: string;
  school_id: string | null;
  school_name: string | null;
  username: string | null;
  is_active: boolean;
}

interface UserItem {
  id: string;
  username: string;
  full_name: string;
  email: string;
  role: string;
  school_id: string | null;
  school_name: string | null;
}

// ── Modal shell (wraps AccessibleModal for focus trap + ESC + aria-modal) ───

function ModalShell({
  title,
  onClose,
  children,
}: {
  title: string;
  onClose: () => void;
  children: React.ReactNode;
}) {
  return (
    <AccessibleModal
      open={true}
      onOpenChange={(open) => {
        if (!open) onClose();
      }}
      title={title}
    >
      <div className="max-h-[70vh] overflow-y-auto">{children}</div>
    </AccessibleModal>
  );
}

// ── Link user modal ─────────────────────────────────────────────────────────

export function LinkUserModal({
  teacher,
  users,
  usersLoading,
  onClose,
  onLink,
  loading,
}: {
  teacher: TeacherItem;
  users: UserItem[];
  usersLoading: boolean;
  onClose: () => void;
  onLink: (userId: string) => void;
  loading: boolean;
}) {
  const [selectedUserId, setSelectedUserId] = useState("");

  // Filter: only users with role teacher/viewer who don't already have a school
  const linkableUsers = users.filter(
    (u) => u.role === "teacher" || u.role === "viewer"
  );
  const options: SearchableOption[] = linkableUsers.map((u) => ({
    value: u.id,
    label: u.full_name,
    subLabel: `${u.username} — ${u.email}${u.school_name ? ` (อยู่: ${u.school_name})` : ""}`,
  }));

  return (
    <ModalShell title={`ผูก user ให้ครู: ${teacher.full_name}`} onClose={onClose}>
      <div className="space-y-4">
        <p className="text-sm text-muted-foreground">
          เลือก user ที่จะผูกกับครูท่านนี้ — user ต้องยังไม่มี Teacher profile อื่น
        </p>
        <div>
          <label className="block text-sm font-medium mb-1">User</label>
          <SearchableSelect
            options={options}
            value={selectedUserId}
            onChange={setSelectedUserId}
            placeholder="ค้นหา user (ชื่อ / email)"
            loading={usersLoading}
            emptyText="ไม่พบ user ที่สามารถผูกได้"
            ariaLabel="เลือก user"
          />
        </div>
        <div className="flex justify-end gap-2">
          <button
            type="button"
            onClick={onClose}
            className="px-4 py-2 text-sm rounded-lg border border-border hover:bg-muted transition-colors"
          >
            ยกเลิก
          </button>
          <button
            type="button"
            onClick={() => onLink(selectedUserId)}
            disabled={loading || !selectedUserId}
            className="px-4 py-2 text-sm rounded-lg bg-indigo-600 text-white hover:bg-indigo-700 transition-colors disabled:opacity-50"
          >
            {loading ? "กำลังบันทึก..." : "ผูก user"}
          </button>
        </div>
      </div>
    </ModalShell>
  );
}

// ── Move school modal ───────────────────────────────────────────────────────

export function MoveSchoolModal({
  teacher,
  schools,
  onClose,
  onMove,
  loading,
}: {
  teacher: TeacherItem;
  schools: SchoolItem[];
  onClose: () => void;
  onMove: (schoolId: string) => void;
  loading: boolean;
}) {
  const [targetSchoolId, setTargetSchoolId] = useState("");
  const options: SearchableOption[] = schools.map((s) => ({
    value: s.id,
    label: s.name,
    subLabel: `รหัส: ${s.code} · ครู: ${s.teacher_count}`,
  }));

  return (
    <ModalShell title={`ย้ายโรงเรียน: ${teacher.full_name}`} onClose={onClose}>
      <div className="space-y-4">
        <p className="text-sm text-muted-foreground">
          เลือกโรงเรียนปลายทางที่จะย้ายครูท่านนี้ไป
        </p>
        <div>
          <label className="block text-sm font-medium mb-1">โรงเรียนปลายทาง</label>
          <SearchableSelect
            options={options}
            value={targetSchoolId}
            onChange={setTargetSchoolId}
            placeholder="เลือกโรงเรียน"
            loading={false}
            emptyText="ไม่มีโรงเรียนอื่นในระบบ"
            ariaLabel="เลือกโรงเรียนปลายทาง"
          />
        </div>
        <div className="flex justify-end gap-2">
        <button
          type="button"
          onClick={onClose}
          className="px-4 py-2 text-sm rounded-lg border border-border hover:bg-muted transition-colors"
        >
          ยกเลิก
        </button>
        <button
          type="button"
          onClick={() => onMove(targetSchoolId)}
          disabled={loading || !targetSchoolId}
          className="px-4 py-2 text-sm rounded-lg bg-indigo-600 text-white hover:bg-indigo-700 transition-colors disabled:opacity-50"
        >
          {loading ? "กำลังย้าย..." : "ย้ายโรงเรียน"}
        </button>
      </div>
    </div>
  </ModalShell>
  );
}

// ── School form modal (create / edit) ───────────────────────────────────────

interface SchoolDetailForm {
  name: string;
  code: string;
  province: string;
  district: string;
  address: string;
  school_type: string;
  contact_email: string;
  contact_phone: string;
  website: string;
  school_mode_enabled: boolean;
}

const SCHOOL_TYPE_OPTIONS = [
  { value: "", label: "— ไม่ระบุ —" },
  { value: "สพฐ.", label: "สพฐ. (สำนักงานเขตพื้นที่การศึกษา)" },
  { value: "เอกชน", label: "เอกชน" },
  { value: "ท้องถิ่น", label: "ท้องถิ่น (อบจ./เทศบาล/อบต.)" },
  { value: "สช.", label: "สช. (การศึกษาพิเศษ)" },
  { value: "สาธิต", label: "สาธิต" },
  { value: "อื่นๆ", label: "อื่นๆ" },
];

// ── Ministry school directory (powerbi/master_edu.db via API) ───────────────

interface DirectorySchool {
  school_code: string;
  school_name: string;
  subdistrict_name: string | null;
  district_name: string | null;
  province_name: string | null;
  region_name: string | null;
  agency_name: string | null;
  org_name: string | null;
}

/** Map ministry สังกัด acronym → our school_type options (best effort). */
function agencyToSchoolType(agency: string | null | undefined): string {
  if (!agency) return "";
  if (agency === "สพฐ." || agency === "สช.") return agency;
  if (agency.startsWith("สนศ.")) return "ท้องถิ่น"; // กทม./มหานครพระนคร (ท้องถิ่น)
  if (agency.startsWith("ม")) return "สาธิต";       // มหาวิทยาลัย (สาธิต)
  return "อื่นๆ";
}

/**
 * Directory search panel — browse the 58k-school national catalog
 * (ministry Power BI data) and pick one to autofill the school form.
 * Admin-only API; the picked values stay editable afterwards.
 */
function MinistryDirectoryPanel({
  onPick,
  pickedCode,
}: {
  onPick: (s: DirectorySchool) => void;
  pickedCode: string | null;
}) {
  const [provinces, setProvinces] = useState<string[]>([]);
  const [agencies, setAgencies] = useState<string[]>([]);
  const [districts, setDistricts] = useState<string[]>([]);
  const [q, setQ] = useState("");
  const [province, setProvince] = useState("");
  const [district, setDistrict] = useState("");
  const [agency, setAgency] = useState("");
  const [items, setItems] = useState<DirectorySchool[]>([]);
  const [total, setTotal] = useState(0);
  const [searching, setSearching] = useState(false);
  const [unavailable, setUnavailable] = useState(false);
  const [dirError, setDirError] = useState("");

  // Load filter options once (provinces + agencies)
  useEffect(() => {
    let cancelled = false;
    postgresApi
      .get("/admin/school-directory/filters")
      .then((res) => {
        if (cancelled) return;
        setProvinces(res.data?.provinces ?? []);
        setAgencies(res.data?.agencies ?? []);
      })
      .catch((e: any) => {
        if (!cancelled && e?.response?.status === 503) setUnavailable(true);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  // Districts reload when province changes
  useEffect(() => {
    setDistrict("");
    setDistricts([]);
    if (!province) return;
    let cancelled = false;
    postgresApi
      .get("/admin/school-directory/filters", { params: { province } })
      .then((res) => {
        if (!cancelled) setDistricts(res.data?.districts ?? []);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [province]);

  const runSearch = async () => {
    setDirError("");
    setSearching(true);
    try {
      const res = await postgresApi.get("/admin/school-directory/search", {
        params: {
          q: q || undefined,
          province: province || undefined,
          district: district || undefined,
          agency: agency || undefined,
          limit: 20,
        },
      });
      setItems(res.data?.items ?? []);
      setTotal(res.data?.total ?? 0);
      if ((res.data?.items ?? []).length === 0) setDirError("ไม่พบโรงเรียนที่ตรงเงื่อนไข");
    } catch (e: any) {
      setDirError(e?.response?.data?.detail || "ค้นหาไม่สำเร็จ");
    } finally {
      setSearching(false);
    }
  };

  if (unavailable) return null; // ไม่มี master_edu.db — ใช้ฟอร์มกรอกมือตามเดิม

  const selCls =
    "rounded-md border border-border bg-background px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-indigo-500";

  return (
    <div className="rounded-lg border border-indigo-200 dark:border-indigo-900 bg-indigo-50/40 dark:bg-indigo-950/20 p-3 space-y-2">
      <div className="flex items-center gap-2 text-xs font-medium text-indigo-700 dark:text-indigo-300">
        <Database className="w-3.5 h-3.5" aria-hidden />
        ค้นหาโรงเรียนจากข้อมูลกระทรวง (ศูนย์ ICT สป.ศธ.)
      </div>
      <div className="flex flex-wrap gap-1.5">
        <Input
          className="flex-1 min-w-[160px] h-8 text-xs"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && runSearch()}
          placeholder="รหัส 10 หลัก หรือชื่อโรงเรียน"
        />
        <select className={selCls} value={province} onChange={(e) => setProvince(e.target.value)}>
          <option value="">ทุกจังหวัด</option>
          {provinces.map((p) => (
            <option key={p} value={p}>
              {p}
            </option>
          ))}
        </select>
        <select
          className={selCls}
          value={district}
          onChange={(e) => setDistrict(e.target.value)}
          disabled={!province}
        >
          <option value="">ทุกอำเภอ/เขต</option>
          {districts.map((d) => (
            <option key={d} value={d}>
              {d}
            </option>
          ))}
        </select>
        <select className={selCls} value={agency} onChange={(e) => setAgency(e.target.value)}>
          <option value="">ทุกสังกัด</option>
          {agencies.map((a) => (
            <option key={a} value={a}>
              {a}
            </option>
          ))}
        </select>
        <button
          type="button"
          onClick={runSearch}
          disabled={searching}
          className="inline-flex items-center gap-1 px-3 h-8 text-xs rounded-md bg-indigo-600 text-white hover:bg-indigo-700 disabled:opacity-50 transition-colors"
        >
          {searching ? (
            <Loader2 className="w-3.5 h-3.5 animate-spin" />
          ) : (
            <Search className="w-3.5 h-3.5" />
          )}
          ค้นหา
        </button>
      </div>

      {dirError && <p className="text-xs text-rose-600">{dirError}</p>}

      {items.length > 0 && (
        <div className="rounded-md border border-border bg-background max-h-44 overflow-y-auto divide-y divide-border">
          {items.map((s) => (
            <button
              key={s.school_code}
              type="button"
              onClick={() => onPick(s)}
              className={`w-full text-left px-3 py-1.5 text-xs hover:bg-indigo-50 dark:hover:bg-indigo-950/40 transition-colors flex items-center gap-2 ${
                pickedCode === s.school_code ? "bg-indigo-100 dark:bg-indigo-950/60" : ""
              }`}
            >
              <span className="font-mono text-muted-foreground shrink-0">{s.school_code}</span>
              <span className="font-medium truncate">{s.school_name}</span>
              <span className="text-muted-foreground truncate ml-auto shrink-0">
                {[s.district_name, s.province_name].filter(Boolean).join(" · ")}
                {s.agency_name ? ` (${s.agency_name})` : ""}
              </span>
              {pickedCode === s.school_code && (
                <Check className="w-3.5 h-3.5 text-indigo-600 shrink-0" aria-hidden />
              )}
            </button>
          ))}
          {total > items.length && (
            <p className="px-3 py-1.5 text-[11px] text-muted-foreground">
              แสดง {items.length} จาก {total.toLocaleString()} รายการ — กรองเพิ่มเพื่อให้แคบลง
            </p>
          )}
        </div>
      )}
    </div>
  );
}

const EMPTY_FORM: SchoolDetailForm = {
  name: "",
  code: "",
  province: "",
  district: "",
  address: "",
  school_type: "",
  contact_email: "",
  contact_phone: "",
  website: "",
  school_mode_enabled: true,
};

/**
 * SchoolFormModal — popup "เพิ่มโรงเรียน" / "แก้ไขโรงเรียน" บนหน้าโครงสร้างโรงเรียน
 *
 * ฟิลด์ตรงกับ School model (name/code/ที่ตั้ง/สังกัด/ติดต่อ) เพื่อให้ชุดข้อมูล
 * lookup จากกระทรวง (autofill) มาเติมค่าชุดเดียวกันได้ภายหลังโดยไม่ต้องเปลี่ยน API
 * ``school`` = null → create; มีค่า → edit (ดึง GET /admin/schools/{id} มา prefill
 * เพราะ list endpoint ไม่มีฟิลด์ที่ตั้ง)
 */
export function SchoolFormModal({
  school,
  onClose,
  onSaved,
}: {
  school: SchoolItem | null;
  onClose: () => void;
  onSaved: (saved: { id: string; name: string; code: string; school_mode_enabled: boolean }) => void;
}) {
  const isEdit = school !== null;
  const [form, setForm] = useState<SchoolDetailForm>(EMPTY_FORM);
  const [loadingDetail, setLoadingDetail] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [pickedCode, setPickedCode] = useState<string | null>(null);
  const [suggestions, setSuggestions] = useState<DirectorySchool[]>([]);
  const [suggesting, setSuggesting] = useState(false);
  const [dirUnavailable, setDirUnavailable] = useState(false);

  // Name autocomplete (create mode): guess the school from the ministry
  // directory while the user types the name. Silent no-op when the directory
  // DB is missing (503).
  useEffect(() => {
    if (isEdit || dirUnavailable) return;
    const name = form.name.trim();
    if (name.length < 2) {
      setSuggestions([]);
      return;
    }
    let cancelled = false;
    setSuggesting(true);
    const timer = setTimeout(() => {
      postgresApi
        .get("/admin/school-directory/search", { params: { q: name, limit: 6 } })
        .then((res) => {
          if (cancelled) return;
          setSuggestions(res.data?.items ?? []);
        })
        .catch((e: any) => {
          if (cancelled) return;
          if (e?.response?.status === 503) {
            setDirUnavailable(true);
            setSuggestions([]);
          }
        })
        .finally(() => {
          if (!cancelled) setSuggesting(false);
        });
    }, 300);
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [form.name, isEdit, dirUnavailable]);

  const pickSuggestion = (s: DirectorySchool) => {
    applyDirectorySchool(s);
    setSuggestions([]);
  };

  // Directory pick (create mode): autofill name/code/geo/agency — editable after
  const applyDirectorySchool = (s: DirectorySchool) => {
    setForm((f) => ({
      ...f,
      name: s.school_name || f.name,
      code: s.school_code || f.code,
      province: s.province_name ?? f.province,
      district: s.district_name ?? f.district,
      school_type: agencyToSchoolType(s.agency_name) || f.school_type,
    }));
    setPickedCode(s.school_code);
  };

  // Edit mode: fetch full detail (list rows lack address/type fields)
  useEffect(() => {
    if (!school) return;
    let cancelled = false;
    setLoadingDetail(true);
    postgresApi
      .get(`/admin/schools/${school.id}`)
      .then((res) => {
        if (cancelled) return;
        const s = res.data?.school;
        if (s) {
          setForm({
            name: s.name ?? "",
            code: s.code ?? "",
            province: s.province ?? "",
            district: s.district ?? "",
            address: s.address ?? "",
            school_type: s.school_type ?? "",
            contact_email: s.contact_email ?? "",
            contact_phone: s.contact_phone ?? "",
            website: s.website ?? "",
            school_mode_enabled: !!s.school_mode_enabled,
          });
        }
      })
      .catch(() => {
        if (!cancelled) setError("โหลดข้อมูลโรงเรียนไม่สำเร็จ");
      })
      .finally(() => {
        if (!cancelled) setLoadingDetail(false);
      });
    return () => {
      cancelled = true;
    };
  }, [school]);

  const set = (key: keyof SchoolDetailForm) => (v: string | boolean) =>
    setForm((f) => ({ ...f, [key]: v }));

  const save = async () => {
    setError("");
    if (form.name.trim().length < 2) {
      setError("กรุณากรอกชื่อโรงเรียน (อย่างน้อย 2 ตัวอักษร)");
      return;
    }
    setSaving(true);
    const payload = {
      name: form.name.trim(),
      code: form.code.trim() || null,
      school_mode_enabled: form.school_mode_enabled,
      address: form.address.trim() || null,
      district: form.district.trim() || null,
      province: form.province.trim() || null,
      school_type: form.school_type || null,
      contact_email: form.contact_email.trim() || null,
      contact_phone: form.contact_phone.trim() || null,
      website: form.website.trim() || null,
    };
    try {
      const res = isEdit
        ? await postgresApi.put(`/admin/schools/${school!.id}`, payload)
        : await postgresApi.post("/admin/schools", payload);
      onSaved(res.data?.school);
    } catch (e: any) {
      setError(e?.response?.data?.detail || e?.message || "บันทึกไม่สำเร็จ");
    } finally {
      setSaving(false);
    }
  };

  const fieldCls =
    "w-full rounded-md border border-border bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500";
  const labelCls = "block text-xs font-medium text-muted-foreground mb-1";

  return (
    <ModalShell
      title={isEdit ? `แก้ไขโรงเรียน: ${school?.name}` : "เพิ่มโรงเรียน"}
      onClose={onClose}
    >
      {loadingDetail ? (
        <div className="p-8 text-center text-muted-foreground text-sm">
          <Loader2 className="w-5 h-5 animate-spin inline mr-2" aria-hidden />
          กำลังโหลดข้อมูลโรงเรียน...
        </div>
      ) : (
        <div className="space-y-4">
          {!isEdit && (
            <MinistryDirectoryPanel onPick={applyDirectorySchool} pickedCode={pickedCode} />
          )}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div className="relative">
              <label className={labelCls}>ชื่อโรงเรียน *</label>
              <Input
                className={fieldCls}
                value={form.name}
                onChange={(e) => set("name")(e.target.value)}
                onBlur={() => setTimeout(() => setSuggestions([]), 150)}
                placeholder="เช่น โรงเรียนวัดใหม่"
              />
              {!isEdit && (suggesting || suggestions.length > 0) && (
                <div className="absolute z-20 mt-1 w-full rounded-md border border-border bg-background shadow-lg max-h-52 overflow-y-auto divide-y divide-border">
                  {suggesting && suggestions.length === 0 && (
                    <div className="px-3 py-2 text-xs text-muted-foreground">กำลังค้นหา…</div>
                  )}
                  {suggestions.map((s) => (
                    <button
                      key={s.school_code}
                      type="button"
                      onMouseDown={() => pickSuggestion(s)}
                      className="w-full text-left px-3 py-2 text-xs hover:bg-indigo-50 dark:hover:bg-indigo-950/40 transition-colors"
                    >
                      <div className="font-medium">{s.school_name}</div>
                      <div className="text-muted-foreground text-[11px]">
                        {s.school_code}
                        {s.province_name ? ` · ${s.province_name}` : ""}
                      </div>
                    </button>
                  ))}
                  {!suggesting && suggestions.length === 0 && null}
                </div>
              )}
            </div>
            <div>
              <label className={labelCls}>
                รหัสโรงเรียน{" "}
                <span className="font-normal">(เลข 10 หลักจากเว็บกระทรวง หรือเว้น=อัตโนมัติ)</span>
              </label>
              <Input
                className={fieldCls}
                value={form.code}
                onChange={(e) => set("code")(e.target.value)}
                placeholder={isEdit ? "" : "เช่น 1055410001"}
              />
            </div>
            <div>
              <label className={labelCls}>สังกัด/ประเภท</label>
              <select
                className={fieldCls}
                value={form.school_type}
                onChange={(e) => set("school_type")(e.target.value)}
              >
                {SCHOOL_TYPE_OPTIONS.map((o) => (
                  <option key={o.value} value={o.value}>
                    {o.label}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className={labelCls}>จังหวัด</label>
              <Input
                className={fieldCls}
                value={form.province}
                onChange={(e) => set("province")(e.target.value)}
                placeholder="เช่น ขอนแก่น"
              />
            </div>
            <div>
              <label className={labelCls}>อำเภอ/เขต</label>
              <Input
                className={fieldCls}
                value={form.district}
                onChange={(e) => set("district")(e.target.value)}
                placeholder="เช่น เมืองขอนแก่น"
              />
            </div>
            <div>
              <label className={labelCls}>เบอร์โทร</label>
              <Input
                className={fieldCls}
                value={form.contact_phone}
                onChange={(e) => set("contact_phone")(e.target.value)}
                placeholder="0xx-xxx-xxxx"
              />
            </div>
          </div>
          <div>
            <label className={labelCls}>ที่อยู่</label>
            <Input
              className={fieldCls}
              value={form.address}
              onChange={(e) => set("address")(e.target.value)}
              placeholder="เลขที่ หมู่ ถนน ตำบล"
            />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className={labelCls}>อีเมลติดต่อ</label>
              <Input
                className={fieldCls}
                type="email"
                value={form.contact_email}
                onChange={(e) => set("contact_email")(e.target.value)}
                placeholder="school@example.ac.th"
              />
            </div>
            <div>
              <label className={labelCls}>เว็บไซต์</label>
              <Input
                className={fieldCls}
                value={form.website}
                onChange={(e) => set("website")(e.target.value)}
                placeholder="https://..."
              />
            </div>
          </div>
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={form.school_mode_enabled}
              onChange={(e) => set("school_mode_enabled")(e.target.checked)}
              className="rounded border-border"
            />
            เปิดโหมดโรงเรียน (school mode)
          </label>
          {error && <p className="text-sm text-rose-600">{error}</p>}
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 text-sm rounded-lg border border-border hover:bg-muted transition-colors"
            >
              ยกเลิก
            </button>
            <button
              type="button"
              onClick={save}
              disabled={saving}
              className="inline-flex items-center gap-2 px-4 py-2 text-sm rounded-lg bg-indigo-600 text-white hover:bg-indigo-700 transition-colors disabled:opacity-50"
            >
              {saving && <Loader2 className="h-4 w-4 animate-spin" />}
              {isEdit ? "บันทึกการแก้ไข" : "สร้างโรงเรียน"}
            </button>
          </div>
        </div>
      )}
    </ModalShell>
  );
}

// ── School admins management modal ──────────────────────────────────────────

interface SchoolAdminItem {
  id: string;
  full_name: string;
  email: string;
  username: string;
  is_active: boolean;
  last_login: string | null;
  created_at: string | null;
}

/**
 * SchoolAdminsModal — "จัดการ admin" ต่อโรงเรียน: list / เพิ่ม / รีเซ็ตรหัส / ลบ
 *
 * - เพิ่ม: POST /admin/school-admins (สร้าง user + role school_admin + ผูก Teacher)
 * - รีเซ็ตรหัส: POST /admin/school-admins/{id}/reset-password → temp password ครั้งเดียว
 * - ลบ: DELETE /admin/school-admins/{id} → ลดบทบาทเป็น viewer (บัญชี+การผูกคงอยู่)
 */
export function SchoolAdminsModal({
  school,
  onClose,
  onChanged,
}: {
  school: { id: string; name: string };
  onClose: () => void;
  onChanged: () => void;
}) {
  const [admins, setAdmins] = useState<SchoolAdminItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [copied, setCopied] = useState(false);
  const [tempCreds, setTempCreds] = useState<{ email: string; username: string; temp_password: string } | null>(null);
  const [removeTarget, setRemoveTarget] = useState<SchoolAdminItem | null>(null);
  const [resetTarget, setResetTarget] = useState<SchoolAdminItem | null>(null);

  // Add-admin form
  const [showAdd, setShowAdd] = useState(false);
  const [adminName, setAdminName] = useState("");
  const [adminEmail, setAdminEmail] = useState("");
  const [adminUsername, setAdminUsername] = useState("");

  const loadAdmins = async () => {
    setLoading(true);
    setError("");
    try {
      const res = await postgresApi.get(`/admin/schools/${school.id}/admins`);
      setAdmins(res.data);
    } catch (e: any) {
      setError(e?.response?.data?.detail || "โหลดรายชื่อ admin ไม่สำเร็จ");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAdmins();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [school.id]);

  const addAdmin = async () => {
    setError("");
    setTempCreds(null);
    if (!adminName.trim() || !adminEmail.trim()) {
      setError("กรุณากรอกชื่อและอีเมลของ admin โรงเรียน");
      return;
    }
    setBusy(true);
    try {
      const res = await postgresApi.post("/admin/school-admins", {
        school_id: school.id,
        full_name: adminName.trim(),
        email: adminEmail.trim(),
        username: adminUsername.trim() || null,
      });
      setTempCreds(res.data);
      setAdminName("");
      setAdminEmail("");
      setAdminUsername("");
      setShowAdd(false);
      await loadAdmins();
      onChanged();
    } catch (e: any) {
      setError(e?.response?.data?.detail || e?.message || "สร้าง admin ไม่สำเร็จ");
    } finally {
      setBusy(false);
    }
  };

  const resetPassword = async (admin: SchoolAdminItem) => {
    setError("");
    setBusy(true);
    try {
      const res = await postgresApi.post(`/admin/school-admins/${admin.id}/reset-password`);
      setTempCreds(res.data);
      setResetTarget(null);
    } catch (e: any) {
      setError(e?.response?.data?.detail || e?.message || "รีเซ็ตรหัสผ่านไม่สำเร็จ");
    } finally {
      setBusy(false);
    }
  };

  const removeAdmin = async (admin: SchoolAdminItem) => {
    setError("");
    setBusy(true);
    try {
      await postgresApi.delete(`/admin/school-admins/${admin.id}`);
      setRemoveTarget(null);
      await loadAdmins();
      onChanged();
    } catch (e: any) {
      setError(e?.response?.data?.detail || e?.message || "ลบ admin ไม่สำเร็จ");
    } finally {
      setBusy(false);
    }
  };

  const copyPassword = async () => {
    if (!tempCreds) return;
    try {
      await navigator.clipboard.writeText(tempCreds.temp_password);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      setCopied(false);
    }
  };

  const fieldCls =
    "w-full rounded-md border border-border bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500";

  return (
    <>
      <ModalShell title={`จัดการ admin — ${school.name}`} onClose={onClose}>
        <div className="space-y-4">
          {/* Temp password panel — แสดงครั้งเดียว (สร้างใหม่ / รีเซ็ต) */}
          {tempCreds && (
            <div className="rounded-lg border border-amber-200 bg-amber-50 dark:bg-amber-950/30 dark:border-amber-800 p-4">
              <div className="flex items-center gap-2 text-amber-800 dark:text-amber-300 text-sm font-semibold">
                <AlertTriangle className="h-4 w-4" />
                รหัสผ่านชั่วคราว — แสดงครั้งเดียวเท่านั้น โปรดคัดลอกและส่งให้ผู้ใช้ทันที
              </div>
              <div className="mt-2 flex flex-wrap items-center gap-3">
                <code className="rounded bg-white dark:bg-slate-900 border border-amber-200 dark:border-amber-700 px-3 py-1.5 font-mono text-sm">
                  {tempCreds.temp_password}
                </code>
                <button
                  type="button"
                  onClick={copyPassword}
                  className="inline-flex items-center gap-1.5 rounded-md border border-amber-300 dark:border-amber-700 px-3 py-1.5 text-sm text-amber-900 dark:text-amber-200 hover:bg-amber-100 dark:hover:bg-amber-900/40"
                >
                  {copied ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
                  {copied ? "คัดลอกแล้ว" : "คัดลอก"}
                </button>
              </div>
              <p className="mt-2 text-xs text-amber-700 dark:text-amber-400">
                <ShieldCheck className="inline h-3 w-3 mr-1" />
                บัญชี: <strong>{tempCreds.email}</strong> (username: {tempCreds.username})
              </p>
            </div>
          )}

          {loading ? (
            <div className="p-8 text-center text-muted-foreground text-sm">
              กำลังโหลดรายชื่อ admin...
            </div>
          ) : admins.length === 0 ? (
            <div className="p-6 text-center text-muted-foreground text-sm border border-dashed border-border rounded-lg">
              ยังไม่มี admin สำหรับโรงเรียนนี้
            </div>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="text-xs font-semibold text-slate-500 uppercase tracking-wider border-b border-border">
                  <th className="text-left py-2 px-2">Admin</th>
                  <th className="text-left py-2 px-2">สถานะ</th>
                  <th className="text-right py-2 px-2">จัดการ</th>
                </tr>
              </thead>
              <tbody>
                {admins.map((a) => (
                  <tr key={a.id} className="border-b border-slate-200 dark:border-slate-800">
                    <td className="py-2 px-2">
                      <div className="font-medium">{a.full_name}</div>
                      <div className="text-xs text-muted-foreground">
                        {a.email} · {a.username}
                      </div>
                    </td>
                    <td className="py-2 px-2">
                      <span
                        className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium ${
                          a.is_active
                            ? "bg-emerald-100 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300"
                            : "bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300"
                        }`}
                      >
                        {a.is_active ? "ใช้งาน" : "ปิดใช้งาน"}
                      </span>
                    </td>
                    <td className="py-2 px-2 text-right">
                      <div className="inline-flex gap-1">
                        <button
                          type="button"
                          onClick={() => setResetTarget(a)}
                          disabled={busy}
                          title="รีเซ็ตรหัสผ่าน"
                          className="inline-flex items-center gap-1 px-2 py-1 text-xs rounded border border-border hover:bg-muted transition-colors disabled:opacity-50"
                        >
                          <KeyRound className="w-3 h-3" aria-hidden />
                          รีเซ็ตรหัส
                        </button>
                        <button
                          type="button"
                          onClick={() => setRemoveTarget(a)}
                          disabled={busy}
                          title="ลบสิทธิ์ admin (ลดบทบาทเป็น viewer)"
                          className="inline-flex items-center gap-1 px-2 py-1 text-xs rounded border border-rose-200 text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/40 transition-colors disabled:opacity-50"
                        >
                          <UserMinus className="w-3 h-3" aria-hidden />
                          ลบ admin
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}

          {error && <p className="text-sm text-rose-600">{error}</p>}

          {/* เพิ่ม admin */}
          {showAdd ? (
            <div className="border border-border rounded-lg p-4 space-y-3">
              <div className="flex items-center gap-2 text-sm font-semibold">
                <UserPlus className="w-4 h-4 text-indigo-600" aria-hidden />
                เพิ่ม admin โรงเรียน
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-muted-foreground mb-1">
                    ชื่อ-นามสกุล *
                  </label>
                  <Input
                    className={fieldCls}
                    value={adminName}
                    onChange={(e) => setAdminName(e.target.value)}
                    placeholder="เช่น สมชาย ใจดี"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-muted-foreground mb-1">
                    อีเมล *
                  </label>
                  <Input
                    className={fieldCls}
                    type="email"
                    value={adminEmail}
                    onChange={(e) => setAdminEmail(e.target.value)}
                    placeholder="admin@school.ac.th"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-muted-foreground mb-1">
                    Username
                  </label>
                  <Input
                    className={fieldCls}
                    value={adminUsername}
                    onChange={(e) => setAdminUsername(e.target.value)}
                    placeholder="เว้น = สร้างจากอีเมล"
                  />
                </div>
              </div>
              <div className="flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setShowAdd(false)}
                  className="px-3 py-1.5 text-sm rounded-md border border-border hover:bg-muted transition-colors"
                >
                  ยกเลิก
                </button>
                <button
                  type="button"
                  onClick={addAdmin}
                  disabled={busy}
                  className="inline-flex items-center gap-2 px-3 py-1.5 text-sm rounded-md bg-indigo-600 text-white hover:bg-indigo-700 transition-colors disabled:opacity-50"
                >
                  {busy && <Loader2 className="h-4 w-4 animate-spin" />}
                  สร้าง admin
                </button>
              </div>
            </div>
          ) : (
            <button
              type="button"
              onClick={() => setShowAdd(true)}
              className="inline-flex items-center gap-2 px-3 py-2 text-sm rounded-md border border-indigo-200 dark:border-indigo-800 text-indigo-600 dark:text-indigo-300 hover:bg-indigo-50 dark:hover:bg-indigo-950/40 transition-colors"
            >
              <UserPlus className="w-4 h-4" aria-hidden />
              เพิ่ม admin
            </button>
          )}
        </div>
      </ModalShell>

      {/* Confirm: ลบ admin (demote → viewer) */}
      {removeTarget && (
        <ConfirmDialog
          open={true}
          title={`ลบสิทธิ์ admin: ${removeTarget.full_name}`}
          description={`บัญชีจะถูกลดบทบาทเป็น viewer — ยังเข้าใช้งานระบบและผูกกับโรงเรียนอยู่ แต่ไม่มีสิทธิ์ admin อีก${admins.length === 1 ? " (นี่คือ admin คนสุดท้ายของโรงเรียน)" : ""}`}
          confirmLabel="ลบสิทธิ์ admin"
          tone="danger"
          loading={busy}
          onConfirm={() => removeAdmin(removeTarget)}
          onCancel={() => setRemoveTarget(null)}
        />
      )}

      {/* Confirm: รีเซ็ตรหัส */}
      {resetTarget && (
        <ConfirmDialog
          open={true}
          title={`รีเซ็ตรหัสผ่าน: ${resetTarget.full_name}`}
          description="ระบบจะสร้างรหัสผ่านชั่วคราวใหม่และแสดงครั้งเดียว — รหัสผ่านเดิมจะใช้ไม่ได้อีก"
          confirmLabel="รีเซ็ตรหัสผ่าน"
          loading={busy}
          onConfirm={() => resetPassword(resetTarget)}
          onCancel={() => setResetTarget(null)}
        />
      )}
    </>
  );
}

