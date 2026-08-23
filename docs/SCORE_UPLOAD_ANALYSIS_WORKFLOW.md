# ขั้นตอนการอัปโหลดและวิเคราะห์คะแนนสอบ (Score Upload & Analysis Workflow)

เอกสารนี้อธิบายขั้นตอนการทำงานของระบบอัปโหลดและวิเคราะห์คะแนนสอบ ทั้งในส่วน Frontend และ Backend

---

## ภาพรวมระบบ

ระบบประกอบด้วย 3 ส่วนหลัก:
1. **Backend API** — FastAPI endpoints สำหรับ preview, upload, และ report cards
2. **Frontend UI** — React components สำหรับ workspace และ analytics tab
3. **Database** — PostgreSQL พร้อมตาราง `score_analysis_reports` สำหรับเก็บรายงานถาวร

---

## ขั้นตอนการทำงาน (Workflow)

### 1. เตรียมข้อมูลเบื้องต้น

#### Backend
- ตาราง `exam_batches` ต้องมีข้อมูลชุดข้อสอบที่ extract แล้ว (มี `assessment_items` สัมพันธ์)
- ตาราง `classrooms` ต้องมีข้อมูลห้องเรียน
- ตาราง `teachers` ต้องมีข้อมูลครูผู้สอน

#### Frontend
- User ต้อง login และมี encryption key สำหรับ PDPA
- เลือกวิชา (course) และห้องเรียนก่อน

---

### 2. เลือกชุดข้อสอบ (Exam Batch Selection)

**Frontend: `workspace/page.tsx`**
```
┌─────────────────────────────────────┐
│  เลือกชุดข้อสอบ (ตัวชี้วัด/Bloom)  │
│  ┌───────────────────────────────┐ │
│  │ -- ไม่เลือก (ไม่วิเคราะห์รายข้อ) -- │ │
│  │ คะแนนสอบกลางภาค.xlsx (20 ข้อ)    │ │
│  │ คะแนนสอบปลายภาค.xlsx (30 ข้อ)    │ │
│  └───────────────────────────────┘ │
└─────────────────────────────────────┘
```

**API Call:**
```typescript
// เมื่อ course เปลี่ยน
const bRes = await kruApi.getExamBatches(courseId);
setExamBatchList(bRes.data.items);
```

**Backend: `GET /kru/scores/exam-batches`**
```python
# คืน ExamBatch พร้อม AssessmentItems ทั้งหมด
async def get_exam_batches(course_id: UUID = None):
    query = select(ExamBatch).options(selectinload(ExamBatch.items))
    if course_id:
        query = query.where(ExamBatch.lesson_plan_id == course_id)
    return {"items": [batch.to_dict() for batch in result]}
```

---

### 3. อัปโหลดไฟล์คะแนน (Score File Upload)

**Frontend: `workspace/page.tsx`**
```
┌─────────────────────────────────────┐
│  ชื่อชุดคะแนน                     │
│  ┌───────────────────────────────┐ │
│  │ คะแนนสอบกลางภาค ม.1/1        │ │
│  └───────────────────────────────┘ │
│                                     │
│  เลือกห้องเรียน                  │
│  ┌───────────────────────────────┐ │
│  │ ม.1/1 (35 คน)                  │ │
│  └───────────────────────────────┘ │
│                                     │
│  [📤 อัพโหลดและตรวจสอบ]          │
└─────────────────────────────────────┘
```

**API Call:**
```typescript
const res = await kruApi.previewScores(
  file,
  selectedClassroomId,
  encryptionKey,
  undefined,  // academicYear
  selectedExamBatchId  // examBatchId (ใหม่)
);
```

**Backend: `POST /kru/scores/preview`**
```python
async def preview_scores(
  file: UploadFile,
  classroom_id: UUID,
  exam_batch_id: UUID = None  # ใหม่
):
  # 1. อ่าน Excel/CSV ด้วย Pandas
  df = parse_score_file(file.file)
  
  # 2. หาคอลัมน์ที่น่าจะเป็นชื่อ/คะแนน
  detected = detect_columns(df)
  
  # 3. ถ้ามี exam_batch_id → ดึง assessment_items
  assessment_items = []
  suggested_mappings = {}
  if exam_batch_id:
    items = await _get_exam_batch_items(exam_batch_id)
    assessment_items = items
    # Suggest mappings โดย fuzzy match ชื่อคอลัมน์ ↔ item.question_text
    suggested_mappings = _suggest_item_mappings(df.columns, items)
  
  # 4. Preview จับคู่นักเรียน (mock)
  preview = extract_scores_with_overrides(df, detected.student_col, detected.score_cols, {})
  
  return {
    "preview": preview,
    "detected_columns": detected,
    "assessment_items": assessment_items,  # ใหม่
    "suggested_mappings": suggested_mappings,  # ใหม่
    "all_score_columns": list(df.columns)  # ใหม่
  }
```

> **API Contract (Standardized):**
> ทั้ง `POST /kru/scores/preview` และ `POST /kru/scores/upload` return data ตรงๆ (ไม่ wrapped ใน `{data: ...}`)
> Frontend อ่านค่าผ่าน `res.data` (axios wrapper แค่ครั้งเดียว) — ไม่ใช่ `res.data.data`
> Example: `const stats = res.data.statistics` (ไม่ใช่ `res.data.data.statistics`)

---

### 4. จับคู่ข้อมูล (Mapping Confirmation)

**Frontend: `ScoreMappingModal.tsx`**
```
┌─────────────────────────────────────────────────┐
│  ตรวจสอบและจับคู่ข้อมูลคะแนน                 │
├─────────────────────────────────────────────────┤
│  จับคู่ชื่อนักเรียน                           │
│  ┌───────────────────────────────────────────┐ │
│  │ คอลัมน์ชื่อนักเรียน: [ชื่อ-นามสกุล ▼]    │ │
│  └───────────────────────────────────────────┘ │
│                                                 │
│  จับคู่คอลัมน์คะแนน                           │
│  ┌───────────────────────────────────────────┐ │
│  │ ข้อ 1: คำนวณจำนวนเต็ม → [คะแนนข้อ1 ▼]     │ │
│  │ ข้อ 2: บวกเลขจำนวนเต็ม → [คะแนนข้อ2 ▼]     │ │
│  │ ข้อ 3: ลบเลขจำนวนเต็ม → [คะแนนข้อ3 ▼]     │ │
│  └───────────────────────────────────────────┘ │
│                                                 │
│  [ยกเลิก]  [✅ ยืนยันและบันทึก]                │
└─────────────────────────────────────────────────┘
```

**API Call:**
```typescript
const res = await kruApi.uploadScores(
  file,
  selectedClassroomId,
  encryptionKey,
  overrides,  // { student_col: "ชื่อ-นามสกุล", ... }
  undefined,  // academicYear
  selectedExamBatchId,  // ใหม่
  itemColumnMappings,  // ใหม่: { "item_id": "column_name", ... }
  scoreTitle  // ใหม่: "คะแนนสอบกลางภาค ม.1/1"
);
```

**Backend: `POST /kru/scores/upload`**
```python
async def upload_scores(
  file: UploadFile,
  classroom_id: UUID,
  exam_batch_id: UUID = None,  # ใหม่
  item_column_mappings: dict = None,  # ใหม่
  title: str = None  # ใหม่
):
  # 1. อ่าน Excel
  df = parse_score_file(file.file)
  
  # 2. ดึง assessment_items ถ้ามี exam_batch_id
  assessment_items = []
  if exam_batch_id:
    assessment_items = await _get_exam_batch_items(exam_batch_id)
  
  # 3. Extract scores พร้อม item-level mapping
  result = extract_scores_with_overrides(
    df,
    student_col=overrides["student_col"],
    score_columns=detected.score_cols,
    overrides=overrides,
    item_column_mappings=item_column_mappings,  # ใหม่
    assessment_items=assessment_items  # ใหม่
  )
  
  # 4. บันทึก StudentPerformance
  for row in result.rows:
    await create_student_performance(
      student_id=row.student_id,
      total_score=row.total,
      max_score=row.max,
      per_item_scores=row.item_scores  # ใหม่
    )
  
  # 5. สร้าง ScoreAnalysisReport
  report = ScoreAnalysisReport(
    teacher_id=teacher_id,
    exam_batch_id=exam_batch_id,
    classroom_id=classroom_id,
    title=title or "รายงานคะแนน",
    source_filename=file.filename,
    saved_count=len(result.rows),
    statistics_json=calculate_statistics(result.rows),
    grouping_json=calculate_grouping(result.rows),
    item_analysis_json=calculate_item_analysis(result.rows, assessment_items),
    records_json=[r.to_dict() for r in result.rows]
  )
  await db.add(report)
  await db.commit()
  
  return {
    "saved_count": len(result.rows),
    "report_card_id": report.id,
    "statistics": report.statistics_json,
    "grouping": report.grouping_json,
    "item_analysis": report.item_analysis_json
  }
```

---

### 5. แสดงผลลัพธ์ (Result Display)

**Frontend: `workspace/page.tsx` — Right Panel**
```
┌─────────────────────────────────────┐
│  ประวัติการวิเคราะห์คะแนน           │
│  [📊 Excel] [📄 PDF]                 │
├─────────────────────────────────────┤
│  ┌───────────────────────────────┐ │
│  │ 📄 คะแนนสอบกลางภาค ม.1/1     │ │
│  │ 🏫 ม.1/1  📅 2567  👥 35 คน     │ │
│  │ ┌─────┬─────┬─────┐            │ │
│  │ │เฉลี่ย│ผ่าน │จำนวน│            │ │
│  │ │ 75.2│ 85% │ 35  │            │ │
│  │ └─────┴─────┴─────┘            │ │
│  │ [Excel] [PDF]                  │ │
│  │ 16 ก.ค. 2567 10:30              │ │
│  └───────────────────────────────┘ │
│  ┌───────────────────────────────┐ │
│  │ 📄 คะแนนสอบปลายภาค ม.1/1     │ │
│  │ ...                           │ │
│  └───────────────────────────────┘ │
└─────────────────────────────────────┘
```

**API Call:**
```typescript
// เมื่อ course เปลี่ยน หรือหลัง upload
const rRes = await kruApi.getReportCards();
setReportCardList(rRes.data.items);
```

**Backend: `GET /kru/scores/report-cards`**
```python
async def get_report_cards():
  query = select(ScoreAnalysisReport).order_by(ScoreAnalysisReport.created_at.desc())
  return {"items": [r.to_summary() for r in result]}
```

---

### 6. ดูรายละเอียดรายงาน (Report Detail)

**Frontend: Modal**
```
┌─────────────────────────────────────────────────┐
│  รายละเอียดรายงานการวิเคราะห์คะแนน  [✕]    │
├─────────────────────────────────────────────────┤
│  คะแนนสอบกลางภาค ม.1/1                        │
│  🏫 ม.1/1  📅 ปีการศึกษา 2567  👥 35 คน      │
│  📎 score_midterm_m1_1.xlsx                     │
│                                                 │
│  ┌─────────┬─────────┬─────────┐                │
│  │ค่าเฉลี่ย│ส่วนเบี่ยง│อัตราผ่าน│                │
│  │  75.2   │  12.3   │  85%    │                │
│  └─────────┴─────────┴─────────┘                │
│                                                 │
│  การกระจายคะแนน                               │
│  เก่ง (80%+)      ████████░░░░░░░░  15 คน (43%)  │
│  ปานกลาง (60-79%) ████░░░░░░░░░░░░  15 คน (43%)  │
│  ต้องปรับปรุง (<60%) ██░░░░░░░░░░░░░   5 คน (14%)  │
│                                                 │
│  วิเคราะห์รายข้อ                                   │
│  ┌────┬────────┬──────┬────────┐               │
│  │ข้อ │คะแนนเฉลี่ย│ร้อยละ│ตอบถูก │               │
│  ├────┼────────┼──────┼────────┤               │
│  │ 1  │  4.8   │ 96%  │  95%   │               │
│  │ 2  │  3.2   │ 64%  │  60%   │               │
│  │ ...│  ...   │ ...  │  ...   │               │
│  └────┴────────┴──────┴────────┘               │
│                                                 │
│  คะแนนรายคน (scrollable)                        │
│  ┌──────────┬──────────┬──────┬──────┬──────┐  │
│  │รหัส     │ชื่อ      │คะแนน│เต็ม  │ร้อยละ│  │
│  ├──────────┼──────────┼──────┼──────┼──────┤  │
│  │S001***   │นายก.    │ 85   │ 100  │ 85%  │  │
│  │S002***   │นางข.    │ 78   │ 100  │ 78%  │  │
│  │ ...      │ ...      │ ...  │ ...  │ ...  │  │
│  └──────────┴──────────┴──────┴──────┴──────┘  │
│                                                 │
│                 [📊 Excel] [📄 PDF]              │
└─────────────────────────────────────────────────┘
```

**API Call:**
```typescript
const res = await kruApi.getReportCard(reportId);
setReportCardDetail(res.data);
```

**Backend: `GET /kru/scores/report-cards/{id}`**
```python
async def get_report_card(report_id: UUID):
  report = await get(ScoreAnalysisReport, report_id)
  return {
    "id": report.id,
    "title": report.title,
    "classroom_name": report.classroom_name,
    "academic_year": report.academic_year,
    "saved_count": report.saved_count,
    "source_filename": report.source_filename,
    "statistics": report.statistics_json,
    "grouping": report.grouping_json,
    "item_analysis": report.item_analysis_json,
    "records": report.records_json
  }
```

---

### 7. ดาวน์โหลดรายงาน (Download Report)

**Frontend:**
```typescript
const res = await kruApi.downloadReportCard(reportId, "excel");
const blob = new Blob([res.data], { type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" });
const url = URL.createObjectURL(blob);
const a = document.createElement("a");
a.href = url;
a.download = `score_report_${reportId.slice(0, 8)}.xlsx`;
a.click();
```

**Backend: `GET /kru/scores/report-cards/{id}/download`**
```python
async def download_report_card(report_id: UUID, format: str = "excel"):
  report = await get(ScoreAnalysisReport, report_id)
  
  if format == "excel":
    wb = generate_excel_report(report)
    output = io.BytesIO()
    wb.save(output)
    return Response(content=output.getvalue(), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
  else:
    pdf = generate_pdf_report(report)
    return Response(content=pdf, media_type="application/pdf")
```

---

## ตารางฐานข้อมูลที่เกี่ยวข้อง

### `score_analysis_reports` (ใหม่)
```sql
CREATE TABLE score_analysis_reports (
  id UUID PRIMARY KEY,
  teacher_id UUID REFERENCES teachers(id),
  exam_batch_id UUID REFERENCES exam_batches(id),
  classroom_id UUID,
  classroom_name VARCHAR(50),
  academic_year VARCHAR(10),
  title VARCHAR(300) NOT NULL,
  source_filename VARCHAR(500),
  saved_count INTEGER DEFAULT 0,
  statistics_json JSONB,
  grouping_json JSONB,
  item_analysis_json JSONB,
  records_json JSONB,
  is_active BOOLEAN DEFAULT TRUE,
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW()
);
```

### `exam_batches` (มีอยู่แล้ว)
- เก็บข้อมูลชุดข้อสอบที่ extract มาจาก PDF/Word
- สัมพันธ์กับ `assessment_items` (one-to-many)

### `assessment_items` (มีอยู่แล้ว)
- เก็บข้อมูลข้อสอบแต่ละข้อ (question_text, bloom_level, max_points, etc.)

### `student_performance` (มีอยู่แล้ว)
- เก็บคะแนนรายนักเรียน
- อาจเพิ่ม `assessment_item_id` และ `item_score` สำหรับ per-item scores

---

## API Endpoints สรุป

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/kru/scores/exam-batches` | List exam batches with assessment items |
| POST | `/kru/scores/preview` | Preview score file with exam batch context |
| POST | `/kru/scores/upload` | Upload scores with item mappings, create report |
| GET | `/kru/scores/report-cards` | List all score analysis reports |
| GET | `/kru/scores/report-cards/{id}` | Get report detail |
| GET | `/kru/scores/report-cards/{id}/download` | Download report (Excel/PDF) |

---

## Frontend Components สรุป

| Component | File | Description |
|-----------|------|-------------|
| Workspace Page | `app/plugins/kru/workspace/page.tsx` | Main score upload UI with exam batch selector |
| Score Mapping Modal | `components/kru/upload/ScoreMappingModal.tsx` | Modal for confirming student/item mappings |
| Analytics Tab | `components/kru/tabs/tab-score-analytics.tsx` | Report cards list and detail view |
| API Client | `lib/kru-api.ts` | API methods for all score operations |

---

## ขั้นตอน Migration

```bash
cd backend
python -m alembic upgrade head
```

Migration ใหม่: `add_score_analysis_reports.py`
- สร้างตาราง `score_analysis_reports`
- เพิ่ม indexes สำหรับ teacher_id, exam_batch_id, classroom_id

---

## ข้อควรระวัง

1. **Encryption Key** — ต้องมี key สำหรับ decrypt ข้อมูลนักเรียน (PDPA)
2. **Exam Batch** — ถ้าไม่เลือก exam_batch จะไม่มี item-level analysis
3. **Item Mapping** — ต้องจับคู่คอลัมน์ Excel ↔ assessment items ให้ถูกต้อง
4. **Database** — ต้องรัน migration ก่อนใช้งาน
5. **File Format** — รองรับเฉพาะ Excel (.xlsx) และ CSV

---

## การ Debug

### Backend Logs
```bash
# ดู logs ขณะ upload
tail -f backend/logs/app.log
```

### Frontend Console
```javascript
// ดู API response
console.log('Preview data:', previewData);
console.log('Upload result:', uploadResult);
```

### Database Query
```sql
-- ดู report cards ล่าสุด
SELECT * FROM score_analysis_reports ORDER BY created_at DESC LIMIT 10;

-- ดู item analysis
SELECT id, title, item_analysis_json FROM score_analysis_reports WHERE id = '...';
```

---

## อ้างอิงไฟล์

### Backend
- `backend/app/api/v1/kru/scores.py` — API endpoints
- `backend/app/services/score_extractor.py` — Excel parsing & score extraction
- `backend/plugins/kru/models.py` — Database models (ScoreAnalysisReport)
- `backend/alembic/versions/add_score_analysis_reports.py` — Migration

### Frontend
- `frontend/app/plugins/kru/workspace/page.tsx` — Workspace UI
- `frontend/components/kru/upload/ScoreMappingModal.tsx` — Mapping modal
- `frontend/components/kru/tabs/tab-score-analytics.tsx` — Analytics tab
- `frontend/lib/kru-api.ts` — API client methods
