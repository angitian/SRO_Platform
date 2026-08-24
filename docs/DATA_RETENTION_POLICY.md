# Data Retention Policy (PDPA-Compliant)

**SRO Platform V2** — Last updated: 2026-08-11

## 1. Purpose

This document defines how long SRO Platform V2 retains user and student data,
and the procedures for deletion in accordance with the Thailand Personal Data
Protection Act (PDPA) and the right to erasure.

## 2. Data Categories & Retention Periods

| Category | Data Examples | Retention Period | Action on Expiry |
|---|---|---|---|
| User Account | email, username, password_hash, role | Active while account is active; 90 days after deactivation | Hard delete |
| Teacher Profile | display_name, school_id, classroom assignments | Same as user account | Cascade delete with user |
| Student Records | anonymized_id, encrypted_name, encrypted_student_id | Active while teacher account is active; 1 academic year after teacher departure | Anonymize (wipe encryption keys) |
| Student Performance | scores, assessment results (linked to anonymized_id) | 3 academic years | Aggregate/anonymize, then delete |
| Lesson Plans | title, objectives, curriculum standards | Active while teacher account is active; 1 year after departure | Soft delete, then hard delete after 90 days |
| Assessment Items | questions, answers (linked to documents) | Same as lesson plans | Soft delete, then hard delete |
| Audit Logs | action, resource_type, user_id, timestamp | 2 years | Automatic purge |
| Encryption Keys | AES-256 keys (client-side stored) | Until key rotation or account deletion | Wiped from browser storage on deletion |
| Plugin Settings | API keys, plugin preferences | Same as user account | Cascade delete with user |
| Raw Source Documents | uploaded DOCX/PDF in `uploads/`, `documents` table | Same as lesson plans (1 year after teacher departure) | Soft delete document, hard delete file after 90 days |
| Extracted Image Assets | optimized WebP/PNG in `uploads/images/`, `document_assets` table | Same as parent document | Cascade delete with parent document |
| Training Dataset Consents | `documents.consent_for_training`, `teacher_consents` log | Same as audit logs (2 years) | Automatic purge |

## 3. Deletion Procedures

### 3.1 User-Initiated Deletion (PDPA Right to Erasure)

1. User calls `DELETE /api/v1/auth/delete-account` with email confirmation.
2. Backend marks user as `is_active=False`, `is_deleted=True`.
3. Linked Teacher profile is hard-deleted (cascade).
4. Sensitive token fields (email_verification_token, password_reset_token,
   failed_login_attempts, locked_until) are wiped.
5. Student records remain but their encryption keys are client-side only —
   when the user clears browser storage, the data becomes permanently
   unreadable (zero-knowledge design).
6. Audit log entry is written (`AuditAction.DATA_DELETION`).

### 3.2 Automated Retention Cleanup

- **Soft-deleted records**: Purged 90 days after soft-delete timestamp.
- **Audit logs**: Purged after 2 years via scheduled task.
- **Orphaned student records**: After teacher departure + 1 academic year,
  student rows are anonymized (encrypted fields set to null, only
  anonymized_id retained for statistical integrity).

### 3.3 Data Export (PDPA Right to Access)

- User calls `GET /api/v1/auth/export-data`.
- Returns JSON with user profile, plugin settings, teacher profile metadata,
  and student record summary (count only — no plaintext names/IDs).
- Student names and IDs are zero-knowledge encrypted and cannot be decrypted
  server-side.

## 4. Backup Retention

| Backup Type | Frequency | Retention |
|---|---|---|
| Database (PostgreSQL) | Daily at 2 AM | 7 days |
| Database (SQLite dev) | Before each migration | Indefinite (manual cleanup) |

Backups contain encrypted student data. If a user exercises their right to
erasure, their data will still exist in backups for up to 7 days until the
backups rotate. This is documented as a known limitation.

## 5. Compliance Notes

- **Zero-knowledge design**: Student names and IDs are encrypted client-side
  with AES-256-GCM. The server never has access to plaintext student data.
- **No third-party data sharing**: Student data is never shared with external
  services. Sentry is configured with `sendDefaultPii=False`.
- **Consent withdrawal**: Users can withdraw consent by deleting their account
  via the PDPA Right to Erasure endpoint.
