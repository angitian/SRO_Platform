# KRU Plugin — Data Storage Reference

> **KRU** (Knowledge Reasoning Unit) คือ plugin สำหรับ domain การศึกษา  
> ทำหน้าที่ extract, store, และ reason ข้อมูลจากแผนการสอน (Lesson Plans)  
> โดยใช้ LLM + rule-based inference กับมาตรฐานหลักสูตรไทย (OBEC, MOE) และ international standards

---

## ภาพรวม Tables ที่ KRU สร้างและเก็บข้อมูล

```
schools
  └── teachers
  └── academic_contexts
        └── lesson_plans
              └── learning_objectives
              └── assessment_items
              └── student_performances
students
  └── student_performances
kru_sro_relationships
curriculum_standards
kru_metadata
```

---

## 1. `schools` — ข้อมูลโรงเรียน

| Column | Type | หมายเหตุ |
|---|---|---|
| `id` | UUID PK | |
| `name` | String(255) | ชื่อโรงเรียน (required) |
| `code` | String(50) UNIQUE | รหัสโรงเรียน (required) |
| `address` | Text | ที่อยู่ |
| `district` | String(100) | อำเภอ |
| `province` | String(100) | จังหวัด |
| `country` | String(100) | default = "Thailand" |
| `school_type` | String(50) | เช่น public, private, charter |
| `academic_levels` | JSON | ระดับชั้นที่เปิดสอน (list) |
| `contact_email` | String(255) | |
| `contact_phone` | String(50) | |
| `website` | String(255) | |
| `is_active` | Boolean | default = true |
| `created_at` / `updated_at` | DateTime | |

---

## 2. `teachers` — ข้อมูลครูผู้สอน

| Column | Type | หมายเหตุ |
|---|---|---|
| `id` | UUID PK | |
| `school_id` | UUID FK → schools | |
| `first_name` | String(100) | required |
| `last_name` | String(100) | required |
| `email` | String(255) UNIQUE | required |
| `employee_id` | String(50) UNIQUE | รหัสพนักงาน |
| `department` | String(100) | แผนก/กลุ่มสาระ |
| `subjects` | JSON | วิชาที่สอน (list of strings) |
| `academic_levels` | JSON | ระดับชั้นที่สอน (list) |
| `years_of_experience` | Integer | ประสบการณ์ (ปี) |
| `qualifications` | JSON | วุฒิการศึกษา/ใบประกอบวิชาชีพ (list) |
| `specialization` | String(255) | ความเชี่ยวชาญพิเศษ |
| `is_active` | Boolean | |

---

## 3. `academic_contexts` — บริบทการเรียนการสอน

| Column | Type | หมายเหตุ |
|---|---|---|
| `id` | UUID PK | |
| `school_id` | UUID FK → schools | |
| `name` | String(255) | ชื่อบริบท (required) |
| `academic_level` | Enum(AcademicLevel) | ระดับการศึกษา |
| `subject_area` | Enum(SubjectArea) | กลุ่มสาระวิชา |
| `grade_level` | Integer | ชั้นเรียน (1–12) |
| `semester` | String(20) | เช่น "1/2567" |
| `academic_year` | String(10) | เช่น "2567" |
| `curriculum_standards` | JSON | มาตรฐานหลักสูตรที่ใช้ (list) |
| `learning_hours` | Integer | จำนวนชั่วโมงเรียนรวม |
| `class_size` | Integer | จำนวนนักเรียน |
| `special_needs` | JSON | ความต้องการพิเศษ (list) |
| `language_of_instruction` | String(50) | default = "Thai" |

**Enum: `AcademicLevel`**
`kindergarten` · `primary` · `lower_secondary` · `upper_secondary` · `high_school` · `university`

**Enum: `SubjectArea`**
`mathematics` · `science` · `language_arts` · `social_studies` · `physical_education` · `arts` · `music` · `technology` · `foreign_language`

---

## 4. `lesson_plans` — แผนการสอน *(ตารางหลัก)*

| Column | Type | หมายเหตุ |
|---|---|---|
| `id` | UUID PK | |
| `school_id` | UUID FK → schools | |
| `teacher_id` | UUID FK → teachers | |
| `academic_context_id` | UUID FK → academic_contexts | |
| `title` | String(500) | ชื่อแผนการสอน (required) |
| `description` | Text | |
| `subject_area` | Enum(SubjectArea) | required |
| `academic_level` | Enum(AcademicLevel) | required |
| `grade_level` | Integer | ชั้นเรียน |
| `duration_minutes` | Integer | ระยะเวลา (นาที) required |
| `lesson_date` | DateTime | วันที่สอน |
| `unit_number` | Integer | หน่วยที่ |
| `unit_title` | String(255) | ชื่อหน่วย |
| `lesson_number` | Integer | บทที่ |
| `learning_objectives_text` | Text | วัตถุประสงค์ (raw text) |
| `teaching_materials` | JSON | สื่อการสอน (list) |
| `teaching_methods` | JSON | วิธีสอน (list) |
| `assessment_methods` | JSON | วิธีประเมิน (list) |
| `homework_assignment` | Text | การบ้าน |
| `differentiation_strategies` | JSON | กลยุทธ์สำหรับนักเรียนต่างระดับ (list) |
| `curriculum_standards` | JSON | มาตรฐานหลักสูตร (list) |
| `prerequisite_knowledge` | JSON | ความรู้พื้นฐานที่ต้องมี (list) |
| `vocabulary_terms` | JSON | คำศัพท์สำคัญ (list) |
| `resources_needed` | JSON | แหล่งเรียนรู้/อุปกรณ์ (list) |
| `safety_considerations` | Text | ข้อควรระวังด้านความปลอดภัย |
| `content_hash` | String(64) | hash ของเนื้อหา (duplicate detection) |
| `processing_status` | String(20) | `pending` · `processing` · `completed` · `failed` |
| `extraction_confidence` | Float | ความมั่นใจในการ extract (0–1) |
| `sro_extracted_at` | DateTime | เวลาที่ extract SRO สำเร็จ |

---

## 5. `learning_objectives` — วัตถุประสงค์การเรียนรู้

| Column | Type | หมายเหตุ |
|---|---|---|
| `id` | UUID PK | |
| `lesson_plan_id` | UUID FK → lesson_plans | required |
| `academic_context_id` | UUID FK → academic_contexts | |
| `title` | String(500) | required |
| `description` | Text | required |
| `bloom_taxonomy_level` | Enum(LearningOutcomeLevel) | ระดับ Bloom's Taxonomy required |
| `objective_type` | String(50) | knowledge · skill · attitude · competency |
| `cognitive_domain` | String(100) | พุทธิพิสัย |
| `psychomotor_domain` | String(100) | ทักษะพิสัย |
| `affective_domain` | String(100) | จิตพิสัย |
| `is_measurable` | Boolean | วัดผลได้หรือไม่ |
| `measurement_criteria` | JSON | เกณฑ์การวัด (list) |
| `success_indicators` | JSON | ตัวชี้วัดความสำเร็จ (list) |
| `assessment_methods` | JSON | วิธีประเมิน (list) |
| `curriculum_standards` | JSON | มาตรฐานที่เชื่อมโยง (list) |
| `prerequisite_objectives` | JSON | ID วัตถุประสงค์ก่อนหน้า (list) |
| `difficulty_level` | Integer | 1–5 |
| `estimated_time_minutes` | Integer | เวลาที่ใช้โดยประมาณ |
| `teaching_strategies` | JSON | กลยุทธ์การสอน (list) |
| `extraction_confidence` | Float | ความมั่นใจในการ extract (0–1) |
| `source_text` | Text | ข้อความต้นทางที่ extract มา |
| `position_in_lesson` | Integer | ลำดับใน lesson |

**Enum: `LearningOutcomeLevel`** (Bloom's Taxonomy)
`remember` · `understand` · `apply` · `analyze` · `evaluate` · `create`

---

## 6. `assessment_items` — รายการประเมิน

| Column | Type | หมายเหตุ |
|---|---|---|
| `id` | UUID PK | |
| `lesson_plan_id` | UUID FK → lesson_plans | |
| `teacher_id` | UUID FK → teachers | |
| `learning_objective_id` | UUID FK → learning_objectives | |
| `title` | String(500) | required |
| `description` | Text | |
| `assessment_type` | Enum(AssessmentType) | required |
| `instructions` | Text | คำสั่ง/วิธีทำ |
| `question_text` | Text | คำถาม |
| `question_type` | String(50) | multiple_choice · true_false · short_answer · essay · performance |
| `options` | JSON | ตัวเลือก (สำหรับ multiple choice) |
| `correct_answer` | Text | เฉลย |
| `scoring_rubric` | JSON | เกณฑ์การให้คะแนน |
| `max_points` | Float | คะแนนเต็ม (default = 1.0) |
| `difficulty_level` | Integer | 1–5 |
| `estimated_time_minutes` | Integer | |
| `cognitive_demand` | String(100) | Webb's Depth of Knowledge |
| `content_area` | String(100) | |
| `allows_multiple_attempts` | Boolean | |
| `time_limit_minutes` | Integer | |
| `randomize_options` | Boolean | |
| `requires_manual_grading` | Boolean | |
| `curriculum_standards` | JSON | มาตรฐานที่เชื่อมโยง (list) |
| `assessed_skills` | JSON | ทักษะที่วัด (list) |
| `extraction_confidence` | Float | |
| `source_text` | Text | |
| `position_in_lesson` | Integer | |

**Enum: `AssessmentType`**
`formative` · `summative` · `diagnostic` · `peer_assessment` · `self_assessment` · `performance_task`

---

## 7. `students` — ข้อมูลนักเรียน

| Column | Type | หมายเหตุ |
|---|---|---|
| `id` | UUID PK | |
| `school_id` | UUID FK → schools | |
| `student_id` | String(50) UNIQUE | รหัสนักเรียน |
| `first_name` / `last_name` | String(100) | required |
| `date_of_birth` | DateTime | |
| `gender` | String(10) | |
| `grade_level` | Integer | |
| `classroom` | String(20) | ห้องเรียน |
| `academic_level` | Enum(AcademicLevel) | |
| `enrollment_date` | DateTime | |
| `special_needs` | JSON | ความต้องการพิเศษ (list) |
| `language_background` | JSON | พื้นหลังภาษา |
| `learning_preferences` | JSON | รูปแบบการเรียนที่ถนัด |
| `parent_guardian_name` | String(255) | ชื่อผู้ปกครอง |
| `parent_guardian_phone` | String(50) | |
| `parent_guardian_email` | String(255) | |

---

## 8. `student_performances` — ผลการเรียนรู้นักเรียน

| Column | Type | หมายเหตุ |
|---|---|---|
| `id` | UUID PK | |
| `student_id` | UUID FK → students | required |
| `lesson_plan_id` | UUID FK → lesson_plans | |
| `assessment_item_id` | UUID FK → assessment_items | |
| `learning_objective_id` | UUID FK → learning_objectives | |
| `score` | Float | คะแนนที่ได้ |
| `max_score` | Float | คะแนนเต็ม |
| `percentage` | Float | เปอร์เซ็นต์ (0–100) |
| `performance_level` | Enum(PerformanceLevel) | ระดับผลการเรียน |
| `assessment_date` | DateTime | required |
| `time_taken_minutes` | Integer | เวลาที่ใช้ |
| `attempts` | Integer | ครั้งที่ทำ (default = 1) |
| `student_response` | Text | คำตอบของนักเรียน |
| `feedback` | Text | ผลป้อนกลับ |
| `teacher_comments` | Text | ความคิดเห็นครู |
| `strengths` | JSON | จุดแข็ง (list) |
| `weaknesses` | JSON | จุดที่ต้องปรับปรุง (list) |
| `improvement_suggestions` | JSON | ข้อเสนอแนะ (list) |
| `next_steps` | JSON | ขั้นตอนต่อไป (list) |
| `learning_conditions` | JSON | สภาพแวดล้อมการเรียน |
| `accommodations` | JSON | การปรับเพื่อนักเรียนพิเศษ (list) |
| `confidence_score` | Float | ความมั่นใจในการ extract (0–1) |
| `auto_graded` | Boolean | ให้คะแนนอัตโนมัติหรือไม่ |
| `manual_review_required` | Boolean | ต้องตรวจด้วยมือหรือไม่ |

**Enum: `PerformanceLevel`**
`excellent` · `good` · `satisfactory` · `needs_improvement` · `unsatisfactory`

---

## 9. `kru_sro_relationships` — ความสัมพันธ์ SRO ของ KRU

ตารางนี้เก็บ **SRO relationships** ที่ extract ออกมาจาก lesson plan content โดย LLM

| Column | Type | หมายเหตุ |
|---|---|---|
| `id` | UUID PK | |
| `source_entity_type` | String(50) | เช่น `lesson_plan` · `objective` · `assessment` · `student` |
| `source_entity_id` | UUID | ID ของ entity ต้นทาง |
| `target_entity_type` | String(50) | entity ปลายทาง |
| `target_entity_id` | UUID | ID ของ entity ปลายทาง |
| `relationship_type` | String(100) | ประเภทความสัมพันธ์ (ดูด้านล่าง) |
| `relationship_strength` | Float | ความแน่นของความสัมพันธ์ (0–1) |
| `academic_context_id` | UUID FK → academic_contexts | |
| `subject_area` | Enum(SubjectArea) | |
| `academic_level` | Enum(AcademicLevel) | |
| `extraction_method` | String(50) | วิธีที่ใช้ extract |
| `confidence_score` | Float | ความมั่นใจ (0–1) |
| `source_evidence` | Text | ข้อความหลักฐานสนับสนุน |

**Relationship types ที่ KRU extract:**
- `teaches` — กิจกรรมการสอน → วัตถุประสงค์
- `assesses` — การประเมิน → วัตถุประสงค์
- `requires` — วัตถุประสงค์ → ความรู้พื้นฐาน
- `builds_on` — กิจกรรม → ความรู้ก่อนหน้า
- `supports` — แหล่งเรียนรู้ → การเรียนรู้
- `demonstrates` — นักเรียน → ความสามารถ

---

## 10. `curriculum_standards` — มาตรฐานหลักสูตร

| Column | Type | หมายเหตุ |
|---|---|---|
| `id` | UUID PK | |
| `standard_code` | String(50) UNIQUE | รหัสมาตรฐาน |
| `standard_name` | String(500) | ชื่อมาตรฐาน |
| `description` | Text | |
| `standard_body` | String(100) | เช่น `OBEC` · `MOE` · `Common Core` |
| `subject_area` | Enum(SubjectArea) | |
| `academic_level` | Enum(AcademicLevel) | |
| `grade_level` | Integer | |
| `strand` | String(100) | สายการเรียนรู้ |
| `substrand` | String(100) | สาขาย่อย |
| `standard_category` | String(100) | หมวดหมู่ |
| `learning_expectations` | JSON | ความคาดหวังการเรียนรู้ |
| `performance_indicators` | JSON | ตัวชี้วัด |
| `assessment_criteria` | JSON | เกณฑ์การวัดประเมิน |
| `effective_date` | DateTime | วันเริ่มใช้ |
| `expiry_date` | DateTime | วันหมดอายุ |

---

## 11. `kru_metadata` — Metadata ของ Plugin

| Column | Type | หมายเหตุ |
|---|---|---|
| `id` | UUID PK | |
| `key` | String(100) | ชื่อ key |
| `value` | JSON | ค่า (JSON format) |
| `description` | Text | |
| `category` | String(50) | หมวดหมู่ |

---

## การทำงานของ KRU Extraction Pipeline

```
Document Upload (lesson plan PDF/text)
        │
        ▼
  KRU Plugin receives document
        │
        ▼
  ┌─────────────────────────────────┐
  │  LLM Extraction (Thai/English)  │
  │  ├── Learning Objectives        │  → learning_objectives
  │  ├── Assessment Items           │  → assessment_items
  │  ├── Performance Indicators     │  → student_performances
  │  └── SRO Relationships         │  → kru_sro_relationships
  └─────────────────────────────────┘
        │
        ▼
  Curriculum Alignment Check
  (เทียบกับ curriculum_standards: OBEC, MOE)
        │
        ▼
  Store results + update lesson_plans.processing_status = "completed"
```

---

## Prompt Types ที่ KRU ใช้กับ LLM

| Prompt | ภาษา | หน้าที่ |
|---|---|---|
| `learning_objective_extraction` | TH / EN | extract วัตถุประสงค์ + Bloom's level + confidence |
| `assessment_analysis` | TH / EN | วิเคราะห์ประเภท/ระดับ/ความสอดคล้องการประเมิน |
| `educational_relationship` | TH / EN | ระบุความสัมพันธ์ teaches/assesses/requires/builds_on/supports |
| `curriculum_alignment` | TH / EN | วิเคราะห์ความสอดคล้องกับหลักสูตร (คะแนน 0–1) |
| `performance_analysis` | TH / EN | วิเคราะห์ผลการเรียน จุดแข็ง/ปรับปรุง/แนวโน้ม |
| `content_validation` | TH / EN | ตรวจสอบคุณภาพเนื้อหาแผนการสอน |
| `sro_relationship_mapping` | TH / EN | map ความสัมพันธ์ระหว่าง SRO entities |

---

## ไฟล์ที่เกี่ยวข้อง

| ไฟล์ | หน้าที่ |
|---|---|
| `backend/plugins/kru/models.py` | SQLAlchemy models + Enums ทั้งหมด |
| `backend/plugins/kru/schemas.py` | Pydantic schemas สำหรับ validate/serialize |
| `backend/plugins/kru/prompts.py` | LLM prompt templates (TH/EN) |
| `backend/plugins/kru/kru_plugin.py` | Plugin core + extraction pipeline |
| `backend/plugins/kru/sro_extractor.py` | SRO extraction logic |
| `backend/plugins/kru/assessment_analyzer.py` | Assessment analysis |
| `backend/plugins/kru/lesson_plan_parser.py` | Lesson plan parsing |
| `backend/plugins/kru/performance_tracker.py` | Performance tracking |
| `backend/plugins/kru/analytics_engine.py` | Analytics & reporting |
| `config/plugins/kru_plugin.yaml` | Plugin configuration |
