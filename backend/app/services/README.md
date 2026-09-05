# app/services — Business Logic Layer

## วัตถุประสงค์
ชั้นบริการกลางของ backend — logic ที่ไม่ใช่ HTTP และไม่ใช่ DB model: auth, documents, extraction orchestration, scores, term summary, AI diagnostic, debate, file activity, encryption, SRO, และ **LLM layer**

## ทำไมมีโมดูลนี้
Layered architecture (api → services → models) — ให้ endpoint บาง, logic ทดสอบได้, และหลาย endpoint ใช้ service ร่วมกันได้

## เป็นเจ้าของอะไร (ไฟล์หลัก)
- `auth_service.py` (⚠️ 836) — login/register/token (เรียก app/core/security)
- `document_service.py`, `project_service.py`, `user_service.py` — CRUD หลัก
- `extraction_service.py` — orchestrate pipeline สกัด (ไป core_system/pipeline + plugins/kru)
- `score_extractor.py`, `score_analytics.py` — อ่าน/คำนวณคะแนนจาก Excel
- `term_summary.py` (⚠️ 1,271) — สรุปเทอม (analytics)
- `file_activity.py` — log กิจกรรมไฟล์ (หน้า admin/usage)
- `llm/` — multi-provider LLM (ADR-0008): base/factory/openai/gemini/custom/usage
- `encryption.py` — key management/PDPA (ADR-0003)

## สัญญากับโมดูลอื่น
- **ห้าม import จาก `app/api/`** (ชั้นเดียวเท่านั้นที่เรียกได้)
- เรียก models ผ่าน session ที่ inject มา (FastAPI Depends)
- LLM ทุก call ต้องผ่าน `services/llm/` เท่านั้น

## จุดที่เคยพัง (จำไว้)
- `term_summary.py` และ `auth_service.py` ใหญ่เกิน → แยกทีหลัง
- การ encrypt/decrypt ผิดลำดับ key (re-encryption) เคยพัง → ดู `docs/KEY_RECOVERY.md` + `lib/reencryption.ts` ฝั่ง FE
