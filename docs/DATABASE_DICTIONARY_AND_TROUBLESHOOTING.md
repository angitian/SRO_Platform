# SRO Platform V2 — Database Dictionary, Troubleshooting & Maintenance Guide

This document is a comprehensive technical reference for the database architecture of **SRO Platform V2**. It covers all **48 tables** across 8 functional domains, architectural migration histories (Phase 1 & Phase 2), common troubleshooting scenarios, and guidelines for future extensions.

---

## 📚 Table of Contents
1. [Overview & Database Instances](#1-overview--database-instances)
2. [Complete 48-Table Data Dictionary (8 Functional Domains)](#2-complete-48-table-data-dictionary-8-functional-domains)
3. [Architecture Consolidation History](#3-architecture-consolidation-history)
   - [Phase 1: Teacher Profile Consolidation](#phase-1-teacher-profile-consolidation)
   - [Phase 2: Zero-Knowledge Student Data Cleanup](#phase-2-zero-knowledge-student-data-cleanup)
4. [Troubleshooting Guide & Gotchas](#4-troubleshooting-guide--gotchas)
   - [Troubleshooting 1: Missing Required Fields in Async SQLAlchemy](#troubleshooting-1-missing-required-fields-in-async-sqlalchemy)
   - [Troubleshooting 2: Pytest Database Isolation & Fixture Scope](#troubleshooting-2-pytest-database-isolation--fixture-scope)
   - [Troubleshooting 3: Client-Side Decryption Fallbacks](#troubleshooting-3-client-side-decryption-fallbacks)
   - [Troubleshooting 4: SQLite Batch Alterations in Alembic](#troubleshooting-4-sqlite-batch-alterations-in-alembic)
5. [Developer Guidelines for Database Extensions](#5-developer-guidelines-for-database-extensions)

---

## 1. Overview & Database Instances

The SRO Platform V2 database architecture operates across two primary SQLite storage files in local/development environments (and PostgreSQL in production):

1. **Operational Database (`test.db` / PostgreSQL `sro_db`)**:
   - Contains **39 tables** handling core platform logic, user accounts, teacher profiles, classrooms, student records, AI document processing, knowledge graphs, and Kru workspace analytics.
2. **Curriculum Reference Database (`obec_curriculum.db`)**:
   - Contains **9 tables** storing standard Thai OBEC (สพฐ.) national curriculum guidelines, strands, standards, and indicators as a read-only reference system.

---

## 2. Complete 48-Table Data Dictionary (8 Functional Domains)

### Domain 1: User Authentication & Core Framework (4 Tables)
- **`users`**: User identity, login credentials (bcrypt hash), role (`admin`, `school_admin`, `teacher`, `viewer`), and active status.
- **`user_plugin_settings`**: Encrypted API keys, LLM provider choices, and custom plugin settings per user.
- **`projects`**: Workspace projects organizing documents, extractions, and knowledge graphs.
- **`documents`**: Uploaded source files (PDFs, images), page counts, extraction hashes, token consumption, and cost THB calculations.

### Domain 2: Consolidated Teacher & School Context (2 Tables)
- **`schools`**: School directory, SMIS 10-digit codes, and `school_mode_enabled` flag for tenant isolation.
- **`teachers`**: Single Source of Truth for teacher profiles (`id` PK, `user_id` FK -> `users.id` 1-to-1, `school_id` FK -> `schools.id`, `teacher_code`, `academic_rank`, `subjects`, `academic_levels`).

### Domain 3: Zero-Knowledge Cryptography & Key Management (3 Tables)
- **`teacher_encryption_keys`**: Stores active/previous client-generated AES-GCM key hashes and versions for individual teachers.
- **`school_encryption_keys`**: Master school-mode encryption key metadata for multi-teacher access under school mode.
- **`key_migration_logs`**: Audit trail of key rotation events and student record re-encryption counts.

### Domain 4: Kru Academic Workspace (8 Tables)
- **`classrooms`**: Classroom definitions (grade level, room name e.g., "ป.4/1", semester, academic year).
- **`classroom_subjects`**: Subject mappings linked to classrooms and academic years.
- **`teacher_classroom_assignments`**: Teacher assignment records indicating primary or co-teacher roles for specific classrooms.
- **`academic_contexts`**: Core academic parameters (subject area, grade level, curriculum standards) binding lesson plans and exams.
- **`lesson_plans`**: Extracted lesson plan headers, titles, duration minutes, objectives, and teaching methods.
- **`learning_objectives`**: Behavioral learning objectives categorized by Bloom's Taxonomy levels and OBEC indicators.
- **`assessment_items`**: Exam questions, choices JSON, correct answer keys, Bloom's levels, and OBEC indicators.
- **`kru_assessment_maps`**: Mapping table linking assessment items to classrooms, grade thresholds, and max points.

### Domain 5: Student Records & Performance (3 Tables)
- **`students`**: Zero-Knowledge student records (`anonymized_id` HMAC-SHA256, `encrypted_name` AES-GCM, `encrypted_student_id`, `encryption_key_version`, `teacher_id`, `school_id`). Plaintext `first_name` and `last_name` are set to `nullable=True` (Zero-Knowledge rule).
- **`student_performances`**: Individual student score records, performance levels, percentage, and composite query tokens.
- **`ai_narrative_dataset`**: Anonymized qualitative data extracts for AI academic diagnostic generation.

### Domain 6: AI Document Processing & Ingestion Pipeline (4 Tables)
- **`text_chunks`**: Document text chunks sliced for LLM context processing (section titles, page ranges, token counts).
- **`extraction_runs`**: Execution log of LLM extraction jobs (model name, provider, status, parameters, error tracebacks).
- **`exam_batches`**: Uploaded exam document processing batches.
- **`score_analysis_reports`**: Detailed classroom score analytics reports, item analysis JSON, and group summary metrics.

### Domain 7: SRO Knowledge Graph Engine (6 Tables)
- **`entities`**: Concept nodes extracted from lesson plans or documents (concept name, domain, synonyms, confidence score).
- **`sros`**: Knowledge triples (Subject - Relationship - Object) extracted by LLM.
- **`knowledge_graph`**: Graph structure storing node connection weights and density scores.
- **`kru_sro_relationships`**: Bridge table connecting Kru workspace exam questions/lesson plans to the master SRO Knowledge Graph.
- **`taxonomy_cache`**: Hash cache for LLM Bloom's Taxonomy and OBEC indicator analysis to avoid redundant API calls.
- **`kru_metadata`**: General key-value store for Kru plugin configuration.

### Domain 8: OBEC National Curriculum Reference DB (`obec_curriculum.db` - 9 Tables)
- **`standards`**: National OBEC learning standards per subject and curriculum year.
- **`indicators`**: Specific indicators categorized by grade levels (e.g., ว 1.1 ป.4/1).
- **`core_content`**: Core curriculum contents and technical subject keywords.
- **`learner_quality`**: Expected learner qualities per key stage.
- **`skills_glossary`**: Glossary of academic and 21st-century skills.
- **`curriculum_structure`**: National standard time allocation per subject.
- **`assessment_governance`**: National guidelines for student evaluation and grading.
- **`governance_glossary`**: Quality assurance and evaluation glossary.
- **`curriculum_metadata`**: Reference DB versioning information.

---

## 3. Architecture Consolidation History

### Phase 1: Teacher Profile Consolidation
- **Objective:** Eliminate redundancy between `teacher_profiles` (Core) and `teachers` (Kru Plugin).
- **Implementation:**
  - `Teacher` model (`backend/plugins/kru/models.py`) updated as Single Source of Truth.
  - Added `teacher_code` (VARCHAR(50)) and `academic_rank` (VARCHAR(100)).
  - `User.teacher` relationship updated to link directly to `Teacher`.
  - `backend/app/models/teacher_profile.py` converted to backward-compatibility re-export wrapper (`TeacherProfile = Teacher`).
  - Created Alembic migration `merge_teacher_profile_into_teachers.py`.

### Phase 2: Zero-Knowledge Student Data Cleanup
- **Objective:** Enforce Zero-Knowledge Student Rule 100% by removing plaintext PII dependencies.
- **Implementation:**
  - `Student` model (`backend/plugins/kru/models.py`) updated to make `first_name`, `last_name`, and `student_id` `nullable=True`.
  - Created Alembic migration `drop_student_plaintext_names.py`.
  - Refactored backend ingestion (`/api/v1/students`) to eliminate dummy plaintext name assignments.
  - Refactored entity lookup queries in `assessment.py` and `analytics/__init__.py` to select `Student.anonymized_id`.

---

## 4. Troubleshooting Guide & Gotchas

### Troubleshooting 1: Missing Required Fields in Async SQLAlchemy
- **Symptom:** `sqlite3.IntegrityError: NOT NULL constraint failed: lesson_plans.academic_context_id` or `lesson_plans.duration_minutes`.
- **Root Cause:** When instantiating SQLAlchemy models in tests or API endpoints, required foreign keys or columns defined with `nullable=False` were omitted.
- **Solution:** Always verify required model columns in `docs/DATABASE_SCHEMA.md`. For `LessonPlan`, ensure `academic_context_id` and `duration_minutes` are supplied during instantiation.

### Troubleshooting 2: Pytest Database Isolation & Fixture Scope
- **Symptom:** API tests returning `401 Unauthorized` or missing records even when fixtures insert data into `db_session`.
- **Root Cause:** `client` fixture creating a separate temporary SQLite file while fixtures write to `db_session`.
- **Solution:** Ensure `client` fixture in `backend/tests/conftest.py` overrides all 4 database session dependencies (`get_database_session`, `get_db_session`, `get_db`, `utils_get_db_session`) to yield `db_session`.

### Troubleshooting 3: Client-Side Decryption Fallbacks
- **Symptom:** Frontend student names displaying `""` or triggering decryption errors.
- **Root Cause:** Teacher key missing in browser `keyring` or key version mismatch.
- **Solution:** Always implement client-side fallback rendering in TSX components:
  ```tsx
  displayName: realName || student.anonymized_id || "นักเรียน [Anonymized]"
  ```

### Troubleshooting 4: SQLite Batch Alterations in Alembic
- **Symptom:** `NotImplementedError: ALTER TABLE ... ALTER COLUMN` when running migrations on SQLite.
- **Root Cause:** SQLite does not support direct `ALTER COLUMN` statements natively.
- **Solution:** Always use Alembic's batch operations context manager:
  ```python
  with op.batch_alter_table('students', schema=None) as batch_op:
      batch_op.alter_column('first_name', existing_type=sa.String(length=100), nullable=True)
  ```

---

## 5. Developer Guidelines for Database Extensions

When extending the database schema with new tables or columns:
1. **Audit First:** Inspect [docs/DATABASE_SCHEMA.md](file:///c:/Users/admin/Downloads/Project/SRO_app_V2/docs/DATABASE_SCHEMA.md) and check `.agents/AGENTS.md` rules.
2. **Single Profile Rule:** Never create standalone teacher profile tables. Link to `teachers.id` via `Teacher.user_id`.
3. **Zero-Knowledge Student Data:** Never add plaintext student name fields. Store encrypted ciphertexts (`encrypted_name`) and use HMAC `anonymized_id`.
4. **Soft Delete & Scope Isolation:** Include `is_active = Column(Boolean, default=True)` and `teacher_id` / `school_id` FK on all new domain tables.
5. **Contract Verification:** Keep FastAPI Pydantic schemas in sync with frontend TypeScript interfaces, and run `pytest` to confirm 100% pass rate.
