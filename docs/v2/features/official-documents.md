# Feature: ระบบเอกสารคำสั่ง (Official Documents)

> ⚠️ **superseded:** เอกสารนี้กลายเป็น **distribution sub-module** ของ [govdoc-engine.md](govdoc-engine.md) (Phase I — GovDoc Engine)
> ตารางเอกสาร/ไฟล์/ลายเซ็น ถูกรวมเข้ากับ GovDoc (`school_documents` เป็น master) — ส่วนที่เหลือของแผนนี้คือ distribution workflow: แท็กครู/read_receipts/download_tokens/substitutes

> แผนย่อยของ [PLAN.md](../PLAN.md) Phase C

## 1. วัตถุประสงค์
ระบบออกเอกสารคำสั่งโรงเรียน: **แท็กชื่อครู** → แจ้งเตือน → ลิงก์ดาวน์โหลด (หมดอายุ) → บันทึกการอ่าน/ดาวน์โหลด (**ใช้ประเมินรายคนตอนจบเทอม**) + **เชื่อมตารางสอน** รู้ว่าคำสั่งครอบวันไหน แล้ว**หาครูสอนแทน**ได้

## 2. Data Model (ใหม่ใน `plugins/kru/models.py`)

| ตาราง | คอลัมน์หลัก | FK |
|---|---|---|
| `official_documents` | school_id, title, doc_type, effective_from, effective_to, file_path, file_hash, mime_type, file_size, created_by | → school, users |
| `official_document_tags` | document_id, teacher_id | → official_documents, teachers (unique คู่) |
| `document_read_receipts` | document_id, teacher_id, action (view/download), ip_address, user_agent, created_at | → official_documents, teachers |
| `download_tokens` | document_id, token_hash, expires_at, created_by | → official_documents (signed link) |

## 3. งาน Backend

- **ไฟล์:** เก็บใน `uploads/official_docs/` — metadata ในตาราง (pattern `DocumentAsset`); hash SHA-256 กันซ้ำ
- **Download:** endpoint `GET /kru/documents/{id}/download?token=...` — ตรวจ token หมดอายุ → `FileResponse` + path guard (copy `_assessment_items.py:621`) + **บันทึก read_receipt + file_activity** (audit)
- **แจ้งเตือน:** สร้าง `notifications` (ดู infra ด้านล่าง) — เมื่อออกเอกสาร → push ถึงครูที่ถูกแท็กผ่าน websocket
- **API** (RBAC ทุก endpoint):
  - `POST /kru/documents` — สร้าง + อัปโหลด + แท็กครู (school_admin)
  - `GET /kru/documents` — รายการ (teacher เห็นเฉพาะที่แท็กตัวเอง + ของโรงเรียนถ้า school mode)
  - `GET /kru/documents/{id}/download` — signed link
  - `GET /kru/documents/{id}/receipts` — สรุปการอ่าน/ดาวน์โหลดรายคน (school_admin — **ใช้ประเมินรายคน**)
  - `GET /kru/documents/{id}/substitutes?date&period` — หาครูแทนช่วงวันที่คำสั่งครอบคลุม (query `timetable_entries`)
- **Substitute matching (deterministic-first, ADR-0002):** ครูในโรงเรียนเดียวกัน สอนวิชาเดียวกัน + ว่างในคาบนั้น (ไม่มี entry ซ้อน) → LLM แนะนำเพิ่มผ่าน `services/llm/` (เป็น suggestion)

## 4. Frontend
- หน้า `frontend/app/plugins/kru/documents/` — รายการเอกสาร, สร้างเอกสาร+แท็กครู, badge แจ้งเตือน
- ปุ่มดาวน์โหลดใช้ token (เรียก API → ได้ URL) — ไม่เปิดไฟล์ตรง
- หน้า receipts (ตารางครู × อ่าน/ดาวน์โหลด/วันเวลา)
- แจ้งเตือน: ต่อ `lib/realtime/notification-system.ts` (รับ push จาก websocket)

## 5. จุดเชื่อมกับระบบเดิม
- `timetable_entries` (ใหม่ Phase B) ← หาครูแทน
- `services/file_activity.py` + `audit_log` ← log download
- `frontend/lib/realtime/*` + `websocket.ts` ← push แจ้งเตือน
- `Teacher` ← แท็ก (ชื่อครูใช้ `full_name` — ชื่อครูไม่ใช่ student data)

## 6. Acceptance Criteria
- [ ] สร้างเอกสาร + แท็กครู 5 คน → ทั้ง 5 ได้แจ้งเตือน (websocket) + เห็นในรายการ
- [ ] ลิงก์ดาวน์โหลดหมดอายุแล้วใช้ไม่ได้ (403) + ทุก download มี receipt
- [ ] `substitutes?date` คืนรายชื่อครูที่ว่างจริง (เทียบ timetable) — ไม่มีคาบซ้อน
- [ ] ห้ามดึงเอกสารข้ามโรงเรียน (403) — scope school_id ทุก query
- [ ] เอกสารที่มีชื่อนักเรียนในไฟล์ → ต้องมี warning + ตามนโยบาย retention (PDPA)

## 7. ประมาณการ
Models + file + download + receipts: ~1–2 wk · Notifications backend: ~1 wk · Substitutes + UI: ~2 wk (คนเดียว + AI)

## 8. ADR ที่ต้องเขียน
`ADR-0013-official-documents.md` — สิทธิ์อ่าน/แท็ก, นโยบาย retention เอกสาร, signed token, การ audit
