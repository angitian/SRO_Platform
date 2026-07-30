# KRU Analytics Dashboard — Architecture & UX/UI Documentation

เอกสารสรุปการออกแบบ การดึงข้อมูล และส่วนประกอบทั้งหมดของหน้า `/plugins/kru/analytics` เพื่อใช้วางแผนปรับปรุง UX/UI

---

## 1. URL Routing & Tab System

### URL Structure
```
/plugins/kru/analytics?courseId={UUID}&tab={tab}&sub={subtab}
```

### Tab Mapping (`frontend/app/plugins/kru/analytics/page.tsx`)

| URL `tab` | Internal Tab | Component | ต้องกด "ประมวลผล" ก่อน? |
|---|---|---|---|
| `overview` (default) | overview | `OverviewDashboard` | ไม่ |
| `data-browser` | data-browser | `TabDataBrowser` | ไม่ |
| `single-factor` | single-factor | `SingleFactorAnalysis` | ใช่ |
| `multi-factor` | multi-factor | `MultiFactorAnalysis` | ใช่ |
| `ai-analysis` | ai-analysis | `AIAnalysis` | ใช่ |

### Legacy Tab Mapping
| Legacy `tab` | Maps to | Legacy `sub` | Maps to |
|---|---|---|---|
| `lesson-plan` | `single-factor` | `lesson` | `lesson` |
| `assessment` | `single-factor` | `exam` | `exam` |
| `score-analytics` | `single-factor` | `score` | `score` |
| `student-learning` | `multi-factor` | `progress` | `progress` |
| `db-dashboard` | `multi-factor` | `overview` | `overview` |
| `sro-hub` | `overview` | — | — |
| `ai-workspace` | `ai-analysis` | `summary` | `summary` |
| `ai-sro-report` | `ai-analysis` | `student` | `student` |

---

## 2. Layout Structure

### Overall Layout (`analytics-dashboard.tsx`)
```
┌─────────────────────────────────────────────────────┐
│  min-h-screen bg-slate-50                            │
│  ┌──────────────┬──────────────────────────────┐    │
│  │ SidebarFilter │  Main Content (lg:col-span-9)│    │
│  │ (lg:col-span-3)│                            │    │
│  │  sticky top-20 │  Tab-specific content       │    │
│  │                │                             │    │
│  └──────────────┴──────────────────────────────┘    │
└─────────────────────────────────────────────────────┘
```

### Sidebar Filter (`sidebar-filter.tsx`)
- **Main Categories**: 5 tabs (overview, data-browser, single-factor, multi-factor, ai-analysis)
- **Data Browser Sub-Views**: 5 views (classrooms, students, lesson-plans, assessment-items, report-cards) — แสดงเฉพาะตอน `tab=data-browser`
- **Filter Zone**: ตัวกรองสำหรับ analysis tabs
  - กลุ่มสาระ (subject_area) — dropdown
  - ปีการศึกษา + ภาคเรียน — dropdown (required *)
  - วิชา/แผนการสอน (cascading from year+semester+subject) — dropdown (required *)
  - มิติการวิเคราะห์ (dimension) — classroom / individual / grade_level
  - ห้องเรียน — accordion multi-select
  - ชุดข้อสอบ — accordion multi-select (cascading from selectedCourseId)
- **Process Button**: "▶ ประมวลผล" — สี gradient indigo→purple
- **Applied Filter Summary**: แสดง courseId ที่เลือกหลังกดประมวลผล
- **Quick Stats**: สรุปจำนวนที่เลือก

### Main Content Area
- **overview**: `OverviewDashboard` — แสดงเสมอไม่ต้องกดประมวลผล
- **data-browser**: `TabDataBrowser` — แสดงเสมอไม่ต้องกดประมวลผล
- **single-factor/multi-factor/ai-analysis**: ต้องกด "ประมวลผล" ก่อน ถ้ายังไม่กดจะแสดง empty state `<Filter icon + "เลือกเงื่อนไขแล้วกด ประมวลผล เพื่อดูข้อมูล">`

---

## 3. Tab Components Detail

### 3.1 Overview Tab (`overview-dashboard.tsx`)
**Data Fetching**: โหลด parallel ด้วย `Promise.allSettled` ตอน mount
- `kruApi.getClassrooms()` → จำนวนห้อง + นักเรียน
- `kruApi.getStudentPerformances(undefined, { academicContextId: courseId })` → นักเรียนเฉพาะ
- `kruApi.getLessonPlans(courseId)` → จำนวนแผนการสอน
- `kruApi.getExamBatches(courseId)` → จำนวนชุดข้อสอบ

**UI Sections**:
1. **Quick Stats** — 4 stat cards (นักเรียน, ห้องเรียน, แผนการสอน, ชุดข้อสอบ) ในการ์ดสีขาว
2. **Navigation Cards** — 4 ปุ่ม์นำทาง (เรียกดูข้อมูล, วิเคราะห์ปัจจัยเดี่ยว, วิเคราะห์หลายปัจจัย, AI วิเคราะห์เชิงลึก)
3. **SRO Knowledge Graph** — `TabSROHub` component (แสดงความสัมพันธ์ SRO)

### 3.2 SRO Knowledge Graph (`tab-sro-hub.tsx`)
**Data Fetching**: `kruApi.getKnowledgeMap(courseId)` → cache-busting with `_t` timestamp
- API: `GET /analytics/knowledge-map?academic_context_id={courseId}`
- Response: `{ nodes: [{id, type, name}], edges: [{source, target, type, strength}] }`

**UI Sections**:
1. **Header** — gradient indigo→purple, ปุ่ม์นำทางไป tabs อื่น (สถิติ DB, AI Board, สถิติคะแนน)
2. **Graph Card** — legend (6 สี relationship types) + รายการความสัมพันธ์
3. **Relationship Types**:
   - 🔵 teaches (blue)
   - 🟢 assesses (green)
   - 🟡 requires (yellow)
   - 🟠 builds_on (orange)
   - 🔴 supports (red)
   - 🟣 demonstrates (purple)
4. **Each Relationship Card**: badge สี + confidence % + source→target + strength bar

**ปัญหาปัจจุบัน**:
- UUID format mismatch (DB เก็บไม่มี hyphen, API ส่งมี hyphen) → แก้แล้ว
- Duplicate relationships → แก้ด้วย dedup ทั้ง backend และ frontend
- "Unknown Student" — student_id ใน SRO relationships ไม่ตรงกับ students table

### 3.3 Data Browser (`tab-data-browser.tsx`)
**ไม่ต้อง filter** — โหลดข้อมูลทั้งหมดจาก DB

| View | API | UI |
|---|---|---|
| classrooms | `kruApi.getClassrooms()` | Table: ชื่อห้อง, ระดับชั้น, ปี, ภาค, จำนวนนักเรียน |
| students | `kruApi.getStudentsByClassroom(classroomId)` | Dropdown เลือกห้อง → Table: รหัส, ชื่อ, ระดับ, ห้อง |
| lesson-plans | `kruApi.getLessonPlans()` | Card list: ชื่อ, คำอธิบาย, grade, ปี |
| assessment-items | `kruApi.getAssessmentItems()` | Table: คำถาม, ประเภท, คะแนนเต็ม, Bloom |
| report-cards | `kruApi.getReportCards()` | Card list: ชื่อรายงาน, ห้อง, ปี, จำนวนรายการ, วันที่ |

### 3.4 Single-Factor Analysis (`single-factor-analysis.tsx`)
**ต้องกด "ประมวลผล" ก่อน** — ใช้ `appliedCourseId` + `appliedFilter`

| Sub-Tab | Component | API |
|---|---|---|
| lesson (default) | `TabLessonPlan` | `getLessonPlans`, `getLearningObjectives`, `getAssessmentItems` |
| exam | `TabAssessment` | `getAssessmentItems`, `getCurriculumAlignment` |
| score | `TabScoreAnalytics` | `getHardStats`, `getBloomHeatmap`, `getScoreAnalytics` |

### 3.5 Multi-Factor Analysis (`multi-factor-analysis.tsx`)
**ต้องกด "ประมวลผล" ก่อน**

| Sub-Tab | Component | API |
|---|---|---|
| overview (default) | `TabDbDashboard` | `getHardStats`, `getBloomHeatmap`, `getRedZone`, `getHakeGain` |
| progress | `MfWeeklyTrends` | `getWeeklyTrends` |
| bloom | `MfBloomHeatmap` + `MfBloomCohort` | `getBloomHeatmap`, `getBloomCohort` |
| remedial | `MfRemediation` | `getRedZone`, `getRemediationGroups` |

### 3.6 AI Analysis (`ai-analysis.tsx`)
**ต้องกด "ประมวลผล" ก่อน**

| Sub-Tab | Component | API |
|---|---|---|
| summary (default) | `TabAiWorkspace` | AI narrative generation |
| student | `TabAiSroReport` | AI per-student report |
| crossclass | `TabAiWorkspace` | AI cross-class comparison |

---

## 4. Backend API Endpoints

### Analytics Endpoints (`backend/app/api/v1/analytics/__init__.py`)

| Endpoint | Method | Params | Description |
|---|---|---|---|
| `/analytics/hard-stats/{course_id}` | GET | course_id (UUID) | Mean, SD, Pass Rate, Red Zone |
| `/analytics/bloom-heatmap/{course_id}` | GET | course_id (UUID) | Bloom level distribution |
| `/analytics/curriculum-alignment/{course_id}` | GET | course_id (UUID) | Curriculum standard alignment |
| `/analytics/item-analysis/{assessment_id}` | GET | assessment_id (UUID) | Per-item analysis |
| `/analytics/behavioral-scatter/{assessment_id}` | GET | assessment_id (UUID) | Behavioral scatter data |
| `/analytics/assessment-gap/{course_id}` | GET | course_id (UUID) | Assessment gaps |
| `/analytics/knowledge-map` | GET | academic_context_id (UUID) | SRO knowledge graph nodes + edges |
| `/analytics/weekly-trends/{course_id}` | GET | course_id, classrooms?, dimension? | Weekly progress trends |
| `/analytics/bloom-cohort/{course_id}` | GET | course_id, classrooms?, dimension? | Bloom cohort analysis |
| `/analytics/red-zone/{course_id}` | GET | course_id, classrooms?, dimension? | Red zone students |
| `/analytics/remediation-groups/{course_id}` | GET | course_id, classrooms?, dimension? | Remediation group suggestions |
| `/analytics/hake-gain/{course_id}` | GET | course_id, classrooms?, dimension? | Hake's normalized gain |

### KRU Data Endpoints (`frontend/lib/kru-api.ts`)

| Method | Endpoint | Description |
|---|---|---|
| `getClassrooms` | `GET kru/classrooms` | รายการห้องเรียน |
| `getStudentsByClassroom` | `GET kru/students?classroom_id=` | นักเรียนตามห้อง |
| `getLessonPlans` | `GET kru/lesson-plans?academic_context_id=` | แผนการสอน |
| `getAssessmentItems` | `GET kru/assessment-items` | ข้อสอบ |
| `getLearningObjectives` | `GET kru/learning-objectives?lesson_plan_id=` | วัตถุประสงค์ |
| `getExamBatches` | `GET kru/scores/exam-batches?course_id=` | ชุดข้อสอบ |
| `getAcademicContexts` | `GET kru/academic-contexts` | บริบทการเรียน (year/semester/subject) |
| `getStudentPerformances` | `GET kru/student-performances` | ผลการเรียน |
| `getReportCards` | `GET kru/scores/report-cards` | รายงานผล |
| `getScoreAnalytics` | `GET kru/scores/analytics/{courseId}` | สถิติคะแนน |

---

## 5. State Management

### `AnalyticsDashboard` (Parent)
- **Tab state**: `tab` (from URL), `subTab` (from URL)
- **Filter state**: `year`, `semester`, `subject`, `dimension`, `selClassrooms[]`, `selExams[]`
- **Course selection**: `selectedCourseId`, `courseOptions[]` (cascading from year+semester+subject)
- **Applied filter**: `appliedCourseId`, `appliedFilter` (snapshot หลังกด "ประมวลผล")
- **Context lock**: `contextLocked` (4 วินาที หลังกดประมวลผล)
- **API data**: `classroomsRes`, `examsRes`, `contextOptions` (cached ใน parent)

### Filter Flow
```
1. เลือก ปี + ภาค + สาระ → trigger getAcademicContexts → populate courseOptions
2. เลือก วิชา/แผนการสอน → trigger getExamBatches(selectedCourseId)
3. เลือก ห้องเรียน + ชุดข้อสอบ (optional)
4. กด "ประมวลผล" → set appliedCourseId + appliedFilter → unlock analysis tabs
```

### FilterContext Interface
```typescript
interface FilterContext {
  courseId: string;
  year: string;
  semester: string;
  subject: string;
  dimension: string;
  classrooms: string[];
  exams: string[];
}
```

---

## 6. Shared Components (`frontend/components/kru/shared/`)

| Component | Description |
|---|---|
| `SrcBadge` | Badge แสดงแหล่งข้อมูล: `🗄️ DB ทันที` / `🤖 AI วิเคราะห์` / `✍️ แก้ไขได้` |
| `StatusBadge` | Badge สถานะ (success/warning/danger) |
| `RiskBadge` | Badge ระดับความเสี่ยง (high/medium/low) |
| `LoadingState` | Spinner + label |
| `EmptyState` | Empty state message |
| `SectionHeader` | Section title + subtitle |
| `SubTabBar` | Horizontal tab bar (used by single-factor, multi-factor, ai-analysis) |

---

## 7. Sub-Components

### Single-Factor Sub-Components (`frontend/components/kru/sub/`)
- `sf-assessment-gap.tsx` — Assessment gap analysis
- `sf-distractor-analysis.tsx` — Distractor analysis
- `sf-item-analysis.tsx` — Item analysis

### Multi-Factor Sub-Components (`frontend/components/kru/sub/`)
- `mf-weekly-trends.tsx` — Weekly progress trends chart
- `mf-bloom-heatmap.tsx` — Bloom heatmap
- `mf-bloom-cohort.tsx` — Bloom cohort comparison
- `mf-remediation.tsx` — Remediation groups

### AI Sub-Components (`frontend/components/kru/sub/`)
- `ai-narrative.tsx` — AI-generated narrative
- `ai-bloom-strengths.tsx` — AI Bloom strengths analysis
- `ai-student-list.tsx` — AI student list

---

## 8. Database (SQLite — `test.db`)

### Key Tables
| Table | Description |
|---|---|
| `academic_contexts` | บริบทการเรียน (year, semester, subject, grade) |
| `classrooms` | ห้องเรียน |
| `students` | นักเรียน (encrypted) |
| `lesson_plans` | แผนการสอน |
| `learning_objectives` | วัตถุประสงค์การเรียนรู้ |
| `assessment_items` | ข้อสอบ/แบบประเมิน |
| `kru_sro_relationships` | ความสัมพันธ์ SRO (source→target, type, strength) |
| `student_performances` | ผลการเรียนรายคน |
| `exam_batches` | ชุดข้อสอบ |
| `documents` | เอกสารอัปโหลด |

### Known Issues
- `kru_sro_relationships.academic_context_id` เก็บเป็น string ไม่มี hyphen (เช่น `1549c0981df64cad941e06cd6eb409cc`) แต่ API รับ UUID ที่มี hyphen → ต้องแปลงก่อน query
- Duplicate relationships จากการ re-extract หลายครั้ง (ไม่มี unique constraint)
- "Unknown Student" เพราะ student_id ใน SRO relationships อาจไม่ตรงกับ students table

---

## 9. UX/UI Issues & Improvement Opportunities

### ปัญหาปัจจุบัน
1. **SRO Knowledge Graph แสดงเป็น list ไม่ใช่ graph** — ควรใช้ visualization แบบ network/force-directed graph
2. **ไม่มี filter สำหรับ SRO Knowledge Graph** — แสดงทั้งหมดหรือไม่แสดงเลย ไม่มีตัวเลือก filter ตาม type/strength
3. **Data Browser ไม่มี pagination/search** — โหลดทั้งหมดมาแสดง
4. **Analysis tabs ต้องกด "ประมวลผล" ก่อน** — UX สับสนเพราะ overview และ data-browser ไม่ต้องกด
5. **ไม่มี loading skeleton** — ใช้แค่ spinner
6. **ไม่มี error retry** — error แล้วแสดง empty state เฉยๆ
7. **Sidebar ยาวเกินไป** — มีหลายส่วนที่ซ่อนอยู่ใน accordion

### แนวทางปรับปรุง
1. **SRO Knowledge Graph**: ใช้ library เช่น react-force-graph หรือ D3.js เพื่อแสดงเป็น network graph จริง
2. **Filter per section**: แต่ละ analysis section ควรมี filter ของตัวเอง (relationship type, strength threshold)
3. **Progressive loading**: โหลดข้อมูลแบบ lazy + pagination
4. **Unified filter UX**: ทำให้ทุก tab ใช้ filter เดียวกัน ไม่ต้องแยก "ต้องกดประมวลผล" กับ "ไม่ต้องกด"
5. **Dashboard cards**: ใช้ chart components (Recharts/Chart.js) แทน text-based display
6. **Responsive design**: ปรับ layout สำหรับ tablet/mobile
7. **Dark mode support**
