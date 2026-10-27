# components/cockpit — Today Cockpit (UX/UI v2)

## วัตถุประสงค์ (Why)

หน้าแรกหลัง login ("ภาพรวมวันนี้") — **Daily Companion** ของครู: เห็นงานของวันนี้
โดยไม่ต้องเปิด workspace ทั้งหมด (UX spec: query เฉพาะวันนี้ เร็ว)

## ไฟล์

| ไฟล์ | บทบาท |
|---|---|
| `TodayCockpit.tsx` | Controller — fetch daily ×5 วัน + tasks + events + (pacing \| ledger) ตาม role, คำนวณ urgency/horizon, จัด layout 2 คอลัมน์ (desktop) / 1 คอลัมน์ (mobile) |
| `DailyTimelineZone.tsx` | Zone 1 — ตารางวันนี้: badge คาบ, วิชา (SUBJECT_TH), ห้อง/ครู (enriched จาก backend), badge สอนแทน amber, คาบถูกงด |
| `ActionTasksZone.tsx` | Zone 2 — งานด่วน 3 กลุ่ม: 🚨 งานค้างส่ง / 📌 ต้องส่งวันนี้ / ⏳ ล่วงหน้า 7 วัน + ติ๊กเสร็จ |
| `PacingRadarZone.tsx` | Zone 3 — สลับตาม role: admin/academic_head เห็น pacing radar (≤82% วิกฤต), ครูเห็น substitute ledger + แถบ 5 วันข้างหน้า |

## API Contract

- `GET /kru/calendar/daily?date=` (enriched — ADR-0019): `classroom_name`,
  `assigned_teacher_name`, `actual_teacher_name`, `room_id` เพิ่มจาก backend
- `GET /kru/calendar/tasks`, `GET /kru/calendar/events`, `GET /kru/calendar/pacing`
  (RBAC: academic_head/school_admin/admin), `GET /kru/timetable/substitutes/ledger`

## หมายเหตุ

- ไม่มี period time config ในระบบ → แสดง "คาบ N" เท่านั้น
- Type ทั้งหมดใน `frontend/types/cockpit.ts` — ตรง Pydantic จริง (AGENTS 5)
