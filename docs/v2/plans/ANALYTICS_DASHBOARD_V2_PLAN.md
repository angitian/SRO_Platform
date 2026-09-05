# แผนการปรับปรุง Analytics Dashboard V2
> อ้างอิงจาก Schema (`KRU_PLUGIN_DATA_STORAGE.md`) + AI Analysis Logic + `DASHBOARD_ANALYTICS_BLUEPRINT.md`  
> เป้าหมาย: ยกระดับหน้า **Page 3 — Analytics Dashboard** ให้ครอบคลุม 5 โมดูลวิเคราะห์เชิงลึกและ 4 เลเยอร์ข้อมูล

---

## สถานะปัจจุบัน (V1 — Mockup ที่มีอยู่)

| Tab | ชื่อ | สถานะ |
|-----|------|--------|
| Tab 1 | Classroom & Student Insights Hub | ✅ มี Bloom Heatmap, Risk List, Inline Edit |
| Tab 2 | Grade-Level Benchmarks | ✅ มี Alignment Table, Discrepancy Alert, Red Zone, Policy Note |
| Tab 3 | Longitudinal & Cross-Subject Trends | ✅ มี Hake's Gain, Cross-Subject Chart |
| Page 4 | Executive Dashboard | ✅ มี Red Zone, Heatmap, AI Insights, Executive Note |

**ช่องว่างสำคัญที่ยังขาด:**
- ❌ Assessment Gap Detection (ตรวจวัตถุประสงค์ที่ยังไม่มีข้อสอบ)
- ❌ Over-testing / Out-of-Scope Warning
- ❌ Bloom Cohort Analysis (% ผ่านแยก 6 ระดับ รายห้อง)
- ❌ Automated Dynamic Grouping (จัดกลุ่มซ่อมเสริมอัตโนมัติ)
- ❌ Psychometric Analysis (p-value, r-value, Distractor Analysis)
- ❌ Knowledge Map / Prerequisite Chain
- ❌ Time & Workload Distribution
- ❌ Item-Level Behavioral Metadata (time_taken, attempts)

---

## โมดูลที่ต้องเพิ่ม — แยกตาม Tab

---

### 🗂️ Tab 1 เพิ่มเติม — Classroom & Student Hub

#### 1A · Assessment Gap Detection Panel
**ข้อมูลจาก:** `learning_objectives` ↔ `assessment_items` ผ่าน `kru_sro_relationships.relationship_type = 'assesses'`

```
UI: การ์ด "⚠️ ช่องโหว่การวัดผล"
- ตารางแสดง learning_objective ทุกข้อในแผน
- คอลัมน์: วัตถุประสงค์ | Bloom Level | จำนวนข้อสอบ | สถานะ
- สถานะ: ✅ มีข้อสอบครบ / ⚠️ มีบางส่วน / 🚨 ยังไม่มีข้อสอบเลย
- Alert box แสดงรายการวัตถุประสงค์ที่ "ตกสำรวจ" (0 ข้อสอบ)
```

**Mock data เพิ่ม:**
```js
const assessmentGapData = [
  { objective_id: 'LO-001', title: 'บวกลบจำนวนเต็ม', bloom: 'apply', exam_count: 3, status: 'covered' },
  { objective_id: 'LO-002', title: 'บวกลบเศษส่วน',   bloom: 'apply', exam_count: 0, status: 'gap' },
  { objective_id: 'LO-003', title: 'โจทย์ปัญหาเศษส่วน', bloom: 'analyze', exam_count: 1, status: 'partial' },
]
```

#### 1B · Over-testing / Out-of-Scope Warning
**ข้อมูลจาก:** `assessment_items.bloom_taxonomy_level` vs `learning_objectives.bloom_taxonomy_level` (ผ่าน relationship)

```
UI: การ์ด "🔬 ตรวจสอบความสอดคล้อง Bloom Level"
- ตารางแสดงข้อสอบที่ bloom level เกินกว่าที่กำหนดในแผน
- Badge: 🟢 ตรงตามแผน / 🔴 เกินระดับ (Over-scope)
- ข้อความ AI: "ข้อสอบข้อ 5 วัดระดับ analyze แต่แผนกำหนดไว้แค่ understand"
```

**Mock data เพิ่ม:**
```js
const overTestingAlerts = [
  { item_id: 'AI-005', title: 'วิเคราะห์กราฟสมการ', planned_bloom: 'understand', actual_bloom: 'analyze', flag: 'over_scope' },
  { item_id: 'AI-009', title: 'คำนวณเปอร์เซ็นต์', planned_bloom: 'apply', actual_bloom: 'apply', flag: 'ok' },
]
```

#### 1C · Bloom Cohort Analysis (แทนที่ตัวเลขคะแนนรวม)
**ข้อมูลจาก:** `student_performances.question_scores` ↔ `assessment_items.bloom_taxonomy_level`

```
UI: Stacked Bar Chart รายห้อง แกน X = % นักเรียน, แกน Y = 6 ระดับ Bloom
- แสดงเป็น "ม.1/1: 70% ผ่าน Remember, 15% ผ่าน Apply"
- ตารางล่าง: cohort breakdown รายระดับ
```

#### 1D · Automated Dynamic Grouping
**ข้อมูลจาก:** `student_performances` ที่ `mastery_level = 'needs_improvement'` + `learning_objective_id`

```
UI: การ์ด "🔄 จัดกลุ่มซ่อมเสริมอัตโนมัติ"
- แสดงกลุ่มที่ AI คัดแยก เช่น "กลุ่มที่ 1: ตกเรื่องเศษส่วน (5 คน)"
- แต่ละกลุ่มมี accordion แสดงรายชื่อ + ปุ่ม "สร้าง Remedial Plan"
- รายชื่อ anonymized (STD-XXX)
```

**Mock data เพิ่ม:**
```js
const remediationGroups = [
  { group_id: 'G1', topic: 'เศษส่วน', objective_id: 'LO-002', students: ['STD-001','STD-004','STD-007'], bloom_gap: 'apply' },
  { group_id: 'G2', topic: 'สมบัติจำนวนเต็ม', objective_id: 'LO-001', students: ['STD-002','STD-010'], bloom_gap: 'analyze' },
]
```

---

### 🗂️ Tab 2 เพิ่มเติม — Grade-Level Benchmarks

#### 2A · Psychometric Analysis Panel
**ข้อมูลจาก:** `assessment_items` + `student_performances.question_scores` (รายข้อ)

```
UI: ตาราง "📐 สถิติรายข้อสอบ (Item Analysis)"
คอลัมน์: ข้อที่ | เนื้อหา | Bloom Level | p-value | r-value | สถานะ
- p < 0.30 → 🔴 "ยากเกินไป"
- p > 0.90 → 🟡 "ง่ายเกินไป"
- r < 0.20 → 🚨 "อำนาจจำแนกต่ำ — ควรปรับปรุง"
```

**Mock data เพิ่ม:**
```js
const itemAnalysis = [
  { item_no: 1, title: 'บวกจำนวนเต็ม', bloom: 'remember', p_value: 0.85, r_value: 0.42, status: 'good' },
  { item_no: 4, title: 'วิเคราะห์กราฟ', bloom: 'analyze',  p_value: 0.28, r_value: 0.11, status: 'poor' },
  { item_no: 7, title: 'แก้สมการ', bloom: 'apply', p_value: 0.61, r_value: 0.38, status: 'good' },
]
```

#### 2B · Distractor Analysis (สำหรับข้อสอบ MC)
```
UI: Accordion ต่อข้อสอบแบบ MC
- แสดง % นักเรียนที่เลือกแต่ละตัวเลือก (A/B/C/D)
- ไฮไลต์ตัวลวงที่ไม่มีใครเลือก → "⚠️ ตัวลวง C ไม่มีประสิทธิภาพ (0%)"
```

**Mock data เพิ่ม:**
```js
const distractorData = [
  { item_no: 3, choices: { A: 45, B: 30, C: 0, D: 25 }, correct: 'A',
    flags: ['C ไม่มีใครเลือก — แนะนำเปลี่ยนตัวลวง'] },
]
```

---

### 🗂️ Tab 3 เพิ่มเติม — Longitudinal & Trends

#### 3A · Knowledge Map / Prerequisite Chain Viewer
**ข้อมูลจาก:** `learning_objectives.prerequisite_objectives` + `kru_sro_relationships`

```
UI: Directed graph (SVG หรือ simple tree) แสดง "เส้นทางความรู้"
- node = learning objective
- edge = prerequisite → unlocks
- สีตาม mastery: 🟢 ผ่าน / 🟡 กำลังเรียน / 🔴 ยังไม่ผ่าน
- ช่วยครูเห็นว่าเด็กติดขัดที่ node ไหน
```

**Mock data เพิ่ม:**
```js
const knowledgeMap = [
  { id: 'LO-001', title: 'จำนวนเต็ม', prereqs: [], mastery: 'pass' },
  { id: 'LO-002', title: 'เศษส่วน',   prereqs: ['LO-001'], mastery: 'fail' },
  { id: 'LO-003', title: 'สมการ',     prereqs: ['LO-002'], mastery: 'locked' },
]
```

#### 3B · Time & Workload Distribution
**ข้อมูลจาก:** `lesson_plans.duration_minutes` + `lesson_plans.homework_assignment`

```
UI: Horizontal bar chart "⏱️ เวลาเรียนและภาระงานรายหน่วย"
- แสดง duration_minutes รายหน่วย
- แสดง homework load (ประมาณจำนวนชิ้นงาน)
- Alert: "หน่วยที่ 1 มีภาระงานหนาแน่นกว่าหน่วยอื่น 40%"
```

#### 3C · Item-Level Behavioral Metadata
**ข้อมูลจาก:** `student_performances.time_taken_minutes` + `student_performances.attempts`

```
UI: Scatter plot "🕐 เวลาทำข้อสอบ vs คะแนน"
- แกน X = time_taken_minutes
- แกน Y = score_percentage
- จุดผิดปกติ (เวลาน้อยมาก + ถูก) → flag "อาจเดา"
- จุดผิดปกติ (เวลามากมาก + ผิด) → flag "สับสน"
```

---

### 🗂️ Page 2 (Workspace) เพิ่มเติม — Individual Diagnostic Report

#### Qualitative AI Insight Panel (Layer 4)
**ข้อมูลจาก:** `student_performances.ai_analysis` JSON fields

```
UI: การ์ดรายนักเรียน (ใน accordion) — เพิ่ม 4 ส่วน:
┌─────────────────────────────────┐
│ 💪 Strengths (จุดแข็ง)           │ ← strengths[]
│ ⚠️  Weaknesses (จุดอ่อน)         │ ← weaknesses[]  
│ 💡 Suggestions (ข้อเสนอแนะ)      │ ← improvement_suggestions[]
│ 🗺️  Next Steps (ขั้นตอนถัดไป)    │ ← next_steps[]
└─────────────────────────────────┘
ทั้งหมด Editable Inline + Export PDF
```

**Mock data เพิ่ม (ต่อนักเรียน):**
```js
ai_analysis: {
  strengths: ['ผ่านระดับ Remember และ Understand ครบ','คะแนน Formative ดีขึ้นต่อเนื่อง'],
  weaknesses: ['ยังไม่ผ่านระดับ Apply ในหน่วยเศษส่วน','ใช้เวลาทำข้อสอบนานผิดปกติ (>45 min)'],
  improvement_suggestions: ['ฝึกโจทย์ประยุกต์ใช้เพิ่ม 10 ข้อ/สัปดาห์','จัดเข้ากลุ่มซ่อมเสริมหน่วยเศษส่วน'],
  next_steps: ['ทดสอบย่อย LO-002 ซ้ำในสัปดาห์หน้า','ทบทวนข้อสอบข้อที่ 4 ที่ตอบผิด']
}
```

---

## แผนผังข้อมูล Schema → UI Component

```
learning_objectives.bloom_taxonomy_level
  ├──→ Tab1: Bloom Heatmap (มีแล้ว ✅)
  ├──→ Tab1: Cohort Analysis Chart (ใหม่)
  └──→ Tab1: Assessment Gap Detection (ใหม่)

assessment_items ↔ kru_sro_relationships
  ├──→ Tab1: Gap Detection (ใหม่)
  ├──→ Tab1: Over-testing Alert (ใหม่)
  └──→ Tab2: Item Analysis / Distractor (ใหม่)

student_performances.question_scores
  ├──→ Tab2: p-value / r-value Table (ใหม่)
  └──→ Tab3: Behavioral Scatter Plot (ใหม่)

student_performances.time_taken_minutes / attempts
  └──→ Tab3: Behavioral Metadata Chart (ใหม่)

learning_objectives.prerequisite_objectives
  └──→ Tab3: Knowledge Map Tree (ใหม่)

lesson_plans.duration_minutes / homework_assignment
  └──→ Tab3: Workload Distribution (ใหม่)

student_performances.ai_analysis (JSON)
  └──→ Page2: Qualitative Diagnostic Panel (ใหม่)
```

---

## ลำดับการพัฒนา (Priority Phases)

### Phase 1 — High Impact / Low Complexity
| # | Component | Tab | ข้อมูลที่ใช้ |
|---|-----------|-----|--------------|
| 1 | Assessment Gap Detection | Tab 1 | LO ↔ assessment_items |
| 2 | Qualitative AI Insight (4 blocks) | Page 2 | ai_analysis JSON |
| 3 | Bloom Cohort Analysis Chart | Tab 1 | question_scores ↔ bloom_level |
| 4 | Item Analysis Table (p, r) | Tab 2 | question_scores aggregate |

### Phase 2 — Medium Complexity
| # | Component | Tab | ข้อมูลที่ใช้ |
|---|-----------|-----|--------------|
| 5 | Automated Dynamic Grouping | Tab 1 | mastery_level + LO grouping |
| 6 | Over-testing Alert | Tab 1 | planned vs actual bloom |
| 7 | Distractor Analysis | Tab 2 | student_response choice freq |
| 8 | Workload Distribution | Tab 3 | duration_minutes + homework |

### Phase 3 — Complex / Visualization-heavy
| # | Component | Tab | ข้อมูลที่ใช้ |
|---|-----------|-----|--------------|
| 9 | Knowledge Map (Graph/Tree) | Tab 3 | prerequisite_objectives |
| 10 | Behavioral Scatter Plot | Tab 3 | time_taken + attempts + score |
| 11 | Cross-class Mastery Rate | Tab 3 | academic_contexts + program type |

---

## Mock Data ใหม่ที่ต้องเพิ่มใน `kru_ui_mockup.html`

```js
// Phase 1
const assessmentGapData = [ ... ]       // LO vs exam coverage
const overTestingAlerts = [ ... ]       // bloom mismatch items
const bloomCohortData = [ ... ]         // % students per bloom level per class
const studentAIAnalysis = { ... }       // strengths/weaknesses/suggestions/next_steps per student

// Phase 2
const itemAnalysisData = [ ... ]        // p-value, r-value per item
const distractorData = [ ... ]          // MC choice frequency per item
const remediationGroups = [ ... ]       // auto-grouped remediation cohorts
const workloadData = [ ... ]            // duration + homework per lesson plan

// Phase 3
const knowledgeMapData = [ ... ]        // prerequisite chain nodes/edges
const behavioralMetadata = [ ... ]      // time_taken + attempts per student per item
```

---

## หมายเหตุการออกแบบ UX

- **Inline Editable** ทุก AI-generated text block (ครูต้องแก้ได้ทันที)
- **Color-coded severity** สม่ำเสมอ: 🟢 ดี / 🟡 เฝ้าระวัง / 🔴 เสี่ยง/ปัญหา
- **Anonymized IDs** สำหรับนักเรียน (STD-XXX) ในทุก panel ที่แสดงต่อสาธารณะ
- **Export PDF** ทุก panel หลัก (รายบุคคล / รายห้อง / รายสายชั้น / Executive)
- **Lazy render** component ที่ซับซ้อน (Knowledge Map, Scatter) ให้ render เฉพาะเมื่อ tab ถูกเปิด
- **Chart.js instance management** — destroy ก่อน re-render ทุกครั้ง (แก้ไขแล้วใน exec charts)
