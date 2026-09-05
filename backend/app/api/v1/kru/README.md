# app/api/v1/kru — Kru Endpoints (HTTP layer ของ Kru)

## วัตถุประสงค์
HTTP layer สำหรับโดเมน Kru: extraction (ข้อสอบ/แผน), scores (คะแนน), assessment items, analytics, classroom — business logic อยู่ที่ `plugins/kru` + `app/services` ตรงนี้เป็นแค่ router

## ทำไมมีโมดูลนี้
แยก router ออกจาก plugin เพื่อให้ plugin ไม่มี HTTP logic และรวม endpoint ของ Kru ไว้ที่เดียว (เดิมมี `kru.py` ไฟล์เดียว ~545 บรรทัด → แยกเป็นโฟลเดอร์)

## เป็นเจ้าของอะไร
- `_extraction_endpoints.py` (⚠️ 1,088) — upload/สกัดข้อสอบ+แผน
- `_score_endpoints.py` (⚠️ 1,314) — upload/คำนวณคะแนน
- `_assessment_items.py` (⚠️ 1,032) + `_assessment_lesson.py` — จัดการข้อสอบ
- `_extraction_pipeline.py` (⚠️ 1,047) — ประกอบ pipeline (เรียก plugins/kru)
- `analytics.py`, `classroom.py`, `academic_context.py`, `_training_dataset.py`, `_exam_verifier.py`

## สัญญากับโมดูลอื่น
- เรียก service/plugin ด้านล่าง ห้าม implement logic ใน router (ไฟล์ใหญ่ที่มีอยู่ = หนี้ที่ต้องแยกทีหลัง)
- Payload ต้องผ่าน Pydantic schema ใน `plugins/kru/schemas.py` → ตรงกับ `frontend/types/`

## จุดที่เคยพัง (จำไว้)
- ไฟล์ใหญ่ 4 ไฟล์ >1,000 บรรทัด — priority แรกของ MODULARIZATION_PLAN (kru.py เดิมเคยแยกแล้ว)
- UUID both-format (ADR-0004) เจอใน score/assessment backfill
- 429 flood จาก endpoint assessment-items เคยทำ popup ฝั่งหน้าค้าง (เห็นใน git log) — ระวัง rate limit/จำนวน request ต่อหน้า
