# Frontend ↔ Backend Connection Plan

> **Purpose:** Connect KRU frontend components to backend API endpoints, replacing mock data with real data  
> **Created:** 2026-05-28  
> **Status:** Planning  
> **Reference:** `docs/SCHEMA_FRONTEND_BACKEND_ANALYSIS.md`

---

## Overview

Currently, all KRU frontend components use mock data. Backend API endpoints exist but are not connected. This plan outlines the steps to connect frontend to backend.

---

## Phase 1: Documentation Updates (5 minutes)

### 1.1 Update KRU_PLUGIN_DATA_STORAGE.md

Add 5 tables that exist in backend but are missing from schema documentation:

#### RBAC Table (Phase 1)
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

#### Encryption Tables (Phase 2)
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

#### Curriculum Junction Table (Phase 3)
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

**File:** `docs/KRU_PLUGIN_DATA_STORAGE.md`

---

## Phase 2: Create Missing API Endpoints (15 minutes)

### 2.1 Create KRU Router

Create or update `backend/app/api/v1/kru/router.py` with 2 new endpoints:

#### GET /api/v1/kru/classrooms
- **Purpose:** Get list of unique classrooms for current teacher
- **Auth:** Requires teacher authentication
- **Response:** `["ม.1/1", "ม.1/2", "ม.2/1"]`
- **Logic:** Query `students` table, group by `classroom`, filter by teacher's assignments

#### GET /api/v1/kru/assessments
- **Purpose:** Get list of summative assessments for a course
- **Auth:** Requires teacher authentication
- **Response:** `[{id, name, date, type}]`
- **Logic:** Query `assessment_items` where `assessment_type='summative'`

**File:** `backend/app/api/v1/kru/router.py`

---

## Phase 3: Create KRU API Client (10 minutes)

### 3.1 Create frontend/lib/kru-api.ts

```typescript
import { postgresApi } from "./api";

export const kruApi = {
  // Analytics endpoints
  getHardStats: (courseId: string) => 
    postgresApi.get(`/analytics/hard-stats/${courseId}`),
  
  getBloomHeatmap: (courseId: string) => 
    postgresApi.get(`/analytics/bloom-heatmap/${courseId}`),
  
  getCurriculumAlignment: (courseId: string) => 
    postgresApi.get(`/analytics/curriculum-alignment/${courseId}`),
  
  getAssessmentGap: (courseId: string) => 
    postgresApi.get(`/analytics/assessment-gap/${courseId}`),
  
  getKnowledgeMap: (courseId: string) => 
    postgresApi.get(`/analytics/knowledge-map/${courseId}`),
  
  // KRU data endpoints
  getClassrooms: () => 
    postgresApi.get('/kru/classrooms'),
  
  getAssessments: () => 
    postgresApi.get('/kru/assessments'),
};
```

**File:** `frontend/lib/kru-api.ts`

---

## Phase 4: Connect Frontend Components (40 minutes)

### 4.1 Connect tab-db-dashboard.tsx (10 minutes)

**Before:** Uses `CLASSROOM_STATS_DEFAULT` mock data

**After:**
```typescript
import { kruApi } from "@/lib/kru-api";
import { useApi } from "@/lib/hooks/useApi";

// In component
const { data: stats, loading, error } = useApi(
  () => kruApi.getHardStats(courseId),
  { onSuccess: (data) => setDisplayStats(data) }
);
```

### 4.2 Connect tab-lesson-plan.tsx (10 minutes)

**Before:** Uses `CURRICULUM_STANDARDS` mock data

**After:**
```typescript
const { data: alignment } = useApi(
  () => kruApi.getCurriculumAlignment(courseId)
);
```

### 4.3 Connect analytics-dashboard.tsx (10 minutes)

**Before:** Uses `MOCK_CLASSROOMS` and `MOCK_EXAMS`

**After:**
```typescript
const { data: classrooms } = useApi(() => kruApi.getClassrooms());
const { data: assessments } = useApi(() => kruApi.getAssessments());
```

### 4.4 Connect Remaining Tabs (10 minutes)

- `tab-assessment.tsx` → `kruApi.getAssessmentGap(courseId)`
- `tab-sro-hub.tsx` → `kruApi.getKnowledgeMap(courseId)`
- `tab-student-learning.tsx` → `kruApi.getBloomHeatmap(courseId)`

---

## Phase 5: Testing & Verification (15 minutes)

### 5.1 Test Each Tab

1. Start backend: `cd backend && uvicorn app.main:app --reload --reload-dir app --reload-dir plugins --reload-dir core_system`
2. Start frontend: `cd frontend && npm run dev`
3. Navigate to each tab and verify:
   - Loading states work
   - Data displays correctly
   - Error handling works

### 5.2 API Endpoint Testing

```bash
# Test endpoints directly
curl http://localhost:8000/api/v1/analytics/hard-stats/{course_id}
curl http://localhost:8000/api/v1/kru/classrooms
```

---

## Files to Create/Modify

| File | Action | Status |
|---|---|---|
| `docs/KRU_PLUGIN_DATA_STORAGE.md` | Add 5 tables | Pending |
| `backend/app/api/v1/kru/router.py` | Create 2 endpoints | Pending |
| `frontend/lib/kru-api.ts` | Create API client | Pending |
| `frontend/components/kru/tabs/tab-db-dashboard.tsx` | Connect API | Pending |
| `frontend/components/kru/tabs/tab-lesson-plan.tsx` | Connect API | Pending |
| `frontend/components/kru/analytics-dashboard.tsx` | Connect API | Pending |
| `frontend/components/kru/tabs/tab-assessment.tsx` | Connect API | Pending |
| `frontend/components/kru/tabs/tab-sro-hub.tsx` | Connect API | Pending |
| `frontend/components/kru/tabs/tab-student-learning.tsx` | Connect API | Pending |

---

## Estimated Timeline

| Phase | Time | Total |
|---|---|---|
| Phase 1: Documentation | 5 min | 5 min |
| Phase 2: API Endpoints | 15 min | 20 min |
| Phase 3: API Client | 10 min | 30 min |
| Phase 4: Connect Components | 40 min | 70 min |
| Phase 5: Testing | 15 min | 85 min |

**Total Estimated Time:** ~1.5 hours

---

## Success Criteria

- [ ] Schema documentation updated with 5 missing tables
- [ ] 2 new API endpoints created and tested
- [ ] KRU API client created with all functions
- [ ] All 6 frontend tabs connected to real API
- [ ] Loading states work correctly
- [ ] Error handling works correctly
- [ ] No mock data remaining in production code
