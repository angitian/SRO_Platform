# ADR-0004: Query UUID แบบ both-format (SQLite 32 vs PG 36 chars)

- สถานะ: Accepted
- วันที่: 2026-09-02 (backfill — ปัญหาเกิดซ้ำหลายครั้ง มี fix ล่าสุดวันนี้)

## บริบท (Context)

`UUID(as_uuid=True)` ถูกเก็บต่างกันตาม DB:
- SQLite: 32 chars **ไม่มี hyphen** (hex เปล่า)
- PostgreSQL: native UUID → stringify มี hyphen (36 chars)

การ query ด้วย `str(uuid)` ตรงๆ (36 chars) จึง **ไม่ match** ใน SQLite → ฟีเจอร์ที่ dev ใช้แต่ SQLite (local test) ทำงาน แต่ค่าออกมา 0/ว่าง หรือ query ผิดคน (เช่น per-user usage แสดง 0 tokens — เพิ่งเจอวันนี้ที่ `admin/control.py`)

## การตัดสินใจ (Decision)

**ห้าม query UUID column ด้วย string ตรงๆ** (AGENTS.md ข้อ 9–10) ทำแบบใดแบบหนึ่ง:

1. normalize ทั้งสองฝั่งเป็นแบบไม่มี hyphen แล้วเทียบกัน:
   ```python
   def _uuid_key(value) -> str:
       return str(value).replace("-", "") if value else ""
   # SQL: func.replace(cast(col, String), "-", "").in_(keys)
   ```
   (pattern ปัจจุบันใน `backend/app/api/v1/admin/control.py`)
2. หรือแปลงเป็น `uuid.UUID` ก่อนแล้ว `in_([str(u), u.hex])` (pattern เดิมใน AGENTS.md)

## ผลที่ตามมา (Consequences)

- ดี: โค้ดเดียวกันรันผ่านทั้ง SQLite (test) และ PostgreSQL (prod) — ไม่มี "test ผ่าน prod พัง"
- เสี่ยง: ลืม normalize ที่ query ใหม่ → ต้องมี regression test ต่อ query ที่แตะ UUID (ดู `backend/tests/test_api/test_admin_control.py::test_per_user_usage_aggregates_tokens`)
- ต้องจำ: endpoint/query ใหม่ที่ filter ด้วย UUID ต้อง normalize + เขียน test

## ทางเลือกที่ปฏิเสธ (Alternatives)

- บังคับใช้ PostgreSQL ใน test ด้วย — เสียเวลาทดสอบ/ต้องมี infra; ยังไม่คุ้มตอนนี้
- ใช้แค่ `str()` แล้วยอมให้ SQLite พลาด — ปฏิเสธ เพราะ dev ใช้ SQLite ทดสอบทุกวัน
