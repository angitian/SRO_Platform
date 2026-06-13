"""
SRO Processing Pipeline for SRO App V2

Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

import asyncio
import logging
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timezone
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager

from .chunker import AdaptiveChunker, TextChunk
from .quality_control import QualityController, QualityReport
from .graph_builder import KnowledgeGraphBuilder
from .entity_resolver import EntityResolver
from app.models.knowledge_graph import SRO, Document
from app.models.entity import Entity

logger = logging.getLogger(__name__)


class PipelineStatus(Enum):
    """Pipeline execution status"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    PAUSED = "paused"


class ProcessingStage(Enum):
    """Processing stages in the pipeline"""
    INITIALIZATION = "initialization"
    CHUNKING = "chunking"
    ENTITY_EXTRACTION = "entity_extraction"
    SRO_EXTRACTION = "sro_extraction"
    QUALITY_CONTROL = "quality_control"
    GRAPH_BUILDING = "graph_building"
    FINALIZATION = "finalization"


@dataclass
class PipelineConfig:
    """Configuration for SRO processing pipeline"""
    # Chunking settings
    max_chunk_size: int = 4000
    min_chunk_size: int = 500
    overlap_ratio: float = 0.1
    semantic_boundaries: bool = True
    
    # Processing settings
    max_workers: int = 4
    batch_size: int = 10
    timeout_per_chunk: float = 30.0
    
    # Quality settings
    min_confidence_threshold: float = 0.7
    enable_quality_control: bool = True
    strict_quality_mode: bool = False
    
    # Retry settings
    max_retries: int = 3
    retry_delay: float = 1.0
    exponential_backoff: bool = True
    
    # Progress tracking
    enable_progress_tracking: bool = True
    progress_callback: Optional[Callable[[Dict[str, Any]], None]] = None
    
    # Output settings
    save_intermediate_results: bool = False
    output_format: str = "json"


@dataclass
class PipelineProgress:
    """Pipeline progress tracking"""
    pipeline_id: str
    current_stage: ProcessingStage
    total_chunks: int
    processed_chunks: int
    failed_chunks: int
    start_time: datetime
    estimated_completion: Optional[datetime] = None
    stage_progress: Dict[str, float] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


@dataclass
class PipelineResult:
    """Pipeline execution result"""
    pipeline_id: str
    status: PipelineStatus
    total_chunks: int
    processed_chunks: int
    failed_chunks: int
    sros_extracted: List[SRO]
    entities_extracted: List[Entity]
    quality_report: Optional[QualityReport] = None
    execution_time: float = 0.0
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


class SROProcessingPipeline:
    """Main SRO processing pipeline with parallel processing and error handling"""
    
    def __init__(self, config: Optional[PipelineConfig] = None):
        self.config = config or PipelineConfig()
        self.pipeline_id = str(uuid.uuid4())
        self.status = PipelineStatus.PENDING
        self.progress = PipelineProgress(
            pipeline_id=self.pipeline_id,
            current_stage=ProcessingStage.INITIALIZATION,
            total_chunks=0,
            processed_chunks=0,
            failed_chunks=0,
            start_time=datetime.now(timezone.utc)
        )
        
        # Initialize components
        self.chunker = AdaptiveChunker(
            max_chunk_size=self.config.max_chunk_size,
            min_chunk_size=self.config.min_chunk_size,
            overlap_ratio=self.config.overlap_ratio,
            semantic_boundaries=self.config.semantic_boundaries
        )
        self.quality_controller = QualityController(
            min_confidence_threshold=self.config.min_confidence_threshold,
            strict_mode=self.config.strict_quality_mode
        )
        self.graph_builder = KnowledgeGraphBuilder()
        self.entity_resolver = EntityResolver()
        
        # Processing state
        self._executor = ThreadPoolExecutor(max_workers=self.config.max_workers)
        self._cancel_event = asyncio.Event()
        self._pause_event = asyncio.Event()
        self._pause_event.set()  # Start unpaused
        
        logger.info(f"Initialized SRO Processing Pipeline: {self.pipeline_id}")
    
    async def process_document(
        self,
        document: Document,
        progress_callback: Optional[Callable[[PipelineProgress], None]] = None
    ) -> PipelineResult:
        """Process a document through the complete SRO pipeline"""
        try:
            self.status = PipelineStatus.RUNNING
            self.progress.current_stage = ProcessingStage.INITIALIZATION
            
            if progress_callback:
                self.config.progress_callback = progress_callback
            
            start_time = datetime.now(timezone.utc)
            
            # Stage 1: Chunking
            await self._update_stage(ProcessingStage.CHUNKING)
            chunks = await self._chunk_document(document)
            
            # Stage 2: Entity Extraction (parallel)
            await self._update_stage(ProcessingStage.ENTITY_EXTRACTION)
            entities = await self._extract_entities_parallel(chunks)
            
            # Stage 3: SRO Extraction (parallel)
            await self._update_stage(ProcessingStage.SRO_EXTRACTION)
            sros = await self._extract_sros_parallel(chunks, entities)
            
            # Stage 4: Quality Control
            if self.config.enable_quality_control:
                await self._update_stage(ProcessingStage.QUALITY_CONTROL)
                quality_report = await self._apply_quality_control(sros, entities)
                sros = quality_report.filtered_sros
            else:
                quality_report = None
            
            # Stage 5: Graph Building
            await self._update_stage(ProcessingStage.GRAPH_BUILDING)
            await self._build_knowledge_graph(sros)
            
            # Stage 6: Finalization
            await self._update_stage(ProcessingStage.FINALIZATION)
            
            # Calculate execution time
            execution_time = (datetime.now(timezone.utc) - start_time).total_seconds()
            
            # Create result
            result = PipelineResult(
                pipeline_id=self.pipeline_id,
                status=PipelineStatus.COMPLETED,
                total_chunks=len(chunks),
                processed_chunks=self.progress.processed_chunks,
                failed_chunks=self.progress.failed_chunks,
                sros_extracted=sros,
                entities_extracted=entities,
                quality_report=quality_report,
                execution_time=execution_time,
                errors=self.progress.errors,
                warnings=self.progress.warnings,
                metadata={
                    "document_id": str(document.id),
                    "document_title": document.title,
                    "processing_config": self.config.__dict__,
                    "completed_at": datetime.now(timezone.utc).isoformat()
                }
            )
            
            self.status = PipelineStatus.COMPLETED
            logger.info(f"Pipeline {self.pipeline_id} completed successfully")
            
            return result
            
        except Exception as e:
            self.status = PipelineStatus.FAILED
            self.progress.errors.append(f"Pipeline failed: {str(e)}")
            logger.error(f"Pipeline {self.pipeline_id} failed: {e}")
            
            return PipelineResult(
                pipeline_id=self.pipeline_id,
                status=PipelineStatus.FAILED,
                total_chunks=self.progress.total_chunks,
                processed_chunks=self.progress.processed_chunks,
                failed_chunks=self.progress.failed_chunks,
                sros_extracted=[],
                entities_extracted=[],
                errors=self.progress.errors,
                execution_time=(datetime.now(timezone.utc) - start_time).total_seconds()
            )
    
    async def _chunk_document(self, document: Document) -> List[TextChunk]:
        """Chunk document using adaptive chunker"""
        try:
            chunks = await self.chunker.chunk_text(
                text=document.content,
                metadata={
                    "document_id": str(document.id),
                    "title": document.title,
                    "content_type": document.content_type
                }
            )
            
            self.progress.total_chunks = len(chunks)
            await self._notify_progress()
            
            logger.info(f"Chunked document into {len(chunks)} chunks")
            return chunks
            
        except Exception as e:
            error_msg = f"Document chunking failed: {str(e)}"
            self.progress.errors.append(error_msg)
            logger.error(error_msg)
            raise
    
    async def _extract_entities_parallel(self, chunks: List[TextChunk]) -> List[Entity]:
        """Extract entities from chunks in parallel"""
        entities = []
        
        # Create batches for parallel processing
        batches = [
            chunks[i:i + self.config.batch_size] 
            for i in range(0, len(chunks), self.config.batch_size)
        ]
        
        for batch_idx, batch in enumerate(batches):
            if self._cancel_event.is_set():
                raise asyncio.CancelledError("Pipeline cancelled")
            
            await self._wait_if_paused()
            
            try:
                # Process batch in parallel
                batch_tasks = [
                    self._extract_entities_from_chunk(chunk) 
                    for chunk in batch
                ]
                
                batch_results = await asyncio.gather(
                    *batch_tasks, 
                    return_exceptions=True
                )
                
                # Process results
                for i, result in enumerate(batch_results):
                    if isinstance(result, Exception):
                        self.progress.failed_chunks += 1
                        self.progress.errors.append(
                            f"Entity extraction failed for chunk {batch_idx * self.config.batch_size + i}: {str(result)}"
                        )
                    else:
                        entities.extend(result)
                        self.progress.processed_chunks += 1
                
                # Update progress
                self.progress.stage_progress["entity_extraction"] = (
                    (batch_idx + 1) / len(batches)
                )
                await self._notify_progress()
                
            except Exception as e:
                error_msg = f"Entity extraction batch {batch_idx} failed: {str(e)}"
                self.progress.errors.append(error_msg)
                logger.error(error_msg)
        
        # Deduplicate entities
        unique_entities = await self._deduplicate_entities(entities)
        
        logger.info(f"Extracted {len(unique_entities)} unique entities")
        return unique_entities
    
    async def _extract_sros_parallel(self, chunks: List[TextChunk], entities: List[Entity]) -> List[SRO]:
        """Extract SROs from chunks in parallel"""
        sros = []
        
        # Create batches for parallel processing
        batches = [
            chunks[i:i + self.config.batch_size] 
            for i in range(0, len(chunks), self.config.batch_size)
        ]
        
        for batch_idx, batch in enumerate(batches):
            if self._cancel_event.is_set():
                raise asyncio.CancelledError("Pipeline cancelled")
            
            await self._wait_if_paused()
            
            try:
                # Process batch in parallel
                batch_tasks = [
                    self._extract_sros_from_chunk(chunk, entities) 
                    for chunk in batch
                ]
                
                batch_results = await asyncio.gather(
                    *batch_tasks, 
                    return_exceptions=True
                )
                
                # Process results
                for i, result in enumerate(batch_results):
                    if isinstance(result, Exception):
                        self.progress.failed_chunks += 1
                        self.progress.errors.append(
                            f"SRO extraction failed for chunk {batch_idx * self.config.batch_size + i}: {str(result)}"
                        )
                    else:
                        sros.extend(result)
                
                # Update progress
                self.progress.stage_progress["sro_extraction"] = (
                    (batch_idx + 1) / len(batches)
                )
                await self._notify_progress()
                
            except Exception as e:
                error_msg = f"SRO extraction batch {batch_idx} failed: {str(e)}"
                self.progress.errors.append(error_msg)
                logger.error(error_msg)
        
        # Deduplicate SROs
        unique_sros = await self._deduplicate_sros(sros)
        
        logger.info(f"Extracted {len(unique_sros)} unique SROs")
        return unique_sros
    
    async def _extract_entities_from_chunk(self, chunk: TextChunk) -> List[Entity]:
        """Extract entities from a single chunk with retry logic"""
        for attempt in range(self.config.max_retries + 1):
            try:
                # This would integrate with your entity extraction service
                # For now, return empty list as placeholder
                await asyncio.sleep(0.1)  # Simulate processing
                
                # TODO: Implement actual entity extraction
                # entities = await entity_extraction_service.extract(chunk.text, chunk.metadata)
                entities = []
                
                return entities
                
            except Exception as e:
                if attempt < self.config.max_retries:
                    delay = self._calculate_retry_delay(attempt)
                    logger.warning(f"Entity extraction attempt {attempt + 1} failed, retrying in {delay}s: {e}")
                    await asyncio.sleep(delay)
                else:
                    raise e
    
    async def _extract_sros_from_chunk(self, chunk: TextChunk, entities: List[Entity]) -> List[SRO]:
        """Extract SROs from a single chunk with retry logic"""
        for attempt in range(self.config.max_retries + 1):
            try:
                # This would integrate with your SRO extraction service
                # For now, return empty list as placeholder
                await asyncio.sleep(0.1)  # Simulate processing
                
                # TODO: Implement actual SRO extraction
                # sros = await sro_extraction_service.extract(chunk.text, entities, chunk.metadata)
                sros = []
                
                return sros
                
            except Exception as e:
                if attempt < self.config.max_retries:
                    delay = self._calculate_retry_delay(attempt)
                    logger.warning(f"SRO extraction attempt {attempt + 1} failed, retrying in {delay}s: {e}")
                    await asyncio.sleep(delay)
                else:
                    raise e
    
    async def _apply_quality_control(self, sros: List[SRO], entities: List[Entity]) -> QualityReport:
        """Apply quality control to extracted SROs and entities"""
        try:
            quality_report = await self.quality_controller.evaluate_quality(sros, entities)
            
            # Update progress
            self.progress.stage_progress["quality_control"] = 1.0
            await self._notify_progress()
            
            logger.info(f"Quality control completed: {quality_report.summary}")
            return quality_report
            
        except Exception as e:
            error_msg = f"Quality control failed: {str(e)}"
            self.progress.errors.append(error_msg)
            logger.error(error_msg)
            raise
    
    async def _build_knowledge_graph(self, sros: List[SRO]):
        """Build knowledge graph from extracted SROs"""
        try:
            await self.graph_builder.build_graph_from_sros(sros)
            
            # Update progress
            self.progress.stage_progress["graph_building"] = 1.0
            await self._notify_progress()
            
            logger.info(f"Knowledge graph built from {len(sros)} SROs")
            
        except Exception as e:
            error_msg = f"Knowledge graph building failed: {str(e)}"
            self.progress.errors.append(error_msg)
            logger.error(error_msg)
            raise
    
    async def _deduplicate_entities(self, entities: List[Entity]) -> List[Entity]:
        """Deduplicate entities using entity resolver"""
        # TODO: Implement entity deduplication using EntityResolver
        # For now, return original list
        return entities
    
    async def _deduplicate_sros(self, sros: List[SRO]) -> List[SRO]:
        """Deduplicate SROs"""
        # TODO: Implement SRO deduplication logic
        # For now, return original list
        return sros
    
    async def _update_stage(self, stage: ProcessingStage):
        """Update current processing stage"""
        self.progress.current_stage = stage
        self.progress.stage_progress[stage.value] = 0.0
        await self._notify_progress()
    
    async def _notify_progress(self):
        """Notify progress callback if configured"""
        if self.config.progress_callback:
            try:
                await self._run_sync(
                    self.config.progress_callback, 
                    self.progress
                )
            except Exception as e:
                logger.warning(f"Progress callback failed: {e}")
    
    async def _run_sync(self, func: Callable, *args):
        """Run synchronous function in thread pool"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(self._executor, func, *args)
    
    def _calculate_retry_delay(self, attempt: int) -> float:
        """Calculate retry delay with exponential backoff"""
        if self.config.exponential_backoff:
            return self.config.retry_delay * (2 ** attempt)
        else:
            return self.config.retry_delay
    
    async def _wait_if_paused(self):
        """Wait if pipeline is paused"""
        await self._pause_event.wait()
    
    async def pause(self):
        """Pause pipeline execution"""
        self._pause_event.clear()
        self.status = PipelineStatus.PAUSED
        logger.info(f"Pipeline {self.pipeline_id} paused")
    
    async def resume(self):
        """Resume pipeline execution"""
        self._pause_event.set()
        self.status = PipelineStatus.RUNNING
        logger.info(f"Pipeline {self.pipeline_id} resumed")
    
    async def cancel(self):
        """Cancel pipeline execution"""
        self._cancel_event.set()
        self.status = PipelineStatus.CANCELLED
        logger.info(f"Pipeline {self.pipeline_id} cancelled")
    
    def get_progress(self) -> PipelineProgress:
        """Get current pipeline progress"""
        return self.progress
    
    def get_status(self) -> PipelineStatus:
        """Get current pipeline status"""
        return self.status
    
    async def cleanup(self):
        """Cleanup pipeline resources"""
        self._executor.shutdown(wait=True)
        logger.info(f"Pipeline {self.pipeline_id} cleaned up")
    
    @asynccontextmanager
    async def managed_execution(self):
        """Context manager for managed pipeline execution"""
        try:
            yield self
        finally:
            await self.cleanup()
    
    def __del__(self):
        """Cleanup on deletion"""
        try:
            self._executor.shutdown(wait=False)
        except Exception:
            pass


class PipelineManager:
    """Manager for multiple pipeline instances"""
    
    def __init__(self, max_concurrent_pipelines: int = 5):
        self.max_concurrent_pipelines = max_concurrent_pipelines
        self.active_pipelines: Dict[str, SROProcessingPipeline] = {}
        self.pipeline_semaphore = asyncio.Semaphore(max_concurrent_pipelines)
        
    async def create_pipeline(
        self, 
        config: Optional[PipelineConfig] = None
    ) -> SROProcessingPipeline:
        """Create a new pipeline instance"""
        async with self.pipeline_semaphore:
            pipeline = SROProcessingPipeline(config)
            self.active_pipelines[pipeline.pipeline_id] = pipeline
            return pipeline
    
    async def get_pipeline(self, pipeline_id: str) -> Optional[SROProcessingPipeline]:
        """Get pipeline by ID"""
        return self.active_pipelines.get(pipeline_id)
    
    async def cancel_pipeline(self, pipeline_id: str) -> bool:
        """Cancel a pipeline"""
        pipeline = self.active_pipelines.get(pipeline_id)
        if pipeline:
            await pipeline.cancel()
            return True
        return False
    
    async def remove_pipeline(self, pipeline_id: str):
        """Remove pipeline from active list"""
        if pipeline_id in self.active_pipelines:
            pipeline = self.active_pipelines.pop(pipeline_id)
            await pipeline.cleanup()
    
    async def cleanup_all(self):
        """Cleanup all active pipelines"""
        for pipeline in list(self.active_pipelines.values()):
            await pipeline.cancel()
            await pipeline.cleanup()
        self.active_pipelines.clear()
    
    def get_active_pipeline_count(self) -> int:
        """Get number of active pipelines"""
        return len(self.active_pipelines)
    
    def get_pipeline_statuses(self) -> Dict[str, PipelineStatus]:
        """Get statuses of all active pipelines"""
        return {
            pipeline_id: pipeline.get_status() 
            for pipeline_id, pipeline in self.active_pipelines.items()
        }
