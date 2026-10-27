"use client";

// หน้าแรกของ Staff Studio — port จาก prototype renderHome (app.js:391-535):
// การ์ด 7 ตัว (2 กลุ่ม) + การ์ดสร้างภาคเรียนใหม่/โคลนเทอม + CTA เดียวเปิด
// BootstrapImportModal (นำเข้าข้อมูลเริ่มต้น 3 ไฟล์ — ภาระงาน/คาบพิเศษ/ครูเวร).
import { useState } from "react";
import Link from "next/link";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import TermCloneModal from "@/components/staff/TermCloneModal";
import BootstrapImportModal, { type BootstrapImportResult } from "@/components/staff/BootstrapImportModal";
import type { DutyRosterTeacher } from "@/lib/staff-duty-parse";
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
  academicYear, term, roster, onNavigate, onImported,
}: {
  academicYear: string;
  term: string;
  /** master roster — forwarded to the import modal for duty validation */
  roster: DutyRosterTeacher[];
  onNavigate: (v: StaffView) => void;
  /** เรียกหลัง import สำเร็จ — container สลับ scope ไปเทอมปลายทาง + reload */
  onImported?: (result: BootstrapImportResult) => void;
}) {
  const [cloneOpen, setCloneOpen] = useState(false);
  const [importOpen, setImportOpen] = useState(false);
  const [doneSummary, setDoneSummary] = useState<string | null>(null);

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

      {/* bootstrap CTA — นำเข้าข้อมูลเริ่มต้น 3 ไฟล์ (modal) */}
      <div className="rounded-md border p-4">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-base">🚀</span>
          <strong className="text-sm">นำเข้าข้อมูลเริ่มต้น (3 ไฟล์)</strong>
          <span className="text-xs text-muted-foreground">
            ภาระงาน · คาบพิเศษ · ครูเวร — เลือกเทอมปลายทางแล้วลากวางไฟล์ได้ทีเดียว
          </span>
          <Button variant="kru" size="sm" className="ml-auto" onClick={() => setImportOpen(true)}>
            🚀 นำเข้าข้อมูลเริ่มต้น
          </Button>
        </div>
        {doneSummary && (
          <div className="mt-2 rounded border border-green-200 bg-green-50 px-3 py-2 text-xs text-green-800">
            ✓ {doneSummary} —{" "}
            <button className="underline" onClick={() => onNavigate("rooms")}>ห้องเรียน</button> ·{" "}
            <button className="underline" onClick={() => onNavigate("activities")}>กิจกรรมพิเศษ</button> ·{" "}
            <button className="underline" onClick={() => onNavigate("grid")}>ตารางภาระงาน</button> ·{" "}
            <button className="underline" onClick={() => onNavigate("duty")}>ตารางครูเวร</button>
          </div>
        )}
      </div>

      <TermCloneModal open={cloneOpen} onClose={() => setCloneOpen(false)} onCloned={() => setCloneOpen(false)} />
      <BootstrapImportModal
        open={importOpen}
        onClose={() => setImportOpen(false)}
        academicYear={academicYear}
        term={term}
        roster={roster}
        onImported={(r) => {
          setDoneSummary(r.summary);
          onImported?.(r);
        }}
      />
    </div>
  );
}
