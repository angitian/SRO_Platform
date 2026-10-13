from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
import logging
from datetime import date

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()


async def run_curriculum_sync():
    from app.config.database import AsyncSessionLocal
    from plugins.kru.curriculum_importer import CurriculumImporter
    async with AsyncSessionLocal() as db:
        importer = CurriculumImporter(db)
        standards = importer.sync_obec_api()
        if standards:
            standards = importer.validate_duplicate(standards)
            inserted = await importer.bulk_insert_to_db(standards)
            logger.info(f"Curriculum sync: inserted {inserted} standards")


def _current_thai_term() -> tuple[str, str]:
    """(academic_year พ.ศ., term) for the current calendar date."""
    today = date.today()
    year_be = today.year + 543
    if 5 <= today.month <= 10:
        return str(year_be), "1"
    return str(year_be - 1 if today.month <= 4 else year_be), "2"


async def run_mission_control_nightly():
    """Nightly 02:00 — rolling horizon + pacing telemetry + hours burn-down
    (M10 — academic-mission-control.md §9; APScheduler, not Celery)."""
    from workers.mission_control.workers import (
        run_hours_burn_down_checker,
        run_pacing_telemetry_all_schools,
        run_rolling_horizon_all_schools,
    )

    await run_rolling_horizon_all_schools()
    year, term = _current_thai_term()
    await run_pacing_telemetry_all_schools(year, term)
    await run_hours_burn_down_checker(year, term)


def start_scheduler():
    scheduler.add_job(
        run_curriculum_sync,
        CronTrigger(day_of_week='sun', hour=2, minute=0),
        id='curriculum_sync',
        replace_existing=True
    )
    scheduler.add_job(
        run_mission_control_nightly,
        CronTrigger(hour=2, minute=5),
        id='mission_control_nightly',
        replace_existing=True,
        misfire_grace_time=3600,
    )
    scheduler.start()
    logger.info("Scheduler started")
