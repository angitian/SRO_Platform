# 🔬 รายงานประเมินสถาปัตยกรรม: Atomic Exam Parser Pipeline
### Senior Software Architect & Product Director — EdTech Assessment

> **วันที่ประเมิน:** 6 กรกฎาคม 2569 (อัปเดต: + DocLayout-YOLO Integration Analysis)  
> **Codebase Reference:** SRO_app_V2 (KRU Workspace V2.8)  
> **Stack:** FastAPI (Python 3.11) + Next.js 14 + PostgreSQL 15  
> **เพิ่มเติม:** [DocLayout-YOLO](https://github.com/opendatalab/DocLayout-YOLO) — Local YOLO-based Layout Detector

---

## 🆕 ส่วนที่ 0: DocLayout-YOLO — Game Changer Analysis

### 0.1 DocLayout-YOLO คืออะไร?

**DocLayout-YOLO** คือโมเดล Object Detection สำหรับเอกสารโดยเฉพาะ พัฒนาโดย OpenDataLab บน YOLOv10 ด้วย:
- **Global-to-Local Controllable Receptive Module** — เข้าใจ layout ภาพรวมและรายละเอียดพร้อมกัน
- **Pre-trained บน DocSynth-300K** — dataset เอกสารสังเคราะห์ขนาดใหญ่ 300K ชิ้น
- **~80% mAP@0.5:0.95** บน DocLayNet/DocStructBench benchmarks
- **ทำงานบน CPU/GPU ได้** — ไม่ต้องพึ่ง Cloud API

### 0.2 Class ที่ DocLayout-YOLO ตรวจจับได้ (Out-of-the-Box)

```
Class ที่ detect ได้        ตรงกับ Pipeline ของเราหรือไม่?
──────────────────────────────────────────────────────────
Title                       ✅ → page_header
Text (Paragraph)            ✅ → question_block (บางส่วน)
Section Header              ✅ → instruction_block
Table                       ✅ → shared_context_block (TABLE)
Table Caption               ✅ → ป้ายกำกับตาราง
Figure (Image)              ✅ → shared_image_block
Figure Caption              ✅ → คำอธิบายรูป
Formula                     ⚠️ → ข้อสอบคณิตศาสตร์ (bonus!)
Footnote                    ✅ → instruction/note
Page Header / Page Footer   ✅ → page_header
──────────────────────────────────────────────────────────
ที่ขาด: question_block แยกรายข้อ → ต้อง fine-tune เพิ่ม
```

### 0.3 🎯 ผลกระทบต่อ Risk Register (ความเสี่ยงลดลงอย่างมีนัยสำคัญ)

| Risk เดิม | ความเสี่ยงเดิม | หลังใช้ DocLayout-YOLO | ลดลงเท่าไหร่ |
|-----------|-------------|----------------------|------------|
| R1: Vision model miss-detect | 🟡 MEDIUM | 🟢 **LOW** | ⬇️ **ลด 60%** — YOLO ไม่ใช้ API quota, reproducible |
| R4: Token cost overrun | 🟡 MEDIUM | 🟢 **VERY LOW** | ⬇️ **ลด 80–90%** — Stage 0 ไม่เสีย token เลย |
| R10: Vendor lock-in | 🟢 LOW | 🟢 **ELIMINATED** | ✅ **หมดไป** — YOLO รันในเครื่องทั้งหมด |
| R2: Thai OCR accuracy | 🟡 MEDIUM | 🟡 **MEDIUM** | → ไม่เปลี่ยน (YOLO detect เท่านั้น, OCR ยังต้อง VLM) |
| R3: Context Flattening | 🔴 HIGH | 🔴 **HIGH** | → ไม่เปลี่ยน (logic problem ไม่ใช่ vision problem) |

### 0.4 สถาปัตยกรรมใหม่: Hybrid Pipeline (YOLO + VLM)

```
┌─────────────────────────────────────────────────────────────────────┐
│           REVISED STAGE 0: Hybrid Layout Analyzer                   │
│                                                                     │
│  Full-page Image                                                    │
│       │                                                             │
│       ▼                                                             │
│  ┌─────────────────┐      ┌─────────────────────────────────────┐   │
│  │  DocLayout-YOLO │──►   │  LOCAL Pillow/OpenCV Crop Engine    │   │
│  │  (Local, FREE)  │      │  • Scale normalized → pixel coords  │   │
│  │  ~50ms/page     │      │  • Add ±8px padding                 │   │
│  │  0 token cost   │      │  • Classify: question/context/image │   │
│  └─────────────────┘      └──────────────┬──────────────────────┘   │
│                                          │                          │
│                                          ▼                          │
│                           ┌──────────────────────────┐             │
│                           │  Cropped Question Blocks  │             │
│                           │  (เฉพาะ question_block)   │             │
│                           └──────────────┬───────────┘             │
│                                          │                          │
│                                          ▼  ← เฉพาะตรงนี้ที่ใช้ API  │
│                             ┌────────────────────────┐             │
│                             │  GPT-4o-mini / Gemini  │             │
│                             │  Stage 1: Fast Router  │             │
│                             │  (Classification only) │             │
│                             └────────────────────────┘             │
└─────────────────────────────────────────────────────────────────────┘

Token Saving vs Original Plan:
  เดิม (Vision API ทั้งหน้า): ~800-1200 tokens/หน้า
  ใหม่ (YOLO local + crop):   ~0 tokens สำหรับ layout detection
  Stage 1 per question block: ~80-150 tokens/ข้อ
  ประหยัดรวม: 85-95% จากแผนเดิม
```

### 0.5 การเปรียบเทียบ: วิธีเดิม vs Hybrid YOLO

| มิติ | Vision API เดิม | Hybrid YOLO | ผู้ชนะ |
|-----|----------------|-------------|-------|
| ต้นทุน Layout Detection | $0.002-0.005/หน้า | **$0.00 (FREE)** | 🏆 YOLO |
| ความเร็ว Stage 0 | 2-5 วินาที (API latency) | **50-200ms (local)** | 🏆 YOLO |
| Accuracy บน Standard Docs | ~85-90% | **~80% mAP** | ↔️ ใกล้เคียง |
| Accuracy บนข้อสอบไทยเฉพาะ | ~75-85% | **ต้อง fine-tune** | 🏆 Vision API (ชั่วคราว) |
| Offline capability | ❌ ต้องเน็ต | **✅ Offline ได้** | 🏆 YOLO |
| Vendor dependency | ❌ สูง | **✅ ต่ำมาก** | 🏆 YOLO |
| เพิ่ม class ใหม่ได้ | ❌ ไม่ได้ (prompt เท่านั้น) | **✅ Fine-tune ได้** | 🏆 YOLO |

### 0.6 ⚠️ ข้อจำกัดของ DocLayout-YOLO ที่ต้องรู้

1. **ไม่มี class `question_block` โดย default** — ต้องใช้ `Text` class แทนก่อน แล้วค่อย fine-tune  
2. **ต้อง GPU สำหรับ production speed** — CPU ได้แต่ช้า (~500ms-1s/page)
3. **Input resolution ขนาด 1024px** — ต้อง pre-scale ภาพก่อน inference
4. **ไม่ handle multi-page context** — ยังต้องการ cross-page logic เพิ่ม
5. **Fine-tune ต้องใช้ annotated data** — ต้อง label ข้อสอบไทยอย่างน้อย 500-1000 ชิ้น

---

## 📊 Executive Summary (สรุปผู้บริหาร — อัปเดตหลัง DocLayout-YOLO)

| มิติ | แผนเดิม (Vision API Only) | แผนใหม่ (Hybrid YOLO) | การเปลี่ยนแปลง |
|------|--------------------------|----------------------|---------------|
| **Complexity** | 🔴 HIGH | 🟡 **MEDIUM-HIGH** | ⬇️ ลดลง |
| **POC Timeline** | 🟡 4–6 สัปดาห์ | 🟡 **4–5 สัปดาห์** | ⬇️ เร็วขึ้น 1 wk |
| **Production Timeline** | 🔴 14–20 สัปดาห์ | 🟡 **11–16 สัปดาห์** | ⬇️ เร็วขึ้น 3-4 wk |
| **ความเสี่ยงรวม** | 🔴 HIGH | 🟡 **MEDIUM** | ⬇️ ลดลงมาก |
| **ต้นทุน AI Token/หน้า** | $0.003–0.008 | **$0.0005–0.002** | ⬇️ **ลด 80%** |
| **ต้นทุน Infrastructure เพิ่ม** | $0 | **GPU server หรือ CPU+** | ⬆️ เพิ่มขึ้น |
| **คุ้มค่าทำระบบนี้ไหม?** | ✅ YES | ✅ **YES (คุ้มกว่าเดิม)** | ✅ ดีขึ้น |

---

## 🧭 ส่วนที่ 1: Complexity & Timeline Evaluation

### 1.1 ระดับความซับซ้อนโดยรวม: 🔴 HIGH

ระบบนี้ไม่ใช่แค่ "parse PDF" ธรรมดา แต่คือ **Multi-Stage AI Orchestration Pipeline** ที่ต้องจัดการ:

```
Complexity Breakdown
─────────────────────────────────────────────────────────────────
ด้าน                          ระดับ     เหตุผล
─────────────────────────────────────────────────────────────────
Stage 0: Layout Analysis      HIGH      Vision model ต้องเข้าใจ
                                        layout ข้อสอบไทยที่ไม่ตรงมาตรฐาน
Stage 1: Fast Router          MEDIUM    Classification task ค่อนข้างตรงไปตรงมา
                                        แต่ edge case เยอะ
Stage 2: Context Flattening   HIGH      Hard Problem — ต้อง copy บริบทซ้ำ
                                        รายข้อโดยไม่ให้ data corrupt
DB Schema Design              MEDIUM    ออกแบบ atomic schema ไม่ยาก
                                        แต่ index optimization ต้องพิถีพิถัน
Integration (FastAPI+Next.js) MEDIUM    มี codebase พร้อมแล้ว แต่ต้อง
                                        refactor pipeline ใหม่ทั้งหมด
Thai Language Edge Cases      VERY HIGH ปัญหาหนักที่สุด (ดูข้อ 1.4)
─────────────────────────────────────────────────────────────────
```

---

### 1.2 Timeline Estimation (แบบ Realistic ไม่มีน้ำ)

#### 🧪 POC Phase (Proof of Concept) — 4–6 สัปดาห์

```
WEEK 1–2: Foundation
  ✅ Setup Vision API calls (GPT-4o-mini / Gemini Flash)
  ✅ Stage 0: Bounding Box detector + Pillow Crop
  ✅ ทดสอบกับข้อสอบตัวอย่าง 20–30 หน้า
  ✅ Validate Normalized Coordinate accuracy

WEEK 3: Classification Router
  ✅ Stage 1: Fast Router Prompt Engineering
  ✅ Tags Registry สำหรับ MULTIPLE_CHOICE, MATCHING, UNSCRAMBLE
  ✅ ทดสอบ routing accuracy ด้วย test set เล็ก

WEEK 4–5: Core Parser + DB
  ✅ Stage 2: multiple_choice + unscramble parser
  ✅ Context Flattening Engine (เวอร์ชั่น Basic)
  ✅ PostgreSQL Schema + migration script
  ✅ FastAPI endpoint รับ pipeline ครบวงจร

WEEK 6: Integration Demo
  ✅ ต่อกับ Next.js frontend แสดงผล JSON ที่ parse ได้
  ✅ วัด accuracy, latency, token cost
  ✅ Stakeholder demo
```

**POC Deliverable:** ระบบสามารถ parse ข้อสอบ multiple choice และ unscramble จาก PDF ได้ถูกต้อง ~80%

---

#### 🏭 Production-Ready Phase — 14–20 สัปดาห์ (รวม POC)

```
WEEK 7–9: Edge Case Hardening
  ⚙️ Shared Context (ข้อ 1-6 อ่านจากตาราง) — ยากมาก
  ⚙️ Image Context (โจทย์มีรูปประกอบ) — ต้อง multimodal
  ⚙️ Mixed-layout pages (หลายคอลัมน์, ข้อสอบสลับหน้า)
  ⚙️ Thai font rendering issues (bitmap font in old PDFs)

WEEK 10–11: Parser Coverage
  ⚙️ TRUE_FALSE, MATCHING, FILL_BLANK, READING parsers
  ⚙️ Prompt Registry system (YAML/JSON based)
  ⚙️ Re-alignment algorithm สำหรับ option ที่กระจัดกระจาย

WEEK 12–13: Quality Control Layer
  ⚙️ Confidence scoring per item
  ⚙️ Human-in-the-Loop (HITL) review queue
  ⚙️ Fallback strategy เมื่อ parser ล้มเหลว
  ⚙️ Idempotency + retry logic

WEEK 14–15: Open API Design
  ⚙️ Assessment Item Query API (/api/v1/assessment-items)
  ⚙️ Filter by สาระ, ชั้น, ตัวชี้วัด, ระดับความยาก
  ⚙️ Rate limiting + API key management
  ⚙️ API Documentation (OpenAPI spec)

WEEK 16–17: Performance & Scalability
  ⚙️ Async batch processing (Celery queue)
  ⚙️ Redis caching สำหรับ Vision results
  ⚙️ Database index optimization
  ⚙️ Load testing (target: 100 docs/hour)

WEEK 18–20: Stabilization & Go-Live
  ⚙️ End-to-end testing with real exam sets
  ⚙️ Security audit (Open API exposure)
  ⚙️ Monitoring dashboards
  ⚙️ Documentation + runbook
```

**หมายเหตุ Timeline:** ตัวเลขนี้สมมติว่ามีทีม 2–3 คน (1 Backend AI Engineer + 1 Full-stack + 0.5 DevOps) ถ้าคนเดียวให้ x1.8–2.0

---

### 1.3 การประเมินสำหรับโปรเจคปัจจุบัน (SRO_app_V2)

> **สถานะปัจจุบัน:** มี `AssessmentItem` model ใน `plugins/kru/models.py` + `document_service.py` พร้อม upload flow + `extraction_service.py` skeleton

#### ✅ สิ่งที่มีอยู่แล้วและใช้ได้ต่อ:
- FastAPI skeleton + async patterns — ✅ พร้อมใช้
- Document upload + file hash dedup — ✅ ใช้ได้เลย
- `AssessmentItem` model — ⚠️ มีแต่ต้องเพิ่ม atomic fields จำนวนมาก
- Celery + Redis configuration — ✅ มีแล้วแต่ยังไม่ใช้งาน (perfect สำหรับ pipeline queue)
- LLM service layer (`services/llm/`) — ✅ ต่อ OpenAI API ได้ทันที
- OBEC curriculum DB — ✅ ข้อมูลตัวชี้วัดพร้อมใช้ map

#### 🔧 สิ่งที่ต้องสร้างใหม่:
- Stage 0 Vision Bounding Box Service — ❌ ต้องสร้างใหม่ทั้งหมด
- Stage 1 Fast Router — ❌ ต้องสร้างใหม่
- Stage 2 Specialized Parser (Strategy Pattern) — ❌ ต้องสร้างใหม่
- Context Flattening Engine — ❌ ต้องสร้างใหม่ (ยากที่สุด)
- Pipeline Orchestrator — ❌ ต้องสร้างใหม่
- Assessment Item Atomic Schema migration — ⚠️ Alembic migration จาก schema เดิม

#### ⏱️ ความยากในการ Retrofit ระบบปัจจุบัน:
```
POC บน codebase ปัจจุบัน:       3–4 สัปดาห์ (เร็วกว่า greenfield 2 สัปดาห์)
Production-grade integration:   10–14 สัปดาห์ เพิ่มเติม
รวมทั้งหมด:                     13–18 สัปดาห์
```

---

### 1.4 🚨 จุดคอขวดและ Edge Cases ที่ยากที่สุด

#### Edge Case #1: Multi-Page Question Context (ความยากระดับ HELL)
```
สถานการณ์: ข้อสอบอ่านเนื้อเรื่องหน้า 1 แล้วมาตอบคำถามข้อ 1–8 หน้า 2
ปัญหา: Stage 0 ไม่รู้ว่า context block หน้า 1 เชื่อมกับ question block หน้า 2
วิธีแก้ที่เป็นไปได้: Cross-page context linking โดยใช้ question_no range detection
ความซับซ้อน: HIGH — ต้องการ Page-level state machine
```

#### Edge Case #2: Thai Bitmap Fonts in Scanned PDFs
```
สถานการณ์: ข้อสอบเก่าที่สแกนมาเป็น image PDF ฟอนต์ไทยอาจเป็น bitmap
ปัญหา: OCR accuracy สำหรับภาษาไทยยังต่ำ โดยเฉพาะ สระ วรรณยุกต์ ตัวเลข
วิธีแก้: ใช้ Gemini 1.5 Flash (Native Thai OCR ดีกว่า GPT-4o-mini สำหรับภาษาไทย)
ความซับซ้อน: MEDIUM-HIGH — ต้องทดสอบหลาย model
```

#### Edge Case #3: Choice Re-alignment Hell
```
สถานการณ์: ข้อสอบปรนัยพิมพ์ช้อยส์แนวนอน 2 คอลัมน์:
  "ก. กรุงเทพ   ข. เชียงใหม่
   ค. ขอนแก่น   ง. หาดใหญ่"
ปัญหา: Crop ออกมาแล้ว LLM อาจ merge ก. และ ค. เป็นช้อยส์เดียว
วิธีแก้: Layout-aware crop + explicit re-alignment prompt
ความซับซ้อน: HIGH — ต้องใช้ Vision model เข้าใจ table-like layout
```

#### Edge Case #4: Shared Image Context (รูปประกอบโจทย์)
```
สถานการณ์: "จากแผนภูมิด้านล่าง ตอบคำถามข้อ 3–6"
ปัญหา: รูปภาพต้องถูก embed ใน parent_image_url ของทุก Record
วิธีแก้: Stage 0 ต้อง tag shared_image_block แยก + upload to storage
ความซับซ้อน: VERY HIGH — ต้องการ Image hosting + URL management
```

#### Edge Case #5: Mixed Question Types per Page
```
สถานการณ์: หน้าเดียวมีทั้งปรนัย อัตนัย และเติมคำในช่องว่าง
ปัญหา: Stage 0 Bounding Box ต้องแม่นยำมากพอที่จะแยกได้
วิธีแก้: ทำ Overlap detection + minimum bounding box validation
ความซับซ้อน: HIGH
```

---

## 🗄️ ส่วนที่ 2: Database Schema Draft (PostgreSQL)

### 2.1 ตาราง `assessment_items` (Atomic Schema)

```sql
-- ================================================================
-- TABLE: assessment_items
-- Purpose: Atomic, self-contained assessment item records
--          Fully decoupled from teacher/course IDs
--          Optimized for Open API query patterns
-- ================================================================

CREATE TABLE assessment_items (
    -- ─── Primary Key ───────────────────────────────────────────
    id                      UUID            PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- ─── Source Traceability (Internal Use Only) ────────────────
    -- NOTE: These fields are for internal audit ONLY.
    --       The Open API queries MUST NOT filter by these fields.
    --       They are intentionally NOT indexed for query performance.
    source_document_id      UUID            REFERENCES documents(id) ON DELETE SET NULL,
    created_by_user_id      UUID            REFERENCES users(id) ON DELETE SET NULL,
    extraction_batch_id     UUID,           -- Groups items from the same parsing job
    
    -- ─── Question Identity ──────────────────────────────────────
    question_no             INTEGER,        -- ลำดับข้อในชุดข้อสอบต้นฉบับ (เพื่อ display)
    question_body           TEXT            NOT NULL,  -- เนื้อหาคำถามหลัก (cleaned)
    question_type           VARCHAR(30)     NOT NULL,  -- Enum: MULTIPLE_CHOICE | TRUE_FALSE | 
                                                       --       MATCHING | UNSCRAMBLE | FILL_BLANK |
                                                       --       READING | UNKNOWN
    
    -- ─── Answer Content (Type-Specific) ────────────────────────
    -- สำหรับ MULTIPLE_CHOICE: choices = [{"key":"ก","text":"...","is_correct":false}, ...]
    -- สำหรับ UNSCRAMBLE: choices = ["word1", "word2", "word3"]
    -- สำหรับ MATCHING: choices = [{"left":"A","right":"1"}, ...]
    -- สำหรับ FILL_BLANK: choices = [{"blank_no":1,"answer":"..."}]
    choices                 JSONB,
    correct_answer          TEXT,           -- Key ตัวเลือกที่ถูก (เช่น "ก", "true", "1")
    correct_answer_explain  TEXT,           -- คำอธิบายเฉลย
    
    -- ─── Context Flattening Fields ─────────────────────────────
    -- หัวใจของ Atomic Design: ทุก record ต้องสมบูรณ์ในตัวเอง
    has_parent_context      BOOLEAN         NOT NULL DEFAULT FALSE,
    parent_context_type     VARCHAR(20),    -- 'text' | 'table' | 'image' | 'mixed'
    parent_context_markdown TEXT,           -- Table/passage ที่ flatten แล้ว (Markdown)
    parent_image_url        TEXT,           -- URL ของรูปบริบทที่ upload แล้ว
    
    -- ─── Thai Curriculum Metadata (Open API Filter Fields) ──────
    -- *** ฟิลด์เหล่านี้คือ "กุญแจ" สำหรับ Open API Query ***
    
    -- สาระการเรียนรู้ (OBEC Subject Area Code)
    -- เช่น 'T01'=ภาษาไทย, 'MA'=คณิตศาสตร์, 'SC'=วิทยาศาสตร์
    subject_area_code       VARCHAR(10)     NOT NULL,
    subject_area_name_th    VARCHAR(100),   -- ชื่อสาระภาษาไทย
    
    -- ระดับชั้น
    -- เช่น 'P1','P2',...,'P6' = ป.1-6 | 'M1'-'M6' = ม.1-6
    grade_level             VARCHAR(5)      NOT NULL,
    
    -- ตัวชี้วัด สพฐ. (OBEC Learning Indicator)
    -- เช่น 'T1.1/P1-1' = ภาษาไทย มาตรฐาน ท1.1 ชั้น ป.1 ข้อที่ 1
    obec_indicator_code     VARCHAR(30),
    obec_indicator_text     TEXT,           -- ข้อความตัวชี้วัดเต็ม
    
    -- หน่วยการเรียนรู้ / Unit
    learning_unit           VARCHAR(200),
    
    -- ระดับความยาก (Bloom's Taxonomy inspired)
    -- 1=จำ, 2=เข้าใจ, 3=ประยุกต์, 4=วิเคราะห์, 5=ประเมิน, 6=สร้างสรรค์
    difficulty_level        SMALLINT        CHECK (difficulty_level BETWEEN 1 AND 6),
    difficulty_label        VARCHAR(20),    -- 'easy' | 'medium' | 'hard'
    
    -- ─── AI Pipeline Metadata ──────────────────────────────────
    pipeline_stage0_model   VARCHAR(50),    -- Model ที่ใช้ใน Stage 0
    pipeline_stage1_tag     VARCHAR(30),    -- Router tag จาก Stage 1
    pipeline_stage2_parser  VARCHAR(50),    -- Parser version ที่ใช้
    ai_confidence_score     NUMERIC(4,3),   -- 0.000–1.000 confidence score
    raw_extracted_json      JSONB,          -- Raw JSON จาก Stage 2 (ก่อน clean)
    
    -- ─── Status & Lifecycle ────────────────────────────────────
    review_status           VARCHAR(20)     NOT NULL DEFAULT 'pending_review',
                                            -- 'pending_review' | 'approved' | 'rejected' | 'needs_correction'
    is_active               BOOLEAN         NOT NULL DEFAULT TRUE,
    rejection_reason        TEXT,
    reviewed_by             UUID            REFERENCES users(id),
    reviewed_at             TIMESTAMPTZ,
    
    -- ─── Timestamps ────────────────────────────────────────────
    created_at              TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    
    -- ─── Constraints ───────────────────────────────────────────
    CONSTRAINT chk_question_type CHECK (
        question_type IN ('MULTIPLE_CHOICE', 'TRUE_FALSE', 'MATCHING', 
                          'UNSCRAMBLE', 'FILL_BLANK', 'READING', 'UNKNOWN')
    ),
    CONSTRAINT chk_review_status CHECK (
        review_status IN ('pending_review', 'approved', 'rejected', 'needs_correction')
    ),
    CONSTRAINT chk_context_consistency CHECK (
        -- ถ้า has_parent_context=TRUE ต้องมี context อย่างน้อยอย่างใดอย่างหนึ่ง
        (has_parent_context = FALSE) OR 
        (parent_context_markdown IS NOT NULL OR parent_image_url IS NOT NULL)
    )
);

-- ─── AUTO-UPDATE updated_at trigger ────────────────────────────
CREATE OR REPLACE FUNCTION update_assessment_items_updated_at()
RETURNS TRIGGER AS $$
BEGIN NEW.updated_at = NOW(); RETURN NEW; END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_assessment_items_updated_at
BEFORE UPDATE ON assessment_items
FOR EACH ROW EXECUTE FUNCTION update_assessment_items_updated_at();
```

---

### 2.2 Index Strategy (🚀 Millisecond-level Query)

```sql
-- ================================================================
-- INDEX STRATEGY
-- ปรัชญา: Open API ยิง filter by สาระ+ชั้น+ตัวชี้วัด+ความยาก
--         ต้องตอบ < 50ms สำหรับ dataset 100,000+ records
-- ================================================================

-- [INDEX 1] ★ MOST CRITICAL — Composite index สำหรับ Open API Query
-- ครอบคลุม query pattern: WHERE subject_area_code='T01' AND grade_level='P3' 
--                          AND review_status='approved' AND is_active=TRUE
-- ลำดับ column สำคัญมาก: cardinality ต่ำ→สูง (selectivity)
CREATE INDEX idx_items_api_filter ON assessment_items (
    subject_area_code,
    grade_level,
    review_status,
    is_active,
    difficulty_level
) WHERE is_active = TRUE AND review_status = 'approved';
-- Partial Index: ลด index size ~60% เพราะ filter เฉพาะ approved+active

-- [INDEX 2] ตัวชี้วัด สพฐ. (หน่วยย่อยที่สุด ต้องค้นเร็ว)
CREATE INDEX idx_items_obec_indicator ON assessment_items (obec_indicator_code)
WHERE is_active = TRUE AND review_status = 'approved';

-- [INDEX 3] Question Type (สำหรับ filter ประเภทข้อสอบ)
CREATE INDEX idx_items_question_type ON assessment_items (question_type)
WHERE is_active = TRUE;

-- [INDEX 4] Source Document (สำหรับ internal audit, soft delete cascade)
CREATE INDEX idx_items_source_doc ON assessment_items (source_document_id);

-- [INDEX 5] Extraction Batch (สำหรับ batch operation tracking)
CREATE INDEX idx_items_extraction_batch ON assessment_items (extraction_batch_id);

-- [INDEX 6] Review Queue (สำหรับ HITL dashboard)
CREATE INDEX idx_items_review_queue ON assessment_items (review_status, created_at DESC)
WHERE review_status = 'pending_review';

-- [INDEX 7] Full-text search บน question_body (PostgreSQL GIN)
-- สำหรับ Open API ที่รองรับ keyword search
CREATE INDEX idx_items_fts ON assessment_items 
USING GIN (to_tsvector('simple', question_body));

-- [INDEX 8] JSONB index บน choices (สำหรับ query เข้าไปใน choices array)
CREATE INDEX idx_items_choices_gin ON assessment_items USING GIN (choices);
```

---

### 2.3 ตารางเสริม: `extraction_batches` (Pipeline Job Tracking)

```sql
CREATE TABLE extraction_batches (
    id                  UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id         UUID        REFERENCES documents(id),
    initiated_by        UUID        REFERENCES users(id),
    status              VARCHAR(20) NOT NULL DEFAULT 'queued',
                                    -- 'queued'|'stage0_running'|'stage1_running'|
                                    --  'stage2_running'|'completed'|'failed'|'partial'
    total_pages         INTEGER,
    processed_pages     INTEGER     DEFAULT 0,
    total_items_found   INTEGER     DEFAULT 0,
    failed_items        INTEGER     DEFAULT 0,
    
    -- Cost tracking
    stage0_tokens_used  INTEGER,
    stage1_tokens_used  INTEGER,
    stage2_tokens_used  INTEGER,
    estimated_cost_usd  NUMERIC(8,4),
    
    -- Timing
    stage0_completed_at TIMESTAMPTZ,
    stage1_completed_at TIMESTAMPTZ,
    stage2_completed_at TIMESTAMPTZ,
    error_log           JSONB,
    
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_batches_document ON extraction_batches(document_id);
CREATE INDEX idx_batches_status ON extraction_batches(status) WHERE status != 'completed';
```

---

## 🐍 ส่วนที่ 3: Python Boilerplate (Stage 0 → Stage 1)

### 3.1 โครงสร้าง Service Files (แนะนำให้วางใน codebase ปัจจุบัน)

```
backend/app/services/exam_parser/
├── __init__.py
├── pipeline_orchestrator.py   ← Entry point
├── stage0_layout_analyzer.py  ← Vision + Crop (โค้ดด้านล่าง)
├── stage1_fast_router.py      ← Classification
├── stage2_parsers/
│   ├── __init__.py
│   ├── base_parser.py
│   ├── multiple_choice_parser.py
│   ├── unscramble_parser.py
│   └── context_flattener.py
└── schemas.py                 ← Pydantic models สำหรับ pipeline
```

---

### 3.2 `schemas.py` — Pydantic Models

```python
# backend/app/services/exam_parser/schemas.py
"""
Pydantic schemas for the Atomic Exam Parser Pipeline.
"""
from pydantic import BaseModel, Field
from typing import List, Optional, Literal, Any
from enum import Enum

class QuestionType(str, Enum):
    MULTIPLE_CHOICE = "MULTIPLE_CHOICE"
    TRUE_FALSE = "TRUE_FALSE"
    MATCHING = "MATCHING"
    UNSCRAMBLE = "UNSCRAMBLE"
    FILL_BLANK = "FILL_BLANK"
    READING = "READING"
    TABLE_CONTEXT = "TABLE_CONTEXT"
    IMAGE_CONTEXT = "IMAGE_CONTEXT"
    UNKNOWN = "UNKNOWN"

class BlockType(str, Enum):
    QUESTION_BLOCK = "question_block"
    SHARED_CONTEXT_BLOCK = "shared_context_block"
    SHARED_IMAGE_BLOCK = "shared_image_block"
    INSTRUCTION_BLOCK = "instruction_block"
    PAGE_HEADER = "page_header"

# ─── Stage 0 Schemas ────────────────────────────────────────────

class BoundingBox(BaseModel):
    """Normalized coordinates [0–1000] in [ymin, xmin, ymax, xmax] format."""
    id: int
    type: BlockType
    bbox: List[int] = Field(..., min_items=4, max_items=4)
    # Optional: question range for shared context (e.g., covers Q1-Q6)
    covers_question_range: Optional[tuple[int, int]] = None
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)

class Stage0Output(BaseModel):
    """Output from Stage 0: Layout Analyzer."""
    page_index: int
    image_width_px: int
    image_height_px: int
    blocks: List[BoundingBox]
    model_used: str
    tokens_consumed: int

class CroppedBlock(BaseModel):
    """A cropped image block ready for Stage 1."""
    block_id: int
    block_type: BlockType
    image_b64: str          # Base64-encoded cropped image
    image_path: Optional[str] = None  # Temp file path (alternative to b64)
    covers_question_range: Optional[tuple[int, int]] = None

# ─── Stage 1 Schemas ────────────────────────────────────────────

class Stage1RouterOutput(BaseModel):
    """Output from Stage 1: Fast Router Classification."""
    block_id: int
    question_no: Optional[int] = None
    question_type: QuestionType
    has_image: bool = False
    has_parent_context: bool = False
    estimated_parser: str
    classification_confidence: float = Field(ge=0.0, le=1.0)
    tokens_consumed: int

# ─── Pipeline Schemas ────────────────────────────────────────────

class PipelinePageResult(BaseModel):
    """Combined result for a single page after Stage 0 + Stage 1."""
    page_index: int
    stage0: Stage0Output
    routed_blocks: List[Stage1RouterOutput]
```

---

### 3.3 `stage0_layout_analyzer.py` — Vision Bounding Box + Crop

```python
# backend/app/services/exam_parser/stage0_layout_analyzer.py
"""
Stage 0: Layout Analyzer
Responsibilities:
  1. Send full-page image to Vision model → receive Bounding Boxes
  2. Scale normalized coords to pixel coords
  3. Add padding margin
  4. Crop image locally using Pillow
  5. Return cropped blocks as base64 strings
"""

import base64
import io
import logging
from typing import List, Tuple
from pathlib import Path

from PIL import Image
import httpx
from openai import AsyncOpenAI

from .schemas import (
    BoundingBox, BlockType, CroppedBlock, Stage0Output
)

logger = logging.getLogger(__name__)

# ─── System Prompt for Vision Model ─────────────────────────────

STAGE0_SYSTEM_PROMPT = """คุณคือ Layout Analyzer สำหรับข้อสอบภาษาไทย
หน้าที่ของคุณ: ตรวจจับพื้นที่ของแต่ละ block บนหน้าข้อสอบ
ห้าม: ทำ OCR, อ่านข้อความ, หรือตอบคำถาม

ให้ระบุ bounding box ของแต่ละ block ในรูปแบบ JSON เท่านั้น
พิกัดในระบบ normalized [0-1000] โดย:
  - ymin: ระยะจากขอบบน (0=ขอบบน, 1000=ขอบล่าง)  
  - xmin: ระยะจากขอบซ้าย (0=ขอบซ้าย, 1000=ขอบขวา)
  - ymax, xmax: ขอบล่างและขวาของ block

ประเภท block:
  - question_block: ข้อสอบรายข้อ (ข้อ 1, ข้อ 2, ...)
  - shared_context_block: เนื้อเรื่อง/ตาราง/ข้อมูลที่ใช้ร่วมหลายข้อ
  - shared_image_block: รูปภาพประกอบที่ใช้ร่วมหลายข้อ
  - instruction_block: คำสั่ง/คำอธิบายรูปแบบข้อสอบ
  - page_header: หัวข้อเพจ/ชื่อวิชา

Response format (JSON only, no explanation):
{
  "blocks": [
    {"id": 1, "type": "question_block", "bbox": [ymin, xmin, ymax, xmax]},
    {"id": 2, "type": "shared_context_block", "bbox": [ymin, xmin, ymax, xmax],
     "covers_question_range": [1, 6]}
  ]
}"""


class LayoutAnalyzer:
    """
    Stage 0: Vision-based layout detection and image cropping.
    """
    
    PADDING_PX = 8  # Safety padding added to each crop
    
    def __init__(self, openai_client: AsyncOpenAI, model: str = "gpt-4o-mini"):
        self.client = openai_client
        self.model = model
    
    async def analyze_page(
        self,
        image: Image.Image,
        page_index: int = 0
    ) -> Tuple[Stage0Output, List[CroppedBlock]]:
        """
        Analyze a full-page exam image and return bounding boxes + cropped blocks.
        
        Args:
            image: PIL Image of full exam page (high resolution recommended)
            page_index: Page number (0-indexed)
            
        Returns:
            Tuple of (Stage0Output, List[CroppedBlock])
        """
        img_w, img_h = image.size
        logger.info(f"Stage 0: Analyzing page {page_index} ({img_w}x{img_h}px)")
        
        # Convert image to base64 for API
        img_b64 = self._image_to_base64(image)
        
        # Call Vision model
        raw_response = await self._call_vision_api(img_b64)
        
        # Parse bounding boxes from response
        bboxes, tokens_used = self._parse_bbox_response(raw_response)
        
        stage0_output = Stage0Output(
            page_index=page_index,
            image_width_px=img_w,
            image_height_px=img_h,
            blocks=bboxes,
            model_used=self.model,
            tokens_consumed=tokens_used
        )
        
        # Crop images locally
        cropped_blocks = self._crop_blocks(image, bboxes, img_w, img_h)
        
        logger.info(
            f"Stage 0 complete: {len(bboxes)} blocks detected, "
            f"{tokens_used} tokens used"
        )
        return stage0_output, cropped_blocks
    
    async def _call_vision_api(self, img_b64: str) -> dict:
        """Send image to Vision model and get raw response."""
        response = await self.client.chat.completions.create(
            model=self.model,
            max_tokens=2048,
            temperature=0,  # Deterministic layout detection
            messages=[
                {"role": "system", "content": STAGE0_SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{img_b64}",
                                "detail": "high"
                            }
                        },
                        {
                            "type": "text",
                            "text": "วิเคราะห์ layout ของหน้าข้อสอบนี้และระบุ bounding box ของแต่ละ block"
                        }
                    ]
                }
            ],
            response_format={"type": "json_object"}
        )
        
        content = response.choices[0].message.content
        tokens = response.usage.total_tokens
        
        import json
        return {"content": json.loads(content), "tokens": tokens}
    
    def _parse_bbox_response(self, raw_response: dict) -> Tuple[List[BoundingBox], int]:
        """Parse and validate bounding boxes from Vision model response."""
        import json
        
        content = raw_response["content"]
        tokens = raw_response["tokens"]
        bboxes = []
        
        raw_blocks = content.get("blocks", [])
        
        for block in raw_blocks:
            try:
                bbox_coords = block.get("bbox", [])
                if len(bbox_coords) != 4:
                    logger.warning(f"Invalid bbox coords for block {block.get('id')}: {bbox_coords}")
                    continue
                
                # Clamp to [0, 1000] range
                bbox_coords = [max(0, min(1000, c)) for c in bbox_coords]
                
                # Validate: ymin < ymax and xmin < xmax
                ymin, xmin, ymax, xmax = bbox_coords
                if ymin >= ymax or xmin >= xmax:
                    logger.warning(f"Degenerate bbox skipped: {bbox_coords}")
                    continue
                
                block_type_str = block.get("type", "question_block")
                try:
                    block_type = BlockType(block_type_str)
                except ValueError:
                    block_type = BlockType.QUESTION_BLOCK
                
                covers_range = block.get("covers_question_range")
                
                bboxes.append(BoundingBox(
                    id=block["id"],
                    type=block_type,
                    bbox=bbox_coords,
                    covers_question_range=tuple(covers_range) if covers_range else None,
                    confidence=block.get("confidence", 1.0)
                ))
            except Exception as e:
                logger.error(f"Error parsing block {block}: {e}")
                continue
        
        return bboxes, tokens
    
    def _crop_blocks(
        self,
        image: Image.Image,
        bboxes: List[BoundingBox],
        img_w: int,
        img_h: int
    ) -> List[CroppedBlock]:
        """
        Crop image regions from normalized coordinates.
        Adds PADDING_PX safety margin to each crop.
        """
        cropped_blocks = []
        pad = self.PADDING_PX
        
        for bbox in bboxes:
            ymin_norm, xmin_norm, ymax_norm, xmax_norm = bbox.bbox
            
            # Scale normalized [0-1000] → pixel coordinates
            x1 = int((xmin_norm / 1000) * img_w)
            y1 = int((ymin_norm / 1000) * img_h)
            x2 = int((xmax_norm / 1000) * img_w)
            y2 = int((ymax_norm / 1000) * img_h)
            
            # Apply padding with boundary clamp
            x1 = max(0, x1 - pad)
            y1 = max(0, y1 - pad)
            x2 = min(img_w, x2 + pad)
            y2 = min(img_h, y2 + pad)
            
            # Crop
            try:
                cropped = image.crop((x1, y1, x2, y2))
                crop_b64 = self._image_to_base64(cropped, quality=90)
                
                cropped_blocks.append(CroppedBlock(
                    block_id=bbox.id,
                    block_type=bbox.type,
                    image_b64=crop_b64,
                    covers_question_range=bbox.covers_question_range
                ))
            except Exception as e:
                logger.error(f"Crop failed for block {bbox.id}: {e}")
                continue
        
        return cropped_blocks
    
    @staticmethod
    def _image_to_base64(image: Image.Image, quality: int = 85) -> str:
        """Convert PIL Image to base64 string (JPEG)."""
        buffer = io.BytesIO()
        # Convert to RGB if needed (e.g., RGBA PNG)
        if image.mode in ("RGBA", "P"):
            image = image.convert("RGB")
        image.save(buffer, format="JPEG", quality=quality, optimize=True)
        return base64.b64encode(buffer.getvalue()).decode("utf-8")
```

---

### 3.4 `stage1_fast_router.py` — Classification Router

```python
# backend/app/services/exam_parser/stage1_fast_router.py
"""
Stage 1: Fast Router
Responsibilities:
  - Classify each cropped block into a question type
  - Determine if block has image/context dependencies
  - Route to appropriate Stage 2 parser
  - MUST NOT extract content or find answers
  - Input budget: ≤ 300 tokens per block
"""

import logging
import json
import asyncio
from typing import List

from openai import AsyncOpenAI

from .schemas import CroppedBlock, Stage1RouterOutput, QuestionType, BlockType

logger = logging.getLogger(__name__)

# ─── Router Prompt ───────────────────────────────────────────────

STAGE1_ROUTER_SYSTEM = """คุณคือ Exam Type Classifier
หน้าที่: ดูภาพข้อสอบย่อยและจำแนกประเภท เท่านั้น
ห้าม: อ่านเนื้อหาข้อสอบ, หาคำตอบ, หรือ extract ข้อความ

ให้ตอบ JSON เท่านั้น:
{
  "question_no": <int or null>,
  "question_type": "<MULTIPLE_CHOICE|TRUE_FALSE|MATCHING|UNSCRAMBLE|FILL_BLANK|READING|UNKNOWN>",
  "has_image": <bool>,
  "has_parent_context": <bool>,
  "confidence": <0.0-1.0>
}

คำอธิบาย question_type:
- MULTIPLE_CHOICE: มีตัวเลือก ก ข ค ง หรือ a b c d
- TRUE_FALSE: ถูก/ผิด, ใช่/ไม่ใช่
- MATCHING: จับคู่ สองคอลัมน์
- UNSCRAMBLE: เรียงประโยค มักมีเครื่องหมาย /
- FILL_BLANK: เติมคำในช่องว่าง มี ___ หรือ ...
- READING: อ่านแล้วตอบ มีย่อหน้าข้อความยาว
- UNKNOWN: ไม่แน่ใจ"""

# Parser routing registry
PARSER_REGISTRY = {
    QuestionType.MULTIPLE_CHOICE: "parser_multiple_choice_v1",
    QuestionType.TRUE_FALSE: "parser_true_false_v1",
    QuestionType.MATCHING: "parser_matching_v1",
    QuestionType.UNSCRAMBLE: "parser_unscramble_v2",
    QuestionType.FILL_BLANK: "parser_fill_blank_v1",
    QuestionType.READING: "parser_reading_v1",
    QuestionType.UNKNOWN: "parser_fallback_v1",
}


class FastRouter:
    """
    Stage 1: Classify cropped exam blocks in parallel batches.
    """
    
    MAX_CONCURRENT = 5  # Rate limit: max parallel API calls
    
    def __init__(self, openai_client: AsyncOpenAI, model: str = "gpt-4o-mini"):
        self.client = openai_client
        self.model = model
        self._semaphore = asyncio.Semaphore(self.MAX_CONCURRENT)
    
    async def route_blocks(
        self,
        cropped_blocks: List[CroppedBlock],
        skip_non_question_blocks: bool = True
    ) -> List[Stage1RouterOutput]:
        """
        Classify all question blocks in parallel (with concurrency limit).
        
        Args:
            cropped_blocks: List of cropped blocks from Stage 0
            skip_non_question_blocks: Skip page_header and instruction blocks
            
        Returns:
            List of routing results
        """
        question_blocks = [
            b for b in cropped_blocks
            if not skip_non_question_blocks or b.block_type == BlockType.QUESTION_BLOCK
        ]
        
        logger.info(f"Stage 1: Routing {len(question_blocks)} question blocks...")
        
        # Classify in parallel with semaphore
        tasks = [self._classify_block(block) for block in question_blocks]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        valid_results = []
        for block, result in zip(question_blocks, results):
            if isinstance(result, Exception):
                logger.error(f"Block {block.block_id} classification failed: {result}")
                # Fallback routing
                valid_results.append(Stage1RouterOutput(
                    block_id=block.block_id,
                    question_type=QuestionType.UNKNOWN,
                    estimated_parser=PARSER_REGISTRY[QuestionType.UNKNOWN],
                    classification_confidence=0.0,
                    tokens_consumed=0
                ))
            else:
                valid_results.append(result)
        
        logger.info(
            f"Stage 1 complete: {len(valid_results)} blocks routed. "
            f"Types: {[r.question_type.value for r in valid_results]}"
        )
        return valid_results
    
    async def _classify_block(self, block: CroppedBlock) -> Stage1RouterOutput:
        """Classify a single block with concurrency control."""
        async with self._semaphore:
            return await self._call_classification_api(block)
    
    async def _call_classification_api(self, block: CroppedBlock) -> Stage1RouterOutput:
        """Call the Vision model to classify a single block."""
        response = await self.client.chat.completions.create(
            model=self.model,
            max_tokens=150,  # Very short response needed
            temperature=0,
            messages=[
                {"role": "system", "content": STAGE1_ROUTER_SYSTEM},
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{block.image_b64}",
                                "detail": "low"  # 'low' = cheaper, sufficient for classification
                            }
                        },
                        {"type": "text", "text": "จำแนกประเภทข้อสอบนี้"}
                    ]
                }
            ],
            response_format={"type": "json_object"}
        )
        
        content = json.loads(response.choices[0].message.content)
        tokens = response.usage.total_tokens
        
        question_type_str = content.get("question_type", "UNKNOWN")
        try:
            question_type = QuestionType(question_type_str)
        except ValueError:
            question_type = QuestionType.UNKNOWN
        
        return Stage1RouterOutput(
            block_id=block.block_id,
            question_no=content.get("question_no"),
            question_type=question_type,
            has_image=content.get("has_image", False),
            has_parent_context=content.get("has_parent_context", False),
            estimated_parser=PARSER_REGISTRY[question_type],
            classification_confidence=content.get("confidence", 0.8),
            tokens_consumed=tokens
        )
```

---

### 3.5 `pipeline_orchestrator.py` — Main FastAPI Entry Point

```python
# backend/app/services/exam_parser/pipeline_orchestrator.py
"""
Pipeline Orchestrator: Ties Stage 0 + Stage 1 together.
Called by FastAPI router endpoint.
"""

import logging
from pathlib import Path
from typing import List
from uuid import UUID, uuid4

from PIL import Image
from openai import AsyncOpenAI

from .stage0_layout_analyzer import LayoutAnalyzer
from .stage1_fast_router import FastRouter
from .schemas import PipelinePageResult, CroppedBlock, BlockType

logger = logging.getLogger(__name__)


class ExamParserPipeline:
    """
    Main orchestrator for the 3-stage exam parsing pipeline.
    Usage: Instantiate once per parsing job, call process_page() per page.
    """
    
    def __init__(self, openai_api_key: str):
        self.client = AsyncOpenAI(api_key=openai_api_key)
        self.layout_analyzer = LayoutAnalyzer(self.client, model="gpt-4o-mini")
        self.fast_router = FastRouter(self.client, model="gpt-4o-mini")
    
    async def process_page(
        self,
        image: Image.Image,
        page_index: int = 0
    ) -> PipelinePageResult:
        """
        Process a single exam page through Stage 0 and Stage 1.
        
        Args:
            image: Full-page exam image (PIL Image)
            page_index: Page number (0-indexed)
        
        Returns:
            PipelinePageResult with layout data and routing tags
        """
        logger.info(f"Pipeline: Processing page {page_index}")
        
        # ── STAGE 0: Layout Analysis + Crop ─────────────────────
        stage0_output, cropped_blocks = await self.layout_analyzer.analyze_page(
            image=image,
            page_index=page_index
        )
        
        # ── STAGE 1: Fast Router Classification ──────────────────
        routed_blocks = await self.fast_router.route_blocks(
            cropped_blocks=cropped_blocks,
            skip_non_question_blocks=True
        )
        
        return PipelinePageResult(
            page_index=page_index,
            stage0=stage0_output,
            routed_blocks=routed_blocks
        )
    
    def estimate_cost(self, result: PipelinePageResult) -> dict:
        """Estimate API cost for a processed page."""
        # GPT-4o-mini pricing (approximate): $0.15/1M input tokens
        stage0_cost = (result.stage0.tokens_consumed / 1_000_000) * 0.15
        stage1_cost = sum(
            (b.tokens_consumed / 1_000_000) * 0.15
            for b in result.routed_blocks
        )
        return {
            "stage0_tokens": result.stage0.tokens_consumed,
            "stage1_tokens": sum(b.tokens_consumed for b in result.routed_blocks),
            "stage0_cost_usd": round(stage0_cost, 6),
            "stage1_cost_usd": round(stage1_cost, 6),
            "total_cost_usd": round(stage0_cost + stage1_cost, 6)
        }
```

---

### 3.6 FastAPI Endpoint (ต่อเข้ากับ `kru/router.py`)

```python
# เพิ่มใน backend/app/api/v1/kru/router.py

from fastapi import APIRouter, UploadFile, File, Depends, BackgroundTasks
from PIL import Image
import io
from app.services.exam_parser.pipeline_orchestrator import ExamParserPipeline
from app.config.settings import get_settings

@router.post("/exam/parse-page", tags=["Exam Parser"])
async def parse_exam_page(
    file: UploadFile = File(..., description="ภาพหน้าข้อสอบ (JPG/PNG)"),
    page_index: int = 0,
    current_user = Depends(get_current_user)
):
    """
    Stage 0 + Stage 1: วิเคราะห์ layout และ classify ประเภทข้อสอบในหน้าเดียว
    """
    settings = get_settings()
    
    # Validate file type
    if file.content_type not in ["image/jpeg", "image/png", "image/webp"]:
        raise HTTPException(status_code=400, detail="Only JPEG/PNG/WebP allowed")
    
    # Load image
    contents = await file.read()
    image = Image.open(io.BytesIO(contents))
    
    # Run pipeline
    pipeline = ExamParserPipeline(openai_api_key=settings.OPENAI_API_KEY)
    result = await pipeline.process_page(image=image, page_index=page_index)
    
    return {
        "page_index": result.page_index,
        "blocks_detected": len(result.stage0.blocks),
        "blocks_routed": len(result.routed_blocks),
        "stage0": result.stage0.model_dump(),
        "routing": [r.model_dump() for r in result.routed_blocks],
        "cost_estimate": pipeline.estimate_cost(result)
    }
```

---

## ⚠️ ส่วนที่ 4: Risk Register (จุดเสี่ยงที่ต้องระวัง)

| # | ความเสี่ยง | ความน่าจะเป็น | ผลกระทบ | มาตรการบรรเทา |
|---|-----------|-------------|---------|--------------|
| R1 | **Vision model miss-detect** ข้อสอบรูปแบบพิเศษ | 🟡 MEDIUM | 🔴 HIGH | สร้าง test set ข้อสอบ 100+ หน้า, วัด accuracy ก่อน prod |
| R2 | **Thai OCR accuracy** ต่ำสำหรับ PDF เก่า | 🟡 MEDIUM | 🔴 HIGH | ใช้ Gemini Flash แทน, ทดสอบ 2 model คู่กัน |
| R3 | **Context Flattening** ผิดพลาดใน multi-page context | 🔴 HIGH | 🔴 HIGH | ต้องสร้าง Page-level state machine + unit test หนัก |
| R4 | **Token cost overrun** ถ้าข้อสอบมีหน้าเยอะ | 🟡 MEDIUM | 🟡 MEDIUM | Stage 0 crop ช่วยได้ 60-90%, monitor cost ทุก batch |
| R5 | **Alembic migration** conflict กับ schema เดิม | 🟡 MEDIUM | 🟡 MEDIUM | Review `plugins/kru/models.py AssessmentItem` ก่อน migrate |
| R6 | **Celery/Redis** ยังไม่ถูกใช้งานจริง | 🔴 HIGH | 🟡 MEDIUM | ต้อง configure Worker + Queue ก่อน ไม่ใช่แค่ install |
| R7 | **Open API Security** exposure ของ assessment data | 🟡 MEDIUM | 🔴 HIGH | API Key system + Rate limiting + IP whitelist |
| R8 | **HITL Bottleneck** ถ้า parse ผิดเยอะ | 🟡 MEDIUM | 🟡 MEDIUM | สร้าง Review Dashboard ตั้งแต่เนิ่น ๆ |
| R9 | **Large file memory** PDF 100+ หน้า | 🟡 MEDIUM | 🟡 MEDIUM | Stream processing รายหน้า ไม่ load ทั้งไฟล์ |
| R10 | **Vendor lock-in** OpenAI API changes pricing | 🟢 LOW | 🔴 HIGH | Abstract LLM calls ผ่าน `services/llm/` layer (มีอยู่แล้ว) |

---

## 💡 ส่วนที่ 5: คำแนะนำเชิงกลยุทธ์

### 5.1 เส้นทางที่แนะนำ (Recommended Roadmap)

```
Phase 1 (Sprint 1-3): POC สำหรับ 2 ประเภทข้อสอบ
  → เน้น MULTIPLE_CHOICE + UNSCRAMBLE ก่อน (คุ้มค่าที่สุด)
  → วัด accuracy ขั้นต่ำ 90% บน test set 200 ข้อ
  → ถ้าไม่ถึง 90% → กลับมา tune prompt ก่อน

Phase 2 (Sprint 4-6): Context Flattening Engine
  → นี่คือส่วนที่ยากที่สุดและสำคัญที่สุด
  → ต้องมี Unit Test ครบทุก edge case
  → พิจารณา: Manual annotation ในช่วงแรก ดีกว่า AI error

Phase 3 (Sprint 7-9): Open API + HITL Workflow
  → เปิด /assessment-items API
  → สร้าง Review Queue UI ใน Next.js
  → Integrate กับ Celery queue

Phase 4 (Sprint 10+): Scale & Optimize
  → Batch processing optimization
  → Model fine-tuning (ถ้า budget อนุญาต)
  → Analytics dashboard สำหรับ accuracy tracking
```

### 5.2 Quick Win ที่ทำได้เลยสัปดาห์นี้
1. **สร้าง Alembic migration** เพิ่ม fields ใหม่ใน `assessment_items`
2. **ทดสอบ GPT-4o-mini** กับตัวอย่างข้อสอบ 5 หน้าแรก วัด Bounding Box accuracy
3. **เปรียบเทียบ** GPT-4o-mini vs Gemini 1.5 Flash สำหรับข้อสอบภาษาไทย

### 5.3 Metric ที่ต้องติดตาม (KPIs)
- **Parse Accuracy Rate**: จำนวนข้อที่ parse ถูกต้อง / จำนวนข้อทั้งหมด (target ≥ 90%)
- **Cost per Page**: USD ต่อหน้าข้อสอบ (target < $0.01)
- **Latency per Page**: วินาทีต่อหน้า Stage 0+1 (target < 15s)
- **HITL Review Rate**: % ข้อที่ต้องผ่าน human review (target < 20%)
- **API Query P95 Latency**: ms สำหรับ Open API query (target < 50ms)

---

> **สรุปสุดท้าย (อัปเดต):** การรวม DocLayout-YOLO เข้ามาเป็น **การตัดสินใจที่ถูกต้อง**  
> Stage 0 กลายเป็น Local YOLO (ฟรี, เร็ว, ไม่ขึ้น API) และ VLM Budget ทั้งหมดถูก redirect ไป Stage 1+2 ที่ต้องการความแม่นยำ  
> ความเสี่ยงหลักที่เหลืออยู่คือ **Thai exam fine-tuning data** และ **Context Flattening logic**

---

## 🔍 ส่วนที่ 6: GitHub Keyword Search Guide

### 6.1 โค้ดที่มีอยู่แล้วบน GitHub — ค้นหาด้วย keyword เหล่านี้

#### 🎯 กลุ่มที่ 1: DocLayout-YOLO Integration
```
Keywords:
  "doclayout_yolo" site:github.com
  "DocLayout-YOLO" fastapi
  "doclayout-yolo" + "pillow" + "crop"
  opendatalab/DocLayout-YOLO example
  "doclayout_yolo_docstructbench" inference
  "hf_hub_download" "DocLayout" exam
```

Repos ที่แนะนำให้ดู:
- **opendatalab/PDF-Extract-Kit** — pipeline ครบวงจร DocLayout-YOLO + OCR
- **opendatalab/MinerU** — PDF → structured JSON/Markdown
- **Armaggheddon/yolo_doc_layout** — YOLO doc layout ที่ integrate ง่าย

---

#### 🎯 กลุ่มที่ 2: Exam Question Extraction Pipeline
```
Keywords:
  "question extraction" PDF bounding box python
  "exam parser" YOLO OCR pipeline
  "question block" detection "ultralytics"
  PDF "question" "choice" crop LLM extraction
  "mcq extraction" PDF image python
  "multiple choice" PDF parser "json" python github
  "exam digitization" pipeline python
  document layout "question" "option" detection crop
```

Repos ที่น่าสนใจ:
- **lucasace/mcq-generator-from-pdf** — MCQ extraction logic
- **py-pdf/pypdf** + layoutparser patterns
- ค้นหา: `topic:document-ai` + `topic:question-answering` บน GitHub

---

#### 🎯 กลุ่มที่ 3: Context Flattening & Atomic Record Design
```
Keywords:
  "context flattening" exam question database
  "self-contained" question record json schema
  "parent context" embedded question atomic
  "shared context" question item extraction
  "question bank" API decoupled schema postgresql
  assessment item "atomic" json schema EdTech
```

---

#### 🎯 กลุ่มที่ 4: FastAPI + YOLO + Vision LLM Integration
```
Keywords:
  fastapi YOLO "gpt-4o" "crop" pipeline
  fastapi "ultralytics" "openai" document pipeline
  "layout detection" fastapi async pipeline
  "bounding box" crop "gpt-4o-mini" extraction
  fastapi celery YOLO document processing queue
  "document pipeline" fastapi redis celery background
```

---

#### 🎯 กลุ่มที่ 5: Thai OCR / Thai Document Processing
```
Keywords:
  thai OCR paddleocr tesseract python
  thai document OCR "bounding box" python
  ภาษาไทย OCR python "PIL" OR "pillow"
  thai exam digitization python
  paddleocr thai language support
  "thai" + "ocr" + "pdf" + "fastapi" github
```

Repos ที่น่าสนใจ:
- **PaddlePaddle/PaddleOCR** — OCR ที่รองรับภาษาไทยดีที่สุด
- **JaidedAI/EasyOCR** — Thai language support built-in
- **tesseract-ocr/tesseract** + `tha` language pack

---

#### 🎯 กลุ่มที่ 6: Fine-tuning YOLO for Exam Documents
```
Keywords:
  fine-tune YOLO "document" "custom dataset" "question"
  ultralytics train custom "document layout"
  YOLO annotation "question block" "exam"
  roboflow "document layout" "exam" annotation
  CVAT annotation document question block
  "YOLOv10" "document" fine-tune custom class
```

เครื่องมือ Annotation ที่แนะนำ:
- **Roboflow** — https://roboflow.com (มี free tier สำหรับ annotation)
- **CVAT** — https://github.com/cvat-ai/cvat (self-hosted, open source)
- **LabelImg** — https://github.com/HumanSignal/labelImg (ง่ายที่สุด)

---

### 6.2 Ecosystem Repos ที่ควรศึกษาก่อนเริ่มสร้าง

| Repo | สิ่งที่เอามาใช้ได้ | Link |
|------|-------------------|------|
| opendatalab/PDF-Extract-Kit | Pipeline pattern, DocLayout-YOLO + OCR integration | github.com/opendatalab/PDF-Extract-Kit |
| opendatalab/MinerU | PDF → structured output pipeline | github.com/opendatalab/MinerU |
| opendatalab/DocLayout-YOLO | Core YOLO model weights + inference code | github.com/opendatalab/DocLayout-YOLO |
| PaddlePaddle/PaddleOCR | Thai OCR engine | github.com/PaddlePaddle/PaddleOCR |
| Armaggheddon/yolo_doc_layout | Simpler YOLO doc layout wrapper | github.com/Armaggheddon/yolo_doc_layout |
| ultralytics/ultralytics | YOLO base framework (fine-tuning) | github.com/ultralytics/ultralytics |

---

### 6.3 โค้ดที่ควร Reuse จาก Ecosystem (ไม่ต้องเขียนใหม่)

```python
# สิ่งที่ ไม่ต้องเขียนใหม่ — มีอยู่ใน ecosystem แล้ว:

# 1. DocLayout-YOLO inference wrapper → ดูใน PDF-Extract-Kit
#    ไฟล์: modules/layoutlmv3/model_init.py หรือ doclayout_yolo module

# 2. PDF → Image conversion ที่ optimize แล้ว → MinerU มี
#    ใช้: pymupdf (fitz) ที่ project นี้มีอยู่แล้วใน requirements.txt!

# 3. PaddleOCR integration → ดูใน PDF-Extract-Kit
#    เอา Thai language config มาปรับ

# 4. YOLO bbox → Pillow crop → ดูใน yolo_doc_layout repo
#    pattern เดียวกันกับที่ออกแบบไว้

# สิ่งที่ต้องสร้างเอง (ไม่มีใน ecosystem):
# ❌ Context Flattening Engine สำหรับข้อสอบไทย
# ❌ Stage 1 Router prompt สำหรับ question type classification ภาษาไทย  
# ❌ Stage 2 Specialized Parsers (unscramble, matching แบบไทย)
# ❌ OBEC indicator mapping logic
# ❌ Atomic DB schema + Open API layer
```

---

### 6.4 แผนการใช้ DocLayout-YOLO ใน POC (สัปดาห์ที่ 1)

```bash
# Step 1: ติดตั้ง
pip install doclayout-yolo ultralytics huggingface_hub

# Step 2: download weights
python -c "
from huggingface_hub import hf_hub_download
path = hf_hub_download(
    repo_id='juliozhao/DocLayout-YOLO-DocStructBench',
    filename='doclayout_yolo_docstructbench_imgsz1024.pt'
)
print('Downloaded to:', path)
"

# Step 3: ทดสอบกับข้อสอบตัวอย่าง (เปลี่ยน path ให้ตรง)
python -c "
from doclayout_yolo import YOLOv10
model = YOLOv10('path/to/weights.pt')
results = model.predict('exam_page.jpg', imgsz=1024, conf=0.2)
for r in results:
    for box, cls, conf in zip(r.boxes.xyxy, r.boxes.cls, r.boxes.conf):
        print(f'Class: {r.names[int(cls)]}, Conf: {conf:.2f}, BBox: {box.tolist()}')
"
```

```python
# stage0_doclayout.py — Replacement ของ stage0_layout_analyzer.py
# ใช้ DocLayout-YOLO แทน Vision API ใน Stage 0

from doclayout_yolo import YOLOv10
from PIL import Image
from pathlib import Path
import torch

# Class mapping จาก DocLayout-YOLO → Pipeline BlockType
CLASS_MAP = {
    "title":           "page_header",
    "text":            "question_block",      # ← ใช้ text เป็น question_block ก่อน fine-tune
    "section_header":  "instruction_block",
    "table":           "shared_context_block",
    "table_caption":   "instruction_block",
    "figure":          "shared_image_block",
    "figure_caption":  "instruction_block",
    "formula":         "question_block",      # สำหรับข้อสอบคณิต
    "footnote":        "instruction_block",
    "page_header":     "page_header",
    "page_footer":     "page_header",
}

class YOLOLayoutAnalyzer:
    """
    Stage 0 Replacement: ใช้ DocLayout-YOLO แทน Vision API
    ข้อดี: ฟรี, เร็ว, ทำงาน offline, ไม่เสีย token
    """
    
    PADDING_PX = 8
    
    def __init__(self, model_path: str, device: str = "cpu"):
        self.model = YOLOv10(model_path)
        self.device = device
    
    def analyze_page(self, image: Image.Image, page_index: int = 0):
        """Detect layout blocks using YOLO (local, no API call)."""
        # Resize to 1024 for optimal YOLO performance
        orig_w, orig_h = image.size
        img_resized = image.resize((1024, 1024))
        
        results = self.model.predict(
            source=img_resized,
            imgsz=1024,
            conf=0.2,
            device=self.device,
            verbose=False
        )
        
        blocks = []
        for det in results[0].boxes:
            cls_name = results[0].names[int(det.cls)]
            block_type = CLASS_MAP.get(cls_name, "instruction_block")
            x1, y1, x2, y2 = det.xyxy[0].tolist()
            
            # Normalize to [0-1000] relative to ORIGINAL image size
            # (YOLO coords are in 1024x1024 space → scale back)
            blocks.append({
                "id": len(blocks) + 1,
                "type": block_type,
                "yolo_class": cls_name,
                "confidence": float(det.conf),
                # Convert from 1024x1024 space to original image pixel space
                "bbox_px": [
                    int(y1 * orig_h / 1024), int(x1 * orig_w / 1024),  # ymin, xmin
                    int(y2 * orig_h / 1024), int(x2 * orig_w / 1024),  # ymax, xmax
                ]
            })
        
        return blocks
    
    def crop_blocks(self, image: Image.Image, blocks: list) -> list:
        """Crop image regions using YOLO-detected bboxes."""
        import base64, io
        cropped = []
        pad = self.PADDING_PX
        w, h = image.size
        
        for block in blocks:
            ymin, xmin, ymax, xmax = block["bbox_px"]
            x1 = max(0, xmin - pad)
            y1 = max(0, ymin - pad)
            x2 = min(w, xmax + pad)
            y2 = min(h, ymax + pad)
            
            crop = image.crop((x1, y1, x2, y2))
            buf = io.BytesIO()
            crop.save(buf, format="JPEG", quality=88)
            b64 = base64.b64encode(buf.getvalue()).decode()
            
            cropped.append({
                **block,
                "image_b64": b64,
                "crop_coords": (x1, y1, x2, y2)
            })
        
        return cropped
```

> **สรุปสุดท้าย (อัปเดต):** การรวม DocLayout-YOLO เข้ามาเป็น **การตัดสินใจที่ถูกต้องและประหยัดต้นทุนอย่างมาก**  
> Stage 0 กลายเป็น Local YOLO (ฟรี, ~50-200ms/หน้า, offline) และ VLM Budget ทั้งหมดถูก redirect ไป Stage 1+2  
> ความเสี่ยงหลักที่เหลืออยู่คือ **Thai exam fine-tuning data** (annotation) และ **Context Flattening logic** (cross-page state machine)
