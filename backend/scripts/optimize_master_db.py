#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
optimize_master_db.py — Normalize powerbi_edu.db into a compact master DB.

Reads  powerbi/powerbi_edu.db  (read-only) + the student-gender dump CSV and
produces:

  powerbi/master_edu.db          normalized star schema
      dim_subdistricts  geo lookup (subdistrict_id -> sub/district/province/region)
      dim_agencies      agency lookup (agency + org + dept + area)
      dim_schools       one row per school (school_code PK, name, dim refs)
      fact_school_stats school x year x semester facts
                        (student_count, student_male, student_female,
                         teacher_count, teacher_male, teacher_female,
                         school_size + school_size_raw)

  powerbi/visual_data_backup.db  visual_data / visuals / extract_runs moved
                                 out of the analytical master (raw archive).

Cleaning rules applied:
  - drop junk rows (academic_year not in 2565..2569, non-numeric school_code)
  - school_size: keep the 4 Thai categories; numeric/blank values are
    re-derived from student_count using OBEC thresholds
    (<=119 เล็ก, 120-719 กลาง, 720-1679 ใหญ่, >=1680 ใหญ่พิเศษ);
    the original value is preserved in school_size_raw.

Usage:
  python backend/scripts/optimize_master_db.py
  python backend/scripts/optimize_master_db.py --gender-csv <path>
"""
import argparse
import logging
import sqlite3
import time
from pathlib import Path

import numpy as np
import pandas as pd

log = logging.getLogger("optimize_master_db")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

HERE = Path(__file__).resolve().parents[2]
SRC_DEFAULT = HERE / "powerbi" / "powerbi_edu.db"
MASTER_DEFAULT = HERE / "powerbi" / "master_edu.db"
BACKUP_DEFAULT = HERE / "powerbi" / "visual_data_backup.db"
GENDER_DEFAULT = (
    HERE / "powerbi" / "output" / "reports"
    / "4d9a44e8-b3d9-4b67-a62e-80c69247683d" / "dump_student_gender.csv")

VALID_YEARS = {"2565", "2566", "2567", "2568", "2569"}
SCHOOL_SIZES = {"ขนาดเล็ก", "ขนาดกลาง", "ขนาดใหญ่", "ขนาดใหญ่พิเศษ"}

MASTER_SCHEMA = """
CREATE TABLE dim_subdistricts (
  subdistrict_id   INTEGER PRIMARY KEY,
  subdistrict_name TEXT,
  district_name    TEXT,
  province_name    TEXT,
  region_name      TEXT
);

CREATE TABLE dim_agencies (
  agency_id   INTEGER PRIMARY KEY,
  agency_name TEXT,
  org_name    TEXT,
  dept_name   TEXT,
  area_name   TEXT
);

CREATE TABLE dim_schools (
  school_code    INTEGER PRIMARY KEY,
  school_name    TEXT,
  subdistrict_id INTEGER REFERENCES dim_subdistricts(subdistrict_id),
  agency_id      INTEGER REFERENCES dim_agencies(agency_id)
);

CREATE TABLE fact_school_stats (
  school_code    INTEGER NOT NULL REFERENCES dim_schools(school_code),
  academic_year  INTEGER NOT NULL,
  semester       INTEGER NOT NULL,
  school_size    TEXT,
  school_size_raw TEXT,
  student_count  INTEGER,
  student_male   INTEGER,
  student_female INTEGER,
  teacher_count  INTEGER,
  teacher_male   INTEGER,
  teacher_female INTEGER,
  PRIMARY KEY (school_code, academic_year, semester)
);
CREATE INDEX idx_fact_year_sem ON fact_school_stats(academic_year, semester);
"""


def mb(path: Path) -> str:
    if not path.exists():
        return "n/a"
    n = path.stat().st_size
    return f"{n:,} B  ({n / 1e6:.1f} MB)"


def open_dst(path: Path) -> sqlite3.Connection:
    """Fresh DB with compact/fast PRAGMAs; page_size must precede any DDL."""
    if path.exists():
        path.unlink()
    con = sqlite3.connect(path)
    con.execute("PRAGMA page_size = 4096")
    con.execute("PRAGMA synchronous = OFF")
    con.execute("PRAGMA journal_mode = MEMORY")
    return con


def derive_size(n) -> str | None:
    """OBEC school-size class from a student count."""
    if n is None or (isinstance(n, float) and np.isnan(n)):
        return None
    n = int(n)
    if n <= 119:
        return "ขนาดเล็ก"
    if n <= 719:
        return "ขนาดกลาง"
    if n <= 1679:
        return "ขนาดใหญ่"
    return "ขนาดใหญ่พิเศษ"


def clean_school_size(df: pd.DataFrame) -> int:
    """Populate school_size (4 Thai classes / derived) + school_size_raw.

    Returns the number of rows whose value was derived from student_count.
    """
    raw = df["school_size"]
    bad = ~raw.isin(SCHOOL_SIZES)
    sraw = raw.astype(object)
    # keep the original only where it deviates from the 4 classes
    # (numeric strings like '129' stay; standard/blank -> NULL)
    df["school_size_raw"] = sraw.where(bad & (sraw != ""))
    df["school_size"] = raw.where(~bad).astype(object)
    df.loc[bad, "school_size"] = df.loc[bad, "student_count"].map(derive_size)
    n_fixed = int(bad.sum())
    # assertions: no numeric strings may survive in school_size
    rem = df["school_size"].dropna()
    assert not rem.astype(str).str.fullmatch(r"[0-9.]+").any(), \
        "numeric strings remain in school_size"
    assert set(rem.unique()) <= SCHOOL_SIZES, \
        f"unexpected school_size values: {set(rem.unique()) - SCHOOL_SIZES}"
    return n_fixed


def find_gender_csv(path: Path) -> Path | None:
    if path and path.exists():
        return path
    # fall back to the raw entity-named dump
    alt = path.with_name("dump_WarehouseSchoolViewsTotal.csv")
    return alt if alt.exists() else None


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", default=str(SRC_DEFAULT))
    ap.add_argument("--master", default=str(MASTER_DEFAULT))
    ap.add_argument("--backup", default=str(BACKUP_DEFAULT))
    ap.add_argument("--gender-csv", default=str(GENDER_DEFAULT),
                    help="per-school student gender dump; skipped if missing")
    a = ap.parse_args()
    t0 = time.time()

    src_db = Path(a.src)
    src = sqlite3.connect(f"file:{src_db}?mode=ro", uri=True)
    log.info("reading %s", src_db)

    school_cols = ["academic_year", "semester", "school_code", "school_name",
                   "org_name", "province", "district", "subdistrict",
                   "subdistrict_id", "dept_name", "area_name", "school_size",
                   "region", "agency", "student_count"]
    sc = pd.read_sql(f"SELECT {','.join(school_cols)} FROM school_records", src)
    tr = pd.read_sql("SELECT school_code, academic_year, semester, teacher_count,"
                     " teacher_male, teacher_female FROM teacher_records", src)
    # shrink repeated Thai text columns
    for c in ["school_name", "org_name", "province", "district", "subdistrict",
              "dept_name", "area_name", "school_size", "region", "agency"]:
        sc[c] = sc[c].astype("category")
    sc["student_count"] = pd.to_numeric(sc["student_count"], errors="coerce")
    for c in ["teacher_count", "teacher_male", "teacher_female"]:
        tr[c] = pd.to_numeric(tr[c], errors="coerce")
    log.info("loaded school_records=%s teacher_records=%s", f"{len(sc):,}", f"{len(tr):,}")

    # ------------------------------------------------------------------ clean
    year_ok = sc["academic_year"].isin(VALID_YEARS)
    code_ok = sc["school_code"].astype(str).str.fullmatch(r"\d+")
    n_bad = int((~year_ok | ~code_ok).sum())
    if n_bad:
        log.info("dropping %d junk school_records rows", n_bad)
    sc = sc[year_ok & code_ok].copy()

    t_ok = tr["academic_year"].isin(VALID_YEARS) & \
        tr["school_code"].astype(str).str.fullmatch(r"\d+")
    n_tbad = int((~t_ok).sum())
    if n_tbad:
        log.info("dropping %d junk teacher_records rows", n_tbad)
    tr = tr[t_ok].copy()

    n_derived = clean_school_size(sc)
    log.info("school_size: derived %d rows from student_count", n_derived)

    # ------------------------------------------------------------------ dims
    log.info("building dims")
    geo = sc[["subdistrict_id", "subdistrict", "district", "province", "region"]]
    geo = geo[geo["subdistrict_id"].notna() &
              (geo["subdistrict_id"].astype(str) != "")]
    dim_sub = (geo.groupby("subdistrict_id", observed=True)
                 .agg(subdistrict_name=("subdistrict", "first"),
                      district_name=("district", "first"),
                      province_name=("province", "first"),
                      region_name=("region", "first"))
                 .reset_index())
    dim_sub["subdistrict_id"] = pd.to_numeric(
        dim_sub["subdistrict_id"], errors="coerce")
    dim_sub = dim_sub.dropna(subset=["subdistrict_id"])
    dim_sub["subdistrict_id"] = dim_sub["subdistrict_id"].astype("int64")

    ag = sc[["agency", "org_name", "dept_name", "area_name"]].astype(object)
    dim_ag = (ag.fillna("").drop_duplicates()
                .reset_index(drop=True))
    dim_ag.insert(0, "agency_id", range(1, len(dim_ag) + 1))
    dim_ag.columns = ["agency_id", "agency_name", "org_name", "dept_name", "area_name"]

    sc["y_i"] = sc["academic_year"].astype(int)
    sc["s_i"] = sc["semester"].astype(int)
    latest = (sc.sort_values(["y_i", "s_i"])
                .drop_duplicates("school_code", keep="last")
                [["school_code", "school_name", "subdistrict_id",
                  "agency", "org_name", "dept_name", "area_name"]])
    latest["agency_key"] = list(zip(
        latest["agency"].astype(object).fillna(""),
        latest["org_name"].astype(object).fillna(""),
        latest["dept_name"].astype(object).fillna(""),
        latest["area_name"].astype(object).fillna("")))
    key2ag = {tuple(r[1:]): r[0] for r in dim_ag.itertuples(index=False)}
    dim_sch = pd.DataFrame({
        "school_code": latest["school_code"].astype("int64"),
        "school_name": latest["school_name"].astype(object),
        "subdistrict_id": pd.to_numeric(
            latest["subdistrict_id"], errors="coerce").astype("Int64"),
        "agency_id": latest["agency_key"].map(key2ag).astype("Int64"),
    })
    n_orphan = int(dim_sch["subdistrict_id"].isna().sum())
    if n_orphan:
        log.info("dim_schools: %d schools lack subdistrict_id", n_orphan)

    # ------------------------------------------------------------------ fact
    fact = sc[["school_code", "y_i", "s_i", "school_size",
               "school_size_raw", "student_count"]].copy()
    fact["school_code"] = fact["school_code"].astype("int64")
    fact = fact.merge(
        tr.rename(columns={"academic_year": "y_i", "semester": "s_i"})
          .assign(school_code=lambda d: d["school_code"].astype("int64"),
                  y_i=lambda d: d["y_i"].astype(int), s_i=lambda d: d["s_i"].astype(int)),
        on=["school_code", "y_i", "s_i"], how="outer")

    gpath = find_gender_csv(Path(a.gender_csv))
    if gpath:
        log.info("merging student gender from %s", gpath)
        g = pd.read_csv(gpath, encoding="utf-8-sig", dtype=str)
        g = g[g["academic_year"].isin(VALID_YEARS)]
        g = g.dropna(subset=["school_code"])
        g = g[g["school_code"].astype(str).str.fullmatch(r"\d+")
              & g["gander"].isin(("1", "2"))]
        g["n"] = pd.to_numeric(g["student_count"], errors="coerce")
        piv = (g.pivot_table(index=["school_code", "academic_year", "semester"],
                             columns="gander", values="n", aggfunc="sum")
                 .rename(columns={"1": "student_male", "2": "student_female"})
                 .reset_index())
        piv["school_code"] = piv["school_code"].astype("int64")
        piv = piv.rename(columns={"academic_year": "y_i", "semester": "s_i"})
        piv["y_i"] = piv["y_i"].astype(int)
        piv["s_i"] = piv["s_i"].astype(int)
        fact = fact.merge(piv, on=["school_code", "y_i", "s_i"], how="outer")
        # reconcile: gender sum vs canonical student_count
        both = fact.dropna(subset=["student_count", "student_male", "student_female"])
        mism = both[(both["student_male"] + both["student_female"]).round()
                    != both["student_count"].round()]
        log.info("gender coverage: %s fact rows carry male/female; "
                 "%s rows where male+female != student_count",
                 f"{len(both):,}", f"{len(mism):,}")
    else:
        log.warning("gender CSV not found — student_male/female will be NULL")
        fact["student_male"] = np.nan
        fact["student_female"] = np.nan

    fact["school_size"] = fact["school_size"].astype(object)
    fact["school_size_raw"] = fact["school_size_raw"].astype(object)
    fact = fact.rename(columns={"y_i": "academic_year", "s_i": "semester"})
    fact = fact[["school_code", "academic_year", "semester", "school_size",
                 "school_size_raw", "student_count", "student_male",
                 "student_female", "teacher_count", "teacher_male",
                 "teacher_female"]]
    for c in ["student_count", "student_male", "student_female",
              "teacher_count", "teacher_male", "teacher_female"]:
        fact[c] = fact[c].astype("Int64")
    dup = int(fact.duplicated(["school_code", "academic_year", "semester"]).sum())
    if dup:
        log.info("collapsing %d duplicate fact keys", dup)
        fact = (fact.groupby(["school_code", "academic_year", "semester"],
                             as_index=False)
                    .agg({"school_size": "first", "school_size_raw": "first",
                          "student_count": "max", "student_male": "max",
                          "student_female": "max", "teacher_count": "max",
                          "teacher_male": "max", "teacher_female": "max"}))
    missing_dim = int((~fact["school_code"].isin(set(dim_sch["school_code"]))).sum())
    if missing_dim:
        log.info("fact: %d rows reference schools absent from dim_schools",
                 missing_dim)
    log.info("fact rows: %s", f"{len(fact):,}")

    # ------------------------------------------------------------------ write
    master = Path(a.master)
    master.parent.mkdir(parents=True, exist_ok=True)
    con = open_dst(master)
    con.executescript(MASTER_SCHEMA)
    dim_sub.to_sql("dim_subdistricts", con, if_exists="append", index=False)
    dim_ag.to_sql("dim_agencies", con, if_exists="append", index=False)
    dim_sch.to_sql("dim_schools", con, if_exists="append", index=False)
    fact.to_sql("fact_school_stats", con, if_exists="append", index=False,
                chunksize=50_000)
    con.commit()
    con.execute("PRAGMA optimize")
    con.execute("VACUUM")
    con.close()
    log.info("master written -> %s", master)

    # ------------------------------------------------------------------ backup
    backup = Path(a.backup)
    bcon = open_dst(backup)
    bcon.execute(f"ATTACH DATABASE '{src_db.as_posix()}' AS src")
    for tbl in ("visuals", "visual_data", "extract_runs", "dump_data"):
        ddl = src.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name=?",
            (tbl,)).fetchone()
        bcon.execute(ddl[0])
        bcon.execute(f"INSERT INTO {tbl} SELECT * FROM src.{tbl}")
        log.info("backup: %s (%s rows)", tbl,
                 f"{src.execute(f'SELECT COUNT(*) FROM {tbl}').fetchone()[0]:,}")
    bcon.execute("CREATE INDEX idx_vd ON visual_data(report_id, page, visual)")
    bcon.commit()
    bcon.execute("PRAGMA optimize")
    bcon.execute("VACUUM")
    bcon.close()
    log.info("backup written -> %s", backup)

    # ------------------------------------------------------------------ report
    print("\n" + "=" * 64)
    print("optimize_master_db complete")
    print("=" * 64)
    print(f"source   powerbi_edu.db         : {mb(src_db)}")
    print(f"master   master_edu.db         : {mb(master)}")
    print(f"backup   visual_data_backup.db : {mb(backup)}")
    print(f"rows     dim_subdistricts={len(dim_sub):,}  dim_agencies={len(dim_ag):,}  "
          f"dim_schools={len(dim_sch):,}  fact_school_stats={len(fact):,}")
    print(f"cleaned  school_size derived={n_derived:,}  junk school={n_bad}  "
          f"junk teacher={n_tbad}")
    print(f"elapsed  {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
