# Project Rules & Guidelines for SRO Platform V2

## 🗄️ Database Architecture & Schema Integrity Rules

1. **Mandatory Schema Audit & Verification**:
   - Before making any changes to database models (`backend/app/models/`, `backend/plugins/*/models.py`), Alembic migrations (`backend/alembic/`), or DB-interacting API endpoints, you MUST inspect and strictly adhere to the Single Source of Truth database blueprint located at [docs/DATABASE_SCHEMA.md](file:///c:/Users/admin/Downloads/Project/SRO_app_V2/docs/DATABASE_SCHEMA.md).

2. **Single Teacher Profile Rule**:
   - Use `Teacher` (`backend/plugins/kru/models.py`) as the unique entity for teacher profiles.
   - Do NOT recreate or reference `teacher_profiles` as an independent entity. `Teacher.user_id` links 1-to-1 with `users.id`.

3. **Zero-Knowledge Student Rule**:
   - The `students` table must NEVER store plaintext `first_name` or `last_name`.
   - Use `anonymized_id` and `encrypted_name` / `encrypted_student_id` only.

4. **Soft Delete & Scope Isolation Rule**:
   - Always filter queries with `is_active == True` and scope records by `teacher_id` or `school_id` where applicable.

5. **API & Data Contract Alignment**:
   - Ensure backend Pydantic response schemas (`TeacherProfileRead`, etc.) match frontend TypeScript interfaces 100%.

6. **Zero-Data-Loss & Alembic Migration Rule**:
   - NEVER execute destructive database scripts (e.g., `DROP TABLE`, `recreate_kru_tables.py`) on non-testing databases.
   - ALWAYS run `python scripts/backup_db.py` prior to applying schema modifications.
   - ALWAYS use Alembic migrations (`alembic revision --autogenerate` and `alembic upgrade head`) for schema evolution to guarantee zero data loss.

## 🔗 API URL & Proxy Rules

7. **No Trailing Slash in Frontend API URLs**:
   - In `frontend/lib/kru-api.ts` and `frontend/lib/api.ts`, ALL API paths must NOT end with `/`.
   - Wrong: `postgresApi.get('documents/', ...)` → causes Next.js proxy 307/308 redirect which drops `Authorization` header → 401.
   - Correct: `postgresApi.get('documents', ...)`.
   - Backend routers with `@router.get("/")` must also add `@router.get("")` alias to support both formats.

8. **Test Through Proxy, Not Direct**:
   - When testing API endpoints, test via `http://localhost:3000/api/v1/...` (Next.js proxy), NOT `http://localhost:8000/api/v1/...` (direct backend).
   - The proxy can strip headers on redirects — direct tests won't catch this.

## 🆔 UUID Format Consistency Rules

9. **Always Query UUID Columns with Both Formats**:
   - SQLite stores UUIDs as strings. Some tables store with hyphens (36 chars), others without (32 chars).
   - NEVER query UUID columns with raw strings: `AssessmentItem.document_id == document_id` (WRONG).
   - ALWAYS convert to `uuid.UUID` first and query both formats:
     ```python
     doc_uuid = uuid.UUID(document_id)
     AssessmentItem.document_id.in_([str(doc_uuid), doc_uuid.hex])
     ```
   - This applies to ALL UUID columns: `document_id`, `lesson_plan_id`, `teacher_id`, `project_id`, etc.

10. **Soft Delete Scope Isolation**:
    - When soft-deleting `AssessmentItem` records, ALWAYS include `document_id` in the filter criteria to prevent cross-document deactivation.
    - Use `AssessmentItem.document_id.in_([str(doc_uuid), doc_uuid.hex])` in soft-delete queries.
    - NEVER soft-delete by `lesson_plan_id` alone — this can deactivate items from other documents sharing the same lesson plan.
