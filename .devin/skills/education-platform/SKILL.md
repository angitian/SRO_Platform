---
name: education-platform
description: Domain knowledge anchor for the Thai K-12 education system, OBEC curriculum structure, and education platform business models (B2C subscription, B2B school licensing, B2G procurement/compliance). Referenced by other skills.
allowed-tools:
  - read
  - grep
  - glob
triggers:
  - user
  - model
---

# Education Platform Domain Knowledge

This skill is the domain anchor for the SRO App V2 project. Other skills (`product-review`, `version-roadmap`, `pdpa-compliance`, `security-audit`) reference it. Invoke it whenever domain context is needed about Thai K-12 education, OBEC, or education platform business models.

## 1. Thai K-12 Education System

- **Governance**: Ministry of Education (MOE) oversees; Office of the Basic Education Commission (OBEC / สพฐ.) manages basic education (grades 1-12).
- **Curriculum**: The Basic Education Core Curriculum 2008 (หลักสูตรแกนกลาง 2551), with the 2560 (2017) revision of indicators. OBEC publishes strand/standard/indicator hierarchies per subject area.
- **Subject areas** (8 core): ภาษาไทย, คณิตศาสตร์, วิทยาศาสตร์, สังคมศึกษาฯ, สุขศึกษาฯ, ศิลปะ, การงานอาชีพฯ, ภาษาต่างประเทศ.
- **Grade levels**: ป.1–ป.6 (primary, grades 1-6), ม.1–ม.6 (secondary, grades 7-12).
- **Lesson plan (แผนการสอน)**: the unit of teacher preparation. Contains learning objectives (วัตถุประสงค์), assessment items (ข้อสอบ/เกณฑ์การประเมิน), and OBEC indicator bindings.
- **Assessment types**: formative (formatively during learning) and summative (end of unit). Bloom's taxonomy and Webb's DOK are used for cognitive demand classification.

## 2. OBEC Curriculum Structure (as modeled in this project)

Source: `docs/OBEC_INTEGRATION_DESIGN.md`, `backend/plugins/kru/obec_db.py`, `backend/plugins/kru/curriculum_importer.py`.

- **`curriculum_standards` table** — top-level standards with `standard_code` (e.g. "ค1.1"), `subject_area`, `grade_level`, `strand`, `substrand`, `learning_expectations` (JSON), `performance_indicators` (JSON), `assessment_criteria` (JSON).
- **OBEC indicator hierarchy** (per OBEC docs): three core areas —
  1. ความรู้พื้นฐาน (Basic Knowledge) — 8 subject areas
  2. ทักษะกระบวนการ (Process Skills) — 5 core skills
  3. ลักษณะนิสัย (Character Traits) — คุณธรรม ค่านิยม จิตวิญญาณ
- **Binding flow in this project**: lesson plan fields `obec_strand_name`, `obec_standard_codes` (JSON array), `obec_indicator_ids` (JSON array), `obec_curriculum_year`. Automatic matching via `obec_db.get_indicators()` with filters (`subject_area`, `grade_level`, `curriculum_year`, `strand_name`, `standard_code`). Human-in-the-loop verification via `PUT /kru/lesson-plans/{id}/verify`.
- **Known gap**: no dedicated `obec_indicators` table yet (designed in `OBEC_INTEGRATION_DESIGN.md` but not implemented). Coverage analysis per specific OBEC indicator is not yet supported.

## 3. Education Platform Business Models

### B2C — Individual Teacher
- **Value proposition**: save hours on lesson plan prep, get instant OBEC alignment feedback, generate analytics on student performance without spreadsheets.
- **Revenue**: freemium or monthly subscription per teacher.
- **Key features**: self-service onboarding, personal dashboard, PDF report export, exam analyzer, gradebook.
- **Constraints**: shared school-lab computers (limited internet), variable personal laptop specs, browser-based (Chrome/Edge).

### B2B — School
- **Value proposition**: school director sees aggregate analytics across all teachers; bulk encryption key management; consistent OBEC compliance across the school.
- **Revenue**: per-school annual license, tiered by student/teacher count.
- **Key features**: school mode (`School.school_mode_enabled`), RBAC (admin / school_admin / teacher / viewer), RLS isolation by `school_id`, classroom assignment, audit dashboard.
- **Constraints**: procurement cycles, IT admin literacy, integration with existing school information systems.

### B2G — OBEC / Ministry
- **Value proposition**: standardized curriculum compliance reporting; evidence of indicator coverage at scale; data for policy decisions.
- **Revenue**: government procurement / pilot programs; sometimes grant-funded.
- **Key features**: OBEC indicator coverage report, standardized submission package, province-level analytics, MOE integration.
- **Constraints**: long sales cycles, strict compliance and data sovereignty requirements, PDPA is non-negotiable, public-sector procurement rules.

## 4. Key Metrics per Segment

| Metric | B2C | B2B | B2G |
|--------|-----|-----|-----|
| Adoption | Active teachers (`Teacher.is_active`) | Schools with `school_mode_enabled` | Provinces/districts reporting |
| Engagement | Lesson plans processed / teacher / month | Lesson plans / school / month | OBEC binding rate across reporting schools |
| Quality | Extraction confidence, HITL verification rate | Same, aggregated by school | Indicator coverage completeness |
| Retention | Returning teachers month-over-month | School renewal rate | Continued reporting compliance |
| Revenue | ARPU per teacher | ARR per school | Contract value per procurement |

## 5. Regulatory Context

- **PDPA (Personal Data Protection Act B.E. 2562)**: governs all student personal data. This project's zero-knowledge student design (`anonymized_id`, `encrypted_name`, `encrypted_student_id`) is the compliance foundation. See the `pdpa-compliance` skill for the full rule set.
- **OBEC data**: curriculum standards are public, but student performance data bound to those standards is personal data under PDPA.
- **Government cloud / data sovereignty**: B2G deployments may require on-premise or Thai-region cloud hosting. Flag this for any B2G version.

## 6. How to Use This Skill

When another skill needs domain context, it should reference this skill's sections. When invoked directly, answer the user's domain question by citing the relevant section above and the corresponding project file. Always ground answers in the actual code/docs — do not generalize beyond what this project implements.
