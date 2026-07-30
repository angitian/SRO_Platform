"""
Extraction Service for SRO App V2

Core extraction orchestrator that manages the extraction workflow:
- Create extraction runs for documents
- Execute extraction: text extract → chunk → LLM → SROs
"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func
from typing import List
from uuid import UUID
import logging
from datetime import datetime, timedelta

from app.models.extraction_run import ExtractionRun, ExtractionStatus, PluginType, ProviderType
from app.models.user_plugin_setting import UserPluginSetting
from app.models.document import Document
from app.models.text_chunk import TextChunk
from app.models.sro import SRO

logger = logging.getLogger(__name__)

# Timeout for extraction runs (in minutes)
EXTRACTION_TIMEOUT_MINUTES = 30


async def check_stuck_runs(db: AsyncSession):
    """
    Check for stuck extraction runs (running for too long) and mark them as failed
    
    Args:
        db: Database session
    """
    timeout_threshold = datetime.utcnow() - timedelta(minutes=EXTRACTION_TIMEOUT_MINUTES)
    
    result = await db.execute(
        select(ExtractionRun).where(
            and_(
                ExtractionRun.status == ExtractionStatus.RUNNING,
                ExtractionRun.started_at < timeout_threshold
            )
        )
    )
    
    stuck_runs = result.scalars().all()
    
    for run in stuck_runs:
        logger.warning(f"Marking stuck run {run.id} as failed (timeout)")
        run.mark_failed(f"Extraction timed out after {EXTRACTION_TIMEOUT_MINUTES} minutes")
    
    if stuck_runs:
        await db.commit()


async def create_runs(
    document_id: UUID,
    plugin_types: List[PluginType],
    user_id: UUID,
    db: AsyncSession
) -> List[ExtractionRun]:
    """
    Create extraction runs for a document with specified plugins
    
    Args:
        document_id: Document ID to create runs for
        plugin_types: List of plugin types to run
        user_id: User ID creating the runs
        db: Database session
    
    Returns:
        List of created ExtractionRun objects
    """
    runs = []
    
    for plugin_type in plugin_types:
        # Get user's plugin settings
        result = await db.execute(
            select(UserPluginSetting).where(
                and_(
                    UserPluginSetting.user_id == user_id,
                    UserPluginSetting.plugin_type == plugin_type
                )
            )
        )
        setting = result.scalar_one_or_none()
        
        # Use default settings if not configured
        if setting:
            provider = setting.provider
            model = setting.model
            settings = setting.extra_config or {}
        else:
            provider = ProviderType.OLLAMA
            model = "llama3.2:3b"
            settings = {}
        
        # Create extraction run
        run = ExtractionRun(
            document_id=document_id,
            plugin_type=plugin_type,
            provider=provider,
            model=model,
            status=ExtractionStatus.PENDING,
            settings=settings,
        )
        
        db.add(run)
        runs.append(run)
    
    await db.commit()
    
    # Refresh to get IDs
    for run in runs:
        await db.refresh(run)
    
    logger.info(f"Created {len(runs)} extraction runs for document {document_id}")
    return runs


async def run_extraction(run_id: str, db: AsyncSession):
    """
    Execute extraction run: text extract → chunk → LLM → SROs
    
    This is a background worker that processes a single extraction run.
    
    Args:
        run_id: ExtractionRun ID to process
        db: Database session
    """
    from app.services.llm.base import get_provider
    from app.services.plugins.base import get_plugin_extractor
    
    # Fetch the run
    result = await db.execute(
        select(ExtractionRun).where(ExtractionRun.id == UUID(run_id))
    )
    run = result.scalar_one_or_none()
    
    if not run:
        logger.error(f"Extraction run {run_id} not found")
        return
    
    # Mark as running
    run.mark_started()
    await db.commit()
    
    logger.info(f"Starting extraction run {run_id} for plugin {run.plugin_type}")
    
    try:
        # Get the document
        doc_result = await db.execute(
            select(Document).where(Document.id == run.document_id)
        )
        document = doc_result.scalar_one_or_none()
        
        if not document:
            raise ValueError(f"Document {run.document_id} not found")
        
        # TODO: Extract text from document (PDF parsing, etc.)
        # For now, use content_preview as placeholder
        text_content = document.content_preview or ""
        
        if not text_content:
            raise ValueError("No text content available for extraction")
        
        # TODO: Chunk the text
        # For now, create a single chunk as placeholder
        chunk = TextChunk(
            document_id=document.id,
            extraction_run_id=run.id,
            chunk_index=0,
            content=text_content,
            word_count=len(text_content.split()),
            character_count=len(text_content),
        )
        db.add(chunk)
        await db.commit()
        await db.refresh(chunk)
        
        # Get LLM provider
        provider = get_provider(run.provider.value, {"model": run.model})
        
        # Get plugin extractor
        plugin_extractor = get_plugin_extractor(run.plugin_type.value)
        
        # Extract SROs using LLM
        sro_data = await provider.extract_sros(
            text=text_content,
            prompt=plugin_extractor.get_prompt()
        )
        
        # Insert SROs
        for sro_item in sro_data:
            sro = SRO(
                document_id=document.id,
                extraction_run_id=run.id,
                text_chunk_id=chunk.id,
                plugin_type=run.plugin_type,
                subject=sro_item.get("subject", ""),
                relationship_type=sro_item.get("relationship_type", "affects"),
                object=sro_item.get("object", ""),
                context=sro_item.get("context"),
                confidence=sro_item.get("confidence", 0.7),
                subject_type=sro_item.get("subject_type", "concept"),
                object_type=sro_item.get("object_type", "concept"),
            )
            db.add(sro)
        
        await db.commit()
        
        # Mark as completed
        run.mark_completed()
        await db.commit()
        
        logger.info(f"Extraction run {run_id} completed successfully with {len(sro_data)} SROs")
        
    except Exception as e:
        logger.error(f"Extraction run {run_id} failed: {str(e)}", exc_info=True)
        run.mark_failed(str(e))
        await db.commit()
    finally:
        # Ensure session is closed to prevent connection leaks
        if db.is_active:
            await db.close()
