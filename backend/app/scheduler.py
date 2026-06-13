from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
import logging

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


def start_scheduler():
    scheduler.add_job(
        run_curriculum_sync,
        CronTrigger(day_of_week='sun', hour=2, minute=0),
        id='curriculum_sync',
        replace_existing=True
    )
    scheduler.start()
    logger.info("Scheduler started")
