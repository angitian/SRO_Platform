"use client";

// ตารางครูเวร — school-wide duty grid (port จาก prototype renderDutyView).
// Rows = วัน/ช่วงเวลา × จุดเวร; soft-delete ตาม PDPA.
import { useCallback, useEffect, useState } from "react";
import { Loader2, Plus, RefreshCw, Trash2 } from "lucide-react";
import { kruApi } from "@/lib/kru-api";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { TeacherRosterItem } from "@/types/staff-assignment";
import TeacherNameCombobox from "@/components/staff/TeacherNameCombobox";

interface DutyRow {
  id: string;
  teacher_name?: string | null;
  teacher_code?: string | null;
  location?: string | null;
  time_slot?: string | null;
  day?: number | null;
  duty_date?: string | null;
  notes?: string | null;
}

const DAY_LABELS: Record<number, string> = {
  1: "จันทร์", 2: "อังคาร", 3: "พุธ", 4: "พฤหัส", 5: "ศุกร์", 6: "เสาร์", 7: "อาทิตย์",
};

const norm = (s: string | null | undefined) => (s ?? "").trim().toLowerCase();

export default function DutyView({ academicYear, term, teachers = [] }: { academicYear: string; term: string; teachers?: TeacherRosterItem[] }) {
  const [items, setItems] = useState<DutyRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [form, setForm] = useState({ teacher_name: "", teacher_code: "", location: "", day: 1, time_slot: "", notes: "" });

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await kruApi.getStaffDuties({ academic_year: academicYear, term });
      setItems(res.data.items ?? []);
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? "โหลดตารางเวรไม่สำเร็จ");
    } finally {
      setLoading(false);
    }
  }, [academicYear, term]);

  useEffect(() => { load(); }, [load]);

  const clearAll = async () => {
    if (!confirm("ล้างข้อมูลเวร/หน้าที่ทั้งหมดของปี/เทอมนี้? (ลบแล้วต้องอัปโหลดใหม่)")) return;
    setError(null);
    try {
      await kruApi.clearStaffDuties({ academic_year: academicYear, term });
      load();
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? "เคลียร์ข้อมูลไม่สำเร็จ");
    }
  };

  const add = async () => {
    if (!form.teacher_name.trim() || !form.location.trim()) return;
    try {
      await kruApi.saveStaffDuty({
        academic_year: academicYear,
        term,
        duty: {
          teacher_code: form.teacher_code.trim() || null,
          teacher_name: form.teacher_name.trim(),
          location: form.location.trim(),
          day: form.day,
          time_slot: form.time_slot || null,
          notes: form.notes || null,
        },
      });
      setForm({ teacher_name: "", teacher_code: "", location: "", day: 1, time_slot: "", notes: "" });
      load();
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? "บันทึกเวรไม่สำเร็จ");
    }
  };

  const remove = async (id: string) => {
    try {
      await kruApi.deleteStaffDuty(id);
      load();
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? "ลบเวรไม่สำเร็จ");
    }
  };

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold">ตารางครูเวร</h2>
          <p className="text-xs text-muted-foreground">ปี {academicYear} · เทอม {term} — เวรยาม/เวรประจำวันของครูทั้งโรงเรียน</p>
        </div>
        <div className="ml-auto flex items-center gap-2">
          <Button variant="outline" size="sm" onClick={load} disabled={loading}>
            <RefreshCw className={loading ? "mr-1.5 h-4 w-4 animate-spin" : "mr-1.5 h-4 w-4"} /> รีเฟรช
          </Button>
          <Button variant="outline" size="sm" className="text-destructive hover:text-destructive" onClick={clearAll}>
            <Trash2 className="mr-1.5 h-4 w-4" /> เคลียร์ข้อมูล
          </Button>
          <Button variant="kru" size="sm" onClick={add}>
            <Plus className="mr-1.5 h-4 w-4" /> เพิ่มเวร
          </Button>
        </div>
      </div>

      {error && <div className="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">{error}</div>}

      {/* quick-add row */}
      <div className="flex flex-wrap items-center gap-2 rounded-md border p-3">
        <TeacherNameCombobox
          className="w-48"
          inputClassName="h-auto rounded-md border bg-transparent px-2 py-1.5 text-sm shadow-none"
          teachers={teachers}
          value={form.teacher_name}
          placeholder="ชื่อครู"
          allowNew={false}
          onChange={(v) => {
            const m = teachers.find((t) => norm(t.full_name) === norm(v));
            setForm({ ...form, teacher_name: v, teacher_code: m?.teacher_code ?? "" });
          }}
          onSelect={(t) => setForm({ ...form, teacher_name: t.full_name, teacher_code: t.teacher_code ?? "" })}
        />
        <input
          className="w-40 rounded-md border bg-transparent px-2 py-1.5 text-sm"
          placeholder="จุดเวร เช่น ประตูหน้า"
          value={form.location}
          onChange={(e) => setForm({ ...form, location: e.target.value })}
        />
        <select
          className="rounded-md border bg-transparent px-2 py-1.5 text-sm"
          value={form.day}
          onChange={(e) => setForm({ ...form, day: parseInt(e.target.value, 10) })}
        >
          {Object.entries(DAY_LABELS).map(([v, l]) => <option key={v} value={v}>{l}</option>)}
        </select>
        <input
          className="w-28 rounded-md border bg-transparent px-2 py-1.5 text-sm"
          placeholder="ช่วงเวลา"
          value={form.time_slot}
          onChange={(e) => setForm({ ...form, time_slot: e.target.value })}
        />
      </div>

      {loading ? (
        <div className="flex items-center justify-center py-16 text-sm text-muted-foreground">
          <Loader2 className="mr-2 h-4 w-4 animate-spin" /> กำลังโหลด...
        </div>
      ) : items.length === 0 ? (
        <div className="rounded-md border px-4 py-10 text-center text-sm text-muted-foreground">
          ยังไม่มีเวรในเทอมนี้ — เพิ่มจากแถวด้านบน หรือปุ่ม &quot;เวร&quot; ในแถวครูแต่ละคน
        </div>
      ) : (
        <div className="overflow-x-auto rounded-md border">
          <table className="w-full min-w-[760px] border-collapse text-sm">
            <thead>
              <tr className="border-b bg-muted/50 text-left text-xs text-muted-foreground">
                <th className="px-3 py-2 font-medium">วัน</th>
                <th className="px-3 py-2 font-medium">ครู</th>
                <th className="px-3 py-2 font-medium">จุดเวร</th>
                <th className="px-3 py-2 font-medium">ช่วงเวลา</th>
                <th className="px-3 py-2 font-medium">หมายเหตุ</th>
                <th className="w-10 px-1 py-2" />
              </tr>
            </thead>
            <tbody>
              {items.map((d) => (
                <tr key={d.id} className="border-b last:border-0">
                  <td className="px-3 py-2">
                    <Badge variant="outline">{DAY_LABELS[d.day ?? 0] ?? d.duty_date ?? "—"}</Badge>
                  </td>
                  <td className="px-3 py-2">
                    {d.teacher_name ?? "—"}
                    {d.teacher_code && <span className="ml-1 font-mono text-xs text-muted-foreground">{d.teacher_code}</span>}
                  </td>
                  <td className="px-3 py-2">{d.location ?? "—"}</td>
                  <td className="px-3 py-2 text-muted-foreground">{d.time_slot ?? "—"}</td>
                  <td className="px-3 py-2 text-muted-foreground">{d.notes ?? ""}</td>
                  <td className="px-1 py-2">
                    <Button variant="ghost" size="sm" className="h-7 w-7 p-0" onClick={() => remove(d.id)}>
                      <Trash2 className="h-3.5 w-3.5 text-muted-foreground hover:text-destructive" />
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
