# 📐 KRU Analytics Dashboard — Master Design Blueprint

> **เอกสารนี้คือพิมพ์เขียวเทคนิคฉบับสมบูรณ์** สำหรับทีมพัฒนาสร้าง Dashboard วิเคราะห์ข้อมูลการศึกษาจาก KRU Plugin  
> หลอมรวม: `KRU_PLUGIN_DATA_STORAGE.md` × **Multidimensional AI Analytics Blueprint (3-Tab Layout)**  
> ผู้จัดทำ: วิเคราะห์โดย Windsurf AI — พฤษภาคม 2568

---

## 🗺️ ภาพรวมสถาปัตยกรรม (System Overview)

```
┌─────────────────────────────────────────────────────────────────────┐
│                    KRU ANALYTICS DASHBOARD                          │
│  ┌───────────────┐  ┌───────────────────┐  ┌────────────────────┐  │
│  │   Tab 1 🏛️    │  │     Tab 2 🏫      │  │     Tab 3 📈       │  │
│  │  Classroom &  │  │  Grade-Level      │  │  Longitudinal &    │  │
│  │  Student Hub  │  │  Benchmarks       │  │  Cross-Subject     │  │
│  └───────┬───────┘  └────────┬──────────┘  └────────┬───────────┘  │
└──────────┼────────────────── ┼─────────────────────  ┼─────────────┘
           │                   │                        │
           ▼                   ▼                        ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      KRU Analytics API Layer                        │
│  /api/analytics/classroom/*  /api/analytics/grade/*  /api/trends/* │
└──────────────────────────────┬──────────────────────────────────────┘
                               │
           ┌───────────────────┼───────────────────────┐
           ▼                   ▼                        ▼
    student_performances  learning_objectives    academic_contexts
    assessment_items      lesson_plans           curriculum_standards
    students              kru_sro_relationships  kru_metadata
```

---

## 🔗 การแมปตาราง → Dashboard (Data-to-UI Mapping Matrix)

| Dashboard Component | Primary Tables | Key Columns | Aggregation |
|---|---|---|---|
| Bloom's Heatmap | `learning_objectives` × `student_performances` × `assessment_items` | `bloom_taxonomy_level`, `percentage` | GROUP BY bloom_level × assessment_title |
| Risk Cohort Cards | `students` × `student_performances` | `percentage`, `performance_level` | AVG per student → threshold |
| Individual Diagnostics | `student_performances` | `strengths`, `weaknesses`, `improvement_suggestions`, `teacher_comments` | Flatten JSON arrays |
| Objective Mastery Rate | `learning_objectives` × `student_performances` | `success_indicators`, `percentage` | pass_count / total per objective |
| Cross-Class Bar Chart | `students` × `student_performances` × `lesson_plans` | `classroom`, `percentage` | AVG + STDDEV GROUP BY classroom |
| Curriculum Alignment | `lesson_plans` × `curriculum_standards` × `kru_sro_relationships` | `extraction_confidence`, `confidence_score` | AVG confidence per unit |
| Hake's Gain Index | `assessment_items` × `student_performances` | `assessment_type=diagnostic/summative`, `percentage` | (post−pre)/(100−pre) |
| Longitudinal Line Chart | `academic_contexts` × `student_performances` | `semester`, `academic_year`, `percentage` | AVG per semester/year |
| Cross-Subject Compare | `lesson_plans` × `student_performances` | `subject_area`, `percentage` | AVG per SubjectArea Enum |

---

## 🏛️ Tab 1: Classroom & Student Insights Hub

### ตัวกรอง (Filter Bar)

```
[วิชา ▼] [ห้องเรียน ▼] [ข้อสอบ: ☐ ทุกชุด | ☑ เลือกเฉพาะ ▼] [เทอม ▼]
```

- **วิชา** → `lesson_plans.subject_area` (Enum: SubjectArea)
- **ห้องเรียน** → `students.classroom`
- **ข้อสอบ** → `lesson_plans.id` + `lesson_plans.title` (multi-select checkbox)
- **เทอม** → `academic_contexts.semester` + `academic_contexts.academic_year`

---

### ครึ่งบน: Classroom Overview

#### 1.1 Bar Chart — Score Distribution

**Data Query:**
```sql
SELECT
  s.student_id         AS student_code,        -- STD-001 format (anonymized)
  AVG(sp.percentage)   AS avg_score,
  sp.performance_level AS grade_band
FROM students s
JOIN student_performances sp ON s.id = sp.student_id
JOIN lesson_plans lp          ON sp.lesson_plan_id = lp.id
WHERE s.classroom          = :classroom
  AND lp.subject_area       = :subject_area
  AND (:lesson_plan_ids IS NULL OR lp.id = ANY(:lesson_plan_ids))
  AND lp.academic_context_id IN (
      SELECT id FROM academic_contexts
      WHERE semester = :semester AND academic_year = :academic_year
  )
GROUP BY s.student_id, sp.performance_level
ORDER BY avg_score DESC;
```

**Frontend Component:**
```typescript
interface ClassroomBarChartProps {
  data: {
    studentCode: string;       // "STD-001"
    avgScore: number;          // 0-100
    gradeBand: PerformanceLevel; // excellent | good | satisfactory | needs_improvement | unsatisfactory
  }[];
  classAverage: number;
  standardDeviation: number;
}
```

**Chart.js Config:**
- Type: `bar`
- X-axis: `studentCode` (익명)
- Y-axis: `avgScore` (0–100)
- Bar color map:
  - `excellent` → `#22c55e` (green-500)
  - `good` → `#84cc16` (lime-500)
  - `satisfactory` → `#eab308` (yellow-500)
  - `needs_improvement` → `#f97316` (orange-500)
  - `unsatisfactory` → `#ef4444` (red-500)
- Reference line: class average (dashed, `#6366f1`)

---

#### 1.2 Heatmap Matrix — Bloom's Taxonomy × Assessment Items

**Data Query:**
```sql
SELECT
  lp.title                  AS assessment_title,
  lp.id                     AS lesson_plan_id,
  lo.bloom_taxonomy_level   AS bloom_level,
  COUNT(sp.id)              AS total_students,
  AVG(sp.percentage)        AS avg_score,
  ROUND(
    SUM(CASE WHEN sp.percentage >= 60 THEN 1 ELSE 0 END)::numeric
    / NULLIF(COUNT(sp.id), 0) * 100, 1
  )                         AS pass_rate
FROM student_performances sp
JOIN assessment_items   ai  ON sp.assessment_item_id      = ai.id
JOIN learning_objectives lo ON ai.learning_objective_id   = lo.id
JOIN lesson_plans        lp ON sp.lesson_plan_id          = lp.id
JOIN students             s ON sp.student_id              = s.id
WHERE s.classroom    = :classroom
  AND lp.subject_area = :subject_area
GROUP BY lp.title, lp.id, lo.bloom_taxonomy_level
ORDER BY lp.title, lo.bloom_taxonomy_level;
```

**Heatmap Cell Color Scale:**
| pass_rate | สี | ความหมาย |
|---|---|---|
| ≥ 80% | `#14532d` (dark green) | บรรลุเป้าหมายดีเยี่ยม |
| 60–79% | `#86efac` (light green) | ผ่านเกณฑ์ |
| 40–59% | `#fef08a` (yellow) | ต้องเฝ้าระวัง |
| 20–39% | `#fca5a5` (light red) | ต้องให้ความช่วยเหลือ |
| < 20% | `#991b1b` (dark red) | วิกฤต |

**Matrix Layout:**
```
Rows    → Assessment Items (lesson_plans.title) — เลื่อนได้ถ้ามีหลายชุด
Columns → Bloom's Levels [จำ | เข้าใจ | ประยุกต์ | วิเคราะห์ | ประเมินค่า | สร้างสรรค์]
Cell    → pass_rate % + สีพื้นหลัง
```

**Frontend Component:**
```typescript
interface HeatmapCell {
  assessmentTitle: string;
  bloomLevel: 'remember' | 'understand' | 'apply' | 'analyze' | 'evaluate' | 'create';
  passRate: number;       // 0-100
  avgScore: number;
  totalStudents: number;
}
type HeatmapData = HeatmapCell[];
```

---

#### 1.3 AI Class Summary Note (Editable)

**Data Source:**
- AI-generated text จาก `kru_metadata` (key: `class_summary_<classroom>_<context_id>`)
- หรือ synthesize realtime จาก aggregate stats + LLM prompt

**UI Behavior:**
- Default: แสดงข้อความ AI ใน `<div>` read-only
- เมื่อคลิก "✏️ แก้ไข" → เปลี่ยนเป็น `<textarea>` editable
- กด "💾 บันทึก" → PATCH `/api/analytics/classroom/summary` → บันทึกลง `kru_metadata`
- กด "✕ ยกเลิก" → คืนค่าเดิม

**API:**
```
GET  /api/analytics/classroom/{classroom}/summary?context_id=
PATCH /api/analytics/classroom/{classroom}/summary
Body: { "summary_text": "...", "context_id": "uuid" }
```

---

### ครึ่งล่าง: Individual Student Diagnostics

#### 1.4 Split-Screen Accordion — Student List × Diagnostic Detail

**Student List Panel (ฝั่งซ้าย):**
```sql
SELECT
  s.student_id      AS code,          -- STD-001 (แสดงแทนชื่อจริง)
  AVG(sp.percentage) AS avg_score,
  CASE
    WHEN AVG(sp.percentage) >= 75 THEN 'green'
    WHEN AVG(sp.percentage) >= 50 THEN 'yellow'
    ELSE 'red'
  END               AS risk_level
FROM students s
JOIN student_performances sp ON s.id = sp.student_id
JOIN lesson_plans lp ON sp.lesson_plan_id = lp.id
WHERE s.classroom = :classroom
  AND lp.subject_area = :subject_area
GROUP BY s.id, s.student_id
ORDER BY avg_score ASC;   -- เรียงจากเสี่ยงมากที่สุด
```

**Risk Badge:**
- 🔴 `red` → `avg_score < 50` (needs urgent intervention)
- 🟡 `yellow` → `50 ≤ avg_score < 75` (monitor)
- 🟢 `green` → `avg_score ≥ 75` (on track)

**Diagnostic Detail Panel (ฝั่งขวา — เมื่อกดเลือกนักเรียน):**
```sql
SELECT
  sp.percentage,
  sp.performance_level,
  sp.strengths,              -- JSON array → bullet list
  sp.weaknesses,             -- JSON array → bullet list
  sp.improvement_suggestions,-- JSON array → numbered list
  sp.next_steps,             -- JSON array → action items
  sp.teacher_comments,       -- editable field
  sp.feedback,               -- AI feedback text
  ai.title                   AS assessment_name,
  lo.bloom_taxonomy_level,
  lo.title                   AS objective_title,
  sp.assessment_date
FROM student_performances sp
JOIN assessment_items    ai ON sp.assessment_item_id    = ai.id
JOIN learning_objectives lo ON sp.learning_objective_id = lo.id
JOIN students             s ON sp.student_id            = s.id
WHERE s.student_id = :student_id
  AND sp.lesson_plan_id = ANY(:lesson_plan_ids)
ORDER BY sp.assessment_date DESC;
```

**Frontend Component:**
```typescript
interface StudentDiagnosticPanel {
  studentCode: string;
  riskLevel: 'red' | 'yellow' | 'green';
  avgScore: number;
  strengths: string[];
  weaknesses: string[];
  improvementSuggestions: string[];
  nextSteps: string[];
  teacherComments: string;       // editable
  assessmentBreakdown: {
    assessmentName: string;
    bloomLevel: string;
    objectiveTitle: string;
    score: number;
    date: string;
  }[];
}
```

#### 1.5 Teacher's Note + Export

- `student_performances.teacher_comments` → `<textarea>` editable per student
- **บันทึก:** PATCH `/api/student-performances/{id}/teacher-comments`
- **Export PDF:** POST `/api/reports/student/{student_id}/pdf`
  - รวม: diagnostic data + teacher_comments + assessment breakdown
  - ใช้ `@react-pdf/renderer` หรือ `puppeteer` server-side

---

## 🏫 Tab 2: Grade-Level Benchmarks

### ตัวกรอง (Filter Bar)

```
[วิชา ▼] [ระดับชั้น ▼: ม.1 / ม.2 / ...] [เทอม ▼]
→ ดึงทุกห้องในระดับชั้นอัตโนมัติ (ไม่ต้องเลือกห้อง)
```

- **วิชา** → `lesson_plans.subject_area`
- **ระดับชั้น** → `lesson_plans.grade_level` (1–12)
- ระบบ auto-join ทุก `students.classroom` ใน grade_level นั้น

---

#### 2.1 Multi-Bar Comparison Chart — Mean & SD per Classroom

**Data Query:**
```sql
SELECT
  s.classroom,
  COUNT(DISTINCT s.id)              AS student_count,
  ROUND(AVG(sp.percentage)::numeric, 2)    AS mean_score,
  ROUND(STDDEV(sp.percentage)::numeric, 2) AS std_dev,
  ROUND(MIN(sp.percentage)::numeric, 2)    AS min_score,
  ROUND(MAX(sp.percentage)::numeric, 2)    AS max_score,
  ROUND(PERCENTILE_CONT(0.5) WITHIN GROUP
        (ORDER BY sp.percentage)::numeric, 2) AS median_score
FROM students s
JOIN student_performances sp ON s.id = sp.student_id
JOIN lesson_plans         lp ON sp.lesson_plan_id = lp.id
WHERE lp.grade_level  = :grade_level
  AND lp.subject_area  = :subject_area
  AND lp.academic_context_id IN (
      SELECT id FROM academic_contexts
      WHERE semester = :semester AND academic_year = :academic_year
  )
GROUP BY s.classroom
ORDER BY mean_score DESC;
```

**Chart.js Config:**
- Type: `bar` (grouped)
- X-axis: `classroom` ("ม.1/1", "ม.1/2", "ม.1/3")
- Y-axis: คะแนน (0–100)
- Dataset 1: Mean Score (solid fill)
- Dataset 2: SD range (เส้น error bar หรือ scatter overlay)
- Dataset 3: Median (เส้น horizontal marker)
- สีแยกตาม classroom code (palette: `#6366f1`, `#06b6d4`, `#10b981`, `#f59e0b`, ...)

---

#### 2.2 Curriculum Alignment Score per Classroom

**Data Source:**
```sql
SELECT
  s.classroom,
  AVG(lp.extraction_confidence) AS avg_plan_quality,
  AVG(ksr.confidence_score)     AS avg_alignment_score,
  COUNT(DISTINCT lp.id)         AS total_lesson_plans
FROM lesson_plans lp
JOIN kru_sro_relationships ksr ON ksr.source_entity_id = lp.id
    AND ksr.source_entity_type = 'lesson_plan'
JOIN academic_contexts ac ON lp.academic_context_id = ac.id
-- Join ผ่าน academic_context เพื่อหา classroom
JOIN students s ON s.grade_level = lp.grade_level
    AND ac.school_id = s.school_id
WHERE lp.grade_level  = :grade_level
  AND lp.subject_area  = :subject_area
  AND ac.semester      = :semester
GROUP BY s.classroom;
```

**Alignment Score Interpretation:**
| Score Range | สัญลักษณ์ | ความหมาย |
|---|---|---|
| 0.85–1.00 | ✅ | สอดคล้องดีเยี่ยม |
| 0.70–0.84 | 🟡 | สอดคล้องพอใช้ |
| 0.50–0.69 | ⚠️ | ต้องปรับปรุง |
| < 0.50 | 🚨 | หลุดกรอบหลักสูตรอย่างมีนัย |

---

#### 2.3 Curriculum Discrepancy Alert Box

**Logic:**
1. ดึง `lesson_plans` ทั้งหมดในสายชั้น
2. เปรียบเทียบ `lesson_plans.curriculum_standards` (JSON) กับ `curriculum_standards` table
3. หาจำนวน objectives ที่ไม่มี matching `curriculum_standards` record
4. ระบุ `unit_number` ที่มี gap สูงสุด

**AI Alert Template:**
```
⚠️ พบความเสี่ยงด้านหลักสูตร — ระดับชั้น ม.{grade_level} วิชา {subject_area}
- หน่วยที่ {top_gap_unit}: มีวัตถุประสงค์ {gap_count} ข้อที่ไม่สอดคล้องกับมาตรฐาน OBEC
- ห้อง {most_misaligned_classroom}: Alignment Score = {score} (ต่ำสุดในสายชั้น)
- ข้อแนะนำ: ทบทวนแผนการสอนหน่วยที่ {top_gap_unit} ของห้อง {classroom}
```

---

#### 2.4 Red Zone Aggregation

```sql
SELECT
  s.classroom,
  COUNT(DISTINCT s.id)                                              AS total_students,
  COUNT(DISTINCT CASE WHEN avg_scores.avg_pct < 50 THEN s.id END)  AS red_zone_count,
  COUNT(DISTINCT CASE WHEN avg_scores.avg_pct < 75
                       AND avg_scores.avg_pct >= 50 THEN s.id END) AS yellow_zone_count,
  COUNT(DISTINCT CASE WHEN avg_scores.avg_pct >= 75 THEN s.id END) AS green_zone_count
FROM students s
JOIN (
  SELECT sp.student_id, AVG(sp.percentage) AS avg_pct
  FROM student_performances sp
  JOIN lesson_plans lp ON sp.lesson_plan_id = lp.id
  WHERE lp.grade_level = :grade_level AND lp.subject_area = :subject_area
  GROUP BY sp.student_id
) avg_scores ON s.id = avg_scores.student_id
WHERE s.grade_level = :grade_level
GROUP BY s.classroom;
```

---

#### 2.5 Grade-Level Policy Note (Editable)

- เก็บใน `kru_metadata` key: `grade_policy_note_<grade_level>_<subject_area>_<semester>`
- เปิดสิทธิ์: role `head_teacher` หรือ `department_head`
- Export: POST `/api/reports/grade/{grade_level}/pdf` → เล่มรายงานสายชั้นส่งผู้บริหาร

---

## 📈 Tab 3: Longitudinal & Cross-Subject Trends

### ตัวกรอง (Filter Bar)

```
[วิชา: ☑ Multi-select ▼] [ระดับชั้น ▼] [ปีการศึกษา: ☑ Multi-select ▼] [เทอม ▼]
```

---

#### 3.1 Hake's Normalized Gain Index

**สูตร:**
```
Hake's g = (post_score − pre_score) / (100 − pre_score)
```
- g > 0.7 → High Gain 🟢
- 0.3 ≤ g ≤ 0.7 → Medium Gain 🟡
- g < 0.3 → Low Gain 🔴

**Data Query:**
```sql
SELECT
  s.classroom,
  lp.subject_area,
  ac.semester,
  ac.academic_year,
  AVG(sp_pre.percentage)  AS avg_pre_score,
  AVG(sp_post.percentage) AS avg_post_score,
  AVG(
    (sp_post.percentage - sp_pre.percentage)
    / NULLIF(100 - sp_pre.percentage, 0)
  )                       AS hake_gain_index
FROM students s
JOIN student_performances sp_pre  ON s.id = sp_pre.student_id
JOIN assessment_items     ai_pre  ON sp_pre.assessment_item_id = ai_pre.id
    AND ai_pre.assessment_type = 'diagnostic'
JOIN student_performances sp_post ON s.id = sp_post.student_id
    AND sp_pre.lesson_plan_id = sp_post.lesson_plan_id
JOIN assessment_items     ai_post ON sp_post.assessment_item_id = ai_post.id
    AND ai_post.assessment_type = 'summative'
JOIN lesson_plans         lp      ON sp_pre.lesson_plan_id = lp.id
JOIN academic_contexts    ac      ON lp.academic_context_id = ac.id
WHERE lp.grade_level = :grade_level
  AND (:subject_areas IS NULL OR lp.subject_area = ANY(:subject_areas))
  AND ac.academic_year = ANY(:academic_years)
GROUP BY s.classroom, lp.subject_area, ac.semester, ac.academic_year
ORDER BY ac.academic_year, ac.semester;
```

---

#### 3.2 Longitudinal Line Chart — Avg Score Over Time

**Data Query:**
```sql
SELECT
  ac.academic_year,
  ac.semester,
  lp.subject_area,
  lp.grade_level,
  ROUND(AVG(sp.percentage)::numeric, 2) AS avg_score,
  COUNT(DISTINCT s.id)                  AS student_count,
  ROUND(STDDEV(sp.percentage)::numeric, 2) AS score_stddev
FROM student_performances sp
JOIN students          s  ON sp.student_id       = s.id
JOIN lesson_plans      lp ON sp.lesson_plan_id   = lp.id
JOIN academic_contexts ac ON lp.academic_context_id = ac.id
WHERE lp.grade_level = :grade_level
  AND (:subject_areas IS NULL OR lp.subject_area = ANY(:subject_areas))
  AND ac.academic_year = ANY(:academic_years)
GROUP BY ac.academic_year, ac.semester, lp.subject_area, lp.grade_level
ORDER BY ac.academic_year, ac.semester;
```

**Chart.js Config:**
- Type: `line` (spline: `tension: 0.4`)
- X-axis: `"1/2565"`, `"2/2565"`, `"1/2566"`, `"2/2566"`, ...
- Y-axis: avg_score (0–100)
- Dataset per `subject_area` (แยกสีตาม SubjectArea Enum)
- Tooltip: แสดง avg_score + stddev + student_count
- Reference band: เส้น 75% (passing threshold)

---

#### 3.3 Cross-Subject Benchmarking Bar Chart

```sql
SELECT
  lp.subject_area,
  ROUND(AVG(sp.percentage)::numeric, 2)    AS mean_score,
  ROUND(STDDEV(sp.percentage)::numeric, 2) AS std_dev,
  COUNT(DISTINCT s.id)                     AS total_students,
  SUM(CASE WHEN sp.percentage >= 75 THEN 1 ELSE 0 END) AS pass_count,
  ROUND(
    SUM(CASE WHEN sp.percentage >= 75 THEN 1 ELSE 0 END)::numeric
    / NULLIF(COUNT(sp.id), 0) * 100, 1
  ) AS pass_rate
FROM student_performances sp
JOIN students          s  ON sp.student_id       = s.id
JOIN lesson_plans      lp ON sp.lesson_plan_id   = lp.id
JOIN academic_contexts ac ON lp.academic_context_id = ac.id
WHERE lp.grade_level       = :grade_level
  AND ac.academic_year = ANY(:academic_years)
GROUP BY lp.subject_area
ORDER BY mean_score DESC;
```

**Chart Type:** Horizontal bar chart (เพื่อให้ชื่อวิชาอ่านง่าย)

---

#### 3.4 AI Diagnostics Insight Panel (3 บล็อก)

**Block A — Trend Analysis:**
```
📊 แนวโน้มคะแนนระบบ
- คะแนนเฉลี่ยรวมในปี {year}: {avg}% ({trend_arrow} {delta}% จากปีก่อน)
- วิชาที่พัฒนาดีที่สุด: {top_subject} (+{top_delta}%)
- วิชาที่ถดถอย: {bottom_subject} (−{bottom_delta}%)
```

**Block B — Comparative Analysis:**
```
🔍 การเปรียบเทียบระหว่างกลุ่มสาระ
- ช่องว่างระหว่างวิชาสูงสุด/ต่ำสุด: {gap}%
- กลุ่มสาระที่มี Pass Rate ต่ำกว่า 60%: {subjects_list}
- กลุ่มสาระที่มี SD สูง (ความแตกต่างระหว่างเด็ก): {high_sd_subjects}
```

**Block C — Actionable Recommendations:**
```
💡 คำแนะนำการพัฒนาระบบ
1. จัดโครงการ Remedial สำหรับ: {subject} ระดับชั้น {grade} (นักเรียนกลุ่มแดง: {count} คน)
2. ทบทวนแผนการสอนหน่วยที่มี Alignment Score < 0.6
3. พิจารณา PLC แลกเปลี่ยนแนวปฏิบัติจาก {top_classroom} ให้กับ {bottom_classroom}
```

**Data Sources สำหรับ AI Block:**
- Trend delta: เปรียบ AVG คนละ `academic_year`
- High SD: `STDDEV(sp.percentage) > 20`
- Alignment gap: จาก `kru_sro_relationships.confidence_score`

---

#### 3.5 Executive Summary Note (Editable)

- เก็บใน `kru_metadata` key: `executive_summary_<school_id>_<academic_year>`
- เปิดสิทธิ์: role `admin` หรือ `principal`
- Export: POST `/api/reports/executive/pdf`
  - รวม: longitudinal charts + cross-subject table + AI insights + executive note

---

## 🔌 API Endpoint Specification (สมบูรณ์)

### Tab 1 Endpoints

```
GET  /api/analytics/classroom/score-distribution
     ?classroom=&subject_area=&lesson_plan_ids[]=&semester=&academic_year=
     → ClassroomBarChartProps

GET  /api/analytics/classroom/bloom-heatmap
     ?classroom=&subject_area=&lesson_plan_ids[]=&context_id=
     → HeatmapData[]

GET  /api/analytics/classroom/risk-cohorts
     ?classroom=&subject_area=&context_id=
     → { green: Student[], yellow: Student[], red: Student[] }

GET  /api/analytics/classroom/student-diagnostic/{student_id}
     ?lesson_plan_ids[]=
     → StudentDiagnosticPanel

GET  /api/analytics/classroom/summary
     ?classroom=&context_id=
     → { summary_text: string, last_updated: string, edited_by: string }

PATCH /api/analytics/classroom/summary
     Body: { classroom, context_id, summary_text }

PATCH /api/student-performances/{id}/teacher-comments
     Body: { teacher_comments: string }

POST /api/reports/student/{student_id}/pdf
     Body: { lesson_plan_ids[], include_teacher_comments: boolean }
```

### Tab 2 Endpoints

```
GET  /api/analytics/grade/benchmarks
     ?grade_level=&subject_area=&semester=&academic_year=
     → { classrooms: ClassroomStats[], grade_summary: GradeSummary }

GET  /api/analytics/grade/curriculum-alignment
     ?grade_level=&subject_area=&semester=&academic_year=
     → { classrooms: AlignmentScore[], discrepancy_alerts: Alert[] }

GET  /api/analytics/grade/red-zone-aggregate
     ?grade_level=&subject_area=&semester=&academic_year=
     → { classrooms: ZoneBreakdown[] }

GET  /api/analytics/grade/policy-note
     ?grade_level=&subject_area=&semester=

PATCH /api/analytics/grade/policy-note
     Body: { grade_level, subject_area, semester, note_text }

POST /api/reports/grade/{grade_level}/pdf
     Body: { subject_area, semester, academic_year }
```

### Tab 3 Endpoints

```
GET  /api/analytics/longitudinal/trend
     ?grade_level=&subject_areas[]=&academic_years[]=
     → TimeSeriesData[]

GET  /api/analytics/longitudinal/hake-gain
     ?grade_level=&subject_areas[]=&academic_years[]=
     → HakeGainData[]

GET  /api/analytics/longitudinal/cross-subject
     ?grade_level=&academic_years[]=
     → CrossSubjectStats[]

GET  /api/analytics/longitudinal/ai-insights
     ?grade_level=&subject_areas[]=&academic_years[]=
     → { trend_analysis: string, comparative: string, recommendations: string[] }

GET  /api/analytics/executive/summary
     ?school_id=&academic_year=

PATCH /api/analytics/executive/summary
     Body: { school_id, academic_year, summary_text }

POST /api/reports/executive/pdf
     Body: { school_id, academic_year, include_charts: boolean }
```

---

## ⚠️ Data Gaps & Solutions (ช่องว่างข้อมูลและวิธีแก้)

### Gap 1: ไม่มี classroom field ใน lesson_plans โดยตรง

**ปัญหา:** `lesson_plans` ไม่มี `classroom` column — ต้องระบุห้องเรียนผ่าน `students.classroom`

**วิธีแก้:**
```sql
-- Join path: lesson_plans → student_performances → students.classroom
-- ใช้ academic_contexts.grade_level + students.classroom เป็น compound key
```
หรือ **เพิ่ม** `classroom` column ใน `lesson_plans` (แนะนำ) หรือ `academic_contexts`

---

### Gap 2: Pre-test/Post-test ไม่มี explicit link

**ปัญหา:** `student_performances` ไม่ได้ mark ว่าเป็น pre/post pair

**วิธีแก้:**
- ใช้ `assessment_items.assessment_type`:
  - `diagnostic` = Pre-test
  - `summative` = Post-test
- Join โดยใช้ `lesson_plan_id` เดียวกันเป็น pair key
- ถ้ามี pre/post ต่าง lesson_plan → เพิ่ม `pre_test_reference_id` ใน `lesson_plans`

---

### Gap 3: ไม่มี Curriculum Alignment Score โดยตรง

**ปัญหา:** ไม่มี computed alignment score ต่อ lesson_plan

**วิธีแก้:**
- คำนวณจาก `AVG(kru_sro_relationships.confidence_score)` WHERE `relationship_type = 'assesses'`
- หรือเพิ่ม computed column `alignment_score FLOAT` ใน `lesson_plans` (populate ใน extraction pipeline)

---

### Gap 4: Anonymization Layer

**ปัญหา:** `students.first_name` + `last_name` เป็นข้อมูลส่วนตัว

**วิธีแก้:**
- Dashboard แสดง `students.student_id` เสมอ (รูปแบบ STD-001)
- Backend filter: ห้าม return `first_name`, `last_name`, `parent_*` columns ใน analytics endpoints
- เพิ่ม middleware `anonymize_student_response()` ใน analytics router

---

### Gap 5: ไม่มี `classroom` aggregate ที่ฉับพลัน

**วิธีแก้:** สร้าง **Materialized View** หรือ **Computed Cache**:
```sql
CREATE MATERIALIZED VIEW mv_classroom_stats AS
SELECT
  s.classroom,
  s.grade_level,
  s.school_id,
  lp.subject_area,
  ac.semester,
  ac.academic_year,
  AVG(sp.percentage)   AS mean_score,
  STDDEV(sp.percentage) AS std_dev,
  COUNT(DISTINCT s.id)  AS student_count
FROM students s
JOIN student_performances sp ON s.id = sp.student_id
JOIN lesson_plans lp ON sp.lesson_plan_id = lp.id
JOIN academic_contexts ac ON lp.academic_context_id = ac.id
GROUP BY s.classroom, s.grade_level, s.school_id, lp.subject_area, ac.semester, ac.academic_year;
```
Refresh: `REFRESH MATERIALIZED VIEW CONCURRENTLY mv_classroom_stats;` (trigger หลัง upload)

---

## 🎨 Frontend Architecture

### Tech Stack

```
Framework    : Next.js 14 (App Router)
UI Library   : shadcn/ui + TailwindCSS
Charts       : Chart.js 4.x via react-chartjs-2
Icons        : Lucide React
PDF Export   : @react-pdf/renderer (client) หรือ puppeteer (server)
State        : Zustand (filter state) + TanStack Query (server state)
Auth Gate    : role-based tab/edit access (teacher | head_teacher | admin | principal)
```

### Component Tree

```
<AnalyticsDashboard>
  ├── <FilterBar />                  -- global filters (subject, grade, semester)
  ├── <TabNavigation>
  │     ├── Tab 1: <ClassroomInsightsTab>
  │     │     ├── <ClassroomFilterBar />      -- classroom + exam multi-select
  │     │     ├── <ScoreDistributionChart />
  │     │     ├── <BloomHeatmapMatrix />
  │     │     ├── <AIClassSummaryNote />      -- editable
  │     │     └── <StudentDiagnosticsPanel>
  │     │           ├── <StudentListAccordion />
  │     │           └── <DiagnosticDetailPane>
  │     │                 ├── <StrengthWeaknessList />
  │     │                 ├── <TeacherNoteTextarea />   -- editable
  │     │                 └── <ExportStudentPDFButton />
  │     │
  │     ├── Tab 2: <GradeBenchmarksTab>
  │     │     ├── <MultiBarComparisonChart />
  │     │     ├── <AlignmentScoreTable />
  │     │     ├── <DiscrepancyAlertBox />
  │     │     ├── <RedZoneAggregationPanel />
  │     │     ├── <GradePolicyNoteTextarea />  -- editable (head_teacher+)
  │     │     └── <ExportGradeReportButton />
  │     │
  │     └── Tab 3: <LongitudinalTrendsTab>
  │           ├── <LongitudinalLineChart />
  │           ├── <HakeGainIndexPanel />
  │           ├── <CrossSubjectBarChart />
  │           ├── <AIInsightsPanel>
  │           │     ├── <TrendAnalysisBlock />
  │           │     ├── <ComparativeAnalysisBlock />
  │           │     └── <RecommendationsBlock />
  │           ├── <ExecutiveSummaryNote />    -- editable (admin/principal only)
  │           └── <ExportExecutiveReportButton />
  └── <LoadingOverlay />
```

---

## 🔐 Role-Based Access Control (RBAC)

| Feature | teacher | head_teacher | admin | principal |
|---|---|---|---|---|
| ดู Tab 1 (ห้องตัวเอง) | ✅ | ✅ | ✅ | ✅ |
| ดู Tab 1 (ห้องอื่น) | ❌ | ✅ | ✅ | ✅ |
| แก้ไข Teacher's Note | ✅ | ✅ | ✅ | ✅ |
| แก้ไข AI Class Summary | ✅ (ห้องตัวเอง) | ✅ | ✅ | ✅ |
| ดู Tab 2 | ✅ | ✅ | ✅ | ✅ |
| แก้ไข Grade Policy Note | ❌ | ✅ | ✅ | ✅ |
| ดู Tab 3 | ❌ | ✅ | ✅ | ✅ |
| แก้ไข Executive Summary | ❌ | ❌ | ✅ | ✅ |
| Export PDF (รายบุคคล) | ✅ | ✅ | ✅ | ✅ |
| Export PDF (สายชั้น) | ❌ | ✅ | ✅ | ✅ |
| Export PDF (บริหาร) | ❌ | ❌ | ✅ | ✅ |

---

## 🚀 Implementation Roadmap (4 Phases)

### Phase 1 — Data Layer (Sprint 1–2)
- [ ] เพิ่ม `classroom` column ใน `lesson_plans` หรือ `academic_contexts`
- [ ] สร้าง Materialized View `mv_classroom_stats`
- [ ] สร้าง Materialized View `mv_grade_stats`
- [ ] เพิ่ม `alignment_score` computed column ใน `lesson_plans`
- [ ] สร้าง `analytics_notes` table สำหรับ editable AI notes (แทน kru_metadata)

### Phase 2 — API Layer (Sprint 3–4)
- [ ] Implement Tab 1 analytics endpoints (5 endpoints)
- [ ] Implement Tab 2 analytics endpoints (5 endpoints)
- [ ] Implement Tab 3 analytics endpoints (5 endpoints)
- [ ] Implement PDF export endpoints (3 endpoints)
- [ ] เพิ่ม anonymization middleware

### Phase 3 — Frontend (Sprint 5–7)
- [ ] Build FilterBar + Tab Navigation
- [ ] Build Tab 1: Chart + Heatmap + Split Panel
- [ ] Build Tab 2: Multi-Bar + Alert Box
- [ ] Build Tab 3: Line Chart + AI Insights Panel
- [ ] Build Editable Note components (all 5 locations)
- [ ] Build PDF Export buttons

### Phase 4 — AI Integration (Sprint 8–9)
- [ ] Implement AI summary generation endpoint (ใช้ LLM prompt จาก `kru/prompts.py`)
- [ ] เพิ่ม `performance_analysis` prompt สำหรับ individual diagnostics
- [ ] เพิ่ม auto-refresh AI notes เมื่อมีข้อมูลใหม่เข้า
- [ ] A/B test UX: auto-fill vs. blank textarea

---

## 📊 Value Proposition Summary

| มิติ | มูลค่าที่สร้าง |
|---|---|
| **ความเร็ว** | ครูเห็นภาพรวมห้องใน 0.5 วินาที ด้วย Heatmap สีแทนตัวเลข |
| **ความลึก** | วิเคราะห์ระดับ Bloom's × รายบุคคล × รายชุดข้อสอบ |
| **ความยืดหยุ่น** | ครูแก้ไข AI note ได้ทันที ไม่ต้อง context-switch |
| **การบริหาร** | ผู้บริหารเห็น Longitudinal + Cross-subject ในหน้าเดียว |
| **มาตรฐาน** | Curriculum Alignment กับ OBEC/MOE โดยอัตโนมัติ |
| **ความเป็นส่วนตัว** | Anonymization layer ปกป้องข้อมูลนักเรียน |
| **Export** | PDF รายบุคคล / รายชั้น / บริหาร พร้อมส่งทันที |

---

*เอกสารนี้จัดทำเพื่อส่งต่อทีมพัฒนา — ปรับปรุงล่าสุด: พฤษภาคม 2568*
