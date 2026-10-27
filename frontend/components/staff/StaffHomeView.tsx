"use client";

// หน้าแรกของ Staff Studio — port จาก prototype renderHome (app.js:391-535):
// การ์ด 7 ตัว (2 กลุ่ม) + การ์ดสร้างภาคเรียนใหม่/โคลนเทอม + bootstrap panel
// นำเข้าข้อมูลเริ่มต้นจาก 2 ไฟล์ (ภาระงาน + คาบพิเศษ).
import { useRef, useState } from "react";
import Link from "next/link";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import TermCloneModal from "@/components/staff/TermCloneModal";
import { kruApi } from "@/lib/kru-api";
import { parseSheetAoa, parseStaffTsv } from "@/lib/staff-tsv";
import { StaffGridRow } from "@/types/staff-assignment";
import { parseActivityAoa, parseActivityCsv, ActivityImportRow } from "@/lib/staff-activities-parse";
import type { StaffView } from "@/components/staff/StaffStudioShell";

const CARDS: Array<{
  view?: StaffView; href?: string; icon: string; title: string; desc: string;
}> = [
  { view: "rooms", icon: "🚪", title: "ทะเบียนห้องเรียน", desc: "ห้องเรียน · ห้องปฏิบัติการ · ห้องพิเศษ ทั้งโรงเรียน" },
  { view: "subjects", icon: "📖", title: "คลังวิชาเรียน", desc: "วิชา × กลุ่มสาระ × ระดับชั้น" },
  { view: "activities", icon: "🎯", title: "กิจกรรมพิเศษ & คาบล็อก", desc: "ลูกเสือ / ชุมนุม / โฮมรูม ตรึงคาบ" },
  { view: "roster", icon: "👤", title: "ทะเบียนครู & บทบาท", desc: "ครูทั้งโรงเรียน + ห้องประจำชั้น" },
  { view: "grid", icon: "▦", title: "ตารางภาระงานสอน", desc: "วาง/อัปโหลด Excel + Lens View" },
  { view: "duty", icon: "📌", title: "ตารางครูเวร", desc: "นำเข้าเวรประจำวัน + กระดานรายสัปดาห์" },
  { view: "history", icon: "🕘", title: "ประวัติเวอร์ชัน", desc: "snapshot รายเทอม + โคลนเทอม" },
  { view: "pending_subjects", icon: "🔎", title: "วิชารอตรวจ", desc: "วิชาที่สร้างอัตโนมัติ — กรอกรายละเอียด + ยืนยัน" },
];

export default function StaffHomeView({
  academicYear, term, onNavigate, onImported,
}: {
  academicYear: string;
  term: string;
  onNavigate: (v: StaffView) => void;
  /** เรียกหลัง import สำเร็จ — container reload roster/terms */
  onImported?: () => void;
}) {
  const [cloneOpen, setCloneOpen] = useState(false);
  const [staffRows, setStaffRows] = useState<StaffGridRow[] | null>(null);
  const [actRows, setActRows] = useState<ActivityImportRow[] | null>(null);
  const [working, setWorking] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);
  const [rowErrors, setRowErrors] = useState<string[]>([]);
  const staffInput = useRef<HTMLInputElement>(null);
  const actInput = useRef<HTMLInputElement>(null);

  const card = (c: (typeof CARDS)[number]) => {
    const inner = (
      <>
        <span className="text-2xl" aria-hidden>{c.icon}</span>
        <span className="font-medium">{c.title}</span>
        <span className="text-xs text-muted-foreground">{c.desc}</span>
      </>
    );
    const cls =
      "flex flex-col gap-1 rounded-lg border bg-card p-4 text-left shadow-sm transition hover:border-primary/50 hover:shadow";
    return c.href ? (
      <Link key={c.title} href={c.href} className={cls}>{inner}</Link>
    ) : (
      <button key={c.title} onClick={() => c.view && onNavigate(c.view)} className={cls}>{inner}</button>
    );
  };

  async function readStaffFile(file: File) {
    const buf = await file.arrayBuffer();
    if (/\.(csv|tsv|txt)$/i.test(file.name)) {
      setStaffRows(parseStaffTsv(new TextDecoder("utf-8").decode(buf)));
    } else {
      const XLSX = await import("xlsx");
      const wb = XLSX.read(buf, { type: "array" });
      const ws = wb.Sheets[wb.SheetNames[0] ?? ""];
      const aoa = (ws ? XLSX.utils.sheet_to_json(ws, { header: 1 }) : []) as unknown[][];
      setStaffRows(parseSheetAoa(aoa));
    }
  }

  async function readActFile(file: File) {
    const buf = await file.arrayBuffer();
    if (/\.(csv|tsv|txt)$/i.test(file.name)) {
      setActRows(parseActivityCsv(new TextDecoder("utf-8").decode(buf)));
    } else {
      const XLSX = await import("xlsx");
      const wb = XLSX.read(buf, { type: "array" });
      const ws = wb.Sheets[wb.SheetNames[0] ?? ""];
      const aoa = (ws ? XLSX.utils.sheet_to_json(ws, { header: 1 }) : []) as unknown[][];
      setActRows(parseActivityAoa(aoa));
    }
  }

  async function importAll() {
    setWorking(true); setError(null); setDone(null); setRowErrors([]);
    try {
      let msg = "";
      const errs: string[] = [];
      if (staffRows?.length) {
        const res = await kruApi.saveStaffBatch({
          academic_year: academicYear, term,
          rows: staffRows as unknown as Array<Record<string, unknown>>,
        });
        const d = res.data ?? {};
        const errsArr = (d.errors ?? []) as Array<{ row?: number; message?: string }>;
        errs.push(...errsArr.map((e) => `ภาระงาน แถว ${e.row ?? "?"}: ${e.message ?? "ผิดพลาด"}`));
        msg += `ภาระงาน: บันทึก ${d.saved_assignments ?? 0} แถว${errsArr.length ? ` (ผิดพลาด ${errsArr.length})` : ""}`;
      }
      if (actRows?.length) {
        let ok = 0;
        for (const a of actRows) {
          try {
            await kruApi.saveStaffActivity({
              academic_year: academicYear, term,
              activity: { name: a.name, band: a.band ?? null, day: a.day ?? null, periods: a.periods ?? null },
            });
            ok++;
          } catch (e: any) {
            errs.push(`กิจกรรม "${a.name}": ${e?.response?.data?.detail ?? "ผิดพลาด"}`);
          }
        }
        msg += `${msg ? " · " : ""}กิจกรรม: บันทึก ${ok} แถว`;
      }
      setRowErrors(errs);
      setDone(msg || "ไม่มีข้อมูลให้นำเข้า");
      onImported?.();
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? "นำเข้าไม่สำเร็จ");
    } finally {
      setWorking(false);
    }
  }

  const fileRow = (
    kind: "staff" | "act", icon: string, title: string, desc: string,
    rows: unknown[] | null, input: React.RefObject<HTMLInputElement>,
  ) => (
    <div className="flex flex-wrap items-center gap-2 rounded-md border px-3 py-2 text-xs">
      <span className="text-base">{icon}</span>
      <div className="min-w-0">
        <div className="font-medium">{title}</div>
        <div className="text-muted-foreground">{desc}</div>
      </div>
      {rows && <Badge variant="secondary">✓ {rows.length} แถว</Badge>}
      <Button variant="outline" size="sm" className="ml-auto h-7 px-2 text-xs" onClick={() => input.current?.click()}>
        {rows ? "เปลี่ยนไฟล์" : "เลือกไฟล์"}
      </Button>
      <input
        ref={input} type="file" accept=".xlsx,.xls,.csv,.tsv,.txt" className="hidden"
        onChange={async (e) => {
          const f = e.target.files?.[0];
          e.target.value = "";
          if (!f) return;
          try {
            if (kind === "staff") await readStaffFile(f); else await readActFile(f);
          } catch {
            setError("อ่านไฟล์ไม่สำเร็จ — ตรวจรูปแบบไฟล์");
          }
        }}
      />
    </div>
  );

  return (
    <div className="mx-auto max-w-4xl space-y-5">
      <div>
        <h1 className="text-xl font-semibold">Kru Studio — ฐานข้อมูลโรงเรียน &amp; ภาระงาน</h1>
        <p className="text-sm text-muted-foreground">
          ข้อมูลตั้งต้นที่ใช้ร่วมกับการจัดตารางสอนและฟังก์ชันอื่น ๆ ของแอป
        </p>
      </div>

      <p className="text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">📂 ฐานข้อมูลโรงเรียน</p>
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">{CARDS.slice(0, 3).map(card)}</div>

      <p className="text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
        👥 จัดสรรบุคลากร &amp; ภาระงาน (เทอม {term}/{academicYear})
      </p>
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">{CARDS.slice(3).map(card)}</div>

      {/* term setup card */}
      <div className="rounded-lg border border-violet-200 bg-gradient-to-r from-violet-50 via-white to-white p-4 dark:from-violet-950/20 dark:via-card dark:to-card">
        <div className="flex items-start gap-3">
          <span className="grid h-10 w-10 shrink-0 place-items-center rounded-lg bg-violet-100 text-xl dark:bg-violet-900/40">📅</span>
          <div className="min-w-0">
            <div className="text-sm font-semibold">สร้างภาคเรียนใหม่ / โคลนเทอมเดิม</div>
            <div className="text-xs text-muted-foreground">
              เตรียมข้อมูลสำหรับภาคเรียนใหม่โดยการโคลนจากเทอมก่อนหน้า หรือสร้างเทอมเปล่าเพื่อนำเข้าข้อมูลชุดใหม่
            </div>
          </div>
        </div>
        <div className="mt-3 flex flex-wrap items-center gap-2">
          <Badge variant="secondary">ภาคเรียนปัจจุบัน: ปีการศึกษา {academicYear} / เทอม {term}</Badge>
          <Button variant="kru" size="sm" className="ml-auto" onClick={() => setCloneOpen(true)}>
            ＋ สร้างภาคเรียนใหม่ / โคลนเทอมเดิม ⧉
          </Button>
        </div>
      </div>

      {/* bootstrap panel — นำเข้าข้อมูลเริ่มต้น จาก 2 ไฟล์ */}
      <div className="rounded-md border p-4">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-base">🚀</span>
          <strong className="text-sm">นำเข้าข้อมูลเริ่มต้น (จาก 2 ไฟล์)</strong>
          <span className="text-xs text-muted-foreground">
            อัปโหลดทั้งสองไฟล์พร้อมกัน — ระบบจะสร้าง ครู/ห้อง/วิชา/ตารางสอน + กิจกรรมพิเศษ อัตโนมัติ
          </span>
        </div>
        <div className="mt-3 space-y-2">
          {fileRow("staff", "📄", "ไฟล์ภาระงาน", "ครู · ห้อง · วิชา · ตารางสอน (บันทึกเต็มรูปแบบ)", staffRows, staffInput)}
          {fileRow("act", "🎯", "ไฟล์คาบพิเศษ", "ลูกเสือ/ชุมนุม/โฮมรูม ตรึงคาบ (✨ auto)", actRows, actInput)}
        </div>
        {error && <div className="mt-2 rounded border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-800">{error}</div>}
        {rowErrors.length > 0 && (
          <div className="mt-2 rounded border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">
            <div className="font-medium">แถวที่นำเข้าไม่สำเร็จ ({rowErrors.length}):</div>
            <ul className="mt-1 max-h-32 list-disc space-y-0.5 overflow-y-auto pl-4">
              {rowErrors.map((e, i) => <li key={i}>{e}</li>)}
            </ul>
          </div>
        )}
        {done && (
          <div className="mt-2 rounded border border-green-200 bg-green-50 px-3 py-2 text-xs text-green-800">
            ✓ {done} —{" "}
            <button className="underline" onClick={() => onNavigate("rooms")}>ห้องเรียน</button> ·{" "}
            <button className="underline" onClick={() => onNavigate("activities")}>กิจกรรมพิเศษ</button> ·{" "}
            <button className="underline" onClick={() => onNavigate("grid")}>ตารางภาระงาน</button>
          </div>
        )}
        <div className="mt-3 flex justify-end">
          <Button variant="kru" size="sm" disabled={working || (!staffRows?.length && !actRows?.length)} onClick={importAll}>
            {working ? "กำลังนำเข้า…" : "🚀 นำเข้าทั้งสองไฟล์"}
          </Button>
        </div>
      </div>

      <TermCloneModal open={cloneOpen} onClose={() => setCloneOpen(false)} onCloned={() => setCloneOpen(false)} />
    </div>
  );
}
