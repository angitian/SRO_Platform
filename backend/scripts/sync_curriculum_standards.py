"""
Cron job สำหรับ sync มาตรฐานจาก API หน่วยงาน
รันทุกวันอาทิตย์ เวลา 02:00
"""

import asyncio
import logging
from app.config.database import AsyncSessionLocal
from plugins.kru.curriculum_importer import CurriculumImporter

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def main():
    async with AsyncSessionLocal() as db:
        importer = CurriculumImporter(db)

        logger.info("Syncing curriculum standards...")

        # Sync OBEC
        logger.info("Syncing OBEC...")
        obec_standards = importer.sync_obec_api()
        if obec_standards:
            obec_standards = importer.validate_duplicate(obec_standards)
            inserted = await importer.bulk_insert_to_db(obec_standards)
            logger.info(f"OBEC: Inserted {inserted} standards")
        else:
            logger.info("OBEC: No data or API not available")

        # Sync MOE (เมื่อมี API)
        # obec_standards = importer.sync_moe_api() ...

        logger.info("Sync complete")


if __name__ == "__main__":
    asyncio.run(main())
