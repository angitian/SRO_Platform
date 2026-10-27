# ADR-0022: Timetable Studio — full-screen workspace + variant days (master-safe)

- **สถานะ:** Accepted
- **วันที่:** 2026-10-15
- **ตัดสินใจ:** สร้างหน้า Timetable Studio (`/plugins/kru/timetable/workspace`) แบบ full-screen เฉพาะงานตารางสอน, เพิ่มกลไก **variant days** (ตารางปรับรายวัน/รายช่วงที่ master ไม่เปลี่ยน), และอัปเกรด CP-SAT solver ด้วย constraint จาก SRO_Timetable/logic.md (rooms/ความจุ, PE ห้ามคาบแดด, กระจายวิชา, cognitive load)

## บริบท/ปัญหา

- หน้า timetable เดิม (`app/plugins/kru/timetable/page.tsx`) เป็น grid 5×8 ง่ายๆ ใน shell กลาง (sidebar ใหญ่ + header) ใช้พื้นที่จำกัด และปรับตาราง "รายวัน" (วันกีฬาสี / ครูไปอบรม) ทำไม่ได้ — การ publish แต่ละครั้งเขียนทับ master ทั้งเทอม
- ผู้ใช้ต้องการ: พื้นที่หน้าจอเต็มที่สำหรับงานตารางสอน, sidebar เป็นของตารางสอนเอง (เหลือปุ่มย้อนกลับเมนูหลัก), รองรับ "ตารางหลัก 1 ตารางทั้งเทอม + ตารางปรับวันที่ไม่แตะ master"

## การตัดสินใจ

### 1. Full-screen workspace (frontend-only)
- `components/layout/AppShell.tsx` เพิ่ม `FULLSCREEN_PREFIXES = ["/plugins/kru/timetable/workspace"]` — route นี้ render โดยไม่มี global Sidebar/AppHeader/Footer (hook auth ยังทำงานเหมือนเดิม)
- หน้าใหม่ `components/timetable/` มี left rail เฉพาะตารางสอน: ปุ่ม "← เมนูหลัก", ปี/ภาคเรียน, สลับโหมด [ตารางหลัก | ปรับรายวัน], filter ห้อง/ครู, ถาดบล็อกที่ยังไม่ได้วาง, ปุ่มจัดอัตโนมัติ/เผยแพร่/นำเข้า Excel/undo

### 2. Variant days — master ปลอดภัย (backend + DB)
- ตารางใหม่ `timetable_variant_days` (1 แถว = 1 วันที่ปรับ) + `timetable_variant_entries` (block_id + period + mode: `pinned|solved|cut`)
- แต่ละบล็อกของวันนั้น: **PINNED** (ตรึงคาบ), **CUT** (ตัดออก), หรือ **SOLVED** (จัดใหม่โดย day-solver) — `timetable_entries` (master) ไม่ถูกแตะ
- API ใหม่ `app/api/v1/kru/timetable_variants.py`: create/list/get/pin/cut/revert/solve/activate/deactivate/delete
- **Day solver** `solve_day_timetable()` ใน `plugins/kru/timetable/solver.py` — จัดใหม่เฉพาะ 1 วันด้วย constraint เดียวกัน (classroom/teacher/room ชนกัน, PE แดด) โดย PINNED ตรึง, CUT ตัดออก
- **เหตุผล:** ใช้ pattern 3 ชั้นของ mission-control (master → overlay → daily) แต่ variant เป็น "manual override" ชัดเจน แยกตารางของตัวเอง ไม่ยุ่งกับ nightly rolling-horizon generator
- หมายเหตุ: รอบนี้ variant ยังไม่ถูกอ่านในหน้า daily/calendar (ผสานทีหลัง)

### 3. Solver upgrade จาก SRO_Timetable/logic.md
- HARD: room uniqueness ต่อ (day, period) — ตาราง `rooms` + `timetable_lesson_blocks.room_id`
- HARD: outdoor PE (`is_outdoor_pe`) ห้ามคาบ 4–6 (แดด 11:00–13:30)
- SOFT: subject day spacing — วิชา 2–3 คาบ/สัปดาห์ ไม่จัดวันติด/วันเดียวซ้ำ
- SOFT: cognitive load — วิชาหนัก (`is_heavy_subject`) ชอบคาบ 1–3, ≤3 วิชาหนัก/วัน
- คง constraint เดิม (teacher/classroom uniqueness, fixed slots, grade_group masking, fatigue ≤5, no 4+ consecutive, compact gaps) กัน regression
- **เหตุผล:** flag บน block (`is_outdoor_pe`/`is_heavy_subject`) แทนการเดาจากชื่อวิชา — ชัดเจนและไม่ fragile กับชื่อไทย/อังกฤษ

## ทางเลือกที่พิจารณาแล้วไม่เอา

- **เขียนทับหน้าเดิม** → ผู้ใช้เลือกหน้าใหม่ เก็บหน้าเดิมเป็น fallback (มีฟีเจอร์ครูสอนแทนที่แยกออกไปแล้ว)
- **Room capacity ต่อจำนวนนักเรียนจริง** → ไม่มี student count ในโมเดล — ใช้ uniqueness + `capacity` เป็น metadata (ตรวจความจุเชิงโครงสร้าง)
- **Materialize variant ลง `daily_schedule_instances`** → ชน idempotency ของ nightly generator (ต้องเพิ่มสถานะใหม่) — เก็บแยกตาราง variant ปลอดภัยกว่า

## ผลกระทบ

- **Schema:** migration `timetable_studio_variants_rooms` — `rooms`, `timetable_variant_days`, `timetable_variant_entries`, +3 คอลัมน์บน `timetable_lesson_blocks` (zero-data-loss ตาม db_migration skill)
- **Frontend:** `components/timetable/` (ใหม่), `app/plugins/kru/timetable/workspace/`, `types/timetable.ts`, `lib/kru-api.ts`, `nav-model.ts`, `AppShell.tsx`
- **ครูสอนแทน + ledger:** แยกออกจากหน้าจัดตาราง (ผูกกับระบบแจ้งเตือน/หน้าแรกทีหลัง) — หน้าเดิม `/plugins/kru/timetable` ยังมีให้ใช้

## ไฟล์หลัก

- `backend/plugins/kru/timetable/solver.py` — weekly solver + `solve_day_timetable()`
- `backend/app/api/v1/kru/timetable_variants.py`, `backend/plugins/kru/timetable/service.py`
- `backend/alembic/versions/timetable_studio_variants_rooms.py`
- `frontend/components/timetable/` (TimetableWorkspace/Rail/WeeklyGrid/DayVariantView/…)
- `frontend/components/layout/AppShell.tsx` (FULLSCREEN_PREFIXES)
