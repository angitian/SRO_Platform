# ADR-0008: LLM แบบ multi-provider ผ่าน factory ชั้นเดียว

- สถานะ: Accepted
- วันที่: 2026-09-02 (backfill)

## บริบท (Context)

งาน AI ในระบบมีหลายแบบ (extraction verify, term summary, score analysis, narrative) และ provider มีหลายเจ้า (Gemini ใช้ดีกับภาษาไทย/ถูก, OpenAI บางงานแม่นกว่า, บางหน่วยงานมี custom endpoint) — ถ้า endpoint เรียก SDK ตรงๆ จะเปลี่ยน provider ทีละจุดไม่ได้และนับ usage ไม่ได้

## การตัดสินใจ (Decision)

โค้ดทั้งหมดต้องเรียก LLM ผ่านชั้นเดียว `backend/app/services/llm/`:

- `base.py` — interface กลาง (LLMProvider)
- `openai_provider.py`, `gemini_provider.py`, `custom_provider.py` — implementation
- `factory.py` — เลือก provider ตาม settings/plugin
- `usage.py` — นับ token/cost ทุก call (มีหน้าดูใน admin/usage)

**ห้ามเรียก provider SDK ตรงๆ ใน endpoint/service** (rule อยู่ใน AGENTS.md cross-cutting)

## ผลที่ตามมา (Consequences)

- ดี: สลับ/เพิ่ม provider ได้โดยไม่แตะ business logic; รู้ต้นทุนต่อ user/โรงเรียน (สำคัญต่อ pricing B2B/B2G)
- เสี่ยง: provider API ต่างกัน (schema, rate limit) ต้องมี adapter ดูแล; บางฟีเจอร์พึ่ง prompt เฉพาะ provider
- ต้องจำ: เพิ่ม provider = เพิ่ม class ใน `services/llm/` + ลงทะเบียน factory + test

## ทางเลือกที่ปฏิเสธ (Alternatives)

- เรียก Gemini ตรงๆ ทุกที่ — พังตอนต้องสลับ provider / นับ cost ไม่ได้
- ใช้ framework LLM (langchain) — หนักเกินไปสำหรับงานนี้, ควบคุม prompt/format ยาก
