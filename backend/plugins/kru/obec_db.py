"""
OBEC Curriculum SQLite Reader
Read-only interface to obec_curriculum.db (local ETL output)
"""

import os
import sqlite3
from contextlib import contextmanager
from typing import Dict, List, Optional
from pathlib import Path

# Path discovery: env var → default project-relative
DEFAULT_DB_PATH = Path(__file__).resolve().parents[3] / "obec" / "obec_curriculum.db"
DB_PATH = os.environ.get("OBEC_DB_PATH", str(DEFAULT_DB_PATH))


@contextmanager
def _get_conn(db_path: str):
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def _map_subject_area(value: Optional[str]) -> str:
    """Normalize subject-area strings from sheet names to display names."""
    if not value:
        return ""
    mapping = {
        "math": "คณิตศาสตร์",
        "science": "วิทยาศาสตร์",
        "thai": "ภาษาไทย",
        "eng": "ภาษาต่างประเทศ",
        "geo": "สังคมศึกษา",
        "sport": "สุขศึกษาและพลศึกษา",
        "art": "ศิลปะ",
        "legion": "สังคมศึกษา",
        "stem": "การงานอาชีพและเทคโนโลยี",
    }
    v = value.lower().strip()
    return mapping.get(v, value)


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

    with _get_conn(path) as conn:
        params: List = []
        where_clauses = []

        if subject_area:
            # Try both raw value and mapped display name
            mapped = _map_subject_area(subject_area)
            where_clauses.append("(i.subject_area = ? OR i.subject_area = ?)")
            params.extend([subject_area, mapped])

        if grade_level:
            where_clauses.append("i.grade_level = ?")
            params.append(grade_level)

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

        sql = """
            SELECT i.subject_area, i.grade_level, i.curriculum_year,
                   i.standard_code, i.strand_name,
                   i.indicator_number, i.indicator_description,
                   i.indicator_group_id,
                   MIN(c.main_topic) AS main_topics,
                   MIN(c.core_content) AS core_content_all,
                   MIN(c.technical_keywords) AS technical_keywords,
                   MIN(c.math_equations) AS math_equations,
                   CASE WHEN MIN(c.core_content) IS NOT NULL AND MIN(c.core_content) != '' THEN 1 ELSE 0 END AS has_content
            FROM indicators i
            LEFT JOIN core_content c ON i.indicator_group_id = c.indicator_group_id
                AND i.subject_area = c.subject_area
                AND i.grade_level = c.grade_level
                AND i.curriculum_year = c.curriculum_year
        """
        if where_clauses:
            sql += " WHERE " + " AND ".join(where_clauses)
        sql += " GROUP BY i.indicator_group_id, i.subject_area, i.grade_level, i.curriculum_year, i.standard_code, i.strand_name, i.indicator_number, i.indicator_description"
        sql += " ORDER BY i.standard_code, i.indicator_number"

        rows = conn.execute(sql, params).fetchall()
        return [dict(row) for row in rows]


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
    if not os.path.exists(path):
        return []

    placeholders = ",".join("?" * len(group_ids))
    sql = f"""
        SELECT subject_area, grade_level, curriculum_year,
               standard_code, strand_name,
               indicator_number, indicator_description,
               indicator_group_id,
               main_topics, core_content_all,
               technical_keywords, math_equations
        FROM v_indicator_full
        WHERE indicator_group_id IN ({placeholders})
        ORDER BY standard_code, indicator_number
    """
    with _get_conn(path) as conn:
        rows = conn.execute(sql, group_ids).fetchall()
        return [dict(row) for row in rows]


def get_indicator_by_codes(
    indicator_numbers: List[str],
    db_path: Optional[str] = None,
) -> List[Dict]:
    """Fetch indicators by indicator_number (e.g. ["ป.4/1", "ป.4/2"])."""
    path = db_path or DB_PATH
    if not path or not os.path.exists(path):
        return []

    placeholders = ",".join("?" * len(indicator_numbers))
    sql = f"""
        SELECT subject_area, grade_level, curriculum_year,
               standard_code, strand_name,
               indicator_number, indicator_description,
               indicator_group_id,
               main_topics, core_content_all,
               technical_keywords, math_equations
        FROM v_indicator_full
        WHERE indicator_number IN ({placeholders})
        ORDER BY standard_code, indicator_number
    """
    with _get_conn(path) as conn:
        rows = conn.execute(sql, indicator_numbers).fetchall()
        return [dict(row) for row in rows]
