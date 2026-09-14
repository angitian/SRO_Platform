"""
Seed the ``schools`` table from the MOE/OBEC school catalog (school68.xlsx).

Source: docs/v2/school68.xlsx — "สถานศึกษาตามสังกัดของประเทศไทย 2568"
(catalog.moe.go.th). License: Open Data Common (ข้อมูลสาธารณะ).
School names/codes are organisational data, not personal data (PDPA n/a).

Behavior:
  - Idempotent upsert by ``code`` (INSERT ... ON CONFLICT (code) DO UPDATE).
  - Never deletes rows — existing rows (e.g. created by teacher saves) are
    only updated with official master fields; business columns
    (school_mode_enabled, default_standards, is_active, academic_levels)
    are never overwritten.
  - Safe to re-run yearly when a new catalog file is available.

Usage (from backend/):
    python scripts/seed_obec_schools.py [path/to/school68.xlsx]
"""

import argparse
import asyncio
import logging
from pathlib import Path

import openpyxl
from sqlalchemy import literal_column
from sqlalchemy.dialects.postgresql import insert

from app.config.database import AsyncSessionLocal
from app.services.school_import import map_row
# Import order mirrors app/main.py (avoids the plugins.kru.models ↔ app.models.project cycle)
from app.models.project import Project  # noqa: F401
from plugins.kru.models import School

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BATCH_SIZE = 1000

# Official master fields updated on conflict; business columns are excluded.
UPSERT_SET = {
    "name": School.name,
    "address": School.address,
    "district": School.district,
    "province": School.province,
    "sub_district": School.sub_district,
    "department_code": School.department_code,
    "department_name": School.department_name,
    "postcode": School.postcode,
    "latitude": School.latitude,
    "longitude": School.longitude,
    "school_type": School.school_type,
    "contact_phone": School.contact_phone,
    "contact_email": School.contact_email,
    "website": School.website,
    "data_source": School.data_source,
    "data_year": School.data_year,
}


def iter_school_rows(file_path: Path):
    """Yield cleaned school dicts from the xlsx, streaming (read_only)."""
    wb = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
    try:
        ws = wb.active
        rows = ws.iter_rows(values_only=True)
        next(rows, None)  # skip header
        for row in rows:
            mapped = map_row(row)
            if mapped is not None:
                yield mapped
    finally:
        wb.close()


async def seed(file_path: Path) -> dict:
    """Run the upsert; returns {'inserted': n, 'updated': n, 'total': n}."""
    counts = {"inserted": 0, "updated": 0, "total": 0}
    batch: list[dict] = []

    async def flush(batch_rows: list[dict]) -> None:
        async with AsyncSessionLocal() as db:
            # `xmax = 0` marks genuinely inserted rows (PostgreSQL conflict trick);
            # conflicted+updated rows have a non-zero xmax.
            stmt = (
                insert(School)
                .values(batch_rows)
                .on_conflict_do_update(
                    index_elements=[School.code],
                    set_=UPSERT_SET,
                )
                .returning((literal_column("xmax") == 0).label("_inserted"))
            )
            result = await db.execute(stmt)
            inserted = sum(1 for r in result.all() if r._inserted)
            await db.commit()
            counts["inserted"] += inserted
            counts["total"] += len(batch_rows)

    for mapped in iter_school_rows(file_path):
        batch.append(mapped)
        if len(batch) >= BATCH_SIZE:
            await flush(batch)
            batch = []
            logger.info("Seeded %d schools so far...", counts["total"])

    if batch:
        await flush(batch)

    return counts


async def main() -> None:
    parser = argparse.ArgumentParser(description="Seed schools from school68.xlsx")
    default_path = Path(__file__).resolve().parents[2] / "docs" / "v2" / "school68.xlsx"
    parser.add_argument("path", nargs="?", type=Path, default=default_path,
                        help="Path to school68.xlsx (default: docs/v2/school68.xlsx)")
    args = parser.parse_args()

    if not args.path.exists():
        logger.error("File not found: %s", args.path)
        raise SystemExit(1)

    logger.info("Seeding schools from %s ...", args.path)
    counts = await seed(args.path)
    logger.info(
        "Done — total=%d inserted=%d updated=%d (source=%s, year=%s)",
        counts["total"],
        counts["inserted"],
        counts["total"] - counts["inserted"],
        "MOE catalog school68",
        "2568",
    )


if __name__ == "__main__":
    asyncio.run(main())
