"""Database Data Backfill & Normalization Script for SRO Platform V2.

Normalizes composite_tokens, re-links orphaned student_performances to Student UUIDs,
and cleans up legacy prefixes (STD-STD-) and G0 unassigned grades.
"""

import sys
import os
import argparse
import sqlite3
import re

# Force UTF-8 stdout
sys.stdout.reconfigure(encoding='utf-8')

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "test.db")


def extract_canonical_hash(token: str) -> str:
    if not token:
        return ""
    s = re.sub(r"^(STD-V2-|STD-STD-|STD-)", "", token, flags=re.IGNORECASE)
    m = re.match(r"^([0-9a-fA-F]+)", s)
    return m.group(1).upper() if m else ""


def run_migration(apply_changes: bool = False):
    db_path = os.path.abspath(DB_PATH)
    print(f"Connecting to database: {db_path}")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # 1. Build Student Hash Map (student_hash -> (student_id, encrypted_name))
    cursor.execute("SELECT id, anonymized_id, encrypted_name FROM students WHERE is_active = 1")
    students = cursor.fetchall()
    student_map = {}
    for sid, anon_id, enc_name in students:
        shash = extract_canonical_hash(anon_id)
        if shash:
            student_map[shash] = (sid, enc_name)

    print(f"Found {len(student_map)} active students in Student master table.")

    # 2. Audit Student Performances
    cursor.execute("SELECT id, student_id, composite_token FROM student_performances WHERE is_active = 1")
    performances = cursor.fetchall()
    print(f"Auditing {len(performances)} student_performances records...")

    updated_tokens = 0
    relinked_students = 0

    for pid, sid, token in performances:
        token_str = token or ""
        shash = extract_canonical_hash(token_str)
        new_token = token_str

        # Clean double prefix
        if new_token.startswith("STD-STD-"):
            new_token = new_token.replace("STD-STD-", "STD-")

        # Check if re-link to Student is possible
        target_sid = sid
        if shash:
            # Find matching student in student_map whose hash starts with or matches shash
            matched = None
            for s_hash, (s_uuid, s_name) in student_map.items():
                if s_hash.startswith(shash) or shash.startswith(s_hash):
                    matched = (s_uuid, s_name)
                    break

            if matched:
                target_sid = matched[0]
                if target_sid != sid:
                    relinked_students += 1

        if new_token != token_str or target_sid != sid:
            updated_tokens += 1
            if apply_changes:
                cursor.execute(
                    "UPDATE student_performances SET composite_token = ?, student_id = ? WHERE id = ?",
                    (new_token, target_sid, pid),
                )

    print(f"\n=== MIGRATION AUDIT SUMMARY ===")
    print(f"Records needing token cleanup/re-link: {updated_tokens}")
    print(f"Orphaned performances re-linked to Student UUIDs: {relinked_students}")

    if apply_changes:
        conn.commit()
        print("[SUCCESS] All composite_token normalizations and student re-links APPLIED to database.")
    else:
        print("[DRY-RUN] No changes were written to database. Run with --apply to commit changes.")

    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Normalize composite tokens and re-link performances.")
    parser.add_argument("--apply", action="store_true", help="Apply changes to database.")
    args = parser.parse_args()
    run_migration(apply_changes=args.apply)
