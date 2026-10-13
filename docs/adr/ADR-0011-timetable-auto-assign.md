# ADR-0011: Timetable auto-assign & N-teacher activity blocks

- สถานะ: Accepted
- วันที่: 2026-10-13
- เกี่ยวข้อง: docs/v2/features/timetable.md §3, PLAN_V2_MVP_BUILD.md M5/M6

## บริบท (Context)

- หลัง publish ตารางสอน (CP-SAT) ต้องสร้าง `TeacherClassroomAssignment` ให้อัตโนมัติ
  (ครูประจำชั้น/ประจำวิชา) เพื่อให้ครูเห็นนักเรียนห้องนั้นใน school mode
- กิจกรรมพัฒนาผู้เรียน (ลูกเสือ/ชุมนุม/โฮมรูม) ผูก **N ครู** ต่อบล็อกเดียว —
  ตารางเดิมรองรับแค่ teacher_id + secondary_teacher_id (ครูคู่) ตัวเดียว
- มี assignment ที่ admin ตั้งเอง (manual) อยู่แล้ว — ต้องไม่ทับ/ลบ

## การตัดสินใจ (Decision)

1. **`class_teachers` (JSON array ของ Teacher UUID) ใน `timetable_lesson_blocks`**
   — รองรับ N ครูต่อบล็อกกิจกรรม (engineering checkpoint #1)
2. **Solver ล็อกครูทุกคนใน array ให้อยู่ Time Slot เดียวกัน** (ขยาย teacher set
   ตรวจชน) แต่ **workload คิดคนละ 1 คาบ/สัปดาห์คงที่** ไม่ว่ากี่คนผูกบล็อก
3. **Publish เฉพาะ `school_admin`/`admin`** — preview/confirm ทุก auto-assign
   (PLAN.md risk 2: กัน identity ครู match ผิด)
4. **Auto-assign = UNION กับ manual** — upsert บน unique key
   (teacher_id, classroom, academic_year, semester); เพิ่ม/เลื่อนเป็น primary
   เท่านั้น **ไม่เคยลบ/ลดสิทธิ์** assignment ที่ตั้งเอง
5. **ประจำชั้น** = บล็อก `is_homeroom=True` (หรือบล็อกคาบมากสุดในห้อง) → `is_primary=True`
   · **ประจำวิชา** = ทุก teacher_id + secondary_teacher_id + class_teachers → `is_primary=False`
6. **Re-publish แทนที่ master entries ของเทอมนั้น** (ลบ + insert ใน transaction)
   — rolling horizon (M10) ห้ามแตะตารางนี้ (materialize แยก `daily_schedule_instances`)

## เหตุผล (Why)

- JSON array เรียบง่ายพอสำหรับ N ครู และ DB unique constraint ครอบคลุมแค่
  teacher_id/secondary_teacher_id (NULL distinct) — การชนของ class_teachers
  ต้องบังคับที่ solver อยู่ดี
- Workload คงที่ 1 คาบ/ครู = ภาระงานกิจกรรมไม่ทวีตามจำนวนครู (sro 2.01 มิติ 2)
- Union policy กัน "ครูคู่/ครูพ่วงที่ admin ตั้งเองหายหลัง publish"

## ทางเลือกที่พิจารณา (Alternatives)

- Many-to-Many `timetable_block_teachers` — แยกตารางโปร่งใสกว่า แต่เพิ่ม join
  ทุก query และ JSON array พอรับได้ (อ่านอย่างเดียวจาก solver)
- Replace assignment ทั้งหมดหลัง publish — เร็วกว่า แต่ทำ manual assignment หาย
  (เสี่ยงสูง ถูกปฏิเสธ)

## ผลกระทบ (Consequences)

- `timetable_entries` เก็บ secondary_teacher_id denormalized (solver output)
- N-ครู (class_teachers) ไม่มีคอลัมน์ใน entries — ตรวจชนที่ solver เท่านั้น
- ไฟล์: `plugins/kru/timetable/{solver,preflight,auto_assign}.py`,
  `plugins/kru/models.py` (TimetableLessonBlock.class_teachers),
  `app/api/v1/kru/timetable.py` (publish)
