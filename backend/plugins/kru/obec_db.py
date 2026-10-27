"""
OBEC Curriculum SQLite Reader
Read-only interface to obec_curriculum.db (local ETL output)
"""

import os
import sqlite3
from contextlib import contextmanager
from typing import Dict, List, Optional, Tuple
from pathlib import Path

from plugins.kru._lesson_plan_metadata import OBEC_SUBJECT_ALIASES

# Path discovery: env var → default project-relative
DEFAULT_DB_PATH = Path(__file__).resolve().parents[3] / "obec" / "obec_curriculum.db"
DB_PATH = os.environ.get("OBEC_DB_PATH", str(DEFAULT_DB_PATH))


@contextmanager
def _get_conn(db_path: str):
    # Read-only immutable open: the production/test image bind-mounts this file
    # with :ro and the DB runs WAL mode, so a default read-write connect fails
    # at query time with "attempt to write a readonly database" (SQLite tries to
    # create -shm/-wal). Writers use their own connections — every _get_conn
    # caller below is SELECT-only.
    uri = f"file:{Path(db_path).as_posix()}?mode=ro&immutable=1"
    conn = sqlite3.connect(uri, uri=True, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def _map_subject_area(value: Optional[str]) -> str:
    """Normalize subject-area strings to OBEC canonical Thai display names.

    Exact (case-insensitive) lookup against the single shared alias table in
    plugins.kru._lesson_plan_metadata.OBEC_SUBJECT_ALIASES — never a fuzzy
    match here: DB lookups must not over-collapse distinct subjects such as
    "คณิตศาสตร์เพิ่มเติม" into the canonical name.
    """
    if not value:
        return ""
    v = value.lower().strip()
    return OBEC_SUBJECT_ALIASES.get(v, value)


def _normalize_grade(grade: Optional[str]) -> Optional[str]:
    """Normalize grade input to Thai format used in OBEC DB.
    Accepts: int (1-12), Thai strings (ป.1, ม.3), or English strings."""
    if not grade:
        return None
    s = str(grade).strip()
    # Already in Thai format
    if s.startswith(('ป.', 'ม.')):
        return s
    # Try integer grade level (1-12)
    try:
        n = int(s)
        if 1 <= n <= 6:
            return f"ป.{n}"
        elif 7 <= n <= 12:
            return f"ม.{n - 6}"
    except ValueError:
        pass
    return s


# Shared SELECT for indicator lookups — the three lookup functions below only
# differ in their WHERE clauses (they previously duplicated this 8-column
# SELECT + 3-way JOIN three times).
_BASE_INDICATOR_SELECT = """
    SELECT i.subject_area, i.grade_level, i.curriculum_year,
           i.standard_code, i.strand_name,
           i.indicator_number, i.indicator_description,
           i.indicator_group_id,
           MIN(c.main_topic) AS main_topics,
           MIN(c.core_content) AS core_content_all,
           MIN(c.technical_keywords) AS technical_keywords,
           MIN(c.math_equations) AS math_equations,
           MIN(s.description) AS standard_description,
           CASE WHEN MIN(c.core_content) IS NOT NULL AND MIN(c.core_content) != '' THEN 1 ELSE 0 END AS has_content
    FROM indicators i
    LEFT JOIN core_content c ON i.indicator_group_id = c.indicator_group_id
        AND i.subject_area = c.subject_area
        AND i.grade_level = c.grade_level
        AND i.curriculum_year = c.curriculum_year
    LEFT JOIN standards s ON i.standard_code = s.standard_code
        AND i.subject_area = s.subject_area
        AND i.curriculum_year = s.curriculum_year
"""
_INDICATOR_GROUP_BY = (
    " GROUP BY i.indicator_group_id, i.subject_area, i.grade_level, i.curriculum_year,"
    " i.standard_code, i.strand_name, i.indicator_number, i.indicator_description"
)
_INDICATOR_ORDER_BY = " ORDER BY i.standard_code, i.indicator_number"


def _query_indicators(
    where_clauses: List[str],
    params: List,
    db_path: str,
) -> List[Dict]:
    """Run the shared indicator SELECT with the given WHERE clauses."""
    sql = _BASE_INDICATOR_SELECT
    if where_clauses:
        sql += " WHERE " + " AND ".join(where_clauses)
    sql += _INDICATOR_GROUP_BY + _INDICATOR_ORDER_BY
    with _get_conn(db_path) as conn:
        rows = conn.execute(sql, params).fetchall()
        return [dict(row) for row in rows]


def get_indicators(
    subject_area: Optional[str] = None,
    grade_level: Optional[str] = None,
    curriculum_year: Optional[int] = None,
    search: Optional[str] = None,
    standard_code: Optional[str] = None,
    strand_name: Optional[str] = None,
    db_path: Optional[str] = None,
) -> List[Dict]:
    """
    Query v_indicator_full with filters.
    Returns list of dicts with all indicator fields.
    """
    path = db_path or DB_PATH
    if not os.path.exists(path):
        raise FileNotFoundError(f"OBEC DB not found: {path}")

    params: List = []
    where_clauses = []

    if subject_area:
        # Try both raw value and mapped display name
        mapped = _map_subject_area(subject_area)
        where_clauses.append("(i.subject_area = ? OR i.subject_area = ?)")
        params.extend([subject_area, mapped])

    if grade_level:
        normalized = _normalize_grade(grade_level)
        where_clauses.append("i.grade_level = ?")
        params.append(normalized)

    if curriculum_year:
        where_clauses.append("i.curriculum_year = ?")
        params.append(curriculum_year)

    if standard_code:
        where_clauses.append("i.standard_code = ?")
        params.append(standard_code)

    if strand_name:
        where_clauses.append("i.strand_name = ?")
        params.append(strand_name)

    if search:
        where_clauses.append("""
            (i.indicator_description LIKE ?
             OR c.main_topic LIKE ?
             OR c.technical_keywords LIKE ?)
        """)
        like = f"%{search}%"
        params.extend([like, like, like])

    return _query_indicators(where_clauses, params, path)


def get_curriculum_year_for_subject(
    subject_area: str,
    db_path: Optional[str] = None,
) -> Optional[int]:
    """Return the curriculum_year stored in DB for a given subject (mapped)."""
    path = db_path or DB_PATH
    if not os.path.exists(path):
        return None
    mapped = _map_subject_area(subject_area)
    with _get_conn(path) as conn:
        row = conn.execute(
            "SELECT curriculum_year FROM indicators "
            "WHERE subject_area = ? OR subject_area = ? LIMIT 1",
            [subject_area, mapped],
        ).fetchone()
        return row[0] if row else None


def get_strands(
    subject_area: Optional[str] = None,
    grade_level: Optional[str] = None,
    curriculum_year: Optional[int] = None,
    db_path: Optional[str] = None,
) -> List[str]:
    """
    Get distinct strand names for a given subject + grade + year.
    """
    path = db_path or DB_PATH
    if not os.path.exists(path):
        raise FileNotFoundError(f"OBEC DB not found: {path}")

    with _get_conn(path) as conn:
        params: List = []
        where_clauses = []

        if subject_area:
            mapped = _map_subject_area(subject_area)
            where_clauses.append("(subject_area = ? OR subject_area = ?)")
            params.extend([subject_area, mapped])

        if grade_level:
            where_clauses.append("grade_level = ?")
            params.append(grade_level)

        if curriculum_year:
            where_clauses.append("curriculum_year = ?")
            params.append(curriculum_year)

        sql = "SELECT DISTINCT strand_name FROM indicators"
        if where_clauses:
            sql += " WHERE " + " AND ".join(where_clauses)
        sql += " ORDER BY strand_name"

        rows = conn.execute(sql, params).fetchall()
        return [row["strand_name"] for row in rows if row["strand_name"]]


def get_indicator_by_group_ids(
    group_ids: List[str],
    db_path: Optional[str] = None,
) -> List[Dict]:
    """Fetch indicators by indicator_group_id (for exam analysis lookup)."""
    path = db_path or DB_PATH
    if not os.path.exists(path) or not group_ids:
        return []

    placeholders = ",".join("?" * len(group_ids))
    return _query_indicators(
        [f"i.indicator_group_id IN ({placeholders})"], list(group_ids), path
    )


def get_indicator_by_codes(
    indicator_numbers: List[str],
    db_path: Optional[str] = None,
) -> List[Dict]:
    """Fetch indicators by indicator_number (e.g. ["ป.4/1", "ป.4/2"])."""
    path = db_path or DB_PATH
    if not path or not os.path.exists(path) or not indicator_numbers:
        return []

    placeholders = ",".join("?" * len(indicator_numbers))
    return _query_indicators(
        [f"i.indicator_number IN ({placeholders})"], list(indicator_numbers), path
    )
