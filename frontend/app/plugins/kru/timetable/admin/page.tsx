import { redirect } from "next/navigation";

/**
 * /plugins/kru/timetable/admin — ลิงก์เก่าของ "จัดตารางสอนกลาง"
 * ตั้งแต่ Phase 2 งานจัดตารางทั้งหมดอยู่ที่ Timetable Studio
 * (/plugins/kru/timetable/workspace) — redirect ลิงก์เก่าไปหน้าใหม่
 * เพื่อกัน admin หลงเข้า UI เดิม (ครูสอนแทน & Ledger อยู่ที่
 * /plugins/kru/timetable แทน — เข้าจากเมนู "ครูสอนแทน & Ledger")
 */
export default function TimetableAdminPage() {
  redirect("/plugins/kru/timetable/workspace");
}