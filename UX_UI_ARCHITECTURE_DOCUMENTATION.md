# SRO App V2 - UX/UI Architecture Documentation

## 1. State-Event Matrix

### 1.1 Document Processing States

**ProcessingStatus Enum** (`backend/app/models/document.py`)
- `UPLOADED` - Initial state after file upload
- `PROCESSING` - Document is being processed
- `COMPLETED` - Processing completed successfully
- `FAILED` - Processing failed with error
- `PENDING` - Queued for processing

**State Transitions:**
```
UPLOADED → PROCESSING → COMPLETED
         ↓
       FAILED
```

### 1.2 Extraction Run States

**ExtractionStatus Enum** (`backend/app/models/extraction_run.py`)
- `PENDING` - Extraction run queued
- `RUNNING` - Extraction in progress
- `COMPLETED` - Extraction completed successfully
- `FAILED` - Extraction failed
- `CANCELLED` - Extraction cancelled by user

**State Transitions:**
```
PENDING → RUNNING → COMPLETED
        ↓
      FAILED
        ↓
    CANCELLED
```

### 1.3 Text Chunk Processing States

**ProcessingStatus Enum** (`backend/app/models/text_chunk.py`)
- `CREATED` - Chunk created from document
- `PROCESSING` - Chunk being processed
- `COMPLETED` - Chunk processing complete
- `FAILED` - Chunk processing failed
- `PENDING` - Chunk queued for processing

### 1.4 Pipeline Processing Stages

**PipelineStatus Enum** (`backend/core_system/sro_core/pipeline.py`)
- `PENDING` - Pipeline initialized, waiting to start
- `RUNNING` - Pipeline actively processing
- `COMPLETED` - All stages completed
- `FAILED` - Pipeline failed
- `CANCELLED` - Pipeline cancelled
- `PAUSED` - Pipeline paused by user

**ProcessingStage Enum** (Sequential stages)
1. `INITIALIZATION` - Setup and validation
2. `CHUNKING` - Document segmentation
3. `ENTITY_EXTRACTION` - Extract entities from chunks
4. `SRO_EXTRACTION` - Extract SRO relationships
5. `QUALITY_CONTROL` - Validate and filter results
6. `GRAPH_BUILDING` - Build knowledge graph
7. `FINALIZATION` - Cleanup and finalization

### 1.5 Project Status States

**ProjectStatus Enum** (`backend/app/models/project.py`)
- `ACTIVE` - Project is active and accepting documents
- `COMPLETED` - Project marked as complete
- `ARCHIVED` - Project archived (read-only)
- `FAILED` - Project failed
- `PENDING` - Project initialization in progress

### 1.6 KRU Plugin Processing Status

**Lesson Plan Processing** (`backend/plugins/kru/models.py`)
- `pending` - Lesson plan uploaded, awaiting extraction
- `processing` - SRO extraction in progress
- `completed` - SRO extraction completed
- `failed` - Extraction failed

### 1.7 Asynchronous Loading States for UI

**Recommended UI State Flow:**
```
File Upload → Document.UPLOADED → ExtractionRun.PENDING
                                        ↓
                                   ExtractionRun.RUNNING
                                        ↓
                              [Progress Updates via WebSocket/Polling]
                                        ↓
                                   ExtractionRun.COMPLETED
                                        ↓
                                   Document.COMPLETED
```

**UI Loading States:**
- **Upload Phase**: File validation → Upload progress → Server confirmation
- **Queue Phase**: Position in queue → Estimated wait time
- **Processing Phase**: Current stage → Progress percentage → Time remaining
- **Completion Phase**: Success confirmation → SRO count → Navigation to analysis
- **Error Phase**: Error message → Retry option → Support contact

---

## 2. Schema & Field Mapping

### 2.1 User Schema

**Table: `users`** (`backend/app/models/user.py`)

| Field | Type | Description | Indexed |
|-------|------|-------------|---------|
| `id` | UUID (PK) | Unique identifier | ✓ |
| `email` | String(255) | User email (unique) | ✓ |
| `username` | String(50) | Username (unique) | ✓ |
| `password_hash` | String(255) | Bcrypt hashed password | - |
| `full_name` | String(100) | User's full name | - |
| `onboarding_completed` | Boolean | Onboarding status | ✓ |
| `persona` | String(50) | User persona (teacher, researcher, both) | - |
| `is_active` | Boolean | Account active status | - |
| `is_superuser` | Boolean | Superuser privileges | - |
| `last_login` | DateTime | Last login timestamp | - |
| `created_at` | DateTime | Creation timestamp | ✓ |
| `updated_at` | DateTime | Last update timestamp | - |

**Relationships:**
- `projects` → One-to-Many with `projects` (via `owner_id`)
- `plugin_settings` → One-to-Many with `user_plugin_settings`

### 2.2 Project Schema

**Table: `projects`** (`backend/app/models/project.py`)

| Field | Type | Description | Indexed |
|-------|------|-------------|---------|
| `id` | UUID (PK) | Unique identifier | ✓ |
| `name` | String(255) | Project name | ✓ |
| `description` | Text | Project description | - |
| `owner_id` | UUID (FK) | User who owns project | ✓ |
| `plugin_type` | Enum | KRU, PAPER, RESEARCH, CUSTOM | ✓ |
| `status` | Enum | ACTIVE, COMPLETED, ARCHIVED, FAILED, PENDING | ✓ |
| `settings` | JSON | Project-specific settings | - |
| `created_at` | DateTime | Creation timestamp | ✓ |
| `updated_at` | DateTime | Last update timestamp | - |

**Relationships:**
- `owner` → Many-to-One with `users`
- `documents` → One-to-Many with `documents` (cascade delete)

### 2.3 Document Schema

**Table: `documents`** (`backend/app/models/document.py`)

| Field | Type | Description | Indexed |
|-------|------|-------------|---------|
| `id` | UUID (PK) | Unique identifier | ✓ |
| `project_id` | UUID (FK) | Parent project | ✓ |
| `filename` | String(255) | Original filename | ✓ |
| `file_path` | String(500) | Storage path | - |
| `file_hash` | String(64) | SHA-256 hash | ✓ |
| `file_size` | BigInteger | Size in bytes | - |
| `mime_type` | String(100) | MIME type | - |
| `processing_status` | Enum | UPLOADED, PROCESSING, COMPLETED, FAILED, PENDING | ✓ |
| `error_message` | Text | Error details if failed | - |
| `doc_metadata` | JSON | Document metadata | - |
| `content_preview` | Text | Content preview | - |
| `total_pages` | BigInteger | Page count (PDFs) | - |
| `total_words` | BigInteger | Word count | - |
| `created_at` | DateTime | Creation timestamp | ✓ |
| `updated_at` | DateTime | Last update timestamp | - |

**Relationships:**
- `project` → Many-to-One with `projects`
- `text_chunks` → One-to-Many with `text_chunks` (cascade delete)
- `sros` → One-to-Many with `sros` (cascade delete)
- `extraction_runs` → One-to-Many with `extraction_runs` (cascade delete)

**Indexes:**
- `idx_document_project_status`: (project_id, processing_status)
- `idx_document_project_upload`: (project_id, created_at)
- `idx_document_file_hash`: (file_hash)
- `idx_document_filename`: (filename)

### 2.4 Extraction Run Schema

**Table: `extraction_runs`** (`backend/app/models/extraction_run.py`)

| Field | Type | Description | Indexed |
|-------|------|-------------|---------|
| `id` | UUID (PK) | Unique identifier | ✓ |
| `document_id` | UUID (FK) | Source document | ✓ |
| `plugin_type` | Enum | KRU, PAPER, RESEARCH, CUSTOM | ✓ |
| `provider` | Enum | OPENAI, OLLAMA, CUSTOM | ✓ |
| `model` | String(100) | Model name (e.g., llama3.2:3b) | - |
| `status` | Enum | PENDING, RUNNING, COMPLETED, FAILED, CANCELLED | ✓ |
| `settings` | JSON | Extraction settings | - |
| `error_message` | Text | Error details | - |
| `started_at` | DateTime | Start timestamp | ✓ |
| `completed_at` | DateTime | Completion timestamp | ✓ |
| `run_metadata` | JSON | Additional metadata | - |
| `created_at` | DateTime | Creation timestamp | ✓ |
| `updated_at` | DateTime | Last update timestamp | - |

**Relationships:**
- `document` → Many-to-One with `documents`
- `sros` → One-to-Many with `sros` (cascade delete)
- `text_chunks` → One-to-Many with `text_chunks` (cascade delete)

**Indexes:**
- `idx_extraction_run_document_status`: (document_id, status)
- `idx_extraction_run_plugin_status`: (plugin_type, status)
- `idx_extraction_run_provider_status`: (provider, status)
- `idx_extraction_run_started_at`: (started_at)
- `idx_extraction_run_completed_at`: (completed_at)

### 2.5 Text Chunk Schema

**Table: `text_chunks`** (`backend/app/models/text_chunk.py`)

| Field | Type | Description | Indexed |
|-------|------|-------------|---------|
| `id` | UUID (PK) | Unique identifier | ✓ |
| `document_id` | UUID (FK) | Source document | ✓ |
| `extraction_run_id` | UUID (FK) | Extraction run | ✓ |
| `chunk_index` | BigInteger | Sequential index | - |
| `content` | Text | Text content | - |
| `word_count` | BigInteger | Word count | - |
| `character_count` | BigInteger | Character count | - |
| `section` | String(100) | Document section | ✓ |
| `chunk_type` | Enum | ABSTRACT, INTRODUCTION, METHODS, RESULTS, etc. | ✓ |
| `processing_status` | Enum | CREATED, PROCESSING, COMPLETED, FAILED, PENDING | ✓ |
| `error_message` | Text | Error details | - |
| `chunk_metadata` | JSON | Chunk metadata | - |
| `start_page` | BigInteger | Starting page | - |
| `end_page` | BigInteger | Ending page | - |
| `start_char` | BigInteger | Starting character position | - |
| `end_char` | BigInteger | Ending character position | - |
| `created_at` | DateTime | Creation timestamp | ✓ |
| `updated_at` | DateTime | Last update timestamp | - |

**Relationships:**
- `document` → Many-to-One with `documents`
- `extraction_run` → Many-to-One with `extraction_runs`
- `sros` → One-to-Many with `sros` (cascade delete)

**Indexes:**
- `idx_chunk_document_status`: (document_id, processing_status)
- `idx_chunk_document_type`: (document_id, chunk_type)
- `idx_chunk_document_section`: (document_id, section)

### 2.6 SRO Schema

**Table: `sros`** (`backend/app/models/sro.py`)

| Field | Type | Description | Indexed |
|-------|------|-------------|---------|
| `id` | UUID (PK) | Unique identifier | ✓ |
| `subject` | String(500) | Subject entity | ✓ |
| `relationship_type` | Enum | CAUSES, INHIBITS, ACTIVATES, etc. | ✓ |
| `object` | String(500) | Object entity | ✓ |
| `context` | Text | Supporting evidence | - |
| `confidence` | Float | Confidence score (0.0-1.0) | ✓ |
| `subject_type` | Enum | GENE, PROTEIN, DISEASE, etc. | ✓ |
| `object_type` | Enum | GENE, PROTEIN, DISEASE, etc. | ✓ |
| `statistical_significance` | JSON | P-value, confidence intervals | - |
| `effect_size` | JSON | Cohen's d, odds ratio | - |
| `subject_entity_id` | UUID | Subject entity reference | ✓ |
| `object_entity_id` | UUID | Object entity reference | ✓ |
| `document_id` | UUID (FK) | Source document | ✓ |
| `extraction_run_id` | UUID (FK) | Extraction run | ✓ |
| `plugin_type` | Enum | Plugin that extracted this SRO | ✓ |
| `text_chunk_id` | UUID (FK) | Source text chunk | ✓ |
| `section` | String(100) | Document section | ✓ |
| `is_validated` | Boolean | Validation status | ✓ |
| `validation_score` | Float | Validation score | - |
| `created_at` | DateTime | Creation timestamp | ✓ |
| `updated_at` | DateTime | Last update timestamp | - |

**Relationships:**
- `document` → Many-to-One with `documents`
- `extraction_run` → Many-to-One with `extraction_runs`
- `text_chunk` → Many-to-One with `text_chunks`
- `subject_entity` → Many-to-One with `entities` (disabled)
- `object_entity` → Many-to-One with `entities` (disabled)

**Indexes:**
- `idx_sro_subject_object`: (subject, object)
- `idx_sro_relationship_type`: (relationship_type, subject_type, object_type)
- `idx_sro_confidence`: (confidence)
- `idx_sro_document_section`: (document_id, section)
- `idx_sro_chunk_confidence`: (text_chunk_id, confidence)

### 2.7 KRU Plugin - School ID Mapping

**Tables with `school_id` field:**

1. **schools** (`backend/plugins/kru/models.py`)
   - `id` - UUID (PK)
   - `school_id` - Not a field, this is the primary table
   - `name`, `code`, `address`, `district`, `province`, `country`
   - `school_type` - public, private, charter
   - `academic_levels` - JSON array
   - `contact_email`, `contact_phone`, `website`

2. **teachers** - References schools
   - `school_id` - UUID (FK to schools.id) - **Required**
   - `first_name`, `last_name`, `email`, `employee_id`
   - `department`, `subjects`, `academic_levels`
   - `years_of_experience`, `qualifications`, `specialization`

3. **academic_contexts** - References schools
   - `school_id` - UUID (FK to schools.id) - **Required**
   - `name`, `academic_level`, `subject_area`
   - `grade_level`, `semester`, `academic_year`
   - `curriculum_standards`, `learning_hours`, `class_size`

4. **lesson_plans** - References schools
   - `school_id` - UUID (FK to schools.id) - **Required**
   - `teacher_id` - UUID (FK to teachers.id)
   - `academic_context_id` - UUID (FK to academic_contexts.id)
   - `title`, `description`, `subject_area`, `academic_level`
   - `duration_minutes`, `lesson_date`, `unit_number`
   - `processing_status` - pending, processing, completed, failed
   - `extraction_confidence`, `sro_extracted_at`

5. **students** - References schools (optional)
   - `school_id` - UUID (FK to schools.id) - **Optional**
   - `student_id`, `first_name`, `last_name`, `date_of_birth`
   - `grade_level`, `classroom`, `academic_level`
   - `special_needs`, `language_background`, `learning_preferences`

**Canvas Visualization Data Flow:**
```
schools.id → teachers.school_id → lesson_plans.school_id
schools.id → academic_contexts.school_id → lesson_plans.academic_context_id
schools.id → students.school_id → student_performances.student_id
```

### 2.8 Entity Schema (Knowledge Graph)

**Table: `entities`** (`backend/app/models/entity.py`)

| Field | Type | Description | Indexed |
|-------|------|-------------|---------|
| `id` | UUID (PK) | Unique identifier | ✓ |
| `entity_name` | String(500) | Original name | ✓ |
| `canonical_name` | String(500) | Standardized name | ✓ |
| `entity_type` | Enum | GENE, PROTEIN, DISEASE, etc. | ✓ |
| `confidence` | Float | Identification confidence | ✓ |
| `is_standardized` | Boolean | Standardization status | ✓ |
| `aliases` | JSON | Alternative names | - |
| `synonyms` | JSON | Synonyms | - |
| `entity_metadata` | JSON | Entity metadata | - |
| `description` | Text | Entity description | - |
| `external_ids` | JSON | External database IDs | - |
| `source_documents` | JSON | Source document IDs | - |
| `first_seen` | String(100) | First seen section | - |
| `is_curated` | Boolean | Manual curation status | ✓ |
| `curator_notes` | Text | Curation notes | - |
| `created_at` | DateTime | Creation timestamp | ✓ |
| `updated_at` | DateTime | Last update timestamp | - |

**Indexes:**
- `idx_entity_canonical_type`: (canonical_name, entity_type)
- `idx_entity_name_type`: (entity_name, entity_type)
- `idx_entity_confidence`: (confidence)
- `idx_entity_standardized`: (is_standardized)
- `idx_entity_curated`: (is_curated)

### 2.9 Knowledge Graph Schema

**Table: `knowledge_graph`** (`backend/app/models/knowledge_graph.py`)

| Field | Type | Description | Indexed |
|-------|------|-------------|---------|
| `id` | UUID (PK) | Unique identifier | ✓ |
| `sro_id` | UUID (FK) | Source SRO | ✓ |
| `subject_entity_id` | UUID (FK) | Subject entity | ✓ |
| `object_entity_id` | UUID (FK) | Object entity | ✓ |
| `weight` | Float | Edge weight (strength) | ✓ |
| `direction` | Enum | DIRECTED, UNDIRECTED, BIDIRECTIONAL | ✓ |
| `graph_type` | Enum | CAUSAL, INTERACTION, REGULATORY, etc. | ✓ |
| `confidence` | Float | Edge confidence | ✓ |
| `is_validated` | Boolean | Validation status | ✓ |
| `context` | JSON | Additional context | - |
| `edge_metadata` | JSON | Edge metadata | - |
| `temporal_context` | JSON | Time-based relationships | - |
| `spatial_context` | JSON | Location-based relationships | - |
| `evidence_count` | Float | Evidence sources count | - |
| `source_documents` | JSON | Source document info | - |
| `created_at` | DateTime | Creation timestamp | ✓ |
| `updated_at` | DateTime | Last update timestamp | - |

**Indexes:**
- `uq_knowledge_graph_edge`: (subject_entity_id, object_entity_id, sro_id) - UNIQUE
- `idx_kg_subject_object`: (subject_entity_id, object_entity_id)
- `idx_kg_weight_confidence`: (weight, confidence)
- `idx_kg_graph_type`: (graph_type, direction)
- `idx_kg_validated`: (is_validated, confidence)
- `idx_kg_evidence`: (evidence_count)

---

## 3. Routing & Navigation Analysis

### 3.1 Frontend Route Structure

**Next.js App Router Structure** (`frontend/app/`)

```
/ (root)
├── page.tsx                          # Landing page
├── layout.tsx                        # Root layout
├── login/page.tsx                    # Authentication
├── register/page.tsx                 # Registration
├── onboarding/page.tsx              # User onboarding
│
├── dashboard/                        # Dashboard module
│   ├── layout.tsx                    # Dashboard layout wrapper
│   ├── page.tsx                      # Dashboard home
│   ├── projects/
│   │   ├── page.tsx                  # Projects list
│   │   └── [id]/page.tsx             # Project detail
│   └── analytics/page.tsx            # Dashboard analytics
│
├── upload/                           # Document upload
│   ├── page.tsx                      # Upload interface
│   └── status/page.tsx               # Processing status monitoring
│
├── documents/                        # Document management
│   ├── page.tsx                      # Documents list
│   └── [id]/page.tsx                 # Document detail
│
├── analysis/                         # Analysis module
│   ├── page.tsx                      # Analysis home
│   ├── sro/page.tsx                  # SRO analysis
│   ├── knowledge-graph/page.tsx      # Knowledge graph visualization
│   └── tools/page.tsx                # Analysis tools
│
├── agents/                           # AI Agents module
│   ├── page.tsx                      # Agents home
│   ├── analytics/page.tsx            # Agent analytics
│   ├── debate/page.tsx              # AI Debate system
│   └── management/page.tsx           # Agent management
│
└── settings/page.tsx                # User settings
```

### 3.2 Sidebar Navigation Structure

**Current Sidebar Items** (`frontend/components/layout/sidebar.tsx`)

```typescript
const navItems = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/upload", label: "Upload", icon: Upload },
  { href: "/documents", label: "Documents", icon: FolderOpen },
  { href: "/analysis", label: "Analysis", icon: FileText },
  { href: "/agents", label: "Agents", icon: Users },
  { href: "/settings", label: "Settings", icon: Settings },
];
```

**Sidebar Features:**
- Collapsible (collapsed: w-16, expanded: w-64)
- Active state highlighting
- Tooltip on collapsed state
- Responsive design

### 3.3 Backend API Routes

**API Router Structure** (`backend/app/api/router.py`)

```
/api/v1/
├── auth/                            # Authentication
│   ├── POST /register               # User registration
│   ├── POST /login                  # User login
│   ├── POST /logout                 # User logout
│   └── GET  /me                     # Current user info
│
├── users/                           # User management
│   ├── GET  /                       # List users
│   ├── GET  /{id}                   # Get user
│   ├── PUT  /{id}                   # Update user
│   └── DELETE /{id}                 # Delete user
│
├── projects/                        # Project management
│   ├── GET  /                       # List projects
│   ├── POST /                       # Create project
│   ├── GET  /{id}                   # Get project
│   ├── PUT  /{id}                   # Update project
│   └── DELETE /{id}                 # Delete project
│
├── documents/                        # Document management
│   ├── GET  /                       # List documents
│   ├── POST /upload                 # Upload document
│   ├── GET  /{id}                   # Get document
│   ├── PUT  /{id}                   # Update document
│   ├── DELETE /{id}                 # Delete document
│   ├── GET  /{id}/chunks            # Get document chunks
│   └── GET  /statistics/overview     # Document statistics
│
├── documents/{id}/runs/             # Extraction runs
│   ├── POST /                       # Create extraction runs
│   └── GET  /                       # List extraction runs
│
├── runs/{run_id}/                   # Extraction run details
│   ├── GET  /                       # Get extraction run
│   ├── POST /retry                  # Retry extraction
│   └── GET  /sros                   # Get SROs from run
│
├── user-plugins/                    # User plugin settings
│   ├── GET  /                       # List user plugins
│   ├── POST /                       # Add user plugin
│   ├── PUT  /{id}                   # Update plugin setting
│   └── DELETE /{id}                 # Remove plugin
│
└── monitoring/                      # System monitoring
    ├── GET  /health                 # Health check
    └── GET  /metrics                # System metrics
```

### 3.4 Modular App Design for Plugin Architecture

**Recommended Modular Structure:**

```
Sidebar (Plugin-Aware)
├── Core Modules (Always Visible)
│   ├── Dashboard
│   ├── Upload
│   └── Settings
│
├── Plugin Modules (Dynamic based on user plugins)
│   ├── KRU Plugin
│   │   ├── Lesson Plans
│   │   ├── Assessments
│   │   └── Analytics
│   │
│   ├── PAPER Plugin
│   │   ├── Papers
│   │   ├── Citations
│   │   └── Analytics
│   │
│   └── [Future Plugins]
│       ├── SMS Module
│       ├── Notification System
│       └── Custom Features
│
└── Analysis Modules (Shared)
    ├── Knowledge Graph
    ├── SRO Explorer
    └── AI Debate
```

**Plugin Registration Pattern:**

Based on `UserPluginSetting` model, each plugin can:
- Be enabled/disabled per user
- Set as default for new projects
- Have custom settings
- Register sidebar navigation items
- Register API endpoints

**Future SMS Integration Points:**

1. **Notification Routes**
   - `/api/v1/notifications/` - SMS notifications
   - `/api/v1/sms/` - SMS sending/receiving
   - `/api/v1/alerts/` - Alert management

2. **Sidebar Integration**
   - Add "Notifications" nav item
   - Add badge for unread messages
   - Settings for SMS preferences

3. **Dashboard Widgets**
   - SMS notification center
   - Alert history
   - Communication logs

### 3.5 Navigation Flow for User Journey

**New User Flow:**
```
Landing Page → Login/Register → Onboarding → Dashboard
                                                    ↓
                                            Create First Project
                                                    ↓
                                                Upload
                                                    ↓
                                            Processing Status
                                                    ↓
                                            Documents List
                                                    ↓
                                            Analysis/Results
```

**Returning User Flow:**
```
Dashboard → Select Project → Upload/View Documents → Analysis
```

**Plugin-Specific Flow (KRU Example):**
```
Dashboard → KRU Plugin → Lesson Plans → Upload → SRO Extraction → Analytics
```

### 3.6 Asynchronous State Management

**Real-time Updates:**

1. **WebSocket Endpoints** (Recommended implementation)
   - `/ws/documents/{id}/status` - Document processing updates
   - `/ws/extraction/{run_id}/progress` - Extraction run progress
   - `/ws/queue/status` - Queue position updates

2. **Polling Fallback** (Current implementation in `upload/status/page.tsx`)
   - Poll every 2 seconds for processing status
   - Auto-refresh toggle
   - Last updated timestamp display

3. **Progress Stages** (from `upload/status/page.tsx`)
   - Document Upload
   - Text Extraction
   - SRO Extraction
   - Debate Initiation
   - Debate Consensus
   - JSON Validation
   - Final Output

---

## 4. Recommendations for UX/UI Design

### 4.1 Loading State Design

**Progressive Disclosure Pattern:**
1. **Initial State**: Show file uploaded confirmation
2. **Queue State**: Show position in queue with estimated time
3. **Processing State**: Show current stage with progress bar
4. **Completion State**: Show success with SRO count and action buttons

**Stage-Specific UI:**
- **Chunking**: "Breaking document into sections..."
- **Entity Extraction**: "Identifying key entities..."
- **SRO Extraction**: "Extracting relationships..."
- **Quality Control**: "Validating results..."
- **Graph Building**: "Building knowledge graph..."

### 4.2 Canvas Visualization Data

**For Knowledge Graph Canvas:**
- Use `knowledge_graph` table for edges
- Use `entities` table for nodes
- Filter by `school_id` for KRU plugin context
- Weight edges by `weight` field
- Color code by `graph_type`
- Size nodes by `confidence`

**For Project Analytics:**
- Aggregate SROs by `document_id` → `project_id`
- Count by `relationship_type`
- Average confidence per project
- Timeline of extractions (`created_at`)

### 4.3 Modular Sidebar Design

**Dynamic Plugin Loading:**
```typescript
// Pseudocode for plugin-aware sidebar
const navItems = [
  // Core modules
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard, core: true },
  { href: "/upload", label: "Upload", icon: Upload, core: true },
  { href: "/settings", label: "Settings", icon: Settings, core: true },
  
  // Plugin modules (loaded from user plugins)
  ...userPlugins.map(plugin => ({
    href: `/plugins/${plugin.type}`,
    label: plugin.displayName,
    icon: plugin.icon,
    plugin: true
  })),
  
  // Analysis modules
  { href: "/analysis", label: "Analysis", icon: FileText, analysis: true },
  { href: "/agents", label: "AI Agents", icon: Users, analysis: true },
];
```

**Future SMS Integration:**
- Add "Communications" section to sidebar
- Integrate with `User` model for notification preferences
- Add `phone_number` field to user profile
- Create `notifications` table linked to `user_id`

---

## 5. Summary

This documentation provides a comprehensive overview of the SRO App V2 system architecture from a UX/UI perspective, including:

1. **State-Event Matrix**: Complete processing state transitions for documents, extraction runs, and pipelines
2. **Schema & Field Mapping**: Detailed database schema with relationships and indexes for all core tables
3. **Routing & Navigation Analysis**: Complete frontend and backend route structure with modular plugin architecture
4. **Design Recommendations**: Specific guidance for loading states, canvas visualization, and modular sidebar design

This documentation serves as the foundation for designing and implementing the user interface, ensuring alignment with the underlying system architecture and supporting future extensibility for plugins and SMS integration.
