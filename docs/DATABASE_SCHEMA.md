# SRO Platform V2 Database Schema Blueprint
**Single Source of Truth for Database Architecture**

This document serves as the authoritative blueprint for the database schema, entity relationships, and core architectural constraints across the SRO Platform V2 codebase.

---

## 🏛️ Core Architectural Rules (กฎเหล็กทางสถาปัตยกรรม)

### 1. Single Teacher Profile Rule (หลักการประวัติครูจุดเดียว)
* **Principle:** All teacher profile information MUST reside exclusively in the `teachers` table (`backend/plugins/kru/models.py`). The legacy `teacher_profiles` table is DEPRECATED and merged.
* **Primary Key & Identity:** `teachers.id` (UUID) is the unique primary key referenced by all plugin domain entities (`lesson_plans`, `classrooms`, `score_analysis_reports`, `assessment_items`, `students`, etc.).
* **User Linkage:** `teachers.user_id` (UUID, UNIQUE, NOT NULL) links 1-to-1 with `users.id`.
* **Required Attributes:** `teachers` must store both personal identification (`first_name`, `last_name`, `email`, `employee_id`/`teacher_code`, `academic_rank`) and school context (`school_id`, `department`, `subjects`, `academic_levels`).

### 2. Zero-Knowledge Student Rule (หลักความปลอดภัยข้อมูลผู้เรียน Zero-Knowledge)
* **Principle:** Plaintext Personally Identifiable Information (PII) of students (`first_name`, `last_name`, raw student ID) MUST NEVER be stored, logged, or required in database queries or API payloads.
* **Encrypted Storage:** Student PII is encrypted on the client side (browser) using Web Crypto API (AES-256-GCM) and saved in `students.encrypted_name` and `students.encrypted_student_id`.
* **Anonymized Identity:** Database searches and UI representations use `students.anonymized_id` (generated via HMAC-SHA256).
* **Legacy Columns:** Plaintext columns (`first_name`, `last_name`) in `students` must not be enforced as NOT NULL or queried directly.

### 3. Soft Delete & Scope Filtering Rule (หลักการกรองสิทธิ์และ Soft Delete)
* **Principle:** Every database query involving exam questions, lesson plans, student scores, and classrooms MUST include:
  1. Soft delete check: `is_active == True` (or `is_deleted == False`).
  2. Scope isolation: `teacher_id == current_teacher.id` (or appropriate `school_id` / `classroom_id` scope derived from user context).

---

## 🗄️ Consolidated Table Schemas

### 1. Core User & Teacher Entities

#### `users` (Core Authentication)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID | PK, default=uuid4 | Unique user identifier |
| `email` | VARCHAR(255) | Unique, Index, NOT NULL | User login email |
| `username` | VARCHAR(50) | Unique, Index, NOT NULL | User login name |
| `password_hash` | VARCHAR(255) | NOT NULL | Bcrypt password hash |
| `full_name` | VARCHAR(100) | NOT NULL | Display name |
| `role` | VARCHAR(20) | Default='teacher', CHECK `ck_users_role` | `admin`, `school_admin`, `teacher`, `viewer`, `mep_head`, `academic_head`, `director` (RBAC v2 — migration `rbac_v2_roles_and_teacher_fields`) |
| `is_active` | BOOLEAN | Default=True | Account active flag |
| `is_superuser` | BOOLEAN | Default=False | Superuser privilege flag |
| `created_at` | DATETIME | Default=now() | Creation timestamp |

#### `teachers` (Consolidated Teacher Profile - Single Source of Truth)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID | PK, default=uuid4 | Unique teacher identifier |
| `user_id` | UUID | FK -> `users.id`, Unique, NOT NULL | 1-to-1 user linkage |
| `school_id` | UUID | FK -> `schools.id`, NOT NULL | Associated school ID |
| `first_name` | VARCHAR(100) | NOT NULL | Teacher first name |
| `last_name` | VARCHAR(100) | NOT NULL | Teacher last name |
| `email` | VARCHAR(255) | Unique, NOT NULL | Contact email |
| `employee_id` | VARCHAR(50) | Unique | Teacher / Civil servant code |
| `teacher_code` | VARCHAR(50) | Index | Alias for civil servant code |
| `department` | VARCHAR(100) | Nullable | Subject department |
| `program_type` | VARCHAR(20) | Nullable | Program scope: `regular`/`mep`/`ep` — MEP head scope isolation (RBAC v2, migration `rbac_v2_roles_and_teacher_fields`) |
| `academic_rank` | VARCHAR(100) | Nullable | Academic rank (วิทยฐานะ) |
| `subjects` | JSON | Nullable | Array of subjects taught |
| `academic_levels` | JSON | Nullable | Array of academic levels taught |
| `years_of_experience` | INTEGER | Nullable | Teaching experience in years |
| `is_active` | BOOLEAN | Default=True | Status flag |
| `created_at` | DATETIME | Default=now() | Creation timestamp |

#### `schools` (School Context & Compliance)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID | PK, default=uuid4 | Unique school identifier |
| `name` | VARCHAR(255) | NOT NULL | School name |
| `code` | VARCHAR(50) | Unique, Index | 10-digit SMIS school ID |
| `school_mode_enabled` | BOOLEAN | Default=False | RLS / School mode flag |
| `is_active` | BOOLEAN | Default=True | Status flag |

---

### 2. Student & Performance Entities (Zero-Knowledge Privacy)

#### `students` (Student Records)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID | PK, default=uuid4 | Unique record ID |
| `school_id` | UUID | FK -> `schools.id`, NOT NULL | School reference |
| `teacher_id` | UUID | FK -> `teachers.id`, Index | Primary teacher reference |
| `anonymized_id` | VARCHAR(50) | Unique, Index, NOT NULL | HMAC-SHA256 anonymized ID |
| `encrypted_name` | TEXT | Nullable | Client-side AES-256-GCM name |
| `encrypted_student_id` | TEXT | Nullable | Client-side AES-256-GCM student ID |
| `encryption_key_version` | INTEGER | Default=1 | Key version |
| `grade_level` | INTEGER | NOT NULL | Grade level (1-12) |
| `classroom` | VARCHAR(20) | NOT NULL | Classroom token (e.g. ป.4/1) |
| `is_active` | BOOLEAN | Default=True | Status flag |

#### `student_performances` (Assessment Outcomes)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID | PK, default=uuid4 | Unique score record ID |
| `student_id` | UUID | FK -> `students.id`, NOT NULL | Student reference |
| `lesson_plan_id` | UUID | FK -> `lesson_plans.id` | Associated lesson plan |
| `assessment_item_id` | UUID | FK -> `assessment_items.id` | Associated exam question |
| `score` | FLOAT | NOT NULL | Achieved score |
| `max_score` | FLOAT | NOT NULL | Maximum score |
| `percentage` | FLOAT | NOT NULL | Percentage score |
| `performance_level` | VARCHAR(20) | NOT NULL | Needs Improvement / Fair / Good / Excellent |
| `composite_token` | VARCHAR(50) | Index, NOT NULL | De-anonymized query token |
| `grade_level` | INTEGER | Index | Plaintext grade level for analytics |
| `classroom_token` | VARCHAR(20) | Index | Plaintext classroom for analytics |
| `academic_year` | VARCHAR(10) | Index | Academic year |
| `subject_code` | VARCHAR(20) | Index | Subject area code |
| `is_active` | BOOLEAN | Default=True | Status flag |

---

### 3. Kru Workspace & Content Entities

#### `classrooms` (Classroom Definitions)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID | PK, default=uuid4 | Unique classroom ID |
| `school_id` | UUID | FK -> `schools.id`, NOT NULL | School reference |
| `teacher_id` | UUID | FK -> `teachers.id`, NOT NULL | Assigned teacher |
| `name` | VARCHAR(100) | NOT NULL | Room name (e.g., "ม.1/1") |
| `grade_level` | INTEGER | NOT NULL | Grade level (1-12) |
| `semester` | VARCHAR(20) | NOT NULL | Semester (e.g. "1") |
| `academic_year` | VARCHAR(10) | NOT NULL | Academic year (e.g. "2567") |
| `is_active` | BOOLEAN | Default=True | Status flag |

#### `lesson_plans` (Lesson Plans)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID | PK, default=uuid4 | Unique plan ID |

### 3b. Timetable Entities (M5/M6 — migration `timetable_tables`, feature docs/v2/features/timetable.md)

> **3-layer non-destructive stack:** `timetable_entries` = Layer 1 frozen master (generated by OR-Tools CP-SAT from `timetable_lesson_blocks`, published via `timetable_publish_logs`). Daily instances are materialized separately in `daily_schedule_instances` (Mission Control — M10). `substitute_logs` = Substitute Workload Ledger (sro 2.01 มิติ 2).
> **N-teacher activity blocks (engineering checkpoint #1):** blocks with `grade_group` (ลูกเสือ/ชุมนุม/โฮมรูม) carry `class_teachers` (JSON array) — ALL bound teachers lock to the same slot in the solver; each teacher's workload = 1 period/week constant.

#### `timetable_lesson_blocks` (Master Block Definitions)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID | PK, default=uuid4 | Unique block ID |
| `school_id` | UUID | FK -> `schools.id`, NOT NULL | School reference |
| `teacher_id` | UUID | FK -> `teachers.id`, NOT NULL | Primary teacher |
| `secondary_teacher_id` | UUID | FK -> `teachers.id`, Nullable | Co-teaching partner (MEP/EP ครูคู่) |
| `class_teachers` | JSON | Nullable | Array of Teacher UUIDs — N-teacher activity blocks |
| `classroom_id` | UUID | FK -> `classrooms.id`, NOT NULL | Classroom |
| `subject_area` | VARCHAR(100) | NOT NULL | Subject (e.g. "mathematics") |
| `periods_per_week` | INTEGER | NOT NULL | Weekly periods |
| `is_double_period` | BOOLEAN | Default=False | Double-period flag |
| `fixed_day` | INTEGER | Nullable | Pre-locked day 1–5 (จ–ศ) |
| `fixed_period` | INTEGER | Nullable | Pre-locked period 1–8 |
| `is_homeroom` | BOOLEAN | Default=False | Homeroom block (→ auto-assign is_primary) |
| `grade_group` | VARCHAR(20) | Nullable | Grade band: `primary_low`/`primary_high`/`lower_secondary`/`upper_secondary` |
| `is_active` | BOOLEAN | Default=True | Soft-delete flag |

#### `timetable_entries` (Layer 1 Frozen Master)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID | PK, default=uuid4 | Unique entry ID |
| `school_id` | UUID | FK -> `schools.id`, NOT NULL | School reference |
| `academic_year` | VARCHAR(10) | NOT NULL | Academic year |
| `semester` | VARCHAR(10) | NOT NULL | Semester |
| `day_of_week` | INTEGER | NOT NULL | 1–5 (จ–ศ) |
| `period_number` | INTEGER | NOT NULL | 1–8 |
| `lesson_block_id` | UUID | FK -> `timetable_lesson_blocks.id`, NOT NULL | Source block |
| `classroom_id` | UUID | FK -> `classrooms.id`, NOT NULL | Classroom (denormalized) |
| `teacher_id` | UUID | FK -> `teachers.id`, NOT NULL | Primary teacher (denormalized) |
| `secondary_teacher_id` | UUID | FK -> `teachers.id`, Nullable | Co-teacher (denormalized) |
| `is_active` | BOOLEAN | Default=True | Soft-delete flag |

Unique constraints: `uq_timetable_entry_classroom_slot` (classroom_id, day_of_week, period_number, year, semester) · `uq_timetable_entry_teacher_slot` (teacher_id, …) · `uq_timetable_entry_secondary_slot` (secondary_teacher_id, …) — NULLs distinct, so co-teacher guard is best-effort; multi-teacher collisions enforced by solver.

#### `timetable_publish_logs` (Publish Audit)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID | PK, default=uuid4 | Unique log ID |
| `school_id` | UUID | FK -> `schools.id`, NOT NULL | School reference |
| `academic_year` | VARCHAR(10) | NOT NULL | Academic year |
| `semester` | VARCHAR(10) | NOT NULL | Semester |
| `published_by` | UUID | FK -> `users.id`, NOT NULL | Publisher |
| `entries_count` | INTEGER | NOT NULL | Number of entries |
| `constraints_snapshot` | JSON | Nullable | Solver input snapshot (audit) |
| `result` | VARCHAR(20) | Nullable | OPTIMAL/FEASIBLE/INFEASIBLE |
| `created_at` | DATETIME | Default=now() | Publish time |

#### `substitute_logs` (Substitute Workload Ledger)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID | PK, default=uuid4 | Unique log ID |
| `school_id` | UUID | FK -> `schools.id`, NOT NULL | School reference |
| `original_teacher_id` | UUID | FK -> `teachers.id`, NOT NULL | Teacher being substituted |
| `substitute_teacher_id` | UUID | FK -> `teachers.id`, NOT NULL | Substitute teacher |
| `timetable_entry_id` | UUID | FK -> `timetable_entries.id`, NOT NULL | Affected slot |
| `date` | DATETIME | NOT NULL | Substitution date |
| `period` | INTEGER | NOT NULL | Period number |
| `reason` | TEXT | Nullable | Reason |
| `status` | VARCHAR(20) | Default='pending' | `pending`/`approved`/`rejected` |
| `approved_by` | UUID | FK -> `users.id`, Nullable | Approver |
| `approved_at` | DATETIME | Nullable | Approval time |
| `is_active` | BOOLEAN | Default=True | Soft-delete flag |

### 3c. Academic Mission Control Entities (M10 core — migration `mission_control_tables`)

> **3-layer non-destructive stack** (ADR-0017): `academic_calendar_events` (Layer 2 overlay) → suppresses slots into `daily_schedule_instances` + `lost_teaching_periods` (deficit ledger). `teacher_action_tasks` (Layer 3) comes from GovDoc/SmartDoc or manual. **Idempotency (checkpoint #2):** the nightly generator only updates instances with `operational_status='SCHEDULED'`; manual overrides (SUBSTITUTED/CANCELLED/attendance_checked) are never overwritten.

#### `academic_calendar_events` (Layer 2)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID | PK | Event ID |
| `school_id` | UUID | FK -> `schools.id`, NOT NULL | School |
| `academic_year`/`term` | VARCHAR | NOT NULL | Term binding |
| `title` | VARCHAR(255) | NOT NULL | Event title |
| `event_type` | VARCHAR(20) | NOT NULL | `HOLIDAY`/`CEREMONY`/`EXAM_PERIOD`/`ACTIVITY` |
| `start_date`/`end_date` | DATETIME | NOT NULL | Date range |
| `start_period_num`/`end_period_num` | INTEGER | Nullable | NULL = whole day |
| `affects_teaching` | BOOLEAN | Default=True | Suppresses slots |
| `affected_grade_levels` | JSON | Nullable | Band filter (primary_low…upper_secondary) |
| `event_metadata` | JSON | Nullable | `smartdoc_id` dedupe anchor |
| `is_active` | BOOLEAN | Default=True | Soft-delete |

#### `daily_schedule_instances` (Rolling Horizon)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID | PK | Instance ID |
| `school_id` | UUID | FK -> `schools.id`, NOT NULL | School |
| `calendar_date` | DATETIME | NOT NULL | Concrete date |
| `slot_index` | INTEGER | NOT NULL | Period 1–8 |
| `class_id` | UUID | FK -> `classrooms.id`, NOT NULL | Classroom |
| `subject_id` | VARCHAR(100) | Nullable | Subject area |
| `assigned_teacher_id` | UUID | FK -> `teachers.id`, NOT NULL | Master teacher |
| `actual_teacher_id` | UUID | FK -> `teachers.id`, Nullable | Substitute resolved |
| `room_id` | VARCHAR(100) | Nullable | Room |
| `operational_status` | VARCHAR(30) | Default='SCHEDULED' | SCHEDULED/SUPPRESSED_BY_EVENT/SUBSTITUTED/COMPLETED/CANCELLED |
| `event_disruption_id` | UUID | FK -> events, Nullable | Source event |
| `attendance_checked` | BOOLEAN | Default=False | Checked → protected from overwrite |

UNIQUE(`calendar_date`, `slot_index`, `class_id`).

#### `course_pacing_trackers` (Pacing + 80% Hours)
UNIQUE(class_id, subject_id, academic_year, term). Columns: `mandated_total_periods` (40), `min_attendance_threshold_pct` (80), `total_scheduled/lost/actual_taught/made_up_periods`, `expected/actual_verified_milestone`, `pacing_status` (ON_TRACK/BEHIND/AT_RISK_HOURS). Projected Effective = Taught + Remaining − Suppressed + Make-up.

#### `lost_teaching_periods` (Deficit Ledger)
`tracker_id` FK -> course_pacing_trackers (CASCADE), `disrupted_date`, `slot_index`, `reason`, `event_id`, `is_made_up`, `make_up_date`, `make_up_slot_index`.

#### `teacher_action_tasks` (Layer 3 Checklist)
`school_id`, `teacher_id` FK -> teachers, `title`, `task_category` (PP5_SUBMISSION/EXAM_PREP/PROJECT_REPORT/DUTY), `due_datetime`, `source_smartdoc_id` (school_documents.id), `source_document_title`, `is_completed`, `completed_at`, `reminder_days_before` (3).

### 3d. Notifications (Phase 3 — migration `notifications_table`)

#### `notifications` (In-app hub)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID | PK | Notification ID |
| `user_id` | UUID | FK -> `users.id`, NOT NULL | Recipient (user-scoped) |
| `school_id` | UUID | FK -> `schools.id`, Nullable | School context |
| `type` | VARCHAR(30) | NOT NULL | `timetable`/`substitute`/`task`/`event`/`system` |
| `title` | VARCHAR(255) | NOT NULL | Short title |
| `body` | VARCHAR(2000) | Nullable | Detail |
| `ref_type` | VARCHAR(30) | Nullable | Source kind (deep link) |
| `ref_id` | UUID | Nullable | Source record id |
| `read_at` | DATETIME | Nullable | Read timestamp |
| `is_active` | BOOLEAN | Default=True | Soft-delete |

### 3e. GovDoc Archive (M4 — migration `school_documents_table`)

#### `school_documents` (Master Document Archive)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID | PK | Document ID |
| `school_id` | UUID | FK -> `schools.id`, NOT NULL | School |
| `template_id` | UUID | Nullable | `document_templates` (BYOT M2 — later) |
| `doc_number` | VARCHAR(100) | Nullable | e.g. ศธ 04001/ว 123 |
| `doc_date` | DATETIME | Nullable | Document date |
| `title` | VARCHAR(500) | NOT NULL | Title |
| `signer_name`/`signer_position` | VARCHAR(200) | Nullable | Signer |
| `status` | VARCHAR(20) | Default='draft' | draft/pending_signature/signed/archived |
| `extracted_data` | JSON | Nullable | GovDoc canonical JSON |
| `signed_file_url` | VARCHAR(500) | Nullable | Signed PDF |
| `created_by` | UUID | FK -> `users.id`, Nullable | Creator |

| `school_id` | UUID | FK -> `schools.id`, NOT NULL | School reference |
| `teacher_id` | UUID | FK -> `teachers.id`, NOT NULL | Creator teacher |
| `academic_context_id` | UUID | FK -> `academic_contexts.id` | Academic context |
| `title` | VARCHAR(500) | NOT NULL | Plan title |
| `subject_area` | VARCHAR(100) | NOT NULL | Subject area |
| `grade_level` | INTEGER | NOT NULL | Grade level |
| `unit_number` / `unit_title` | INTEGER / VARCHAR(255) | Nullable | Unit (บทที่) mapping — term-backbone anchor (Decision B3) |
| `obec_strand_name` / `obec_standard_codes` / `obec_indicator_ids` / `obec_curriculum_year` | VARCHAR / JSON / JSON / INTEGER | Nullable | OBEC curriculum binding |
| `sections` | JSON | Nullable | Structured sections `[{section_key, section_type, title, content_markdown, order}]` — enables section-level HITL editing & regeneration (Decision B1) |
| `version` | INTEGER | Default=1, NOT NULL | Plan version for revision history (Decision B2) |
| `derived_from_plan_id` | UUID | FK -> `lesson_plans.id`, Nullable | Lineage to the source plan (Decision B2) |
| `review_status` | VARCHAR(20) | Default='pending_review', Index | `pending_review` / `needs_review` / `verified` (Decision C1) |
| `verified_at` | DATETIME | Nullable | When the teacher verified the plan (Decision C1) |
| `reviewed_by` | UUID | Nullable | User.id who verified (audit, Decision C1) |
| `is_active` | BOOLEAN | Default=True | Status flag |

#### `assessment_items` (Exam Questions)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID | PK, default=uuid4 | Unique question ID |
| `teacher_id` | UUID | FK -> `teachers.id`, Index | Creator teacher |
| `lesson_plan_id` / `document_id` | UUID / VARCHAR(36) | FK/Nullable | Source lineage (document_id is String(36) for SQLite UUID compat) |
| `extraction_batch_id` | UUID | FK -> `exam_batches.id` | Which extraction batch produced this item |
| `source_type` | VARCHAR(30) | Default='manual', Index | `lesson_plan` / `exam` / `manual` |
| `question_no` / `question_body` | INTEGER / TEXT | Nullable | Atomic question (schema v1.2) |
| `question_type_v2` | VARCHAR(30) | Default='multiple_choice' | Type |
| `choices` | JSON | Nullable | Options JSON |
| `choices_reference` / `common_choices` | VARCHAR / JSON | Nullable | Grouped-choices reference (matching) |
| `correct_answer` | TEXT | Nullable | Correct answer key |
| `bloom_level` | VARCHAR(30) | Index | Bloom's taxonomy level |
| `difficulty_label` | VARCHAR(20) | Index | `easy` / `medium` / `hard` |
| `obec_indicators` | JSON | Nullable | OBEC indicator codes |
| `parent_context_type` / `parent_context_markdown` / `parent_image_b64` | VARCHAR / TEXT / TEXT | Nullable | Flattened passage/table/image context |
| `review_status` | VARCHAR(20) | Default='pending_review', Index | `pending_review` / `needs_review` / `verified` |
| `verification_report` | JSON | Nullable | Deterministic/LLM verifier result `{score, passed, checks}` (Decision C2) |
| `question_body_hash` | VARCHAR(64) | Index | Dedup + round-trip merge key |
| `is_active` | BOOLEAN | Default=True | Status flag |

#### `exam_batches` (Extraction Batch Tracking)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID | PK | Batch ID |
| `source_filename` | VARCHAR(500) | NOT NULL | Uploaded file name |
| `document_id` / `lesson_plan_id` | UUID | Nullable | Lineage |
| `teacher_id` | UUID | Index | User.id (not Teacher.id) |
| `status` | VARCHAR(30) | Default='pending', Index | processing/completed/failed |
| `pipeline_version` | VARCHAR(30) | Default='spatial-graph-v1.0.0' | Actual parser version (`docx-parser-v1.0.0` for DOCX, Decision A2) |
| `layout_type` | VARCHAR(30) | Nullable | Detected layout |
| `structured_json` | JSON | Nullable | Deterministic structured exam JSON — parts/passages/context tables independent of LLM output (Decision A1) |
| `raw_llm_response` | JSON | Nullable | Raw LLM output |
| `filtered_telemetry` | JSON | Nullable | Diagnostics |
| `total_items_extracted` | INTEGER | Nullable | Question count |

---

### 3f. Staff Assignment Entities (ADR-0020 — migration `staff_assignment_tables`, ทะเบียนบุคลากรและภาระงานสอน)

Dual-layer: master roster = `teachers` (Single Teacher Profile Rule) + per-term
snapshot 3 ตารางด้านล่าง — `academic_year`/`term` เป็น `String(10)` เดียวกับ
classrooms/timetable (เช่น "2569"/"1").

#### `teacher_term_assignments` (Per-Teacher Per-Term Workload Snapshot)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID | PK, default=uuid4 | Snapshot ID |
| `school_id` | UUID | FK -> `schools.id`, NOT NULL, Index | School |
| `teacher_id` | UUID | FK -> `teachers.id`, NOT NULL, Index | Teacher |
| `academic_year` | VARCHAR(10) | NOT NULL | e.g. "2569" |
| `term` | VARCHAR(10) | NOT NULL | "1" / "2" |
| `department` | VARCHAR(100) | Nullable | กลุ่มสาระ |
| `program_type` | VARCHAR(50) | Default='regular' | regular / mep / ep |
| `max_weekly_periods` | INTEGER | Default=22 | Workload ceiling |
| `is_active` | BOOLEAN | Default=True | Soft-delete flag |
| `created_at` / `updated_at` | DATETIME | Default=now() | Timestamps |
| **UNIQUE** | — | `uq_teacher_term` | (school_id, teacher_id, academic_year, term) |

#### `teacher_homeroom_assignments` (Homeroom Duty ประจำชั้น)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID | PK, default=uuid4 | Assignment ID |
| `term_assignment_id` | UUID | FK -> `teacher_term_assignments.id`, NOT NULL, Index | Parent snapshot |
| `classroom_id` | UUID | FK -> `classrooms.id`, NOT NULL | Classroom (scoped by year/term) |
| `is_primary` | BOOLEAN | Default=True | Primary homeroom |
| **UNIQUE** | — | `uq_homeroom_term_classroom` | (term_assignment_id, classroom_id) |

#### `teacher_subject_assignments` (Subject Teaching Block)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID | PK, default=uuid4 | Block ID |
| `term_assignment_id` | UUID | FK -> `teacher_term_assignments.id`, NOT NULL, Index | Parent snapshot |
| `subject_code` | VARCHAR(50) | NOT NULL | e.g. ค21101 |
| `subject_name` | VARCHAR(200) | NOT NULL | e.g. คณิตศาสตร์พื้นฐาน |
| `classroom_id` | UUID | FK -> `classrooms.id`, NOT NULL | Taught classroom |
| `periods_per_week` | INTEGER | Default=3 | Weekly periods |
| `is_double_period` | BOOLEAN | Default=False | คาบคู่ |
| `secondary_teacher_id` | UUID | FK -> `teachers.id`, Nullable | ครูร่วมสอน |
| **UNIQUE** | — | `uq_subject_term_classroom_code` | (term_assignment_id, classroom_id, subject_code) |

> **Ingestion:** batch-save ใช้ per-row savepoint (soft-fail) + แทนที่ children ของ
> เทอม (grid = source of truth); clone-term resolve classroom ใหม่ใน target term
> และข้ามครู soft-delete / target ที่มีอยู่ (ADR-0020)

---

### 3g. Feature Permission Registry (ADR-0021 — migration `feature_permission_tables`)

จัดการ "บทบาทไหนใช้ฟีเจอร์ไหนได้" — global (platform) + per-school override.
ลำดับ resolve: **school override → global row → built-in default** (default
mirror ของ `require_role`/`APP_ACCESS` เดิม — registry ว่าง = พฤติกรรมเดิม)

#### `feature_permissions` (Global Rules)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID | PK, default=uuid4 | Rule ID |
| `feature_key` | VARCHAR(100) | NOT NULL, Index | e.g. `staff-directory`, `gradebook` |
| `role` | VARCHAR(20) | NOT NULL | 1 ใน 7 roles (RBAC v2) |
| `allowed` | BOOLEAN | NOT NULL | Grant/deny (ไม่มี row = inherit default) |
| `updated_by` | UUID | Nullable | User.id (audit) |
| **UNIQUE** | — | `uq_feature_permission_key_role` | (feature_key, role) |

#### `school_feature_overrides` (Per-School Rules)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID | PK, default=uuid4 | Override ID |
| `school_id` | UUID | FK -> `schools.id`, NOT NULL, Index | School |
| `feature_key` | VARCHAR(100) | NOT NULL, Index | Feature |
| `role` | VARCHAR(20) | NOT NULL | Role |
| `allowed` | BOOLEAN | NOT NULL | Grant/deny (ไม่มี row = inherit global/default) |
| `updated_by` | UUID | Nullable | User.id (audit) |
| **UNIQUE** | — | `uq_school_feature_override` | (school_id, feature_key, role) |

> **Authority (ADR-0021):** `PUT /permissions/global` = admin เท่านั้น;
> `PUT /permissions/school` = admin หรือ school_admin ของโรงเรียนนั้น
> (บังคับ scope ADR-0009); backend dependency `require_feature(feature_key)`
> เป็นตัวบังคับจริง — FE gate (`/permissions/effective`) เป็น UI เท่านั้น

---

## � Migration Strategy (2026-08-24)

**Alembic is the ONLY path for schema changes (AGENTS rule 6).**

- **Startup** (`app.config.database.create_tables`) now runs Alembic instead of
  `create_all` + `_ensure_column`:
  - SQLite fresh DB (no tables): built from models as baseline, then stamped
    at head. Legacy migrations are PostgreSQL-flavoured and cannot replay on
    SQLite; the baseline is created directly from the models.
  - SQLite existing DB: `alembic upgrade head` (every migration guards against
    missing tables/columns).
  - PostgreSQL (prod): full `alembic upgrade head` history (RLS policies and
    `current_app_user_id()` live in migrations).
- **SQLite compatibility in migrations**: `alembic/env.py` teaches the SQLite
  compiler to render `JSONB`/`ARRAY` as `JSON`; RLS migrations are guarded to
  PostgreSQL only.
- New columns added by `add_docx_future_ready_columns`: `exam_batches.structured_json`,
  `lesson_plans.sections/version/derived_from_plan_id/review_status/verified_at/reviewed_by`,
  `assessment_items.verification_report`.

---

## �🔄 Foreign Key Matrix & Dependency Flow

```mermaid
erDiagram
    users ||--o| teachers : "1-to-1 user_id"
    schools ||--o{ teachers : "1-to-many school_id"
    teachers ||--o{ classrooms : "manages"
    teachers ||--o{ lesson_plans : "creates"
    teachers ||--o{ assessment_items : "creates"
    teachers ||--o{ students : "advises"
    classrooms ||--o{ classroom_subjects : "contains"
    students ||--o{ student_performances : "achieves"
    lesson_plans ||--o{ assessment_items : "contains"
    assessment_items ||--o{ student_performances : "evaluated_by"
```
