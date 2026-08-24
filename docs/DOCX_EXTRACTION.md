# DOCX Extraction — ระบบสกัดไฟล์ Word (แผนการสอน + ข้อสอบ)

## สรุป

เพิ่มระบบสกัดไฟล์ `.docx` เข้า KRU pipeline โดยพอร์ตจาก POC `sro exam/`
(TypeScript: mammoth → HTML → cheerio) เป็น Python
(`backend/plugins/kru/docx_payload.py`: mammoth → HTML → BeautifulSoup)

จุดสำคัญของดีไซน์: **payload contract เดียวกับระบบ PDF spatial graph**
(`process_pdf_to_payload` จาก `app/services/spatial_graph.py`) — ดังนั้น LLM prompt,
OBEC mapping, และการบันทึก `AssessmentItem` **ไม่ต้องแก้เลย** เพียงแค่เปลี่ยน
"format → payload" เท่านั้น

## วิธีใช้

### อัปโหลดข้อสอบ .docx (Wave-2)
- UI: `ExamUploadPanel` รับ `.pdf, .docx` (มีอยู่แล้ว)
- Backend: `POST /kru/scan-assessment-wave2`
  - `.docx` → `docx_to_payload(mode="exam")` (deterministic mammoth parse)
  - `.pdf` → `process_pdf_to_payload` (spatial graph เดิม)
- ผลลัพธ์: `exam_items` + OBEC coverage + save DB (เหมือน PDF)
- เพิ่มเติม: `ExamBatch.pipeline_version = "docx-parser-v1.0.0"` (Decision A2)
  และ `ExamBatch.structured_json` เก็บ deterministic structure (Decision A1)

### อัปโหลดแผนการสอน .docx (background extract)
- `POST /kru/extract` → `_kru_phase1_read_setup` branch `.docx`
  → `docx_to_payload(mode="lesson_plan")`
- ตาราง → Markdown (ไม่หายเหมือนเดิม), รูป → `[[IMAGE:id]]` placeholder
- โครงสร้าง section ถูกบันทึกที่ `lesson_plans.sections` (Decision B1)

### HITL แก้ไขก่อน/หลังบันทึก
- Wave-2 → กล่องแก้ทีละข้อ (`ExamItemReviewEditor`) → บันทึก bulk upsert
- แผน → แก้ทีละ section (`LessonPlanSectionEditor` ใน `LpHitlPopup`)
- `review_status`: `pending_review` → `verified` (ผ่าน `finalize-review` endpoints)

### LLM Verifier (Layer 2) — แก้ปัญหาข้อความเพี้ยน/ตัด
- `POST /kru/verify-extraction` (file + source_type)
- ตรวจ deterministic ก่อน (ฟรี) → ถ้า flag → LLM ตรวจเชิงลึก
  - คืน `{verified: true}` = ใช้ได้เลย
  - คืน `{verified: false, issues: [{field, corrected_value}]}` = แสดงให้คนตรวจ
- **ไม่ auto-apply** — corrected_value ต้อง human review ก่อน commit

### Export ข้อสอบ .docx สะอาด + Round-trip
- `POST /kru/exam-items/export-docx` (batch_id/document_id/lesson_plan_id)
  → .docx ที่จัดรูปแบบใหม่ (title/instructions/part/passage/ตาราง/options 2 คอลัมน์)
- `POST /kru/reimport-docx` — ครูแก้ใน Word แล้วอัปโหลดกลับ
  → diff/merge ด้วย `question_body_hash`:
  - ข้อที่แก้ → update (id เดิมคงอยู่)
  - ข้อที่เหมือน → คงไว้
  - ข้อที่เพิ่ม → สร้างใหม่
  - ข้อที่หาย → **แจ้งเตือน (ไม่ลบ)** ให้คนตรวจยืนยัน

## ความแม่นยำ: DOCX vs PDF

ผล benchmark เบื้องต้น (8 คู่ไฟล์ใน `ข้อมูลทดสอบ/ข้อสอบ/`,
`docs/DOCX_PDF_BENCHMARK.md`):

| ด้าน | DOCX | PDF (spatial graph) |
|---|---|---|
| จำนวนข้อ | นับได้ครบ deterministic (19-44 ข้อ/ไฟล์) | ต้องพึ่ง LLM จัดโครงสร้าง |
| โครงสร้าง (ตาราง/คอลัมน์) | ชัดเจนจาก HTML (mammoth) | ต้องเดา layout (`detect_layout_type`) |
| ข้อความ | ไม่มีปัญหา text-reflow/Thai font | มี reflow + encoding issues |
| ต้นทุน | ฟรี (ไม่ต้อง LLM จัดโครงสร้าง) | ต้อง LLM เสมอ |
| ข้อความ overlap กับ PDF | — | ~63% (fuzzy, raw stream) |

**ข้อควรระวัง:**
- ข้อความใน textbox/header/footer ของ Word — mammoth ดึง textbox มาให้ แต่ข้าม
  header/footer ของหน้า (documented limitation) — ถ้าเอกสารวาง title/instructions
  ใน header จริงจะหาย ต้อง fallback อ่าน XML
- ตัวเลือกแบบ inline ("a. ... b. ..." ในบรรทัดเดียว) — จัดการได้ (`splitInlineOptions`)
- fill-in-the-blank / รูปภาพที่ไม่มีคำบรรยาย — ระวังกรณีขอบเขต

## Design Decisions (อ้างอิงแผน)

| ID | การตัดสินใจ | ที่เก็บ |
|---|---|---|
| A1 | structured_json ใน `exam_batches` (เก็บโครงสร้างข้อสอบ deterministic) | migration `add_docx_future_ready_columns` |
| A2 | parser version ใน `ExamBatch.pipeline_version` | `docx_payload.DOCX_PARSER_VERSION` |
| B1 | sections JSON ใน `lesson_plans` (แก้แผนทีละส่วน) | migration + `docx_to_payload(mode="lesson_plan")` |
| B2 | `lesson_plans.version` + `derived_from_plan_id` | migration |
| C1 | `review_status`/`verified_at`/`reviewed_by` (แผน + item) | migration + finalize endpoints |
| C2 | `assessment_items.verification_report` (ผล verifier) | migration |

## ขีดจำกัดที่รู้จัก
- `.doc` (Word เก่า) ไม่รองรับ — ต้องแปลงเป็น `.docx` ก่อน
- header/footer ของหน้าเอกสารที่ mammoth ข้าม (ถ้าสำคัญ ต้อง fallback XML)
- ไฟล์ใหญ่มาก (>50MB) / รูปเยอะ — base64 ใน HTML ใหญ่ (มี upload cap อยู่แล้ว)
- การ reimport ที่แก้เลขข้อใหม่ทั้งหมด — merge ใช้ hash ของข้อความ (ไม่ใช่เลขข้อ)
  จึงยัง match ได้ แต่รายงาน removed/created ให้ตรวจ
