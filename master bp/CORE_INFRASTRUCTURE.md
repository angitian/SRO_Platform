# SRO System v.1 Core Infrastructure Documentation

## Overview
This document analyzes the current infrastructure of the SRO (Subject-Relation-Object) extraction system and proposes improvements for v.2 with asynchronous modular architecture supporting multi-agent debate and multi-plugin systems.

## Current v.1 Architecture

### 1. Database Connection Layer

#### Current Implementation
```python
# Unified Database Manager (backend/core/database/unified_connection.py)
class UnifiedDatabaseManager:
    - Single database connection for unified architecture
    - Supports PostgreSQL (production) and SQLite (development)
    - SQLCipher encryption for data security
    - Connection pooling with SQLAlchemy
```

**Key Components:**
- `DATABASE_URL` environment variable configuration
- Engine creation with appropriate settings (pool_pre_ping, pool_recycle)
- Session management with context managers
- Automatic table creation through migration scripts

#### Issues in v.1
- Single connection bottleneck for concurrent operations
- No connection pooling optimization for SQLite
- Synchronous database operations blocking the event loop
- Limited error recovery mechanisms

### 2. Text Chunking Logic

#### Current Implementation
```python
# Text Splitter (backend/core/logic/utils/text_splitter.py)
class TextSplitter:
    def __init__(self, chunk_size=1500, chunk_overlap=500):
        # Fixed-size chunking with overlap
        # No semantic boundary detection
        # No adaptive sizing based on content type
```

**Current Features:**
- Fixed chunk size (1500 chars) with overlap (500 chars)
- Simple character-based splitting
- No preservation of sentence boundaries
- No content-aware chunking

### 3. Status Management System

#### Current Status States
```python
# Source Status States
PENDING = "pending"
PROCESSING = "processing"
COMPLETED = "completed"
FAILED = "failed"

# Chunk Status States  
PENDING = "pending"
PROCESSING = "processing"
COMPLETED = "completed"
FAILED = "failed"
```

**Current Implementation:**
- Status tracking in `sources` and `res_chunks` tables
- No atomic status updates (race conditions possible)
- No retry mechanism for failed chunks
- No progress tracking at granular level

### 4. File Handling System

#### Current Implementation
```python
# PDF Service (backend/core/logic/utils/pdf_service.py)
class PDFService:
    def read_full_text(self, file_path):
        # PyMuPDF-based text extraction
        # No OCR for scanned documents
        # No format preservation
```

**Features:**
- Basic PDF text extraction using PyMuPDF
- File path-based storage system
- No document format validation
- Limited error handling for corrupted files

## Proposed v.2 Infrastructure Improvements

### 1. Asynchronous Database Layer

#### Proposed Architecture
```python
# Async Database Manager (v.2)
class AsyncDatabaseManager:
    async def __init__(self):
        # Connection pooling with asyncpg (PostgreSQL) or aiosqlite
        # Automatic connection recovery
        # Transaction management with async context managers
        # Query optimization and caching
        
    async def get_connection_pool(self):
        # Dynamic pool sizing based on load
        # Health checks and connection validation
        # Graceful degradation on connection failures
        
    async def execute_with_retry(self, query, params, max_retries=3):
        # Exponential backoff retry mechanism
        # Deadlock detection and resolution
        # Query performance monitoring
```

**Key Improvements:**
- **Async/Await Pattern**: All database operations non-blocking
- **Connection Pooling**: Dynamic pool sizing with health monitoring
- **Transaction Management**: ACID compliance with async transactions
- **Retry Logic**: Automatic retry with exponential backoff
- **Performance Monitoring**: Query performance metrics and optimization

### 2. Intelligent Chunking System

#### Proposed v.2 Chunking
```python
# Adaptive Chunker (v.2)
class AdaptiveChunker:
    async def __init__(self):
        # Semantic boundary detection
        # Content-type aware sizing
        # Dynamic overlap adjustment
        
    async def chunk_document(self, document, content_type):
        # Research papers: Chunk by sections (Abstract, Methods, Results)
        # Legal documents: Chunk by clauses and paragraphs
        # Technical docs: Chunk by code blocks and explanations
        
    async def adaptive_sizing(self, text, complexity_score):
        # Larger chunks for simple content
        # Smaller chunks for complex/dense content
        # Context-aware overlap adjustment
```

**Enhancements:**
- **Semantic Boundaries**: Respect sentence, paragraph, and section boundaries
- **Content-Type Awareness**: Different strategies for different document types
- **Dynamic Sizing**: Adaptive chunk sizes based on content complexity
- **Metadata Preservation**: Maintain section headers and formatting context

### 3. Advanced Status Management

#### Proposed v.2 Status System
```python
# Status Manager (v.2)
class StatusManager:
    async def __init__(self):
        # Atomic status updates with Redis locks
        # Progress tracking with sub-states
        # Automatic retry with exponential backoff
        
    async def update_status_atomic(self, entity_id, new_status, metadata=None):
        # Distributed locking for consistency
        # Status transition validation
        # Event emission for status changes
        
    async def get_progress_detailed(self, project_id):
        # Real-time progress tracking
        # Per-stage progress (chunking, extraction, validation)
        # Error rate and performance metrics
```

**New Features:**
- **Atomic Updates**: Distributed locking prevents race conditions
- **Sub-States**: Granular progress tracking (e.g., processing:tokenizing)
- **Retry Management**: Intelligent retry with failure pattern analysis
- **Progress Analytics**: Detailed progress metrics and performance insights

### 4. Enhanced File Processing

#### Proposed v.2 File Handler
```python
# Universal Document Processor (v.2)
class UniversalDocumentProcessor:
    async def __init__(self):
        # Multi-format support (PDF, DOCX, HTML, Images)
        # OCR integration for scanned documents
        # Format validation and security scanning
        
    async def process_document(self, file_path, file_type):
        # Automatic format detection
        # OCR for image-based PDFs
        # Structure preservation (headings, tables, figures)
        
    async def extract_metadata(self, document):
        # Document metadata extraction
        # Language detection
        # Quality assessment
```

**Improvements:**
- **Multi-Format Support**: PDF, DOCX, HTML, Markdown, Images (with OCR)
- **OCR Integration**: Tesseract integration for scanned documents
- **Security Scanning**: Malware detection and content validation
- **Structure Preservation**: Maintain document hierarchy and formatting

## Migration Strategy v.1 → v.2

### Phase 1: Database Layer Migration
1. Implement async database manager alongside existing sync version
2. Create migration scripts for existing data
3. Gradual migration of endpoints to async patterns
4. Performance testing and optimization

### Phase 2: Chunking System Upgrade
1. Deploy adaptive chunker as optional feature
2. A/B testing with existing fixed-size chunker
3. Migration of existing chunks to new system
4. Performance comparison and optimization

### Phase 3: Status Management Overhaul
1. Implement Redis for distributed locking
2. Add atomic status update endpoints
3. Migrate existing status data
4. Monitor and optimize performance

### Phase 4: File Processing Enhancement
1. Integrate OCR and multi-format support
2. Implement security scanning
3. Migrate existing file processing pipeline
4. Add quality assessment metrics

## Performance Targets v.2

| Metric | v.1 Current | v.2 Target | Improvement |
|--------|-------------|------------|-------------|
| Concurrent Processing | 1 document | 10+ documents | 10x |
| Chunk Processing Speed | 2 chunks/sec | 20 chunks/sec | 10x |
| Error Recovery Time | Manual | < 30 sec auto | 100% |
| Memory Usage | High | Optimized | 50% reduction |
| Database Connections | 1 | 50+ pooled | 50x |

## Conclusion

The v.2 infrastructure will provide:
- **Scalability**: Support for concurrent document processing
- **Reliability**: Automatic error recovery and retry mechanisms
- **Flexibility**: Plugin-ready architecture for multi-agent systems
- **Performance**: Significant improvements in processing speed and efficiency
- **Maintainability**: Clean separation of concerns and modular design

This infrastructure forms the foundation for the multi-agent debate system and multi-plugin architecture planned for v.2.
