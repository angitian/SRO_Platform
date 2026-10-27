---
name: pdpa-compliance
description: Mandatory rules when touching student or personal data — zero-knowledge encryption, anonymized IDs, consent tracking, key management, data retention, and audit logging. Cross-references DATA_RETENTION_POLICY and STUDENT_ANONYMIZATION_PDPA_PLAN.
allowed-tools:
  - read
  - grep
  - glob
triggers:
  - user
  - model
---

# PDPA Compliance — Student & Personal Data Rules

Invoke this skill whenever a change touches student data, encryption, consent, key management, or any personal data flow. PDPA (Thailand's Personal Data Protection Act B.E. 2562) is non-negotiable for all three segments (B2C, B2B, B2G), and especially critical for B2G.

## Source of Truth Documents

Read these before any change:
- `.agents/AGENTS.md` — rules 3 (Zero-Knowledge Student), 4 (Soft Delete & Scope Isolation), 6 (Zero-Data-Loss Migration)
- `docs/DATA_RETENTION_POLICY.md`
- `docs/v2/plans/STUDENT_ANONYMIZATION_PDPA_PLAN.md`
- `docs/archive/CTO_Consulting_Security_PDPA_Cryptographic_Flow.txt`
- `docs/KEY_RECOVERY.md`

## Mandatory Rules

### 1. Zero-Knowledge Student Storage
- The `students` table MUST NEVER store plaintext `first_name` or `last_name`.
- Use only `anonymized_id` and `encrypted_name` / `encrypted_student_id`.
- Violation of this rule is a blocking defect — do not merge code that breaks it.

### 2. Encryption Architecture
- Backend: `backend/app/services/encryption.py`, `backend/app/utils/encryption.py`
- Frontend: `frontend/lib/encryption.ts` (AES-GCM), `frontend/lib/keyring.ts`, `frontend/lib/keyStorage.ts`, `frontend/lib/decryption-helper.ts`, `frontend/lib/reencryption.ts`
- Keys are school-scoped (`School` key management) — never hardcode, never log, never expose in API responses.
- Key rotation flows must use `reencryption.ts` patterns; never decrypt-and-leave-plaintext.

### 3. Consent Tracking
- `teacher_consents` (and the duplicate `teacher-consents` API dir — confirm which is canonical before touching) tracks teacher consent for data processing.
- Any new data collection from students requires a consent flow. Check `docs/v2/plans/STUDENT_ANONYMIZATION_PDPA_PLAN.md` for the established pattern.

### 4. Soft Delete & Scope Isolation
- Always filter queries with `is_active == True` and scope by `teacher_id` or `school_id` where applicable (AGENTS.md rule 4).
- Soft-deleting `AssessmentItem` MUST include `document_id` in the filter to prevent cross-document deactivation (AGENTS.md rule 10).
- Never hard-delete student records; soft-delete and retain per the retention policy.

### 5. Data Retention
- Follow `docs/DATA_RETENTION_POLICY.md` for retention periods per data category.
- Do not introduce new data categories without defining a retention period.

### 6. Audit Logging
- `backend/app/core/audit.py` provides the audit infrastructure. Any change that reads or writes student data must emit an audit event.
- `access_audit_logs` table (per `docs/v2/plans/RBAC_SCHOOL_MODE_PLAN.md`) records RBAC access decisions.

### 7. UUID Format Consistency (data integrity for PDPA joins)
- SQLite stores UUIDs as strings; some tables use 36-char (hyphenated), others 32-char (hex). Always query with both formats (AGENTS.md rule 9):
  ```python
  doc_uuid = uuid.UUID(document_id)
  Model.column.in_([str(doc_uuid), doc_uuid.hex])
  ```
- This prevents silent data leakage across tenants when joins fail to match.

### 8. API Exposure
- Never return decrypted student names in API responses unless the caller has explicit RBAC permission and the flow is audited.
- Never log request bodies that may contain student data.
- Never include student PII in error messages or Sentry breadcrumbs (`backend/app/core/sentry.py`).

## Segment-Specific Considerations

- **B2C**: The teacher is the data controller; the platform is the processor. Consent must be captured from the teacher for their students' data.
- **B2B**: The school is the data controller; the platform is the processor. School admin manages keys and consent at the school level.
- **B2G**: Government may be a joint controller for aggregate reporting data. Only anonymized/aggregated data should leave the school boundary. Never send raw student records to a government reporting endpoint.

## Output

When invoked as a review, produce a PDPA compliance checklist with pass/fail per rule above, citing the specific file and line where each rule is satisfied or violated. When invoked as guidance, answer the question with the relevant rule and a code example grounded in this project's existing patterns.
