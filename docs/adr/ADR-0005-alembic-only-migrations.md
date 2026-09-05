# ADR-0005: Alembic เป็นทางเดียวสำหรับ schema change

- สถานะ: Accepted
- วันที่: 2026-09-02 (backfill — ตัดสินใจจริงช่วง P1, FINAL_REPORT)

## บริบท (Context)

ช่วงแรกมี schema drift — บางทีใช้ `create_all` บางทีรันสคริปต์ตรง (เช่น `recreate_kru_tables.py`, `run_migration_sql.py`) ทำให้:
- ตาราง/column ไม่ตรงกับ model → runtime error ตอน query
- สคริปต์ drop/recreate ทำให้ **ข้อมูลหาย** (โดยเฉพาะข้อมูลนักเรียน/ข้อสอบจริง)

## การตัดสินใจ (Decision)

**Alembic เป็นทางเดียว** (AGENTS.md ข้อ 6, FINAL_REPORT: "Alembic เป็นทางเดียว — กำจัด `create_all` drift"):

- ทุก schema change → `alembic revision --autogenerate` → review → `alembic upgrade head`
- ก่อน migrate ต้อง `python scripts/backup_db.py` เสมอ
- ห้ามรันสคริปต์ destructive (`DROP TABLE`, recreate) กับ DB ที่ไม่ใช่ test
- มี skill กำกับ: `.agents/skills/db_migration/SKILL.md`

## ผลที่ตามมา (Consequences)

- ดี: schema ตามรอยได้ (history), rollback ได้, ข้อมูลไม่หาย, dev/PG ใช้ migration ชุดเดียวกัน
- เสี่ยง: autogenerate ผิดบางกรณี (rename, type change) → ต้อง review ทุก migration
- ต้องจำ: ไฟล์ใน `backend/alembic/versions/` คือประวัติ — ห้ามแก้ไฟล์ migration ที่ release ไปแล้ว (สร้างใหม่แทน)

## ทางเลือกที่ปฏิเสธ (Alternatives)

- `create_all` — ใช้ได้แค่ test DB ใหม่; กับ prod ทำให้ drift
- สคริปต์ SQL ตรง — เห็นใน repo หลายตัว (`run_*_migration.py`) และเป็นต้นตอของข้อมูลหาย/ไม่ตรง schema
