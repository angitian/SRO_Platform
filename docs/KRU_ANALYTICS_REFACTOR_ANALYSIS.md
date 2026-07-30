# KRU Analytics Page Refactor Analysis

**URL:** `http://localhost:3000/plugins/kru/analytics`  
**Files Involved:**
- `frontend/app/plugins/kru/analytics/page.tsx` — Entry point, tab routing
- `frontend/components/kru/analytics-dashboard.tsx` — Main dashboard layout, sidebar filter, tab switcher
- `frontend/components/kru/tabs/tab-lesson-plan.tsx`
- `frontend/components/kru/tabs/tab-assessment.tsx`
- `frontend/components/kru/tabs/tab-student-learning.tsx`
- `frontend/components/kru/tabs/tab-sro-hub.tsx`
- `frontend/components/kru/tabs/tab-db-dashboard.tsx`
- `frontend/components/kru/tabs/tab-ai-workspace.tsx`
- `frontend/components/kru/tabs/tab-ai-sro-report.tsx`
- `frontend/components/kru/tabs/tab-score-analytics.tsx`
- `frontend/components/kru/tabs/tab-data-browser.tsx`

---

## 1. Current State: 9 Tabs Overview

| # | Tab Key | ชื่อไทย | ขนาดไฟล์ | ประเภท |
|---|---------|---------|---------|--------|
| 1 | `lesson-plan` | วิเคราะห์แผนการสอน | 274 lines | Single-factor |
| 2 | `assessment` | วิเคราะห์ข้อสอบ | 377 lines | Single-factor |
| 3 | `student-learning` | วิเคราะห์การเรียนรู้ | 451 lines | Multi-factor |
| 4 | `sro-hub` | SRO Knowledge Graph | 180 lines | Multi-factor |
| 5 | `db-dashboard` | สถิติดิบฐานข้อมูล | 340 lines | Multi-factor |
| 6 | `ai-workspace` | บอร์ดวิเคราะห์ AI | 330 lines | Multi-factor |
| 7 | `ai-sro-report` | AI รายงานรายบุคคล | 402 lines | Multi-factor |
| 8 | `score-analytics` | สถิติคะแนนสอบ | 316 lines | Single-factor |
| 9 | `data-browser` | เรียกดูข้อมูล | 320 lines | Raw data |

**Total:** ~2,990 lines across 9 tab components + 570 lines dashboard = ~3,560 lines

---

## 2. ปัญหาที่พบ (Problems Identified)

### 2.1 จำนวน Tab มากเกินไป (9 tabs)
- ผู้ใช้ต้องสลับไปมาระหว่าง 9 tabs ทำให้ cognitive load สูง
- บาง tab มีเนื้อหาซ้ำซ้อนกัน (เช่น `lesson-plan` กับ `ai-workspace` มี Curriculum Standards Table เหมือนกัน)
- `sro-hub` ทำหน้าที่เป็น "hub" ที่มีปุ่มนำทางไป tab อื่น — แสดงว่าตัวมันเองไม่ใช่ tab จริง แต่เป็นหน้า overview

### 2.2 การแบ่งประเภทไม่ชัดเจนระหว่าง "แสดงผลทันที" vs "ต้องกด AI"
- `ai-workspace` มี Block 3 (Grade Comparison Chart) ที่แสดงผลทันทีจาก DB ปนกับ Block 1-2 ที่ต้องกด AI
- `lesson-plan` มี Discrepancy Alert ที่ติดป้าย "AI" แต่แสดงผลทันทีพร้อมข้อมูล DB
- `ai-sro-report` มี Bloom Breakdown ที่เป็น DB ทันที ปนกับ AI Narrative ที่ต้องกด

### 2.3 Mock Data ที่ต้องลบออก

| ไฟล์ | บรรทัด | ตัวแปร | คำอธิบาย |
|------|--------|--------|----------|
| `tab-lesson-plan.tsx` | 39-43 | `CROSS_CLASS_DATA` | ข้อมูลห้องเรียนปลอม 3 ห้อง |
| `tab-lesson-plan.tsx` | 45-50 | `CHART_DATA` | แผนภูมิจากข้อมูลปลอม |
| `tab-assessment.tsx` | 55-62 | `ASSESSMENT_GAP_DEFAULT` | ช่องโหว่การวัดผลปลอม 6 รายการ |
| `tab-assessment.tsx` | 64-69 | `OVER_TESTING` | ข้อมูล over/under scope ปลอม 4 รายการ |
| `tab-assessment.tsx` | 71-78 | `ITEM_ANALYSIS` | วิเคราะห์ข้อสอบปลอม 6 ข้อ |
| `tab-assessment.tsx` | 80-103 | `DISTRACTOR_ITEMS` | ตัวลวงปลอม 2 ข้อ |
| `tab-db-dashboard.tsx` | 48-54 | `CLASSROOM_STATS_DEFAULT` | สถิติห้องเรียนปลอม |
| `tab-db-dashboard.tsx` | 56-65 | `STUDENTS_DEFAULT` | รายชื่อนักเรียนปลอม 8 คน |
| `tab-db-dashboard.tsx` | 67-73 | `SCATTER_DEFAULT` | Scatter plot จากข้อมูลปลอม |
| `tab-ai-workspace.tsx` | 114-124 | `simulateAI()` | **จำลอง AI ด้วย setTimeout** — ไม่ได้เรียก API จริง |
| `tab-ai-sro-report.tsx` | 124-130 | `simulateAI()` | **จำลอง AI ด้วย setTimeout** — ไม่ได้เรียก API จริง |
| `tab-ai-sro-report.tsx` | 189 | hardcoded string | `classroom: ม.1/1` ฝังใน UI |
| `tab-ai-sro-report.tsx` | 342 | hardcoded string | `extended time (+15min)` ฝังใน UI |
| `tab-ai-sro-report.tsx` | 355-358 | hardcoded array | `["STD-007", "STD-012", "STD-015", "STD-018"]` กลุ่มซ่อมเสริมปลอม |

### 2.4 Single-Factor vs Multi-Factor Analysis

**Single-Factor (วิเคราะห์ปัจจัยเดียว):**
- `lesson-plan` — วิเคราะห์เฉพาะแผนการสอน vs มาตรฐานหลักสูตร
- `assessment` — วิเคราะห์เฉพาะข้อสอบ (gap, over-testing, item analysis)
- `score-analytics` — วิเคราะห์เฉพาะคะแนนสอบ (report cards history)

**Multi-Factor (วิเคราะห์ร่วมหลายปัจจัย):**
- `student-learning` — คะแนน + Bloom + ห้องเรียน + เวลา + Hake's Gain
- `db-dashboard` — คะแนน + เวลาทำข้อสอบ + จำนวนครั้งที่ทำ + risk level
- `ai-workspace` — คะแนน + curriculum standards + classroom comparison + AI narrative
- `ai-sro-report` — คะแนนรายบุคคล + Bloom breakdown + strengths/weaknesses + special needs
- `sro-hub` — LO + Activities + Assessments + Skills (knowledge graph)

---

## 3. Proposed New Structure

### 3.1 หลักการจัดหมวดใหม่

```
หมวด A: "📋 เรียกดูข้อมูล" (Data Browser) — แสดงผลทันที ไม่ต้องประมวลผล
หมวด B: "📊 วิเคราะห์ปัจจัยเดี่ยว" (Single-Factor Analysis) — แสดงผลทันทีจาก DB
หมวด C: "🔬 วิเคราะห์หลายปัจจัย" (Multi-Factor Analysis) — แสดงผลทันทีจาก DB
หมวด D: "🤖 AI วิเคราะห์เชิงลึก" (AI-Powered Analysis) — ต้องกด Run AI
```

### 3.2 Proposed Tab Structure (7 tabs → ลดจาก 9)

```
┌──────────────────────────────────────────────────────────┐
│  🏠 Overview Dashboard  (ใหม่ — รวมจาก sro-hub)         │
│  ├─ Quick Stats Cards                                   │
│  ├─ SRO Knowledge Graph                                 │
│  └─ Quick Navigation Cards ไปยังหมวดอื่น                  │
├──────────────────────────────────────────────────────────┤
│  📋 Data Browser  (คงเดิม — tab-data-browser)            │
│  ├─ ห้องเรียน                                            │
│  ├─ นักเรียน                                             │
│  ├─ แผนการสอน                                            │
│  ├─ ข้อสอบ                                               │
│  └─ รายงานผล                                             │
├──────────────────────────────────────────────────────────┤
│  📊 Single-Factor Analysis  (รวม lesson-plan +           │
│      assessment + score-analytics)                       │
│  ├─ [Sub-tab] แผนการสอน — Curriculum Alignment          │
│  ├─ [Sub-tab] ข้อสอบ — Assessment Gap + Item Analysis   │
│  └─ [Sub-tab] คะแนนสอบ — Score Reports History          │
├──────────────────────────────────────────────────────────┤
│  🔬 Multi-Factor Analysis  (รวม db-dashboard +           │
│      student-learning)                                   │
│  ├─ [Sub-tab] ภาพรวมห้องเรียน — Hard Stats + Risk List  │
│  ├─ [Sub-tab] พัฒนาการนักเรียน — Weekly Trends + Hake   │
│  ├─ [Sub-tab] Bloom Analysis — Heatmap + Cohort         │
│  └─ [Sub-tab] กลุ่มซ่อมเสริม — Remediation + Red Zone   │
├──────────────────────────────────────────────────────────┤
│  🤖 AI Analysis  (รวม ai-workspace + ai-sro-report)     │
│  ├─ [Sub-tab] AI วิเคราะห์ภาพรวม — Summary + Grade     │
│  ├─ [Sub-tab] AI วิเคราะห์รายบุคคล — Student Report    │
│  └─ [Sub-tab] AI เปรียบเทียบห้องเรียน — Cross-Class     │
└──────────────────────────────────────────────────────────┘
```

### 3.3 การ Map ของเดิม → ของใหม่

| Tab เดิม | ย้ายไป | หมายเหตุ |
|----------|--------|----------|
| `sro-hub` | **Overview Dashboard** (ใหม่) | เปลี่ยนจาก tab เป็นหน้าแรก/landing |
| `data-browser` | **Data Browser** | คงเดิม |
| `lesson-plan` | **Single-Factor > แผนการสอน** | Curriculum Alignment Table + Cross-Class Chart |
| `assessment` | **Single-Factor > ข้อสอบ** | Gap Detection + Item Analysis + Distractor |
| `score-analytics` | **Single-Factor > คะแนนสอบ** | Report Cards History |
| `db-dashboard` | **Multi-Factor > ภาพรวมห้องเรียน** | Hard Stats + Behavioral Scatter + Risk List |
| `student-learning` | **Multi-Factor** | แยกเป็น 3 sub-tabs (พัฒนาการ, Bloom, ซ่อมเสริม) |
| `ai-workspace` | **AI Analysis > ภาพรวม** | AI Summary + Grade Analysis |
| `ai-sro-report` | **AI Analysis > รายบุคคล** | Individual Student Diagnosis |

### 3.4 Component Tree ใหม่

```
analytics-dashboard.tsx (refactored)
├── sidebar-filter.tsx (แยกจาก dashboard — reusable filter panel)
├── overview/
│   ├── overview-quick-stats.tsx
│   ├── overview-sro-graph.tsx
│   └── overview-nav-cards.tsx
├── data-browser/
│   ├── browser-classrooms.tsx
│   ├── browser-students.tsx
│   ├── browser-lesson-plans.tsx
│   ├── browser-assessment-items.tsx
│   └── browser-report-cards.tsx
├── single-factor/
│   ├── sf-lesson-plan.tsx (จาก tab-lesson-plan ลบ mock)
│   ├── sf-assessment.tsx (จาก tab-assessment ลบ mock)
│   └── sf-score-history.tsx (จาก tab-score-analytics)
├── multi-factor/
│   ├── mf-classroom-overview.tsx (จาก tab-db-dashboard ลบ mock)
│   ├── mf-student-progress.tsx (Weekly Trends + Hake)
│   ├── mf-bloom-analysis.tsx (Heatmap + Cohort)
│   └── mf-remediation.tsx (Remediation Groups + Red Zone)
└── ai-analysis/
    ├── ai-classroom-summary.tsx (Block 1-2 จาก ai-workspace)
    ├── ai-student-report.tsx (จาก ai-sro-report)
    └── ai-cross-class.tsx (Block 3 จาก ai-workspace)
```

---

## 4. รายละเอียดการแยกส่วน

### 4.1 หมวด A: Overview Dashboard (ใหม่ — แทนที่ `sro-hub`)

**แหล่งที่มา:** `tab-sro-hub.tsx` + สร้างใหม่  
**ประเภท:** แสดงผลทันที (DB)  
**เนื้อหา:**
- Quick Stats Cards (จำนวนนักเรียน, ห้องเรียน, แผนการสอน, ข้อสอบ, รายงาน)
- SRO Knowledge Graph (ความสัมพันธ์ LO-Activity-Assessment-Skill)
- Navigation Cards ไปยังหมวดอื่นๆ (Single-Factor, Multi-Factor, AI Analysis)

**เหตุผล:** `sro-hub` ปัจจุบันทำหน้าที่เป็น "hub" อยู่แล้ว แต่ถูกวางเป็น tab ธรรมดา ควรยกระดับเป็น landing page ของ analytics

### 4.2 หมวด B: Data Browser (คงโครงสร้างเดิม)

**แหล่งที่มา:** `tab-data-browser.tsx`  
**ประเภท:** แสดงผลทันที (DB)  
**การเปลี่ยนแปลง:** แยก 5 sub-view เป็นไฟล์เดี่ยวๆ เพื่อให้ manageable ขึ้น

### 4.3 หมวด C: Single-Factor Analysis

**แหล่งที่มา:** รวม `tab-lesson-plan` + `tab-assessment` + `tab-score-analytics`  
**ประเภท:** แสดงผลทันที (DB)  
**Sub-tabs:**

| Sub-tab | เนื้อหา | จาก |
|---------|--------|-----|
| 📝 แผนการสอน | Curriculum Alignment Table, Cross-Class Chart | `tab-lesson-plan` |
| ❓ ข้อสอบ | Assessment Gap, Over-Testing, Item Analysis, Distractor | `tab-assessment` |
| 📊 คะแนนสอบ | Report Cards Grid + Detail Modal | `tab-score-analytics` |

**สิ่งที่ต้องทำ:**
- ลบ `CROSS_CLASS_DATA`, `CHART_DATA` mock — ใช้ API `getHardStats` + `getCurriculumAlignment` แทน
- ลบ `ASSESSMENT_GAP_DEFAULT`, `OVER_TESTING`, `ITEM_ANALYSIS`, `DISTRACTOR_ITEMS` mock — ใช้ API จริง
- Discrepancy Alert ใน `tab-lesson-plan` ควรย้ายไป AI Analysis (เพราะติดป้าย AI)

### 4.4 หมวด D: Multi-Factor Analysis

**แหล่งที่มา:** รวม `tab-db-dashboard` + `tab-student-learning`  
**ประเภท:** แสดงผลทันที (DB)  
**Sub-tabs:**

| Sub-tab | เนื้อหา | จาก |
|---------|--------|-----|
| 🏫 ภาพรวมห้องเรียน | Hard Stats, Behavioral Scatter, Student Risk List | `tab-db-dashboard` |
| 📈 พัฒนาการนักเรียน | Weekly Trends, Hake's Gain | `tab-student-learning` (บางส่วน) |
| 🧠 Bloom Analysis | Bloom Heatmap, Bloom Cohort | `tab-student-learning` (บางส่วน) |
| 🔄 กลุ่มซ่อมเสริม | Remediation Groups, Red Zone | `tab-student-learning` (บางส่วน) |

**สิ่งที่ต้องทำ:**
- ลบ `CLASSROOM_STATS_DEFAULT`, `STUDENTS_DEFAULT`, `SCATTER_DEFAULT` mock
- `tab-student-learning` (451 lines) ใหญ่เกินไป — แยกเป็น 3-4 sub-components

### 4.5 หมวด E: AI Analysis

**แหล่งที่มา:** รวม `tab-ai-workspace` + `tab-ai-sro-report`  
**ประเภท:** ต้องกด Run AI (แต่มีบางส่วนแสดงผลทันทีจาก DB)  
**Sub-tabs:**

| Sub-tab | เนื้อหา | จาก | การทำงาน |
|---------|--------|-----|----------|
| 🤖 AI ภาพรวม | Classroom Summary, Grade Analysis, Discrepancy Alert | `ai-workspace` Block 1-2 | กด Run AI |
| 🧑‍🎓 AI รายบุคคล | Student List + AI Narrative + Bloom + Strengths/Weaknesses | `ai-sro-report` | กด Run AI |
| 📊 AI เปรียบเทียบ | Cross-Class Chart + Curriculum Standards Table | `ai-workspace` Block 3-4 | DB ทันที + AI |

**สิ่งที่ต้องทำ:**
- ลบ `simulateAI()` — เปลี่ยนเป็นเรียก API จริง (หรืออย่างน้อยเป็น placeholder ที่ชัดเจนว่า "รอเชื่อมต่อ AI API")
- ลบ hardcoded strings: `classroom: ม.1/1`, `extended time (+15min)`, `["STD-007", ...]`
- Block 3 (Grade Comparison Chart) และ Curriculum Standards Table ใน `ai-workspace` แสดงผลทันทีจาก DB — ควรแยกเป็น component ที่โหลดทันที โดยมีปุ่ม "Run AI" สำหรับขอคำแนะนำเพิ่มเติม

---

## 5. แผนการ Refactor (Implementation Plan)

### Phase 1: Clean Up Mock Data (ก่อน refactor โครงสร้าง)
1. ลบ `CROSS_CLASS_DATA` / `CHART_DATA` ใน `tab-lesson-plan.tsx` → ใช้ API `getHardStats`
2. ลบ `ASSESSMENT_GAP_DEFAULT` / `OVER_TESTING` / `ITEM_ANALYSIS` / `DISTRACTOR_ITEMS` ใน `tab-assessment.tsx` → ใช้ API จริง
3. ลบ `CLASSROOM_STATS_DEFAULT` / `STUDENTS_DEFAULT` / `SCATTER_DEFAULT` ใน `tab-db-dashboard.tsx` → fallback เป็น empty state
4. ลบ `simulateAI()` ใน `tab-ai-workspace.tsx` และ `tab-ai-sro-report.tsx` → placeholder "รอเชื่อมต่อ AI"
5. ลบ hardcoded strings ใน `tab-ai-sro-report.tsx`

### Phase 2: Extract Sidebar Filter
- แยก `analytics-dashboard.tsx` ส่วน sidebar filter (บรรทัด 235-541) เป็น `sidebar-filter.tsx`
- ลดขนาด `analytics-dashboard.tsx` จาก 570 → ~100 lines

### Phase 3: Reorganize Tab Structure
1. สร้าง `Overview` tab ใหม่ (จาก `sro-hub` + Quick Stats)
2. รวม `lesson-plan` + `assessment` + `score-analytics` → `SingleFactorAnalysis` พร้อม sub-tabs
3. รวม `db-dashboard` + `student-learning` → `MultiFactorAnalysis` พร้อม sub-tabs
4. รวม `ai-workspace` + `ai-sro-report` → `AIAnalysis` พร้อม sub-tabs
5. คง `data-browser` ไว้

### Phase 4: Split Large Components
- `tab-student-learning.tsx` (451 lines) → 4 sub-components
- `tab-assessment.tsx` (377 lines) → 3 sub-components (Gap, Item Analysis, Distractor)
- `tab-ai-sro-report.tsx` (402 lines) → 3 sub-components (Student List, AI Narrative, Bloom+Strengths)

---

## 6. สรุปจำนวน Component หลัง Refactor

| ก่อน | หลัง |
|------|------|
| 1 dashboard + 9 tabs = 10 components | 1 dashboard + 1 sidebar + 5 หมวด + ~15 sub-components = ~22 components |
| ไฟล์ใหญ่สุด 570 / 451 / 402 lines | ไฟล์ใหญ่สุด ~200 lines |
| Mock data 14 ตำแหน่ง | 0 mock data |
| AI แบบ simulate ทั้งหมด | AI แบบเรียก API จริง (หรือ placeholder ชัดเจน) |

---

## 7. ข้อเสนอแนะเพิ่มเติม

### 7.1 Shared Components ที่ควรสร้าง
- `<SrcBadge type="db|ai|edit" />` — ใช้ซ้ำในทุก tab (ปัจจุบัน duplicate ใน 4 ไฟล์)
- `<StatusBadge status="pass|warn|fail" />` — ใช้ซ้ำ (duplicate ใน 2 ไฟล์)
- `<RiskBadge level="normal|watch|risk" />` — ใช้ซ้ำ (duplicate ใน 2 ไฟล์)
- `<LoadingState />` / `<EmptyState />` — มีแล้วใน `tab-data-browser.tsx` ควรย้ายมา shared
- `<SectionHeader />` — มีแล้วใน `tab-data-browser.tsx` ควรย้ายมา shared

### 7.2 URL Structure ใหม่
```
/plugins/kru/analytics                          → Overview (default)
/plugins/kru/analytics?view=data                → Data Browser
/plugins/kru/analytics?view=single&sub=lesson   → Single-Factor > แผนการสอน
/plugins/kru/analytics?view=single&sub=exam     → Single-Factor > ข้อสอบ
/plugins/kru/analytics?view=single&sub=score    → Single-Factor > คะแนนสอบ
/plugins/kru/analytics?view=multi&sub=overview  → Multi-Factor > ภาพรวม
/plugins/kru/analytics?view=multi&sub=progress  → Multi-Factor > พัฒนาการ
/plugins/kru/analytics?view=multi&sub=bloom     → Multi-Factor > Bloom
/plugins/kru/analytics?view=multi&sub=remedial  → Multi-Factor > ซ่อมเสริม
/plugins/kru/analytics?view=ai&sub=summary      → AI > ภาพรวม
/plugins/kru/analytics?view=ai&sub=student      → AI > รายบุคคล
/plugins/kru/analytics?view=ai&sub=crossclass   → AI > เปรียบเทียบ
```

### 7.3 Priority Matrix

| ลำดับ | งาน | Impact | Effort |
|-------|-----|--------|--------|
| 🔴 P0 | ลบ mock data ทั้งหมด | สูง — ข้อมูลถูกต้อง | กลาง |
| 🔴 P0 | ลบ `simulateAI()` — เปลี่ยนเป็น placeholder | สูง — ไม่หลอกผู้ใช้ | ต่ำ |
| 🟡 P1 | Extract shared components (SrcBadge, StatusBadge, etc.) | กลาง — ลด duplicate | ต่ำ |
| 🟡 P1 | แยก sidebar filter | กลาง — maintainability | กลาง |
| 🟢 P2 | Reorganize 9 tabs → 5 หมวด + sub-tabs | สูง — UX ดีขึ้น | สูง |
| 🟢 P2 | Split large components (>300 lines) | กลาง — maintainability | กลาง |
| 🔵 P3 | สร้าง Overview dashboard ใหม่ | กลาง — first impression | กลาง |
