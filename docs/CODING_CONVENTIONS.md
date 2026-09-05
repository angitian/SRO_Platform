# SRO App V2 — Coding Conventions (กติกาโค้ดที่อิงเหตุผลจริง)

> เอกสารนี้คือกติกาประจำโปรเจค **แต่ละข้อมีเหตุผล + ลิงก์ไฟล์จริง** — ต่างจาก generic guideline
> ลำดับการอ่าน: `AGENTS.md` (กฎบังคับ) → เอกสารนี้ (แนวทาง) → `docs/adr/` (ทำไมถึงเป็นแบบนี้)
> ใช้คู่กับ `docs/CODEBASE_MAP.md` (อะไรอยู่ที่ไหน) และ module README (โมดูลทำไมมี)

---

## 1. หลักการ (Principles)

| # | หลักการ | ความหมาย | มาจากปัญหา |
|---|---|---|---|
| P1 | **Locality** — context ของฟีเจอร์อยู่ในที่เดียว | โค้ดที่เกี่ยวข้องกันอยู่โฟลเดอร์เดียวกัน (plugin = โดเมน) | หา context ไม่เจอต้องสแกนทั้งโปรเจค |
| P2 | **Why > What** — เขียนเหตุผลไม่ใช่แค่วิธี | docstring/ADR บอก "ทำไม" เสมอ | ลืมว่าทำไมถึงเขียนฟังก์ชันนี้ |
| P3 | **Deterministic first** — AI เป็นตัวสุดท้าย | ใช้กฎ/โครงสร้างก่อน เรียก LLM เฉพาะที่ติด (ADR-0002) | LLM-first แพง/ช้า/ผลไม่ซ้ำ |
| P4 | **Contract เดียว** — schema คือสัญญา | Pydantic = TS types = จริงเสมอ | FE/BE drift (AGENTS.md ข้อ 5) |
| P5 | **Test = เอกสารพฤติกรรม** | เขียน test บอกเจตนา + regression จากบั๊กจริง | บั๊กเดิมกลับมาเกิดซ้ำ |

---

## 2. กติกาโครงสร้าง (Structure)

### 2.1 ชั้น (Layering) — ห้าม import ผิดทาง
```
app/api/  →  app/services/  →  app/models/
                    ↓
core_system/  ←  plugins/ (ผ่าน interface ของ plugins/base)
```
- `app/services/` **ห้าม** import จาก `app/api/`
- `plugins/kru/` **ห้าม** import ข้ามโดเมน/import core ตรง (ใช้ event/interface ของ `plugins/base`)
- LLM ทุก call ผ่าน `app/services/llm/` เท่านั้น (ADR-0008) — **ห้ามเรียก provider SDK ใน endpoint/service อื่น**
- ยังไม่มี import-linter บังคับ → ใช้ code review ตรวจ; ถ้าเริ่มพลาดบ่อยให้ติดตั้ง `import-linter` (Python) + `dependency-cruiser` (TS)

### 2.2 นโยบายขนาดไฟล์ (File size policy)
- **เป้า: ไฟล์ ≤ 400–600 บรรทัด** — เกิน = สัญญาณว่าไฟล์ทำหลายหน้าที่
- ไฟล์ใหม่เกิน 600 → ต้องแยกเป็นโมดูลย่อยตั้งแต่แรก
- ไฟล์เก่าที่เกิน → อยู่ใน watchlist `docs/CODEBASE_MAP.md` §6 + blueprint `MODULARIZATION_PLAN.md`; แยกทีละไฟล์ตามลำดับ (ใหญ่สุดก่อน)
- ปัจจุบันมีไฟล์เกิน 600 อยู่ ~25 ไฟล์ทั้งสองฝั่ง (ใหญ่สุด `workspace/page.tsx` 2,514)

### 2.3 ไฟล์ใหม่ของโมดูล
- โมดูลใหม่ (โฟลเดอร์ที่มีบทบาทใหม่) → ต้องมี `README.md` (วัตถุประสงค์/ทำไมมี/เจ้าของอะไร/สัญญา) + ลงดัชนีใน `CODEBASE_MAP.md` §3

---

## 3. กติกาโค้ด (Code)

### 3.1 UUID — ห้าม query ด้วย string ตรงๆ (AGENTS.md ข้อ 9–10, ADR-0004)
```python
# ถูก: normalize ทั้งสองฝั่ง
def _uuid_key(value) -> str:
    return str(value).replace("-", "") if value else ""
# หรือ:  convert เป็น uuid.UUID แล้ว query both formats
doc_uuid = uuid.UUID(document_id)
AssessmentItem.document_id.in_([str(doc_uuid), doc_uuid.hex])
```
- **ห้าม**: `Document.project_id == "some-uuid-string"` ตรงๆ
- ทุก query ที่ filter UUID ต้องมี regression test (ดู `test_per_user_usage_aggregates_tokens`)

### 3.2 Soft-delete — ต้อง scope เสมอ (ADR-0010)
- filter `is_active == True` + scope (`document_id`/`teacher_id`/`school_id`)
- **ห้าม** soft-delete ด้วย `lesson_plan_id` อย่างเดียว

### 3.3 Zero-knowledge student data (ADR-0003)
- `students` **ห้าม** column plaintext ชื่อ/เลขประจำตัว — ใช้ `anonymized_id` + `encrypted_name`
- แตะ student data = ทำตาม skill `pdpa-compliance`

### 3.4 API contract — schema คือความจริงเดียว (AGENTS.md ข้อ 5)
- เปลี่ยน Pydantic schema → อัปเดต `frontend/types/` ใน PR เดียวกัน
- อนาคต: generate TS types จาก `/openapi.json` (openapi-typescript) เพื่อตัด drift

### 3.5 Docstring ต้องมี "Why" สำหรับฟังก์ชัน/โมดูลสาธารณะ (P2)
```python
def compute_score_bands(scores):
    """คำนวณช่วงคะแนน (0-6, 7-9, 10-12)

    Why: เกณฑ์ สพฐ. ใช้ 12 ระดับ ไม่ใช่ 10 — อย่าเปลี่ยน band
    โดยไม่เช็ค docs/OBEC_INTEGRATION_DESIGN.md
    """
```
- ถ้าฟังก์ชันมีเหตุผลที่ไม่ obvious (business rule, งานแฮ็ก DB dialect) → ต้องมี Why
- โมดูล: docstring แรกของไฟล์บอก "โมดูลนี้ทำอะไร + ทำไมมี"

### 3.6 เทคนิคที่พบบ่อย
- Query UUID ด้วย `func.replace(cast(col, String), "-", "")` สำหรับ cross-DB (ดู `admin/control.py`)
- API path ฝั่ง FE **ห้ามลงท้าย `/`** (AGENTS.md ข้อ 7) — proxy redirect drop Authorization
- ทดสอบผ่าน `:3000` ไม่ใช่ `:8000` (AGENTS.md ข้อ 8, ADR-0006)

---

## 4. กติกา Docs (Maintenance)

| เมื่อไหร่ | ต้องทำ |
|---|---|
| ฟีเจอร์ใหม่/ย้ายไฟล์หลัก | อัปเดต `docs/CODEBASE_MAP.md` §3–4 (ดัชนีฟีเจอร์ → ไฟล์) |
| ตัดสินใจทางสถาปัตยกรรม/สัญญา/ข้อมูล | เขียน ADR ใหม่ใน `docs/adr/` (template ใน README) |
| สร้างโมดูลใหม่ | สร้าง `README.md` ของโมดูล |
| เจอบั๊กที่เป็นบทเรียน | เพิ่ม rule ใน `AGENTS.md` (แบบ reactive ที่มีอยู่) หรือ ADR ถ้าเป็นการตัดสินใจ |
| เปลี่ยน schema | อัปเดต `docs/DATABASE_SCHEMA.md` + Alembic migration (ADR-0005) |
| ไฟล์ใหม่ >600 บรรทัด | ลง watchlist `CODEBASE_MAP.md` §6 |

**หลัก: เอกสารสั้นและชี้โค้ดจริง** — README ≤40 บรรทัด, ADR ≤60 บรรทัด, ถ้าเขียนเกินแสดงว่าไม่เข้าใจจริง

---

## 5. กติกา Workflow

- **Commit prefix ตามขอบเขต** ให้ git log เล่าเรื่องเอง:
  `feat(kru-exam)`, `fix(admin-usage)`, `refactor(score-upload)`, `docs(codebase-map)`, `test(admin-control)`
- เปลี่ยน parser/LLM prompt → รัน benchmark (`docs/DOCX_PDF_BENCHMARK.md`) ก่อน merge
- ก่อน merge: skill `code-review` (เช็ค AGENTS.md rules + docs อัปเดต) → skill `qa` (pytest+Jest+E2E ผ่าน proxy)

---

## 6. ข้อห้ามเด็ดขาด (Hard NO)

1. **ห้าม** เก็บ plaintext ชื่อนักเรียน / log secrets / commit `.env` จริง
2. **ห้าม** `create_all` / สคริปต์ drop table ใน prod (ADR-0005)
3. **ห้าม** เรียก LLM SDK ตรงนอก `services/llm/`
4. **ห้าม** แก้ migration ที่ release ไปแล้ว — สร้างไฟล์ใหม่
5. **ห้าม** soft-delete โดยไม่มี scope
6. **ห้าม** ลบ "Why" comment/docstring เมื่อ refactor (ถ้าไม่รู้ว่าทำไมถึงมี ให้ถามก่อน)
