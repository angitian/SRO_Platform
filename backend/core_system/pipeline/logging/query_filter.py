"""Query and filter mixin — log search, analysis, and statistics for StructuredLogger."""

import uuid
import logging
from datetime import datetime, timezone, timedelta
from collections import defaultdict
from typing import Dict, List, Optional, Any

from .models import (
    LogLevel, LogCategory, LogEntry, AuditLogEntry, AuditAction, LogAnalysis,
)

logger = logging.getLogger(__name__)


class QueryMixin:
    """Mixin providing query, filter, and analysis methods for StructuredLogger."""

    async def query_logs(
        self,
        level: Optional[LogLevel] = None,
        category: Optional[LogCategory] = None,
        component: Optional[str] = None,
        user_id: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        tags: Optional[List[str]] = None,
        limit: int = 100
    ) -> List[LogEntry]:
        """Query logs with filters"""
        try:
            results = []

            for log_entry in self.log_history:
                if level and log_entry.level != level:
                    continue
                if category and log_entry.category != category:
                    continue
                if component and log_entry.component != component:
                    continue
                if user_id and log_entry.user_id != user_id:
                    continue
                if start_time and log_entry.timestamp < start_time:
                    continue
                if end_time and log_entry.timestamp > end_time:
                    continue
                if tags:
                    if not any(tag in log_entry.tags for tag in tags):
                        continue

                results.append(log_entry)

                if len(results) >= limit:
                    break

            return results

        except Exception as e:
            logger.error(f"Failed to query logs: {e}")
            return []

    async def query_audit_logs(
        self,
        action: Optional[AuditAction] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        user_id: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        limit: int = 100
    ) -> List[AuditLogEntry]:
        """Query audit logs with filters"""
        try:
            results = []

            for audit_entry in self.audit_logs:
                if action and audit_entry.action != action:
                    continue
                if resource_type and audit_entry.resource_type != resource_type:
                    continue
                if resource_id and audit_entry.resource_id != resource_id:
                    continue
                if user_id and audit_entry.user_id != user_id:
                    continue
                if start_time and audit_entry.timestamp < start_time:
                    continue
                if end_time and audit_entry.timestamp > end_time:
                    continue

                results.append(audit_entry)

                if len(results) >= limit:
                    break

            return results

        except Exception as e:
            logger.error(f"Failed to query audit logs: {e}")
            return []

    async def analyze_logs(
        self,
        analysis_type: str = "error_analysis",
        duration_hours: int = 24
    ) -> LogAnalysis:
        """Analyze logs and generate insights"""
        try:
            start_time = datetime.now(timezone.utc) - timedelta(hours=duration_hours)
            end_time = datetime.now(timezone.utc)

            analysis_id = str(uuid.uuid4())
            results: Dict[str, Any] = {}
            insights: List[str] = []
            recommendations: List[str] = []

            recent_logs = [
                log for log in self.log_history
                if start_time <= log.timestamp <= end_time
            ]

            if analysis_type == "error_analysis":
                results, insights, recommendations = self._analyze_errors(
                    recent_logs, duration_hours
                )
            elif analysis_type == "performance_analysis":
                results, insights, recommendations = self._analyze_performance(
                    recent_logs, duration_hours
                )
            elif analysis_type == "security_analysis":
                results, insights, recommendations = self._analyze_security(
                    recent_logs, duration_hours
                )

            analysis = LogAnalysis(
                analysis_id=analysis_id,
                analysis_type=analysis_type,
                start_time=start_time,
                end_time=end_time,
                results=results,
                insights=insights,
                recommendations=recommendations
            )

            self.analyses[analysis_id] = analysis
            return analysis

        except Exception as e:
            logger.error(f"Failed to analyze logs: {e}")
            raise

    def _analyze_errors(
        self, recent_logs: list, duration_hours: int
    ) -> tuple:
        """Analyze error logs."""
        results: Dict[str, Any] = {}
        insights: List[str] = []
        recommendations: List[str] = []

        error_logs = [
            log for log in recent_logs
            if log.level in [LogLevel.ERROR, LogLevel.CRITICAL]
        ]

        results["error_count"] = len(error_logs)
        results["error_by_component"] = defaultdict(int)
        results["error_by_category"] = defaultdict(int)

        for log in error_logs:
            results["error_by_component"][log.component] += 1
            results["error_by_category"][log.category.value] += 1

        insights.append(f"Total errors in last {duration_hours}h: {len(error_logs)}")

        if results["error_by_component"]:
            top_error_component = max(
                results["error_by_component"].items(), key=lambda x: x[1]
            )
            insights.append(
                f"Most errors in: {top_error_component[0]} ({top_error_component[1]} errors)"
            )
            recommendations.append(f"Investigate {top_error_component[0]} component")

        return results, insights, recommendations

    def _analyze_performance(
        self, recent_logs: list, duration_hours: int
    ) -> tuple:
        """Analyze performance logs."""
        results: Dict[str, Any] = {}
        insights: List[str] = []
        recommendations: List[str] = []

        perf_logs = [
            log for log in recent_logs
            if log.category == LogCategory.PERFORMANCE
        ]

        results["performance_log_count"] = len(perf_logs)

        if perf_logs:
            response_times = [
                log.data.get("response_time_ms", 0)
                for log in perf_logs
                if "response_time_ms" in log.data
            ]

            if response_times:
                results["avg_response_time"] = sum(response_times) / len(response_times)
                results["max_response_time"] = max(response_times)
                results["min_response_time"] = min(response_times)

                insights.append(
                    f"Average response time: {results['avg_response_time']:.2f}ms"
                )

                if results["avg_response_time"] > 1000:
                    recommendations.append("Investigate slow response times")
                    recommendations.append("Consider performance optimization")

        return results, insights, recommendations

    def _analyze_security(
        self, recent_logs: list, duration_hours: int
    ) -> tuple:
        """Analyze security logs."""
        results: Dict[str, Any] = {}
        insights: List[str] = []
        recommendations: List[str] = []

        security_logs = [
            log for log in recent_logs
            if log.category == LogCategory.SECURITY
        ]

        results["security_log_count"] = len(security_logs)
        results["failed_auth_attempts"] = len([
            log for log in security_logs
            if not log.data.get("success", True)
        ])

        insights.append(
            f"Security events in last {duration_hours}h: {len(security_logs)}"
        )

        if results["failed_auth_attempts"] > 10:
            recommendations.append("Review failed authentication attempts")
            recommendations.append("Consider implementing rate limiting")

        return results, insights, recommendations

    def get_log_statistics(self) -> Dict[str, Any]:
        """Get log statistics"""
        try:
            return {
                **self.log_stats,
                "total_audit_logs": len(self.audit_logs),
                "total_analyses": len(self.analyses),
                "log_history_size": len(self.log_history),
                "components_logged": len(self.logs)
            }
        except Exception as e:
            logger.error(f"Failed to get log statistics: {e}")
            return {}
