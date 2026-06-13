# รายงานตรวจสอบไฟล์ข้อมูล OBEC และแผนการแปลงเป็น Database

> สร้างเมื่อ: 2025-06-08  
> วัตถุประสงค์: วิเคราะห์โครงสร้างไฟล์ .xlsx และวางแผนแปลงเป็น SQLite DB สำหรับวิเคราะห์แผนการสอนและข้อสอบ

---

## 1. ภาพรวมไฟล์ทั้งหมด

| ไฟล์ | หลักสูตร | จำนวน Sheet | แถวข้อมูลรวม (ประมาณ) |
|------|----------|------------|----------------------|
| `Core Curriculum Master Book_cleaned.xlsx` | Framework กลาง | 4 | ~150 |
| `thai 2551_cleaned.xlsx` | ภาษาไทย (2551) | 6 | ~429 |
| `math 2560_cleaned.xlsx` | คณิตศาสตร์ (2560) | 8 | ~506 |
| `science 2560_cleaned.xlsx` | วิทยาศาสตร์ (2560) | 7 | ~1,043 |
| `eng 2551_cleaned.xlsx` | ภาษาต่างประเทศ (2551) | 7 | ~299 |
| `legion 2551_cleaned.xlsx` | สังคมศึกษาฯ (2551) | 6 | ~489 |
| `art 2551_cleaned.xlsx` | ศิลปะ (2551) | 6 | ~394 |
| `sport 2551_cleaned.xlsx` | สุขศึกษาพลศึกษา (2551) | 6 | ~335 |
| `stem 2551_cleaned.xlsx` | การงานอาชีพและเทคโนโลยี (2551) | 6 | ~202 |
| `geo 2560_cleaned.xlsx` | ภูมิศาสตร์ (2560) | 7 | ~155 |

**รวมประมาณ: ~4,000+ แถว ข้อมูลตัวชี้วัดและเนื้อหา**

---

## 2. โครงสร้าง Sheet ในแต่ละไฟล์

### 2.1 `Core Curriculum Master Book_cleaned.xlsx` — Framework กลาง

| Sheet | คอลัมน์สำคัญ | จำนวนแถว | ความหมาย |
|-------|-------------|---------|----------|
| `core_framework` | `framework_code`, `framework_name_th/en`, `eval_keywords` | 15 | กรอบหลักสูตร 8 กลุ่มสาระ + คุณลักษณะ |
| `curriculum_structure` | `level_group`, `grade_level`, `subject_area`, `hours_per_year`, `credits_per_term` | 111 | โครงสร้างเวลาเรียนรายวิชาทุกชั้น |
| `governance_glossary` | `term_code`, `term_name_th/en`, `term_description` | 13 | คำศัพท์นิยามหลักสูตร |
| `assessment_governance` | `rule_code`, `rule_name`, `constraint_threshold`, `governance_description` | 14 | กฎเกณฑ์การประเมินผล |

### 2.2 Sheet ที่พบเหมือนกันในทุกวิชา (Common Pattern)

| Sheet | คอลัมน์หลัก | บทบาทในระบบ |
|-------|------------|------------|
| `standards` | `subject_area`, `strand_number`, `strand_name`, `standard_code`, `description`, `grade_level_completed` | มาตรฐานการเรียนรู้ |
| `strand_summary` | `subject_area`, `strand_number`, `strand_name`, `standard_code`, `description` | สรุปสาระการเรียนรู้ |
| `indicators` | `subject_area`, `strand_number`, `standard_code`, `grade_level`, `indicator_number`, `indicator_description`, **`indicator_group_id`** | **ตัวชี้วัด (core)** |
| `core_content` | `subject_area`, `strand_number`, `standard_code`, `grade_level`, `main_topic`, `core_content`, `technical_keywords`, **`indicator_group_id`** | เนื้อหาแกนกลาง |
| `learner_quality` | `subject_area`, `strand_name`, `grade_level_completed`, `learner_quality_topic`, `learner_quality_detail` | คุณภาพผู้เรียนเมื่อจบช่วงชั้น |
| `glossary` / `skill` | `skill_code`, `skill_name_th/en`, `skill_description` | คำศัพท์และทักษะสำคัญ |

> **Field เชื่อมโยงหลัก:** `indicator_group_id` (เช่น `ป1_ค1.1_G01`) เป็น Foreign Key ที่เชื่อม `indicators` ↔ `core_content`

---

## 3. ความไม่สม่ำเสมอ (Inconsistencies) ที่ต้องแก้ก่อน Import

### 3.1 ชื่อคอลัมน์ต่างกันระหว่างไฟล์

| ปัญหา | ไฟล์ที่พบ | ค่าที่พบ | ต้องทำ |
|-------|----------|---------|--------|
| ชื่อ sheet ทักษะ | math | `skills` | rename → `skill` |
| คอลัมน์ glossary | math | `glossary_code`, `term_thai`, `term_english` | map → `skill_code`, `skill_name_th`, `skill_name_en` |
| `glossary` มี `strand_name` | art, sport, stem, thai, legion | มี `strand_name` เป็นคอลัมน์ 2 | แตกต่างจาก eng, geo, science ที่ไม่มี |
| `core_content` คอลัมน์พิเศษ | science | `project_examples`, `data_sources`, `use_cases` แยกกัน | รวมเป็น `project_examples` คอลัมน์เดียวหรือเก็บ JSON |
| `learner_quality` คอลัมน์น้อยกว่า | math | ไม่มี `standard_code`, `description`, `technical_keywords` | ใส่ NULL |
| `strand_name` ใน `glossary` | legion, sport | มี column `strand_name` ก่อน `skill_code` | ต้อง normalize |

### 3.2 Sheet ที่ไม่ใช่ข้อมูล

| ไฟล์ | Sheet | ปัญหา | การจัดการ |
|------|-------|-------|----------|
| `math 2560_cleaned.xlsx` | `Sheet9` | เป็น mapping reference ไม่ใช่ข้อมูล (header = `Sheet1→indicators`) | **Skip** ไม่ import |

### 3.3 ความไม่สอดคล้องของปีหลักสูตร

- ไฟล์ปี **2551**: thai, art, eng, legion, sport, stem
- ไฟล์ปี **2560**: math, science, geo
- ต้องเพิ่ม field `curriculum_year` (2551/2560) ในทุก record

---

## 4. แผนโครงสร้าง Database (SQLite)

### 4.1 Entity Relationship Diagram (ข้อความ)

```
curriculum_framework
    └── (อ้างอิง) subject_areas
         └── strands (strand_summary)
              └── standards
                   └── indicators ──[indicator_group_id]──► core_content
                        └── learner_quality

curriculum_structure ──► (subject_area + grade_level)
skills_glossary ──► (subject_area)
assessment_governance
governance_glossary
```

### 4.2 ตาราง DB ที่แนะนำ

#### ตารางอ้างอิงกลาง (Reference)

```sql
-- 1. กลุ่มสาระการเรียนรู้
CREATE TABLE subject_areas (
    id          INTEGER PRIMARY KEY,
    code        TEXT NOT NULL UNIQUE,   -- 'THAI', 'MATH', 'SCI', etc.
    name_th     TEXT NOT NULL,
    curriculum_year INTEGER            -- 2551 หรือ 2560
);

-- 2. โครงสร้างเวลาเรียน (จาก Core Curriculum Master Book)
CREATE TABLE curriculum_structure (
    id              INTEGER PRIMARY KEY,
    level_group     TEXT,              -- 'ระดับประถมศึกษา', 'ม.ต้น', 'ม.ปลาย'
    grade_level     TEXT,              -- 'ป.1' ถึง 'ม.6'
    structure_type  TEXT,              -- 'รายวิชาพื้นฐาน', 'รายวิชาเพิ่มเติม'
    subject_area    TEXT,
    hours_per_year  INTEGER,
    hours_per_term  INTEGER,
    credits_per_term REAL,
    governance_condition TEXT
);

-- 3. กรอบหลักสูตรกลาง
CREATE TABLE curriculum_framework (
    id              INTEGER PRIMARY KEY,
    framework_code  TEXT UNIQUE,
    framework_name_th TEXT,
    framework_name_en TEXT,
    description     TEXT,
    eval_keywords   TEXT
);
```

#### ตารางหลักสูตรรายวิชา (Core Academic)

```sql
-- 4. สาระการเรียนรู้
CREATE TABLE strands (
    id              INTEGER PRIMARY KEY,
    subject_area    TEXT NOT NULL,
    strand_number   TEXT,
    strand_name     TEXT NOT NULL,
    standard_code   TEXT,
    description     TEXT,
    curriculum_year INTEGER,
    UNIQUE(subject_area, strand_number)
);

-- 5. มาตรฐานการเรียนรู้
CREATE TABLE standards (
    id                  INTEGER PRIMARY KEY,
    subject_area        TEXT NOT NULL,
    strand_number       TEXT,
    strand_name         TEXT,
    standard_code       TEXT NOT NULL,    -- 'ค 1.1', 'ว 1.1', etc.
    grade_level_completed TEXT,
    description         TEXT,
    curriculum_year     INTEGER,
    UNIQUE(subject_area, standard_code, grade_level_completed)
);

-- 6. ตัวชี้วัด (ตารางหลักสำหรับวิเคราะห์แผนการสอน/ข้อสอบ)
CREATE TABLE indicators (
    id                  INTEGER PRIMARY KEY,
    subject_area        TEXT NOT NULL,
    strand_number       TEXT,
    strand_name         TEXT,
    standard_code       TEXT NOT NULL,
    grade_level         TEXT NOT NULL,   -- 'ป.1' ถึง 'ม.6'
    indicator_number    TEXT,
    indicator_description TEXT NOT NULL,
    indicator_group_id  TEXT,            -- FK → core_content
    curriculum_year     INTEGER,
    INDEX idx_grade (grade_level),
    INDEX idx_subject (subject_area),
    INDEX idx_group (indicator_group_id)
);

-- 7. เนื้อหาแกนกลาง
CREATE TABLE core_content (
    id                  INTEGER PRIMARY KEY,
    subject_area        TEXT NOT NULL,
    strand_number       TEXT,
    strand_name         TEXT,
    standard_code       TEXT,
    grade_level         TEXT NOT NULL,
    main_topic          TEXT,
    core_content        TEXT NOT NULL,
    technical_keywords  TEXT,
    math_equations      TEXT,
    project_examples    TEXT,           -- รวม project_examples/use_cases/data_sources
    indicator_group_id  TEXT,           -- FK → indicators
    curriculum_year     INTEGER
);

-- 8. คุณภาพผู้เรียน
CREATE TABLE learner_quality (
    id                      INTEGER PRIMARY KEY,
    subject_area            TEXT NOT NULL,
    strand_name             TEXT,
    grade_level_completed   TEXT,       -- 'ป.3', 'ป.6', 'ม.3', 'ม.6'
    standard_code           TEXT,
    description             TEXT,
    learner_quality_topic   TEXT,
    learner_quality_detail  TEXT,
    technical_keywords      TEXT,
    curriculum_year         INTEGER
);
```

#### ตารางทักษะและคำศัพท์

```sql
-- 9. ทักษะและคำศัพท์ (รวม glossary + skill จากทุกไฟล์)
CREATE TABLE skills_glossary (
    id              INTEGER PRIMARY KEY,
    subject_area    TEXT NOT NULL,
    strand_name     TEXT,               -- NULL ถ้าไม่มี
    skill_code      TEXT,
    skill_name_th   TEXT,
    skill_name_en   TEXT,
    skill_description TEXT,
    entry_type      TEXT CHECK(entry_type IN ('skill','glossary')),
    curriculum_year INTEGER
);

-- 10. กฎเกณฑ์การประเมิน
CREATE TABLE assessment_governance (
    id                  INTEGER PRIMARY KEY,
    governance_category TEXT,
    target_level        TEXT,
    rule_code           TEXT UNIQUE,
    rule_name           TEXT,
    constraint_threshold TEXT,
    governance_description TEXT
);

-- 11. นิยามศัพท์หลักสูตร
CREATE TABLE governance_glossary (
    id                  INTEGER PRIMARY KEY,
    governance_category TEXT,
    term_code           TEXT UNIQUE,
    term_name_th        TEXT,
    term_name_en        TEXT,
    term_description    TEXT
);
```

---

## 5. Mapping แปลงจาก Sheet → Table

| ไฟล์ | Sheet | → ตาราง DB | หมายเหตุ |
|------|-------|-----------|---------|
| Core Book | `core_framework` | `curriculum_framework` | ตรง |
| Core Book | `curriculum_structure` | `curriculum_structure` | ตรง |
| Core Book | `governance_glossary` | `governance_glossary` | ตรง |
| Core Book | `assessment_governance` | `assessment_governance` | ตรง |
| ทุกวิชา | `strand_summary` | `strands` | เพิ่ม `curriculum_year` |
| ทุกวิชา | `standards` | `standards` | เพิ่ม `curriculum_year` |
| ทุกวิชา | `indicators` | `indicators` | **ตารางหลัก** |
| ทุกวิชา | `core_content` | `core_content` | รวม columns พิเศษใน science |
| ทุกวิชา | `learner_quality` | `learner_quality` | เพิ่ม NULL สำหรับ math |
| ทุกวิชา | `glossary` + `skill` | `skills_glossary` | normalize column names |
| math | `Sheet9` | **ข้าม** | เป็น mapping reference ไม่ใช่ข้อมูล |

---

## 6. Pre-processing Steps ก่อน Import

```
1. Rename column: math/glossary → glossary_code→skill_code, term_thai→skill_name_th, term_english→skill_name_en
2. Rename sheet: math/skills → skill
3. Fill NULL: math/learner_quality ← standard_code=NULL, description=NULL, technical_keywords=NULL
4. Merge columns: science/core_content ← project_examples + data_sources + use_cases → project_examples (JSON หรือ concat)
5. Add column: curriculum_year ← 2551 or 2560 ตามชื่อไฟล์
6. Skip: math/Sheet9
7. Normalize indicator_group_id format (ตรวจสอบว่าใช้รูปแบบเดียวกันทุกวิชา)
```

---

## 7. Use Cases สำหรับวิเคราะห์แผนการสอนและข้อสอบ

### 7.1 Query หลักที่ระบบจะใช้

```sql
-- ดึงตัวชี้วัดทั้งหมดของวิชาและชั้นปีที่กำหนด
SELECT i.*, c.main_topic, c.core_content, c.technical_keywords
FROM indicators i
LEFT JOIN core_content c ON i.indicator_group_id = c.indicator_group_id
WHERE i.subject_area = 'คณิตศาสตร์' AND i.grade_level = 'ป.4';

-- ดึง mapping ตัวชี้วัด → เนื้อหา สำหรับสร้างแผนการสอน
SELECT i.standard_code, i.indicator_description,
       c.main_topic, c.core_content, c.technical_keywords
FROM indicators i
JOIN core_content c USING (indicator_group_id, subject_area, grade_level);

-- ตรวจสอบว่าข้อสอบครอบคลุมตัวชี้วัดทุกข้อในชั้นปีนั้น
SELECT grade_level, COUNT(DISTINCT id) as total_indicators
FROM indicators
WHERE subject_area = ?
GROUP BY grade_level;

-- ค้นหาเนื้อหาจาก keyword (สำหรับ exam bank matching)
SELECT * FROM core_content
WHERE technical_keywords LIKE '%' || ? || '%'
   OR core_content LIKE '%' || ? || '%';
```

### 7.2 Views ที่แนะนำ

```sql
-- View: ตัวชี้วัดพร้อมเนื้อหาครบ (ใช้บ่อยที่สุด)
CREATE VIEW v_indicator_full AS
SELECT
    i.id, i.subject_area, i.strand_name, i.standard_code,
    i.grade_level, i.indicator_number, i.indicator_description,
    i.indicator_group_id, i.curriculum_year,
    c.main_topic, c.core_content, c.technical_keywords,
    c.math_equations, c.project_examples
FROM indicators i
LEFT JOIN core_content c USING (indicator_group_id);

-- View: สรุปจำนวนตัวชี้วัดต่อวิชาต่อชั้นปี
CREATE VIEW v_indicator_summary AS
SELECT subject_area, grade_level, COUNT(*) as indicator_count
FROM indicators
GROUP BY subject_area, grade_level;
```

---

## 8. สรุปสถานะและขั้นตอนถัดไป

| ขั้นตอน | สถานะ | รายละเอียด |
|--------|-------|-----------|
| ✅ ตรวจสอบโครงสร้างไฟล์ | เสร็จแล้ว | ไฟล์ทั้ง 10 มีโครงสร้างชัดเจน |
| ✅ ระบุ Inconsistencies | เสร็จแล้ว | 6 ประเด็นหลัก (section 3) |
| ✅ ออกแบบ DB Schema | เสร็จแล้ว | 11 ตาราง + 2 views |
| ⏳ เขียน ETL Script | รอดำเนินการ | Python (pandas + sqlite3) |
| ⏳ Import & Validate | รอดำเนินการ | ตรวจ row count และ FK integrity |
| ⏳ เชื่อมกับระบบ SRO app | รอดำเนินการ | API endpoint สำหรับ query |

### ชื่อไฟล์ DB ที่แนะนำ
```
obec_curriculum.db
```

### Dependencies สำหรับ ETL Script
```
pandas>=2.0
openpyxl>=3.1
sqlite3 (built-in Python)
```

---

## 9. การนำข้อมูล OBEC ไปใช้ในระบบ SRO Kru

### 9.1 ภาพรวม Flow การใช้งาน

```
[OBEC .xlsx] → [ETL → obec_curriculum.db / PostgreSQL]
                          │
              ┌───────────┴────────────┐
              ▼                        ▼
    [curriculum_standards]    [indicators / core_content]
         (existing)                (new tables)
              │                        │
              ▼                        ▼
    [AcademicContext]         [LessonPlan creation]
     subject_area / grade              │
              │                        ▼
              └──────────► [AI Prompt enrichment]
                                       │
                                       ▼
                            [LearningObjective / AssessmentItem]
                            (SRO extraction result)
```

### 9.2 Use Case หลัก 4 กรณี

| Use Case | ข้อมูล OBEC ที่ใช้ | ตาราง SRO Kru ที่เกี่ยวข้อง |
|---------|------------------|--------------------------|
| **สร้าง AcademicContext** | `subject_area`, `strand_name`, `grade_level` | `academic_contexts` |
| **ตรวจสอบ Curriculum Alignment** | `indicators.indicator_description`, `standard_code` | `curriculum_standards`, `lesson_plans.curriculum_standards` |
| **เสริม AI Prompt** | `core_content`, `technical_keywords`, `indicator_description` | ส่งเป็น context ใน prompt |
| **Validate ข้อสอบครอบคลุม** | `indicators` ทุกข้อของชั้นปี | `assessment_items.curriculum_standards` |

---

## 10. การเชื่อมกับตารางเดิมในระบบ

### 10.1 ตาราง `curriculum_standards` — เชื่อมตรงได้

ตารางนี้อยู่ใน `@c:\Users\admin\Downloads\Project\SRO_app_V2\backend\plugins\kru\models.py` เป็น bridge หลัก

**Mapping: OBEC xlsx → `curriculum_standards`**

| field ใน `curriculum_standards` | มาจาก OBEC sheet | หมายเหตุ |
|---------------------------------|-----------------|---------|
| `standard_code` | `indicators.standard_code` | เช่น `ค 1.1`, `ว 1.1` |
| `standard_name` | `standards.description` | รายละเอียดมาตรฐาน |
| `standard_body` | hardcode = `'OBEC'` | |
| `subject_area` | `indicators.subject_area` → map enum | เช่น `คณิตศาสตร์` → `mathematics` |
| `grade_level` | `indicators.grade_level` → int | เช่น `ป.1` → `1` |
| `strand` | `indicators.strand_name` | |
| `substrand` | `indicators.strand_number` | |
| `learning_expectations` | `indicators.indicator_description` (JSON array) | **หัวใจสำคัญ** |
| `performance_indicators` | `core_content.core_content` (JSON array) | |
| `assessment_criteria` | `learner_quality.learner_quality_detail` (JSON) | |

> `CurriculumImporter` ใน `@c:\Users\admin\Downloads\Project\SRO_app_V2\backend\plugins\kru\curriculum_importer.py`
> มี `parse_obec_csv()` อยู่แล้ว → **ต้องเพิ่ม `parse_obec_xlsx()`** สำหรับโหลดจากไฟล์ที่ cleaned แล้ว

### 10.2 ตาราง `academic_contexts` — เชื่อมทางอ้อม

```python
# เมื่อครูสร้าง AcademicContext จะ query OBEC เพื่อ auto-fill ข้อมูล
academic_context = AcademicContext(
    subject_area = "mathematics",           # จาก subject_areas OBEC
    academic_level = "primary",             # จาก grade_level group
    grade_level = 4,                        # ป.4
    curriculum_standards = ["OBEC"],        # ใช้ default_standards ของโรงเรียน
    learning_hours = 160,                   # จาก curriculum_structure.hours_per_year
)
```

### 10.3 ตาราง `lesson_plans` — เชื่อมผ่าน `curriculum_standards` JSON

field `lesson_plans.curriculum_standards` เป็น JSON array → เก็บ `standard_code` จาก OBEC:
```json
["ค 1.1", "ค 2.1", "ค 4.1"]
```
เมื่อ save ระบบจะ cross-check กับ `curriculum_standards` table เพื่อ validate

### 10.4 ตาราง `learning_objectives` — เชื่อมผ่าน `curriculum_standards` JSON

```python
learning_objective = LearningObjective(
    curriculum_standards = ["ค 1.1"],         # standard_code จาก OBEC
    source_text = indicator_description,       # ดึงจาก indicators.indicator_description
    difficulty_level = bloom_level,            # map จาก indicator ด้วย AI
)
```

### 10.5 ตาราง `assessment_items` — ใช้ตรวจสอบครอบคลุมตัวชี้วัด

```python
assessment_item = AssessmentItem(
    curriculum_standards = ["ค 1.1"],          # ตัวชี้วัดที่ข้อสอบวัด
    assessed_skills = technical_keywords,       # จาก core_content.technical_keywords
    content_area = strand_name,
)
```

---

## 11. ตารางเดิมที่ต้องปรับ (Required Schema Changes)

### 11.1 เพิ่ม column ใน `curriculum_standards`

ตารางเดิมยังขาด field สำหรับรองรับความละเอียดของข้อมูล OBEC xlsx:

```sql
-- Migration: เพิ่ม column ใน curriculum_standards
ALTER TABLE curriculum_standards ADD COLUMN IF NOT EXISTS
    indicator_group_id      VARCHAR(50),       -- เช่น 'ป1_ค1.1_G01'
    core_content_summary    TEXT,              -- เนื้อหาแกนกลาง (concat)
    technical_keywords      TEXT,              -- คำศัพท์สำคัญ
    curriculum_year         INTEGER,           -- 2551 หรือ 2560
    grade_level_text        VARCHAR(10);       -- 'ป.1' - 'ม.6' (นอกจาก int)
```

### 11.2 เพิ่ม column ใน `academic_contexts`

```sql
ALTER TABLE academic_contexts ADD COLUMN IF NOT EXISTS
    obec_subject_area_th    VARCHAR(100),     -- ชื่อภาษาไทย เช่น 'คณิตศาสตร์'
    curriculum_year         INTEGER,           -- 2551 หรือ 2560
    grade_level_text        VARCHAR(10);       -- 'ป.4', 'ม.2' ฯลฯ
```

### 11.3 เพิ่ม `parse_obec_xlsx()` ใน `CurriculumImporter`

ไฟล์ `@c:\Users\admin\Downloads\Project\SRO_app_V2\backend\plugins\kru\curriculum_importer.py`
มี `parse_obec_csv()` แต่ **ยังไม่มี xlsx** → ต้องเพิ่ม method:

```python
def parse_obec_xlsx(self, file_path: str) -> List[Dict]:
    """Parse OBEC xlsx ที่ cleaned แล้ว (multi-sheet format)"""
    import openpyxl
    wb = openpyxl.load_workbook(file_path, read_only=True)
    standards = []
    
    # อ่าน indicators sheet (ตารางหลัก)
    ws_ind = wb['indicators']
    headers = [c.value for c in next(ws_ind.iter_rows(max_row=1))]
    
    # อ่าน core_content sheet
    ws_cc = wb['core_content']
    cc_headers = [c.value for c in next(ws_cc.iter_rows(max_row=1))]
    # Build lookup: indicator_group_id → core_content rows
    cc_lookup = {}
    for row in ws_cc.iter_rows(min_row=2, values_only=True):
        cc = dict(zip(cc_headers, row))
        gid = cc.get('indicator_group_id')
        if gid:
            cc_lookup.setdefault(gid, []).append(cc)
    
    for row in ws_ind.iter_rows(min_row=2, values_only=True):
        ind = dict(zip(headers, row))
        gid = ind.get('indicator_group_id')
        cc_rows = cc_lookup.get(gid, [{}])
        standards.append({
            'standard_code':  ind.get('standard_code', ''),
            'standard_name':  ind.get('indicator_description', ''),
            'standard_body':  'OBEC',
            'subject_area':   self._map_subject(ind.get('subject_area', '')),
            'grade_level':    self._parse_grade(ind.get('grade_level', '')),
            'strand':         ind.get('strand_name'),
            'substrand':      ind.get('strand_number'),
            'description':    ind.get('indicator_description'),
            'learning_expectations': [ind.get('indicator_description', '')],
            'performance_indicators': [c.get('core_content','') for c in cc_rows],
            # NEW fields
            'indicator_group_id':   gid,
            'technical_keywords':   cc_rows[0].get('technical_keywords') if cc_rows else None,
            'core_content_summary': ' | '.join(c.get('core_content','') for c in cc_rows if c.get('core_content')),
        })
    wb.close()
    return standards

def _parse_grade(self, grade_text: str) -> int:
    """แปลง 'ป.1' → 1, 'ม.6' → 12"""
    mapping = {
        'ป.1':1,'ป.2':2,'ป.3':3,'ป.4':4,'ป.5':5,'ป.6':6,
        'ม.1':7,'ม.2':8,'ม.3':9,'ม.4':10,'ม.5':11,'ม.6':12,
    }
    return mapping.get(str(grade_text).strip(), 0)
```

### 11.4 เพิ่ม endpoint ใน `curriculum/__init__.py`

ไฟล์ `@c:\Users\admin\Downloads\Project\SRO_app_V2\backend\app\api\v1\curriculum\__init__.py`
ต้องเพิ่ม endpoint รับ `.xlsx`:

```python
@router.post("/import/obec-xlsx")
async def import_obec_xlsx(
    file: UploadFile = File(...),
    current_user: User = Depends(require_role(['admin'])),
    db: AsyncSession = Depends(get_db)
):
    """Import OBEC standards from cleaned .xlsx (multi-sheet format)"""
    importer = CurriculumImporter(db)
    with tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx") as tmp:
        tmp.write(await file.read())
        tmp_path = tmp.name
    try:
        standards = importer.parse_obec_xlsx(tmp_path)
        standards = importer.validate_duplicate(standards)
        inserted = await importer.bulk_insert_to_db(standards)
        return {"status": "success", "inserted": inserted}
    finally:
        os.unlink(tmp_path)
```

---

## 12. การส่งข้อมูล OBEC เข้า AI (Prompt Enrichment)

### 12.1 ข้อมูลที่ส่งเข้า AI ในแต่ละ Use Case

#### กรณี 1: วิเคราะห์แผนการสอน (`learning_objective_extraction`)

Prompt ปัจจุบันใน `kru_prompt.txt` รับ `{text}` อย่างเดียว  
**ต้องเพิ่ม context block** จากข้อมูล OBEC:

```
[CONTEXT จากหลักสูตร OBEC]
- วิชา: {subject_area_th}  ชั้น: {grade_level_text}  ปีหลักสูตร: {curriculum_year}
- มาตรฐาน: {standard_code} — {standard_description}
- ตัวชี้วัดที่เกี่ยวข้อง:
  {indicator_1}
  {indicator_2}
  ...
- เนื้อหาแกนกลาง: {core_content_summary}
- คำศัพท์สำคัญ: {technical_keywords}
[END CONTEXT]

[เนื้อหาแผนการสอนที่ต้องวิเคราะห์]
{text}
```

**Field ที่ดึงมาจาก OBEC DB:**

| Field ใน Prompt | ดึงจากตาราง | เงื่อนไข Query |
|----------------|------------|--------------|
| `subject_area_th` | `subject_areas.name_th` | match `academic_context.subject_area` |
| `grade_level_text` | `indicators.grade_level` | match `academic_context.grade_level` |
| `standard_code` + `standard_description` | `standards` | match `subject_area + grade_level` |
| `indicator_N` (list) | `indicators.indicator_description` | match `standard_code + grade_level` |
| `core_content_summary` | `core_content.core_content` | join via `indicator_group_id` |
| `technical_keywords` | `core_content.technical_keywords` | join via `indicator_group_id` |
| `curriculum_year` | `subject_areas.curriculum_year` | |

#### กรณี 2: วิเคราะห์ข้อสอบ (`assessment_analysis`)

```
[CONTEXT: ตัวชี้วัดที่ข้อสอบควรวัด]
มาตรฐาน: {standard_code}
ตัวชี้วัด:
{all_indicators_for_grade_and_standard}

เนื้อหาแกนกลาง:
{core_content_list}

[ข้อสอบที่ต้องวิเคราะห์]
{exam_text}

วิเคราะห์ว่าข้อสอบนี้ครอบคลุมตัวชี้วัดใดบ้าง และยังขาดตัวชี้วัดใด
```

#### กรณี 3: ตรวจสอบ Curriculum Alignment (`curriculum_alignment`)

ใช้ endpoint `GET /curriculum/alignment/{lesson_plan_id}` ซึ่งเรียก `check_curriculum_alignment()` ใน  
`@c:\Users\admin\Downloads\Project\SRO_app_V2\backend\plugins\kru\analysis.py`  
→ **ต้องแก้ให้ดึง indicators จาก OBEC DB** แทนการ match กับ curriculum_standards เดิมเพียงอย่างเดียว

### 12.2 ข้อมูลที่ได้จาก AI กลับมาเก็บ

```
AI Output → parsing → save ลงตาราง:
  learning_objectives     ← bloom_taxonomy_level, curriculum_standards[], source_text
  assessment_items        ← curriculum_standards[], assessed_skills, question_text
  kru_sro_relationships   ← subject/relationship/object ที่สกัดได้
  ai_narrative_dataset    ← narrative_text สำหรับ ThaiLLM export
```

---

## 13. การแสดงผล UI เมื่อเลือกสาระ / ปีของเล่ม

### 13.1 Cascading Dropdown Flow

```
เลือก "กลุ่มสาระ" (subject_area)
    └─► แสดง "ปีหลักสูตร" (curriculum_year: 2551 / 2560)
         └─► แสดง "ชั้นปี" (grade_level: ป.1–ม.6)
              └─► แสดง "สาระ/Strand" (strand_name list)
                   └─► แสดง "มาตรฐาน" (standard_code list)
                        └─► แสดง "ตัวชี้วัด" (indicators table)
```

**API Endpoint ที่รองรับ:** `GET /kru/academic-contexts` (ปัจจุบัน)  
→ **ต้องเพิ่ม endpoint ใหม่:**

```
GET /curriculum/obec/subjects
    → list: [{code, name_th, curriculum_year}]

GET /curriculum/obec/subjects/{subject_code}/grades
    → list: [{grade_level, grade_text, indicator_count}]

GET /curriculum/obec/subjects/{subject_code}/grades/{grade}/indicators
    → list: [{standard_code, strand_name, indicator_description, indicator_group_id}]

GET /curriculum/obec/subjects/{subject_code}/grades/{grade}/core-content
    → list: [{main_topic, core_content, technical_keywords}]
```

### 13.2 Component ที่ควรแสดงในหน้า "สร้างแผนการสอน"

```
┌─────────────────────────────────────────────────────────┐
│  สร้างแผนการสอน                                          │
├─────────────────────────────────────────────────────────┤
│  กลุ่มสาระ: [คณิตศาสตร์ ▼]   ปีหลักสูตร: [2560 ▼]      │
│  ชั้นปี:    [ป.4 ▼]           ภาคเรียน:   [1/2568 ▼]    │
├─────────────────────────────────────────────────────────┤
│  📚 ตัวชี้วัดที่เกี่ยวข้อง (จากหลักสูตร OBEC)            │
│  ┌──────────────────────────────────────────────────┐   │
│  │ ✅ ค 1.1 — บอกจำนวน เปรียบเทียบ เรียงลำดับ ...  │   │
│  │ ✅ ค 2.1 — รู้จักรูปเรขาคณิตสองมิติ ...          │   │
│  │ ☐  ค 4.1 — แสดงวิธีหาคำตอบของโจทย์ปัญหา ...     │   │
│  └──────────────────────────────────────────────────┘   │
│  📝 เนื้อหาแกนกลาง: จำนวนนับ 1-10,000 | การคูณ ...      │
│  🔑 คำศัพท์สำคัญ: เศษส่วน, ทศนิยม, ความน่าจะเป็น        │
├─────────────────────────────────────────────────────────┤
│  [อัปโหลดแผนการสอน PDF/DOCX]   [วิเคราะห์ด้วย AI ▶]    │
└─────────────────────────────────────────────────────────┘
```

### 13.3 Component ที่ควรแสดงในหน้า "ตรวจสอบข้อสอบ"

```
┌─────────────────────────────────────────────────────────┐
│  ตรวจสอบความครอบคลุมข้อสอบ                              │
├─────────────────────────────────────────────────────────┤
│  วิชา: คณิตศาสตร์  ชั้น: ป.4  มาตรฐาน: ค 1.1           │
├───────────────┬─────────────────────────────────────────┤
│ ตัวชี้วัด    │ สถานะครอบคลุม                            │
├───────────────┼─────────────────────────────────────────┤
│ ข้อ 1        │ ✅ ครอบคลุม (confidence: 0.92)           │
│ ข้อ 2        │ ✅ ครอบคลุม (confidence: 0.85)           │
│ ข้อ 3        │ ⚠️  บางส่วน (confidence: 0.61)           │
│ ข้อ 4        │ ❌ ไม่พบข้อสอบที่วัด                     │
├───────────────┴─────────────────────────────────────────┤
│  📊 ครอบคลุม 3/4 ตัวชี้วัด (75%)                        │
│  💡 แนะนำ: เพิ่มข้อสอบที่วัด "ข้อ 4: เรียงลำดับ..."    │
└─────────────────────────────────────────────────────────┘
```

### 13.4 ตำแหน่งแสดงผลในระบบ (Page Mapping)

| หน้า | Component ที่เพิ่ม | ข้อมูล OBEC ที่ใช้ |
|-----|------------------|-----------------|
| `/projects/new` (สร้าง Project) | Subject + Year Selector | `subject_areas`, `curriculum_year` |
| `/kru/academic-contexts` | Cascading Dropdown | `strands`, `standards`, `grade_level` |
| `/kru/lesson-plans/new` | Indicator Checklist Panel | `indicators`, `core_content` |
| `/kru/lesson-plans/{id}/verify` | Alignment Badge ต่อตัวชี้วัด | `indicators`, `standards` |
| `/kru/assessment-items` | Coverage Dashboard | `indicators` ทุกข้อของชั้น |
| `/kru/learning-objectives` | Bloom Level + Standard Badge | `learner_quality`, `standards` |

---

## 14. การ JOIN ตาราง `indicators` ↔ `core_content` ด้วย `indicator_group_id`

### 14.1 ความสัมพันธ์จริงในข้อมูล (Many-to-Many via Group)

จากการตรวจสอบข้อมูลจริง พบว่า:

| วิชา | รูปแบบ `indicator_group_id` | ตัวอย่าง |
|-----|---------------------------|---------|
| คณิตศาสตร์ | `{ชั้น}_{รหัสมาตรฐาน}_G{nn}` | `ป1_ค1.1_G01` |
| วิทยาศาสตร์ | `{ชั้น}_{รหัสมาตรฐาน}_G{nn}` | `ป1_ว1.1_G01` |
| ภาษาไทย | `{ชั้น}_ไทย_{รหัสมาตรฐาน}_G{nn}` | `ป1_ไทย_ท1.1_G01` |
| สังคม/ศิลปะ ฯลฯ | รูปแบบคล้าย math/science | `ป1_ส1.1_G01` |

**Cardinality ที่พบ:**

```
1 indicator_group_id  →  MANY rows ใน indicators  (เช่น ป1_ค1.1_G01 มี 4 ตัวชี้วัด)
1 indicator_group_id  →  MANY rows ใน core_content (เช่น ป1_ค1.1_G01 มี 7 เนื้อหา)
```

> ⚠️ **Edge Case — ภาษาไทย:** บาง row ใน `core_content.indicator_group_id` มีค่าเป็น **comma-separated**  
> เช่น `'ป1_ไทย_ท2.1_G01,ป1_ไทย_ท2.1_G02'` → หมายความว่า 1 เนื้อหาใช้ร่วมกันหลาย group  
> ต้องจัดการแยกก่อน import (ดู section 14.4)

---

### 14.2 JOIN ด้วย SQL (สำหรับ PostgreSQL / SQLite)

#### กรณีปกติ: INNER JOIN ตรง (ใช้ได้กับทุกวิชายกเว้น thai บางแถว)

```sql
-- ดึงตัวชี้วัดพร้อมเนื้อหาแกนกลางทั้งหมด
SELECT
    i.subject_area,
    i.grade_level,
    i.standard_code,
    i.indicator_number,
    i.indicator_description,
    i.indicator_group_id,
    c.main_topic,
    c.core_content,
    c.technical_keywords,
    c.math_equations
FROM indicators i
INNER JOIN core_content c
    ON i.indicator_group_id = c.indicator_group_id
WHERE i.subject_area = 'คณิตศาสตร์'
  AND i.grade_level  = 'ป.4'
ORDER BY i.standard_code, i.indicator_number;
```

#### LEFT JOIN — รับประกันว่าได้ทุก indicator แม้ไม่มี core_content

```sql
-- ใช้เมื่อต้องการ indicator ทุกข้อแม้บางข้อยังไม่มี core_content map
SELECT
    i.standard_code,
    i.grade_level,
    i.indicator_description,
    COALESCE(c.main_topic,       '(ยังไม่มีเนื้อหา)')  AS main_topic,
    COALESCE(c.core_content,     '')                    AS core_content,
    COALESCE(c.technical_keywords, '')                  AS technical_keywords
FROM indicators i
LEFT JOIN core_content c
    ON i.indicator_group_id = c.indicator_group_id
WHERE i.subject_area = 'คณิตศาสตร์'
  AND i.grade_level  = 'ป.4';
```

#### Aggregated JOIN — รวม core_content ทุกแถวของ group เป็นแถวเดียว

```sql
-- ใช้เมื่อต้องการ 1 row ต่อ 1 indicator (ไม่ให้ row explode)
SELECT
    i.subject_area,
    i.grade_level,
    i.standard_code,
    i.indicator_description,
    i.indicator_group_id,
    STRING_AGG(c.core_content,     ' | ' ORDER BY c.rowid) AS core_content_all,
    STRING_AGG(c.main_topic,       ' | ' ORDER BY c.rowid) AS main_topics,
    STRING_AGG(c.technical_keywords, ', ' ORDER BY c.rowid) AS all_keywords
FROM indicators i
LEFT JOIN core_content c
    ON i.indicator_group_id = c.indicator_group_id
WHERE i.subject_area = 'คณิตศาสตร์'
GROUP BY i.id, i.subject_area, i.grade_level,
         i.standard_code, i.indicator_description, i.indicator_group_id
ORDER BY i.grade_level, i.standard_code;
```

> **หมายเหตุ SQLite:** ใช้ `GROUP_CONCAT(c.core_content, ' | ')` แทน `STRING_AGG`

---

### 14.3 JOIN ด้วย Python (pandas / SQLAlchemy)

#### pandas — ใช้ระหว่าง ETL จาก xlsx ก่อน import DB

```python
import pandas as pd
import openpyxl

def load_sheet(path: str, sheet: str) -> pd.DataFrame:
    wb = openpyxl.load_workbook(path, read_only=True)
    ws = wb[sheet]
    rows = ws.iter_rows(values_only=True)
    headers = next(rows)
    df = pd.DataFrame(rows, columns=headers)
    wb.close()
    return df

# โหลดทั้งสอง sheet
df_ind = load_sheet('math 2560_cleaned.xlsx', 'indicators')
df_cc  = load_sheet('math 2560_cleaned.xlsx', 'core_content')

# --- JOIN แบบ 1: แบบปกติ (one-to-many, rows จะ explode) ---
df_joined = df_ind.merge(
    df_cc,
    on='indicator_group_id',
    how='left',
    suffixes=('_ind', '_cc')
)
# ผลลัพธ์: ทุก indicator จับคู่กับทุก core_content ใน group เดียวกัน

# --- JOIN แบบ 2: Aggregate core_content ก่อน join (1 row ต่อ group) ---
cc_agg = df_cc.groupby('indicator_group_id').agg(
    main_topics       = ('main_topic',          lambda x: ' | '.join(x.dropna())),
    core_content_all  = ('core_content',         lambda x: ' | '.join(x.dropna())),
    technical_keywords= ('technical_keywords',   lambda x: ', '.join(x.dropna())),
    math_equations    = ('math_equations',        lambda x: ', '.join(x.dropna())),
).reset_index()

df_flat = df_ind.merge(cc_agg, on='indicator_group_id', how='left')
# ผลลัพธ์: 1 row ต่อ 1 indicator พร้อม core_content ครบในคอลัมน์เดียว

# --- Query เฉพาะวิชา/ชั้น ---
def get_indicators_with_content(df_flat, subject_area, grade_level):
    mask = (
        (df_flat['subject_area'] == subject_area) &
        (df_flat['grade_level']  == grade_level)
    )
    return df_flat[mask][[
        'standard_code', 'indicator_number', 'indicator_description',
        'indicator_group_id', 'main_topics', 'core_content_all', 'technical_keywords'
    ]]

result = get_indicators_with_content(df_flat, 'คณิตศาสตร์', 'ป.4')
```

#### SQLAlchemy ORM — ใช้ใน FastAPI service

```python
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

async def get_indicators_with_content(
    db: AsyncSession,
    subject_area: str,
    grade_level: str
):
    """JOIN indicators ↔ core_content แบบ aggregated"""
    
    # Subquery: aggregate core_content ต่อ indicator_group_id
    cc_agg = (
        select(
            CoreContent.indicator_group_id,
            func.string_agg(CoreContent.core_content, ' | ').label('core_content_all'),
            func.string_agg(CoreContent.technical_keywords, ', ').label('keywords'),
            func.string_agg(CoreContent.main_topic, ' | ').label('main_topics'),
        )
        .group_by(CoreContent.indicator_group_id)
        .subquery()
    )
    
    stmt = (
        select(
            Indicator.standard_code,
            Indicator.indicator_number,
            Indicator.indicator_description,
            Indicator.indicator_group_id,
            cc_agg.c.main_topics,
            cc_agg.c.core_content_all,
            cc_agg.c.keywords,
        )
        .outerjoin(cc_agg, Indicator.indicator_group_id == cc_agg.c.indicator_group_id)
        .where(
            Indicator.subject_area == subject_area,
            Indicator.grade_level  == grade_level,
        )
        .order_by(Indicator.standard_code, Indicator.indicator_number)
    )
    
    result = await db.execute(stmt)
    return result.mappings().all()
```

---

### 14.4 Edge Case: `indicator_group_id` แบบ Comma-Separated (ภาษาไทย)

พบใน `thai 2551_cleaned.xlsx` ที่ `core_content.indicator_group_id` มีค่าเช่น:
```
'ป1_ไทย_ท2.1_G01,ป1_ไทย_ท2.1_G02'
'ป1_ไทย_ท4.1_G01,ป1_ไทย_ท4.1_G02,ป1_ไทย_ท4.1_G03'
```

**วิธีจัดการใน ETL (ก่อน import):**

```python
def expand_comma_group_ids(df_cc: pd.DataFrame) -> pd.DataFrame:
    """
    แตก row ที่มี comma-separated indicator_group_id
    ออกเป็นหลาย row (1 row ต่อ 1 group_id)
    """
    df_cc = df_cc.copy()
    df_cc['indicator_group_id'] = df_cc['indicator_group_id'].astype(str)
    
    # แยก comma → list
    df_cc['_gid_list'] = df_cc['indicator_group_id'].str.split(',')
    
    # explode: 1 row per group_id
    df_expanded = df_cc.explode('_gid_list')
    df_expanded['indicator_group_id'] = df_expanded['_gid_list'].str.strip()
    df_expanded = df_expanded.drop(columns=['_gid_list'])
    
    return df_expanded.reset_index(drop=True)

# ใช้ก่อน JOIN และก่อน import ลง DB
df_cc_thai = load_sheet('thai 2551_cleaned.xlsx', 'core_content')
df_cc_thai = expand_comma_group_ids(df_cc_thai)
```

**ใน PostgreSQL (ถ้า import เข้าแล้วโดยไม่ expand):**

```sql
-- JOIN แบบ LIKE สำหรับ comma-separated (ช้ากว่า ควรหลีกเลี่ยง)
SELECT i.*, c.*
FROM indicators i
JOIN core_content c
  ON c.indicator_group_id = i.indicator_group_id          -- exact match
  OR c.indicator_group_id LIKE i.indicator_group_id || ',%'  -- starts with
  OR c.indicator_group_id LIKE '%,' || i.indicator_group_id  -- ends with
  OR c.indicator_group_id LIKE '%,' || i.indicator_group_id || ',%'; -- middle
```

> ✅ **แนะนำ:** ใช้ `expand_comma_group_ids()` ใน ETL ก่อน import เสมอ เพื่อให้ JOIN ตรงได้ทันที

---

### 14.5 Query สำเร็จรูปสำหรับระบบ SRO Kru

```sql
-- [Query 1] ดึงข้อมูลทั้งหมดสำหรับส่งเข้า AI Prompt
SELECT
    i.subject_area, i.grade_level, i.standard_code,
    i.indicator_description,
    STRING_AGG(DISTINCT c.main_topic,          E'\n') AS topics,
    STRING_AGG(DISTINCT c.core_content,        E'\n') AS content,
    STRING_AGG(DISTINCT c.technical_keywords,  ', ')  AS keywords,
    STRING_AGG(DISTINCT c.math_equations,      ', ')  AS equations
FROM indicators i
LEFT JOIN core_content c USING (indicator_group_id)
WHERE i.subject_area = $1 AND i.grade_level = $2
GROUP BY i.id, i.subject_area, i.grade_level,
         i.standard_code, i.indicator_description;

-- [Query 2] ตรวจสอบว่า curriculum_standards ใน lesson_plan ครอบคลุมตัวชี้วัดครบไหม
SELECT
    i.standard_code,
    i.indicator_description,
    CASE
        WHEN $lesson_standards::jsonb ? i.standard_code THEN 'covered'
        ELSE 'missing'
    END AS coverage_status
FROM indicators i
WHERE i.subject_area = $1 AND i.grade_level = $2
ORDER BY i.standard_code;

-- [Query 3] นับ indicator ที่ยังไม่มี core_content (QA check)
SELECT
    i.subject_area,
    i.grade_level,
    COUNT(*) FILTER (WHERE c.id IS NULL) AS missing_content,
    COUNT(*)                              AS total_indicators
FROM indicators i
LEFT JOIN core_content c USING (indicator_group_id)
GROUP BY i.subject_area, i.grade_level
ORDER BY i.subject_area, i.grade_level;
```

---

### 14.6 สรุป Checklist การ JOIN

| ขั้นตอน | วิธี | เหตุผล |
|--------|-----|-------|
| ✅ ก่อน import: expand comma group_id | `expand_comma_group_ids()` | thai มี multi-value |
| ✅ JOIN key หลัก | `ON i.indicator_group_id = c.indicator_group_id` | ทุกวิชา |
| ✅ ใช้ LEFT JOIN ไม่ใช่ INNER | รับประกัน indicator ที่ไม่มี content ก็ติดมาด้วย | QA |
| ✅ Aggregate ก่อน JOIN (หรือ GROUP BY หลัง) | ป้องกัน row explosion | 1 indicator → N content |
| ✅ Index บน `indicator_group_id` | เพิ่ม query speed | ~2,000+ rows |

---

## 15. ไฟล์ที่สร้างแล้ว (Implementation Status)

### 15.1 ETL Pipeline — `backend/scripts/obec_etl_processor.py`

**Path:** `@c:\Users\admin\Downloads\Project\SRO_app_V2\backend\scripts\obec_etl_processor.py`

#### ผลการรันจริง (ทดสอบสำเร็จ):

```
python backend/scripts/obec_etl_processor.py --obec-dir ./obec --db ./obec/obec_curriculum.db
```

| ตาราง | จำนวนแถว |
|-------|---------|
| `indicators` | **2,266** |
| `core_content` | **1,096** |
| `standards` | 69 |
| `learner_quality` | 83 |
| `curriculum_structure` | 110 |
| `assessment_governance` | 13 |
| `governance_glossary` | 12 |
| View `v_indicator_full` | ✅ สร้างแล้ว |

#### Logic ที่ implement แล้ว:

| Logic | Function | ผล |
|-------|---------|-----|
| Normalize `standard_code` (ไม่มีช่องว่าง, เลขฮินดูอารบิก) | `normalize_std_code()` | ✅ |
| Normalize `indicator_group_id` | `normalize_gid()` | ✅ |
| Explode comma-separated group_id (ภาษาไทย) | `expand_comma_gids()` | ✅ expanded: True |
| Bundle วิทยาศาสตร์ (`project_examples + data_sources + use_cases`) | `bundle_science_cols()` | ✅ |
| Skip `Sheet9` ของคณิตศาสตร์ | `SKIP_SHEETS = {"Sheet9"}` | ✅ SKIP logged |
| View `v_indicator_full` (Aggregated JOIN ด้วย `\|`) | `DDL_VIEW` | ✅ |

#### วิธีใช้ CLI:

```bash
# รันจาก root ของ project
python backend/scripts/obec_etl_processor.py

# กำหนด path เอง
python backend/scripts/obec_etl_processor.py \
  --obec-dir /path/to/obec \
  --db /path/to/output.db

# ทดสอบ view
sqlite3 obec/obec_curriculum.db \
  "SELECT subject_area, grade_level, standard_code, indicator_description,
          core_content_all, technical_keywords
   FROM v_indicator_full
   WHERE subject_area='คณิตศาสตร์' AND grade_level='ป.4'
   LIMIT 5;"
```

---

### 15.2 Frontend Pages — Next.js + Tailwind CSS

#### `curriculum-auditor/page.tsx`
**Path:** `@c:\Users\admin\Downloads\Project\SRO_app_V2\frontend\app\plugins\kru\curriculum-auditor\page.tsx`  
**Route:** `/plugins/kru/curriculum-auditor`

| Feature | รายละเอียด |
|---------|-----------|
| Filter bar | กลุ่มสาระ / ชั้นปี / ปีหลักสูตร / ค้นหาอิสระ |
| Stats row | จำนวนตัวชี้วัดทั้งหมด / มีเนื้อหา / % ความครบถ้วน |
| Progress bar | แสดง % coverage แบบ gradient |
| Standard card | Header แสดง standard_code + strand_name |
| Indicator row | Collapsible — แสดง main_topics, core_content, math_equations, keywords |
| Status icon | ✅ มีเนื้อหา / ⏰ รอ content |
| Keyword chips | Tag-style แสดง technical_keywords |

#### `exam-analyzer/page.tsx`
**Path:** `@c:\Users\admin\Downloads\Project\SRO_app_V2\frontend\app\plugins\kru\exam-analyzer\page.tsx`  
**Route:** `/plugins/kru/exam-analyzer`

| Feature | รายละเอียด |
|---------|-----------|
| Upload zone | รับ PDF / DOCX / TXT |
| Filter | กลุ่มสาระ / ชั้น / ปีหลักสูตร |
| Analyze button | เรียก API → `/kru/exam-analyze` (mock: 1.8s delay) |
| Summary cards | total / covered / partial / missing |
| Coverage bar | gradient violet-to-blue |
| AI suggestion | Collapsible panel พร้อม Sparkles icon |
| Filter chips | กรองตาราง: ทั้งหมด / ครอบคลุม / บางส่วน / ไม่พบ |
| Result table | indicator_number, description, matched_question, status badge, confidence bar |

#### `gradebook/page.tsx`
**Path:** `@c:\Users\admin\Downloads\Project\SRO_app_V2\frontend\app\plugins\kru\gradebook\page.tsx`  
**Route:** `/plugins/kru/gradebook`

| Feature | รายละเอียด |
|---------|-----------|
| Summary cards | จำนวนนักเรียน / ผ่านดีมาก / ต้องพัฒนา |
| Tab: ตารางคะแนน | Matrix table — นักเรียน × ตัวชี้วัด, สีตาม threshold |
| Tab: สรุปรายคน | Card per student + score grid ทุกตัวชี้วัด |
| Tab: สรุปตัวชี้วัด | Progress bar per indicator + ผ่าน N/M |
| Color coding | เขียว ≥80 / เหลือง 60–79 / แดง <60 / เทา = ไม่มีคะแนน |
| Filter | กรองตามมาตรฐาน (ค1.1 / ค2.1 / ทั้งหมด) |
| Sort | เรียงตามชื่อ หรือ คะแนนเฉลี่ย |
| Class avg row | แถวสุดท้ายของ matrix แสดงค่าเฉลี่ยทั้งห้อง |

---

### 15.3 เส้นทาง API ที่ต้องเพิ่มในอนาคต (Backend)

เพื่อแทนที่ mock data ในทั้ง 3 หน้า:

```
GET  /curriculum/obec/indicators?subject=คณิตศาสตร์&grade=ป.4&year=2560
     → rows จาก v_indicator_full

POST /kru/exam-analyze
     body: { file_content, subject, grade, curriculum_year }
     → { total_indicators, covered, partial, missing, indicators[], ai_suggestion }

GET  /kru/student-performances?course_id=...&indicator_numbers[]=ป.4/1
     → matrix: [{ student_id, name, scores: {indicator: score} }]
```
