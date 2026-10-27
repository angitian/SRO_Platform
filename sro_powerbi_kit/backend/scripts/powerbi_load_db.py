#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
powerbi_load_db.py — Load extracted Power BI CSVs into SQLite reference DB.

Reads everything under  powerbi/output/  and builds  powerbi/powerbi_edu.db :

  extract_runs    one row per extraction run / report
  visuals         per-visual inventory (page, name, type, row count, totals)
  visual_data     every visual's rows in long format
                  (report_id, page, visual, row_idx, col, value)
  school_records  detail rows from `dump` CSVs (school x year x semester grain)
  schools         one row per school_code (latest academic_year) — the lookup
                  table SRO can use to fill รหัสโรงเรียน/ชื่อ/จังหวัด/อำเภอ

Rebuilt from scratch on every run — safe to re-run for yearly refresh.

Usage:
  python backend/scripts/powerbi_load_db.py
  python backend/scripts/powerbi_load_db.py --output powerbi/output
"""
import argparse
import csv
import glob
import json
import os
import sqlite3
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[2]
OUT_DEFAULT = HERE / "powerbi" / "output"
DB_DEFAULT = HERE / "powerbi" / "powerbi_edu.db"

SCHEMA = """
PRAGMA journal_mode=WAL;

CREATE TABLE extract_runs (
  report_id   TEXT,
  resource_key TEXT,
  extracted_at TEXT,
  api_base    TEXT,
  model_id    INTEGER,
  dataset_id  TEXT,
  n_visuals   INTEGER,
  PRIMARY KEY (report_id)
);

CREATE TABLE visuals (
  report_id   TEXT,
  page        TEXT,
  visual      TEXT,
  type        TEXT,
  rows        INTEGER,
  truncated   INTEGER,
  total       TEXT,
  errors      TEXT,
  PRIMARY KEY (report_id, page, visual)
);

CREATE TABLE visual_data (
  report_id   TEXT,
  page        TEXT,
  visual      TEXT,
  row_idx     INTEGER,
  col         TEXT,
  value       TEXT
);
CREATE INDEX idx_vd ON visual_data(report_id, page, visual);

CREATE TABLE school_records (
  report_id       TEXT,
  source_csv      TEXT,
  academic_year   TEXT,
  semester        TEXT,
  school_code     TEXT,
  school_name     TEXT,
  org_id          TEXT,
  org_name        TEXT,
  province_id     TEXT,
  province        TEXT,
  district_id     TEXT,
  district        TEXT,
  subdistrict_id  TEXT,
  subdistrict     TEXT,
  dept_id         TEXT,
  dept_name       TEXT,
  area_name       TEXT,
  school_size     TEXT,
  region          TEXT,
  agency          TEXT,
  student_count   INTEGER
);
CREATE INDEX idx_sr_code ON school_records(school_code);
CREATE INDEX idx_sr_year ON school_records(academic_year, province);

CREATE TABLE teacher_records (
  report_id       TEXT,
  source_csv      TEXT,
  academic_year   TEXT,
  semester        TEXT,
  school_code     TEXT,
  school_name     TEXT,
  province        TEXT,
  teacher_count   INTEGER,
  teacher_male    INTEGER,
  teacher_female  INTEGER
);
CREATE INDEX idx_tr_code ON teacher_records(school_code);

CREATE TEMP TABLE _agency_map (
  report_id TEXT, academic_year TEXT, semester TEXT,
  school_code TEXT, agency TEXT
);
CREATE INDEX idx_am ON _agency_map(school_code, academic_year, semester);

CREATE TEMP TABLE _minimal (
  report_id TEXT, academic_year TEXT, semester TEXT,
  school_code TEXT, school_name TEXT, student_count INTEGER
);
CREATE INDEX idx_min ON _minimal(school_code, academic_year, semester);

CREATE TEMP TABLE _full (
  report_id TEXT, academic_year TEXT, semester TEXT, school_code TEXT,
  school_name TEXT, org_id TEXT, org_name TEXT, province_id TEXT,
  province TEXT, district_id TEXT, district TEXT, subdistrict_id TEXT,
  subdistrict TEXT, dept_id TEXT, dept_name TEXT, area_name TEXT,
  school_size TEXT, region TEXT, agency TEXT, student_count INTEGER
);
CREATE INDEX idx_full ON _full(school_code, academic_year, semester);

CREATE TABLE dump_data (
  report_id   TEXT,
  source_csv  TEXT,
  row_idx     INTEGER,
  col         TEXT,
  value       TEXT
);
CREATE INDEX idx_dd ON dump_data(report_id, source_csv);

CREATE TABLE schools (
  school_code     TEXT PRIMARY KEY,
  school_name     TEXT,
  academic_year   TEXT,
  province        TEXT,
  district        TEXT,
  subdistrict     TEXT,
  dept_name       TEXT,
  org_name        TEXT,
  area_name       TEXT,
  school_size     TEXT,
  region          TEXT,
  agency          TEXT,
  student_count   INTEGER,
  report_id       TEXT
);
"""

SCHOOL_COLS = ["report_id", "source_csv", "academic_year", "semester",
               "school_code", "school_name", "org_id", "org_name",
               "province_id", "province", "district_id", "district",
               "subdistrict_id", "subdistrict", "dept_id", "dept_name",
               "area_name", "school_size", "region", "agency",
               "student_count"]


def safe(v):
    return "" if v is None else str(v)


def load_report(con, rdir: Path):
    meta_p = rdir / "meta.json"
    if not meta_p.exists():
        return
    meta = json.loads(meta_p.read_text(encoding="utf-8"))
    rid = meta["report_id"]
    con.execute("DELETE FROM visuals WHERE report_id=?", (rid,))
    con.execute("DELETE FROM visual_data WHERE report_id=?", (rid,))
    con.execute("DELETE FROM school_records WHERE report_id=?", (rid,))
    con.execute("DELETE FROM _agency_map WHERE report_id=?", (rid,))
    con.execute("DELETE FROM _minimal WHERE report_id=?", (rid,))
    con.execute("DELETE FROM _full WHERE report_id=?", (rid,))
    con.execute("DELETE FROM teacher_records WHERE report_id=?", (rid,))
    con.execute("DELETE FROM dump_data WHERE report_id=?", (rid,))
    con.execute("DELETE FROM schools WHERE report_id=?", (rid,))
    con.execute(
        "INSERT OR REPLACE INTO extract_runs VALUES (?,?,?,?,?,?,?)",
        (rid, meta.get("resource_key"), meta.get("extracted_at"),
         meta.get("api_base"), meta.get("model_id"), meta.get("dataset_id"),
         len(meta.get("summary") or [])))
    for s in meta.get("summary") or []:
        con.execute(
            "INSERT OR REPLACE INTO visuals VALUES (?,?,?,?,?,?,?,?)",
            (rid, s.get("page"), s.get("visual"), s.get("type"),
             s.get("rows"), int(bool(s.get("truncated"))),
             safe(s.get("total")),
             json.dumps(s.get("errors") or ([s["error"]] if s.get("error") else None),
                        ensure_ascii=False) if (s.get("errors") or s.get("error")) else None))
    # visual CSVs
    for csv_p in sorted((rdir / "pages").glob("*/*.csv")):
        page_dir = csv_p.parent.name
        with open(csv_p, encoding="utf-8-sig", newline="") as f:
            r = csv.reader(f)
            try:
                header = next(r)
            except StopIteration:
                continue
            visual = csv_p.stem.split("_", 1)[-1]
            vtype = csv_p.stem.rsplit("_", 1)[0] if "_" in csv_p.stem else ""
            # visual name = filename minus vtype prefix
            vname = csv_p.stem[len(vtype) + 1:] if csv_p.stem.startswith(vtype + "_") else csv_p.stem
            rows = []
            for i, row in enumerate(r):
                for j, val in enumerate(row):
                    col = header[j] if j < len(header) else f"c{j}"
                    if val != "":
                        rows.append((rid, page_dir, vname or csv_p.stem, i, col, val))
            con.executemany(
                "INSERT INTO visual_data VALUES (?,?,?,?,?,?)", rows)
    # dump CSVs
    for csv_p in sorted(rdir.glob("dump_*.csv")):
        with open(csv_p, encoding="utf-8-sig", newline="") as f:
            rd = csv.DictReader(f)
            if csv_p.name.startswith("dump_WarehouseSchoolViewsTotalSizeProvince"):
                rows = [(
                    rid,
                    row.get("academic_year"), row.get("semester"),
                    row.get("school_code"), row.get("school_name"),
                    row.get("org_id"), row.get("org_name"),
                    row.get("province_id"), row.get("province"),
                    row.get("district_id"), row.get("district"),
                    row.get("subdistrict_id"), row.get("subdistrict"),
                    row.get("dept_id"), row.get("dept_name"),
                    row.get("area_name"), row.get("school_size"),
                    row.get("region"), row.get("agency"),
                    row.get("student_count")) for row in rd]
                con.executemany(
                    "INSERT INTO _full VALUES (" +
                    ",".join("?" * 20) + ")", rows)
            elif csv_p.name.startswith("dump_school_minimal"):
                rows = [(rid,
                    row.get("academic_year"), row.get("semester"),
                    row.get("school_code"), row.get("school_name"),
                    row.get("student_count")) for row in rd]
                con.executemany(
                    "INSERT INTO _minimal VALUES (?,?,?,?,?,?)", rows)
            elif csv_p.name.startswith("dump_school_agency"):
                rows = [(rid,
                    row.get("academic_year"), row.get("semester"),
                    row.get("school_code"), row.get("agency")) for row in rd]
                con.executemany(
                    "INSERT INTO _agency_map VALUES (?,?,?,?,?)", rows)
            elif csv_p.name.startswith("dump_teachers") or \
                    csv_p.name.startswith("dump_WarehouseSchoolTeacher"):
                rows = [(
                    rid, csv_p.name,
                    row.get("academic_year"), row.get("semester"),
                    row.get("school_code"), row.get("school_name"),
                    row.get("province"),
                    row.get("teacher_count"), row.get("teacher_male"),
                    row.get("teacher_female")) for row in rd]
                con.executemany(
                    "INSERT INTO teacher_records VALUES (?,?,?,?,?,?,?,?,?,?)",
                    rows)
            else:  # generic long format
                rows = []
                header = rd.fieldnames or []
                for i, row in enumerate(rd):
                    rows += [(rid, csv_p.name, i, c, row.get(c))
                             for c in header if row.get(c)]
                con.executemany(
                    "INSERT INTO dump_data VALUES (?,?,?,?,?)", rows)
    print(f"  {rid}: loaded")


def materialize_school_records(con, rid):
    """Combine staging tables into school_records.

    _minimal is the canonical coverage (school x year x semester): the rich
    dump can under-count students because Power BI group-by drops rows whose
    grouped dimension is blank (extra NULL-dim rows exist in the view).
    Take identity + student_count from _minimal, rich dims from _full,
    agency from _agency_map.
    """
    con.execute("""
        INSERT INTO school_records
            (report_id, source_csv, academic_year, semester,
             school_code, school_name, org_id, org_name, province_id,
             province, district_id, district, subdistrict_id, subdistrict,
             dept_id, dept_name, area_name, school_size, region, agency,
             student_count)
        SELECT m.report_id, 'dump_school.csv', m.academic_year, m.semester,
               m.school_code, m.school_name,
               f.org_id, f.org_name, f.province_id, f.province,
               f.district_id, f.district, f.subdistrict_id, f.subdistrict,
               f.dept_id, f.dept_name, f.area_name, f.school_size, f.region,
               COALESCE(a.agency, f.agency), m.student_count
        FROM _minimal m
        LEFT JOIN (
          SELECT academic_year, semester, school_code, report_id,
                 MAX(org_id) org_id, MAX(org_name) org_name,
                 MAX(province_id) province_id, MAX(province) province,
                 MAX(district_id) district_id, MAX(district) district,
                 MAX(subdistrict_id) subdistrict_id,
                 MAX(subdistrict) subdistrict,
                 MAX(dept_id) dept_id, MAX(dept_name) dept_name,
                 MAX(area_name) area_name, MAX(school_size) school_size,
                 MAX(region) region, MAX(agency) agency,
                 SUM(student_count) student_count
          FROM _full
          GROUP BY report_id, academic_year, semester, school_code) f
          ON  f.report_id    = m.report_id
          AND f.school_code  = m.school_code
          AND f.academic_year = m.academic_year
          AND f.semester      = m.semester
        LEFT JOIN _agency_map a
          ON  a.report_id    = m.report_id
          AND a.school_code  = m.school_code
          AND a.academic_year = m.academic_year
          AND a.semester      = m.semester
        WHERE m.report_id = ?
    """, (rid,))


def build_schools(con):
    """One row per school_code, preferring the latest academic_year/semester."""
    con.execute("DELETE FROM schools")
    con.execute("""
        INSERT INTO schools
        SELECT school_code, school_name, academic_year, province, district,
               subdistrict, dept_name, org_name, area_name, school_size,
               region, agency, student_count, report_id
        FROM school_records sr
        WHERE rowid = (
          SELECT rowid FROM school_records s2
          WHERE s2.school_code = sr.school_code
          ORDER BY academic_year DESC, semester DESC,
                   CAST(student_count AS INTEGER) DESC
          LIMIT 1)
    """)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--output", default=str(OUT_DEFAULT))
    ap.add_argument("--db", default=str(DB_DEFAULT))
    a = ap.parse_args()

    out = Path(a.output)
    db = Path(a.db)
    db.parent.mkdir(parents=True, exist_ok=True)
    if db.exists():
        db.unlink()
    con = sqlite3.connect(db)
    con.executescript(SCHEMA)
    con.execute("PRAGMA synchronous=OFF")  # bulk rebuild; file is disposable

    reports = sorted((out / "reports").glob("*"))
    for rdir in reports:
        if rdir.is_dir():
            load_report(con, rdir)

    for rdir in reports:
        if rdir.is_dir():
            materialize_school_records(con, rdir.name)
    n_rec = con.execute("SELECT COUNT(*) FROM school_records").fetchone()[0]
    build_schools(con)
    n_sch = con.execute("SELECT COUNT(*) FROM schools").fetchone()[0]
    n_vis = con.execute("SELECT COUNT(*) FROM visuals").fetchone()[0]
    n_vd = con.execute("SELECT COUNT(*) FROM visual_data").fetchone()[0]
    n_tr = con.execute("SELECT COUNT(*) FROM teacher_records").fetchone()[0]
    n_dd = con.execute("SELECT COUNT(*) FROM dump_data").fetchone()[0]
    con.commit(); con.close()
    print(f"DB -> {db}")
    print(f"  visuals={n_vis} visual_data={n_vd} school_records={n_rec} "
          f"teacher_records={n_tr} dump_data={n_dd} schools={n_sch}")


if __name__ == "__main__":
    main()
