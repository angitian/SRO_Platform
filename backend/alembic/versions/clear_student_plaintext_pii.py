"""Clear plaintext PII from students table (PDPA compliance)

Removes plaintext first_name, last_name, and student_id from any existing
student rows that still carry them. These columns were made nullable by
the earlier ``drop_student_plaintext_names`` migration, but the data was
never purged. This is a one-way data-loss migration by design — the
plaintext PII must not persist per PDPA (Thailand Personal Data
Protection Act B.E. 2562) and the project's Zero-Knowledge Student rule.

For each affected row we also synthesise an ``anonymized_id`` (deterministic
HMAC-SHA256 of the old ``student_id`` keyed by a fixed migration salt) so
that downstream joins on ``anonymized_id`` continue to work. The
``encrypted_name`` / ``encrypted_student_id`` columns are left NULL because
we no longer have the raw plaintext after this migration runs and cannot
re-encrypt without the teacher's key. Rows that already have an
``anonymized_id`` keep it unchanged.

Revision ID: clear_student_plaintext_pii
Revises: add_docx_future_ready_columns
Create Date: 2026-08-25
"""
from alembic import op
import sqlalchemy as sa
import hashlib
import hmac
import base64


# revision identifiers, used by Alembic.
revision = 'clear_student_plaintext_pii'
down_revision = 'add_docx_future_ready_columns'
branch_labels = None
depends_on = None


# Fixed migration salt — only used to derive a deterministic anonymized_id
# for legacy rows whose original encryption key is unavailable. This is NOT
# a decryption key; it only produces a stable pseudonymous identifier so
# existing references (e.g. student_performances.composite_token) remain
# joinable. The value is intentionally hard-coded and public.
_MIGRATION_SALT = b"sro-pdpa-plaintext-purge-v1"


def _legacy_anonymized_id(student_id: str) -> str:
    """Deterministic anonymized id for legacy plaintext rows."""
    digest = hmac.new(_MIGRATION_SALT, student_id.encode("utf-8"), hashlib.sha256).digest()
    return base64.b32encode(digest[:10]).decode("utf-8").upper()


def upgrade() -> None:
    bind = op.get_bind()

    # Find rows that still carry plaintext PII
    rows = bind.execute(
        sa.text(
            "SELECT id, student_id, first_name, last_name, anonymized_id "
            "FROM students WHERE first_name IS NOT NULL OR last_name IS NOT NULL "
            "OR student_id IS NOT NULL"
        )
    ).fetchall()

    if not rows:
        return

    purged = 0
    for row in rows:
        # Preserve an existing anonymized_id if present; otherwise derive one
        anon_id = row.anonymized_id or (
            _legacy_anonymized_id(row.student_id) if row.student_id else None
        )
        bind.execute(
            sa.text(
                "UPDATE students SET first_name = NULL, last_name = NULL, "
                "student_id = NULL, anonymized_id = :anon WHERE id = :sid"
            ),
            {"anon": anon_id, "sid": row.id},
        )
        purged += 1

    print(f"[clear_student_plaintext_pii] purged plaintext PII from {purged} student rows")


def downgrade() -> None:
    # One-way migration: plaintext PII cannot be restored once purged.
    # Downgrade is a no-op by design (PDPA compliance cannot be reversed).
    print("[clear_student_plaintext_pii] downgrade is a no-op (PDPA purge is irreversible)")
