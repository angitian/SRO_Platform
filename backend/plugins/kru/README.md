# plugins/kru — Kru Teacher Plugin (โดเมนครู)

> อ่านก่อน: งานใดก็ตามที่เกี่ยวกับ "ครู/ห้องเรียน/ข้อสอบ/แผนการสอน/คะแนน" อยู่ที่นี่เป็นหลัก

## วัตถุประสงค์
Plugin โดเมนครู (Kru = ครู) — หัวใจของระบบ: สกัดข้อสอบ/แผนการสอน, วิเคราะห์, เก็บคะแนน, รายงาน โดยไม่แตะ core

## ทำไมมีโมดูลนี้
ADR-0001: แยกโดเมนครูออกจาก core เพื่อให้งานที่เติบโตเร็วไม่ทำให้ core พัง และหา context ได้ในที่เดียว

## เป็นเจ้าของอะไร (อัปเดต 2026-10-02 — หลัง refactor)
- โมเดล DB ของ Kru: `models.py` (Teacher, AcademicContext, ExamBatch, AssessmentItem, Student, LLMUsageLog...) + `schemas.py`
- Document processors: `document_processor.py`, `docx_payload.py`, `exam_parser_core.py` (deterministic core — parsing Phase 3), `extraction_validator.py`, `llm_verifier.py` (ADR-0002, ADR-0007)
- Curriculum/OBEC: `curriculum_importer.py`, `obec_db.py`
- Exporters: `docx_exporter.py`, `pdf_exporter.py` (+ templates/)
- Prompts: `prompts.py` (รวม prompt LLM ทั้งหมดของ Kru)
- Analytics/report **ไม่ได้อยู่ที่นี่แล้ว** — ย้ายไป `app/services/` (`score_analytics.py`, `score_extractor.py`, `ai_diagnostic.py`, `term_summary.py`) ตาม refactor
- Plugin entry point **ย้ายไป** `app/services/plugins/kru_plugin.py` (plugins/base เดิมถูกรวมเข้า `app/services/plugins/`)

## สัญญากับโมดูลอื่น
- Plugin framework อยู่ที่ `app/services/plugins/` (base.py, custom_plugin.py, kru_plugin.py)
- endpoint อยู่ที่ `backend/app/api/v1/kru/` — plugin นี้ไม่ควรมี HTTP logic
- ใช้ LLM ผ่าน `app/services/llm/` เท่านั้น (ADR-0008)
- ฟีเจอร์ใหม่ที่เป็น shared (template_engine/BYOT, document_templates) → วางที่ core `app/services/` + `app/models/` (ดู govdoc-engine.md §4.3/§6)

## จุดที่เคยพัง (จำไว้)
- UUID both-format (ADR-0004) — assessment item backfill เคยพังเพราะ format ต่างกัน
- Soft-delete รั่วข้าม document (ADR-0010)
- README เก่าอ้างถึง `analytics_engine.py`/`performance_tracker.py`/`lesson_plan_parser.py`/`kru_plugin.py` (ในโฟลเดอร์นี้) — ไฟล์ถูกลบ/ย้ายใน refactor แล้ว ห้ามอ้างซ้ำ
