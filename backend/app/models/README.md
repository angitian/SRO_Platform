# app/models — Core Database Models

## วัตถุประสงค์
SQLAlchemy models ของ core (28 tables) — user, project, document, extraction_run, plugin, sro/entity/knowledge_graph/text_chunk, teacher_profile, audit_log, file_activity_log

> โมเดลของ Kru อยู่ที่ `plugins/kru/models.py` ไม่ใช่ที่นี่ (ดู ADR-0001)

## ทำไมมีโมดูลนี้
Single source of truth ของ schema — ทุก migration ต้องอิงที่นี่ (ADR-0005) + blueprint ใน `docs/DATABASE_SCHEMA.md`

## เป็นเจ้าของอะไร
- `user.py` — users (email/username/role/is_superuser + soft-delete fields)
- `document.py`, `project.py` — เอกสาร/โปรเจค
- `extraction_run.py` — ประวัติการสกัด (LLM provider/model ถูกบันทึกที่นี่)
- `sro.py`, `entity.py`, `knowledge_graph.py`, `text_chunk.py` — knowledge graph
- `teacher_profile.py` — profile ครู (⚠️ ห้ามสร้าง entity ใหม่แทน `plugins/kru` Teacher)
- `audit_log.py`, `file_activity_log.py` — logs

## สัญญากับโมดูลอื่น
- schema เปลี่ยน → ต้อง Alembic migration (ห้าม create_all) + อัปเดต `docs/DATABASE_SCHEMA.md`
- Pydantic schemas ใน `app/schemas/` ต้องตรงกับ models เหล่านี้

## จุดที่เคยพัง (จำไว้)
- UUID both-format (ADR-0004) — SQLite vs PG เก็บต่างกัน
- Zero-knowledge student data (ADR-0003) — ห้ามเพิ่ม column plaintext ชื่อนักเรียน
- Soft-delete scope (ADR-0010)
- migration ไฟล์เก่าใน `alembic/versions/` ห้ามแก้หลัง release
