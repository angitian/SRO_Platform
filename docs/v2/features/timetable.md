# Feature: ตารางสอน (Timetable) — Port จาก POC เข้าแพลตฟอร์ม

> แผนย่อยของ [PLAN.md](../PLAN.md) Phase B · ต้นแบบ: repo `angitian/SRO_Timetable` (solver OR-Tools CP-SAT, POC ผ่านทดสอบ: OPTIMAL <0.7s, 0 violation, 120 blocks/25 ครู/12 ห้อง)

## 1. วัตถุประสงค์
นำเครื่องมือสร้างตารางสอนอัตโนมัติ (deterministic solver — ไม่ใช่ LLM) เข้าสู่แพลตฟอร์ม + **auto-assign ครู→ห้องใน school mode** (ประจำชั้น/ประจำวิชา) ใช้ได้ทั้งโหมดพ่วง (platform) และ standalone (suite)

## 2. Data Model (ใหม่ใน `plugins/kru/models.py`)

| ตาราง | คอลัมน์หลัก | FK |
|---|---|---|
| `timetable_lesson_blocks` | teacher_id, classroom_id, subject_area, periods_per_week, is_double_period, fixed_day, fixed_period, is_homeroom, is_active | → teachers, classrooms |
| `timetable_entries` | school_id, academic_year, semester, day_of_week(1–5), period_number(1–8), lesson_block_id | → school, lesson_blocks |
| `timetable_publish_logs` | school_id, published_by, entries_count, created_at | → school, users (audit) |

UniqueConstraint: `(classroom_id, day_of_week, period_number, year, semester)` + `(teacher_id, day_of_week, period_number, year, semester)` — กันซ้ำจาก solver/import

## 3. งาน Backend

- **Port solver:** `solver.py`, `preflight.py`, `excel_parser.py` จาก POC → `backend/plugins/kru/timetable/` (ปรับ input ให้อ่านจาก DB ไม่ใช่ JSON fixture)
- **Dependency ใหม่:** `ortools>=9.11` (เพิ่มใน `requirements.txt` — deterministic optimization, เข้าข่าย ADR-0002)
- **API** (ทั้งหมดต้อง RBAC dep):
  - `POST /kru/timetable/blocks` — CRUD lesson blocks (school_admin)
  - `POST /kru/timetable/generate` — เรียก solver (school_admin) → คืน status OPTIMAL/FEASIBLE/INFEASIBLE + conflicts
  - `POST /kru/timetable/validate-move` — candidate highlighting + conflict explanation (teacher) — port จาก POC
  - `POST /kru/timetable/publish` — บันทึก entries + **trigger auto-assign** (school_admin เท่านั้น)
  - `GET /kru/timetable` — ดูตาราง (filter year/semester/classroom/teacher)
  - `GET /kru/timetable/substitutes?date&period&subject` — หาครูแทน (กำหนดเอง deterministic → LLM แนะนำเพิ่มผ่าน `services/llm/`)
- **Auto-assign (หัวใจ):** หลัง publish → upsert `TeacherClassroomAssignment`:
  - ครูประจำชั้น = block ที่ `is_homeroom=True` หรือคาบมากสุดในห้อง → `is_primary=True`
  - ครูประจำวิชา = ทุก teacher_id ที่มี block ในห้อง → `is_primary=False`
  - **union กับ assignment เดิมที่ admin ตั้งเอง** (ไม่ replace — กันครูคู่/ครูพ่วง)
- วิชา/ห้องที่ไม่มีในระบบ → upsert `Classroom` + map subject_area ↔ `CurriculumStandard` (รหัส สพฐ. เช่น ค15101)

## 4. Frontend

- หน้าใหม่ `frontend/app/plugins/kru/timetable/` (grid 5×8 + drag-drop + highlight + tooltip conflict) — port จาก POC React → Next.js
- `lib/kru-api.ts` เพิ่มฟังก์ชัน timetable; types ใน `frontend/types/` (ตรง schema — AGENTS ข้อ 5)
- หน้าสรุป "ห้อง/ครูที่ auto-assign" (หลัง publish) — school_admin เห็น diff ก่อนยืนยัน

## 5. จุดเชื่อมกับระบบเดิม
- `TeacherClassroomAssignment` (มีอยู่) ← ปลายทาง auto-assign
- `Classroom`/`ClassroomSubject` (มีอยู่) ← upsert/อ้างอิง
- `services/llm/` ← แนะนำครูแทน (เท่านั้น)
- `Student` (เข้ารหัส) ← ครูที่ได้ assignment จะเห็นนักเรียนห้องนั้นอัตโนมัติ (school mode)

## 6. Acceptance Criteria
- [ ] Solver รันจากข้อมูล DB จริง ผ่าน preflight feasibility — INFEASIBLE คืนรายการ conflict ที่อ่านรู้เรื่อง
- [ ] Publish → `TeacherClassroomAssignment` ถูกสร้าง (ประจำชั้น/ประจำวิชา) + regression test ครูเห็นนักเรียนห้องนั้น
- [ ] UUID both-format ทุก query (ADR-0004) + filter `academic_year`/`semester`/`is_active`
- [ ] ทดสอบผ่าน proxy :3000 (AGENTS ข้อ 8)
- [ ] หน้า grid drag-drop + validate-move ทำงาน (E2E อย่างน้อย 1 flow)

## 7. ประมาณการ
Port solver/excel + models + API + auto-assign: ~3–4 wk · Frontend grid: ~2–3 wk (คนเดียว + AI)

## 8. ADR ที่ต้องเขียน
`ADR-0011-timetable-auto-assign.md` — แหล่งความจริงของ assignment ใน school mode, นโยบาย union กับ manual, สิทธิ์ publish เฉพาะ school_admin
