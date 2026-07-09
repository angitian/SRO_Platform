# OBEC Integration Design Document

## สรุปการเชื่อมต่อ AI กับแผนการสอน ข้อสอบ และตาราง OBEC

---

## 1. สถานะปัจจุบันของระบบ (Current System Status)

### 1.1 โครงสร้างฐานข้อมูลที่มีอยู่

#### ตารางหลักที่เกี่ยวข้องกับ OBEC

| ตาราง | คำอธิบาย | สถานะ |
|--------|-----------|--------|
| `curriculum_standards` | เก็บมาตรฐานหลักสูตร (OBEC, MOE, Common Core) | ✅ มีอยู่แล้ว |
| `school_curriculum_standards` | Junction table เชื่อมโรงเรียนกับมาตรฐาน | ✅ มีอยู่แล้ว |
| `lesson_plans` | แผนการสอน มี `curriculum_standards` (JSON) | ✅ มีอยู่แล้ว |
| `learning_objectives` | วัตถุประสงค์การเรียนรู้ มี `curriculum_standards` (JSON) | ✅ มีอยู่แล้ว |
| `assessment_items` | ข้อสอบ มี `curriculum_standards` (JSON) | ✅ มีอยู่แล้ว |
| `student_performances` | ผลการเรียนของนักเรียน | ✅ มีอยู่แล้ว |

#### โครงสร้างตาราง `curriculum_standards` (ปัจจุบัน)

```python
class CurriculumStandard(Base):
    __tablename__ = "curriculum_standards"
    
    id = Column(UUID, primary_key=True)
    standard_code = Column(String(50), unique=True)  # เช่น "มค1.1", "วท1.1"
    standard_name = Column(String(500))
    description = Column(Text)
    
    # การจัดหมวดหมู่
    standard_body = Column(String(100))  # OBEC, MOE, Common Core
    subject_area = Column(String(100))  # คณิตศาสตร์, วิทยาศาสตร์, ภาษาไทย
    academic_level = Column(String(50))  # primary, secondary
    grade_level = Column(Integer)  # 1-12
    
    # ลำดับชั้นของมาตรฐาน
    strand = Column(String(100))  # สายการเรียน
    substrand = Column(String(100))  # สายย่อย
    standard_category = Column(String(100))  # หมวดหมู่
    
    # เนื้อหามาตรฐาน
    learning_expectations = Column(JSON)  # ความคาดหวังการเรียนรู้
    performance_indicators = Column(JSON)  # ตัวชี้วัดผลลัพธ์
    assessment_criteria = Column(JSON)  # เกณฑ์การประเมิน
```

### 1.2 ระบบ AI วิเคราะห์ปัจจุบัน

#### การเชื่อมต่อ AI → แผนการสอน → ข้อสอบ

```
Document Upload
    ↓
KRU Extraction Pipeline (LLM)
    ↓
├─→ Learning Objectives (วัตถุประสงค์)
│   └─→ Bloom's Taxonomy Level
│   └─→ Curriculum Standards Mapping
│
├─→ Assessment Items (ข้อสอบ)
│   └─→ Assessment Type (formative/summative)
│   └─→ Difficulty Level
│   └─→ Cognitive Demand (Webb's DOK)
│   └─→ Curriculum Standards Mapping
│
└─→ SRO Relationships (ความสัมพันธ์)
    └─→ teaches (แผน → วัตถุประสงค์)
    └─→ assesses (ข้อสอบ → วัตถุประสงค์)
```

#### การวิเคราะห์ร่วมกับ OBEC (ปัจจุบัน)

**สิ่งที่รองรับ:**
- ✅ นำเข้ามาตรฐาน OBEC ผ่าน CSV/JSON (`CurriculumImporter`)
- ✅ Mapping วิชาศาสตร์ไทย → รหัสวิชาอังกฤษ
- ✅ เชื่อม `curriculum_standards` กับ `lesson_plans`, `learning_objectives`, `assessment_items` ผ่าน JSON array
- ✅ AI วิเคราะห์ความสอดคล้องกับมาตรฐานหลักสูตร (`CurriculumAlignmentAnalyzer`)

**สิ่งที่ยังไม่รองรับ:**
- ❌ ไม่มีตารางเก็บ "ตัวชี้วัด OBEC" แยกต่างหาก
- ❌ ไม่มีระบบวิเคราะห์ความครอบคลุมตัวชี้วัด OBEC เฉพาะ
- ❌ ไม่มีการเชื่อมโยงข้อสอบ → ตัวชี้วัด OBEC โดยตรง
- ❌ ไม่มีรายงานความสอดคล้องกับตาราง OBEC แบบเฉพาะเจาะจง

---

## 2. การออกแบบตารางเก็บตัวชี้วัด OBEC (OBEC Indicator Table Design)

### 2.1 โครงสร้างตัวชี้วัด OBEC แบบเต็ม

ตามเอกสารของกระทรวงศึกษาธิการ ตัวชี้วัด OBEC แบ่งเป็น 3 ส่วนหลัก:

1. **ความรู้พื้นฐาน (Basic Knowledge)** - 8 กลุ่มสาระ
2. **ทักษะกระบวนการ (Process Skills)** - 5 ทักษะหลัก
3. **ลักษณะนิสัย (Character Traits)** - คุณธรรม ค่านิยม จิตวิญญาณ

### 2.2 ตารางใหม่ที่ต้องเพิ่ม

#### ตาราง `obec_indicators` (ตัวชี้วัด OBEC)

```python
class ObecIndicator(Base):
    __tablename__ = "obec_indicators"
    
    id = Column(UUID, primary_key=True)
    indicator_code = Column(String(50), unique=True, nullable=False)  # เช่น "OBEC-KNOW-MATH-001"
    indicator_name = Column(String(500), nullable=False)
    description = Column(Text)
    
    # การจัดหมวดหมู่ตาม OBEC
    core_area = Column(String(50), nullable=False)  # "knowledge", "process", "character"
    subject_area = Column(String(100))  # สำหรับ core_area = "knowledge"
    competency_area = Column(String(100))  # สำหรับ core_area = "process" หรือ "character"
    
    # ระดับชั้น
    grade_level_min = Column(Integer)  # เริ่มต้นชั้นปี
    grade_level_max = Column(Integer)  # สิ้นสุดชั้นปี
    
    # ตัวชี้วัดรายละเอียด
    performance_indicators = Column(JSON)  # ตัวชี้วัดผลลัพธ์
    assessment_criteria = Column(JSON)  # เกณฑ์การประเมิน
    evidence_examples = Column(JSON)  # ตัวอย่างหลักฐาน
    
    # การเชื่อมโยงกับมาตรฐานหลักสูตร
    curriculum_standard_id = Column(UUID, ForeignKey("curriculum_standards.id"))
    
    # Metadata
    is_active = Column(Boolean, default=True)
    effective_date = Column(DateTime(timezone=True))
    expiry_date = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True))
    updated_at = Column(DateTime(timezone=True))
    
    # Relationships
    curriculum_standard = relationship("CurriculumStandard")
    lesson_plan_mappings = relationship("LessonPlanObecMapping", back_populates="obec_indicator")
    assessment_mappings = relationship("AssessmentObecMapping", back_populates="obec_indicator")
```

#### ตาราง `lesson_plan_obec_mapping` (เชื่อมแผนการสอนกับตัวชี้วัด OBEC)

```python
class LessonPlanObecMapping(Base):
    __tablename__ = "lesson_plan_obec_mappings"
    
    id = Column(UUID, primary_key=True)
    lesson_plan_id = Column(UUID, ForeignKey("lesson_plans.id"), nullable=False)
    obec_indicator_id = Column(UUID, ForeignKey("obec_indicators.id"), nullable=False)
    
    # ข้อมูลการเชื่อมโยง
    alignment_score = Column(Float)  # 0-1 คะแนนความสอดคล้อง
    coverage_percentage = Column(Float)  # เปอร์เซ็นต์ความครอบคลุม
    evidence = Column(Text)  # หลักฐานการเชื่อมโยง
    
    # ผลการวิเคราะห์ AI
    analyzed_by = Column(String(100))  # โมเดล AI ที่วิเคราะห์
    analyzed_at = Column(DateTime(timezone=True))
    confidence = Column(Float)  # ความมั่นใจของ AI
    
    created_at = Column(DateTime(timezone=True))
    updated_at = Column(DateTime(timezone=True))
    
    # Relationships
    lesson_plan = relationship("LessonPlan")
    obec_indicator = relationship("ObecIndicator", back_populates="lesson_plan_mappings")
    
    __table_args__ = (
        UniqueConstraint('lesson_plan_id', 'obec_indicator_id', name='uq_lesson_obec'),
    )
```

#### ตาราง `assessment_obec_mapping` (เชื่อมข้อสอบกับตัวชี้วัด OBEC)

```python
class AssessmentObecMapping(Base):
    __tablename__ = "assessment_obec_mappings"
    
    id = Column(UUID, primary_key=True)
    assessment_item_id = Column(UUID, ForeignKey("assessment_items.id"), nullable=False)
    obec_indicator_id = Column(UUID, ForeignKey("obec_indicators.id"), nullable=False)
    
    # ข้อมูลการเชื่อมโยง
    alignment_score = Column(Float)
    cognitive_demand_level = Column(String(50))  # Webb's DOK level
    assessment_method = Column(String(100))  # วิธีประเมิน
    
    # ผลการวิเคราะห์ AI
    analyzed_by = Column(String(100))
    analyzed_at = Column(DateTime(timezone=True))
    confidence = Column(Float)
    
    created_at = Column(DateTime(timezone=True))
    updated_at = Column(DateTime(timezone=True))
    
    # Relationships
    assessment_item = relationship("AssessmentItem")
    obec_indicator = relationship("ObecIndicator", back_populates="assessment_mappings")
    
    __table_args__ = (
        UniqueConstraint('assessment_item_id', 'obec_indicator_id', name='uq_assessment_obec'),
    )
```

#### ตาราง `student_obec_progress` (ติดตามความก้าวหน้าของนักเรียนตามตัวชี้วัด OBEC)

```python
class StudentObecProgress(Base):
    __tablename__ = "student_obec_progress"
    
    id = Column(UUID, primary_key=True)
    student_id = Column(UUID, ForeignKey("students.id"), nullable=False)
    obec_indicator_id = Column(UUID, ForeignKey("obec_indicators.id"), nullable=False)
    classroom_token = Column(String(100))  # สำหรับ data-identity decoupling
    
    # คะแนนความก้าวหน้า
    mastery_level = Column(String(50))  # "not_started", "developing", "proficient", "advanced"
    progress_score = Column(Float)  # 0-100
    attempts_count = Column(Integer, default=0)
    
    # ข้อมูลการประเมินล่าสุด
    last_assessed_at = Column(DateTime(timezone=True))
    last_assessment_type = Column(String(50))  # formative, summative
    
    # หลักฐาน
    evidence_records = Column(JSON)  # บันทึกหลักฐานการประเมิน
    
    created_at = Column(DateTime(timezone=True))
    updated_at = Column(DateTime(timezone=True))
    
    # Relationships
    student = relationship("Student")
    obec_indicator = relationship("ObecIndicator")
    
    __table_args__ = (
        UniqueConstraint('student_id', 'obec_indicator_id', 'classroom_token', name='uq_student_obec'),
    )
```

### 2.3 ข้อมูลตัวอย่างตัวชี้วัด OBEC

```json
{
  "indicator_code": "OBEC-KNOW-MATH-001",
  "indicator_name": "สามารถคำนวณการบวก ลบ คูณ หารจำนวนเต็มได้",
  "core_area": "knowledge",
  "subject_area": "คณิตศาสตร์",
  "grade_level_min": 1,
  "grade_level_max": 3,
  "performance_indicators": [
    "บวกจำนวนเต็มได้ถูกต้อง",
    "ลบจำนวนเต็มได้ถูกต้อง",
    "คูณจำนวนเต็มได้ถูกต้อง",
    "หารจำนวนเต็มได้ถูกต้อง"
  ],
  "assessment_criteria": [
    "ทำถูก 80% ขึ้นไป = ผ่าน",
    "ทำถูก 60-79% = ต้องปรับปรุง",
    "ทำถูกน้อยกว่า 60% = ไม่ผ่าน"
  ]
}
```

---

## 3. การวิเคราะห์ร่วมระหว่าง แผนการสอน ↔ ข้อสอบ ↔ OBEC

### 3.1 สถานะการรองรับปัจจุบัน

| การวิเคราะห์ | สถานะ | คำอธิบาย |
|-------------|--------|-----------|
| แผนการสอน ↔ วัตถุประสงค์ | ✅ รองรับ | AI วิเคราะห์ผ่าน KRU Extraction Pipeline |
| วัตถุประสงค์ ↔ ข้อสอบ | ✅ รองรับ | SRO Relationships: `assesses` |
| แผนการสอน ↔ มาตรฐานหลักสูตร | ✅ รองรับ | `curriculum_standards` JSON field + AI alignment |
| ข้อสอบ ↔ มาตรฐานหลักสูตร | ✅ รองรับ | `curriculum_standards` JSON field |
| แผนการสอน ↔ ตัวชี้วัด OBEC | ❌ ไม่รองรับ | ต้องเพิ่ม `lesson_plan_obec_mapping` |
| ข้อสอบ ↔ ตัวชี้วัด OBEC | ❌ ไม่รองรับ | ต้องเพิ่ม `assessment_obec_mapping` |
| ผลการเรียน ↔ ตัวชี้วัด OBEC | ❌ ไม่รองรับ | ต้องเพิ่ม `student_obec_progress` |

### 3.2 ขั้นตอนการวิเคราะห์ร่วม (Integration Flow)

```
┌─────────────────────────────────────────────────────────────┐
│                     1. Document Upload                       │
│              (แผนการสอน / ข้อสอบ / เอกสารอื่นๆ)          │
└────────────────────┬────────────────────────────────────────┘
                     ↓
┌─────────────────────────────────────────────────────────────┐
│              2. KRU Extraction Pipeline (LLM)                │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ • วิเคราะห์วัตถุประสงค์การเรียนรู้                 │  │
│  │ • วิเคราะห์ข้อสอบและเกณฑ์การประเมิน               │  │
│  │ • สร้าง SRO Relationships                             │  │
│  └──────────────────────────────────────────────────────┘  │
└────────────────────┬────────────────────────────────────────┘
                     ↓
┌─────────────────────────────────────────────────────────────┐
│          3. Curriculum Standards Mapping (AI)                │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ • เชื่อมวัตถุประสงค์ → curriculum_standards          │  │
│  │ • เชื่อมข้อสอบ → curriculum_standards                │  │
│  │ • คำนวณคะแนนความสอดคล้อง (alignment score)          │  │
│  └──────────────────────────────────────────────────────┘  │
└────────────────────┬────────────────────────────────────────┘
                     ↓
┌─────────────────────────────────────────────────────────────┐
│         4. OBEC Indicators Mapping (AI - NEW)               │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ • เชื่อมแผนการสอน → obec_indicators                │  │
│  │ • เชื่อมข้อสอบ → obec_indicators                    │  │
│  │ • วิเคราะห์ความครอบคลุมตัวชี้วัด OBEC              │  │
│  │ • คำนวณคะแนนความสอดคล้อง OBEC                     │  │
│  └──────────────────────────────────────────────────────┘  │
└────────────────────┬────────────────────────────────────────┘
                     ↓
┌─────────────────────────────────────────────────────────────┐
│              5. Student Performance Tracking                 │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ • บันทึกคะแนนนักเรียนตามวัตถุประสงค์               │  │
│  │ • บันทึกคะแนนนักเรียนตามตัวชี้วัด OBEC (NEW)       │  │
│  │ • ติดตามความก้าวหน้าตามตัวชี้วัด OBEC (NEW)       │  │
│  └──────────────────────────────────────────────────────┘  │
└────────────────────┬────────────────────────────────────────┘
                     ↓
┌─────────────────────────────────────────────────────────────┐
│                   6. Report Generation                       │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ • รายงานความสอดคล้องกับมาตรฐานหลักสูตร            │  │
│  │ • รายงานความครอบคลุมตัวชี้วัด OBEC (NEW)            │  │
│  │ • รายงานความก้าวหน้าของนักเรียนตาม OBEC (NEW)      │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

### 3.3 AI Prompts สำหรับการวิเคราะห์ OBEC

#### Prompt สำหรับเชื่อมแผนการสอนกับตัวชี้วัด OBEC

```
คุณเป็นผู้เชี่ยวชาญด้านหลักสูตรการศึกษาไทยและตัวชี้วัด OBEC

วิเคราะห์แผนการสอนต่อไปนี้และระบุว่าครอบคลุมตัวชี้วัด OBEC ใดบ้าง:

แผนการสอน:
{lesson_plan}

ตัวชี้วัด OBEC ที่เกี่ยวข้อง:
{obec_indicators}

สำหรับแต่ละตัวชี้วัด ให้ระบุ:
1. indicator_code: รหัสตัวชี้วัด
2. alignment_score: คะแนนความสอดคล้อง (0-1)
3. coverage_percentage: เปอร์เซ็นต์ความครอบคลุม (0-100)
4. evidence: หลักฐานจากแผนการสอนที่สนับสนุน
5. confidence: ความมั่นใจของการวิเคราะห์ (0-1)

ตอบเป็น JSON array เท่านั้น
```

#### Prompt สำหรับเชื่อมข้อสอบกับตัวชี้วัด OBEC

```
คุณเป็นผู้เชี่ยวชาญด้านการประเมินผลและตัวชี้วัด OBEC

วิเคราะห์ข้อสอบต่อไปนี้และระบุว่าประเมินตัวชี้วัด OBEC ใดได้:

ข้อสอบ:
{assessment_item}

ตัวชี้วัด OBEC ที่เกี่ยวข้อง:
{obec_indicators}

สำหรับแต่ละตัวชี้วัด ให้ระบุ:
1. indicator_code: รหัสตัวชี้วัด
2. alignment_score: คะแนนความสอดคล้อง (0-1)
3. cognitive_demand_level: ระดับความต้องการทางปัญญา (Webb's DOK)
4. assessment_method: วิธีการประเมิน
5. confidence: ความมั่นใจของการวิเคราะห์ (0-1)

ตอบเป็น JSON array เท่านั้น
```

---

## 4. คำแนะนำสถาปัตยกรรมฐานข้อมูล (Database Architecture Recommendation)

### 4.1 ตัวเลือกที่พิจารณา

| ตัวเลือก | คำอธิบาย | ข้อดี | ข้อเสีย |
|----------|-----------|--------|--------|
| **A. ฐานข้อมูลหลักเดียว** | ใส่ตาราง OBEC ใน PostgreSQL หลัก | • จัดการง่าย<br>• Transaction เดียว<br>• Performance ดี | • ข้อมูล OBEC อาจใหญ่มาก<br>• Backup รวมกับข้อมูลอื่น |
| **B. ฐานข้อมูลแยก** | สร้าง PostgreSQL แยกสำหรับ OBEC | • แยก concern ชัดเจน<br>• Scale ได้อิสระ<br>• Backup แยกได้ | • จัดการซับซ้อน<br>• Cross-database query ยาก |
| **C. Schema แยกใน DB เดียว** | ใช้ PostgreSQL schema แยก (เช่น `obec.*`) | • แยก concern แต่ยังใน DB เดียว<br>• จัดการสิทธิ์ง่าย | • ยังอยู่ใน DB เดียว |
| **D. Hybrid** | ตารางหลักใน DB หลัก, ข้อมูลละเอียดใน DB แยก | • ยืดหยุ่นสูง<br>• Balance performance | • ซับซ้อนที่สุด |

### 4.2 คำแนะนำ: **ตัวเลือก C (Schema แยกใน DB เดียว)**

#### เหตุผล:

1. **ข้อมูล OBEC ไม่ใหญ่มาก** - ตัวชี้วัด OBEC มีจำนวนจำกัด (ประมาณ 500-1000 รายการ) ไม่จำเป็นต้องแยก DB
2. **การเชื่อมโยงจำเป็น** - ต้อง query ร่วมกับ `lesson_plans`, `assessment_items`, `student_performances` บ่อย
3. **Transaction consistency** - ต้องการ ACID ระหว่างการเชื่อมโยงข้อมูล
4. **จัดการง่าย** - Migration, backup, restore ทำในครั้งเดียว
5. **Security** - ใช้ PostgreSQL Row-Level Security (RLS) ควบคุมสิทธิ์ได้ง่าย

#### โครงสร้าง Schema:

```sql
-- Schema หลัก (ปัจจุบัน)
public.schools
public.teachers
public.lesson_plans
public.assessment_items
public.students
public.student_performances
public.curriculum_standards

-- Schema ใหม่สำหรับ OBEC
obec.obec_indicators
obec.lesson_plan_obec_mappings
obec.assessment_obec_mappings
obec.student_obec_progress
```

#### ข้อดีของ Schema แยก:

- **Logical separation** - ข้อมูล OBEC อยู่ใน namespace ชัดเจน
- **Easy migration** - สามารถย้ายไป DB แยกได้ในอนาคตถ้าจำเป็น
- **Permission control** - กำหนดสิทธิ์เข้าถึง schema `obec` แยกได้
- **Query performance** - PostgreSQL จัดการ schema แยกได้ดี
- **Backup flexibility** - สามารถ backup schema `obec` แยกได้

### 4.3 Migration Strategy

```python
# Alembic migration example
def upgrade():
    # Create obec schema
    op.execute("CREATE SCHEMA IF NOT EXISTS obec")
    
    # Create tables in obec schema
    op.create_table(
        'obec_indicators',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('indicator_code', String(50), unique=True),
        sa.Column('indicator_name', String(500)),
        # ... other columns
        schema='obec'
    )
    
    # Create indexes
    op.create_index('idx_obec_indicators_code', 'obec.obec_indicators', ['indicator_code'])
    op.create_index('idx_obec_indicators_core_area', 'obec.obec_indicators', ['core_area'])
    
    # Grant permissions
    op.execute("GRANT USAGE ON SCHEMA obec TO sro_app_user")
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA obec TO sro_app_user")

def downgrade():
    op.drop_table('obec_indicators', schema='obec')
    op.execute("DROP SCHEMA IF EXISTS obec CASCADE")
```

---

## 5. ขั้นตอนการนำไปใช้ (Implementation Roadmap)

### Phase 1: Database Schema (สัปดาห์ 1-2)
- [ ] สร้าง schema `obec`
- [ ] สร้างตาราง `obec_indicators`
- [ ] สร้างตาราง `lesson_plan_obec_mapping`
- [ ] สร้างตาราง `assessment_obec_mapping`
- [ ] สร้างตาราง `student_obec_progress`
- [ ] สร้าง indexes และ constraints
- [ ] เขียน Alembic migration

### Phase 2: Data Import (สัปดาห์ 2-3)
- [ ] รวบรวมข้อมูลตัวชี้วัด OBEC จากกระทรวงศึกษาธิการ
- [ ] สร้าง CSV/JSON template สำหรับ import
- [ ] พัฒนา `ObecImporter` class
- [ ] import ข้อมูลตัวชี้วัด OBEC เข้าฐานข้อมูล
- [ ] validate ข้อมูลที่ import

### Phase 3: AI Integration (สัปดาห์ 3-4)
- [ ] พัฒนา AI prompts สำหรับ OBEC mapping
- [ ] พัฒนา `ObecAlignmentAnalyzer` service
- [ ] เพิ่ม endpoint สำหรับ OBEC analysis
- [ ] ทดสอบ AI accuracy ในการ mapping

### Phase 4: API Development (สัปดาห์ 4-5)
- [ ] สร้าง API endpoints สำหรับ OBEC indicators
- [ ] สร้าง API endpoints สำหรับ mapping
- [ ] สร้าง API endpoints สำหรับ student progress
- [ ] เพิ่ม authentication และ authorization

### Phase 5: Frontend Integration (สัปดาห์ 5-6)
- [ ] สร้าง UI สำหรับดูตัวชี้วัด OBEC
- [ ] สร้าง UI สำหรับดูความสอดคล้อง OBEC
- [ ] สร้าง UI สำหรับดูความก้าวหน้านักเรียน
- [ ] สร้างรายงาน OBEC coverage

### Phase 6: Testing & Deployment (สัปดาห์ 6-7)
- [ ] เขียน unit tests
- [ ] เขียน integration tests
- [ ] ทดสอบ performance
- [ ] Deploy ไป staging
- [ ] User acceptance testing
- [ ] Deploy ไป production

---

## 6. สรุป (Summary)

### 6.1 สถานะปัจจุบัน
- ✅ ระบบมีโครงสร้างพื้นฐานสำหรับ curriculum standards
- ✅ รองรับการนำเข้ามาตรฐาน OBEC ผ่าน CSV/JSON
- ✅ AI วิเคราะห์ความสอดคล้องกับมาตรฐานหลักสูตร
- ❌ ไม่มีตารางเก็บตัวชี้วัด OBEC แยกต่างหาก
- ❌ ไม่รองรับการวิเคราะห์ความครอบคลุมตัวชี้วัด OBEC เฉพาะ

### 6.2 การออกแบบตาราง OBEC
- เพิ่ม 4 ตารางใหม่ใน schema `obec`:
  - `obec_indicators` - เก็บตัวชี้วัด OBEC
  - `lesson_plan_obec_mapping` - เชื่อมแผนการสอนกับตัวชี้วัด
  - `assessment_obec_mapping` - เชื่อมข้อสอบกับตัวชี้วัด
  - `student_obec_progress` - ติดตามความก้าวหน้านักเรียน

### 6.3 การวิเคราะห์ร่วม
- รองรับการวิเคราะห์: แผนการสอน ↔ วัตถุประสงค์ ↔ ข้อสอบ ↔ มาตรฐานหลักสูตร
- ต้องเพิ่ม: แผนการสอน ↔ ตัวชี้วัด OBEC, ข้อสอบ ↔ ตัวชี้วัด OBEC, ผลการเรียน ↔ ตัวชี้วัด OBEC

### 6.4 คำแนะนำสถาปัตยกรรมฐานข้อมูล
- **ใช้ PostgreSQL schema แยก (`obec.*`) ในฐานข้อมูลหลัก**
- เหตุผล: ข้อมูลไม่ใหญ่มาก, ต้องการ transaction consistency, จัดการง่าย

### 6.5 ระยะเวลาการนำไปใช้
- 6-7 สัปดาห์ สำหรับการพัฒนาเต็มรูปแบบ
- แบ่งเป็น 6 phases: Database → Data Import → AI Integration → API → Frontend → Testing

---

## 7. Appendix

### 7.1 ตัวอย่าง SQL Query สำหรับ OBEC Analysis

```sql
-- Query ความครอบคลุมตัวชี้วัด OBEC ของแผนการสอน
SELECT 
    lp.id as lesson_plan_id,
    lp.title,
    oi.core_area,
    COUNT(lpom.obec_indicator_id) as covered_indicators,
    AVG(lpom.alignment_score) as avg_alignment_score
FROM lesson_plans lp
LEFT JOIN obec.lesson_plan_obec_mappings lpom ON lp.id = lpom.lesson_plan_id
LEFT JOIN obec.obec_indicators oi ON lpom.obec_indicator_id = oi.id
WHERE lp.id = :lesson_plan_id
GROUP BY lp.id, lp.title, oi.core_area;

-- Query ความก้าวหน้าของนักเรียนตามตัวชี้วัด OBEC
SELECT 
    s.anonymized_id,
    oi.indicator_code,
    oi.indicator_name,
    sop.mastery_level,
    sop.progress_score
FROM obec.student_obec_progress sop
JOIN students s ON sop.student_id = s.id
JOIN obec.obec_indicators oi ON sop.obec_indicator_id = oi.id
WHERE sop.classroom_token = :classroom_token
ORDER BY oi.core_area, sop.progress_score DESC;
```

### 7.2 ตัวอย่าง API Response

```json
{
  "lesson_plan_id": "uuid",
  "obec_coverage": {
    "knowledge": {
      "total_indicators": 150,
      "covered_indicators": 120,
      "coverage_percentage": 80.0,
      "avg_alignment_score": 0.85
    },
    "process": {
      "total_indicators": 50,
      "covered_indicators": 35,
      "coverage_percentage": 70.0,
      "avg_alignment_score": 0.78
    },
    "character": {
      "total_indicators": 30,
      "covered_indicators": 25,
      "coverage_percentage": 83.3,
      "avg_alignment_score": 0.82
    }
  },
  "gaps": [
    {
      "indicator_code": "OBEC-PROC-CRIT-001",
      "indicator_name": "การคิดวิเคราะห์",
      "coverage_percentage": 0,
      "recommendation": "เพิ่มกิจกรรมการแก้ปัญหาในแผนการสอน"
    }
  ]
}
```

---

**เอกสารนี้สร้างเมื่อ:** 3 มิถุนายน 2026  
**เวอร์ชัน:** 1.0  
**ผู้เขียน:** Cascade AI Assistant
