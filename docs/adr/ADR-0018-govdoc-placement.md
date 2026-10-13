# ADR-0018: GovDoc placement & SmartDoc connector dedupe

- สถานะ: Accepted
- วันที่: 2026-10-13
- เกี่ยวข้อง: docs/v2/features/govdoc-engine.md, PLAN_V2_MVP_BUILD.md M4

## บริบท (Context)

- PLAN M4 เปิดสองทางเลือก: `plugins/govdoc/` (เต็มรูปแบบตาม govdoc-engine.md) หรือ
  `plugins/kru/govdoc_extract/` (เบา) — ต้องตัดสินใจ placement
- Connector (GovDoc → ปฏิทิน/งาน) ต้องไม่สร้าง event/task ซ้ำเมื่อ confirm ซ้ำ

## การตัดสินใจ (Decision)

1. **`plugins/govdoc/`** (ตาม govdoc-engine.md — superset ของ official-documents)
   — M4 ส่งเฉพาะ `school_documents` + extraction; `document_templates` (BYOT M2)
   และ `teacher_duties` มาในรอบถัดไป (`template_id` เก็บ nullable ไว้)
2. **Extraction = deterministic-first** (anchors + regex + Thai locale) —
   LLM เป็น suggestion pass + HITL ยืนยัน (ADR-0002/0008)
3. **Connector dedupe = `event_metadata.smartdoc_id` / `source_smartdoc_id`**
   — re-confirm ไม่ duplicate (ทดสอบแล้วใน integration)
4. **ขอบเขต M4:** .docx เท่านั้น (mammoth raw text); PDF/OCR เป็น M7

## เหตุผล (Why)

- govdoc-engine.md เป็นแผนรายละเอียดสุด (ตาราง/API/flow) — วางตามแผน ลด rework
- placement ใน plugin แยก (ไม่ใช่ kru) กัน domain สับสน (kru = การเรียน, govdoc = เอกสารราชการ)
- smartdoc_id เป็น natural key ที่ไม่ซ้ำ + กันซ้ำได้ทั้ง 2 ทิศ (event/task)

## ผลกระทบ (Consequences)

- `app/models/__init__.py` import `plugins.govdoc.models` (metadata registry —
  conftest/alembic/app เห็นตารางพร้อมกัน)
- ไฟล์: `plugins/govdoc/{models,thai_locale,extraction}.py`,
  `app/api/v1/kru/govdoc.py`, `plugins/kru/mission_control/smartdoc_connector.py`
