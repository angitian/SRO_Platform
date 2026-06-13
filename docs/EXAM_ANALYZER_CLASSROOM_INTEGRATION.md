# ข้อเสนอการเชื่อมต่อ Exam Analyzer กับ Classroom Management

## ภาพรวม

เอกสารนี้อธิบายวิธีการเชื่อมต่อระหว่าง **Exam Analyzer (วิเคราะห์ข้อสอบ OBEC)** กับ **Classroom Management (การจัดการวิชา/ห้องเรียน)** ทั้งในส่วน Frontend และ Backend เพื่อให้ข้อมูลข้อสอบและผลการวิเคราะห์สามารถถูกนำไปใช้ในการจัดการการเรียนการสอนได้อย่างมีประสิทธิภาพ

---

## สถาปัตยกรรมปัจจุบัน

### Frontend Components

#### 1. Exam Analyzer (`/plugins/kru/exam-analyzer`)
- **ไฟล์:** `frontend/app/plugins/kru/exam-analyzer/page.tsx`
- **ฟังก์ชันหลัก:**
  - อัปโหลดไฟล์ข้อสอบ (PDF, DOCX, TXT)
  - เลือกกลุ่มสาระ, ชั้นปี, ปีหลักสูตร
  - เรียก API `/api/v1/kru/exam-analyze` เพื่อวิเคราะห์ความครอบคลุมตัวชี้วัด OBEC
  - แสดงผลลัพธ์: ตัวชี้วัดที่ครอบคลุม/บางส่วน/ไม่พบ, คำแนะนำจาก AI

#### 2. Classroom Report (`/plugins/kru/classroom-report`)
- **ไฟล์:** `frontend/app/plugins/kru/classroom-report/page.tsx`
- **ฟังก์ชันหลัก:**
  - แสดงข้อมูลคะแนนนักเรียนในห้องเรียน
  - กรองตามห้องเรียน, ข้อสอบ, ปีการศึกษา
  - แสดงสถิติ: คะแนนเฉลี่ย, จำนวนผ่าน/ไม่ผ่าน, กลุ่มเสี่ยง
  - เรียก API `/api/v1/student-performances/stats`

### Backend Endpoints

#### 1. Exam Analysis Endpoint
- **Endpoint:** `POST /api/v1/kru/exam-analyze`
- **ไฟล์:** `backend/app/api/v1/kru/router.py` (line 1229)
- **ฟังก์ชัน:**
  - รับไฟล์ข้อสอบ + พารามิเตอร์ (subject, grade, curriculum_year)
  - ดึงตัวชี้วัด OBEC จาก SQLite DB
  - เรียก Gemini AI เพื่อวิเคราะห์ความครอบคลุม
  - คืนค่า: รายการตัวชี้วัดพร้อมสถานะ + คำแนะนำ AI

#### 2. Assessment Items Endpoint
- **Endpoint:** `GET /api/v1/kru/assessment-items`
- **ไฟล์:** `backend/app/api/v1/kru/router.py` (line 803)
- **ฟังก์ชัน:**
  - ดึงรายการประเมิน (assessment items) จาก lesson plans
  - กรองตาม lesson_plan_id, assessment_type

#### 3. Student Performances Endpoint
- **Endpoint:** `GET /api/v1/kru/student-performances`
- **ฟังก์ชัน:**
  - ดึงข้อมูลคะแนนนักเรียน
  - กรองตาม classroom_token, academic_year

---

## ข้อเสนอการเชื่อมต่อ

### สถานการณ์ที่ 1: จาก Exam Analyzer → สร้าง Assessment Items → ใช้ใน Classroom

**Flow:**
1. ครูอัปโหลดข้อสอบใน Exam Analyzer
2. AI วิเคราะห์ความครอบคลุมตัวชี้วัด OBEC
3. **ขั้นตอนใหม่:** บันทึกข้อสอบที่วิเคราะห์แล้วเป็น Assessment Items ใน database
4. ครูสามารถเลือก Assessment Items เหล่านี้เพื่อ:
   - สร้าง Lesson Plan ใหม่
   - กำหนดให้นักเรียนทำข้อสอบ
   - บันทึกคะแนนใน Classroom Management

**Frontend Changes:**
```typescript
// ใน exam-analyzer/page.tsx
const handleAnalyze = async () => {
  // ... existing code ...
  const res = await kruApi.analyzeExam(formData);
  setResult(res.data as AnalysisResult);
  
  // เพิ่ม: บันทึกเป็น Assessment Items
  await kruApi.saveAssessmentItems({
    exam_file: file,
    subject,
    grade,
    curriculum_year: year,
    indicators: res.data.indicators,
  });
};
```

**Backend Changes:**
```python
# เพิ่ม endpoint ใหม่ใน router.py
@router.post("/assessment-items/from-exam")
async def create_assessment_items_from_exam(
    file: UploadFile = File(...),
    subject: str = Form(...),
    grade: str = Form(...),
    curriculum_year: int = Form(2560),
    indicators: List[Dict] = Form(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
):
    """
    สร้าง Assessment Items จากไฟล์ข้อสอบที่วิเคราะห์แล้ว
    """
    # 1. บันทึกไฟล์ข้อสอบเป็น Document
    # 2. สร้าง Assessment Items จากผลวิเคราะห์
    # 3. เชื่อมโยงกับตัวชี้วัด OBEC
    # 4. คืนค่า assessment_items_id
```

---

### สถานการณ์ที่ 2: จาก Classroom Management → ส่งไปวิเคราะห์ใน Exam Analyzer

**Flow:**
1. ครูอัปโหลดข้อสอบใน Classroom Management (เพื่อให้นักเรียนทำ)
2. **ขั้นตอนใหม่:** มีปุ่ม "วิเคราะห์ความครอบคลุม" ที่ส่งไฟล์ไป Exam Analyzer
3. Exam Analyzer วิเคราะห์และคืนผลลัพธ์
4. ผลลัพธ์แสดงใน Classroom Management (หรือเปิด modal)

**Frontend Changes:**
```typescript
// ใน classroom-report/page.tsx
const handleAnalyzeCoverage = async (examFile: File) => {
  const formData = new FormData();
  formData.append("file", examFile);
  formData.append("subject", selectedSubject);
  formData.append("grade", selectedGrade);
  formData.append("curriculum_year", String(year));
  
  const res = await kruApi.analyzeExam(formData);
  setCoverageResult(res.data);
};
```

---

### สถานการณ์ที่ 3: ใช้ Assessment Items จาก Lesson Plan → วิเคราะห์ความครอบคลุม

**Flow:**
1. ครูสร้าง Lesson Plan ผ่าน KRU extraction
2. Lesson Plan มี Assessment Items ที่ AI สร้างให้
3. **ขั้นตอนใหม่:** มีปุ่ม "วิเคราะห์ความครอบคลุม" บน Lesson Plan
4. ส่ง Assessment Items ไป Exam Analyzer เพื่อเช็คกับ OBEC indicators
5. แสดงผลว่า Assessment Items ครอบคลุมตัวชี้วัด OBEC หรือไม่

**Backend Changes:**
```python
# เพิ่ม endpoint ใหม่
@router.post("/assessment-items/{id}/analyze-coverage")
async def analyze_assessment_items_coverage(
    id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
):
    """
    วิเคราะห์ความครอบคลุมของ Assessment Items ที่มีอยู่แล้ว
    """
    # 1. ดึง Assessment Items จาก lesson plan
    # 2. ดึงตัวชี้วัด OBEC ตาม context
    # 3. เรียก AI วิเคราะห์
    # 4. คืนผลลัพธ์
```

---

### สถานการณ์ที่ 4: ผลวิเคราะห์ → ปรับปรุงการสอนใน Classroom

**Flow:**
1. ครูวิเคราะห์ข้อสอบ → พบว่าข้อสอบไม่ครอบคลุมตัวชี้วัดบางตัว
2. AI แนะนำให้เพิ่มข้อสอบในหัวข้อที่ขาด
3. **ขั้นตอนใหม่:** ครูสามารถ:
   - สร้าง Lesson Plan ใหม่โดยอ้างอิงจากผลวิเคราะห์
   - เพิ่ม Assessment Items ที่ขาดไปใน Lesson Plan
   - กำหนดให้นักเรียนทำข้อสอบเสริม
4. ติดตามความก้าวหน้าใน Classroom Report

**Frontend Changes:**
```typescript
// ใน exam-analyzer/page.tsx
const handleCreateLessonFromAnalysis = async () => {
  // สร้าง Lesson Plan จากผลวิเคราะห์
  const res = await kruApi.createLessonPlanFromAnalysis({
    subject,
    grade,
    curriculum_year: year,
    missing_indicators: result.indicators.filter(i => i.status === 'missing'),
    ai_suggestion: result.ai_suggestion,
  });
  
  // ไปที่หน้า Lesson Plan
  router.push(`/plugins/kru/lesson-plans/${res.data.id}`);
};
```

---

## การเชื่อมต่อ Database

### Schema ที่ต้องเพิ่ม/ปรับ

#### 1. Assessment Items Table
```sql
ALTER TABLE assessment_items ADD COLUMN:
  - exam_file_id (UUID) -- เชื่อมโยงกับไฟล์ข้อสอบต้นฉบับ
  - coverage_analysis_id (UUID) -- เชื่อมโยงกับผลวิเคราะห์
  - obc_indicator_group_id (VARCHAR) -- เชื่อมโยงกับตัวชี้วัด OBEC
```

#### 2. New Table: Exam Coverage Analysis
```sql
CREATE TABLE exam_coverage_analysis (
  id UUID PRIMARY KEY,
  document_id UUID REFERENCES documents(id),
  subject VARCHAR(100),
  grade VARCHAR(20),
  curriculum_year INTEGER,
  total_indicators INTEGER,
  covered INTEGER,
  partial INTEGER,
  missing INTEGER,
  ai_suggestion TEXT,
  analysis_result JSONB, -- เก็บผลลัพธ์เต็ม
  created_at TIMESTAMP DEFAULT NOW(),
  created_by UUID REFERENCES users(id)
);
```

---

## API Endpoints ที่ต้องเพิ่ม

### 1. บันทึกผลวิเคราะห์
```
POST /api/v1/kru/exam-coverage
- บันทึกผลวิเคราะห์ลง database
- คืนค่า analysis_id
```

### 2. ดึงผลวิเคราะห์ที่บันทึกไว้
```
GET /api/v1/kru/exam-coverage/{id}
- ดึงผลวิเคราะห์ที่บันทึกไว้
```

### 3. สร้าง Assessment Items จากข้อสอบ
```
POST /api/v1/kru/assessment-items/from-exam
- สร้าง Assessment Items จากไฟล์ข้อสอบ
- เชื่อมโยงกับตัวชี้วัด OBEC
```

### 4. วิเคราะห์ Assessment Items ที่มีอยู่
```
POST /api/v1/kru/assessment-items/{id}/analyze-coverage
- วิเคราะห์ความครอบคลุมของ Assessment Items
```

---

## UI/UX Improvements

### 1. Exam Analyzer Page
- เพิ่มปุ่ม "บันทึกเป็น Assessment Items"
- เพิ่มปุ่ม "สร้าง Lesson Plan จากผลวิเคราะห์"
- แสดงประวัติการวิเคราะห์ที่บันทึกไว้

### 2. Classroom Report Page
- เพิ่มปุ่ม "วิเคราะห์ความครอบคลุม" บนข้อสอบแต่ละชุด
- แสดง badge ความครอบคลุม (เช่น 80% covered)
- เชื่อมโยงไป Exam Analyzer เพื่อดูรายละเอียด

### 3. Lesson Plan Page
- เพิ่มปุ่ม "วิเคราะห์ความครอบคลุม OBEC"
- แสดงสถานะความครอบคลุมของ Assessment Items

---

## ขั้นตอนการพัฒนา

### Phase 1: Backend API (Priority: High)
1. เพิ่ม table `exam_coverage_analysis`
2. เพิ่ม endpoint `POST /api/v1/kru/exam-coverage`
3. เพิ่ม endpoint `POST /api/v1/kru/assessment-items/from-exam`
4. ทดสอบ API ด้วย Postman/curl

### Phase 2: Frontend Integration (Priority: High)
1. เพิ่มปุ่ม "บันทึกผลวิเคราะห์" ใน Exam Analyzer
2. เพิ่มปุ่ม "วิเคราะห์ความครอบคลุม" ใน Classroom Report
3. เชื่อมต่อ API ใหม่กับ frontend

### Phase 3: Advanced Features (Priority: Medium)
1. สร้าง Lesson Plan จากผลวิเคราะห์
2. วิเคราะห์ Assessment Items ที่มีอยู่
3. แสดงประวัติการวิเคราะห์

### Phase 4: UI/UX Polish (Priority: Low)
1. ปรับปรุง UI ให้ใช้งานง่ายขึ้น
2. เพิ่ม animations/transitions
3. เพิ่ม documentation ใน UI

---

## ประโยชน์ของการเชื่อมต่อ

1. **ครู:** สามารถตรวจสอบความครอบคลุมข้อสอบได้ง่ายขึ้น
2. **การจัดการวิชา:** ข้อมูลข้อสอบและผลวิเคราะห์ถูกบันทึกไว้ในระบบ
3. **Lesson Planning:** สามารถสร้าง Lesson Plan จากผลวิเคราะห์ได้
4. **Data Consistency:** ข้อมูลครอบคลุมทั้งหมดใน database เดียว
5. **Reporting:** สามารถรายงานความครอบคลุมข้อสอบระดับโรงเรียนได้

---

## ความเสี่ยงและการแก้ไข

### ความเสี่ยง
1. **AI Accuracy:** ผลวิเคราะห์อาจไม่ถูกต้อง 100%
   - **แก้ไข:** ให้ครูตรวจสอบและแก้ไขได้
2. **Performance:** การวิเคราะห์ AI อาจใช้เวลานาน
   - **แก้ไข:** ใช้ background task + loading state
3. **Data Overload:** ข้อมูลวิเคราะห์อาจเยอะเกินไป
   - **แก้ไข:** Pagination + ลบข้อมูลเก่า

---

## สรุป

การเชื่อมต่อ Exam Analyzer กับ Classroom Management จะช่วยให้ครูสามารถ:
- วิเคราะห์ความครอบคลุมข้อสอบตามตัวชี้วัด OBEC
- บันทึกและนำข้อสอบไปใช้ในการจัดการวิชา
- สร้าง Lesson Plan จากผลวิเคราะห์
- ติดตามความก้าวหน้าของนักเรียนได้ดีขึ้น

ขั้นตอนการพัฒนาควรเริ่มจาก Backend API ก่อน จากนั้นค่อยทำ Frontend Integration และ Advanced Features
