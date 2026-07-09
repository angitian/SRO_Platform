# SRO App v.2 Step-by-Step Implementation Plan

## Overview
This document provides a comprehensive implementation plan for building the SRO data analysis application with multi-agent architecture, supporting KRU and Paper plugins, scalable core infrastructure, and web-based UI for 1000+ users.

## Architecture Requirements
- **Core Systems**: SRO Core + Multi-Agent Core
- **Plugins**: KRU Plugin (lesson plans) + Paper Plugin (research papers)
- **Database**: SQLite (development) → Cloud SQL (production)
- **Architecture**: Pipeline-based connection with central controller
- **UI**: Web application supporting 1000 concurrent users
- **AI**: Multiple AI models with task-specific allocation

---

## Phase 1: Backend Skeleton & Database Schema

### Duration: 2-3 weeks
### Priority: HIGH (Start with KRU Plugin foundation)

#### 1.1 Project Structure Setup
```
sro_app_v2/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                     # FastAPI application entry point
│   │   ├── config/
│   │   │   ├── __init__.py
│   │   │   ├── settings.py             # Environment configuration
│   │   │   └── database.py             # Database connection management
│   │   ├── core/
│   │   │   ├── __init__.py
│   │   │   ├── base.py                 # Base models and utilities
│   │   │   ├── security.py             # Authentication & authorization
│   │   │   └── exceptions.py           # Custom exceptions
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── base.py                 # SQLAlchemy base model
│   │   │   ├── user.py                 # User management
│   │   │   ├── project.py              # Project management
│   │   │   ├── document.py             # Document metadata
│   │   │   ├── sro.py                  # SRO data models
│   │   │   └── plugin.py               # Plugin system models
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   ├── user.py                 # Pydantic user schemas
│   │   │   ├── project.py              # Pydantic project schemas
│   │   │   ├── document.py             # Pydantic document schemas
│   │   │   └── sro.py                  # Pydantic SRO schemas
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── deps.py                 # Dependencies
│   │   │   ├── v1/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── auth.py             # Authentication endpoints
│   │   │   │   ├── users.py            # User management
│   │   │   │   ├── projects.py         # Project management
│   │   │   │   └── documents.py        # Document upload/management
│   │   │   └── router.py               # API router aggregation
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── auth_service.py         # Authentication logic
│   │   │   ├── user_service.py         # User management logic
│   │   │   ├── project_service.py      # Project management logic
│   │   │   └── document_service.py     # Document processing logic
│   │   └── utils/
│   │       ├── __init__.py
│   │       ├── logging.py              # Logging configuration
│   │       ├── validators.py           # Validation utilities
│   │       └── helpers.py              # Helper functions
│   ├── plugins/
│   │   ├── __init__.py
│   │   ├── base/
│   │   │   ├── __init__.py
│   │   │   ├── plugin_interface.py     # Base plugin interface
│   │   │   └── plugin_manager.py       # Plugin management system
│   │   ├── kru/
│   │   │   ├── __init__.py
│   │   │   ├── kru_plugin.py           # KRU plugin implementation
│   │   │   ├── models.py               # KRU-specific models
│   │   │   └── services.py             # KRU-specific services
│   │   └── paper/
│   │       ├── __init__.py
│   │       ├── paper_plugin.py         # Paper plugin implementation
│   │       ├── models.py               # Paper-specific models
│   │       └── services.py             # Paper-specific services
│   ├── core_system/
│   │   ├── __init__.py
│   │   ├── sro_core/
│   │   │   ├── __init__.py
│   │   │   ├── extractor.py            # SRO extraction engine
│   │   │   ├── validator.py            # SRO validation logic
│   │   │   └── graph_builder.py        # Knowledge graph construction
│   │   ├── agent_core/
│   │   │   ├── __init__.py
│   │   │   ├── base_agent.py           # Base agent class
│   │   │   ├── orchestrator.py         # Multi-agent orchestrator
│   │   │   └── debate_manager.py       # Debate system
│   │   └── pipeline/
│   │       ├── __init__.py
│   │       ├── controller.py           # Central pipeline controller
│   │       ├── task_queue.py           # Task queue management
│   │       └── message_bus.py          # Inter-component messaging
│   ├── tests/
│   │   ├── __init__.py
│   │   ├── conftest.py                 # Test configuration
│   │   ├── test_api/
│   │   ├── test_services/
│   │   └── test_plugins/
│   ├── alembic/                        # Database migrations
│   │   ├── versions/
│   │   ├── env.py
│   │   └── alembic.ini
│   ├── requirements.txt                # Python dependencies
│   ├── requirements-dev.txt            # Development dependencies
│   └── Dockerfile                      # Docker configuration
├── frontend/
│   ├── package.json
│   ├── next.config.js
│   ├── tailwind.config.js
│   ├── tsconfig.json
│   └── src/
│       ├── app/
│       │   ├── layout.tsx
│       │   ├── page.tsx
│       │   ├── dashboard/
│       │   ├── upload/
│       │   ├── analysis/
│       │   └── settings/
│       ├── components/
│       │   ├── ui/
│       │   ├── forms/
│       │   └── charts/
│       ├── lib/
│       │   ├── api.ts
│       │   ├── auth.ts
│       │   └── utils.ts
│       └── types/
│           ├── api.ts
│           └── models.ts
├── docs/
│   ├── api/
│   ├── architecture/
│   └── deployment/
├── scripts/
│   ├── setup.sh
│   ├── migrate.sh
│   └── deploy.sh
├── .env.example                       # Environment variables template
├── .gitignore
├── docker-compose.yml
└── README.md
```

#### 1.2 Database Schema Implementation

**Files to Create:**
- `backend/app/config/database.py` - Database connection setup
- `backend/app/models/base.py` - SQLAlchemy base configuration
- `backend/app/models/user.py` - User management models
- `backend/app/models/project.py` - Project management models
- `backend/app/models/document.py` - Document processing models
- `backend/app/models/sro.py` - SRO data models
- `backend/app/models/plugin.py` - Plugin system models
- `alembic/versions/001_initial_schema.py` - Initial migration

**Database Schema (PostgreSQL Async):**
```sql
-- Core Users and Authentication
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    username VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(255),
    is_active BOOLEAN DEFAULT TRUE,
    is_superuser BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Project Management
CREATE TABLE projects (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    owner_id INTEGER NOT NULL REFERENCES users(id),
    plugin_type VARCHAR(50) NOT NULL, -- 'kru' or 'paper'
    status VARCHAR(50) DEFAULT 'active',
    settings JSONB DEFAULT '{}',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Document Management
CREATE TABLE documents (
    id SERIAL PRIMARY KEY,
    project_id INTEGER NOT NULL REFERENCES projects(id),
    filename VARCHAR(255) NOT NULL,
    file_path TEXT NOT NULL,
    file_hash VARCHAR(255) UNIQUE,
    file_size INTEGER,
    mime_type VARCHAR(100),
    metadata JSONB DEFAULT '{}',
    processing_status VARCHAR(50) DEFAULT 'pending',
    error_message TEXT,
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    processed_at TIMESTAMP
);

-- Text Chunks for Processing
CREATE TABLE text_chunks (
    id SERIAL PRIMARY KEY,
    document_id INTEGER NOT NULL REFERENCES documents(id),
    chunk_index INTEGER NOT NULL,
    content TEXT NOT NULL,
    word_count INTEGER DEFAULT 0,
    section VARCHAR(100),
    chunk_type VARCHAR(50) DEFAULT 'text',
    processing_status VARCHAR(50) DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(document_id, chunk_index)
);

-- SRO Data (Master Schema)
CREATE TABLE sros (
    id SERIAL PRIMARY KEY,
    uuid UUID DEFAULT gen_random_uuid() UNIQUE,
    document_id INTEGER NOT NULL REFERENCES documents(id),
    chunk_id INTEGER NOT NULL REFERENCES text_chunks(id),
    project_id INTEGER NOT NULL REFERENCES projects(id),
    
    -- Core SRO components
    subject TEXT NOT NULL,
    relationship VARCHAR(100) NOT NULL,
    object TEXT NOT NULL,
    context TEXT,
    
    -- Classification
    subject_type VARCHAR(50) DEFAULT 'unknown',
    object_type VARCHAR(50) DEFAULT 'unknown',
    
    -- Quality metrics
    confidence DECIMAL(3,2) DEFAULT 0.70,
    quality_score DECIMAL(3,2) DEFAULT 0.70,
    
    -- Context information
    section VARCHAR(100),
    temporal_context TEXT,
    spatial_context TEXT,
    
    -- Statistical information
    statistical_significance JSONB,
    effect_size JSONB,
    
    -- Metadata
    extraction_method VARCHAR(100) DEFAULT 'ai_extraction',
    extracted_by VARCHAR(100) DEFAULT 'sro_system',
    extraction_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    validated BOOLEAN DEFAULT FALSE,
    validation_timestamp TIMESTAMP,
    
    -- Plugin extensions
    domain_specific JSONB,
    
    -- Indexes
    INDEX idx_sros_subject (subject),
    INDEX idx_sros_object (object),
    INDEX idx_sros_relationship (relationship),
    INDEX idx_sros_project (project_id),
    INDEX idx_sros_confidence (confidence)
);

-- Entity Standardization
CREATE TABLE entities (
    id SERIAL PRIMARY KEY,
    entity_name VARCHAR(500) NOT NULL UNIQUE,
    entity_type VARCHAR(50) NOT NULL,
    canonical_name VARCHAR(500) NOT NULL,
    aliases JSONB DEFAULT '[]',
    domain VARCHAR(100) DEFAULT 'general',
    confidence DECIMAL(3,2) DEFAULT 0.80,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Knowledge Graph
CREATE TABLE knowledge_graph (
    id SERIAL PRIMARY KEY,
    sro_id INTEGER NOT NULL REFERENCES sros(id),
    subject_entity_id INTEGER REFERENCES entities(id),
    object_entity_id INTEGER REFERENCES entities(id),
    relationship_type VARCHAR(100) NOT NULL,
    weight DECIMAL(5,3) DEFAULT 1.000,
    direction VARCHAR(20) DEFAULT 'directed',
    graph_type VARCHAR(50) DEFAULT 'causal',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Plugin Registry
CREATE TABLE plugins (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) UNIQUE NOT NULL,
    version VARCHAR(20) NOT NULL,
    description TEXT,
    plugin_type VARCHAR(50) NOT NULL, -- 'core' or 'domain'
    status VARCHAR(50) DEFAULT 'active',
    config_schema JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Task Queue for Async Processing
CREATE TABLE task_queue (
    id SERIAL PRIMARY KEY,
    task_type VARCHAR(100) NOT NULL,
    task_data JSONB NOT NULL,
    status VARCHAR(50) DEFAULT 'pending',
    priority INTEGER DEFAULT 0,
    assigned_agent VARCHAR(100),
    result JSONB,
    error_message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    started_at TIMESTAMP,
    completed_at TIMESTAMP
);
```

#### 1.3 Configuration Management

**Files to Create:**
- `backend/app/config/settings.py` - Environment configuration
- `.env.example` - Environment variables template

**Environment Configuration:**
```python
# backend/app/config/settings.py
from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "sqlite:///./sro_app.db"
    DATABASE_POOL_SIZE: int = 10
    DATABASE_MAX_OVERFLOW: int = 20
    
    # Redis (for task queue and caching)
    REDIS_URL: str = "redis://localhost:6379"
    
    # AI Models
    OPENAI_API_KEY: str
    ANTHROPIC_API_KEY: Optional[str] = None
    
    # Model Configuration
    SRO_EXTRACTION_MODEL: str = "gpt-4"
    DEBATE_MODEL: str = "gpt-4"
    VALIDATION_MODEL: str = "gpt-3.5-turbo"
    SYNTHESIS_MODEL: str = "gpt-4"
    
    # Plugin Configuration
    KRU_PLUGIN_ENABLED: bool = True
    PAPER_PLUGIN_ENABLED: bool = True
    
    # Security
    SECRET_KEY: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # File Storage
    UPLOAD_DIR: str = "./uploads"
    MAX_FILE_SIZE: int = 100 * 1024 * 1024  # 100MB
    
    # Performance
    MAX_CONCURRENT_TASKS: int = 50
    AGENT_TIMEOUT_SECONDS: int = 300
    
    # Monitoring
    LOG_LEVEL: str = "INFO"
    ENABLE_METRICS: bool = True
    
    class Config:
        env_file = ".env"

settings = Settings()
```

#### 1.4 Basic API Endpoints

**Files to Create:**
- `backend/app/api/v1/auth.py` - Authentication endpoints
- `backend/app/api/v1/users.py` - User management
- `backend/app/api/v1/projects.py` - Project management
- `backend/app/api/v1/documents.py` - Document upload/management

---

## Phase 2: Core SRO Engine & Plugin Architecture

### Duration: 3-4 weeks
### Priority: HIGH (KRU Plugin focus)

#### 2.1 SRO Core Implementation

**Files to Create:**
- `backend/core_system/sro_core/extractor.py` - SRO extraction engine
- `backend/core_system/sro_core/validator.py` - SRO validation logic
- `backend/core_system/sro_core/graph_builder.py` - Knowledge graph construction
- `backend/core_system/sro_core/dna/` - SRO extraction DNA from v.1

**SRO Extractor Implementation:**
```python
# backend/core_system/sro_core/extractor.py
from typing import List, Dict, Any, Optional
import asyncio
from app.models.sro import SRODomain
from app.config.settings import settings

class SROExtractor:
    def __init__(self):
        self.extraction_model = settings.SRO_EXTRACTION_MODEL
        self.dna_templates = self._load_dna_templates()
    
    async def extract_sros(self, text: str, context: Dict[str, Any]) -> List[SRODomain]:
        """Extract SROs from text using AI models"""
        # Implementation using DNA templates from v.1
        pass
    
    async def batch_extract(self, chunks: List[str]) -> List[List[SRODomain]]:
        """Extract SROs from multiple chunks in parallel"""
        pass
```

#### 2.2 Plugin Architecture

**Files to Create:**
- `backend/plugins/base/plugin_interface.py` - Base plugin interface
- `backend/plugins/base/plugin_manager.py` - Plugin management system
- `backend/plugins/kru/kru_plugin.py` - KRU plugin implementation
- `backend/plugins/kru/models.py` - KRU-specific models
- `backend/plugins/kru/services.py` - KRU-specific services

**Plugin Interface:**
```python
# backend/plugins/base/plugin_interface.py
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from app.models.sro import SRODomain
from app.models.document import Document

class BasePlugin(ABC):
    """Base interface for all plugins"""
    
    @abstractmethod
    def get_plugin_info(self) -> Dict[str, Any]:
        """Return plugin metadata"""
        pass
    
    @abstractmethod
    async def process_document(self, document: Document) -> List[SRODomain]:
        """Process document and extract SROs"""
        pass
    
    @abstractmethod
    async def validate_sros(self, sros: List[SRODomain]) -> List[SRODomain]:
        """Validate SROs according to plugin rules"""
        pass
    
    @abstractmethod
    def get_domain_schema(self) -> Dict[str, Any]:
        """Return domain-specific schema extensions"""
        pass
```

#### 2.3 KRU Plugin Implementation

**Files to Create:**
- `backend/plugins/kru/kru_plugin.py` - Main KRU plugin
- `backend/plugins/kru/models.py` - KRU data models
- `backend/plugins/kru/services.py` - KRU business logic
- `backend/plugins/kru/prompts.py` - KRU-specific prompts

**KRU Plugin Features:**
- Lesson plan PDF processing
- Learning objective extraction
- Assessment item analysis
- Student performance tracking
- Learning analytics generation

#### 2.4 Pipeline Controller

**Files to Create:**
- `backend/core_system/pipeline/controller.py` - Central pipeline controller
- `backend/core_system/pipeline/task_queue.py` - Task queue management
- `backend/core_system/pipeline/message_bus.py` - Inter-component messaging

**Pipeline Controller:**
```python
# backend/core_system/pipeline/controller.py
from typing import Dict, Any, List
import asyncio
from plugins.base.plugin_manager import PluginManager

class PipelineController:
    """Central controller for all system operations"""
    
    def __init__(self):
        self.plugin_manager = PluginManager()
        self.task_queue = TaskQueue()
        self.message_bus = MessageBus()
    
    async def process_document(self, document_id: int, plugin_type: str):
        """Process document through appropriate plugin"""
        pass
    
    async def run_sro_extraction(self, document_id: int):
        """Run SRO extraction pipeline"""
        pass
    
    async def coordinate_agents(self, task_data: Dict[str, Any]):
        """Coordinate multi-agent processing"""
        pass
```

---

## Phase 3: Multi-Agent Orchestrator (Advanced AI Debate System)

### Duration: 4-5 weeks
### Priority: HIGH (Enhanced with AI Debate V3.0 Architecture)

#### 3.1 Intelligent Request Queue System

**Files to Create:**
- `backend/core_system/agent_core/utils/request_queue.py` - Global singleton queue manager
- `backend/core_system/agent_core/utils/tpm_tracker.py` - TPM monitoring with sliding window
- `backend/core_system/agent_core/utils/circuit_breaker.py` - 429 error prevention
- `backend/core_system/agent_core/utils/priority_scheduler.py` - Priority-based request scheduling

**Key Features:**
- **Global Singleton Pattern** - Centralized API call management
- **Sliding Window TPM Tracking** - Real-time token usage monitoring (60-second windows)
- **Priority-Based Scheduling**:
  - HIGH: Debate Generation (การสร้างตอบโต้)
  - MEDIUM: SRO Extraction (การสกัดตรรกะ)
  - LOW: Background Tasks (งานพื้นหลัง)
- **Circuit Breaker Pattern** - Automatic 429 error prevention
- **Thread-Safe Processing** - Support for concurrent operations

**TPM Management:**
- Target: 80% of 4M TPM (3.2M tokens/minute)
- Real-time monitoring with automatic throttling
- Queue overflow protection (max 100 requests)

#### 3.2 Advanced Agent System Implementation

**Files to Create:**
- `backend/core_system/agent_core/base_agent.py` - Enhanced base agent with TPM awareness
- `backend/core_system/agent_core/orchestrator.py` - Multi-agent orchestrator with queue integration
- `backend/core_system/agent_core/agents/debate_agents/` - Specialized debate agents
- `backend/core_system/agent_core/agents/processing_agents/` - Processing agents
- `backend/core_system/agent_core/agents/management_agents/` - Management agents

**Agent Types & Roles:**

**Debate Agents:**
- **User Representatives** - แสดงมุมมองผู้ใช้
- **UX Designers** - มุมมองด้านประสบการณ์ผู้ใช้
- **System Architects** - มุมมองด้านสถาปัตยกรรมระบบ
- **Business Analysts** - มุมมองด้านธุรกิจ
- **Quality Assurance** - มุมมองด้านคุณภาพ
- **DevOps Engineers** - มุมมองด้าน deployment

**Processing Agents:**
- **SRO Extractors** - สกัดตรรกะและความสัมพันธ์
- **Logic Processors** - ประมวลผลตรรกะและแก้ไขความขัดแย้ง
- **Probabilistic Filters** - กรองข้อมูลด้วยความน่าจะเป็น
- **Scoring Engines** - ให้คะแนนคุณภาพและความเกี่ยวข้อง

**Management Agents:**
- **Session Managers** - จัดการ session และ state
- **Queue Managers** - จัดการคิวและ priority
- **Performance Monitors** - ติดตามประสิทธิภาพ
- **Circuit Breakers** - ควบคุมการไหลของ requests

#### 3.3 Enhanced Debate Engine

**Files to Create:**
- `backend/core_system/agent_core/debate_engine.py` - Recursive debate engine
- `backend/core_system/agent_core/debate_manager.py` - Debate orchestration with queue
- `backend/core_system/agent_core/consensus.py` - Advanced consensus mechanisms
- `backend/core_system/agent_core/context_buffer.py` - Intelligent context management
- `backend/core_system/agent_core/role_switcher.py` - Dynamic role switching

**Key Features:**
- **Recursive Session Management** - Automatic analysis loop
- **Multi-Agent Coordination** - Agent communication protocols
- **Context Buffer Management** - Efficient context handling
- **Token Optimization** - Reduce token usage without quality loss
- **Error Recovery** - Automatic API failure handling

**Integration with Request Queue:**
- All API calls through intelligent queue
- HIGH priority for debate generation
- Automatic fallback when queue is disabled

#### 3.4 Advanced SRO Extractor

**Files to Create:**
- `backend/core_system/agent_core/sro_extractor.py` - Enhanced SRO extraction
- `backend/core_system/agent_core/json_repair.py` - JSON parsing repair system
- `backend/core_system/agent_core/confidence_scorer.py` - Advanced confidence scoring
- `backend/core_system/agent_core/batch_processor.py` - Batch processing capabilities

**Key Features:**
- **Subject-Relation-Object Extraction** - Logic extraction from text
- **JSON Repair System** - Fix JSON parsing errors automatically
- **Confidence Scoring** - Reliability scoring for extracted data
- **Batch Processing** - Process multiple chunks simultaneously
- **Error Resilience** - Handle server overload gracefully

**Integration with Request Queue:**
- MEDIUM priority for extraction requests
- Intelligent retry with exponential backoff

#### 3.5 Performance Monitor & Risk Analysis

**Files to Create:**
- `backend/core_system/agent_core/performance_monitor.py` - Comprehensive monitoring
- `backend/core_system/agent_core/risk_analyzer.py` - 429 risk prediction
- `backend/core_system/agent_core/metrics_collector.py` - Real-time metrics
- `backend/core_system/agent_core/alert_system.py` - Alert management

**Key Features:**
- **429 Risk Analysis** - Predict rate limiting risks
- **API Usage Tracking** - Monitor token usage and request patterns
- **Multi-Factor Risk Assessment** - Risk evaluation from multiple factors
- **Trend Analysis** - Usage pattern analysis
- **Actionable Recommendations** - Automated improvement suggestions

**Risk Factors:**
- Current token usage vs target (40% weight)
- Peak usage patterns (30% weight)
- Error rate analysis (20% weight)
- Usage trends (10% weight)

#### 3.6 Configuration Management System

**Files to Create:**
- `backend/config/system.yaml` - Centralized configuration
- `backend/core_system/agent_core/config/dynamic_config.py` - Dynamic configuration management
- `backend/core_system/agent_core/config/parameter_optimizer.py` - Parameter optimization

**Configuration Structure:**
```yaml
# API Management
api:
  request_queue:
    enabled: true
    tpm_target_percentage: 0.8
    sliding_window_seconds: 60
    max_queue_size: 100
    circuit_breaker:
      failure_threshold: 3
      recovery_timeout: 300
  
  priorities:
    debate_generation: 1
    sro_extraction: 2
    background_tasks: 3

# Retry Mechanisms
  retries:
    max_attempts: 5
    backoff_multiplier: 2
    min_wait: 10
    max_wait: 120
    base_delay: 5

# Performance Thresholds
thresholds:
  confidence:
    filter_threshold: 0.65
    default: 0.5
  performance:
    token_limit_per_session: 100000
```

#### 3.7 Task Queue System (Enhanced)

**Files to Create:**
- `backend/core_system/pipeline/task_queue.py` - Enhanced async task queue
- `backend/core_system/pipeline/scheduler.py` - Intelligent task scheduling
- `backend/core_system/pipeline/worker.py` - Multi-model task workers
- `backend/core_system/pipeline/load_balancer.py` - Load balancing

**Enhanced Features:**
- **Multi-Model Support** - Support for 5+ AI models
- **Intelligent Routing** - Route tasks to optimal models
- **Cost Optimization** - Minimize API costs
- **Quality-Based Selection** - Choose models based on task requirements

#### 3.8 Workflow Architecture

**Implementation Phases:**

**Phase 1: Initialization**
```python
1. Load Configuration (system.yaml)
2. Initialize Request Queue (Singleton)
3. Setup Performance Monitor
4. Create Agent Pool
5. Load Framework Materials
```

**Phase 2: Framework Analysis**
```python
1. Extract SRO from framework documents
2. Build knowledge graph
3. Establish baseline context
4. Set session parameters
```

**Phase 3: Debate Loop**
```python
for round in max_rounds:
    for agent in agents:
        # Priority scheduling via Request Queue
        response = queue.submit_request(
            callback=agent.generate_response,
            priority=HIGH,
            estimated_tokens=calculate_tokens()
        )
        
        # SRO extraction with MEDIUM priority
        logic = queue.submit_request(
            callback=extractor.extract_logic,
            priority=MEDIUM
        )
        
        # Update context buffer
        context_buffer.add_turn(agent, response, logic)
    
    # Goal evaluation
    if goal_check_complete():
        break
```

**Phase 4: Synthesis & Reporting**
```python
1. Generate Master Blueprint
2. Create Technical Specifications
3. Export Reports (.md, .json)
4. Performance Analysis
5. Risk Assessment Report
```

#### 3.9 Error 429 Prevention & Management

**Multi-Layer Protection:**

**Layer 1: Request Queue Level**
- **Sliding Window Algorithm** - Real-time TPM tracking
- **Priority Throttling** - Limit requests by priority
- **Circuit Breaker** - Temporarily stop requests on 429
- **Queue Size Limits** - Prevent overflow

**Layer 2: Application Level**
- **Exponential Backoff** - Double delay on retry
- **Jitter Addition** - Random delay to distribute requests
- **Retry Limits** - Limit retry attempts
- **Graceful Degradation** - Reduce quality when near limits

**Layer 3: Configuration Level**
- Dynamic parameter adjustment
- Real-time threshold tuning
- Emergency mode activation

#### 3.10 Token Management Strategy

**Optimization Techniques:**

**Context Management:**
- **Sliding Window Context** - Use only last 5 messages
- **Content Truncation** - Limit text length (1,500 characters)
- **Summarization** - Summarize old data to save tokens
- **Priority-based Content** - Prioritize recent information

**Request Optimization:**
- **Batch Processing** - Combine multiple requests
- **Caching** - Store reusable results
- **Compression** - Compress data before sending
- **Selective Processing** - Process only necessary data

**Monitoring & Control:**
- Real-time TPM tracking
- Emergency throttling activation
- Usage pattern analysis

#### 3.11 Performance Metrics & Monitoring

**Key Performance Indicators (KPIs):**

**API Performance:**
- **TPM Utilization**: % of 4M TPM used
- **Request Success Rate**: % of successful requests
- **Average Response Time**: Average time per request
- **Queue Processing Time**: Time in queue

**Quality Metrics:**
- **SRO Extraction Accuracy**: Accuracy of logic extraction
- **Debate Coherence**: Coherence of discussions
- **Blueprint Completeness**: Completeness of blueprints
- **Goal Achievement Rate**: % of goals achieved

**System Health:**
- **Circuit Breaker Trips**: Number of circuit breaker activations
- **Error Rate**: % of total errors
- **Memory Usage**: Memory consumption
- **CPU Utilization**: CPU usage

**Success Targets:**
- System Uptime: ≥ 99.5%
- Response Time: ≤ 10 seconds (95th percentile)
- Success Rate: ≥ 95%
- Error Rate: ≤ 0.5%

---

## Phase 4: Frontend Integration & Dashboard UI

### Duration: 2-3 weeks
### Priority: MEDIUM

#### 4.1 Frontend Architecture

**Files to Create:**
- `frontend/src/app/layout.tsx` - Root layout
- `frontend/src/app/page.tsx` - Dashboard home
- `frontend/src/app/dashboard/` - Dashboard pages
- `frontend/src/app/upload/` - File upload interface
- `frontend/src/app/analysis/` - Analysis results
- `frontend/src/components/` - Reusable components

#### 4.2 Key UI Components

**Components to Build:**
- Document upload interface
- SRO visualization dashboard
- Multi-agent debate viewer
- Knowledge graph explorer
- Plugin management interface
- User settings panel

#### 4.3 API Integration

**Files to Create:**
- `frontend/src/lib/api.ts` - API client
- `frontend/src/lib/auth.ts` - Authentication
- `frontend/src/types/api.ts` - TypeScript types

---

## Implementation Dependencies & Order

### Critical Path:
1. **Phase 1** → **Phase 2** (Database → Core Engine)
2. **Phase 2** → **Phase 3** (Core Engine → Agent System)
3. **Phase 1** → **Phase 4** (API → Frontend)

### Parallel Development:
- Frontend can start after Phase 1 API endpoints are ready
- Paper plugin can be developed in parallel with KRU plugin
- Agent system can be developed while plugin system is being built

---

## Technology Stack Summary

### Backend:
- **Framework**: FastAPI (Python 3.11+)
- **Database**: PostgreSQL (async) + SQLite (dev)
- **ORM**: SQLAlchemy 2.0 (async)
- **Task Queue**: Celery + Redis
- **AI Models**: OpenAI GPT-4, Anthropic Claude
- **Authentication**: JWT + OAuth2

### Frontend:
- **Framework**: Next.js 14 (App Router)
- **Language**: TypeScript
- **Styling**: TailwindCSS
- **State Management**: Zustand
- **Charts**: Recharts / D3.js
- **UI Components**: Shadcn/ui

### Infrastructure:
- **Containerization**: Docker + Docker Compose
- **Database Migrations**: Alembic
- **Testing**: Pytest + Jest
- **CI/CD**: GitHub Actions
- **Monitoring**: Prometheus + Grafana

---

## Success Metrics

### Phase 1 Success:
- Database schema implemented and tested
- Basic API endpoints functional
- User authentication working
- File upload system operational

### Phase 2 Success:
- KRU plugin successfully extracts SROs from lesson plans
- Plugin architecture supports dynamic loading
- SRO validation and quality scoring operational
- Knowledge graph construction working

### Phase 3 Success:
- Multi-agent debate system functional
- Task queue processing 50+ concurrent tasks
- Agent role switching operational
- Consensus mechanisms working

### Phase 4 Success:
- Web UI supports 1000+ concurrent users
- Real-time dashboard updates
- Interactive SRO visualization
- Mobile-responsive design

---

## Risk Mitigation

### Technical Risks:
1. **AI Model Costs**: Implement caching and optimization
2. **Database Performance**: Use connection pooling and indexing
3. **Scalability**: Design for horizontal scaling from start
4. **Plugin Compatibility**: Strict interface compliance

### Timeline Risks:
1. **Complex Dependencies**: Start with critical path first
2. **AI Integration**: Have fallback models ready
3. **Performance Issues**: Early performance testing
4. **User Adoption**: Early user feedback integration

---

## Next Steps

1. **Immediate**: Set up development environment and Phase 1 skeleton
2. **Week 1**: Implement database schema and basic models
3. **Week 2**: Build authentication and basic API endpoints
4. **Week 3**: Start KRU plugin development
5. **Week 4**: Implement SRO extraction engine
6. **Week 5-6**: Build plugin architecture and pipeline controller
7. **Week 7-8**: Develop multi-agent system
8. **Week 9-10**: Create frontend dashboard and UI
9. **Week 11-12**: Integration testing and deployment preparation

This implementation plan provides a structured approach to building your SRO data analysis application with the required multi-agent architecture, plugin system, and scalable infrastructure.
