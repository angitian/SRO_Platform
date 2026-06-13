"""
Database Optimization for SRO App V2

Provides PostgreSQL database optimization tools including:
- Query optimization with EXPLAIN ANALYZE
- Batch processing with PostgreSQL COPY
- Prepared statements for repeated queries
- Performance tuning with shared_buffers, partitioning, vacuum, statistics
- Connection pool management

Reference: KRU_Architecture_Summary.md - Database Schema, API Endpoints, Core Models
Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

from .query_optimizer import (
    PostgreSQLQueryOptimizer,
    QueryPlan,
    QueryOptimizationResult,
    PostgreSQLBatchProcessor,
    PostgreSQLPreparedStatementManager
)
from .performance_tuner import (
    PostgreSQLPerformanceTuner,
    PostgreSQLConfig,
    PartitionConfig,
    PostgreSQLConnectionPoolManager
)

__all__ = [
    'PostgreSQLQueryOptimizer',
    'QueryPlan',
    'QueryOptimizationResult',
    'PostgreSQLBatchProcessor',
    'PostgreSQLPreparedStatementManager',
    'PostgreSQLPerformanceTuner',
    'PostgreSQLConfig',
    'PartitionConfig',
    'PostgreSQLConnectionPoolManager',
]
