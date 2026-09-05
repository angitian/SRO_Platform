# plugins/kru — Kru Teacher Plugin (โดเมนครู)

> อ่านก่อน: งานใดก็ตามที่เกี่ยวกับ "ครู/ห้องเรียน/ข้อสอบ/แผนการสอน/คะแนน" อยู่ที่นี่เป็นหลัก

## วัตถุประสงค์
Plugin โดเมนครู (Kru = ครู) — หัวใจของระบบ: สกัดข้อสอบ/แผนการสอน, วิเคราะห์, เก็บคะแนน, รายงาน ทำงานผ่าน framework `plugins/base` โดยไม่แตะ core

## ทำไมมีโมดูลนี้
ADR-0001: แยกโดเมนครูออกจาก core เพื่อให้งานที่เติบโตเร็วไม่ทำให้ core พัง และหา context ได้ในที่เดียว

## เป็นเจ้าของอะไร
- โมเดล DB ของ Kru: `models.py` (Teacher, AcademicContext, ExamBatch, AssessmentItem, Student, LLMUsageLog...) + `schemas.py`
- Document processors: `document_processor.py`, `docx_payload.py`, `lesson_plan_parser.py`, `extraction_validator.py`, `llm_verifier.py` (ADR-0002, ADR-0007)
- Analytics: `analytics_engine.py`, `performance_tracker.py` (⚠️ 1,401 บรรทัด — ควรแยก)
- Curriculum/OBEC: `curriculum_importer.py`, `obec_db.py`
- Exporters: `docx_exporter.py`, `pdf_exporter.py`
- Prompts: `prompts.py` (รวม prompt LLM ทั้งหมดของ Kru)

## สัญญากับโมดูลอื่น
- เรียกผ่าน `kru_plugin.py` (entry point ของ framework)
- endpoint อยู่ที่ `backend/app/api/v1/kru/` — plugin นี้ไม่ควรมี HTTP logic
- ใช้ LLM ผ่าน `app/services/llm/` เท่านั้น (ADR-0008)

## จุดที่เคยพัง (จำไว้)
- UUID both-format (ADR-0004) — assessment item backfill เคยพังเพราะ format ต่างกัน
- Soft-delete รั่วข้าม document (ADR-0010)
- `performance_tracker.py` ใหญ่เกิน → ดู `MODULARIZATION_PLAN.md`
