# ADR-0024: Named timetables per term + configurable periods/day + optional solver constraints

- **สถานะ:** Accepted
- **วันที่:** 2026-10-16
- **ตัดสินใจ:** เพิ่มแนวคิด **"ตารางสอนมีชื่อ" (`TimetableSchedule`)** — หลายตารางต่อเทอม โคลน/นำเข้าได้ — พร้อม `periods_per_day` ตั้งได้อิสระ (1–12, วันยังคง 5) และเปลี่ยนเงื่อนไข hardcode "ห้ามติด 4 คาบ" + "วิชาหนักคาบบ่าย" ให้เป็น **เงื่อนไขเสริมแบบ off / soft / hard ต่อตาราง**

## บริบท/ปัญหา

- ระบบเดิมมีตารางได้เดียวต่อ (school, year, semester) — publish ทับ entries ชุดเดิมตลอด; ผู้ใช้ต้องการหลายตาราง/เทอม + หน้าการ์ดประวัติเหมือน `/plugins/kru/staff`
- solver hardcode `PERIODS = 8`, `PE_BAN = คาบ 4–6`, "ห้ามติด 4 คาบ" (soft w=2), "วิชาหนักห้ามบ่าย" (soft w=1) — ปรับตามโรงเรียนจริงไม่ได้
- git reference (SRO_Timetable) มี `ScheduleTemplate` (days/periods/lunch/period_definitions) + wizard — เราขาดชั้น config นี้
- ผู้ใช้ตัดสิน: "คาบต่อวันเลือกอิสระก่อน เพิ่ม/ลดวันเอาไว้รอบหน้า" + เงื่อนไข 2 ตัวเป็น optional off/soft/hard

## การตัดสินใจ

### 1. Schema ใหม่ (migration `timetable_schedule_tables`)

| ตาราง | หน้าที่ |
|---|---|
| `timetable_schedules` | ตารางมีชื่อต่อ (school, year, semester) — `days_per_week`(=5), `periods_per_day`(1–12), `lunch_periods`, `pe_hot_periods`, `max_consecutive_mode/limit`, `heavy_morning_mode`, `source` |
| `timetable_schedule_periods` | นิยามคาบต่อตาราง — period_num, start/end time, type (class/break/lunch/assembly), label |
| `timetable_schedule_classrooms` | ห้องเรียนที่ผูกกับตาราง (central classrooms + `is_extra` สำหรับห้องเฉพาะตาราง) |

`schedule_id` (nullable FK) เพิ่มให้ `timetable_lesson_blocks` + `timetable_entries` — unique constraints ของ entries ขยายรวม `schedule_id` กันชนระหว่างตารางในเทอมเดียวกัน `NULL = ข้อมูลเดิม (ไม่ผูกตาราง)` = backward compatible

### 2. `SolverConfig` (plugins/kru/timetable/solver.py)

- constants → params: `days`(=5 ตายตัวเฟสนี้), `periods`, `max_consecutive_mode/limit`, `heavy_morning_mode`, `afternoon_start`, `pe_hot_periods`
- **off** = ไม่สร้าง constraint · **soft** = penalty ใน objective เหมือนเดิม · **hard** = `model.Add` บังคับเด็ดขาด
- default ทุกค่า = พฤติกรรมเดิมเป๊ะ (5 วัน, 8 คาบ, max-consecutive soft limit 4, heavy soft, PE คาบ 4–6)
- `preflight()` + `solve_day_timetable()` (variants) รับ config เดียวกัน — ใช้ `config.days * config.periods` แทน constant
- workload heatmap คืน mask `days × periods` ตาม config (เดิม 5×8 ตายตัว)
- แก้ bug เดิม: `hcount`/`hover` bound ด้วย `len(blocks)` → ใช้ `periods` (วิชาหนัก 1 block ต่อห้องลงได้สูงสุดแค่ 1 คาบ/วัน)

### 3. API (`/kru/timetable/schedules`)

- CRUD + `POST /{id}/clone` (คัดลอก periods + classrooms + blocks เหมือน pattern staff `clone_term`)
- `POST /{id}/populate-classrooms` — ดึงห้องเรียน central ทั้งหมดเข้าตารางอัตโนมัติ
- `POST /{id}/import` — Excel หลาย sheet (`schedule_import.py`): blocks + ห้องเรียน + ห้องพิเศษ + คาบพิเศษ; ไฟล์ sheet เดียวรูปแบบเดิมใช้ได้ต่อ
- `generate/publish/view/workload/blocks` รับ `schedule_id` — `persist_entries` ลบ/แทนเฉพาะ entries ของตารางนั้น (ไม่ยุ่งตารางอื่นในเทอมเดียวกัน)

### 4. Frontend

- **`ScheduleCards`** — landing ของ workspace: การ์ดตารางต่อเทอม + "สร้างตารางสอน" 3 วิธี (โคลน / Excel / เริ่มเปล่า) เหมือนหน้าประวัติเทอม staff
- **`ScheduleConfigEditor`** — modal ตั้งค่า: periods/day (ตารางนิยามคาบ resize ตาม), เวลาเริ่ม-จบ/ประเภท, lunch + PE-hot windows, เงื่อนไข solver off/soft/hard
- `scheduleId` ผ่าน rail selector + ทุก panel; ทุก grid ใช้ `periodLabels(periodsPerDay)` แทน `PERIOD_LABELS`/`length: 8` (PublicGrid derive จาก max period ของ entries — public viewer ไม่รู้ config)
- `PERIOD_LABELS` คงไว้ให้ legacy page `/plugins/kru/timetable` + cockpit (fallback)

## ทางเลือกที่พิจารณาแล้วไม่เอา

- **ขยาย `days` ด้วยเลย** → ผู้ใช้เลื่อนไว้รอบหน้า (เฟสถัดไป); รอบนี้ `days_per_week` มีใน schema แต่คง 5
- **ScheduleTemplate เต็มรูปแบบเหมือน git** (special_days + grade_activities + teacher_constraints) → ใหญ่เกินเฟสนี้; คาบพิเศษใช้ homeroom blocks ตามเดิม
- **ย้ายทุกข้อมูลเดิมเข้า schedule อัตโนมัติ** → เสี่ยงทำข้อมูลเดิมเสีย; `schedule_id NULL` = "ตารางเดิม" ใช้งานต่อได้ทันที ไม่ต้อง migrate ข้อมูล

## ผลกระทบ

- **Schema:** 3 ตารางใหม่ + 2 คอลัมน์ + unique constraint rebuild — zero-data-loss
- **Solver:** `TimetableSolver(blocks, config=SolverConfig(...))` — signature เปลี่ยนแต่ default = พฤติกรรมเดิม
- **API:** endpoints ใหม่ 10 ตัว + `schedule_id` param บน 6 endpoints เดิม (optional → backward compatible)
- **Frontend:** workspace เริ่มที่หน้าการ์ด (mode "schedules"); panels รับ `scheduleId`/`periodsPerDay` prop (default เดิม)
- **ข้อจำกัดเฟสนี้:** วัน = 5 ตายตัว; schema validation period ≤ 12
- **ทดสอบ:** solver 23 tests (รวม off/soft/hard × 2 เงื่อนไข + periods=6) + integration CRUD/clone/scope-publish + Playwright flow ใหม่ผ่าน
