# -*- coding: utf-8 -*-
"""Training dataset export endpoint for KRU fine-tuning data.

Assembles a JSONL dataset from documents that the teacher has explicitly
opted into (``consent_for_training=True``). Each record represents one
unique source file (deduplicated by ``file_hash``) with its extracted
structured content and references to optimized image assets.

PDPA safeguards:
- Only consented documents are included.
- Text is run through an anonymization layer (PII redaction) before export.
- No API keys, secrets, or student plaintext PII are emitted.
- Image assets are referenced by path; the caller must have filesystem
  access to retrieve the actual files.
"""
import json
import logging
import re
from typing import Any, Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_database_session, get_current_active_user
from app.models.document import Document
from app.models.project import Project
from app.models.user import User
from plugins.kru.models import (
    ExamBatch,
    LessonPlan,
    DocumentAsset,
)

logger = logging.getLogger(__name__)
router = APIRouter()


# ── PII redaction (mirrors ai_narrative_dataset.anonymize_text) ─────────
_CITIZEN_ID_RE = re.compile(r"\d{13}")
_PHONE_RE = re.compile(r"0\d{8,9}")
_EMAIL_RE = re.compile(r"[\w\.-]+@[\w\.-]+\.\w+")


def _anonymize_text(text: str) -> str:
    if not text:
        return text
    text = _CITIZEN_ID_RE.sub("[REDACTED-ID]", text)
    text = _PHONE_RE.sub("[REDACTED-PHONE]", text)
    text = _EMAIL_RE.sub("[REDACTED-EMAIL]", text)
    return text


def _anonymize_node(node: Any) -> Any:
    """Recursively redact PII from strings inside a JSON-like structure."""
    if isinstance(node, str):
        return _anonymize_text(node)
    if isinstance(node, dict):
        return {k: _anonymize_node(v) for k, v in node.items()}
    if isinstance(node, list):
        return [_anonymize_node(v) for v in node]
    return node


@router.get("/training-dataset/export")
async def export_training_dataset(
    format: str = Query("jsonl", pattern="^(jsonl)$"),
    limit: int = Query(500, ge=1, le=5000),
    offset: int = Query(0, ge=0),
    source_type: Optional[str] = Query(None, pattern="^(exam|lesson_plan)$"),
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(get_current_active_user),
) -> Dict[str, Any]:
    """Export a fine-tuning dataset (JSONL) from consented documents.

    Deduplicates by ``file_hash`` — only one record per unique file is
    returned, with ``duplicate_count`` indicating how many uploads shared
    that hash. Image assets are deduplicated by their own ``file_hash``.
    """
    # Base query: consented, non-deleted documents
    base = (
        select(
            Document,
            func.count(Document.id).over(partition_by=Document.file_hash).label("dup_count"),
        )
        .join(Project, Document.project_id == Project.id)
        .where(
            Document.consent_for_training == True,
            Document.is_deleted == False,
            Project.is_deleted == False,
        )
    )
    if source_type:
        base = base.where(Document.source_type == source_type)

    # We need to dedup by file_hash in Python because SQLite window functions
    # + DISTINCT ON are awkward. Pull a bounded set and group.
    rows = (await db.execute(base.order_by(Document.created_at.desc()).limit(limit * 3).offset(offset))).all()

    seen_hashes: Dict[str, Document] = {}
    dup_counts: Dict[str, int] = {}
    for row in rows:
        doc = row[0]
        dup = int(row[1]) if len(row) > 1 else 1
        h = doc.file_hash
        dup_counts[h] = max(dup_counts.get(h, 0), dup)
        if h in seen_hashes:
            continue
        seen_hashes[h] = doc

    documents = list(seen_hashes.values())[:limit]

    # Fetch structured content + assets for each document
    records: List[Dict[str, Any]] = []
    image_hash_seen: Dict[str, str] = {}  # hash → asset_id (global dedup)

    for doc in documents:
        structure: Optional[Dict[str, Any]] = None
        content_text: Optional[str] = None
        st = doc.source_type or "exam"

        if st == "exam":
            # Find the ExamBatch linked to this document
            batch = (
                await db.execute(
                    select(ExamBatch)
                    .where(ExamBatch.document_id == doc.id)
                    .order_by(ExamBatch.created_at.desc())
                    .limit(1)
                )
            ).scalar_one_or_none()
            if batch:
                structure = batch.structured_json
                content_text = batch.raw_llm_response and json.dumps(batch.raw_llm_response) if isinstance(batch.raw_llm_response, dict) else None
        elif st == "lesson_plan":
            lp = (
                await db.execute(
                    select(LessonPlan)
                    .where(LessonPlan.document_id == doc.id)
                    .order_by(LessonPlan.created_at.desc())
                    .limit(1)
                )
            ).scalar_one_or_none()
            if lp:
                structure = {"sections": lp.sections} if lp.sections else None
                content_text = lp.description

        # Fallback to extracted_text if no structured content
        if not content_text:
            content_text = doc.extracted_text or ""

        # Anonymize
        content_text = _anonymize_text(content_text)
        structure = _anonymize_node(structure)

        # Assets (deduped by hash)
        asset_rows = (
            await db.execute(
                select(DocumentAsset)
                .where(DocumentAsset.document_id == doc.id)
                .order_by(DocumentAsset.position)
            )
        ).scalars().all()

        image_assets: List[Dict[str, Any]] = []
        for a in asset_rows:
            if a.file_hash and a.file_hash in image_hash_seen:
                # Reference the already-seen asset
                image_assets.append({
                    "asset_id": image_hash_seen[a.file_hash],
                    "path": a.file_path,
                    "mime": a.mime_type,
                    "deduplicated": True,
                })
                continue
            if a.file_hash:
                image_hash_seen[a.file_hash] = str(a.id)
            image_assets.append({
                "asset_id": str(a.id),
                "path": a.file_path,
                "mime": a.mime_type,
                "width": a.width,
                "height": a.height,
                "deduplicated": False,
            })

        records.append({
            "source_type": st,
            "filename": doc.filename,
            "file_hash": doc.file_hash,
            "subject_area": (doc.doc_metadata or {}).get("subject_area"),
            "grade_level": (doc.doc_metadata or {}).get("grade_level"),
            "academic_year": (doc.doc_metadata or {}).get("academic_year"),
            "semester": (doc.doc_metadata or {}).get("semester"),
            "content": content_text,
            "structure": structure,
            "image_assets": image_assets,
            "parser_version": (doc.doc_metadata or {}).get("parser_version"),
            "duplicate_count": dup_counts.get(doc.file_hash, 1),
        })

    return {
        "format": format,
        "count": len(records),
        "unique_files": len(records),
        "total_duplicates": sum(r["duplicate_count"] - 1 for r in records),
        "unique_images": len(image_hash_seen),
        "records": records,
    }
