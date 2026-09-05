"""
Add PostgreSQL Indexes for Performance Optimization

This migration adds various index types for PostgreSQL performance:
- B-tree indexes for SRO queries
- GIN indexes for JSONB fields
- GiST indexes for full-text search
- BRIN indexes for large tables
- Partial indexes for filtered queries

Reference: KRU_Architecture_Summary.md - Database Schema
"""

from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = '20240422_add_postgresql_indexes'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add PostgreSQL indexes for performance optimization"""
    
    # B-tree indexes for SRO queries
    op.create_index(
        'idx_sros_project_id',
        'sros',
        ['project_id'],
        unique=False
    )
    
    op.create_index(
        'idx_sros_created_at',
        'sros',
        ['created_at'],
        unique=False
    )
    
    op.create_index(
        'idx_sros_confidence',
        'sros',
        ['confidence'],
        unique=False
    )
    
    op.create_index(
        'idx_sros_status',
        'sros',
        ['status'],
        unique=False
    )
    
    # Composite B-tree index for common query patterns
    op.create_index(
        'idx_sros_project_status',
        'sros',
        ['project_id', 'status'],
        unique=False
    )
    
    # GIN indexes for JSONB fields (metadata, attributes)
    try:
        op.create_index(
            'idx_sros_metadata_gin',
            'sros',
            ['metadata'],
            unique=False,
            postgresql_using='gin'
        )
    except Exception:
        # Skip if column doesn't exist
        pass
    
    try:
        op.create_index(
            'idx_documents_content_gin',
            'documents',
            ['content'],
            unique=False,
            postgresql_using='gin'
        )
    except Exception:
        pass
    
    # GiST indexes for full-text search
    # NOTE: raw op.execute DDL bypasses the idempotent guards in env.py, and a
    # failed statement inside `except: pass` POISONS the whole PostgreSQL
    # transaction (every later statement fails with InFailedSQLTransactionError).
    # Each raw statement therefore runs inside its own savepoint.
    _bind = op.get_bind()

    def _execute_savepointed(sql: str) -> None:
        try:
            with _bind.begin_nested():
                op.execute(sql)
        except Exception:
            pass

    _execute_savepointed(
        "CREATE INDEX idx_documents_content_gist ON documents USING gist(to_tsvector('english', content))"
    )

    _execute_savepointed(
        "CREATE INDEX idx_sros_subject_gist ON sros USING gist(to_tsvector('english', subject))"
    )
    
    # BRIN indexes for large tables (time-series data)
    try:
        op.create_index(
            'idx_sros_created_at_brin',
            'sros',
            ['created_at'],
            unique=False,
            postgresql_using='brin'
        )
    except Exception:
        pass
    
    try:
        op.create_index(
            'idx_documents_created_at_brin',
            'documents',
            ['created_at'],
            unique=False,
            postgresql_using='brin'
        )
    except Exception:
        pass
    
    # Partial indexes for filtered queries (active records only)
    op.create_index(
        'idx_sros_active',
        'sros',
        ['project_id'],
        unique=False,
        postgresql_where=sa.text("status = 'active'")
    )
    
    op.create_index(
        'idx_documents_active',
        'documents',
        ['project_id'],
        unique=False,
        postgresql_where=sa.text("is_deleted = false")
    )
    
    # User table indexes
    op.create_index(
        'idx_users_email',
        'users',
        ['email'],
        unique=False
    )
    
    op.create_index(
        'idx_users_active',
        'users',
        ['is_active'],
        unique=False,
        postgresql_where=sa.text("is_active = true")
    )
    
    # Plugin table indexes
    try:
        op.create_index(
            'idx_plugins_name',
            'plugins',
            ['name'],
            unique=False
        )
        
        op.create_index(
            'idx_plugins_status',
            'plugins',
            ['status'],
            unique=False
        )
        
        op.create_index(
            'idx_plugins_active',
            'plugins',
            ['name'],
            unique=False,
            postgresql_where=sa.text("is_active = true")
        )
    except Exception:
        pass
    
    # Execution log indexes (time-series)
    try:
        op.create_index(
            'idx_plugin_executions_created_at',
            'plugin_executions',
            ['created_at'],
            unique=False,
            postgresql_using='brin'
        )
        
        op.create_index(
            'idx_plugin_executions_plugin_status',
            'plugin_executions',
            ['plugin_id', 'status'],
            unique=False
        )
    except Exception:
        pass


def downgrade() -> None:
    """Remove PostgreSQL indexes"""
    
    # Drop indexes in reverse order
    
    # Execution log indexes
    try:
        op.drop_index('idx_plugin_executions_plugin_status', table_name='plugin_executions')
        op.drop_index('idx_plugin_executions_created_at', table_name='plugin_executions')
    except Exception:
        pass
    
    # Plugin table indexes
    try:
        op.drop_index('idx_plugins_active', table_name='plugins')
        op.drop_index('idx_plugins_status', table_name='plugins')
        op.drop_index('idx_plugins_name', table_name='plugins')
    except Exception:
        pass
    
    # User table indexes
    op.drop_index('idx_users_active', table_name='users')
    op.drop_index('idx_users_email', table_name='users')
    
    # Partial indexes
    op.drop_index('idx_documents_active', table_name='documents')
    op.drop_index('idx_sros_active', table_name='sros')
    
    # BRIN indexes
    try:
        op.drop_index('idx_documents_created_at_brin', table_name='documents')
    except Exception:
        pass
    
    try:
        op.drop_index('idx_sros_created_at_brin', table_name='sros')
    except Exception:
        pass
    
    # GiST indexes
    try:
        op.execute("DROP INDEX idx_sros_subject_gist")
    except Exception:
        pass
    
    try:
        op.execute("DROP INDEX idx_documents_content_gist")
    except Exception:
        pass
    
    # GIN indexes
    try:
        op.drop_index('idx_documents_content_gin', table_name='documents')
    except Exception:
        pass
    
    try:
        op.drop_index('idx_sros_metadata_gin', table_name='sros')
    except Exception:
        pass
    
    # Composite B-tree index
    op.drop_index('idx_sros_project_status', table_name='sros')
    
    # B-tree indexes
    op.drop_index('idx_sros_status', table_name='sros')
    op.drop_index('idx_sros_confidence', table_name='sros')
    op.drop_index('idx_sros_created_at', table_name='sros')
    op.drop_index('idx_sros_project_id', table_name='sros')
