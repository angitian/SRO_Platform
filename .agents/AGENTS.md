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
