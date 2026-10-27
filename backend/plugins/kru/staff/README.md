# plugins/kru/staff — Staff Directory & Term Assignments (ทะเบียนบุคลากรและภาระงานสอน)

## วัตถุประสงค์ (Why)

โมดูลบริหารฝ่ายบริหารโรงเรียน: จัดการ master roster ของครู + snapshot ภาระงาน
รายเทอม (ห้องประจำชั้น รายวิชา คาบ/สัปดาห์) พร้อมโคลนข้ามเทอม 1 คลิก
(ADR-0020 — dual-layer: `teachers` = master profile, ตารางใหม่ = term snapshot)

## ไฟล์

| ไฟล์ | บทบาท |
|---|---|
| `models.py` | 3 ตาราง: `teacher_term_assignments` + `teacher_homeroom_assignments` + `teacher_subject_assignments` (ลงทะเบียนใน `app/models/__init__.py` เพื่อให้ alembic เห็น) |
| `schemas.py` | Pydantic contracts — ต้องตรงกับ `frontend/types/staff-assignment.ts` 100% (AGENTS 5) |
| `service.py` | Business logic: upsert teacher/classroom (deterministic, ADR-0002), batch-save (1 transaction + per-row savepoint soft-fail), clone-term, save-single + seam `sync_lesson_blocks()` (Phase 2) |
| `views.py` | Read views: roster, term workload (NORMAL/OVERLOAD/UNDERLOAD), term history — แยกจาก service.py เพื่อให้ ≤600 บรรทัด (AGENTS 13) |

## API (prefix `/kru` — `app/api/v1/kru/staff_assignments.py`)

| Endpoint | หน้าที่ | RBAC |
|---|---|---|
| `GET /staff/teachers` | ทะเบียนครูทั้งโรงเรียน (+q ค้นหา) | school_admin / academic_head / admin |
| `GET /staff/assignments?academic_year&term` | ภาระงานรายเทอม + workload status | เหมือนกัน |
| `GET /staff/assignments/terms` | รายการ snapshot (ประวัติเทอม) | เหมือนกัน |
| `POST /staff/assignments/batch-save` | Grid/Excel ingestion (atomic upsert) | + write access |
| `POST /staff/assignments/clone-term` | โคลนภาระงานข้ามเทอม | + write access |
| `POST /staff/assignments/single` | CRUD เดี่ยว (TeacherFormModal) | + write access |

## กติกาที่ต้องจำ

- **Deterministic matching:** ครู match ด้วย teacher_code/employee_id → email →
  ชื่อ-นามสกุลเป๊ะ **ภายในโรงเรียน**; ห้อง match ชื่อเป๊ะใน (school, year, term)
  แล้วสร้างถ้าไม่มี — ห้ามเดา (ADR-0002)
- **Email auto-link (ADR-0020 v2):** grid คอลัมน์ 11 (อีเมล, optional — paste 10
  คอลัมน์เดิมยังใช้ได้) — ถ้าเจอ `User` ด้วย email → ผูก `Teacher.user_id` (1:1);
  User ที่ผูกครูอื่นแล้ว → row error soft-fail
- **School-context resolution (`resolve_school_context`):** Teacher profile เป็นหลัก;
  manager roles (school_admin/academic_head/admin) ที่ไม่มี Teacher หรืออยู่ใน
  UNASSIGNED school → fallback ไป school เดียวที่ `school_mode_enabled=True`
  (0/หลาย → 403 ข้อความชี้ทางแก้) — ห้าม auto-create ลง UNASSIGNED
- **Grid = source of truth:** batch-save แทนที่ children ของเทอม (แถวที่ลบออก
  จะหายไป); แถวที่ error → soft-fail รายงาน `{row, message}` ไม่พังทั้ง batch
- **Paste preview:** paste/upload → สรุป (แถวที่อ่านได้/ไม่ครบ/ซ้ำ) → ยืนยันก่อน
  เพิ่ม — ตารางยาวเท่าไรก็อ่านครบ (ไม่มี limit)
- **Header-aware import (v3):** ตรวจ header (strong marker ≥2) → map ตามหัว
  คอลัมน์ (ชื่อครู/ครูผู้สอนร่วม/วิชา/ห้องเรียน/คาบคู่/อีเมล); ชื่อเดียว (ไม่มี
  นามสกุล) ใช้ได้; รหัสวิชา optional → `derive_subject_code`; วิชา→สาระ auto-map
- **Merge ครูซ้ำ:** `POST /kru/staff/teachers/merge` — ย้าย/รวม term snapshot +
  children (ข้ามซ้ำตาม unique key), soft-delete source; UI = Roster checkbox +
  TeacherMergeModal (ต้องยืนยันก่อน)
- **ปิดใช้งานครู:** `POST /kru/staff/teachers/{id}/deactivate` — soft-delete
  (ข้อมูลประวัติยังอยู่); ครูที่ปิดแล้วจะ **ไม่โผล่ในตารางภาระงาน** (views filter)
  แต่ยังแสดงใน roster ด้วย badge "ปิดใช้งาน"
- **ลบถาวร:** `DELETE /kru/staff/teachers/{id}` — ลบครู + ภาระงานทั้งหมด
  (explicit ตามลำดับ, UUID ใช้ .hex — AGENTS 9); classrooms ย้ายให้ครูคนแรกที่เหลือ;
  admin + school_admin
- **Term versioning (v4):** ตาราง `term_snapshots` — ทุกการบันทึกแก้เทอม = version ใหม่
  (เทอม 1, 1-1, 1-2...) พร้อม audit (created_by_name/created_at);
  `GET /staff/assignments?revision_no=N` ดูเวอร์ชันเก่า; ประวัติเทอม tab แสดงทุก version
- **WHAT vs WHEN:** ทะเบียน = วิชา/ชั้น/ภาระ (คาบ/สัปดาห์ = ภาระที่อนุมัติ, คิด
  workload); ตารางสอน = วัน/คาบ; seam `sync_lesson_blocks()` รอ Phase 2
- **UUID:** คอลัมน์เป็น typed UUID — query ด้วย `uuid.UUID` object เสมอ (AGENTS 9)

## ฝั่ง frontend

`app/plugins/kru/staff/` + `components/staff/*` + `lib/staff-tsv.ts` +
`types/staff-assignment.ts` — การ์ด App Directory id `staff-directory`
(category ADMIN, SCHOOL_LICENSE, route `/plugins/kru/staff`)
