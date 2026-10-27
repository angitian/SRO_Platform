"""
School Directory SQLite Reader
Read-only interface to powerbi/master_edu.db — the Ministry school
directory extracted from ศูนย์ ICT สป.ศธ. Power BI reports (5-year
snapshot, refreshed yearly). Used by the admin onboarding flow to
autofill รหัส/ชื่อ/ที่ตั้ง/สังกัด when creating a School row.

The Postgres `schools` table stays the source of truth for operations
(RBAC, teachers, admins, mode); this DB is only a lookup catalog.
"""

import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Dict, List, Optional

# Path discovery: env var → default project-relative
DEFAULT_DB_PATH = Path(__file__).resolve().parents[3] / "powerbi" / "master_edu.db"
DB_PATH = os.environ.get("SCHOOL_DIRECTORY_DB_PATH", str(DEFAULT_DB_PATH))


@contextmanager
def _get_conn(db_path: str):
    # Read-only immutable open — the file is bind-mounted :ro in compose
    # (same pattern as plugins/kru/obec_db.py).
    uri = f"file:{Path(db_path).as_posix()}?mode=ro&immutable=1"
    conn = sqlite3.connect(uri, uri=True, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


_BASE_SCHOOL_SELECT = """
    SELECT s.school_code, s.school_name,
           d.subdistrict_name, d.district_name, d.province_name, d.region_name,
           a.agency_name, a.org_name, a.dept_name, a.area_name
    FROM dim_schools s
    LEFT JOIN dim_subdistricts d ON s.subdistrict_id = d.subdistrict_id
    LEFT JOIN dim_agencies a ON s.agency_id = a.agency_id
"""


def _row_to_dict(row: sqlite3.Row) -> Dict:
    d = dict(row)
    d["school_code"] = str(d["school_code"]) if d.get("school_code") is not None else None
    return d


def search_schools(
    q: Optional[str] = None,
    province: Optional[str] = None,
    district: Optional[str] = None,
    agency: Optional[str] = None,
    limit: int = 20,
    db_path: Optional[str] = None,
) -> Dict:
    """
    Search the school directory. `q` matches school_code (prefix) or
    school_name (substring); filters are exact matches on province /
    district / agency names. Returns {items, total, truncated}.
    """
    path = db_path or DB_PATH
    if not os.path.exists(path):
        raise FileNotFoundError(f"School directory DB not found: {path}")

    where: List[str] = []
    params: List = []
    if q:
        q = q.strip()
        # Exact code match OR prefix OR name substring
        where.append("(CAST(s.school_code AS TEXT) LIKE ? OR s.school_name LIKE ?)")
        params.extend([q + "%", f"%{q}%"])
    if province:
        where.append("d.province_name = ?")
        params.append(province)
    if district:
        where.append("d.district_name = ?")
        params.append(district)
    if agency:
        where.append("a.agency_name = ?")
        params.append(agency)

    sql = _BASE_SCHOOL_SELECT
    if where:
        sql += " WHERE " + " AND ".join(where)

    count_sql = "SELECT COUNT(*) AS n FROM (" + sql + ")"
    sql += " ORDER BY d.province_name, s.school_name LIMIT ?"

    with _get_conn(path) as conn:
        total = conn.execute(count_sql, params).fetchone()["n"]
        rows = conn.execute(sql, params + [max(1, min(limit, 100))]).fetchall()
        items = [_row_to_dict(r) for r in rows]
    return {"items": items, "total": total, "truncated": total > len(items)}


def get_school(
    school_code: str,
    db_path: Optional[str] = None,
) -> Optional[Dict]:
    """Exact lookup by 10-digit ministry school code."""
    path = db_path or DB_PATH
    if not os.path.exists(path):
        raise FileNotFoundError(f"School directory DB not found: {path}")

    code = school_code.strip()
    if not code.isdigit():
        return None
    sql = _BASE_SCHOOL_SELECT + " WHERE s.school_code = ?"
    with _get_conn(path) as conn:
        row = conn.execute(sql, [int(code)]).fetchone()
    return _row_to_dict(row) if row else None


def get_filters(
    province: Optional[str] = None,
    db_path: Optional[str] = None,
) -> Dict:
    """
    Return distinct filter options for the directory UI.
    Always: provinces (77) + agencies (สังกัด + org label).
    When `province` is given: districts inside that province.
    """
    path = db_path or DB_PATH
    if not os.path.exists(path):
        raise FileNotFoundError(f"School directory DB not found: {path}")

    with _get_conn(path) as conn:
        provinces = [
            r[0]
            for r in conn.execute(
                "SELECT DISTINCT province_name FROM dim_subdistricts "
                "WHERE province_name IS NOT NULL AND province_name != '' "
                "ORDER BY province_name"
            ).fetchall()
        ]
        agencies = [
            r[0]
            for r in conn.execute(
                "SELECT DISTINCT agency_name FROM dim_agencies "
                "WHERE agency_name IS NOT NULL AND agency_name != '' "
                "ORDER BY agency_name"
            ).fetchall()
        ]
        districts: List[str] = []
        if province:
            districts = [
                r[0]
                for r in conn.execute(
                    "SELECT DISTINCT district_name FROM dim_subdistricts "
                    "WHERE province_name = ? AND district_name IS NOT NULL "
                    "AND district_name != '' ORDER BY district_name",
                    [province],
                ).fetchall()
            ]

    result: Dict = {"provinces": provinces, "agencies": agencies}
    if province:
        result["districts"] = districts
    return result
