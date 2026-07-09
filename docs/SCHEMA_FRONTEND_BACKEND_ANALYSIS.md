# Schema ↔ Frontend ↔ Backend Analysis Report

> **Generated:** 2026-05-28  
> **Purpose:** Analyze data flow between database schema, backend models, and frontend components  
> **Reference:** `docs/KRU_PLUGIN_DATA_STORAGE.md`, `backend/plugins/kru/models.py`, `frontend/components/kru/`

---

## Executive Summary

| Category | Count | Status |
|---|---|---|
| **Schema Tables** | 11 | Defined in KRU_PLUGIN_DATA_STORAGE.md |
| **Backend Models** | 16 | Implemented in `backend/plugins/kru/models.py` |
| **Frontend Components** | 8 | Using mock data, not connected to API |
| **Fully Aligned** | 8 | Schema + Backend + Frontend (mock) |
| **Backend Extra** | 5 | Tables in backend but not in schema doc |
| **Frontend Extra** | 3 | Data structures in frontend but no schema |

---

## 1. Schema Tables (from KRU_PLUGIN_DATA_STORAGE.md)

| # | Table Name | Backend Model | Frontend Usage | Status |
|---|---|---|---|---|
| 1 | `schools` | ✅ `School` | ❌ Not used | Backend only |
| 2 | `teachers` | ✅ `Teacher` | ❌ Not used | Backend only |
| 3 | `academic_contexts` | ✅ `AcademicContext` | ❌ Not used | Backend only |
| 4 | `lesson_plans` | ✅ `LessonPlan` | ❌ Not used | Backend only |
| 5 | `learning_objectives` | ✅ `LearningObjective` | ❌ Not used | Backend only |
| 6 | `assessment_items` | ✅ `AssessmentItem` | ❌ Not used | Backend only |
| 7 | `students` | ✅ `Student` | ❌ Not used | Backend only |
| 8 | `student_performances` | ✅ `StudentPerformance` | ❌ Not used | Backend only |
| 9 | `kru_sro_relationships` | ✅ `KRUSRORelationship` | ✅ Mock in `tab-sro-hub.tsx` | Mock data |
| 10 | `curriculum_standards` | ✅ `CurriculumStandard` | ✅ Mock in `tab-lesson-plan.tsx` | Mock data |
| 11 | `kru_metadata` | ✅ `KRUMetadata` | ❌ Not used | Backend only |

---

## 2. Backend Models (from backend/plugins/kru/models.py)

| # | Model Name | Schema Table | Frontend Usage | Status |
|---|---|---|---|---|
| 1 | `School` | ✅ `schools` | ❌ Not used | Backend only |
| 2 | `Teacher` | ✅ `teachers` | ❌ Not used | Backend only |
| 3 | `AcademicContext` | ✅ `academic_contexts` | ❌ Not used | Backend only |
| 4 | `LessonPlan` | ✅ `lesson_plans` | ❌ Not used | Backend only |
| 5 | `LearningObjective` | ✅ `learning_objectives` | ❌ Not used | Backend only |
| 6 | `AssessmentItem` | ✅ `assessment_items` | ❌ Not used | Backend only |
| 7 | `Student` | ✅ `students` | ❌ Not used | Backend only |
| 8 | `StudentPerformance` | ✅ `student_performances` | ❌ Not used | Backend only |
| 9 | `KRUSRORelationship` | ✅ `kru_sro_relationships` | ✅ Mock in `tab-sro-hub.tsx` | Mock data |
| 10 | `CurriculumStandard` | ✅ `curriculum_standards` | ✅ Mock in `tab-lesson-plan.tsx` | Mock data |
| 11 | `SchoolCurriculumStandard` | ❌ Not in schema | ❌ Not used | **Backend extra** |
| 12 | `KRUMetadata` | ✅ `kru_metadata` | ❌ Not used | Backend only |
| 13 | `TeacherClassroomAssignment` | ❌ Not in schema | ❌ Not used | **Backend extra** (RBAC) |
| 14 | `TeacherEncryptionKey` | ❌ Not in schema | ❌ Not used | **Backend extra** (Encryption) |
| 15 | `SchoolEncryptionKey` | ❌ Not in schema | ❌ Not used | **Backend extra** (Encryption) |
| 16 | `KeyMigrationLog` | ❌ Not in schema | ❌ Not used | **Backend extra** (Encryption) |

---

## 3. Frontend Data Structures (from frontend/components/kru/)

| # | Component | Data Structure | Schema Table | Backend Model | Status |
|---|---|---|---|---|---|
| 1 | `analytics-dashboard.tsx` | `MOCK_CLASSROOMS` (string[]) | ❌ No schema | ❌ No model | **Frontend extra** |
| 2 | `analytics-dashboard.tsx` | `MOCK_EXAMS` (object[]) | ❌ No schema | ❌ No model | **Frontend extra** |
| 3 | `tab-db-dashboard.tsx` | `CLASSROOM_STATS_DEFAULT` (HardStats) | Partially `student_performances` | ✅ `StudentPerformance` | Mock data |
| 4 | `tab-lesson-plan.tsx` | `CURRICULUM_STANDARDS` (CurriculumStandard[]) | ✅ `curriculum_standards` | ✅ `CurriculumStandard` | Mock data |
| 5 | `tab-assessment.tsx` | `ASSESSMENT_GAP` (AssessmentGapRow[]) | Partially `assessment_items` | ✅ `AssessmentItem` | Mock data |
| 6 | `tab-sro-hub.tsx` | `SRO_RELATIONS` (SRORelation[]) | ✅ `kru_sro_relationships` | ✅ `KRUSRORelationship` | Mock data |
| 7 | `tab-student-learning.tsx` | `BLOOM_DATA` (BloomDomain record) | Partially `learning_objectives` | ✅ `LearningObjective` | Mock data |
| 8 | `tab-ai-workspace.tsx` | `MOCK_AI_CLASSROOM_SUMMARY` | ❌ No schema | ❌ No model | **Frontend extra** (AI) |
| 9 | `tab-ai-sro-report.tsx` | `STUDENTS_LIST` (Student[]) | ✅ `students` | ✅ `Student` | Mock data |

---

## 4. Gap Analysis

### 4.1 Backend Extra Tables (Not in Schema)

| Table | Purpose | Phase |
|---|---|---|
| `SchoolCurriculumStandard` | Junction table for school → curriculum standards | Phase 3 (Curriculum Import) |
| `TeacherClassroomAssignment` | Junction table for teacher → classroom assignments | Phase 1 (RBAC) |
| `TeacherEncryptionKey` | Store teacher-level encryption keys | Phase 2 (Encryption) |
| `SchoolEncryptionKey` | Store school-level encryption keys | Phase 2 (Encryption) |
| `KeyMigrationLog` | Log key migration operations | Phase 2 (Encryption) |

**Action:** Update `KRU_PLUGIN_DATA_STORAGE.md` to include these 5 tables.

---

### 4.2 Frontend Extra Data Structures (No Schema)

| Component | Data Structure | Issue | Recommendation |
|---|---|---|---|
| `analytics-dashboard.tsx` | `MOCK_CLASSROOMS` | No table for classrooms | Create `classrooms` table or derive from `students.classroom` |
| `analytics-dashboard.tsx` | `MOCK_EXAMS` | No table for exams | Create `exams` table or use `assessment_items` |
| `tab-ai-workspace.tsx` | `MOCK_AI_CLASSROOM_SUMMARY` | AI-generated content | Keep as AI endpoint, not DB table |

**Action:** 
- For classrooms: Use `students.classroom` aggregation or create `classrooms` table
- For exams: Use `assessment_items` with `assessment_type='summative'`

---

### 4.3 Frontend Mock Data That Should Connect to Backend

| Component | Mock Data | Backend Model | API Endpoint Needed |
|---|---|---|---|
| `tab-db-dashboard.tsx` | `CLASSROOM_STATS_DEFAULT` | `StudentPerformance` | `GET /api/v1/analytics/hard-stats/{course_id}` ✅ |
| `tab-lesson-plan.tsx` | `CURRICULUM_STANDARDS` | `CurriculumStandard` | `GET /api/v1/analytics/curriculum-alignment/{course_id}` ✅ |
| `tab-assessment.tsx` | `ASSESSMENT_GAP` | `AssessmentItem` + `LearningObjective` | `GET /api/v1/analytics/assessment-gap/{course_id}` ✅ |
| `tab-sro-hub.tsx` | `SRO_RELATIONS` | `KRUSRORelationship` | `GET /api/v1/analytics/knowledge-map/{course_id}` ✅ |
| `tab-student-learning.tsx` | `BLOOM_DATA` | `LearningObjective` | `GET /api/v1/analytics/bloom-heatmap/{course_id}` ✅ |
| `tab-ai-sro-report.tsx` | `STUDENTS_LIST` | `Student` | `GET /api/v1/students?classroom={classroom}` ✅ |

**Status:** All API endpoints exist in backend (`backend/app/api/v1/analytics/__init__.py`), but frontend still uses mock data.

---

## 5. Schema Missing from Documentation

The following tables exist in backend but are missing from `KRU_PLUGIN_DATA_STORAGE.md`:

### 5.1 RBAC Tables (Phase 1)

```sql
-- teacher_classroom_assignments
CREATE TABLE teacher_classroom_assignments (
    id UUID PRIMARY KEY,
    teacher_id UUID REFERENCES teachers(id),
    classroom VARCHAR(20),
    academic_year VARCHAR(10),
    semester VARCHAR(20),
    is_primary BOOLEAN DEFAULT true
);
```

### 5.2 Encryption Tables (Phase 2)

```sql
-- teacher_encryption_keys
CREATE TABLE teacher_encryption_keys (
    id UUID PRIMARY KEY,
    teacher_id UUID REFERENCES teachers(id),
    key_hash VARCHAR(64),
    key_version INTEGER,
    created_at TIMESTAMP
);

-- school_encryption_keys
CREATE TABLE school_encryption_keys (
    id UUID PRIMARY KEY,
    school_id UUID REFERENCES schools(id),
    key_hash VARCHAR(64),
    key_version INTEGER,
    created_at TIMESTAMP
);

-- key_migration_log
CREATE TABLE key_migration_log (
    id UUID PRIMARY KEY,
    school_id UUID REFERENCES schools(id),
    from_key_version INTEGER,
    to_key_version INTEGER,
    migrated_at TIMESTAMP,
    status VARCHAR(20)
);
```

### 5.3 Curriculum Junction Table (Phase 3)

```sql
-- school_curriculum_standards
CREATE TABLE school_curriculum_standards (
    id UUID PRIMARY KEY,
    school_id UUID REFERENCES schools(id),
    standard_id UUID REFERENCES curriculum_standards(id),
    is_active BOOLEAN DEFAULT true,
    effective_date DATE
);
```

---

## 6. Recommendations

### 6.1 Update Documentation

1. **Add 5 missing tables to `KRU_PLUGIN_DATA_STORAGE.md`:**
   - `teacher_classroom_assignments` (RBAC)
   - `teacher_encryption_keys` (Encryption)
   - `school_encryption_keys` (Encryption)
   - `key_migration_log` (Encryption)
   - `school_curriculum_standards` (Curriculum)

2. **Add frontend data structure mapping:**
   - Document that `classrooms` is derived from `students.classroom`
   - Document that `exams` are `assessment_items` with `assessment_type='summative'`

### 6.2 Connect Frontend to Backend

**Priority Order:**

1. **`tab-db-dashboard.tsx`** → Connect to `/api/v1/analytics/hard-stats/{course_id}`
2. **`tab-lesson-plan.tsx`** → Connect to `/api/v1/analytics/curriculum-alignment/{course_id}`
3. **`analytics-dashboard.tsx`** → Create `/api/v1/kru/classrooms` and `/api/v1/kru/assessments` endpoints
4. **`tab-assessment.tsx`** → Connect to `/api/v1/analytics/assessment-gap/{course_id}`
5. **`tab-sro-hub.tsx`** → Connect to `/api/v1/analytics/knowledge-map/{course_id}`
6. **`tab-student-learning.tsx`** → Connect to `/api/v1/analytics/bloom-heatmap/{course_id}`
7. **`tab-ai-sro-report.tsx`** → Connect to `/api/v1/students` (with encryption)

### 6.3 Create Missing Backend Endpoints

| Endpoint | Purpose | Status |
|---|---|---|
| `GET /api/v1/kru/classrooms` | List unique classrooms for a teacher | ❌ Missing |
| `GET /api/v1/kru/assessments` | List summative assessments for a course | ❌ Missing |

---

## 7. Data Flow Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│  DATABASE (PostgreSQL)                                          │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │ Schema Tables (11) + Extra Tables (5)                       │ │
│  │ schools, teachers, lesson_plans, learning_objectives,       │ │
│  │ assessment_items, students, student_performances,            │ │
│  │ kru_sro_relationships, curriculum_standards, kru_metadata,   │ │
│  │ teacher_classroom_assignments, encryption_keys, etc.       │ │
│  └─────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  BACKEND API (FastAPI)                                          │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │ ✅ /api/v1/analytics/hard-stats/{course_id}                │ │
│  │ ✅ /api/v1/analytics/bloom-heatmap/{course_id}              │ │
│  │ ✅ /api/v1/analytics/curriculum-alignment/{course_id}        │ │
│  │ ✅ /api/v1/analytics/assessment-gap/{course_id}              │ │
│  │ ✅ /api/v1/analytics/knowledge-map/{course_id}               │ │
│  │ ❌ /api/v1/kru/classrooms (missing)                          │ │
│  │ ❌ /api/v1/kru/assessments (missing)                          │ │
│  └─────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  FRONTEND (Next.js)                                             │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │ ❌ tab-db-dashboard.tsx (uses MOCK)                          │ │
│  │ ❌ tab-lesson-plan.tsx (uses MOCK)                           │ │
│  │ ❌ tab-assessment.tsx (uses MOCK)                           │ │
│  │ ❌ tab-sro-hub.tsx (uses MOCK)                              │ │
│  │ ❌ tab-student-learning.tsx (uses MOCK)                      │ │
│  │ ❌ analytics-dashboard.tsx (uses MOCK_CLASSROOMS/EXAMS)      │ │
│  └─────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

---

## 8. Summary Matrix

| Entity | Schema | Backend Model | Frontend Component | API Endpoint | Connection Status |
|---|---|---|---|---|---|
| schools | ✅ | ✅ | ❌ | - | Backend only |
| teachers | ✅ | ✅ | ❌ | - | Backend only |
| academic_contexts | ✅ | ✅ | ❌ | - | Backend only |
| lesson_plans | ✅ | ✅ | ❌ | - | Backend only |
| learning_objectives | ✅ | ✅ | ❌ (mock bloom) | ✅ bloom-heatmap | Mock |
| assessment_items | ✅ | ✅ | ❌ (mock gap) | ✅ assessment-gap | Mock |
| students | ✅ | ✅ | ❌ (mock list) | ✅ /students | Mock |
| student_performances | ✅ | ✅ | ❌ (mock stats) | ✅ hard-stats | Mock |
| kru_sro_relationships | ✅ | ✅ | ❌ (mock) | ✅ knowledge-map | Mock |
| curriculum_standards | ✅ | ✅ | ❌ (mock) | ✅ curriculum-alignment | Mock |
| kru_metadata | ✅ | ✅ | ❌ | - | Backend only |
| teacher_classroom_assignments | ❌ | ✅ | ❌ | - | Backend extra |
| teacher_encryption_keys | ❌ | ✅ | ❌ | - | Backend extra |
| school_encryption_keys | ❌ | ✅ | ❌ | - | Backend extra |
| key_migration_log | ❌ | ✅ | ❌ | - | Backend extra |
| school_curriculum_standards | ❌ | ✅ | ❌ | - | Backend extra |
| classrooms | ❌ | ❌ | ❌ (mock) | ❌ Missing | Frontend extra |
| exams | ❌ | ❌ | ❌ (mock) | ❌ Missing | Frontend extra |

---

## 9. Next Steps

1. **Update `KRU_PLUGIN_DATA_STORAGE.md`** with 5 missing tables
2. **Create missing API endpoints** (`/api/v1/kru/classrooms`, `/api/v1/kru/assessments`)
3. **Connect frontend tabs to API** (start with `tab-db-dashboard.tsx`)
4. **Create KRU API client functions** in `frontend/lib/kru-api.ts`
5. **Test end-to-end data flow** from DB → API → Frontend
