# ADR-0001: สถาปัตยกรรม Plugin (base framework + kru domain)

- สถานะ: Accepted
- วันที่: 2026-09-02 (backfill — ตัดสินใจจริงช่วง พ.ค.–มิ.ย. 2026)

## บริบท (Context)

ระบบมี "แกน" (core) ที่ควรเสถียร และ "โดเมนครู" (Kru) ที่เติบโตเร็วมาก (exam extraction, lesson plan, gradebook, analytics) งาน Kru ที่เข้ามาใหม่ต้องไม่ทำให้ core พัง และควรแยกโค้ดต่อ plugin ไว้ด้วยกันเพื่อให้หา context ได้ในที่เดียว

## การตัดสินใจ (Decision)

แยกเป็น 3 ชั้น (เห็นในโครงสร้างจริง):

- `backend/plugins/base/` — framework: `plugin_registry.py`, `plugin_manager.py`, `events.py`, `coordination.py`, `config.py`, `plugin_interface.py` — ใครจะทำ plugin ต้อง implement ผ่าน interface นี้
- `backend/plugins/kru/` — โดเมนครู: models, schemas, document_processor, docx_payload, extraction_validator, llm_verifier, analytics_engine, performance_tracker, exporters — โค้ดทั้งหมดของ Kru อยู่ในนี้
- `backend/core_system/` — ส่วนกลางที่ plugin ไม่ควรแก้: pipeline, sro_core, agent_core, cache, resources

หลักจาก FINAL_REPORT: "**Plugin ไม่ใช่ core** — ทุกอย่างอยู่ใน `plugins/kru/` core ไม่ถูกแตะ"

## ผลที่ตามมา (Consequences)

- ดี: งาน Kru ใหม่ไม่ทำให้ core เสี่ยง; หาโค้ดของฟีเจอร์ Kru ได้ในโฟลเดอร์เดียว (locality)
- เสี่ยง: ถ้าไม่บังคับขอบเขตการ import (เช่น plugin import กันเอง) จะค่อยๆ กลายเป็นสปาเก็ตตี้ — ยังไม่มี import-linter (ติดตั้งทีหลังได้)
- ต้องจำ: ห้ามสร้างโดเมนใหม่โดยไม่ทำเป็น plugin; ต้องมี `kru_plugin.py` เป็น entry point

## ทางเลือกที่ปฏิเสธ (Alternatives)

- โค้ด Kru ยัดเข้า `app/` ตรงๆ — ปฏิเสธเพราะ core จะพองและพังง่าย (เห็นจากประวัติว่า core เคยโดนแตะแล้วมี bug)
- แยกเป็น microservice — ยังเล็กเกินไป ต้นทุน ops สูง
