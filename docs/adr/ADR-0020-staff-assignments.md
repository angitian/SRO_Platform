# ADR-0020: Staff Directory & Term Assignments (ทะเบียนบุคลากรและภาระงานสอน)

- สถานะ: Accepted
- วันที่: 2026-10-14
- เกี่ยวข้อง: modules `backend/plugins/kru/staff/`, `app/api/v1/kru/staff_assignments.py`,
  frontend `components/staff/`, `app/plugins/kru/staff/`

## บริบท (Context)

- ฝ่ายบริหารโรงเรียนต้องจัดการ "ทะเบียนบุคลากร + ภาระงานรายเทอม" (ครู ห้องประจำชั้น
  รายวิชา คาบ/สัปดาห์) และต้องโคลนภาระงานข้ามเทอมได้ 1 คลิก
- มีตารางที่ซ้อนทับบางส่วนอยู่แล้ว: `TeacherClassroomAssignment` (ครู↔ห้อง เป็น string
  + ปี/เทอม) และ `TimetableLessonBlock` (ครู+ห้อง+วิชา+คาบ/สัปดาห์) แต่ทั้งคู่
  **ไม่มี** per-term workload snapshot (`max_weekly_periods`, `program_type`) และ
  `TimetableLessonBlock` ไม่มีคอลัมน์ year/term (เป็น active set ต่อโรงเรียน)
- spec ฉบับแรก draft `academic_year: Integer` — ขัดกับ convention ทั้งโค้ดเบส
  (ทุกตารางใช้ `String(10)` เช่น "2569")

## การตัดสินใจ (Decision)

1. **Dual-layer architecture:** master roster = `teachers` (เดิม, Single Teacher
   Profile Rule) + layer 2 = 3 ตารางใหม่:
   `teacher_term_assignments` (snapshot ต่อครูต่อเทอม) +
   `teacher_homeroom_assignments` + `teacher_subject_assignments`
   — migration `staff_assignment_tables`
2. **ชนิดคอลัมน์ align โค้ดเบส:** `academic_year` String(10), `term` String(10)
   ("1"/"2") — เดียวกับ classrooms/timetable/mission-control
3. **Deterministic matching (ADR-0002):** ครู match ด้วย teacher_code/employee_id →
   email → ชื่อ-นามสกุลเป๊ะ ภายในโรงเรียน; ห้อง match ชื่อเป๊ะใน (school, year, term)
   แล้วสร้างถ้าไม่มี — ไม่เดา
4. **Batch-save = 1 transaction + per-row savepoint (soft-fail):** แถวที่ error
   rollback เฉพาะตัวเองและรายงาน `{row, message}`; แถวที่ valid ถูกแทนที่ children
   ของเทอมนั้น (grid เป็น source of truth) — dedup ด้วย unique key
5. **Clone-term = resolve classroom ใหม่ใน target term** (classrooms scope ด้วย
   semester) — ข้ามครูที่ soft-delete และข้าม target ที่มีอยู่แล้ว (unique `uq_teacher_term`)
6. **V1 standalone:** ยังไม่ auto-sync ไป TimetableLessonBlock/Gradebook —
   เตรียม seam `sync_lesson_blocks()` ไว้ใน service (ยังไม่ถูกเรียก)
7. **RBAC:** `school_admin` / `academic_head` / `admin` เท่านั้น (SCHOOL mode
   gate ที่ App Directory + backend บังคับจริง — ADR-0019)
8. **Excel ingestion ฝั่ง client (SheetJS):** .xlsx/TSV → JSON → `/batch-save`
   — เส้นทางเดียวกับ paste; backend ไม่รับไฟล์ (ไม่มี dep เพิ่ม)

## เหตุผล (Why)

- ตารางใหม่จำเป็นเพราะต้องการ snapshot ภาระงานรายเทอม + workload ceiling —
  การยัดลงตารางเดิมจะต้องแก้ schema ใหญ่ (TimetableLessonBlock ไม่มี year/term)
- String(10) ลดความเสี่ยง join/เปรียบเทียบกับตารางอื่นที่ใช้ String อยู่แล้ว
- soft-fail รายแถวตรงกับ UX ของ grid (highlight แถว error ให้แก้ แล้วบันทึกใหม่)
- client-side parse ลด payload/round-trip และ reuse validation หน้า grid ทันที

## ผลกระทบ (Consequences)

- ดี: workload view (`NORMAL`/`OVERLOAD`/`UNDERLOAD`) + clone เทอม 1 คลิก;
  ขอบเขตชัดเจน (V1) ไม่แตะ solver/timetable
- **School-context fallback (follow-up fix):** manager roles
  (school_admin/academic_head/admin) ที่ไม่มี Teacher record หรืออยู่ใน
  UNASSIGNED school จะ resolve ไปยัง school เดียวที่เปิด `school_mode_enabled`
  (เจอ 0/หลาย → 403 ข้อความชัดเจน) — แก้บัญชีที่สร้างผ่าน user management
  เข้าโมดูลไม่ได้; frontend ล้าง `sro-app-mode` ที่ค้างตอน login (re-infer จาก profile)
- เสี่ยง: children ที่ถูกลบออกจาก grid จะหายเมื่อบันทึก (grid = source of truth)
  — เอกสารใน UI; batch ที่ error บางแถวจะแทนที่เฉพาะแถวที่ valid
- ต้องจำ: ไฟล์ใหม่ ≤600 บรรทัด (แยก views.py ออกจาก service.py); ต่อเติม seam
  `sync_lesson_blocks` ต้องทำ schema + solver ให้ year/term ก่อน
- ไฟล์: `plugins/kru/staff/{models,schemas,service,views}.py`,
  `app/api/v1/kru/staff_assignments.py`, `alembic/versions/staff_assignment_tables.py`,
  frontend `components/staff/*`, `app/plugins/kru/staff/page.tsx`,
  `lib/staff-tsv.ts`, `types/staff-assignment.ts`

## ทางเลือกที่ปฏิเสธ (Alternatives)

- **Reuse `TeacherClassroomAssignment` / `TimetableLessonBlock`:** ไม่มี
  year/term scoping + workload fields → ต้องแก้ schema เดิม (เสี่ยง regression
  กับ solver/auto-assign) — เก็บไว้ Phase 2 ผ่าน seam แทน
- **Backend parse .xlsx (openpyxl):** มี dep อยู่แล้วแต่สร้าง 2 เส้นทาง ingestion

---

## อัปเดต 2 (2026-10-14) — email auto-link + paste preview + ช่วงชั้น

### 1. คอลัมน์อีเมล (11) + auto-link User ↔ Teacher
- **ปัญหาเดิม:** grid 10 คอลัมน์ไม่มี email → ฝ่ายบุคคลอัปโหลดแล้ว Teacher เกิดโดย
  ไม่มี `user_id`; ครู login ทีหลัง `/teacher-profile/me` สร้าง **Teacher ซ้ำใน
  UNASSIGNED** (กลไก link ด้วย email มีอยู่แต่ต้องมี email ตรงกัน)
- **แก้:** `GridRowIn.email` (คอลัมน์ 11, optional — paste 10 คอลัมน์เดิมยังใช้ได้);
  `_upsert_teacher_by_fields` หา `User` ด้วย email → ผูก `Teacher.user_id` (1:1,
  Single Teacher Profile Rule) — User ที่ผูกครูอื่นแล้ว → `ValueError` (row error
  soft-fail); Teacher เดิมที่ยังไม่ผูก → link ให้; `list_assignments` คืน
  `teacher_email` (grid round-trip)
- **ผล:** ครู login ทีหลังพบ profile ที่ HR อัปโหลด (ไม่ซ้ำ) — profile ฝั่ง
  self-service ยังแก้ของตัวเองได้; ทะเบียนเป็นแหล่งข้อมูลต้นทางฝั่งบุคคล

### 2. Paste preview ก่อน apply
- paste/upload → modal สรุป: จำนวนแถวที่อ่านได้ · แถวข้อมูลไม่ครบ
  (validateStaffRow) · แถวซ้ำ (teacher_code+subject_code มีใน grid แล้ว — ข้าม) ·
  ปุ่ม [ยกเลิก]/[เพิ่ม N แถว] — ตารางยาวเท่าไหร่ก็อ่านครบ (ไม่มี limit; คอลัมน์
  เกิน 11 ถูกตัดทิ้ง)

### 3. ขอบเขต WHAT vs WHEN (ยืนยัน)
- **ทะเบียน = WHAT** (ใครสอนวิชาไหน/ชั้นไหน/ภาระกี่คาบ/ช่วงชั้น) — คาบ/สัปดาห์
  คือ "ภาระที่อนุมัติ" ใช้คำนวณ NORMAL/OVERLOAD
- **ตารางสอน = WHEN** (วัน/คาบไหน) — แยกโมดูล; seam `sync_lesson_blocks()`
  (Phase 2) จะ sync คาบจากทะเบียนเข้า `TimetableLessonBlock` เมื่อมี year/term
- **ช่วงชั้น (grade band):** derive จากชื่อห้อง (ป.1-3→ป.ต้น, ป.4-6→ป.ปลาย,
  ม.1-3→ม.ต้น, ม.4-6→ม.ปลาย) — แสดงเป็น chip อ่านอย่างเดียวใน grid (ยังไม่เก็บ
  DB; ตรงกับ `grade_group` ของ timetable ไว้เชื่อม Phase 2)

---

## อัปเดต 3 (2026-10-15) — รองรับไฟล์ตารางสอนจริง + กรอง + รวมครูซ้ำ

### 1. Import รองรับไฟล์จริง (ข้อมูลทำตารางสอน ปั๊ม2.69.xlsx — Sheet Course_Mapping)
- ไฟล์จริง 8 คอลัมน์: `ชื่อครู | ครูผู้สอนร่วม | วิชา | ห้องเรียน | คาบ/สัปดาห์ | คาบคู่ | ห้องปฏิบัติการ | คาบแล็บ`
  — **ชื่อครูเป็นชื่อเดียว (ไม่มีนามสกุล)**, ไม่มีคอลัมน์สาระ/รหัสวิชา
- **Header-aware parse** (paste + Excel upload): ตรวจ header (strong marker ≥2)
  → map ตามหัวคอลัมน์ผ่าน alias (ชื่อครู/ครูผู้สอนร่วม/วิชา/ห้องเรียน/คาบคู่);
  ไม่เจอ header → positional 11 คอลัมน์เดิม (backward-compatible)
- **ชื่อเดียว:** first_name=X, last_name="" — validation ผ่อน (DB รับ "")
- **วิชา → กลุ่มสาระ auto-map** (`map_subject_to_department` — FE + BE):
  ภาษาไทย/คณิต/วิทย์/อังกฤษ/สังคม/ศิลปะ/สุขฯ/เทคโนโลยี/การงาน/กิจกรรมฯ, ไม่รู้จัก → "อื่นๆ"
- **รหัสวิชา optional:** วิชาที่ไม่มีรหัส → `derive_subject_code(name)` (deterministic
  — re-import ซ้ำไม่ซ้ำกัน, unique constraint กันซ้ำ)
- **คาบคู่ (ใช่/ไม่ใช่)** → `is_double_period`; **ห้องปฏิบัติการ/คาบแล็บ = ข้าม V1**
  (เป็นข้อมูลสำหรับตารางสอน Phase 2)

### 2. Filter bar ใน grid
- กรอง client-side ตาม: กลุ่มสาระ · ช่วงชั้น · ห้อง/ชั้น · ครู · วิชา + badge "แสดง X/Y"
  (validation/workload คำนวณทั้งชุดตามเดิม)

### 3. แก้ชื่อผิด + รวมครูซ้ำ
- แก้ชื่อใน grid + [บันทึกทั้งหมด] = ยืนยัน (upsert จับคู่ code/email/ชื่อ — ชื่อตรง
  กับครูเดิม → รวมเป็นคนเดียวอัตโนมัติ)
- **`POST /kru/staff/teachers/merge`** (`merge_teachers`): ย้าย term snapshot ที่
  target ไม่มี / deep-merge children (subject/homeroom ตาม unique key, ข้ามซ้ำ)
  / ย้าย TeacherClassroomAssignment (ข้ามซ้ำ) / ย้าย user_id เฉพาะ target ยังไม่มี
  / soft-delete source — UI: Roster checkbox + `TeacherMergeModal` (ปุ่มยืนยันการรวม)
- จำเป็นเพราะชื่อผิดที่ถูกบันทึกไปแล้วมี term assignments ของตัวเอง — การแก้ชื่อ
  อย่างเดียวไม่ย้ายภาระงานข้ามคน
  และ validation หน้าจอต้องทำซ้ำ — เลือก client-side
- **Batch แบบ all-or-nothing:** user ต้องแก้ทุกแถวพร้อมกัน — UX แย่กว่า soft-fail

---

## อัปเดต 4 (2026-10-15) — Term Versioning + Audit + ลบถาวร (ประวัติเทอม v2)

### 1. Versioning (ตาราง `term_snapshots` — migration `term_snapshot_tables`)
- **ทุกครั้งที่บันทึกแก้เทอมที่มีอยู่ → สร้าง revision ใหม่** ("เทอม 1", "เทอม 1-1",
  "เทอม 1-2"...); เทอมใหม่ครั้งแรก = v1; โคลนเทอม = v1 ของเทอมปลายทาง
  (โคลนซ้ำ = v+1 — ข้ามครูที่มีใน revision ล่าสุดของ target)
- `teacher_term_assignments.snapshot_id` FK → แต่ละ revision มี ta ของตัวเอง
  (unique: school/teacher/year/term/**snapshot_id**) — re-point เดิมจะทำลายประวัติ
- **Audit:** `term_snapshots.created_by` + `created_by_name` (denormalized —
  กัน user ถูกลบ) + `created_at`; backfill ข้อมูลเดิม = v1 (created_by NULL = legacy)
- Read: `GET /staff/assignments?revision_no=N` ดูเวอร์ชันนั้น (default = ล่าสุด);
  `GET /staff/assignments/terms` ส่งทุก revision พร้อม label/วันที่/คนแก้/จำนวนครู
- `deactivate` / `merge` ไม่สร้าง version (ระดับครู ไม่ใช่ภาระงาน)

### 2. ลบ 2 แบบ (admin + school_admin)
- **ปิดใช้งาน (soft):** `POST /staff/teachers/{id}/deactivate` — is_active=False,
  หายจาก workload view (views filter) แต่ประวัติอยู่ใน DB
- **ลบถาวร (hard):** `DELETE /staff/teachers/{id}` — ลบครู + term assignments +
  children + classroom assignments แบบ explicit ตามลำดับ (UUID ใช้ .hex —
  AGENTS 9); classrooms ที่ครูเป็นเจ้าของ → ย้ายให้ครูคนแรกที่เหลือในโรงเรียน
  (โครงสร้างห้องเป็นของส่วนรวม ไม่ลบ); `term_snapshots` ยังอยู่เป็นประวัติเทอม

### 3. UI — ประวัติเทอม tab v2
- กลุ่ม (ปี/เทอม) → ขยายดูทุก version: label + วันที่ + โดย (คนแก้) + จำนวนครู +
  [เปิดดูเวอร์ชันนี้] (grid โหลด revision นั้น + banner "บันทึกจะสร้างเวอร์ชันใหม่")
  + [เพิ่ม/ลดครู] (ไป grid)
- Roster: ปุ่ม [ปิดใช้งาน] (2-step) + [ลบถาวร] (2-step, destructive)
