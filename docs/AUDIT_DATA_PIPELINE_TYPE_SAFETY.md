# Data Pipeline & Type Safety Leakage Audit Report

> **Scope:** KRU Plugin — Backend (`backend/app/api/v1/kru/`, `backend/plugins/kru/`) & Frontend (`frontend/components/kru/`, `frontend/lib/kru-api.ts`, `frontend/app/plugins/kru/workspace/`)

---

## 1. Frontend: Unhandled Null & Field Access Risks

### 1.1 🔴 Critical — `sf-assessment-gap.tsx:47` — Optional chaining on `objective_id` then `.length` on possibly-undefined

```tsx
// @/frontend/components/kru/sub/sf-assessment-gap.tsx:47
lo: g.objective_id?.length <= 8 ? g.objective_id : `LO-${String(idx + 1).padStart(2, "0")}`,
```

**Risk:** `g.objective_id` may be `undefined`. The `?.` protects the `.length` access, but the ternary then evaluates `undefined <= 8` → `false`, so it falls through to the `LO-XX` fallback — **but** `g.objective_id` is also returned directly in the `false` branch, which would be `undefined`. This produces `lo: undefined` in the row data.

**Fix:**
```tsx
lo: (g.objective_id && g.objective_id.length <= 8) ? g.objective_id : `LO-${String(idx + 1).padStart(2, "0")}`,
```

---

### 1.2 🟡 Warning — `sf-item-analysis.tsx:188` — Direct `row.bloom_level` render without fallback

```tsx
// @/frontend/components/kru/sub/sf-item-analysis.tsx:188
{row.bloom_level}
```

**Risk:** If the backend returns `bloom_level: null` or omits the field, React renders nothing (blank cell). Not a crash, but a silent data display issue — the user sees an empty cell with no "N/A" indicator.

**Fix:**
```tsx
{row.bloom_level ?? "—"}
```

---

### 1.3 🟡 Warning — `SmartPreviewPanel.tsx:283` — `BLOOM_LEVELS[obj.bloom_level]` with no null guard

```tsx
// @/frontend/components/kru/upload/SmartPreviewPanel.tsx:283
{BLOOM_LEVELS[obj.bloom_level] || obj.bloom_level}
```

**Risk:** If `obj.bloom_level` is `undefined`, `BLOOM_LEVELS[undefined]` is `undefined`, then `|| obj.bloom_level` evaluates to `undefined`. React renders nothing. Not a crash but silent blank.

**Fix:**
```tsx
{BLOOM_LEVELS[obj.bloom_level ?? ""] || obj.bloom_level ?? "N/A"}
```

---

### 1.4 🟡 Warning — `ScoreMappingModal.tsx:262-264` — `item.bloom_level` truthiness check is safe, but no fallback display

```tsx
// @/frontend/components/kru/upload/ScoreMappingModal.tsx:262-264
{item.bloom_level && (
  <span className="text-[10px] bg-purple-100 text-purple-700 px-1.5 py-0.5 rounded font-medium">
    Bloom: {item.bloom_level}
  </span>
)}
```

**Risk:** This is defensively wrapped. No crash risk. However, if `bloom_level` is an empty string `""`, it evaluates falsy and the badge is hidden — acceptable behavior.

**Verdict:** 🟢 Minor — no fix needed.

---

### 1.5 🟡 Warning — `analytics-dashboard.tsx:149-152` — `.map()` on possibly-null API response with `as any` cast

```tsx
// @/frontend/components/kru/analytics-dashboard.tsx:149-152
const classrooms: string[] = ((classroomsRes as any)?.data?.items || []).map((c: any) => c.name);
const exams: Array<{ id: string; name: string }> = ((examsRes as any)?.data?.items || []).map((b: any) => ({
  id: b.id,
  name: `${b.source_filename || "ชุดข้อสอบ"} (${b.total_items_extracted || 0} ข้อ)`,
```

**Risk:** The `|| []` fallback protects against null. But `c.name` could be `undefined` if the backend item lacks a `name` field. This would insert `undefined` into the `classrooms` array, potentially causing downstream rendering issues.

**Fix:**
```tsx
const classrooms: string[] = ((classroomsRes as any)?.data?.items || []).map((c: any) => c.name ?? "N/A");
```

---

### 1.6 🟢 Minor — `DetailedReportModal.tsx:213` — `ia.bloom_level` accessed with null guard

```tsx
// @/frontend/components/kru/DetailedReportModal.tsx:213-214
const level = ia.bloom_level;
if (!level) continue;
```

**Verdict:** Properly guarded. No fix needed.

---

### 1.7 🟡 Warning — `overview-dashboard.tsx:36` — `.map()` on `studentItems` without null check on `p.student_id`

```tsx
// @/frontend/components/kru/overview-dashboard.tsx:36
const uniqueStudents = new Set(studentItems.map((p: any) => p.student_id)).size;
```

**Risk:** If `student_id` is `undefined` on some items, `Set` will contain `undefined` and inflate the count by 1. Not a crash, but a data accuracy issue.

**Fix:**
```tsx
const uniqueStudents = new Set(studentItems.map((p: any) => p.student_id).filter(Boolean)).size;
```

---

## 2. Backend: Foreign Key Mismatch & Strict Query Traps

### 2.1 🔴 Critical — `scores.py:106` — `ExamBatch.teacher_id == teacher.user_id` mismatch

```python
# @/backend/app/api/v1/kru/scores.py:101-112
batch_res = await db.execute(
    select(ExamBatch).where(
        and_(
            ExamBatch.id == batch_uuid,
            ExamBatch.teacher_id == teacher.user_id,  # ← user_id, not teacher.id
        )
    )
)
```

**Risk:** `ExamBatch.teacher_id` is compared against `teacher.user_id` (a UUID referencing the User table), not `teacher.id` (the Teacher table PK). If `ExamBatch.teacher_id` was intended to store the Teacher's PK, this filter will **always return empty**, causing `_get_exam_batch_items` to raise a 403 error and block all score uploads.

**Fix:** Verify the `ExamBatch.teacher_id` column definition. If it stores `teacher.id`:
```python
ExamBatch.teacher_id == teacher.id,
```
If it stores `teacher.user_id`, the current code is correct but the naming is misleading.

---

### 2.2 🔴 Critical — `scores.py:183` — Same `teacher.user_id` mismatch in `list_exam_batches`

```python
# @/backend/app/api/v1/kru/scores.py:181-186
q = select(ExamBatch).where(
    and_(
        ExamBatch.teacher_id == teacher.user_id,
        ExamBatch.status == "completed",
    )
)
```

**Risk:** Same as 2.1 — if `ExamBatch.teacher_id` stores the Teacher PK, this query returns empty and the frontend's exam batch dropdown will always be empty.

---

### 2.3 🟡 Warning — `scores.py:498-504` — Score analytics query joins `Student` with `isinner=True` — data loss if student record is deleted

```python
# @/backend/app/api/v1/kru/scores.py:498-504
query = select(StudentPerformance).join(
    Student, StudentPerformance.student_id == Student.id, isinner=True
).where(
    and_(
        StudentPerformance.is_active == True,
        Student.teacher_id == teacher.id,
    )
)
```

**Risk:** INNER JOIN means if a `Student` record is deleted (or `teacher_id` drifts), all associated `StudentPerformance` records become invisible. This is a data display loss, not a crash.

**Recommendation:** Use `isouter=True` and move the `teacher_id` filter to a subquery or optional condition.

---

### 2.4 🟡 Warning — `assessment.py:446-456` — Document link check falls back to dropping `teacher_id` filter

```python
# @/backend/app/api/v1/kru/assessment.py:446-456
if linked_count == 0:
    lesson_plan_id = None
    q = select(AssessmentItem).where(AssessmentItem.is_active == True)
```

**Risk:** When `document_id` doesn't match the provided `lesson_plan_id`, the code **drops the `teacher_id` filter entirely** and queries all active assessment items across all teachers. This is a **data leakage** risk — a teacher could see another teacher's assessment items.

**Fix:**
```python
if linked_count == 0:
    lesson_plan_id = None
    q = select(AssessmentItem).where(
        and_(
            AssessmentItem.teacher_id == teacher.id,
            AssessmentItem.is_active == True,
        )
    )
```

---

### 2.5 🟡 Warning — `scores.py:67-68` — Student-classroom match by `Student.classroom == cls.name` (string comparison)

```python
# @/backend/app/api/v1/kru/scores.py:67-68
Student.classroom == cls.name,
```

**Risk:** Matching by classroom **name string** instead of a foreign key is fragile. If the classroom name changes, all student associations break silently. This is a data integrity risk.

---

## 3. Backend-Frontend Contract: Type & Schema Alignment

### 3.1 🔴 Critical — `bloom_taxonomy_level` vs `bloom_level` field name mismatch

**Backend (LearningObjective):**
```python
# @/backend/plugins/kru/models.py — LearningObjective model
bloom_taxonomy_level = Column(Enum(LearningOutcomeLevel), ...)
```

**Backend (AssessmentItem):**
```python
# @/backend/plugins/kru/models.py — AssessmentItem model
bloom_level = Column(String, nullable=True)
cognitive_demand = Column(String, nullable=True)
```

**Backend API response (assessment.py:210):**
```python
"bloom_taxonomy_level": _enum_val(o.bloom_taxonomy_level),  # LearningObjective endpoint
```

**Backend API response (assessment.py:501-502):**
```python
"cognitive_demand": a.cognitive_demand,
"bloom_level": getattr(a, 'bloom_level', None) or a.cognitive_demand,  # AssessmentItem endpoint
```

**Frontend (kru-api.ts):** Uses `bloom_level` consistently across all interfaces.

**Risk:** The frontend always reads `bloom_level`. When fetching LearningObjectives, the backend returns `bloom_taxonomy_level` — the frontend will see `undefined` for `bloom_level`. This affects:
- `sf-assessment-gap.tsx:49` — `g.bloom_level` will be `undefined`, defaults to "Understand"
- Any component that displays LearningObjective bloom data

**Fix (backend):** In the LearningObjective endpoint, add a `bloom_level` alias:
```python
"bloom_level": _enum_val(o.bloom_taxonomy_level),
"bloom_taxonomy_level": _enum_val(o.bloom_taxonomy_level),  # keep for backward compat
```

---

### 3.2 🟡 Warning — Enum serialization: `use_enum_values=True` vs manual `.value` extraction

**Backend schemas (`schemas.py:34`):**
```python
class Config:
    use_enum_values = True
```

**But in API responses (assessment.py:491, 645):**
```python
"assessment_type": _enum_val(a.assessment_type),
"performance_level": p.performance_level.value if p.performance_level and hasattr(p.performance_level, "value") else p.performance_level,
```

**Risk:** Mixed approach — Pydantic schemas use `use_enum_values=True` (returns string values), but manual dict serialization in endpoints uses `_enum_val()` or `.value`. If any endpoint returns a Pydantic schema object directly, enums will be strings. If it returns a manual dict, enums are also strings via `_enum_val()`. The inconsistency is not a bug currently, but it's a maintenance hazard.

**Verdict:** 🟡 Warning — no current bug, but fragile pattern.

---

### 3.3 🟡 Warning — `performance_level` serialization inconsistency

**Backend (scores.py:409):** Stores as `PerformanceLevel` enum
```python
performance_level=perf_level,  # enum value
```

**Backend (assessment.py:645):** Manual serialization
```python
"performance_level": p.performance_level.value if p.performance_level and hasattr(p.performance_level, "value") else p.performance_level,
```

**Frontend:** No explicit `performance_level` type in `kru-api.ts` interfaces — consumed as `any`.

**Risk:** If `performance_level` is `None`, the backend returns `None` (not a string), and the frontend may render `null` or crash if it expects a string.

---

### 3.4 🟡 Warning — `cognitive_demand` vs `bloom_level` dual-field confusion

**Backend (extraction.py:366-367):**
```python
bloom_level=item.get("bloom_level"),
cognitive_demand=item.get("bloom_level"),  # ← same value for both fields
```

**Backend (assessment.py:324-325):**
```python
bloom_val = item.get("bloom_level") or item.get("cognitive_demand")
cog_val = item.get("cognitive_demand") or item.get("bloom_level")
```

**Backend (assessment.py:501-502):**
```python
"cognitive_demand": a.cognitive_demand,
"bloom_level": getattr(a, 'bloom_level', None) or a.cognitive_demand,
```

**Risk:** Both fields store the same value in most cases. The fallback chain `bloom_level || cognitive_demand` works, but if one field is explicitly set to `null` and the other has a value, the `or` fallback works correctly. However, the dual-field pattern is confusing and prone to future drift.

**Recommendation:** Consolidate to a single `bloom_level` field, deprecate `cognitive_demand`.

---

## 4. Pipeline Upsert & Data Duplication Risks

### 4.1 🔴 Critical — `scores.py:404-419` — `StudentPerformance` records created without duplicate check

```python
# @/backend/app/api/v1/kru/scores.py:404-419
perf = StudentPerformance(
    student_id=UUID(r["student_id"]),
    score=r["total_score"],
    ...
)
db.add(perf)
saved_count += 1
```

**Risk:** Every score upload creates **new** `StudentPerformance` records. If a teacher uploads the same score file twice (or re-uploads after correcting a mistake), duplicate records are created. There is no upsert or deduplication by `(student_id, assessment_date, classroom_token)` composite key.

**Fix:** Before `db.add(perf)`, check for existing record:
```python
existing = await db.execute(
    select(StudentPerformance).where(
        and_(
            StudentPerformance.student_id == UUID(r["student_id"]),
            StudentPerformance.classroom_token == classroom_token,
            StudentPerformance.academic_year == academic_year or "",
            StudentPerformance.is_active == True,
        )
    ).limit(1)
)
existing_perf = existing.scalar_one_or_none()
if existing_perf:
    existing_perf.score = r["total_score"]
    existing_perf.max_score = r["max_score"]
    existing_perf.percentage = round(pct, 1)
    existing_perf.performance_level = perf_level
else:
    db.add(perf)
    saved_count += 1
```

---

### 4.2 🔴 Critical — `_save_wave2_exam_items` (extraction.py:336-369) — Creates new `AssessmentItem` without checking `question_body_hash` for duplicates

```python
# @/backend/app/api/v1/kru/extraction.py:336-370
ai = AssessmentItem(
    lesson_plan_id=lp_uuid,
    ...
    question_body_hash=q_body_hash,
    extraction_batch_id=batch_uuid,
    source_type="exam",
    ...
)
db.add(ai)
created += 1
```

**Risk:** The function soft-deletes old items by `extraction_batch_id` (line 284-293), then creates new ones. This is correct **only if** `batch_uuid` is provided. If `batch_uuid` is `None`:
1. The soft-delete is skipped (line 276-281) — good, prevents cross-batch data loss
2. But new items are still created — **duplicates** will be inserted if the same exam is re-processed without a batch_id

**Fix:** Add a hash-based duplicate check before creating:
```python
if q_body_hash:
    dup_check = await db.execute(
        select(AssessmentItem.id).where(
            and_(
                AssessmentItem.lesson_plan_id == lp_uuid,
                AssessmentItem.question_body_hash == q_body_hash,
                AssessmentItem.is_active == True,
            )
        ).limit(1)
    )
    if dup_check.scalar_one_or_none():
        logger.info("Skipping duplicate exam item with hash=%s", q_body_hash)
        continue
```

---

### 4.3 🟡 Warning — `assessment.py:264-383` — `bulkCreateAssessmentItems` upsert is well-structured but has edge cases

The upsert logic matches by `id` first, then by `question_body_hash`. This is good. However:

**Edge case 1:** If `question_text` is empty/whitespace, `q_hash` is `None` (line 310), and the hash-based match is skipped. Items with empty question text will always be created as new.

**Edge case 2:** The `question_body_hash` match (line 312-322) uses `.scalars().all()` then takes `[0]` — if there are multiple existing items with the same hash (from a previous bug), only the first is updated and the rest remain as duplicates.

**Fix for Edge case 2:**
```python
if len(existing_items) > 1:
    # Deactivate extras
    for extra in existing_items[1:]:
        extra.is_active = False
```

---

### 4.4 🟡 Warning — Frontend payload from `useExamUpload.ts` — `extraction_batch_id` may be missing

```tsx
// @/frontend/app/plugins/kru/workspace/_hooks/useExamUpload.ts:149-220
// Payload includes bloom_level but extraction_batch_id depends on caller
```

If `extraction_batch_id` is not included in the payload, the backend upsert in `assessment.py:326-330` sets `extraction_batch_uuid = None`, which means:
1. The soft-delete in `_save_wave2_exam_items` is skipped (good for safety)
2. But the duplicate hash check won't find items from a different batch
3. Items may be duplicated across batches

---

## 5. Risk Assessment Matrix

| # | Dimension | Severity | File | Line(s) | Issue | Impact |
|---|-----------|----------|------|---------|-------|--------|
| 1.1 | Frontend Null | 🔴 Critical | `sf-assessment-gap.tsx` | 47 | `g.objective_id?.length <= 8` — undefined comparison | Silent wrong LO label |
| 2.1 | Backend FK | 🔴 Critical | `scores.py` | 106 | `ExamBatch.teacher_id == teacher.user_id` — possible FK mismatch | Score upload blocked entirely |
| 2.2 | Backend FK | 🔴 Critical | `scores.py` | 183 | Same FK mismatch in `list_exam_batches` | Exam batch dropdown always empty |
| 2.4 | Backend Query | 🔴 Critical | `assessment.py` | 446-456 | Teacher_id filter dropped on fallback | **Data leakage** across teachers |
| 3.1 | Schema Align | 🔴 Critical | `assessment.py` / `kru-api.ts` | 210 / — | `bloom_taxonomy_level` vs `bloom_level` mismatch | Frontend sees undefined for LO bloom |
| 4.1 | Pipeline Upsert | 🔴 Critical | `scores.py` | 404-419 | No duplicate check on StudentPerformance | Duplicate score records on re-upload |
| 4.2 | Pipeline Upsert | 🔴 Critical | `extraction.py` | 336-370 | No hash dedup when batch_id is None | Duplicate exam items |
| 1.2 | Frontend Null | 🟡 Warning | `sf-item-analysis.tsx` | 188 | `row.bloom_level` no fallback | Blank cell display |
| 1.3 | Frontend Null | 🟡 Warning | `SmartPreviewPanel.tsx` | 283 | `BLOOM_LEVELS[obj.bloom_level]` no null guard | Blank bloom badge |
| 1.5 | Frontend Null | 🟡 Warning | `analytics-dashboard.tsx` | 149 | `c.name` could be undefined | Undefined in classrooms array |
| 1.7 | Frontend Null | 🟡 Warning | `overview-dashboard.tsx` | 36 | `p.student_id` could be undefined | Inflated student count |
| 2.3 | Backend Query | 🟡 Warning | `scores.py` | 498-504 | INNER JOIN Student — data loss if student deleted | Score analytics empty |
| 2.5 | Backend Query | 🟡 Warning | `scores.py` | 67-68 | Student-classroom match by name string | Fragile association |
| 3.2 | Schema Align | 🟡 Warning | `schemas.py` / endpoints | 34 / various | Mixed enum serialization patterns | Maintenance hazard |
| 3.3 | Schema Align | 🟡 Warning | `assessment.py` | 645 | `performance_level` None returns null | Frontend null display |
| 3.4 | Schema Align | 🟡 Warning | `extraction.py` / `assessment.py` | 366-367 / 324-325 | `cognitive_demand` vs `bloom_level` dual-field | Confusing, drift risk |
| 4.3 | Pipeline Upsert | 🟡 Warning | `assessment.py` | 312-322 | Hash match returns multiple, only first updated | Residual duplicates |
| 4.4 | Pipeline Upsert | 🟡 Warning | `useExamUpload.ts` | 149-220 | `extraction_batch_id` may be missing | Cross-batch duplicates |
| 1.4 | Frontend Null | 🟢 Minor | `ScoreMappingModal.tsx` | 262-264 | Properly guarded with `&&` | No issue |
| 1.6 | Frontend Null | 🟢 Minor | `DetailedReportModal.tsx` | 213-214 | Properly guarded with `if (!level) continue` | No issue |

---

## 6. Quick-Fix Patches for Critical Issues

### Patch A: Fix `sf-assessment-gap.tsx:47` — undefined comparison

```diff
- lo: g.objective_id?.length <= 8 ? g.objective_id : `LO-${String(idx + 1).padStart(2, "0")}`,
+ lo: (g.objective_id && g.objective_id.length <= 8) ? g.objective_id : `LO-${String(idx + 1).padStart(2, "0")}`,
```

### Patch B: Fix `assessment.py:446-456` — data leakage on fallback

```diff
  if linked_count == 0:
      lesson_plan_id = None
-     q = select(AssessmentItem).where(AssessmentItem.is_active == True)
+     q = select(AssessmentItem).where(
+         and_(
+             AssessmentItem.teacher_id == teacher.id,
+             AssessmentItem.is_active == True,
+         )
+     )
```

### Patch C: Fix `scores.py:404-419` — add duplicate check for StudentPerformance

```python
# Insert before db.add(perf):
existing_perf_res = await db.execute(
    select(StudentPerformance).where(
        and_(
            StudentPerformance.student_id == UUID(r["student_id"]),
            StudentPerformance.classroom_token == classroom_token,
            StudentPerformance.academic_year == academic_year or "",
            StudentPerformance.is_active == True,
        )
    ).limit(1)
)
existing_perf = existing_perf_res.scalar_one_or_none()
if existing_perf:
    existing_perf.score = r["total_score"]
    existing_perf.max_score = r["max_score"]
    existing_perf.percentage = round(pct, 1)
    existing_perf.performance_level = perf_level
    existing_perf.assessment_date = now
else:
    db.add(perf)
    saved_count += 1
```

### Patch D: Fix `extraction.py:336` — add hash dedup when batch_id is None

```python
# Insert before ai = AssessmentItem(...):
if not batch_uuid and q_body_hash:
    dup_res = await db.execute(
        select(AssessmentItem.id).where(
            and_(
                AssessmentItem.lesson_plan_id == lp_uuid,
                AssessmentItem.question_body_hash == q_body_hash,
                AssessmentItem.is_active == True,
            )
        ).limit(1)
    )
    if dup_res.scalar_one_or_none():
        logger.info("Skipping duplicate exam item (hash=%s)", q_body_hash[:12])
        continue
```

### Patch E: Fix `assessment.py:210` — add `bloom_level` alias for LearningObjective

```diff
  items.append({
      ...
      "bloom_taxonomy_level": _enum_val(o.bloom_taxonomy_level),
+     "bloom_level": _enum_val(o.bloom_taxonomy_level),
      ...
  })
```

### Patch F: Verify `ExamBatch.teacher_id` — FK mismatch fix

> **Action Required:** Check `backend/plugins/kru/models.py` for the `ExamBatch.teacher_id` column definition. If it references `Teacher.id`, change `scores.py:106` and `scores.py:183`:

```diff
- ExamBatch.teacher_id == teacher.user_id,
+ ExamBatch.teacher_id == teacher.id,
```

---

## 7. Summary & Recommendations

### Critical (fix immediately):
1. **Data leakage** in `assessment.py:446-456` — teacher filter dropped on fallback (Patch B)
2. **Duplicate score records** in `scores.py:404-419` — no upsert for StudentPerformance (Patch C)
3. **Schema mismatch** `bloom_taxonomy_level` vs `bloom_level` — frontend sees undefined (Patch E)
4. **FK mismatch** `ExamBatch.teacher_id == teacher.user_id` — may block all score uploads (Patch F)
5. **Duplicate exam items** when `batch_id` is None in `_save_wave2_exam_items` (Patch D)

### Warning (fix in next sprint):
6. Consolidate `cognitive_demand` and `bloom_level` into a single field
7. Add fallback displays (`?? "N/A"`) for all bloom_level renders in frontend
8. Change INNER JOIN to LEFT JOIN in score analytics query
9. Add `.filter(Boolean)` to `overview-dashboard.tsx` student count
10. Fix `sf-assessment-gap.tsx:47` undefined comparison (Patch A)

### Minor (monitor):
11. Standardize enum serialization approach (either all `use_enum_values` or all manual `_enum_val`)
12. Consider FK-based classroom-student association instead of name string match
