"""Initial schema for SRO App V2 with PostgreSQL support

Revision ID: 001
Revises: 
Create Date: 2024-04-18 11:04:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create initial database schema with PostgreSQL-specific features"""

    # Enable PostgreSQL extensions (PostgreSQL only — SQLite dev DB must skip)
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"')
        op.execute('CREATE EXTENSION IF NOT EXISTS "pg_trgm"')
        # PRODUCTION FIX: Alembic 1.18 creates alembic_version.version_num as
        # VARCHAR(32), but several revision IDs in this chain are 33-35 chars
        # (e.g. enable_comprehensive_rls_policies) — a fresh volume would fail
        # with "value too long for type character varying(32)" when recording
        # them. Widen the column (the legacy volume uses VARCHAR(64) too).
        op.execute("ALTER TABLE alembic_version ALTER COLUMN version_num TYPE VARCHAR(64)")
    
    # Create users table
    op.create_table('users',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, default=sa.text('uuid_generate_v4()')),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, default=False),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('username', sa.String(length=50), nullable=False),
        sa.Column('password_hash', sa.String(length=255), nullable=False),
        sa.Column('full_name', sa.String(length=100), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, default=True),
        sa.Column('is_superuser', sa.Boolean(), nullable=False, default=False),
        sa.Column('last_login', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('email'),
        sa.UniqueConstraint('username')
    )
    
    # Create indexes for users table
    op.create_index('idx_user_email_active', 'users', ['email', 'is_deleted'])
    op.create_index('idx_user_username_active', 'users', ['username', 'is_deleted'])
    op.create_index('idx_user_created_at', 'users', ['created_at'])
    
    # Create projects table
    op.create_table('projects',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, default=sa.text('uuid_generate_v4()')),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, default=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('owner_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('plugin_type', sa.Enum('KRU', 'PAPER', 'RESEARCH', 'CUSTOM', name='plugintype'), nullable=False),
        sa.Column('status', sa.Enum('ACTIVE', 'COMPLETED', 'ARCHIVED', 'FAILED', 'PENDING', name='projectstatus'), nullable=False),
        sa.Column('settings', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.ForeignKeyConstraint(['owner_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Create indexes for projects table
    op.create_index('idx_project_owner_status', 'projects', ['owner_id', 'status'])
    op.create_index('idx_project_plugin_status', 'projects', ['plugin_type', 'status'])
    op.create_index('idx_project_created_at', 'projects', ['created_at'])
    op.create_index('idx_project_name_owner', 'projects', ['name', 'owner_id'])
    
    # Create documents table
    op.create_table('documents',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, default=sa.text('uuid_generate_v4()')),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, default=False),
        sa.Column('project_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('filename', sa.String(length=255), nullable=False),
        sa.Column('file_path', sa.String(length=500), nullable=False),
        sa.Column('file_hash', sa.String(length=64), nullable=False),
        sa.Column('file_size', sa.BigInteger(), nullable=False),
        sa.Column('mime_type', sa.String(length=100), nullable=True),
        sa.Column('processing_status', sa.Enum('UPLOADED', 'PROCESSING', 'COMPLETED', 'FAILED', 'PENDING', name='processingstatus'), nullable=False),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('metadata', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('content_preview', sa.Text(), nullable=True),
        sa.Column('total_pages', sa.BigInteger(), nullable=True),
        sa.Column('total_words', sa.BigInteger(), nullable=True),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.CheckConstraint('file_size > 0', name='check_file_size_positive'),
        sa.CheckConstraint('total_pages >= 0', name='check_total_pages_non_negative'),
        sa.CheckConstraint('total_words >= 0', name='check_total_words_non_negative')
    )
    
    # Create indexes for documents table
    op.create_index('idx_document_project_status', 'documents', ['project_id', 'processing_status'])
    op.create_index('idx_document_project_upload', 'documents', ['project_id', 'created_at'])
    op.create_index('idx_document_file_hash', 'documents', ['file_hash'])
    op.create_index('idx_document_filename', 'documents', ['filename'])
    
    # Create text_chunks table
    op.create_table('text_chunks',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, default=sa.text('uuid_generate_v4()')),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, default=False),
        sa.Column('document_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('chunk_index', sa.BigInteger(), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('word_count', sa.BigInteger(), nullable=False),
        sa.Column('character_count', sa.BigInteger(), nullable=False),
        sa.Column('section', sa.String(length=100), nullable=True),
        sa.Column('chunk_type', sa.Enum('ABSTRACT', 'INTRODUCTION', 'METHODS', 'RESULTS', 'DISCUSSION', 'CONCLUSION', 'REFERENCES', 'APPENDIX', 'GENERAL', name='chunktype'), nullable=False),
        sa.Column('processing_status', sa.Enum('CREATED', 'PROCESSING', 'COMPLETED', 'FAILED', 'PENDING', name='chunkprocessingstatus'), nullable=False),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('metadata', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('start_page', sa.BigInteger(), nullable=True),
        sa.Column('end_page', sa.BigInteger(), nullable=True),
        sa.Column('start_char', sa.BigInteger(), nullable=True),
        sa.Column('end_char', sa.BigInteger(), nullable=True),
        sa.ForeignKeyConstraint(['document_id'], ['documents.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('document_id', 'chunk_index', name='uq_document_chunk_index'),
        sa.CheckConstraint('chunk_index >= 0', name='check_chunk_index_non_negative'),
        sa.CheckConstraint('word_count >= 0', name='check_word_count_non_negative'),
        sa.CheckConstraint('character_count >= 0', name='check_character_count_non_negative'),
        sa.CheckConstraint('start_page >= 0', name='check_start_page_non_negative'),
        sa.CheckConstraint('end_page >= 0', name='check_end_page_non_negative'),
        sa.CheckConstraint('start_char >= 0', name='check_start_char_non_negative'),
        sa.CheckConstraint('end_char >= 0', name='check_end_char_non_negative')
    )
    
    # Create indexes for text_chunks table
    op.create_index('idx_chunk_document_status', 'text_chunks', ['document_id', 'processing_status'])
    op.create_index('idx_chunk_document_type', 'text_chunks', ['document_id', 'chunk_type'])
    op.create_index('idx_chunk_document_section', 'text_chunks', ['document_id', 'section'])
    op.create_index('idx_chunk_created_at', 'text_chunks', ['created_at'])
    
    # Create entities table
    op.create_table('entities',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, default=sa.text('uuid_generate_v4()')),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, default=False),
        sa.Column('entity_name', sa.String(length=500), nullable=False),
        sa.Column('canonical_name', sa.String(length=500), nullable=False),
        sa.Column('entity_type', sa.Enum('GENE', 'PROTEIN', 'DISEASE', 'CHEMICAL', 'TREATMENT', 'SPECIES', 'ECOSYSTEM', 'ENVIRONMENTAL_FACTOR', 'BEHAVIOR', 'CONCEPT', 'UNKNOWN', name='entitytype'), nullable=False),
        sa.Column('confidence', sa.Float(), nullable=False),
        sa.Column('is_standardized', sa.Boolean(), nullable=False, default=False),
        sa.Column('aliases', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('synonyms', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('metadata', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('external_ids', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('source_documents', postgresql.ARRAY(postgresql.UUID(as_uuid=True)), nullable=True),
        sa.Column('first_seen', sa.String(length=100), nullable=True),
        sa.Column('is_curated', sa.Boolean(), nullable=False, default=False),
        sa.Column('curator_notes', sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.CheckConstraint('confidence >= 0.0 AND confidence <= 1.0', name='check_entity_confidence_range')
    )
    
    # Create indexes for entities table
    op.create_index('idx_entity_canonical_type', 'entities', ['canonical_name', 'entity_type'])
    op.create_index('idx_entity_name_type', 'entities', ['entity_name', 'entity_type'])
    op.create_index('idx_entity_confidence', 'entities', ['confidence'])
    op.create_index('idx_entity_standardized', 'entities', ['is_standardized'])
    op.create_index('idx_entity_curated', 'entities', ['is_curated'])
    op.create_index('idx_entity_canonical_name', 'entities', ['canonical_name'])
    
    # Create SROs table
    op.create_table('sros',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, default=sa.text('uuid_generate_v4()')),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, default=False),
        sa.Column('subject', sa.String(length=500), nullable=False),
        sa.Column('relationship', sa.Enum('CAUSES', 'INHIBITS', 'ACTIVATES', 'REGULATES', 'INCREASES', 'DECREASES', 'CORRELATES_WITH', 'BINDS_TO', 'INTERACTS_WITH', 'AFFECTS', 'DEPENDS_ON', 'COMPETES_WITH', 'SYNERGIZES_WITH', 'ANTAGONIZES_WITH', name='relationshiptype'), nullable=False),
        sa.Column('object', sa.String(length=500), nullable=False),
        sa.Column('context', sa.Text(), nullable=True),
        sa.Column('confidence', sa.Float(), nullable=False),
        sa.Column('subject_type', sa.Enum('GENE', 'PROTEIN', 'DISEASE', 'CHEMICAL', 'TREATMENT', 'SPECIES', 'ECOSYSTEM', 'ENVIRONMENTAL_FACTOR', 'BEHAVIOR', 'CONCEPT', 'UNKNOWN', name='sroentitytype'), nullable=False),
        sa.Column('object_type', sa.Enum('GENE', 'PROTEIN', 'DISEASE', 'CHEMICAL', 'TREATMENT', 'SPECIES', 'ECOSYSTEM', 'ENVIRONMENTAL_FACTOR', 'BEHAVIOR', 'CONCEPT', 'UNKNOWN', name='sroentitytype2'), nullable=False),
        sa.Column('statistical_significance', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('effect_size', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('document_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('text_chunk_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('section', sa.String(length=100), nullable=True),
        sa.Column('is_validated', sa.Boolean(), nullable=False, default=False),
        sa.Column('validation_score', sa.Float(), nullable=True),
        sa.Column('subject_entity_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('object_entity_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.ForeignKeyConstraint(['document_id'], ['documents.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['text_chunk_id'], ['text_chunks.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['subject_entity_id'], ['entities.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['object_entity_id'], ['entities.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.CheckConstraint('confidence >= 0.0 AND confidence <= 1.0', name='check_confidence_range'),
        sa.CheckConstraint('validation_score >= 0.0 AND validation_score <= 1.0', name='check_validation_score_range')
    )
    
    # Create indexes for SROs table
    op.create_index('idx_sro_subject_object', 'sros', ['subject', 'object'])
    op.create_index('idx_sro_relationship_type', 'sros', ['relationship', 'subject_type', 'object_type'])
    op.create_index('idx_sro_confidence', 'sros', ['confidence'])
    op.create_index('idx_sro_document_section', 'sros', ['document_id', 'section'])
    op.create_index('idx_sro_chunk_confidence', 'sros', ['text_chunk_id', 'confidence'])
    op.create_index('idx_sro_subject_type', 'sros', ['subject_type'])
    op.create_index('idx_sro_object_type', 'sros', ['object_type'])
    
    # Create knowledge_graph table
    op.create_table('knowledge_graph',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, default=sa.text('uuid_generate_v4()')),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, default=False),
        sa.Column('sro_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('subject_entity_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('object_entity_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('weight', sa.Float(), nullable=False),
        sa.Column('direction', sa.Enum('DIRECTED', 'UNDIRECTED', 'BIDIRECTIONAL', name='direction'), nullable=False),
        sa.Column('graph_type', sa.Enum('CAUSAL', 'INTERACTION', 'REGULATORY', 'CORRELATION', 'HIERARCHICAL', 'TEMPORAL', 'SPATIAL', 'FUNCTIONAL', 'MIXED', name='graphtype'), nullable=False),
        sa.Column('confidence', sa.Float(), nullable=False),
        sa.Column('is_validated', sa.Boolean(), nullable=False, default=False),
        sa.Column('context', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('metadata', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('temporal_context', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('spatial_context', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('evidence_count', sa.Float(), nullable=False),
        sa.Column('source_documents', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.ForeignKeyConstraint(['sro_id'], ['sros.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['subject_entity_id'], ['entities.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['object_entity_id'], ['entities.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('subject_entity_id', 'object_entity_id', 'sro_id', name='uq_knowledge_graph_edge'),
        sa.CheckConstraint('weight >= 0.0', name='check_weight_non_negative'),
        sa.CheckConstraint('confidence >= 0.0 AND confidence <= 1.0', name='check_graph_confidence_range'),
        sa.CheckConstraint('evidence_count >= 0.0', name='check_evidence_count_non_negative')
    )
    
    # Create indexes for knowledge_graph table
    op.create_index('idx_kg_subject_object', 'knowledge_graph', ['subject_entity_id', 'object_entity_id'])
    op.create_index('idx_kg_weight_confidence', 'knowledge_graph', ['weight', 'confidence'])
    op.create_index('idx_kg_graph_type', 'knowledge_graph', ['graph_type', 'direction'])
    op.create_index('idx_kg_validated', 'knowledge_graph', ['is_validated', 'confidence'])
    op.create_index('idx_kg_evidence', 'knowledge_graph', ['evidence_count'])


def downgrade() -> None:
    """Drop all tables and extensions"""
    
    # Drop tables in reverse order
    op.drop_table('knowledge_graph')
    op.drop_table('sros')
    op.drop_table('entities')
    op.drop_table('text_chunks')
    op.drop_table('documents')
    op.drop_table('projects')
    op.drop_table('users')
    
    # Drop PostgreSQL extensions
    op.execute('DROP EXTENSION IF EXISTS "pg_trgm"')
    op.execute('DROP EXTENSION IF EXISTS "uuid-ossp"')
