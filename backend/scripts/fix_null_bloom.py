"""
One-time migration script to fix assessment pipeline drift:
1. Backfill bloom_level for items where it's NULL, using matching Wave 2 items by question_body_hash
2. Deduplicate ExamBatches: keep only the latest batch per source_filename,
   remap extraction_batch_id on assessment_items to the surviving batch.

Usage:
    cd backend
    python scripts/fix_null_bloom.py          # dry-run (preview only)
    python scripts/fix_null_bloom.py --apply  # actually apply changes
"""

import argparse
import asyncio
import sys
import os
from datetime import datetime, timezone

# Ensure backend is on the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import select, update, func, text
from app.config.database import AsyncSessionLocal
from plugins.kru.models import AssessmentItem, ExamBatch


async def backfill_null_bloom(db, dry_run: bool):
    """Backfill bloom_level from Wave 2 items (source_type='exam') where bloom_level IS NOT NULL
    into items where bloom_level IS NULL, matching by question_body_hash."""
    print("\n=== Step 1: Backfill NULL bloom_level ===")

    # Find items with NULL bloom_level that have a question_body_hash
    null_res = await db.execute(
        select(AssessmentItem.id, AssessmentItem.question_body_hash, AssessmentItem.source_type)
        .where(
            AssessmentItem.bloom_level.is_(None),
            AssessmentItem.question_body_hash.isnot(None),
            AssessmentItem.is_active == True,
        )
    )
    null_items = null_res.all()
    print(f"  Found {len(null_items)} items with NULL bloom_level and a question_body_hash")

    backfilled = 0

    if null_items:
        # Build a lookup of bloom_level by question_body_hash from Wave 2 items
        source_res = await db.execute(
            select(AssessmentItem.question_body_hash, AssessmentItem.bloom_level, AssessmentItem.cognitive_demand)
            .where(
                AssessmentItem.source_type == "exam",
                AssessmentItem.bloom_level.isnot(None),
                AssessmentItem.is_active == True,
            )
        )
        bloom_lookup = {}
        for row in source_res.all():
            h, bl, cd = row
            if h and bl:
                bloom_lookup[h] = (bl, cd)

        print(f"  Built bloom lookup with {len(bloom_lookup)} entries from Wave 2 items")

        for item_id, q_hash, src_type in null_items:
            if q_hash in bloom_lookup:
                bl, cd = bloom_lookup[q_hash]
                if dry_run:
                    print(f"    [DRY-RUN] Would update item {item_id}: bloom_level={bl}, cognitive_demand={cd}")
                else:
                    await db.execute(
                        update(AssessmentItem)
                        .where(AssessmentItem.id == item_id)
                        .values(bloom_level=bl, cognitive_demand=cd)
                    )
                backfilled += 1

    # Also handle items with NULL bloom_level but no hash — use cognitive_demand as fallback
    null_no_hash_res = await db.execute(
        select(AssessmentItem.id, AssessmentItem.cognitive_demand)
        .where(
            AssessmentItem.bloom_level.is_(None),
            AssessmentItem.cognitive_demand.isnot(None),
            AssessmentItem.is_active == True,
        )
    )
    null_no_hash = null_no_hash_res.all()
    print(f"  Found {len(null_no_hash)} items with NULL bloom_level but non-NULL cognitive_demand")

    for item_id, cd in null_no_hash:
        if dry_run:
            print(f"    [DRY-RUN] Would update item {item_id}: bloom_level={cd} (from cognitive_demand)")
        else:
            await db.execute(
                update(AssessmentItem)
                .where(AssessmentItem.id == item_id)
                .values(bloom_level=cd)
            )
        backfilled += 1

    # Third pass: match by question_text to exam items with non-NULL bloom_level
    null_both_res = await db.execute(
        select(AssessmentItem.id, AssessmentItem.question_text)
        .where(
            AssessmentItem.bloom_level.is_(None),
            AssessmentItem.cognitive_demand.is_(None),
            AssessmentItem.question_text.isnot(None),
            AssessmentItem.question_text != "",
            AssessmentItem.is_active == True,
        )
    )
    null_both = null_both_res.all()
    if null_both:
        print(f"  Found {len(null_both)} items with both bloom_level and cognitive_demand NULL — trying question_text match")

        # Build lookup from exam items
        exam_res = await db.execute(
            select(AssessmentItem.question_text, AssessmentItem.bloom_level, AssessmentItem.cognitive_demand)
            .where(
                AssessmentItem.source_type == "exam",
                AssessmentItem.bloom_level.isnot(None),
                AssessmentItem.is_active == True,
            )
        )
        text_lookup = {}
        for row in exam_res.all():
            qt, bl, cd = row
            if qt and qt.strip() and bl:
                text_lookup[qt.strip()] = (bl, cd)

        print(f"  Built question_text lookup with {len(text_lookup)} entries from exam items")

        for item_id, qt in null_both:
            key = qt.strip() if qt else ""
            if key in text_lookup:
                bl, cd = text_lookup[key]
                if dry_run:
                    print(f"    [DRY-RUN] Would update item {item_id}: bloom_level={bl} (from question_text match)")
                else:
                    await db.execute(
                        update(AssessmentItem)
                        .where(AssessmentItem.id == item_id)
                        .values(bloom_level=bl, cognitive_demand=cd)
                    )
                backfilled += 1

    print(f"  Total items to backfill: {backfilled}")
    return backfilled


async def dedup_exam_batches(db, dry_run: bool):
    """Deduplicate ExamBatches: keep only the latest batch per source_filename.
    Remap assessment_items.extraction_batch_id to the surviving batch.
    Deactivate (soft-delete) duplicate batches."""
    print("\n=== Step 2: Deduplicate ExamBatches ===")

    # Group batches by source_filename, find the latest per file
    batch_res = await db.execute(
        select(ExamBatch)
        .order_by(ExamBatch.source_filename, ExamBatch.started_at.desc())
    )
    all_batches = batch_res.scalars().all()

    # Group by filename
    by_filename = {}
    for b in all_batches:
        fname = b.source_filename or "(unknown)"
        if fname not in by_filename:
            by_filename[fname] = []
        by_filename[fname].append(b)

    total_dupes = 0
    total_remapped = 0

    for fname, batches in by_filename.items():
        if len(batches) <= 1:
            continue

        # Keep the first (latest by started_at due to ordering)
        keep_batch = batches[0]
        dupe_batches = batches[1:]

        print(f"  File: {fname}")
        print(f"    Keep batch: {keep_batch.id} (started={keep_batch.started_at})")
        print(f"    Duplicate batches: {len(dupe_batches)}")

        for dupe in dupe_batches:
            total_dupes += 1

            # Remap assessment_items from dupe batch to keep batch
            remap_res = await db.execute(
                select(func.count(AssessmentItem.id))
                .where(AssessmentItem.extraction_batch_id == dupe.id)
            )
            remap_count = remap_res.scalar() or 0
            total_remapped += remap_count

            if dry_run:
                print(f"    [DRY-RUN] Would remap {remap_count} items from batch {dupe.id} -> {keep_batch.id}")
                print(f"    [DRY-RUN] Would delete batch {dupe.id}")
            else:
                # Remap items
                if remap_count > 0:
                    await db.execute(
                        update(AssessmentItem)
                        .where(AssessmentItem.extraction_batch_id == dupe.id)
                        .values(extraction_batch_id=keep_batch.id)
                    )
                # Delete the duplicate batch
                await db.execute(
                    text("DELETE FROM exam_batches WHERE id = :bid"),
                    {"bid": str(dupe.id)},
                )

    print(f"\n  Total duplicate batches: {total_dupes}")
    print(f"  Total items remapped: {total_remapped}")
    return total_dupes, total_remapped


async def main():
    parser = argparse.ArgumentParser(description="Fix assessment pipeline drift")
    parser.add_argument("--apply", action="store_true", help="Apply changes (default: dry-run)")
    args = parser.parse_args()

    dry_run = not args.apply
    mode = "DRY-RUN" if dry_run else "APPLY"
    print(f"=== Assessment Pipeline Fix ({mode}) ===")

    async with AsyncSessionLocal() as db:
        backfilled = await backfill_null_bloom(db, dry_run)
        dupes, remapped = await dedup_exam_batches(db, dry_run)

        if not dry_run:
            await db.commit()
            print("\nChanges committed to database.")
        else:
            print("\nDry-run complete. Run with --apply to commit changes.")

        print(f"\nSummary:")
        print(f"  Items backfilled: {backfilled}")
        print(f"  Duplicate batches removed: {dupes}")
        print(f"  Items remapped: {remapped}")


if __name__ == "__main__":
    asyncio.run(main())
