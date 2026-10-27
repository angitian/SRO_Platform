# components/timetable — Timetable Studio (sidebar ตาม flow ทำงาน 10 ขั้นตอน)

## Purpose / ทำไมมีโมดูลนี้

หน้า Timetable Studio (`/plugins/kru/timetable/workspace`) เป็น workspace เต็มจอ
เฉพาะงานตารางสอน ตาม ADR-0022 + ADR-0023:
- ใช้พื้นที่หน้าจอเต็มที่ (AppShell ซ่อน sidebar/header กลางสำหรับ route นี้ —
  ดู `FULLSCREEN_PREFIXES` ใน `components/layout/AppShell.tsx`)
- sidebar ฝั่งซ้าย (rail) เป็น **flow ทำงาน 6 กลุ่ม × 10 ขั้นตอน** (accordion +
  หมายเลขขั้น) — user เห็นลำดับงานก่อน-หลังชัดเจน ไม่ใช่ปุ่มรวมก้อน
- รองรับ **หลายตารางสอนต่อเทอม** (named schedules — การ์ดเลือก/โคลน/import,
  ADR-0024) จัดอัตโนมัติด้วย OR-Tools CP-SAT โดยใช้ config ของแต่ละตาราง
  (คาบ/วัน 1–12 + เงื่อนไข off/soft/hard)
  + **ตารางปรับรายวัน/รายช่วง** (variant day) โดยตารางหลักไม่ถูกเปลี่ยน
- **แจกลิงก์สาธารณะ** (`/s/{token}`) — เปิดดูโดยไม่ต้อง login, ไม่มีชื่อนักเรียน
  (PDPA), offline-first ผ่าน IndexedDB (dexie)

## Flow ทำงาน (rail — เรียงตามลำดับ)

```
📥 ① เตรียมข้อมูล     [1] นำเข้า & ข้อมูลครู · [2] ห้องเรียน & ห้องพิเศษ · [3] คาบพิเศษ
🧱 ② สร้างตาราง      [4] สร้างบล็อกวิชา · [5] ตรวจสอบภาระงานครู
⚙️ ③ จัดตาราง        [6] ตารางหลัก (จัดอัตโนมัติ/เผยแพร่)
📤 ④ แจกจ่าย         [7] เอกสารตารางสอน · [8] QR แจก
📅 ⑤ ปรับตามกิจกรรม  [9] ปรับรายวัน
🔄 ⑥ ระบบสอนแทน      [10] ครูสอนแทน & Ledger
```

แต่ละกลุ่มเป็น accordion (คลิก header เปิด/ปิด) — คลิกปุ่มขั้นใดก็เข้าโหมดนั้นตรงๆ

## Ownership / เจ้าของ

- Frontend: `frontend/components/timetable/` + `frontend/app/plugins/kru/timetable/workspace/` + `frontend/app/s/[token]/`
- Backend contract: `backend/app/api/v1/kru/timetable*.py` + `backend/plugins/kru/timetable/solver.py` + `backend/app/api/v1/public_schedules.py`
- ไม่มีฟีเจอร์ครูสอนแทนในหน้าเก่า (`/plugins/kru/timetable`) — ระบบสอนแทนฝังใน workspace แล้ว (ขั้นตอน 10)

## โครงสร้างไฟล์

| ไฟล์ | หน้าที่ |
|---|---|
| `TimetableWorkspace.tsx` | shell หลัก — load ข้อมูล, state กลาง (รวม `scheduleId`), toast, ประสาน actions (generate/publish/drop) + render 11 โหมด |
| `TimetableRail.tsx` | **sidebar flow 10 ขั้นตอน** — accordion 6 stages, หมายเลขขั้น, master actions (จัด/เผยแพร่), filter ห้อง/ครู, ถาดบล็อก + ปุ่ม "ตารางสอนของเทอม" + schedule selector |
| `ScheduleCards.tsx` | landing — การ์ดตารางสอนต่อเทอม (หลายตาราง/เทอม): สร้าง 3 วิธี (โคลน/Excel/เริ่มเปล่า), เลือก/ลบ, เหมือนหน้าประวัติเทอม staff (ADR-0024) |
| `ScheduleConfigEditor.tsx` | modal ตั้งค่าตาราง — periods/day 1–12 + นิยามคาบ (เวลา/ประเภท), lunch + PE-hot windows, เงื่อนไข solver off/soft/hard (ADR-0024) |
| `ImportPanel.tsx` | [1] นำเข้า Excel + ข้อมูลครู/ห้องจาก DB + สรุป count + ปุ่มถัดไป |
| `RoomsPanel.tsx` | [2] 2 tabs: ห้องเรียน (classrooms CRUD) + ห้องพิเศษ (rooms: lab/คอม/ยิม + ความจุ) |
| `SpecialPeriodsPanel.tsx` | [3] คาบพิเศษ: โฮมรูม/ลูกเสือ/รด./ประชุม — ตรึงวัน-คาบ + ช่วงชั้น (solver เคารพ fixed slot) |
| `BlocksPanel.tsx` | [4] ฟอร์มสร้างบล็อกครบ (ครูคู่/ครูกลุ่ม/คาบคู่/ตรึง/โฮมรูม/ช่วงชั้น/ห้องพิเศษ/กลางแจ้ง/วิชาหนัก) |
| `WorkloadPanel.tsx` | [5] ภาระงานครู **merge staff roster** — ครูทุกคนจาก DB (รวม 0 คาบ) + filter + heatmap 5×8 |
| `WeeklyGrid.tsx` | [6] grid ตารางหลัก 5×N (N = periods_per_day ของตาราง) — สีตามวิชา, คาบคู่ merge, drag & drop + highlight + tooltip |
| `DocumentsPanel.tsx` | [7] เอกสาร: export Excel (xlsx lib) + พิมพ์/PDF A4 (print CSS) รายห้อง/รายครู |
| `SharePanel.tsx` | [8] ลิงก์สาธารณะประจำเทอม + copy + QR code + print PDF |
| `DayVariantView.tsx` | [9] ปรับรายวัน — pin/cut/revert ต่อบล็อก, day-solver, activate |
| `SubstitutePanel.tsx` | [10] ครูสอนแทน: หาครูแทนตาม วันที่+คาบ + Ledger สอนแทนสะสม |
| `PublicGrid.tsx` | grid อ่านอย่างเดียวสำหรับ public viewer — ดูตามห้อง/ครู |
| `BlockCard.tsx` | ชิปบล็อกวิชา (draggable, ป้าย โฮมรูม/คาบคู่/กลางแจ้ง/หนัก/ปักหมุด) |
| `useTimetableDraft.ts` | draft entries + undo/redo + `localCheckMove()` (คำนวณความขัดแย้งฝั่ง client) |
| `subjectColors.ts` | สีประจำวิชาแบบ deterministic (hash) |

## Data flow

```
TimetableWorkspace (mode เริ่มต้น = "schedules" — landing การ์ดตาราง)
 ├─ schedules → ScheduleCards (สร้าง/โคลน/เลือกตาราง → scheduleId ผูกทุก panel)
 ├─ config → ScheduleConfigEditor (modal ตั้งค่าตารางที่เลือก)
 ├─ import → ImportPanel (Excel + roster; scheduleId → import หลาย sheet เข้าตาราง)
 ├─ rooms → RoomsPanel (classrooms CRUD + rooms CRUD)
 ├─ special → SpecialPeriodsPanel (fixed-slot activity blocks)
 ├─ blocks → BlocksPanel (create/delete lesson blocks)
 ├─ workload → WorkloadPanel (getTimetableWorkload + getStaffTeachers → merge)
 ├─ master → WeeklyGrid (generate/publish/validate-move → draft)
 ├─ documents → DocumentsPanel (entries → Excel export / print A4)
 ├─ share → SharePanel (share CRUD + QR)
 ├─ variant → DayVariantView (variants API)
 └─ substitute → SubstitutePanel (findSubstitutes + getSubstituteLedger)

Public viewer (/s/{token}) — AppShell PUBLIC_PREFIXES (ไม่โดน auth redirect)
 ├─ cache IndexedDB (dexie) ก่อน → แสดงทันที
 ├─ fetch /meta (version) → version เปลี่ยน → refetch + อัปเดต cache
 └─ PublicGrid: tabs ดูตามห้อง/ดูตามครู + filter
```

## Contract กับ Backend

- TS types mirror Pydantic 1:1 — `frontend/types/timetable.ts` ↔ `backend/plugins/kru/timetable/schemas.py` (AGENTS 5)
- ทุก endpoint ผ่าน Next.js proxy `/api/v1` (AGENTS 7 — ไม่มี trailing slash)
- API: `kru/timetable/*` (blocks/rooms/generate/publish/variants/workload/share) + `kru/timetable/schedules*` (named timetables — CRUD/clone/import/populate-classrooms) + `public/schedules/{token}` (ไม่ auth — `publicApi` จาก `lib/api.ts`)
- `schedule_id` param บน blocks/generate/publish/view/workload — `NULL` = ข้อมูลเดิม (backward compatible)
- RBAC: share/workload — `require_feature("timetable-admin")` / `require_role(_VIEW_ROLES)`; public — gated โดย token เท่านั้น

## หมายเหตุ

- วันหยุดสุดสัปดาห์ (ส-อา) ไม่รองรับ variant day (backend ตอบ 400)
- Variant ที่เป็น ACTIVE ยังไม่ถูกอ่านในหน้า calendar/daily — งานถัดไป
- Workload แสดงครูทุกคนจาก roster — ครูที่ยังไม่มีคาบโชว์ 0 คาบ + badge "ยังไม่มีคาบ"
- Documents export Excel ใช้เฉพาะ entries ปัจจุบัน (draft/เผยแพร่) — ยังไม่เผยแพร่ = ว่าง
- Public payload ไม่มีชื่อนักเรียน — ห้ามเพิ่มข้อมูลส่วนตัวลง `/public/schedules/*` (ADR-0023)
