"""
PostgreSQL Query Optimizer for SRO App V2
Query optimization strategies with EXPLAIN ANALYZE

Reference: KRU_Architecture_Summary.md - Database Schema, API Endpoints, Core Models
Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime, timezone
import time

logger = logging.getLogger(__name__)


@dataclass
class QueryPlan:
    """Query execution plan from EXPLAIN ANALYZE"""
    query: str
    plan_text: str
    execution_time_ms: float
    total_cost: float
    rows: int
    width: int
    indexes_used: List[str] = field(default_factory=list)
    seq_scan: bool = False
    sort_operations: int = 0
    hash_operations: int = 0
    analyzed_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class QueryOptimizationResult:
    """Result of query optimization"""
    original_query: str
    optimized_query: str
    improvement_percentage: float
    suggestions: List[str]
    execution_time_reduction_ms: float
    indexes_recommended: List[Dict[str, Any]]


class PostgreSQLQueryOptimizer:
    """PostgreSQL query optimizer with EXPLAIN ANALYZE"""
    
    def __init__(self):
        self.query_history: Dict[str, List[QueryPlan]] = {}
        self.slow_query_threshold_ms = 1000
        logger.info("PostgreSQLQueryOptimizer initialized")
    
    async def analyze_query(
        self,
        query: str,
        db_session
    ) -> Optional[QueryPlan]:
        """Analyze query execution plan using EXPLAIN ANALYZE"""
        try:
            explain_query = f"EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) {query}"
            
            start_time = time.time()
            result = await db_session.execute(explain_query)
            plan_data = result.fetchone()[0]
            execution_time = (time.time() - start_time) * 1000
            
            # Parse plan data
            plan_text = str(plan_data)
            plan = self._parse_query_plan(query, plan_text, execution_time)
            
            # Store in history
            query_hash = self._hash_query(query)
            if query_hash not in self.query_history:
                self.query_history[query_hash] = []
            self.query_history[query_hash].append(plan)
            
            logger.info(f"Query analyzed in {execution_time:.2f}ms")
            return plan
        
        except Exception as e:
            logger.error(f"Error analyzing query: {e}")
            return None
    
    async def optimize_query(
        self,
        query: str,
        db_session
    ) -> QueryOptimizationResult:
        """Optimize query based on analysis"""
        try:
            # Analyze original query
            original_plan = await self.analyze_query(query, db_session)
            if not original_plan:
                return QueryOptimizationResult(
                    original_query=query,
                    optimized_query=query,
                    improvement_percentage=0,
                    suggestions=["Could not analyze query"],
                    execution_time_reduction_ms=0,
                    indexes_recommended=[]
                )
            
            # Generate suggestions
            suggestions = self._generate_suggestions(original_plan)
            
            # Apply optimizations
            optimized_query = self._apply_optimizations(query, suggestions)
            
            # Analyze optimized query
            optimized_plan = await self.analyze_query(optimized_query, db_session)
            
            # Calculate improvement
            improvement = 0
            time_reduction = 0
            if optimized_plan:
                time_reduction = original_plan.execution_time_ms - optimized_plan.execution_time_ms
                if original_plan.execution_time_ms > 0:
                    improvement = (time_reduction / original_plan.execution_time_ms) * 100
            
            # Recommend indexes
            index_recommendations = self._recommend_indexes(original_plan)
            
            return QueryOptimizationResult(
                original_query=query,
                optimized_query=optimized_query,
                improvement_percentage=improvement,
                suggestions=suggestions,
                execution_time_reduction_ms=time_reduction,
                indexes_recommended=index_recommendations
            )
        
        except Exception as e:
            logger.error(f"Error optimizing query: {e}")
            raise
    
    def _parse_query_plan(
        self,
        query: str,
        plan_text: str,
        execution_time_ms: float
    ) -> QueryPlan:
        """Parse query plan from EXPLAIN output"""
        try:
            # Extract key metrics from plan
            total_cost = self._extract_total_cost(plan_text)
            rows = self._extract_rows(plan_text)
            width = self._extract_width(plan_text)
            indexes_used = self._extract_indexes(plan_text)
            seq_scan = "Seq Scan" in plan_text
            sort_operations = plan_text.count("Sort")
            hash_operations = plan_text.count("Hash")
            
            return QueryPlan(
                query=query,
                plan_text=plan_text,
                execution_time_ms=execution_time_ms,
                total_cost=total_cost,
                rows=rows,
                width=width,
                indexes_used=indexes_used,
                seq_scan=seq_scan,
                sort_operations=sort_operations,
                hash_operations=hash_operations
            )
        
        except Exception as e:
            logger.error(f"Error parsing query plan: {e}")
            return QueryPlan(
                query=query,
                plan_text=plan_text,
                execution_time_ms=execution_time_ms,
                total_cost=0,
                rows=0,
                width=0
            )
    
    def _generate_suggestions(self, plan: QueryPlan) -> List[str]:
        """Generate optimization suggestions based on plan"""
        suggestions = []
        
        if plan.seq_scan and plan.rows > 1000:
            suggestions.append("Consider adding an index to avoid sequential scan")
        
        if plan.sort_operations > 0:
            suggestions.append("Consider adding an index to avoid sorting")
        
        if plan.execution_time_ms > self.slow_query_threshold_ms:
            suggestions.append("Query exceeds slow query threshold, consider optimization")
        
        if not plan.indexes_used and plan.rows > 100:
            suggestions.append("No indexes used, consider adding appropriate indexes")
        
        if plan.total_cost > 10000:
            suggestions.append("High query cost detected, consider query restructuring")
        
        return suggestions
    
    def _apply_optimizations(self, query: str, suggestions: List[str]) -> str:
        """Apply optimizations to query"""
        optimized = query
        
        # Add LIMIT if not present for large result sets
        if "LIMIT" not in optimized.upper() and "SELECT" in optimized.upper():
            if "COUNT" not in optimized.upper():
                optimized += " LIMIT 1000"
        
        # Use EXISTS instead of IN for subqueries
        if " IN (" in optimized and "SELECT" in optimized:
            optimized = optimized.replace(" IN (", " EXISTS (")
        
        return optimized
    
    def _recommend_indexes(self, plan: QueryPlan) -> List[Dict[str, Any]]:
        """Recommend indexes based on query plan"""
        recommendations = []
        
        if plan.seq_scan:
            # Recommend index on filtered columns
            if "WHERE" in plan.query:
                recommendations.append({
                    "type": "btree",
                    "columns": ["filtered_column"],
                    "reason": "Sequential scan detected"
                })
        
        if plan.sort_operations > 0:
            recommendations.append({
                "type": "btree",
                "columns": ["sort_column"],
                "reason": "Sort operation detected"
            })
        
        return recommendations
    
    def _extract_total_cost(self, plan_text: str) -> float:
        """Extract total cost from plan"""
        try:
            import re
            match = re.search(r"cost=\d+\.\d+..(\d+\.\d+)", plan_text)
            if match:
                return float(match.group(1))
        except Exception:
            pass
        return 0.0
    
    def _extract_rows(self, plan_text: str) -> int:
        """Extract row count from plan"""
        try:
            import re
            match = re.search(r"rows=(\d+)", plan_text)
            if match:
                return int(match.group(1))
        except Exception:
            pass
        return 0
    
    def _extract_width(self, plan_text: str) -> int:
        """Extract width from plan"""
        try:
            import re
            match = re.search(r"width=(\d+)", plan_text)
            if match:
                return int(match.group(1))
        except Exception:
            pass
        return 0
    
    def _extract_indexes(self, plan_text: str) -> List[str]:
        """Extract indexes used from plan"""
        try:
            import re
            matches = re.findall(r"Index Scan using (\w+)", plan_text)
            return matches
        except Exception:
            pass
        return []
    
    def _hash_query(self, query: str) -> str:
        """Hash query for history tracking"""
        import hashlib
        return hashlib.md5(query.encode()).hexdigest()
    
    def get_slow_queries(self, threshold_ms: Optional[int] = None) -> List[QueryPlan]:
        """Get slow queries from history"""
        threshold = threshold_ms or self.slow_query_threshold_ms
        slow_queries = []
        
        for query_hash, plans in self.query_history.items():
            for plan in plans:
                if plan.execution_time_ms > threshold:
                    slow_queries.append(plan)
        
        return sorted(slow_queries, key=lambda x: x.execution_time_ms, reverse=True)


class PostgreSQLBatchProcessor:
    """Batch processing optimizations with PostgreSQL COPY"""
    
    def __init__(self):
        self.batch_size = 1000
        logger.info("PostgreSQLBatchProcessor initialized")
    
    async def batch_insert(
        self,
        db_session,
        table_name: str,
        columns: List[str],
        data: List[Dict[str, Any]]
    ) -> int:
        """Batch insert using PostgreSQL COPY"""
        try:
            import io
            import csv
            
            if not data:
                return 0
            
            # Create CSV buffer
            output = io.StringIO()
            writer = csv.writer(output)
            
            # Write header
            writer.writerow(columns)
            
            # Write data
            for row in data:
                writer.writerow([row.get(col, "") for col in columns])
            
            output.seek(0)
            
            # Execute COPY
            copy_command = f"COPY {table_name} ({', '.join(columns)}) FROM STDIN WITH CSV HEADER"
            
            await db_session.execute(copy_command, {"file": output})
            
            inserted = len(data)
            logger.info(f"Batch inserted {inserted} rows into {table_name}")
            return inserted
        
        except Exception as e:
            logger.error(f"Error in batch insert: {e}")
            raise
    
    async def batch_update(
        self,
        db_session,
        table_name: str,
        updates: List[Dict[str, Any]],
        key_column: str
    ) -> int:
        """Batch update with prepared statements"""
        try:
            if not updates:
                return 0
            
            # Group by key
            update_map = {}
            for update in updates:
                key = update[key_column]
                update_map[key] = update
            
            # Execute updates
            updated = 0
            for key, update_data in update_map.items():
                set_clause = ", ".join([
                    f"{col} = :{col}" for col in update_data.keys() if col != key_column
                ])
                query = f"UPDATE {table_name} SET {set_clause} WHERE {key_column} = :{key_column}"
                await db_session.execute(query, update_data)
                updated += 1
            
            logger.info(f"Batch updated {updated} rows in {table_name}")
            return updated
        
        except Exception as e:
            logger.error(f"Error in batch update: {e}")
            raise
    
    async def batch_delete(
        self,
        db_session,
        table_name: str,
        ids: List[Any],
        id_column: str = "id"
    ) -> int:
        """Batch delete with prepared statements"""
        try:
            if not ids:
                return 0
            
            # Delete in batches
            deleted = 0
            batch_size = 1000
            
            for i in range(0, len(ids), batch_size):
                batch = ids[i:i + batch_size]
                query = f"DELETE FROM {table_name} WHERE {id_column} = ANY(:ids)"
                await db_session.execute(query, {"ids": batch})
                deleted += len(batch)
            
            logger.info(f"Batch deleted {deleted} rows from {table_name}")
            return deleted
        
        except Exception as e:
            logger.error(f"Error in batch delete: {e}")
            raise


class PostgreSQLPreparedStatementManager:
    """Prepared statements for repeated queries"""
    
    def __init__(self):
        self.prepared_statements: Dict[str, str] = {}
        logger.info("PostgreSQLPreparedStatementManager initialized")
    
    def prepare_statement(self, name: str, query: str) -> str:
        """Prepare a statement"""
        self.prepared_statements[name] = query
        return f"PREPARE {name} AS {query}"
    
    def execute_prepared(
        self,
        name: str,
        params: Dict[str, Any]
    ) -> str:
        """Execute prepared statement"""
        if name not in self.prepared_statements:
            raise ValueError(f"Prepared statement {name} not found")
        
        param_list = ", ".join([f":{k}" for k in params.keys()])
        return f"EXECUTE {name}({param_list})"
    
    def deallocate_statement(self, name: str) -> str:
        """Deallocate prepared statement"""
        return f"DEALLOCATE {name}"
    
    def get_common_prepared_statements(self) -> Dict[str, str]:
        """Get common prepared statements for SRO app"""
        return {
            "get_sro_by_project": """
                PREPARE get_sro_by_project AS
                SELECT * FROM sros WHERE project_id = $1 AND status = 'active'
            """,
            "get_documents_by_user": """
                PREPARE get_documents_by_user AS
                SELECT * FROM documents WHERE user_id = $1 AND is_deleted = false
            """,
            "get_plugin_status": """
                PREPARE get_plugin_status AS
                SELECT * FROM plugins WHERE name = $1
            """
        }
