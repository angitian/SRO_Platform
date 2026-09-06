# v3.0 Checklist — กติกาที่ต้องผ่านทุกจุด (กลุ่ม 3)

> ใช้ตรวจก่อน merge **ทุก** ฟีเจอร์ของ v3.0 (timetable / official-documents / teacher-projects / suite)
> แหล่งกติกา: `.agents/AGENTS.md` (13 ข้อ) · `docs/adr/` · `docs/CODING_CONVENTIONS.md` · `docs/DATA_RETENTION_POLICY.md`

## A. AGENTS.md Rules (บังคับ — ละเมิด = blocking)

- [ ] **ข้อ 1** ตรวจ `docs/DATABASE_SCHEMA.md` + models ก่อนแก้ schema ทุกครั้ง
- [ ] **ข้อ 2** ใช้ `Teacher` entity เดียว — ห้ามสร้าง teacher_profiles ใหม่
- [ ] **ข้อ 3** Zero-knowledge student — `students` ห้าม plaintext ชื่อ/เลขประจำตัว
- [ ] **ข้อ 4** Soft-delete scope — ทุก query filter `is_active` + scope `teacher_id`/`school_id`
- [ ] **ข้อ 5** Pydantic schema ↔ `frontend/types/` ตรง 100% (PR เดียวกัน)
- [ ] **ข้อ 6** Alembic เท่านั้น + backup ก่อน migrate — ห้าม drop/create_all
- [ ] **ข้อ 7** API path ฝั่ง FE ห้ามลงท้าย `/`
- [ ] **ข้อ 8** ทดสอบผ่าน proxy `:3000` ไม่ใช่ `:8000`
- [ ] **ข้อ 9** UUID both-format ทุก query (`_uuid_key` หรือ `in_([str, hex])`)
- [ ] **ข้อ 10** Soft-delete ต้องมี scope isolation (document_id เสมอ)
- [ ] **ข้อ 11** อัปเดต `docs/CODEBASE_MAP.md` §3–4 + module README เมื่อย้าย/สร้างไฟล์หลัก
- [ ] **ข้อ 12** เขียน ADR เมื่อตัดสินใจเรื่องโครงสร้าง/สัญญา/ข้อมูล
- [ ] **ข้อ 13** ไฟล์ใหม่ ≤600 บรรทัด; เกิน → ลง watchlist + แยก

## B. ADR (มีแล้ว 0001–0010 — ต้องใช้เป็นกรอบ)

- [ ] ADR-0001 plugin architecture → feature ใหม่ต้องอยู่ใน `plugins/kru/` ผ่าน interface
- [ ] ADR-0002 deterministic-first → solver/auto-assign/substitute = กฎชัดเจนก่อน LLM
- [ ] ADR-0003 zero-knowledge student → standalone ห้ามมี student data
- [ ] ADR-0004 UUID both-format → + regression test ทุก query ใหม่
- [ ] ADR-0005 Alembic-only → migration ทุก schema change
- [ ] ADR-0006 ทดสอบผ่าน proxy
- [ ] ADR-0007 DOCX parser (อ้างอิง — เอกสารคำสั่งอาจรับ DOCX)
- [ ] ADR-0008 LLM ผ่าน `services/llm/` เท่านั้น
- [ ] ADR-0009 RBAC + RLS school-mode → ทุก endpoint ใหม่
- [ ] ADR-0010 soft-delete scope isolation

**ADR ใหม่ที่ต้องเขียนใน v3.0 (พร้อมโค้ดใน PR เดียวกัน):**
- [ ] `ADR-0011-timetable-auto-assign.md` (Phase B)
- [ ] `ADR-0012-suite-dual-mode.md` (Phase A)
- [ ] `ADR-0013-official-documents.md` (Phase C)

## C. CODING_CONVENTIONS

- [ ] Layer: `api → services → models`; feature module ไม่ import platform code ตรง (ใช้ `SuiteContext`)
- [ ] Docstring มี "Why" สำหรับฟังก์ชัน/โมดูลสาธารณะ
- [ ] ไฟล์ ≤600 บรรทัด (ใหม่) / ลง watchlist (เก่า)
- [ ] Commit prefix ตามขอบเขต (`feat(timetable)`, `fix(docs)`, ...)

## D. RBAC — ทุก endpoint ใหม่ (ทีละฟีเจอร์)

- [ ] Timetable: generate/publish/blocks → `require_role(["school_admin","admin"])`; ดูตาราง → teacher; substitutes → teacher
- [ ] Documents: สร้าง/แท็ก/ดู receipts → school_admin; download → เฉพาะครูที่แท็ก + token หมดอายุ; ดูรายการ → teacher (เห็นที่แท็กตัวเอง)
- [ ] Projects: สร้าง → teacher; อนุมัติ → school_admin/admin; สรุป → school_admin
- [ ] Suite: export → school_admin (standalone); import → admin (platform)
- [ ] **Debate/Assistant: `/kru/assistant/*` → teacher + RBAC; ปิด/ย้าย endpoint `/debate/*` เดิมที่ไม่มี auth (stub)**
- [ ] ทุก query scope `school_id` (AGENTS 4 + ADR-0009)

## E. PDPA / Security

- [ ] ห้าม student data ใน standalone mode + bundle export (validation ปฏิเสธ)
- [ ] เอกสารที่มีชื่อนักเรียน → ตาม retention policy (`docs/DATA_RETENTION_POLICY.md`) + audit
- [ ] download ทุกครั้ง log (`file_activity` + read_receipt)
- [ ] Signed token หมดอายุ — ไม่มี URL ไฟล์เปล่าใน response
- [ ] ไม่ log secrets/ชื่อนักเรียน (audit_sanitize)

## F. Testing (ทุกฟีเจอร์)

- [ ] Regression UUID both-format (ตัวอย่าง: `test_per_user_usage_aggregates_tokens`)
- [ ] ทดสอบผ่าน proxy :3000
- [ ] ครอบ cross-DB (SQLite dev/test + PostgreSQL prod)
- [ ] E2E อย่างน้อย 1 flow หลักต่อฟีเจอร์ (Playwright)
- [ ] Solver: preflight feasibility + INFEASIBLE คืน conflict ที่อ่านรู้เรื่อง
- [ ] **Debate wiring (AI Assistant):** integration test API → orchestrator → `services/llm/` → DB ผ่าน proxy; test ว่าไม่ใช้ stub เดิม
- [ ] **Token budget:** ทุก DRAFT_PROFILE มี limit (agents/rounds/tokens) + test เกิน limit = fail
- [ ] **Benchmark gate:** cost/latency/token-saved/success rate ครบก่อนเปิด (features/ai-teaching-assistant.md §9)
- [ ] **Master plan:** `obec_allocator` กระจาย OBEC ถูก (ตัวชี้วัดครบ/ไม่ซ้ำ — เทียบ curriculum_standards) + ครู review ได้ก่อนร่าง
- [ ] **Coherence:** ร่างแบบ batch และทีละแผน ได้ผลเหมือนกัน (chain จาก master เดียวกัน)
- [ ] **Handoff:** `handoff-preview` แสดงฟิลจากต้นทาง + provenance ครบ (derived_from_id/ฟิล/วันที่); snapshot ไม่ live link
- [ ] **Completeness gate:** คศ.4 unlock เฉพาะต้นทาง done + checklist ครบ + ครูยืนยัน
- [ ] **คศ.4 บท 4:** ผลดึงจาก score DB (`score_analytics`) — ไม่มี field กรอกผลเอง

## G. Docs (ทุกสิ้นเฟส)

- [ ] อัปเดตสถานะใน `docs/v2/README.md` (ตาราง) + `PLAN.md` §5
- [ ] อัปเดต `docs/CODEBASE_MAP.md` (โมดูล/ฟีเจอร์→ไฟล์)
- [ ] `retro` → เขียน ADR/กฎถ้าได้บทเรียนใหม่

---

*ใช้กับทุก PR ใน v3.0 — ถ้าข้อใดไม่เกี่ยวข้องให้ mark N/A พร้อมเหตุผล*
