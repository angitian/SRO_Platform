# KRU Plugin – Backend API & Frontend UI Implementation Plan

## Overview

This document describes the complete implementation of the KRU plugin's dedicated API layer and its corresponding frontend workspace UI.

---

## 1. Backend Changes

### 1.1 New File: `backend/app/database/base.py`
Re-exports `Base` from `app.config.database` so the KRU plugin models (`backend/plugins/kru/models.py`) can import it via `from app.database.base import Base` without errors.

### 1.2 New Router: `backend/app/api/v1/kru/router.py`

**Prefix:** `/api/v1/kru`  **Tag:** `kru`

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/extract` | Trigger KRU extraction pipeline on an uploaded document |
| `POST` | `/academic-contexts` | Create a new academic context (class/course) |
| `GET`  | `/academic-contexts` | List contexts with cascading dropdown options |
| `GET`  | `/lesson-plans` | Paginated lesson plans, filterable by context & status |
| `GET`  | `/learning-objectives` | Objectives with Bloom's level, filterable by lesson plan |
| `GET`  | `/assessment-items` | Assessment items with rubric & answer key |
| `GET`  | `/student-performances` | Performance records (anonymized by default) |
| `GET`  | `/sro-relationships` | KRU SRO knowledge graph, includes alignment scores |
| `PUT`  | `/lesson-plans/{id}/verify` | Human-in-the-loop: teacher patches & verifies plan |

#### POST /extract – Extraction Pipeline
1. Resolves `document_id` → `Document` and `academic_context_id` → `AcademicContext`.
2. Auto-creates a `School` + `Teacher` record for the current user if none exist.
3. Creates a `LessonPlan` stub with `processing_status = "pending"`.
4. Creates an `ExtractionRun` (plugin_type=KRU).
5. Queues `_run_kru_background` as a FastAPI `BackgroundTask`.

**Background Task (`_run_kru_background`):**
1. LLM prompt → extract `LearningObjective` list (Bloom level, cognitive domain, etc.)
2. LLM prompt → extract `AssessmentItem` list (type, question, rubric, max_points)
3. LLM prompt → extract `KRUSRORelationship` list (teaches, assesses, requires, builds_on, supports)
4. Persists all records to their respective tables.
5. Sets `LessonPlan.processing_status = "completed"`.
6. Marks `ExtractionRun.status = COMPLETED`.

#### PUT /lesson-plans/{id}/verify – Human-in-the-Loop
- Accepts partial updates to `title`, `description`, `learning_objectives_text`, `teaching_methods`, `curriculum_standards`, etc.
- Sets `processing_status = "verified"`.

### 1.3 Modified: `backend/app/api/router.py`
Registers the new KRU router inside `v1_router`:
```python
from app.api.v1.kru import router as kru_router
v1_router.include_router(kru_router.router)
```

### 1.4 Modified: `backend/app/main.py`
Imports all KRU plugin models on startup so `Base.metadata.create_all` creates the KRU tables:
```python
from plugins.kru.models import (
    School, Teacher, AcademicContext, LessonPlan, LearningObjective,
    AssessmentItem, Student, StudentPerformance, KRUSRORelationship,
    CurriculumStandard, KRUMetadata,
)
```

### 1.5 Modified: `backend/app/api/v1/sro.py`
Removed the placeholder `POST /api/v1/sro/extract` endpoint and its `SROExtractRequest` model — superseded by `/api/v1/kru/extract`.

---

## 2. Frontend Changes

### 2.1 Rewritten: `frontend/app/plugins/kru/page.tsx`

The page is reorganised into **4 tabs**:

#### Tab 1 – เปิดวิชาเรียน (Academic Context Setup)
- **Cascading dropdowns**: ปีการศึกษา → ภาคเรียน → ชั้น → กลุ่มสาระ
- **Context cards**: click to select and auto-navigate to Tab 2
- **Create new context form** at the bottom (inline, no modal)
- **API**: `GET /kru/academic-contexts`, `POST /kru/academic-contexts`

#### Tab 2 – จัดการและสกัด (Data Management)
- **3 drag-and-drop upload zones**: แผนการสอน (.pdf), ข้อสอบ (.pdf), คะแนนสอบ (.xlsx)
- Upload triggers `POST /documents/upload` then `POST /kru/extract`
- **Polling**: every 3 seconds until `processing_status ∈ {completed, failed, verified}`
- **Lesson plan list**: click to load extracted data
- **Human-in-the-Loop split view** (when status = completed or verified):
  - **Left panel**: AI-extracted learning objectives + assessment items (read-only)
  - **Right panel**: editable form for teacher corrections
  - **"ยืนยัน" button** → `PUT /kru/lesson-plans/{id}/verify`
- **APIs**: `GET /kru/lesson-plans`, `GET /kru/learning-objectives`, `GET /kru/assessment-items`, `PUT /kru/lesson-plans/{id}/verify`

#### Tab 3 – วิเคราะห์ไขว้ระบบ (Cross-System Analysis)
- **Alignment Score horizontal BarChart** per relationship type (teaches, assesses, requires, builds_on, supports)
- **Relationship detail table** (type / source / target / confidence)
- Computed `alignment_scores` returned directly by the API
- **API**: `GET /kru/sro-relationships?academic_context_id=...`

#### Tab 4 – รายงานแดชบอร์ด (Dashboard)
- **View toggle**: ภาพรวมครั้งเดียว (single-shot) / แนวโน้มข้ามเทอม (trend)
- **Single-shot view**:
  - Bloom's Taxonomy **RadarChart** (6 axes: จำ, เข้าใจ, ประยุกต์, วิเคราะห์, ประเมิน, สร้างสรรค์)
  - Bloom's distribution **Doughnut** (percentage per level)
- **Trend view**:
  - Lesson plan status **BarChart** (pending / processing / completed / verified)
  - Student score **distribution mini-bar** (colour coded: green ≥80%, blue ≥60%, amber ≥40%, red <40%)
- **APIs**: `GET /kru/learning-objectives`, `GET /kru/student-performances`, `GET /kru/lesson-plans`

---

## 3. Database Tables Created (via KRU Models)

| Table | Description |
|-------|-------------|
| `schools` | School registry |
| `teachers` | Teacher profiles (auto-created per user) |
| `academic_contexts` | Class/course bounding context |
| `lesson_plans` | Extracted lesson plan entities |
| `learning_objectives` | Objectives with Bloom's taxonomy level |
| `assessment_items` | Questions + rubric + correct answer |
| `students` | Student profiles |
| `student_performances` | Scores + strengths/weaknesses |
| `kru_sro_relationships` | Knowledge graph edges with confidence |
| `curriculum_standards` | Curriculum standard registry |
| `kru_metadata` | Plugin config metadata |

---

## 4. LLM Extraction Prompts (Background Task)

All prompts are sent to the configured LLM (default: Ollama `llama3.2:3b`) and expect valid JSON array responses:

1. **Learning Objectives Prompt** – extracts title, description, bloom_level, cognitive_domain, difficulty_level, confidence.
2. **Assessment Items Prompt** – extracts title, question_text, assessment_type, question_type, max_points, difficulty_level, confidence.
3. **SRO Relationships Prompt** – extracts source_type, target_type, relationship_type, evidence, confidence.

---

## 5. Human-in-the-Loop Workflow

```
Upload PDF → POST /documents/upload
         ↓
POST /kru/extract (creates LessonPlan stub + ExtractionRun)
         ↓
Background: LLM extracts objectives + assessments + SROs
         ↓
LessonPlan.processing_status = "completed"
         ↓
Teacher reviews split-view UI
         ↓
PUT /kru/lesson-plans/{id}/verify (patches fields, status → "verified")
```

---

## 6. Alignment Score Formula

For each `relationship_type` in `kru_sro_relationships`:

```
alignment_score[type] = mean(confidence_score) for all rows of that type
```

Returned as `alignment_scores: { "teaches": 0.82, "assesses": 0.75, ... }` alongside each GET response from `/sro-relationships`.
