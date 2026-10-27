# Feature: GovDoc Engine — สกัด/แปลงเอกสารราชการไทย (Round-trip Smart Hub)

> แผนย่อยของ [PLAN.md](../PLAN.md) **Phase I** (ใหม่) · **superset** ของ [official-documents.md](official-documents.md) (Phase C — กลายเป็น distribution sub-module) · Dual-mode ตาม [suite-dual-mode.md](suite-dual-mode.md) (Phase A+E)
> หลักการ: **1 codebase, แยก app ได้แค่ url/UI ต่าง** — ใช้โครงสร้างเดียวกันทั้งในระบบหลัก (platform) และ standalone (suite)

## 1. วัตถุประสงค์

ระบบสกัดและจัดการเอกสารราชการไทยแบบ **Round-trip Transformation**:

- **Round-trip:** สกัดข้อมูลจาก `.docx` → แปลงเป็น Canonical JSON → เปิดแก้ไขบน **Web Smart Doc** → เรนเดอร์ย้อนกลับเป็น `.docx` แม่แบบเดิมได้สมบูรณ์
- **Free Tier (Zero Server-Side Burden):** ใช้งานได้ทันทีไม่ต้อง auth — ประมวลผลบน memory ไม่เก็บไฟล์/Log ส่วนบุคคลบนเซิร์ฟเวอร์; ประวัติ 10 ฉบับล่าสุดเก็บใน **IndexedDB** ฝั่ง client; export `.docx` / `.xlsx` (2 แผ่น: สรุปโครงการ + งบประมาณ) / `.json`
- **Enterprise Gateway (School Mode):** ระบบสารบรรณและสารบัญเอกสาร — สกัดคำสั่งราชการ → มอบหมายภาระงานครู → จัดเก็บไฟล์ลงนาม (Signed PDF Repository) → **Cross-App Data Flow** ไปยัง timetable / lesson plan (KPA) / วPA

**Personas:**

| กลุ่ม | Tier | ความต้องการ |
|---|---|---|
| ครู / บุคลากร (ไม่สมัคร) | Free | สกัดเอกสาร → แก้ไข → ดาวน์โหลดทันที ไม่ต้องสมัคร |
| ครู / school_admin (โรงเรียน) | Enterprise | สารบรรณกลาง, ออกเลข, signed PDF, มอบงานครู, cross-app |
| ระบบหลัก (platform) | Enterprise | รับข้อมูลจาก GovDoc → สร้างคาบสอน/แผน/วPA อัตโนมัติ |

## 2. สถานะจริง (ตรวจสอบโค้ด 2026-09-14) — อ่านก่อน

### 2.1 ของที่มีแล้ว (ต่อยอดได้ตรง)

| ของเดิม | ไฟล์ | ใช้ทำอะไร |
|---|---|---|
| DOCX → HTML extraction (mammoth, ADR-0007) + table node traversal + โครงสร้าง exam/lesson-plan | `backend/plugins/kru/docx_payload.py` (37KB) | **รากของ Multi-Layer Extraction Engine** — เพิ่ม anchor/regex สำหรับเอกสารราชการ |
| DOCX render (python-docx, TH Sarabun PSK, A4 margins, tables, images) | `backend/plugins/kru/docx_exporter.py` | **พิสูจน์ render กลับได้แล้ว** — ต่อเป็น Template & Hydration Engine (ตอนนี้ exam-specific) |
| Dependencies ครบ: `python-docx==1.2.0`, `mammoth==1.12.1`, `openpyxl==3.1.5` | `requirements.txt` | extract / render / export `.xlsx` — ไม่ต้องเพิ่ม core lib |
| แผนเอกสารคำสั่ง (tags/receipts/download_tokens/substitutes) | `docs/v2/features/official-documents.md` (Phase C) | **ดูดเป็น distribution module** ของ GovDoc (decision: GovDoc = superset) |
| Dual-mode: `APP_MODE` standalone/platform, `SuiteContext`, entitlements, portability | `docs/v2/features/suite-dual-mode.md` (Phase A+E) | GovDoc เป็น feature module ใต้ suite — "แยก app แค่ url/UI" |
| ตารางสอน + auto-assign | `docs/v2/features/timetable.md` (Phase B) | ปลายทาง teacher_duties → คาบสอน |
| วPA / คศ.4 (ผลจาก score DB) | `docs/v2/features/ai-teaching-assistant.md` (Phase F) | ปลายทาง cross-app ขั้นสุดท้าย |
| IndexedDB (Dexie) | `frontend/lib/lookup-matrix.ts` | ประวัติ client-side 10 ฉบับ (Free tier) |
| File storage + signed download + path guard | `document_assets`, `_assessment_items.py:621` | เก็บ master template / signed PDF |

### 2.2 ของที่ไม่มีเลย (ต้องสร้างใหม่)

- **Thai Localization Engine** — ไม่มี พ.ศ. parser หรือ บาทถ้วน formatter ในระบบ
- **Heuristic anchors** สำหรับเอกสารราชการ (ด้วย / ตามที่ / ในการนี้ / จึงเรียนมาเพื่อโปรดพิจารณา)
- **Template & Hydration Engine (BYOT)** — ยังไม่มีเอนจิน; เลือก **`docxtpl`** (ต้องเพิ่ม dependency — `jinja2==3.1.6` + `python-docx==1.2.0` มีแล้ว ใช้ร่วมได้) — ออกแบบตาม **BYOT Pattern** (Bring Your Own Template — §4.3) ล็อกใน ADR-0015
- **Web Smart Doc editor** — frontend ไม่มี rich-text editor (ไม่มี tiptap ใน package.json; `exam-sheet-renderer.tsx` เป็น read-only)
- **Free-tier no-auth endpoints** — backend ปัจจุบันทุก endpoint ต้อง auth → ต้องมี public route กลุ่มใหม่ + rate limit
- **ตาราง GovDoc** — ไม่มี school_documents / document_templates / teacher_duties

## 3. สถาปัตยกรรม (Dual-mode — 1 codebase, 2 modes)

```
┌──────────────────────────────────────────────────────────────────────────────────┐
│                             CLIENT LAYER (Next.js / React)                       │
├────────────────────────────────────────┬─────────────────────────────────────────┤
│        [Free Tier / Individual]        │        [Enterprise / School Mode]       │
│  - Web Smart Doc (Tiptap / A4 CSS)     │  - Master Document Archive & Indexing   │
│  - Live Preview & Data Sync Inspector  │  - Signed PDF/Scan Upload Management    │
│  - Client Storage: IndexedDB (10 ฉบับ) │  - Cross-App Linkage (Schedule & Duties)│
│  - Export: .docx, .xlsx(2-sheet), .json│  - Role-based Access Control (RBAC)     │
│        (app/suite/govdoc/* — standalone shell)  (app/plugins/kru/govdoc/* — platform)
└───────────────────────────────────┬────┴─────────────────────────────────────────┘
                                    │ HTTP / REST API
┌───────────────────────────────────▼──────────────────────────────────────────────┐
│                    BACKEND SERVICE LAYER (FastAPI / Python)                      │
├──────────────────────────────────────────────────────────────────────────────────┤
│  [API — Public Free Tier]  (stateless + rate-limited, ไม่ auth, ไม่เก็บข้อมูล)    │
│  • POST /api/v1/govdoc/extract-doc    (.docx -> Canonical JSON)                  │
│  • POST /api/v1/govdoc/render-doc     (JSON -> .docx / PDF binary)               │
│  • POST /api/v1/govdoc/export-excel   (JSON -> .xlsx 2-sheet)                    │
│  [API — Enterprise]  (RBAC + school_id scope, PostgreSQL)                        │
│  • POST/GET /kru/govdoc/documents · POST .../{id}/sign · POST/GET /kru/govdoc/templates │
│  • GET /kru/govdoc/documents/{id}/duties  -> ส่งต่อ timetable                    │
├──────────────────────────────────────────────────────────────────────────────────┤
│  [Core Processing Engines — plugins/govdoc/]                                     │
│  1. Multi-Layer Extraction Engine (ต่อ docx_payload.py):                         │
│     OpenXML/Table Node Traversal (Spanned & Merged Cell) +                       │
│     Heuristic Anchors (ด้วย, ตามที่, ในการนี้, จึงเรียนมา...) + Regex patterns    │
│  2. Thai Localization Engine (ใหม่):                                             │
│     พ.ศ. <-> ค.ศ. Parser (เดือนเต็ม/ย่อ) + Thai Baht Text Formatter ("บาทถ้วน")  │
│  3. Template & Hydration Engine — BYOT (shared core, ADR-0015):                  │
│     docxtpl render + Tag Validation + Dry-Run Sandbox (mock) +                  │
│     variable dictionary (schema_mapping) — คง layout ต้นฉบับ 100%               │
└───────────────────────────────────┬──────────────────────────────────────────────┘
                                    │
┌───────────────────────────────────▼──────────────────────────────────────────────┐
│                         DATA PERSISTENCE (PostgreSQL)                            │
│                      (Enterprise Tier / School Mode เท่านั้น)                     │
│  schools (เดิม) · document_templates · school_documents · teacher_duties         │
└──────────────────────────────────────────────────────────────────────────────────┘
```

**Mapping กับ dual-mode (suite-dual-mode.md):**

| มิติ | Standalone (suite) | Platform (ระบบหลัก) |
|---|---|---|
| Mode | `APP_MODE=standalone` | `APP_MODE=platform` |
| Storage | SQLite + client IndexedDB (free) | PostgreSQL + RBAC + school_id |
| Auth | ไม่ต้อง (anonymous trial) / suite auth | JWT + `require_role` |
| Student data | **ห้าม** (ตาม suite rule) | ได้ (zero-knowledge pattern เดิม) |
| Frontend shell | `app/suite/govdoc/*` | `app/plugins/kru/govdoc/*` |

> โครงสร้างโค้ดเดียวกัน 100% — ต่างแค่ url + UI shell (ตามที่ระบุใน spec: "อาจใช้โครงสร้างเดียวกัน แยกแค่ url หรือ ui")

## 4. Core Processing Engines

### 4.1 Multi-Layer Extraction Engine (ต่อจาก `docx_payload.py`)

- **OpenXML / Table Node Traversal:** reuse mammoth HTML → สร้าง table walker รองรับ **spanned/merged cell** (ตารางราชการ/งบประมาณ)
- **Heuristic Anchors** (deterministic-first ตาม ADR-0002): `ด้วย` / `ตามที่` / `ในการนี้` / `จึงเรียนมาเพื่อโปรดพิจารณา` / `ขออนุมัติ` / `มีคำสั่งดังต่อไปนี้` → แบ่ง narrative เป็น context / objective / conclusion
- **Regex Pattern Matching:** เลขที่หนังสือ (`ศธ 04001/ว 123`), เบอร์โทร, ชื่อส่วนราชการ, เลขคำสั่ง (`คำสั่งที่ 45/2569`)
- **Fallback:** anchor ไม่เจอ → ส่ง structured HTML ต่อให้ LLM (ผ่าน `services/llm/` เท่านั้น — ADR-0008) เป็น suggestion + HITL ยืนยัน

### 4.2 Thai Localization Engine (ใหม่ — `plugins/govdoc/thai_locale.py`)

- **Buddhist Era Parser:** `14 กันยายน 2569` / `14 ก.ย. 2569` ↔ `2026-09-14` (ISO) — รองรับชื่อเดือนเต็ม/ย่อ + พ.ศ./ค.ศ.
- **Thai Baht Text Formatter:** `45000.00` → `สี่หมื่นห้าพันบาทถ้วน` — deterministic, พร้อม unit tests ครอบ (บาท/สตางค์/ศูนย์บาท)

### 4.3 Template & Hydration Engine — **BYOT Pattern** (Bring Your Own Template — ใหม่; `docx_exporter.py` เดิมยังใช้เฉพาะ export ข้อสอบ)

> **ตัดสินใจ (ADR-0015):** ใช้สถาปัตยกรรม **Template Injection** ผ่าน `docxtpl` — **ไม่พัฒนา WYSIWYG จัดหน้าเว็บ** (margin/ฟอนต์/ตาราง)

**หลักการ 3 ข้อ:**
1. **Zero Formatting Burden for Devs:** ไม่สร้างเครื่องมือปรับระยะขอบ/ขนาดตาราง/เลือกฟอนต์บนเว็บ — กันโค้ดหน้าบ้านบวม + บั๊กแสดงผล
2. **Safe Zone Preservation:** โรงเรียน/ผู้ใช้จัดหน้าตาเอกสาร (หัวกระดาษ/โลโก้/ฟอนต์ Sarabun/สีเส้นขอบ) ใน **MS Word (.docx)** ให้เสร็จตามระเบียบของตัวเอง
3. **Deterministic In-Place Hydration:** ระบบคง Layout ต้นฉบับ 100% — เป็นแค่ตัวฉีดข้อมูล (Data Payload) ลงแท็กตัวแปร `{{ }}` / ลูป `{% for %}`

**Lifecycle & Verification Loop:**
```
1. Prepare in MS Word (จัดหน้า + แปะแท็ก {{ var }} / {% for s in students %})
   → 2. Upload & Extract (อัปโหลด .docx + Tag Validation เทียบ schema_mapping)
   → 3. Dry-Run Sandbox (Mock Data 3–5 คน → render → ดาวน์โหลดตรวจ)
   → 4. Approve & Publish (ยืนยันเป็นแม่แบบทางการ → ครูทั้งโรงเรียนใช้ได้)
```

**โครงสร้าง:**
- **Master Template:** `.docx` เก็บใน `document_templates.base_docx_path` (pattern `DocumentAsset`); `schema_mapping` = **พจนานุกรมตัวแปร** (variable dictionary — รายการแท็กที่อนุญาต + ชนิด + required)
- **Hydration Core:** `docxtpl` (`DocxTemplate.render(context_data)`) — แพ็กเกจ <1 MB, RAM 15–30 MB/ฉบับ, ~0.1–0.3 วิ/ฉบับ
- **Dynamic Array Normalizer:** rubric criteria / schedule activities / financial breakdown / ตารางนักเรียน → `{% for %}` วนเรนเดอร์แถวตารางอัตโนมัติ
- **Security:** render ผ่าน **Jinja2 sandboxed environment** (กัน template ที่อัปโหลดอ่านไฟล์/env บนเซิร์ฟเวอร์) + Tag Validation ต้องจับแท็กผิด/ไม่รู้จักก่อน render

## 5. Canonical JSON Payload (สัญญากลางระหว่างทุกชั้น)

```json
{
  "meta": {
    "template_type": "official_memo",
    "parser_version": "2.0.0",
    "extracted_at": "2026-09-14T21:08:33+07:00"
  },
  "header": {
    "government_org": "โรงเรียนสาธิตพัฒนา...",
    "doc_number": "ศธ 04001/ว 123",
    "doc_date_raw": "14 กันยายน 2569",
    "doc_date_iso": "2026-09-14",
    "title": "ขออนุมัติจัดกิจกรรมค่ายวิทยาศาสตร์...",
    "recipient": "ผู้อำนวยการโรงเรียน..."
  },
  "narrative": {
    "context": "ตามที่กลุ่มสาระการเรียนรู้วิทยาศาสตร์ได้กำหนดจัด...",
    "objective": "ในการนี้ จึงมีความประสงค์ขออนุมัติจัดกิจกรรมและใช้ยานพาหนะ...",
    "conclusion": "จึงเรียนมาเพื่อโปรดพิจารณาอนุมัติ"
  },
  "financial": {
    "total_amount": 45000.00,
    "total_amount_thai_text": "สี่หมื่นห้าพันบาทถ้วน",
    "breakdown": [
      {"category": "ค่าตอบแทนวิทยากร", "description": "วิทยากรบรรยาย 6 ชั่วโมง",
       "calculation": "6 ชม. x 500 บาท", "amount": 3000.00}
    ]
  },
  "schedule_activities": [
    {"day_sequence": 1, "date_iso": "2026-10-01", "location": "ศูนย์เรียนรู้ธรรมชาติ",
     "activities": [{"time_range": "08.30 - 12.00 น.", "detail": "กิจกรรมการต่อวงจรไฟฟ้าเบื้องต้น"}]}
  ],
  "rubric_assessment": {
    "scale_max": 4,
    "criteria": [
      {"id": "crit_1", "domain": "psychomotor", "name": "ทักษะการต่อวงจร",
       "descriptors": {"4": "ต่อวงจรถูกต้องทั้งหมดและใช้งานได้ทันที", "1": "ไม่สามารถต่อวงจรได้ถูกต้อง"}}
    ]
  }
}
```

**แผนที่ไประบบหลัก:** `header`+`narrative` → `school_documents` (doc_number/date/title + extracted_data) · `schedule_activities` → `teacher_duties` → timetable · `rubric_assessment` → lesson plan / assessment items (KPA) · `financial` → export `.xlsx` แผ่นงบประมาณ

**BYOT: Canonical JSON = `context_data` ตรงๆ** — payload นี้คืออาร์กิวเมนต์เดียวที่ส่งเข้า `docxtpl.render()`:
- `{{ header.title }}` / `{{ header.doc_number }}` / `{{ financial.total_amount_thai_text }}`
- `{% for a in schedule_activities %}` → วนเรนเดอร์แถวตาราง
- `rubric_assessment.criteria` → `{% for c in rubric_assessment.criteria %}`
- **ข้อตกลง:** ชื่อ field ใน JSON = ชื่อแท็กในแม่แบบ (naming convention กลาง — ประกาศใน variable dictionary §6) — ถ้าโรงเรียนจะใช้แท็กเอง ต้องลงทะเบียนผ่าน schema_mapping

## 6. Data Model (Alembic เท่านั้น, ADR-0005)

> ปรับจาก spec: **`organizations` → ใช้ `schools` เดิม** (ไม่สร้างตารางซ้ำ) · `created_by` → FK `users.id` · soft-delete `is_active` + scope `school_id` ทุก query
> **BYOT (ADR-0015):** `document_templates` เป็น **infrastructure ร่วม (core `app/models/template.py`)** — ทั้ง GovDoc และ Teacher Reports ใช้ (กัน import ข้าม plugin); ตารางโดเมนที่เหลืออยู่ใน `plugins/govdoc/models.py`

| ตาราง | ตำแหน่ง | คอลัมน์หลัก | FK / Constraint |
|---|---|---|---|
| `document_templates` | **core `app/models/`** | school_id (nullable = system default), template_name, category (`memo`/`lesson_plan`/`school_order`/`budget`/`grade_report`/`parent_report`/`car`), schema_mapping (JSONB — **variable dictionary**: รายการแท็ก `{{ }}`/`{% %}` + ชนิด + required + regex/anchors), base_docx_path, **status (`draft`/`approved`)** — ผ่าน Dry-Run ก่อน approve, is_system_default, version, is_active | → schools · Unique (school_id, template_name, version) |
| `school_documents` | plugins/govdoc | school_id, template_id, doc_number, doc_date, title, signer_name, signer_position, status (`draft`/`pending_signature`/`signed`/`archived`), extracted_data (JSONB), signed_file_url, created_by, is_active | → schools, document_templates, users |
| `teacher_duties` | plugins/govdoc | school_id, document_id, teacher_id, duty_type (`teaching`/`special_task`/`committee`), details (JSONB — subject_code/class/weekly_hours/role), academic_year, semester, is_active | → school_documents, teachers · Unique (document_id, teacher_id, duty_type) |
| `document_tags` / `document_read_receipts` / `download_tokens` | plugins/govdoc | ดูดจาก official-documents.md (§2) — distribution module | → school_documents, teachers |

**Status flow (template):** `draft → (dry-run ผ่าน) → approved` — เฉพาะ `approved` เท่านั้นที่ครูใช้ render ได้ · **Status flow (เอกสาร):** `draft → pending_signature → signed → archived` (+ แนบ signed PDF → archived อัตโนมัติ)

## 7. งาน Backend

ใหม่เป็น plugin `plugins/govdoc/` (ADR-0001 — register ผ่าน `plugin_registry.py`):

### 7.1 API — Public Free Tier (stateless, ไม่ auth)

| Endpoint | หน้าที่ |
|---|---|
| `POST /api/v1/govdoc/extract-doc` | รับ `.docx` binary → Canonical JSON (memory processing, **ไม่เก็บไฟล์**, ไม่ log เนื้อหา) |
| `POST /api/v1/govdoc/render-doc` | รับ JSON + template_id/แม่แบบ → `.docx`/PDF binary |
| `POST /api/v1/govdoc/export-excel` | รับ JSON → `.xlsx` 2 แผ่น (สรุปโครงการ + รายการงบประมาณ) |

**Protection:** rate-limit (Redis/nignx — ต่อ P2 §9 เดิม), size cap ไฟล์, request-scoped temp (ลบหลัง response), CORS จำกัด — free tier ต้องไม่เป็น open relay

### 7.2 API — Enterprise (RBAC ทุก endpoint — รายละเอียดล็อกใน architecture-review)

| Endpoint | สิทธิ์ | หน้าที่ |
|---|---|---|
| `POST /kru/govdoc/templates` | school_admin | อัปโหลด master .docx (BYOT) + schema_mapping (variable dictionary) — status `draft` |
| `GET /kru/govdoc/templates` | teacher (scope school) | รายการ template (approved + system default) |
| `POST /kru/govdoc/templates/{id}/validate` | school_admin | **Tag Validation** — parse `{{ }}/{% %}` เทียบ schema_mapping → รายงานแท็กไม่รู้จัก/ขาด required |
| `POST /kru/govdoc/templates/{id}/dry-run` | school_admin | **Dry-Run Sandbox** — Mock Data 3–5 คน → render .docx → ดาวน์โหลดตรวจ (PDPA: ไม่ใช้ข้อมูลจริง) |
| `POST /kru/govdoc/templates/{id}/approve` | school_admin | ยืนยันเป็นแม่แบบทางการ → status `approved` → ครูทั้งโรงเรียนใช้ได้ |
| `POST /kru/govdoc/templates/{id}/render` | teacher (approved template) | รับ Canonical JSON/scope → hydrate → คืน .docx binary (ผ่าน shared `app/services/template_engine/`) |
| `POST /kru/govdoc/documents` | school_admin | สกัด + บันทึก archive + ออกเลขสารบรรณ |
| `GET /kru/govdoc/documents` | teacher (แท็กตัวเอง + school ถ้า school mode) | สารบัญเอกสาร |
| `POST /kru/govdoc/documents/{id}/sign` | school_admin | แนบ signed PDF → status `archived` |
| `GET /kru/govdoc/documents/{id}/download` | teacher (signed token) | ดาวน์โหลด (log receipt — pattern official-documents) |
| `GET /kru/govdoc/documents/{id}/duties` | school_admin | teacher_duties → ส่งต่อ timetable auto-assign (Phase B) |

### 7.3 Cross-App Service

หลัง `school_documents` ถูกสร้าง (status signed):
1. parse `extracted_data` → upsert `teacher_duties`
2. duty ประเภท teaching → สร้าง/ผูกคาบกับ `timetable` (Phase B auto-assign)
3. rubric → ผูก lesson plan / assessment items (Kru เดิม)
4. ผลสรุป → วPA (Phase F) — "ผลจาก score DB ไม่มี field กรอกเอง"

## 8. Frontend

| งาน | รายละเอียด |
|---|---|
| **Web Smart Doc** | dependency ใหม่ `@tiptap/*` + A4 CSS (3/2 cm) + live preview + **Data Sync Inspector** (แสดง JSON ↔ แบบฟอร์ม sync กัน) |
| Client storage | Dexie — ประวัติ 10 ฉบับล่าสุด (pattern `lib/lookup-matrix.ts`) + ปุ่ม export .docx/.xlsx/.json |
| Enterprise pages | `app/plugins/kru/govdoc/`: archive/สารบัญ, สร้างเอกสาร+ออกเลข, signed PDF upload, template manager, duties → สรุปมอบงาน |
| Suite shell | `app/suite/govdoc/*` (standalone) — โครงสร้างเดียว platform, ต่างที่ layout/auth (suite-dual-mode §3.5) |
| types | `frontend/types/govdoc.ts` — ตรง Pydantic (AGENTS ข้อ 5) |
| Editor UX | ปุ่ม "สกัดจาก .docx" → โหลด JSON → แก้ใน Tiptap → "เรนเดอร์ .docx" (round-trip) |

## 9. Cross-App Data Flow (Enterprise)

```
คำสั่งโรงเรียน/หนังสือเวียน (.docx)
   │  GovDoc Extraction (anchors + regex + Thai locale)
   ▼
teacher_duties (วิชา/คาบ/ภาระงาน/กรรมการ)
   │  duties service
   ├──► Timetable auto-assign (Phase B) — สร้างคาบสอนครู
   ├──► Lesson Plan + KPA Rubric (rubric_assessment) — ต่อ Kru เดิม
   └──► Assessment items — ข้อสอบ/แบบประเมินจากรูบริก
   ▼
วPA / คศ.4 (Phase F) — ผลสรุปจาก score DB อัตโนมัติ
```

## 10. Tier & Entitlement (ต่อ suite-dual-mode §4)

| ความสามารถ | Free | Paid (suite) | Platform |
|---|---|---|---|
| สกัด .docx → JSON | ✅ | ✅ | ✅ |
| Web Smart Doc แก้ไข | ✅ (watermark export) | ✅ | ✅ |
| Render .docx / export .xlsx/.json | ❌ (watermark) | ✅ | ✅ |
| ประวัติ IndexedDB 10 ฉบับ | ✅ | ✅ | ✅ |
| Template manager (schema_mapping) | ❌ | ✅ | ✅ + system defaults |
| Master Archive + ออกเลขสารบรรณ | ❌ | ❌ | ✅ |
| Signed PDF Repository + RBAC | ❌ | ❌ | ✅ |
| teacher_duties → timetable / วPA | ❌ | ❌ | ✅ |

## 11. ความสัมพันธ์กับ official-documents (Phase C) — Superset

ตาม decision: **GovDoc = superset** —

- `school_documents` เป็น **master document** (สร้างจาก GovDoc engine)
- `official_documents`/tags/read_receipts/download_tokens → **distribution module** (ดูดเข้า GovDoc, ตารางผูกกับ `school_documents`)
- `substitutes` (หาครูแทน) ยังอยู่ตามแผนเดิม — ใช้ `timetable_entries` (Phase B)
- official-documents.md ถูก mark เป็น sub-module (หมายเหตุ superseded) — ไม่ลบแผนเดิม ใช้เป็นรายละเอียด distribution

## 12. Acceptance Criteria (แยกตามเฟส)

| เฟส | เกณฑ์ผ่าน |
|---|---|
| **G1 Extraction + Thai Locale** | พ.ศ.↔ค.ศ. parser ถูก (เดือนเต็ม/ย่อ, ข้ามปี); บาทถ้วน ถูกทุกกรณี (บาท/สตางค์/ศูนย์); anchors แบ่ง narrative ถูกบนเอกสารจริง ≥ ตัวอย่าง benchmark; regex ดึงเลขที่/เบอร์/ส่วนราชการ ถูก |
| **G2 Template + Render Round-trip** | JSON → .docx → re-extract → JSON ตรงกัน ≥ 95% (ไม่นับ whitespace); ฟอนต์ Sarabun + margin 3/2cm ถูก |
| **G3 Smart Doc + Export** | แก้บน Tiptap → JSON sync (Data Sync Inspector) → export .docx/.xlsx(2-sheet)/.json ครบ; free tier ใช้ได้โดยไม่ login + rate limit ทำงาน |
| **G4 Enterprise** | สร้าง template → สกัด → archive + ออกเลข; sign PDF → status archived; RBAC กันข้ามโรงเรียน (403); duties → timetable auto-assign ทำงาน |
| **G5 Cross-App + วPA** | rubric → lesson plan/KPA; ผล → วPA (Phase F) — ผ่าน proxy :3000 เต็ม flow |
| **Cross-cutting** | ทุกตาราง RLS policy + scope school_id; UUID both-format; ทดสอบผ่าน proxy :3000; ไฟล์ใหม่ ≤600 บรรทัด; standalone ห้าม student data |

## 13. ประมาณการ

| เฟส | ขอบเขต | ประมาณการ |
|---|---|---|
| G1 | extraction + thai locale + anchors | ~2–3 wk |
| G2 | template + render round-trip | ~2–3 wk |
| G3 | smart doc + export + free tier | ~2 wk |
| G4 | enterprise archive + sign + RBAC + duties | ~2–3 wk |
| G5 | cross-app + วPA | ~2–3 wk |
| **รวม** | | **~10–14 wk** (คนเดียว + AI) |

## 14. ADR ที่ต้องเขียน

**`ADR-0015-govdoc-engine.md`** (พร้อมโค้ดใน PR แรกของ G1) — ล็อก:
- Canonical JSON เป็นสัญญากลางระหว่าง tier (extract/render/export ใช้ schema เดียว)
- **Template hydration = BYOT Pattern + `docxtpl`** (ปิดคำถาม python-docx injection vs docxtpl): ไม่พัฒนา WYSIWYG จัดหน้า; render ผ่าน Jinja2 sandbox; lifecycle draft→dry-run→approved
- **`document_templates` อยู่ core `app/models/`** + engine อยู่ `app/services/template_engine/` (shared — GovDoc + Teacher Reports ใช้ร่วม, กัน import ข้าม plugin)
- Free-tier policy: stateless + rate-limit + ไม่เก็บไฟล์/Log ส่วนบุคคล — public endpoints แยกจาก RBAC surface
- GovDoc superset official-documents: distribution เป็น sub-module, `school_documents` เป็น master
- `organizations` ไม่สร้างใหม่ — ใช้ `schools` เดิม (กัน schema ซ้ำ)

**Deferred (ตัดออกจากรอบแรก):** PDF-native extraction (OCR สแกน) · ลายเซ็นดิจิทัลจริง (เซ็นบนระบบ) · B2G เชื่อมระบบสารบรรณ สพฐ. · online sync ระหว่าง suite↔platform (ใช้ export/import ก่อน)

---

*สร้าง: 2026-09-14 · อิงความเข้ากันได้จากโค้ดจริง (ดู §2) · ผ่าน architecture-review + pdpa-compliance ก่อนเริ่ม G1*
