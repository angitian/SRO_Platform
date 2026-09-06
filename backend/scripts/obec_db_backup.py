"""Backup obec_curriculum.db using SQLite online backup API.

Why not just copy the file?
  - If the DB is in WAL mode, a raw file copy can miss the WAL contents
    and produce a snapshot that is missing recent committed data, or
    worse, a corrupt-looking file. SQLite's online backup API performs
    a consistent page-level snapshot that handles WAL/journal correctly.

Usage:
    python backend/scripts/obec_db_backup.py [--source PATH] [--dest PATH]

If --dest is omitted, a timestamped file next to the source is created:
    <source>.bak.<YYYYMMDD_HHMMSS>

Exit codes:
    0  backup created and verified
    1  backup failed (source missing, integrity check failed, row count mismatch, etc.)
"""
from __future__ import annotations

import argparse
import hashlib
import os
import sqlite3
import sys
from datetime import datetime

# Tables whose row counts we compare between source and backup.
TABLES_TO_VERIFY = [
    "curriculum_structure",
    "standards",
    "indicators",
    "core_content",
    "learner_quality",
    "assessment_governance",
    "governance_glossary",
    "skills_glossary",
]


def md5_of_file(path: str) -> str:
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def row_counts(conn: sqlite3.Connection) -> dict[str, int]:
    counts: dict[str, int] = {}
    cur = conn.cursor()
    for tbl in TABLES_TO_VERIFY:
        try:
            cur.execute(f"SELECT COUNT(*) FROM {tbl}")
            counts[tbl] = cur.fetchone()[0]
        except sqlite3.OperationalError:
            # Table may not exist in older snapshots.
            counts[tbl] = -1
    return counts


def main() -> int:
    parser = argparse.ArgumentParser(description="Backup obec_curriculum.db safely.")
    parser.add_argument(
        "--source",
        default=r"C:\Users\admin\Downloads\Project\SRO_app_V2\obec\obec_curriculum.db",
    )
    parser.add_argument("--dest", default=None)
    args = parser.parse_args()

    source = os.path.abspath(args.source)
    if not os.path.exists(source):
        print(f"[FAIL] source not found: {source}", file=sys.stderr)
        return 1

    if args.dest:
        dest = os.path.abspath(args.dest)
    else:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        dest = f"{source}.bak.{ts}"

    if os.path.exists(dest):
        print(f"[FAIL] dest already exists, refusing to overwrite: {dest}", file=sys.stderr)
        return 1

    print(f"[INFO] source: {source}")
    print(f"[INFO] dest:   {dest}")

    src_md5 = md5_of_file(source)
    print(f"[INFO] source md5: {src_md5}")

    # Snapshot source row counts BEFORE backup (open read-only).
    src_conn = sqlite3.connect(f"file:{source}?mode=ro", uri=True)
    src_counts = row_counts(src_conn)
    src_integrity = src_conn.execute("PRAGMA integrity_check").fetchone()[0]
    src_conn.close()
    print(f"[INFO] source integrity_check: {src_integrity}")
    print(f"[INFO] source row counts: {src_counts}")
    if src_integrity != "ok":
        print("[FAIL] source failed integrity_check, refusing to back up.", file=sys.stderr)
        return 1

    # Online backup (handles WAL/journal correctly).
    src_conn = sqlite3.connect(source)
    dst_conn = sqlite3.connect(dest)
    try:
        src_conn.backup(dst_conn)
    except sqlite3.OperationalError as e:
        print(f"[FAIL] backup failed: {e}", file=sys.stderr)
        src_conn.close()
        dst_conn.close()
        return 1
    finally:
        try:
            src_conn.close()
        except Exception:
            pass
        try:
            dst_conn.close()
        except Exception:
            pass

    # Verify backup.
    dst_md5 = md5_of_file(dest)
    dst_conn = sqlite3.connect(f"file:{dest}?mode=ro", uri=True)
    dst_counts = row_counts(dst_conn)
    dst_integrity = dst_conn.execute("PRAGMA integrity_check").fetchone()[0]
    dst_conn.close()

    print(f"[INFO] backup  md5: {dst_md5}")
    print(f"[INFO] backup  integrity_check: {dst_integrity}")
    print(f"[INFO] backup  row counts: {dst_counts}")

    ok = True
    if dst_integrity != "ok":
        print("[FAIL] backup integrity_check != ok", file=sys.stderr)
        ok = False
    if src_counts != dst_counts:
        print(f"[FAIL] row count mismatch: {src_counts} vs {dst_counts}", file=sys.stderr)
        ok = False
    if src_md5 != dst_md5:
        # Different md5 is acceptable if WAL pages were checkpointed during backup,
        # but warn loudly so it can be reviewed.
        print("[WARN] md5 differs (WAL checkpoint may have reordered pages) — verify row counts above.")

    if not ok:
        print(f"[FAIL] backup verification failed. Leaving backup file in place for inspection: {dest}", file=sys.stderr)
        return 1

    print(f"[OK] backup created and verified: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
