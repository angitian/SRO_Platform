"use client";

// FeaturePermissionPanel — จัดการสิทธิ์ฟีเจอร์รายระดับ (ADR-0021)
//
//  โหมด Global : matrix feature × role — admin แก้ได้ (school_admin อ่านได้อย่างเดียว)
//  โหมด School : tri-state inherit/allow/deny — admin เลือกโรงเรียนได้,
//                school_admin แก้เฉพาะโรงเรียนตัวเอง (backend บังคับ ADR-0009)
//
// เซลล์ที่แก้ จะบันทึกทีละแถว (feature) — ส่งเฉพาะเซลล์ที่เปลี่ยน; backend
// upsert/delete ตามค่า (null = inherit/reset) — แสดง effective เสมอ
// (school → global → default เหมือน backend resolver)
import { Fragment, useCallback, useEffect, useMemo, useState } from "react";
import { AlertTriangle, CheckCircle2, Loader2, RefreshCw, Save } from "lucide-react";
import { postgresApi } from "@/lib/api";
import { useAuthStore } from "@/lib/store/auth-store";
import { cn } from "@/lib/utils";
import {
  CATEGORY_LABELS_PERM,
  cycleSchoolCell,
  FeaturePermissionRow,
  PermissionMatrix,
  schoolCellView,
  SchoolCellState,
  TIER_LABELS_PERM,
} from "@/types/feature-permission";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";

type ViewMode = "global" | "school";

interface SchoolOption {
  id: string;
  name: string;
  code: string;
}

// changed cells per feature: role → allowed (null = inherit/reset)
type Draft = Record<string, Record<string, boolean | null>>;

const ROLE_LABELS: Record<string, string> = {
  school_admin: "ผู้ดูแลโรงเรียน",
  teacher: "ครูผู้สอน",
  viewer: "ผู้ชม",
  mep_head: "หัวหน้า MEP",
  academic_head: "หัวหน้าวิชาการ",
  director: "ผู้อำนวยการ",
};

export function FeaturePermissionPanel() {
  const userRole = useAuthStore((s) => s.user?.role);
  const isAdmin = userRole === "admin";
  const [viewMode, setViewMode] = useState<ViewMode>("global");
  const [matrix, setMatrix] = useState<PermissionMatrix | null>(null);
  const [schools, setSchools] = useState<SchoolOption[]>([]);
  const [schoolId, setSchoolId] = useState<string>("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState<string | null>(null); // feature_key
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [drafts, setDrafts] = useState<Draft>({});

  const load = useCallback(async (mode: ViewMode, sid: string) => {
    setLoading(true);
    setError(null);
    try {
      // school_admin: ไม่ส่ง school_id → backend บังคับโรงเรียนตัวเอง (ADR-0009)
      const params = mode === "school" && isAdmin && sid ? { school_id: sid } : {};
      const res = await postgresApi.get("/permissions/matrix", { params });
      setMatrix(res.data);
      setDrafts({});
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? "โหลดเมทริกซ์สิทธิ์ไม่สำเร็จ");
    } finally {
      setLoading(false);
    }
  }, [isAdmin]);

  useEffect(() => {
    postgresApi
      .get("/admin/schools")
      .then((res) => {
        const list: SchoolOption[] = (res.data ?? []).map((s: SchoolOption) => s);
        setSchools(list);
        const first = list[0];
        if (list.length > 0 && first && !schoolId) setSchoolId(first.id);
      })
      .catch(() => setSchools([]));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (viewMode === "school" && !schoolId && schools.length > 0) return;
    load(viewMode, schoolId);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [viewMode, schoolId]);

  const grouped = useMemo<Array<[string, FeaturePermissionRow[]]>>(() => {
    if (!matrix) return [];
    const map = new Map<string, FeaturePermissionRow[]>();
    for (const f of matrix.features) {
      const cat = CATEGORY_LABELS_PERM[f.category] ?? f.category;
      map.set(cat, [...(map.get(cat) ?? []), f]);
    }
    return [...map.entries()];
  }, [matrix]);

  const effectiveOf = (featureKey: string, role: string) => {
    const row = matrix?.features.find((f) => f.feature_key === featureKey);
    const cell = row?.cells.find((c) => c.role === role);
    if (!cell) return false;
    const draftVal = drafts[featureKey]?.[role];
    if (draftVal !== undefined) {
      return viewMode === "global" ? draftVal : draftVal ?? schoolCellView(cell).effective;
    }
    return cell.effective;
  };

  const setCell = (featureKey: string, role: string, value: boolean | null) => {
    setDrafts((prev) => {
      const next = { ...prev };
      next[featureKey] = { ...(next[featureKey] ?? {}), [role]: value };
      return next;
    });
  };

  const resetFeature = (featureKey: string) => {
    // ลบ draft ของแถวนี้ (แสดงค่า effective เดิม) — ยังไม่ส่ง backend
    setDrafts((prev) => {
      const next = { ...prev };
      delete next[featureKey];
      return next;
    });
  };

  const save = async (featureKey: string) => {
    const draft = drafts[featureKey];
    if (!draft || Object.keys(draft).length === 0) return;
    setSaving(featureKey);
    setError(null);
    setNotice(null);
    const rules = Object.entries(draft).map(([role, allowed]) => ({ role, allowed }));
    try {
      if (viewMode === "global") {
        await postgresApi.put("/permissions/global", { feature_key: featureKey, rules });
      } else {
        await postgresApi.put("/permissions/school", {
          school_id: schoolId,
          feature_key: featureKey,
          rules,
        });
      }
      setNotice(`บันทึกสิทธิ์ "${featureKey}" เรียบร้อย`);
      setDrafts((prev) => {
        const next = { ...prev };
        delete next[featureKey];
        return next;
      });
      await load(viewMode, schoolId);
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? "บันทึกไม่สำเร็จ");
    } finally {
      setSaving(null);
    }
  };

  const cellButton = (featureKey: string, role: string) => {
    const row = matrix?.features.find((f) => f.feature_key === featureKey);
    const cell = row?.cells.find((c) => c.role === role);
    if (!cell) return null;
    const draftVal = drafts[featureKey]?.[role];
    const isDirty = draftVal !== undefined;
    const effective = effectiveOf(featureKey, role);

    if (viewMode === "global") {
      const checked = draftVal !== undefined ? draftVal : cell.effective;
      const readOnly = !isAdmin; // school_admin แก้ global ไม่ได้
      return (
        <button
          type="button"
          disabled={readOnly}
          onClick={() => setCell(featureKey, role, !checked)}
          title={readOnly ? "เฉพาะ admin แก้ค่า global ได้" : "อนุญาต/ห้าม (ส่งค่า explicit)"}
          className={cn(
            "flex h-6 w-6 items-center justify-center rounded border text-xs",
            checked ? "border-emerald-300 bg-emerald-100 text-emerald-700" : "border-input bg-transparent text-muted-foreground",
            isDirty && "ring-2 ring-amber-400",
            readOnly && "cursor-not-allowed opacity-60"
          )}
        >
          {checked ? "✓" : ""}
        </button>
      );
    }

    // school mode — tri-state cycle
    const state: SchoolCellState = draftVal !== undefined
      ? draftVal === null ? "inherit" : draftVal ? "allow" : "deny"
      : schoolCellView(cell).state;
    const label = state === "allow" ? "อนุญาต" : state === "deny" ? "ห้าม" : "ใช้ค่าเริ่มต้น";
    const cls =
      state === "allow"
        ? "border-emerald-300 bg-emerald-50 text-emerald-700"
        : state === "deny"
          ? "border-red-300 bg-red-50 text-red-700"
          : "border-input bg-muted/40 text-muted-foreground";
    const nextState = cycleSchoolCell(state);
    const nextVal = nextState === "inherit" ? null : nextState === "allow";
    return (
      <button
        type="button"
        onClick={() => setCell(featureKey, role, nextVal)}
        title={`คลิกเพื่อสลับ: ${label} → ถัดไป (effective: ${effective ? "อนุญาต" : "ห้าม"})`}
        className={cn("flex w-full items-center justify-center gap-1 rounded border px-1.5 py-1 text-[11px]", cls, isDirty && "ring-2 ring-amber-400")}
      >
        <span className={cn("h-1.5 w-1.5 rounded-full", effective ? "bg-emerald-500" : "bg-red-500")} />
        {label}
      </button>
    );
  };

  return (
    <div className="space-y-4">
      {/* toolbar */}
      <div className="flex flex-wrap items-center gap-2">
        <div className="flex rounded-md border">
          {(["global", "school"] as ViewMode[]).map((m) => (
            <button
              key={m}
              onClick={() => setViewMode(m)}
              className={cn(
                "rounded-md px-3 py-1.5 text-xs font-medium",
                viewMode === m ? "bg-indigo-600 text-white" : "text-muted-foreground hover:bg-accent"
              )}
            >
              {m === "global" ? "ค่าเริ่มต้นทั้งระบบ (Global)" : "รายโรงเรียน (Override)"}
            </button>
          ))}
        </div>
        {viewMode === "school" && isAdmin && (
          <select
            className="rounded-md border bg-transparent px-2 py-1.5 text-sm"
            value={schoolId}
            onChange={(e) => setSchoolId(e.target.value)}
          >
            {schools.map((s) => (
              <option key={s.id} value={s.id}>
                {s.name} ({s.code})
              </option>
            ))}
          </select>
        )}
        {viewMode === "school" && !isAdmin && (
          <span className="text-xs text-muted-foreground">
            แก้ไขเฉพาะโรงเรียนของคุณ (school_admin)
          </span>
        )}
        <Button variant="outline" size="sm" onClick={() => load(viewMode, schoolId)}>
          <RefreshCw className="mr-1.5 h-3.5 w-3.5" /> รีเฟรช
        </Button>
      </div>

      <p className="text-xs text-muted-foreground">
        ลำดับการบังคับใช้: <b>รายโรงเรียน → Global → ค่าเริ่มต้น</b> — การแก้มีผลทั้ง UI (คลังแอป) และ backend
        (endpoint ของฟีเจอร์ที่ผูก registry) · <b>admin</b> (superuser) เข้าได้ทุกฟีเจอร์เสมอ
      </p>

      {notice && (
        <div className="flex items-center gap-2 rounded-md border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-800">
          <CheckCircle2 className="h-4 w-4" /> {notice}
        </div>
      )}
      {error && (
        <div className="flex items-center gap-2 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">
          <AlertTriangle className="h-4 w-4" /> {error}
        </div>
      )}

      {loading ? (
        <div className="flex items-center justify-center py-16 text-sm text-muted-foreground">
          <Loader2 className="mr-2 h-4 w-4 animate-spin" /> กำลังโหลดเมทริกซ์สิทธิ์...
        </div>
      ) : (
        <div className="overflow-x-auto rounded-md border">
          <table className="w-full min-w-[900px] text-sm">
            <thead>
              <tr className="border-b bg-muted/50 text-left text-xs text-muted-foreground">
                <th className="px-3 py-2 font-medium">ฟีเจอร์</th>
                {(matrix?.roles ?? []).map((role) => (
                  <th key={role} className="px-2 py-2 text-center font-medium">
                    {ROLE_LABELS[role] ?? role}
                  </th>
                ))}
                <th className="px-3 py-2 text-center font-medium">
                  admin <Badge variant="secondary" className="ml-1">เสมอ</Badge>
                </th>
                <th className="px-3 py-2 text-right font-medium">จัดการ</th>
              </tr>
            </thead>
            <tbody>
              {grouped.map(([category, features]) => (
                <Fragment key={category}>
                  <tr className="border-b bg-muted/30">
                    <td colSpan={(matrix?.roles.length ?? 0) + 3} className="px-3 py-1.5 text-xs font-semibold text-muted-foreground">
                      {category}
                    </td>
                  </tr>
                  {features.map((f) => {
                    const featureDraft = drafts[f.feature_key];
                    const hasDraft = !!featureDraft && Object.keys(featureDraft).length > 0;
                    return (
                      <tr key={f.feature_key} className={cn("border-b last:border-0", hasDraft && "bg-amber-50/50")}>
                        <td className="px-3 py-2">
                          <div className="font-medium">{f.name}</div>
                          <div className="text-[11px] text-muted-foreground">
                            {f.feature_key} · <Badge variant="secondary">{TIER_LABELS_PERM[f.tier]}</Badge>
                          </div>
                        </td>
                        {(matrix?.roles ?? []).map((role) => (
                          <td key={role} className="px-2 py-2 text-center">
                            {cellButton(f.feature_key, role)}
                          </td>
                        ))}
                        <td className="px-2 py-2 text-center text-muted-foreground">✓</td>
                        <td className="px-3 py-2 text-right">
                          <div className="flex items-center justify-end gap-1">
                            <Button
                              variant="ghost"
                              size="sm"
                              className="h-7 px-2 text-xs"
                              onClick={() => resetFeature(f.feature_key)}
                              disabled={!hasDraft}
                              title="ล้างการแก้ไขแถวนี้ (ยังไม่ส่ง)"
                            >
                              ล้าง
                            </Button>
                            <Button
                              variant="kru"
                              size="sm"
                              className="h-7 px-2 text-xs"
                              onClick={() => save(f.feature_key)}
                              disabled={!hasDraft || saving === f.feature_key}
                            >
                              {saving === f.feature_key ? (
                                <Loader2 className="mr-1 h-3 w-3 animate-spin" />
                              ) : (
                                <Save className="mr-1 h-3 w-3" />
                              )}
                              บันทึก
                            </Button>
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </Fragment>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
