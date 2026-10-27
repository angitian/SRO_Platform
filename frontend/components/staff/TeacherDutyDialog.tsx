"use client";

// TeacherDutyDialog — จัดการเวรครู 1 คน ต่อ (ปี, เทอม).
// วิดเจ็ตครูเวรจาก prototype kru-staff (renderTeacherDutyWidget) ยกมาเป็น
// dialog จริงต่อ backend /staff/duties — soft-delete ตาม PDPA.
import { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Loader2,
  Plus,
  ShieldCheck,
  Trash2,
} from "lucide-react";
import { kruApi } from "@/lib/kru-api";
import { TeacherDuty, TeacherRosterItem } from "@/types/staff-assignment";
import {
  Drawer,
  DrawerBody,
  DrawerContent,
  DrawerDescription,
  DrawerFooter,
  DrawerHeader,
  DrawerTitle,
} from "@/components/ui/drawer";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";

const TIME_SLOTS = ["เช้า", "กลางวัน", "เย็น"] as const;
const DAYS = ["จันทร์", "อังคาร", "พุธ", "พฤหัสบดี", "ศุกร์", "เสาร์", "อาทิตย์"];
const DAY_LABEL = (d?: number | null) => (d && d >= 1 && d <= 7 ? DAYS[d - 1] : null);

interface TeacherDutyDialogProps {
  open: boolean;
  onClose: () => void;
  academicYear: string;
  term: string;
  teacher: TeacherRosterItem | null;
}

export default function TeacherDutyDialog({
  open,
  onClose,
  academicYear,
  term,
  teacher,
}: TeacherDutyDialogProps) {
  const [items, setItems] = useState<TeacherDuty[]>([]);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);
  const [pendingDeleteId, setPendingDeleteId] = useState<string | null>(null);

  // add-form state (แถวใหม่)
  const [location, setLocation] = useState("");
  const [timeSlot, setTimeSlot] = useState<string>("เช้า");
  const [dutyDate, setDutyDate] = useState("");
  const [notes, setNotes] = useState("");

  const load = useCallback(async () => {
    if (!teacher) return;
    setLoading(true);
    setError(null);
    try {
      const res = await kruApi.getStaffDuties({ academic_year: academicYear, term });
      const all = (res.data?.items ?? []) as TeacherDuty[];
      setItems(all.filter((d) => d.teacher_id === teacher.id));
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? "โหลดตารางเวรไม่สำเร็จ");
    } finally {
      setLoading(false);
    }
  }, [teacher, academicYear, term]);

  useEffect(() => {
    if (!open) return;
    setItems([]);
    setError(null);
    setDone(null);
    setPendingDeleteId(null);
    setLocation("");
    setTimeSlot("เช้า");
    setDutyDate("");
    setNotes("");
    void load();
  }, [open, load]);

  const add = async () => {
    if (!teacher) return;
    setSaving(true);
    setError(null);
    setDone(null);
    try {
      await kruApi.saveStaffDuty({
        academic_year: academicYear,
        term,
        duty: {
          teacher_code: teacher.teacher_code ?? null,
          teacher_name: teacher.full_name,
          location: location || null,
          time_slot: timeSlot || null,
          duty_date: dutyDate || null,
          notes: notes || null,
        },
      });
      setDone("เพิ่มเวรเรียบร้อย");
      setLocation("");
      setDutyDate("");
      setNotes("");
      await load();
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? "บันทึกเวรไม่สำเร็จ");
    } finally {
      setSaving(false);
    }
  };

  const remove = async (id: string) => {
    setPendingDeleteId(null);
    try {
      await kruApi.deleteStaffDuty(id);
      setItems((prev) => prev.filter((d) => d.id !== id));
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? "ลบเวรไม่สำเร็จ");
    }
  };

  if (!teacher) return null;

  return (
    <Drawer open={open} onOpenChange={(v) => !v && onClose()}>
      <DrawerContent className="sm:max-w-lg">
        <DrawerHeader>
          <DrawerTitle className="flex items-center gap-2 text-base">
            <ShieldCheck className="h-4 w-4" />
            ตารางเวร — {teacher.title ? `${teacher.title} ` : ""}
            {teacher.full_name}
            <Badge variant="secondary">{teacher.teacher_code ?? "ไม่มีรหัส"}</Badge>
          </DrawerTitle>
          <DrawerDescription>
            เวรครูของเทอม {term}/{academicYear} · ลบ = ปิดใช้งาน (เก็บประวัติตาม PDPA)
          </DrawerDescription>
        </DrawerHeader>

        <DrawerBody className="space-y-3">
          {/* รายการเวรปัจจุบัน */}
          {loading ? (
            <div className="py-6 text-center text-sm text-muted-foreground">
              <Loader2 className="mr-2 inline h-4 w-4 animate-spin" /> กำลังโหลด...
            </div>
          ) : items.length === 0 ? (
            <div className="rounded-md border border-dashed px-4 py-6 text-center text-sm text-muted-foreground">
              ยังไม่มีเวรในเทอมนี้ — เพิ่มด้านล่าง
            </div>
          ) : (
            <div className="space-y-2">
              {items.map((d) => (
                <div
                  key={d.id}
                  className="flex items-center gap-2 rounded-md border bg-muted/20 px-3 py-2 text-sm"
                >
                  <Badge variant="outline" className="shrink-0">
                    {DAY_LABEL(d.day) ?? d.duty_date ?? "—"}
                  </Badge>
                  <Badge variant="secondary" className="shrink-0">
                    {d.time_slot ?? "—"}
                  </Badge>
                  <span className="min-w-0 flex-1 truncate">
                    {d.location ?? "—"}
                    {d.notes ? (
                      <span className="ml-1 text-xs text-muted-foreground">
                        ({d.notes})
                      </span>
                    ) : null}
                  </span>
                  <Button
                    variant={pendingDeleteId === d.id ? "destructive" : "ghost"}
                    size="sm"
                    className="h-7 w-7 shrink-0 p-0"
                    title={pendingDeleteId === d.id ? "ยืนยันลบ?" : "ลบเวร"}
                    onClick={() =>
                      pendingDeleteId === d.id
                        ? void remove(d.id)
                        : setPendingDeleteId(d.id)
                    }
                    onBlur={() => setPendingDeleteId(null)}
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </Button>
                </div>
              ))}
            </div>
          )}

          {/* ฟอร์มเพิ่มเวร */}
          <div className="space-y-2 rounded-md border bg-muted/10 p-3">
            <div className="text-xs font-medium text-muted-foreground">เพิ่มเวร</div>
            <div className="grid grid-cols-2 gap-2">
              <Input
                value={location}
                placeholder="จุดเวร เช่น ประตูหน้า"
                onChange={(e) => setLocation(e.target.value)}
              />
              <select
                className="rounded-md border bg-transparent px-2 py-1.5 text-sm"
                value={timeSlot}
                onChange={(e) => setTimeSlot(e.target.value)}
              >
                {TIME_SLOTS.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
              <Input
                value={dutyDate}
                placeholder="วัน เช่น จันทร์ หรือ 2025-08-04"
                onChange={(e) => setDutyDate(e.target.value)}
              />
              <Input
                value={notes}
                placeholder="หมายเหตุ (ไม่บังคับ)"
                onChange={(e) => setNotes(e.target.value)}
              />
            </div>
            <Button
              variant="outline"
              size="sm"
              className="w-full border-dashed"
              onClick={add}
              disabled={saving || (!location.trim() && !dutyDate.trim())}
            >
              {saving ? (
                <Loader2 className="mr-1.5 h-4 w-4 animate-spin" />
              ) : (
                <Plus className="mr-1.5 h-4 w-4" />
              )}
              เพิ่มเวร
            </Button>
          </div>

          {error && (
            <div className="flex items-center gap-2 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">
              <AlertTriangle className="h-4 w-4" /> {error}
            </div>
          )}
          {done && (
            <div className="flex items-center gap-2 rounded-md border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-800">
              <CheckCircle2 className="h-4 w-4" /> {done}
            </div>
          )}
        </DrawerBody>

        <DrawerFooter>
          <Button variant="outline" onClick={onClose}>
            ปิด
          </Button>
        </DrawerFooter>
      </DrawerContent>
    </Drawer>
  );
}
