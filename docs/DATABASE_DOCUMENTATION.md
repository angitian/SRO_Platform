# SRO App V2 - Database Documentation

## Overview

SRO App V2 uses PostgreSQL as the primary database with SQLAlchemy ORM for database operations. The database follows a relational model with proper indexing, constraints, and relationships.

## Database Schema

### Core Tables

#### Users Table
```sql
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(255),
    is_active BOOLEAN DEFAULT TRUE NOT NULL,
    is_superuser BOOLEAN DEFAULT FALSE NOT NULL,
    is_deleted BOOLEAN DEFAULT FALSE NOT NULL,
    last_login TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE,
    deleted_at TIMESTAMP WITH TIME ZONE
);

-- Indexes
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_users_is_active ON users(is_active);
CREATE INDEX idx_users_is_deleted ON users(is_deleted);
CREATE INDEX idx_users_created_at ON users(created_at);
```

#### Projects Table
```sql
CREATE TABLE projects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    description TEXT,
    plugin_type VARCHAR(50) NOT NULL,
    status VARCHAR(50) DEFAULT 'ACTIVE' NOT NULL,
    owner_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    settings JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE,
    deleted_at TIMESTAMP WITH TIME ZONE
);

-- Indexes
CREATE INDEX idx_projects_owner_id ON projects(owner_id);
CREATE INDEX idx_projects_status ON projects(status);
CREATE INDEX idx_projects_plugin_type ON projects(plugin_type);
CREATE INDEX idx_projects_created_at ON projects(created_at);
```

#### Documents Table
```sql
CREATE TABLE documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    filename VARCHAR(255) NOT NULL,
    original_filename VARCHAR(255) NOT NULL,
    file_size BIGINT NOT NULL,
    mime_type VARCHAR(100) NOT NULL,
    file_path VARCHAR(500) NOT NULL,
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    description TEXT,
    status VARCHAR(50) DEFAULT 'UPLOADED' NOT NULL,
    uploaded_by UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE,
    deleted_at TIMESTAMP WITH TIME ZONE
);

-- Indexes
CREATE INDEX idx_documents_project_id ON documents(project_id);
CREATE INDEX idx_documents_uploaded_by ON documents(uploaded_by);
CREATE INDEX idx_documents_status ON documents(status);
CREATE INDEX idx_documents_mime_type ON documents(mime_type);
CREATE INDEX idx_documents_created_at ON documents(created_at);
```

#### Text Chunks Table
```sql
CREATE TABLE text_chunks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,
    content TEXT NOT NULL,
    embedding VECTOR(1536), -- For vector search
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL
);

-- Indexes
CREATE INDEX idx_text_chunks_document_id ON text_chunks(document_id);
CREATE INDEX idx_text_chunks_chunk_index ON text_chunks(document_id, chunk_index);
CREATE INDEX idx_text_chunks_embedding ON text_chunks USING hnsw (embedding vector_cosine_ops);
```

#### SROs Table
```sql
CREATE TABLE sros (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    sro_type VARCHAR(50) NOT NULL,
    status VARCHAR(50) DEFAULT 'ACTIVE' NOT NULL,
    config JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE,
    deleted_at TIMESTAMP WITH TIME ZONE
);

-- Indexes
CREATE INDEX idx_sros_project_id ON sros(project_id);
CREATE INDEX idx_sros_type ON sros(sro_type);
CREATE INDEX idx_sros_status ON sros(status);
CREATE INDEX idx_sros_created_at ON sros(created_at);
```

#### Entities Table
```sql
CREATE TABLE entities (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    entity_type VARCHAR(100) NOT NULL,
    description TEXT,
    properties JSONB DEFAULT '{}',
    confidence_score DECIMAL(3,2),
    source_chunk_id UUID REFERENCES text_chunks(id) ON DELETE SET NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE,
    deleted_at TIMESTAMP WITH TIME ZONE
);

-- Indexes
CREATE INDEX idx_entities_project_id ON entities(project_id);
CREATE INDEX idx_entities_type ON entities(entity_type);
CREATE INDEX idx_entities_source_chunk_id ON entities(source_chunk_id);
CREATE INDEX idx_entities_confidence_score ON entities(confidence_score);
CREATE INDEX idx_entities_properties ON entities USING gin(properties);
```

#### Knowledge Graph Table
```sql
CREATE TABLE knowledge_graph (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    source_entity_id UUID NOT NULL REFERENCES entities(id) ON DELETE CASCADE,
    target_entity_id UUID NOT NULL REFERENCES entities(id) ON DELETE CASCADE,
    relationship_type VARCHAR(100) NOT NULL,
    properties JSONB DEFAULT '{}',
    confidence_score DECIMAL(3,2),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE,
    deleted_at TIMESTAMP WITH TIME ZONE
);

-- Indexes
CREATE INDEX idx_knowledge_graph_project_id ON knowledge_graph(project_id);
CREATE INDEX idx_knowledge_graph_source_entity ON knowledge_graph(source_entity_id);
CREATE INDEX idx_knowledge_graph_target_entity ON knowledge_graph(target_entity_id);
CREATE INDEX idx_knowledge_graph_relationship_type ON knowledge_graph(relationship_type);
CREATE INDEX idx_knowledge_graph_properties ON knowledge_graph USING gin(properties);
```

## Entity Relationship Diagram (ERD)

```
┌─────────────┐       ┌─────────────┐       ┌─────────────┐
│    users    │       │  projects   │       │  documents  │
├─────────────┤       ├─────────────┤       ├─────────────┤
│ id (PK)     │◄──────│ id (PK)     │◄──────│ id (PK)     │
│ email       │       │ name        │       │ filename    │
│ username    │       │ description │       │ project_id  │
│ password_   │       │ plugin_type │       │ file_size   │
│ hash        │       │ status      │       │ mime_type   │
│ full_name   │       │ owner_id    │       │ uploaded_by │
│ is_active   │       │ settings    │       │ status      │
│ is_superuser│       │ created_at  │       │ created_at  │
│ created_at  │       │ updated_at  │       │ updated_at  │
│ updated_at  │       │ deleted_at  │       │ deleted_at  │
│ deleted_at  │       └─────────────┘       └─────────────┘
└─────────────┘               │                      │
        │                    │                      │
        │                    │                      │
        │                    ▼                      ▼
        │            ┌─────────────┐       ┌─────────────┐
        │            │     sros    │       │ text_chunks │
        │            ├─────────────┤       ├─────────────┤
        │            │ id (PK)     │       │ id (PK)     │
        │            │ project_id  │       │ document_id │
        │            │ name        │       │ chunk_index │
        │            │ description │       │ content     │
        │            │ sro_type    │       │ embedding   │
        │            │ status      │       │ metadata    │
        │            │ config      │       │ created_at  │
        │            │ created_at  │       └─────────────┘
        │            │ updated_at  │              │
        │            │ deleted_at  │              │
        │            └─────────────┘              │
        │                    │                    │
        │                    │                    │
        ▼                    ▼                    ▼
┌─────────────┐       ┌─────────────┐       ┌─────────────┐
│   entities  │       │knowledge_   │       │ (vector     │
├─────────────┤       │ graph       │       │  search)    │
│ id (PK)     │       ├─────────────┤       └─────────────┘
│ project_id  │       │ id (PK)     │
│ name        │       │ project_id  │
│ entity_type │       │ source_entity│
│ description │       │ target_entity│
│ properties  │       │ relationship│
│ confidence  │       │ _type       │
│ _score      │       │ properties  │
│ source_chunk│       │ confidence  │
│ _id         │       │ _score      │
│ created_at  │       │ created_at  │
│ updated_at  │       │ updated_at  │
│ deleted_at  │       │ deleted_at  │
└─────────────┘       └─────────────┘
```

## Database Extensions

### Required Extensions

```sql
-- UUID generation
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Vector operations for embeddings
CREATE EXTENSION IF NOT EXISTS "vector";

-- JSONB operations
CREATE EXTENSION IF NOT EXISTS "btree_gin";

-- Full-text search
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Statistics monitoring
CREATE EXTENSION IF NOT EXISTS "pg_stat_statements";
```

## Indexing Strategy

### Primary Indexes
- All tables use UUID primary keys with B-tree indexes
- Foreign key constraints are automatically indexed

### Secondary Indexes
- **Query Performance**: Indexes on frequently queried columns
- **Search Optimization**: GIN indexes on JSONB columns
- **Vector Search**: HNSW indexes on embedding vectors
- **Time-based Queries**: Indexes on timestamp columns

### Composite Indexes
```sql
-- For document queries by project and status
CREATE INDEX idx_documents_project_status ON documents(project_id, status);

-- For text chunks by document and index
CREATE INDEX idx_text_chunks_document_index ON text_chunks(document_id, chunk_index);

-- For entities by project and type
CREATE INDEX idx_entities_project_type ON entities(project_id, entity_type);
```

## Data Types and Constraints

### UUID Primary Keys
- Uses `gen_random_uuid()` for secure random UUIDs
- Provides better distribution than sequential IDs
- Prevents ID enumeration attacks

### JSONB for Flexible Data
- `settings` in projects: Store plugin-specific configurations
- `properties` in entities: Store entity attributes
- `metadata` in text_chunks: Store chunk metadata

### Vector Type for Embeddings
- 1536-dimensional vectors for OpenAI embeddings
- HNSW indexes for efficient similarity search
- Cosine similarity for vector operations

### Timestamps with Timezone
- All timestamps use `TIMESTAMP WITH TIME ZONE`
- Consistent timezone handling across the application
- Proper audit trail with created_at/updated_at

### Soft Deletes
- `is_deleted` flag for logical deletion
- `deleted_at` timestamp for deletion tracking
- Preserves data integrity and audit history

## Query Patterns

### Common Queries

#### User Authentication
```sql
-- Fast user lookup by email or username
SELECT id, email, username, password_hash, is_active, is_deleted
FROM users 
WHERE (email = $1 OR username = $2) 
  AND is_active = TRUE 
  AND (is_deleted = FALSE OR is_deleted IS NULL);
```

#### Project Access
```sql
-- User's projects with pagination
SELECT p.*, u.username as owner_username
FROM projects p
JOIN users u ON p.owner_id = u.id
WHERE p.owner_id = $1 
  AND p.deleted_at IS NULL
ORDER BY p.created_at DESC
LIMIT $2 OFFSET $3;
```

#### Document Search
```sql
-- Full-text search in documents
SELECT d.*, p.name as project_name
FROM documents d
JOIN projects p ON d.project_id = p.id
WHERE d.project_id = $1
  AND d.deleted_at IS NULL
  AND (d.original_filename ILIKE '%' || $2 || '%'
       OR d.description ILIKE '%' || $2 || '%')
ORDER BY d.created_at DESC;
```

#### Vector Similarity Search
```sql
-- Find similar text chunks
SELECT tc.*, c.embedding <=> $1 as similarity
FROM text_chunks tc
JOIN documents d ON tc.document_id = d.id
WHERE d.project_id = $1
  AND tc.id != $2
ORDER BY c.embedding <=> $1
LIMIT 10;
```

### Performance Optimizations

#### Query Optimization
```sql
-- Use EXPLAIN ANALYZE for query planning
EXPLAIN ANALYZE SELECT * FROM users WHERE email = 'test@example.com';

-- Monitor slow queries
SELECT query, calls, total_time, mean_time
FROM pg_stat_statements
ORDER BY total_time DESC
LIMIT 10;
```

#### Connection Pooling
```python
# SQLAlchemy async connection pool
engine = create_async_engine(
    database_url,
    pool_size=20,
    max_overflow=30,
    pool_timeout=30,
    pool_recycle=3600,
    pool_pre_ping=True
)
```

## Migration Guidelines

### Migration Best Practices

1. **Always Review Auto-Generated Migrations**
   ```bash
   alembic revision --autogenerate -m "Add new feature"
   # Review the generated migration file
   ```

2. **Use Descriptive Migration Messages**
   ```bash
   alembic revision -m "Add user profile fields: bio, avatar_url"
   ```

3. **Test Migrations on Staging**
   ```bash
   # Backup production database
   pg_dump production_db > backup.sql
   
   # Test migration on staging
   alembic upgrade head
   ```

4. **Rollback Planning**
   ```bash
   # Always have rollback strategy
   alembic downgrade -1
   ```

### Migration Examples

#### Adding New Column
```python
"""Add user profile fields

Revision ID: 001_add_profile_fields
Revises: 000_initial_migration
Create Date: 2024-01-01 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = '001_add_profile_fields'
down_revision = '000_initial_migration'
branch_labels = None
depends_on = None

def upgrade():
    # Add new columns
    op.add_column('users', sa.Column('bio', sa.Text(), nullable=True))
    op.add_column('users', sa.Column('avatar_url', sa.String(500), nullable=True))
    
    # Add index for avatar_url
    op.create_index('idx_users_avatar_url', 'users', ['avatar_url'])

def downgrade():
    # Remove index
    op.drop_index('idx_users_avatar_url', table_name='users')
    
    # Remove columns
    op.drop_column('users', 'avatar_url')
    op.drop_column('users', 'bio')
```

#### Creating New Table
```python
"""Add audit log table

Revision ID: 002_add_audit_log
Revises: 001_add_profile_fields
Create Date: 2024-01-01 13:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = '002_add_audit_log'
down_revision = '001_add_profile_fields'
branch_labels = None
depends_on = None

def upgrade():
    # Create audit log table
    op.create_table('audit_logs',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('user_id', sa.UUID(), nullable=False),
        sa.Column('action', sa.String(100), nullable=False),
        sa.Column('resource_type', sa.String(100), nullable=False),
        sa.Column('resource_id', sa.UUID(), nullable=False),
        sa.Column('old_values', sa.JSON(), nullable=True),
        sa.Column('new_values', sa.JSON(), nullable=True),
        sa.Column('ip_address', sa.String(45), nullable=True),
        sa.Column('user_agent', sa.String(500), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Create indexes
    op.create_index('idx_audit_logs_user_id', 'audit_logs', ['user_id'])
    op.create_index('idx_audit_logs_action', 'audit_logs', ['action'])
    op.create_index('idx_audit_logs_resource', 'audit_logs', ['resource_type', 'resource_id'])
    op.create_index('idx_audit_logs_created_at', 'audit_logs', ['created_at'])

def downgrade():
    # Drop table
    op.drop_table('audit_logs')
```

## Backup and Recovery

### Backup Strategies

#### Full Database Backup
```bash
# Create compressed backup
pg_dump -h localhost -U sro_user -d sro_app_v2 | gzip > backup_$(date +%Y%m%d_%H%M%S).sql.gz

# Restore from backup
gunzip -c backup_20240101_120000.sql.gz | psql -h localhost -U sro_user -d sro_app_v2
```

#### Incremental Backup
```bash
# Use WAL archiving for point-in-time recovery
archive_command = 'cp %p /backup/wal_archive/%f'
```

### Recovery Procedures

#### Point-in-Time Recovery
```bash
# Restore to specific time
pg_ctl start -D /var/lib/postgresql/data
psql -c "SELECT pg_wal_replay_resume();"
```

#### Data Validation
```sql
-- Check data integrity after restore
SELECT COUNT(*) FROM users;
SELECT COUNT(*) FROM projects;
SELECT COUNT(*) FROM documents;

-- Verify constraints
SELECT conname, convalidated 
FROM pg_constraint 
WHERE convalidated = false;
```

## Performance Monitoring

### Key Metrics

#### Database Performance
```sql
-- Connection statistics
SELECT state, count(*) 
FROM pg_stat_activity 
GROUP BY state;

-- Table sizes
SELECT schemaname, tablename, 
       pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as size
FROM pg_tables 
WHERE schemaname = 'public'
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;

-- Index usage
SELECT schemaname, tablename, indexname, idx_scan, idx_tup_read, idx_tup_fetch
FROM pg_stat_user_indexes
ORDER BY idx_scan DESC;
```

#### Query Performance
```sql
-- Slow queries
SELECT query, calls, total_time, mean_time, rows
FROM pg_stat_statements
WHERE mean_time > 1000  -- queries taking more than 1 second
ORDER BY mean_time DESC;

-- Missing indexes
SELECT schemaname, tablename, attname, n_distinct, correlation
FROM pg_stats
WHERE schemaname = 'public'
ORDER BY n_distinct DESC;
```

### Optimization Recommendations

1. **Regular Vacuum and Analyze**
   ```bash
   # Schedule regular maintenance
   0 2 * * * /usr/bin/vacuumdb --analyze --all --quiet
   ```

2. **Monitor Index Usage**
   ```sql
   -- Find unused indexes
   SELECT schemaname, tablename, indexname, idx_scan
   FROM pg_stat_user_indexes
   WHERE idx_scan = 0;
   ```

3. **Optimize Configuration**
   ```ini
   # postgresql.conf
   shared_buffers = 256MB
   effective_cache_size = 1GB
   work_mem = 4MB
   maintenance_work_mem = 64MB
   checkpoint_completion_target = 0.9
   wal_buffers = 16MB
   default_statistics_target = 100
   ```

## Security Considerations

### Data Encryption

#### At Rest Encryption
```bash
# Use transparent data encryption (TDE)
# Or encrypt filesystem where database files are stored
```

#### In Transit Encryption
```bash
# Force SSL connections
ssl = on
ssl_cert_file = '/etc/ssl/certs/server.crt'
ssl_key_file = '/etc/ssl/private/server.key'
```

### Access Control

#### Row Level Security
```sql
-- Enable RLS on sensitive tables
ALTER TABLE projects ENABLE ROW LEVEL SECURITY;

-- Create policy for project access
CREATE POLICY project_access_policy ON projects
    FOR ALL TO authenticated_users
    USING (owner_id = current_user_id());
```

#### Audit Logging
```sql
-- Track data modifications
CREATE OR REPLACE FUNCTION audit_trigger()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO audit_logs (user_id, action, resource_type, resource_id, old_values, new_values)
    VALUES (current_user_id(), TG_OP, TG_TABLE_NAME, NEW.id, OLD, NEW);
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Apply to tables
CREATE TRIGGER users_audit_trigger
    AFTER INSERT OR UPDATE OR DELETE ON users
    FOR EACH ROW EXECUTE FUNCTION audit_trigger();
```

This database documentation provides comprehensive information about the SRO App V2 database structure, relationships, and best practices for maintenance and optimization.
