# Feature: ระบบเอกสารรายงานของครู (Teacher Reports & Documents)

> แผนย่อยของ [PLAN.md](../PLAN.md) (ฟีเจอร์ใหม่) · **ต่อยอดจากสิ่งที่ระบบวิเคราะห์/ออกรายงานได้แล้ว** (score DB + analytics เดิม) · ผูกกับ [govdoc-engine.md](govdoc-engine.md) (Phase I — แม่แบบ/เอกสารราชการ) และ [ai-teaching-assistant.md](ai-teaching-assistant.md) (Phase F — วPA/คศ.4) · Dual-mode ตาม [suite-dual-mode.md](suite-dual-mode.md) (Phase A+E)
> หลักการ: **"ข้อมูลที่เก็บ → วิเคราะห์ → รายงานอัตโนมัติ"** — ครูเลือก course/class/student/term → ระบบรวมข้อมูลจากแหล่งเดียว (score DB) → สร้างเอกสาร/รายงานครบชุด ไม่ต้องกรอกซ้ำ
> **Render ทุกเอกสารผ่าน BYOT Pattern (ADR-0015 — ร่วมกับ GovDoc):** Template Injection ด้วย `docxtpl` — แม่แบบ .docx ที่โรงเรียนจัดหน้าเอง + ระบบฉีดข้อมูลลงแท็ก `{{ }}`/`{% for %}` — คง layout 100% ไม่มี WYSIWYG (ดู govdoc-engine.md §4.3) · **ลำดับ: Layer 0 core ก่อน → render รายงานครูก่อน → GovDoc เต็ม**

---

## 1. วัตถุประสงค์

ระบบ **เอกสารรายงานของครู** — เปลี่ยนผลวิเคราะห์ที่ระบบมีอยู่แล้ว (รายงานผลคะแนน, item analysis, AI diagnostic, สรุปเทอม) ให้เป็น **เอกสารใช้งานจริง** 3 กลุ่ม:

| กลุ่ม | เอกสาร | แหล่งข้อมูล |
|---|---|---|
| **A. รายงานผลการเรียน** | ปพ.1 (ระเบียนแสดงผลการเรียน), ปพ.5 (ใบรับรองผลการเรียน), รายงานผู้ปกครองรายบุคคล, สรุปผลรายเทอม | คะแนน `StudentPerformance` + report cards → **ต้องเพิ่มเกณฑ์แปลงเป็นเกรด** |
| **B. รายงานวิเคราะห์การเรียน** | รายงานวิเคราะห์ข้อสอบ (item/distractor/Bloom/OBEC), รายงานห้องเรียน (distribution/trend/red-zone), รายงานรายบุคคล (strengths/weaknesses/next steps), รายงานหลักสูตร (alignment/coverage/gap) | มีอยู่แล้วใน analytics — **จัดเป็น "pack เอกสาร" + export ครบ format** |
| **C. เอกสารราชการไทย** | คำสั่ง/หนังสือราชการ/โครงการ (round-trip .docx), เล่มวิจัย คศ.4 (บท 4 ดึงผลจาก score DB), วPA | GovDoc Engine (Phase I) + AI Teaching Assistant (Phase F) |

**Personas:**

| กลุ่ม | Tier | ความต้องการ |
|---|---|---|
| ครู (รายบุคคล) | Free/Paid | เลือกข้อมูล → กดสร้างรายงาน → ดาวน์โหลด .docx/.pdf/.xlsx ได้ทันที |
| ครู / school_admin (โรงเรียน) | Platform | แม่แบบโรงเรียน (เกณฑ์เกรด/หัวกระดาษ), archive รายงานที่ออกแล้ว, cross-app ไป GovDoc/วPA |
| ผู้บริหาร/ฝ่ายวิชาการ | Platform | รายงานภาพรวม (เทอม/วิชา/ห้อง) ประกอบการตัดสินใจ |

---

## 2. สถานะจริง (ตรวจสอบโค้ด 2026-09-14) — สรุปสิ่งที่ระบบวิเคราะห์/ออกรายงานได้แล้ว

> หัวข้อนี้คือ "ข้อมูลที่มี + ความสามารถที่มี" — ใช้เป็นฐานออกแบบฟีเจอร์นี้ (ข้อมูลทั้งหมดใน `backend/plugins/kru/models.py` 32 classes)

### 2.1 ข้อมูลที่มี (Data Inventory)

| ข้อมูล | ตาราง (ไฟล์) | ใช้ทำอะไร |
|---|---|---|
| ครู | `Teacher` (`plugins/kru/models.py`) | เจ้าของรายงาน, ลายเซ็น/ตำแหน่ง |
| ห้อง/วิชา/รายวิชา | `Classroom`, `ClassroomSubject`, `TeacherClassroomAssignment`, `AcademicContext` (course/year/semester) | กำหนดขอบเขตรายงาน (course/class/term) |
| นักเรียน | `Student` (encrypted_name/anonymized_id — zero-knowledge PDPA) | รายงานรายบุคคลโดยไม่เปิดเผยชื่อจริง |
| **คะแนนรายคน** | `StudentPerformance` — score/max/percentage, performance_level, composite_token `STD-999-G1-C1-Y2569-MATH`, grade_level, classroom_token, academic_year, subject_code, assessment_date, time_taken, attempts, strengths/weaknesses/next_steps | **แหล่งข้อมูลหลักของการวิเคราะห์/รายงานทั้งหมด** |
| สแนปชอตวิเคราะห์ | `ScoreAnalysisReport` (report card) — statistics/grouping/item_analysis/records/ai_diagnostic/term_summary JSON | รายงานที่สร้างแล้ว เก็บเป็นหลักฐาน (ประวัติ) |
| ข้อสอบ/แผน | `AssessmentItem` (Bloom level, OBEC indicators, distractors), `LessonPlan`, `LearningObjective`, `ExamBatch` (structured_json) | item analysis, curriculum alignment |
| มาตรฐาน OBEC | `CurriculumStandard`, `SchoolCurriculumStandard` | alignment/coverage ต่อตัวชี้วัด |
| เอกสารดิบ/ต้นทุน | `DocumentAsset`, `Document` (core), `ExtractionRun`, `LLMUsageLog` | แหล่งข้อมูลดิบ + ต้นทุน AI |

### 2.2 ความสามารถวิเคราะห์ (Analytics — มีแล้ว 5 ระดับ)

| ระดับ | ความสามารถ | ไฟล์/Endpoint |
|---|---|---|
| **ข้อสอบ** | item analysis (p-value ความยาก / r-value อำนาจจำแนก / คุณภาพข้อ), distractor analysis (ตัวลวง), Bloom mismatch (ข้อสอบ vs วัตถุประสงค์), curriculum alignment, knowledge-map | `app/api/v1/analytics/_analytics_endpoints.py` (`/analytics/item-analysis`, `/distractor-analysis`, `/bloom-mismatch`, `/curriculum-alignment`, `/knowledge-map`) |
| **นักเรียน** | learning progress, performance trend + **predict at-risk** (mastery timeline), competency tracking, learning gap + severity/priority/คำแนะนำ/เวลาปิด gap, engagement, **AI diagnostic รายคน** (strengths/weaknesses/remediation/behavioral/wpa_individual_plan) | `plugins/kru/analytics_engine.py` (KRUAnalyticsEngine) + `/kru/scores/report-cards/{id}/ai-diagnostic` |
| **ห้อง/วิชา** | class performance/distribution/trend/comparative, red-zone (ปกติ/เฝ้าระวัง/เสี่ยง), remediation groups, weekly trends, behavioral scatter (เวลา vs คะแนน), assessment gap, **hake-gain** (pre/post) | `/analytics/red-zone`, `/remediation-groups`, `/weekly-trends`, `/behavioral-scatter`, `/assessment-gap`, `/hake-gain` |
| **หลักสูตร** | curriculum alignment, coverage analysis, gap identification, standard mapping | `/analytics/curriculum-alignment` + `report_generator.py` |
| **รายเทอม** | aggregate report cards ทั้ง course/term → **LLM executive summary (ไทย)** → cache → PDF/Excel | `app/services/term_summary.py` + `/kru/analytics/term-summary*` |

### 2.3 ฟอร์แมตรายงานที่ export ได้แล้ว

| รายงาน | ฟอร์แมต | ที่มา |
|---|---|---|
| Report card วิเคราะห์คะแนน (stats/grouping/item/raw/ai — เลือก section ได้) | **Excel / PDF / DOCX** | `app/services/score_analytics.py` + `GET /kru/scores/report-cards/{id}/download?format=excel\|pdf\|docx` |
| Teacher dashboard / Student progress / Class performance / Curriculum alignment | PDF (HTML template `templates/individual.html`, `class_summary.html`) | `plugins/kru/report_generator.py` (KRUReportGenerator) |
| สรุปผลรายเทอม AI | PDF (ReportLab ฟอนต์ไทย), Excel รายนักเรียน, JSON | `term_summary.py` + `/kru/analytics/term-summary/pdf`, `/students/export` |
| แผนการสอน/ข้อสอบ | DOCX (TH Sarabun PSK, A4) | `plugins/kru/docx_exporter.py` |
| เอกสาร/รูปภาพ | PDF | `plugins/kru/pdf_exporter.py` |

### 2.4 ช่องว่าง (ยังทำไม่ได้ — เป็นงานออกแบบของฟีเจอร์นี้)

- **ปพ.1/เกรดรายวิชา:** ไม่มี grade mapping — มีแค่ `PerformanceLevel` (excellent→unsatisfactory) ไม่ใช่เกรด 4/3.5/3... ต้องเพิ่มเกณฑ์แปลงคะแนน→เกรด (configurable ต่อโรงเรียน)
- **รายงานผู้ปกครอง:** AI diagnostic มีอยู่แล้ว แต่ยังไม่มี "เอกสารภาษาไทยสำหรับผู้ปกครอง" (template ต่างจากรายงานครู)
- **วPA/คศ.4 อัตโนมัติ:** บท 4 ดึงจาก score DB ได้แล้ว (`score_analytics.py`) แต่ wiring ทั้งเส้นยังเป็น stub (agent_core ไม่ต่อ LLM) — Phase F
- **เอกสารราชการ .docx round-trip:** ไม่มี Thai locale (พ.ศ./บาทถ้วน), anchors ราชการ, template hydration, Web Smart Doc — Phase I GovDoc
- **Distribution (แจก/รับทราบ/ดาวน์โหลด):** แผนมีแล้วใน official-documents.md แต่ถูก GovDoc supersede (Phase C → distribution module)

---

## 3. สถาปัตยกรรม (Dual-mode — 1 codebase, 2 modes)

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                        CLIENT LAYER (Next.js / React)                        │
├──────────────────────────────┬───────────────────────────────────────────────┤
│   [Free/Paid / Suite]        │   [Platform / School Mode]                    │
│  - หน้าเลือกเอกสาร (3 กลุ่ม)   │  - แม่แบบโรงเรียน (เกณฑ์เกรด/หัวกระดาษ)      │
│  - เลือก scope (course/class/ │  - Archive รายงานที่ออกแล้ว                   │
│    student/term) + preview   │  - RBAC + school_id scope                     │
│  - Download .docx/.pdf/.xlsx │  - cross-app: GovDoc / วPA / คศ.4            │
│  (app/suite/reports/*)       │  (app/plugins/kru/reports/*)                  │
└──────────────────────────┬───┴───────────────────────────────────────────────┘
                           │ HTTP / REST API
┌──────────────────────────▼───────────────────────────────────────────────────┐
│              BACKEND SERVICE LAYER (FastAPI / Python)                        │
├──────────────────────────────────────────────────────────────────────────────┤
│  [API — /kru/reports/*]  (RBAC — teacher/school_admin)                       │
│  • GET  /kru/reports/available          — รายงานที่สร้างได้จากข้อมูลจริง       │
│  • POST /kru/reports/generate           — เลือก template+scope → Report JSON │
│  • GET  /kru/reports/{id}/download      — .docx/.pdf/.xlsx (เลือก section)   │
│  • GET  /kru/reports                    — รายการ/archive (platform)          │
│  [Report Service — services/reports/ (ใหม่)]                                 │
│  1. Scope Resolver   — course/class/student/term → query score DB + report   │
│  2. Section Builder  — เรียก analytics เดิม (score_analytics / analytics_engine│
│                        / term_summary / report_generator) ประกอบเป็น JSON    │
│  3. Grade Mapper     — ใหม่: เกณฑ์คะแนน→เกรด (4/3.5/3...) deterministic      │
│  4. Template Engine  — BYOT shared core (ADR-0015): app/services/template_   │
│                        engine/ + document_templates (core model) — เดียวกับ   │
│                        GovDoc §4.3 — render ผ่าน docxtpl (คง layout 100%)    │
└──────────────────────────┬───────────────────────────────────────────────────┘
                           │
┌──────────────────────────▼───────────────────────────────────────────────────┐
│              DATA (PostgreSQL — Platform / SQLite+IndexedDB — Suite)          │
│  score_analysis_reports · student_performances · document_templates (core —   │
│  shared BYOT) + ใหม่: grade_mappings · report_documents                        │
└──────────────────────────────────────────────────────────────────────────────┘
```

**Mapping กับ dual-mode (suite-dual-mode.md):**

| มิติ | Standalone (suite) | Platform (ระบบหลัก) |
|---|---|---|
| Mode | `APP_MODE=standalone` | `APP_MODE=platform` |
| ข้อมูล | คะแนนที่ครู upload ในเครื่อง (SQLite/client) | PostgreSQL + RBAC + school_id |
| Student data | **ห้าม** (รายงานต้อง anonymized — ไม่เปิดเผยชื่อ) | ได้ (zero-knowledge pattern เดิม) |
| แม่แบบ | template มาตรฐานระบบ | template โรงเรียน + เกณฑ์เกรดโรงเรียน |
| Frontend shell | `app/suite/reports/*` | `app/plugins/kru/reports/*` |

---

## 4. รายงาน 3 กลุ่ม (ขอบเขตฟีเจอร์)

### 4.1 กลุ่ม A — รายงานผลการเรียน (ปพ.1 / ปพ.5 / รายงานผู้ปกครอง)

- **ปพ.1 (ระเบียนแสดงผลการเรียน):** ตารางนักเรียน × รายวิชา/ผลการเรียนรู้/เกรดรายหน่วย+รายภาค — ข้อมูลคะแนนมีครบ → **ต้องเพิ่ม Grade Mapper**:
  - `grade_mappings` ต่อโรงเรียน: ช่วงคะแนน → เกรด (เช่น ≥80→4, 75–79→3.5, ...) — deterministic (ADR-0002) configurable
  - หน่วย: เกณฑ์กลางของ สพฐ. เป็น default + school override
- **ปพ.5 (ใบรับรองผลการเรียน):** สรุปเกรดรวม (GPA) จากปพ.1 — deterministic
- **รายงานผู้ปกครองรายบุคคล:** ใช้ AI diagnostic เดิม (strengths/weaknesses/remediation) + คะแนน → **template ภาษาไทยสำหรับผู้ปกครอง** (ภาษาไม่วิชาการเกิน — ต่างจากรายงานครู)
- **สรุปผลรายเทอม:** มีแล้ว (`term_summary.py`) → ใส่เป็น section ของกลุ่ม A

### 4.2 กลุ่ม B — รายงานวิเคราะห์การเรียน (pack เอกสารจากของที่มี)

- **รายงานวิเคราะห์ข้อสอบ:** item analysis + distractor + Bloom/OBEC alignment ต่อข้อ — export excel/pdf/docx (มี `generate_excel/pdf/docx_report` แล้ว)
- **รายงานห้องเรียน:** distribution/trend/comparative + red-zone + remediation groups (มี `analytics_engine` + `/analytics/*`)
- **รายงานรายบุคคล:** learning progress + competency + strengths/weaknesses/next steps + AI diagnostic (มี `report_generator.generate_student_progress_report` + `ai-diagnostic`)
- **รายงานหลักสูตร:** alignment/coverage/gap ต่อ OBEC indicator (มี `generate_curriculum_alignment_report`)
- **งานใหม่ = "Report Pack":** เลือก section (เหมือน `?sections=stats,ai,raw` ของ report card เดิม) → รวมหลาย analytics เป็นเอกสารเดียว

### 4.3 กลุ่ม C — เอกสารราชการไทย (เชื่อม GovDoc + วPA/คศ.4)

- **คำสั่ง/หนังสือราชการ/โครงการ:** round-trip .docx ↔ JSON ผ่าน **GovDoc Engine (Phase I)** — ฟีเจอร์นี้เป็น "report surface" ที่เลือกแม่แบบราชการแล้วดึงข้อมูลจากระบบ (ครู/ห้อง/วิชา/ตัวเลขสถิติ) ใส่ template
- **เล่มวิจัย คศ.4:** บท 1–3 จาก AI Teaching Assistant (Phase F — handoff สื่อ/โครงงาน) + **บท 4 (ผล) ดึงจาก score DB อัตโนมัติ** (เลือกห้อง/ช่วงเวลา → aggregate — `score_analytics.py` มีแล้ว)
- **วPA:** รายงานผลการปฏิบัติงาน — ตัวเลขจาก score DB + เอกสารหลักฐานจาก GovDoc archive
- **ขอบเขตตัดออก:** งานนี้ไม่สร้าง GovDoc/วPA ใหม่ — **รับของจาก Phase I/F มาประกอบเป็นเอกสาร** (ดู §11)

---

## 5. Canonical Report JSON (สัญญากลางระหว่างทุกชั้น)

```json
{
  "meta": {
    "report_type": "class_performance_pack",
    "template_id": "uuid",            // document_templates (GovDoc Phase I)
    "generated_at": "2026-09-14T21:00:00+07:00",
    "generator_version": "1.0.0"
  },
  "scope": {
    "school_id": "uuid",
    "academic_context_id": "uuid",    // course
    "classroom_token": "ม.1/1",
    "academic_year": "2569",
    "semester": "1",
    "student_ids": []                 // ว่าง = ทั้งห้อง
  },
  "grade_config": {                   // จาก grade_mappings (group A)
    "criteria": [{"grade": "4", "min_pct": 80, "label_th": "ดีเยี่ยม"}],
    "gpa": 3.86
  },
  "sections": {
    "statistics": {...},              // reuse score_analytics.calculate_statistics
    "grouping": {...},                // reuse score_analytics.group_students
    "item_analysis": [...],           // reuse score_analytics.analyze_items
    "ai_diagnostic": {...},           // reuse report card ai_diagnostic_json
    "term_summary": {...},            // reuse term_summary payload
    "parent_report": {                // ใหม่ (group A) — ภาษาไทยสำหรับผู้ปกครอง
      "summary_th": "...",
      "strengths_th": "...",
      "next_steps_th": "..."
    }
  }
}
```

**แผนที่:** scope → query score DB · sections → analytics เดิม (ตัวเลขเดียวกันกับ report card — ไม่คำนวณซ้ำสองชุด) · template_id → `document_templates` (**core shared** — schema_mapping = variable dictionary ระบุ field ลงตำแหน่งเอกสาร)

**BYOT (ADR-0015): Report JSON = `context_data` ของ `docxtpl.render()` โดยตรง** — ชื่อ field ใน JSON = ชื่อแท็กในแม่แบบ:

```text
[ตัวแปรเดียว]                                  [ลูปตาราง]
• {{ school_name }}  {{ academic_year }}     {% for s in students %}
• {{ course_code }}  {{ course_name }}         | {{ s.no }} | {{ s.student_code }} |
• {{ teacher_name }}                            | {{ s.name }} | {{ s.unit_score }} |
• {{ stats.mean }}  {{ stats.sd }}             | {{ s.final_score }} | {{ s.grade }} |
• {{ stats.pass_count }}  {{ stats.hake_gain }} {% endfor %}
• {{ grade_config.gpa }}
```

- `stats.*` มาจาก `score_analytics.calculate_statistics` · `grade`/`grade_config` มาจาก GradeMapper · `students[]` มาจาก scope resolver (กรอง `is_active`)
- แม่แบบมาตรฐานระบบ (ปพ.5/แผน/ผู้ปกครอง/CAR) seed มาพร้อมแท็กชุดนี้ — ใช้ได้ทันที; โรงเรียน override ต้องผ่าน Tag Validation (govdoc §4.3/§7)

---

## 6. Data Model (ใหม่ใน `plugins/kru/models.py` — Alembic เท่านั้น, ADR-0005)

| ตาราง | ตำแหน่ง | คอลัมน์หลัก | FK / Constraint |
|---|---|---|---|
| `grade_mappings` | plugins/kru | school_id (nullable = system default), name, is_default, criteria (JSONB — [{grade, min_pct, max_pct, label_th}]), academic_level, is_active | → schools · Unique (school_id, name) |
| `report_documents` | plugins/kru | school_id, template_id, report_type (`grade_report`/`parent_report`/`analysis_pack`/`official`/`wpa`), scope (JSONB — course/class/student/term), report_json (JSONB — canonical §5), output_file_url, created_by, is_active | → schools, document_templates (**core shared**), users · soft-delete + scope school_id |

> **ไม่สร้างตารางซ้ำ:** แม่แบบใช้ `document_templates` ใน **core `app/models/`** (BYOT — ADR-0015: infrastructure ร่วม GovDoc + Teacher Reports, กัน import ข้าม plugin) · ประวัติรายงานวิเคราะห์ใช้ `score_analysis_reports` เดิม · คะแนนใช้ `student_performances` เดิม

**Status flow (report_documents):** `draft → generated → archived` (+ แนบไฟล์ output → archive อัตโนมัติ) · **Status flow (template):** `draft → (dry-run) → approved` — ดู govdoc §6

---

## 7. งาน Backend

ใหม่เป็น service `app/services/reports/` (หรือ `plugins/kru/reports/` ตาม ADR-0001 — เลือกตอน architecture-review) + router `app/api/v1/kru/reports.py`:

| Endpoint | สิทธิ์ | หน้าที่ |
|---|---|---|
| `GET /kru/reports/available` | teacher (scope school) | รายงานที่ "สร้างได้จริง" จากข้อมูลที่มี (ถ้า course ยังไม่มีคะแนน → ไม่แสดง/แจ้ง) |
| `POST /kru/reports/generate` | teacher | เลือก report_type + template_id + scope → สร้าง Report JSON (§5) → บันทึก `report_documents` → คืน id |
| `GET /kru/reports/{id}` | teacher (เจ้าของ) | ดึง Report JSON (preview) |
| `GET /kru/reports/{id}/download?format=docx\|pdf\|xlsx&sections=...` | teacher | export ผ่าน exporters เดิม (`generate_docx_report` / `generate_pdf_report` / `generate_excel_report` / `term_summary` PDF) + log file_activity |
| `POST /kru/reports/grade-mappings` | school_admin | สร้าง/แก้เกณฑ์เกรด (configurable ต่อโรงเรียน) |
| `GET /kru/reports/grade-mappings` | teacher | รายการเกณฑ์ (default + school) |
| `GET /kru/reports` | school_admin | archive รายงานที่ออกแล้ว |

**Lifecycle ของแม่แบบ (BYOT — ใช้ API ร่วมกับ GovDoc §7, ไม่สร้างซ้ำ):** `POST .../templates/{id}/validate` (Tag Validation) → `.../dry-run` (Mock Data render — PDPA ปลอดภัย) → `.../approve` (เป็นทางการ) — render ทั้งหมดผ่าน shared `app/services/template_engine/` (docxtpl)

**System Default Templates (seed มาพร้อมระบบ — ใช้ได้ทันทีไม่ต้องตั้งค่า):** ปพ.5 · ปพ.6/รายงานผู้ปกครอง · แผนการจัดการเรียนรู้ Active Learning · รายงานวิจัยชั้นเรียน CAR บทที่ 4 — เป็น `document_templates` แบบ `is_system_default=True` + variable dictionary มาตรฐาน (ดู §5) — render ผ่าน BYOT เดียวกับ GovDoc

**Cross-app service (กลุ่ม C):** `report_documents` (report_type=official/wpa) → ส่งต่อ GovDoc `school_documents` / วPA (Phase F) — ตัวเลขจาก score DB ไม่มี field กรอกเอง (ตามหลัก ai-teaching-assistant §6)

---

## 8. งาน Frontend

| งาน | รายละเอียด |
|---|---|
| หน้าเลือกเอกสาร | 3 กลุ่ม (A/B/C) → เลือก template + scope (course/class/student/term) — ตัวเลือก scope กรองตามข้อมูลจริง |
| Preview | แสดง Report JSON ↔ เอกสาร (Data Sync Inspector pattern จาก GovDoc) — ครูเห็นตัวเลขก่อนดาวน์โหลด |
| Download | .docx/.pdf/.xlsx (เลือก section เหมือน report card เดิม) + ปุ่ม "สร้างอีก" (เปลี่ยน scope) |
| เกณฑ์เกรด | หน้า school_admin: ตั้งช่วงคะแนน→เกรด (ตาราง + preview ทดสอบกับข้อมูลจริง) |
| Archive | `app/plugins/kru/reports/` (platform) — รายการ report_documents + ดาวน์โหลดซ้ำ |
| Suite shell | `app/suite/reports/*` (standalone) — โครงสร้างเดียว platform, ต่างที่ layout/auth |
| types | `frontend/types/reports.ts` — ตรง Pydantic (AGENTS ข้อ 5) |

---

## 9. Tier & Entitlement (ต่อ suite-dual-mode §4)

| ความสามารถ | Free | Paid (suite) | Platform |
|---|---|---|---|
| รายงานวิเคราะห์ pack (B) + export watermark | ✅ (template พื้นฐาน) | ✅ | ✅ |
| ปพ.1/ปพ.5/รายงานผู้ปกครอง (A) | ❌ | ✅ | ✅ + เกณฑ์เกรดโรงเรียน |
| Template โรงเรียน (หัวกระดาษ/เกณฑ์) | ❌ | ✅ | ✅ |
| Archive + RBAC + school scope | ❌ | ❌ | ✅ |
| เอกสารราชการ (C) + วPA/คศ.4 | ❌ | ✅ (ผ่าน GovDoc paid) | ✅ + cross-app |

---

## 10. ความสัมพันธ์กับฟีเจอร์อื่น (superset/reuse — ไม่สร้างซ้ำ)

| ฟีเจอร์ | ความสัมพันธ์ |
|---|---|
| [govdoc-engine.md](govdoc-engine.md) (Phase I) | **แม่แบบ + เอกสารราชการ:** ใช้ `document_templates` (**core shared — BYOT/docxtpl**, ADR-0015) + `schema_mapping`/hydration + lifecycle (validate/dry-run/approve) — ฟีเจอร์นี้เพิ่ม "report surface" (เลือก template + scope จากข้อมูลระบบ) — **render รายงานครู = consumer แรกของ core** (Layer 1 หลัง Layer 0 core เสร็จ) |
| [ai-teaching-assistant.md](ai-teaching-assistant.md) (Phase F) | **วPA/คศ.4:** รับ handoff (บท 1–3) + บท 4 จาก score DB — ฟีเจอร์นี้เป็นตัวประกอบเอกสารปลายทาง |
| [official-documents.md](official-documents.md) (Phase C) | distribution module ของ GovDoc — ใช้สำหรับแจกเอกสารรายงาน (รับทราบ/ดาวน์โหลด) |
| [teacher-projects.md](teacher-projects.md) (Phase D) | โครงการ/งบ → เอกสารโครงการ (กลุ่ม C) — ข้อมูลโครงการเติมลง template |
| [timetable.md](timetable.md) (Phase B) | teacher_duties → เอกสารภาระงาน/คำสั่ง (กลุ่ม C) |
| [suite-dual-mode.md](suite-dual-mode.md) (Phase A+E) | tier/entitlement + standalone shell — ทุกอย่างต้องผ่าน SuiteContext |

**ข้อตกลง:** ฟีเจอร์นี้ **ไม่สร้าง** GovDoc engine / วPA wiring / ตารางสอนใหม่ — สร้างเฉพาะ "report surface" (เลือก/ประกอบ/export) + grade_mappings + report_documents

---

## 11. Acceptance Criteria (แยกตามกลุ่ม)

| กลุ่ม | เกณฑ์ผ่าน |
|---|---|
| **A — ผลการเรียน** | ปพ.1 จากคะแนนจริง เกรดตรงเกณฑ์ที่ตั้ง (default สพฐ. + school override); GPA ถูก; รายงานผู้ปกครองภาษาไทยใช้ได้จริง (AI diagnostic → ภาษาเป็นธรรมชาติ); รายเทอมมีแล้ว → ประกอบใน pack |
| **B — วิเคราะห์** | เลือก section → export ครบ 3 format (docx/pdf/xlsx); ตัวเลขตรงกับ report card เดิม (ไม่คำนวณซ้ำต่างชุด); `available` ซ่อนรายงานที่ข้อมูลไม่พอ |
| **C — ราชการ** | ผ่าน GovDoc Phase I: template ราชการ + hydration ดึงตัวเลขจากระบบ; วPA/คศ.4 บท 4 ดึงจาก score DB อัตโนมัติ (ไม่มี field กรอกเอง) — ผ่าน proxy :3000 เต็ม flow |
| **BYOT (ทุกกลุ่ม)** | render ผ่าน `docxtpl` คง layout ต้นฉบับ 100% (เปรียบเทียบ pixel/โครงสร้าง .docx ก่อน-หลัง render — ต่างแค่ค่าที่ฉีด); Tag Validation จับแท็กผิด/ขาด required; Dry-Run ใช้ mock data (ไม่รั่วข้อมูลจริง); template ต้อง `approved` ก่อนใช้; render ผ่าน Jinja2 sandbox |
| **Cross-cutting** | ทุกตาราง RLS + scope school_id; UUID both-format; RBAC กันข้ามโรงเรียน (403); standalone ห้าม student data (รายงาน anonymized); ไฟล์ใหม่ ≤600 บรรทัด; ทดสอบผ่าน proxy :3000 |

---

## 12. ประมาณการ

> **ลำดับ (ตาม BYOT decision):** **Layer 0 core ก่อนเสมอ** (document_templates core + `app/services/template_engine/` + lifecycle API + seed system defaults — ~2–3 wk) → **Layer 1 render รายงานครู** (ตารางล่าง) → Layer 2 GovDoc เต็ม (extraction/Thai locale/Smart Doc — ดู govdoc-engine.md)

| กลุ่ม | ขอบเขต | ประมาณการ |
|---|---|---|
| **Layer 0 (core)** | template_engine (docxtpl + validate + dry-run + mock) + document_templates (core) + lifecycle API + seed ปพ.5/แผน/ผู้ปกครอง/CAR | ~2–3 wk |
| A | grade_mappings + ปพ.1/ปพ.5 + รายงานผู้ปกครอง (render ผ่าน Layer 0) | ~2–3 wk |
| B | Report Pack + available + export ครบ format | ~1–2 wk |
| C | report surface ต่อ GovDoc/F + วPA/คศ.4 ประกอบเอกสาร | ~2–3 wk (ต่อจาก Phase I/F) |
| **รวม (Layer 0+1)** | | **~5–8 wk** |

---

## 13. ADR ที่ต้องเขียน

**`ADR-0016-teacher-reports.md`** (พร้อมโค้ด PR แรก) — ล็อก:
- **Grade mapping เป็น deterministic config ต่อโรงเรียน** (ไม่ใช่ฟังก์ชันตายตัว) — default สพฐ. + school override; validation ช่วงคะแนนไม่ทับซ้อน
- **Report JSON เป็นสัญญากลาง** (เหมือน GovDoc canonical JSON) — analytics เดิมส่ง section เดียวกันทั้ง preview/download; **Report JSON = context_data ของ docxtpl โดยตรง** (ชื่อ field = ชื่อแท็ก)
- **แม่แบบใช้ `document_templates` (core shared — BYOT/ADR-0015)** — ไม่สร้างตารางแม่แบบซ้ำ; report_documents ผูก template_id; render ผ่าน `app/services/template_engine/` ร่วมกับ GovDoc
- **Standalone ห้าม student data** — รายงาน anonymized (anonymized_id + เลขที่) ในโหมด suite; Dry-Run ใช้ mock data เท่านั้น

**Deferred (ตัดออกจากรอบแรก):** เกรด 4 หน่วยกิต/รายวิชาแบบสพฐ. เต็มรูปแบบ (ทำใบ ปพ.1 ตามระเบียบทุกช่อง) · ลายเซ็นดิจิทัล · ส่งอีเมลรายงานผู้ปกครองอัตโนมัติ · เชื่อม สพฐ. (DMC/OBEC back office) · WYSIWYG จัดหน้าเว็บ (ตรงข้าม BYOT — ไม่ทำ)

---

## 14. สรุปสั้น (สำหรับ PLAN.md)

ระบบ "เอกสารรายงานของครู" ต่อยอดจากของที่มี: ข้อมูลคะแนน (`student_performances`), รายงานวิเคราะห์ 5 ระดับ (item/student/class/curriculum/term), exporters 3 format (docx/pdf/xlsx) → เพิ่ม **Report Service** (scope resolver + section builder + grade mapper) + `grade_mappings`/`report_documents` → เอกสาร 3 กลุ่ม (ปพ.1/รายงานผู้ปกครอง, pack วิเคราะห์, เอกสารราชการ/วPA) — **render ทั้งหมดผ่าน BYOT shared core (docxtpl — ADR-0015 ร่วมกับ GovDoc)** ลำดับ: core ก่อน → render รายงานครูก่อน → GovDoc เต็ม — ไม่สร้างของซ้ำ

---

*สร้าง: 2026-09-14 · อิงความเข้ากันได้จากโค้ดจริง (ดู §2) · ผ่าน architecture-review + pdpa-compliance ก่อนเริ่ม implement*
