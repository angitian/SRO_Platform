"""
Structured Logging System for SRO App V2
Log aggregation, log analysis, debugging tools, and audit trails

Reference: KRU_Architecture_Summary.md - Database Schema, API Endpoints, Core Models
Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

import logging
import logging.handlers
import asyncio
import json
from typing import Dict, List, Optional, Any
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass, field, asdict
from enum import Enum
from collections import defaultdict, deque
from pathlib import Path
import uuid
import traceback
import sys

logger = logging.getLogger(__name__)


class LogLevel(Enum):
    """Log levels"""
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class LogCategory(Enum):
    """Log categories"""
    SYSTEM = "system"
    PIPELINE = "pipeline"
    PLUGIN = "plugin"
    API = "api"
    DATABASE = "database"
    SECURITY = "security"
    PERFORMANCE = "performance"
    AUDIT = "audit"


class AuditAction(Enum):
    """Audit action types"""
    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    EXECUTE = "execute"
    ACCESS = "access"
    AUTHENTICATE = "authenticate"
    AUTHORIZE = "authorize"


@dataclass
class LogEntry:
    """Structured log entry"""
    log_id: str
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    level: LogLevel = LogLevel.INFO
    category: LogCategory = LogCategory.SYSTEM
    component: str = ""
    message: str = ""
    data: Dict[str, Any] = field(default_factory=dict)
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    request_id: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    exception: Optional[str] = None
    stack_trace: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AuditLogEntry:
    """Audit log entry"""
    audit_id: str
    action: AuditAction
    resource_type: str
    resource_id: Optional[str]
    user_id: Optional[str]
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    success: bool = True
    details: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class LogAnalysis:
    """Log analysis result"""
    analysis_id: str
    analysis_type: str
    start_time: datetime
    end_time: datetime
    results: Dict[str, Any] = field(default_factory=dict)
    insights: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class StructuredLogger:
    """Structured logging system with log aggregation, analysis, and audit trails"""
    
    def __init__(self, log_dir: str = "logs", retention_days: int = 30):
        self.log_dir = Path(log_dir)
        self.retention_days = retention_days
        
        # Log storage
        self.logs: Dict[str, List[LogEntry]] = defaultdict(list)
        self.audit_logs: List[AuditLogEntry] = []
        self.log_history: deque = deque(maxlen=10000)
        
        # Log handlers
        self.handlers: Dict[str, logging.Handler] = {}
        
        # Analysis results
        self.analyses: Dict[str, LogAnalysis] = {}
        
        # Configuration
        self.max_log_size = 10 * 1024 * 1024  # 10MB per file
        self.max_log_files = 10
        self.log_rotation_interval = 3600  # seconds
        
        # Statistics
        self.log_stats = {
            "total_logs": 0,
            "logs_by_level": defaultdict(int),
            "logs_by_category": defaultdict(int),
            "logs_by_component": defaultdict(int),
            "error_count": 0,
            "warning_count": 0
        }
        
        # Background tasks
        self._rotation_task: Optional[asyncio.Task] = None
        self._analysis_task: Optional[asyncio.Task] = None
        self._cleanup_task: Optional[asyncio.Task] = None
        
        # State
        self.running = False
        
        # Ensure log directory exists
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info("StructuredLogger initialized")
    
    async def start(self) -> None:
        """Start the structured logger"""
        try:
            if self.running:
                return
            
            self.running = True
            
            # Setup log handlers
            await self._setup_handlers()
            
            # Start background tasks
            self._rotation_task = asyncio.create_task(self._rotation_loop())
            self._analysis_task = asyncio.create_task(self._analysis_loop())
            self._cleanup_task = asyncio.create_task(self._cleanup_loop())
            
            logger.info("StructuredLogger started successfully")
        
        except Exception as e:
            logger.error(f"Failed to start StructuredLogger: {e}")
            raise
    
    async def stop(self) -> None:
        """Stop the structured logger"""
        try:
            if not self.running:
                return
            
            self.running = False
            
            # Cancel background tasks
            if self._rotation_task:
                self._rotation_task.cancel()
                try:
                    await self._rotation_task
                except asyncio.CancelledError:
                    pass
            
            if self._analysis_task:
                self._analysis_task.cancel()
                try:
                    await self._analysis_task
                except asyncio.CancelledError:
                    pass
            
            if self._cleanup_task:
                self._cleanup_task.cancel()
                try:
                    await self._cleanup_task
                except asyncio.CancelledError:
                    pass
            
            # Close all handlers
            for handler in self.handlers.values():
                handler.close()
            
            logger.info("StructuredLogger stopped successfully")
        
        except Exception as e:
            logger.error(f"Failed to stop StructuredLogger: {e}")
            raise
    
    async def log(
        self,
        level: LogLevel,
        category: LogCategory,
        component: str,
        message: str,
        data: Optional[Dict[str, Any]] = None,
        user_id: Optional[str] = None,
        session_id: Optional[str] = None,
        request_id: Optional[str] = None,
        tags: Optional[List[str]] = None,
        exception: Optional[Exception] = None
    ) -> str:
        """Log a structured message"""
        try:
            log_entry = LogEntry(
                log_id=str(uuid.uuid4()),
                level=level,
                category=category,
                component=component,
                message=message,
                data=data or {},
                user_id=user_id,
                session_id=session_id,
                request_id=request_id,
                tags=tags or [],
                exception=str(exception) if exception else None,
                stack_trace=traceback.format_exc() if exception else None
            )
            
            # Store log entry
            self.logs[component].append(log_entry)
            self.log_history.append(log_entry)
            
            # Update statistics
            self.log_stats["total_logs"] += 1
            self.log_stats["logs_by_level"][level.value] += 1
            self.log_stats["logs_by_category"][category.value] += 1
            self.log_stats["logs_by_component"][component] += 1
            
            if level in [LogLevel.ERROR, LogLevel.CRITICAL]:
                self.log_stats["error_count"] += 1
            elif level == LogLevel.WARNING:
                self.log_stats["warning_count"] += 1
            
            # Write to file
            await self._write_log_to_file(log_entry)
            
            return log_entry.log_id
        
        except Exception as e:
            logger.error(f"Failed to log message: {e}")
            raise
    
    async def log_audit(
        self,
        action: AuditAction,
        resource_type: str,
        resource_id: Optional[str],
        user_id: Optional[str],
        success: bool = True,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ) -> str:
        """Log an audit event"""
        try:
            audit_entry = AuditLogEntry(
                audit_id=str(uuid.uuid4()),
                action=action,
                resource_type=resource_type,
                resource_id=resource_id,
                user_id=user_id,
                ip_address=ip_address,
                user_agent=user_agent,
                success=success,
                details=details or {}
            )
            
            # Store audit entry
            self.audit_logs.append(audit_entry)
            
            # Write to audit file
            await self._write_audit_to_file(audit_entry)
            
            return audit_entry.audit_id
        
        except Exception as e:
            logger.error(f"Failed to log audit event: {e}")
            raise
    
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
                # Apply filters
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
                # Apply filters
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
            results = {}
            insights = []
            recommendations = []
            
            # Get logs for analysis
            recent_logs = [
                log for log in self.log_history
                if start_time <= log.timestamp <= end_time
            ]
            
            if analysis_type == "error_analysis":
                # Error analysis
                error_logs = [log for log in recent_logs if log.level in [LogLevel.ERROR, LogLevel.CRITICAL]]
                
                results["error_count"] = len(error_logs)
                results["error_by_component"] = defaultdict(int)
                results["error_by_category"] = defaultdict(int)
                
                for log in error_logs:
                    results["error_by_component"][log.component] += 1
                    results["error_by_category"][log.category.value] += 1
                
                insights.append(f"Total errors in last {duration_hours}h: {len(error_logs)}")
                
                if results["error_by_component"]:
                    top_error_component = max(results["error_by_component"].items(), key=lambda x: x[1])
                    insights.append(f"Most errors in: {top_error_component[0]} ({top_error_component[1]} errors)")
                    recommendations.append(f"Investigate {top_error_component[0]} component")
            
            elif analysis_type == "performance_analysis":
                # Performance analysis
                perf_logs = [log for log in recent_logs if log.category == LogCategory.PERFORMANCE]
                
                results["performance_log_count"] = len(perf_logs)
                
                if perf_logs:
                    # Extract performance metrics
                    response_times = [log.data.get("response_time_ms", 0) for log in perf_logs if "response_time_ms" in log.data]
                    
                    if response_times:
                        results["avg_response_time"] = sum(response_times) / len(response_times)
                        results["max_response_time"] = max(response_times)
                        results["min_response_time"] = min(response_times)
                        
                        insights.append(f"Average response time: {results['avg_response_time']:.2f}ms")
                        
                        if results["avg_response_time"] > 1000:
                            recommendations.append("Investigate slow response times")
                            recommendations.append("Consider performance optimization")
            
            elif analysis_type == "security_analysis":
                # Security analysis
                security_logs = [log for log in recent_logs if log.category == LogCategory.SECURITY]
                
                results["security_log_count"] = len(security_logs)
                results["failed_auth_attempts"] = len([log for log in security_logs if not log.data.get("success", True)])
                
                insights.append(f"Security events in last {duration_hours}h: {len(security_logs)}")
                
                if results["failed_auth_attempts"] > 10:
                    recommendations.append("Review failed authentication attempts")
                    recommendations.append("Consider implementing rate limiting")
            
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
    
    async def _setup_handlers(self) -> None:
        """Setup log handlers"""
        try:
            # Console handler
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setLevel(logging.INFO)
            console_formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            console_handler.setFormatter(console_formatter)
            self.handlers["console"] = console_handler
            
            # File handler for general logs
            general_log_file = self.log_dir / "general.log"
            file_handler = logging.handlers.RotatingFileHandler(
                general_log_file,
                maxBytes=self.max_log_size,
                backupCount=self.max_log_files
            )
            file_handler.setLevel(logging.INFO)
            file_formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            file_handler.setFormatter(file_formatter)
            self.handlers["general"] = file_handler
            
            # File handler for error logs
            error_log_file = self.log_dir / "error.log"
            error_handler = logging.handlers.RotatingFileHandler(
                error_log_file,
                maxBytes=self.max_log_size,
                backupCount=self.max_log_files
            )
            error_handler.setLevel(logging.ERROR)
            error_formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            error_handler.setFormatter(error_formatter)
            self.handlers["error"] = error_handler
            
            # File handler for audit logs
            audit_log_file = self.log_dir / "audit.log"
            audit_handler = logging.handlers.RotatingFileHandler(
                audit_log_file,
                maxBytes=self.max_log_size,
                backupCount=self.max_log_files
            )
            audit_handler.setLevel(logging.INFO)
            audit_formatter = logging.Formatter('%(asctime)s - AUDIT - %(message)s')
            audit_handler.setFormatter(audit_formatter)
            self.handlers["audit"] = audit_handler
            
            logger.info("Log handlers setup completed")
        
        except Exception as e:
            logger.error(f"Failed to setup log handlers: {e}")
    
    async def _write_log_to_file(self, log_entry: LogEntry) -> None:
        """Write log entry to file"""
        try:
            # Determine which handler to use
            if log_entry.level in [LogLevel.ERROR, LogLevel.CRITICAL]:
                handler = self.handlers.get("error")
            else:
                handler = self.handlers.get("general")
            
            if handler:
                # Format log entry
                log_message = self._format_log_entry(log_entry)
                
                # Write using the handler
                record = logging.LogRecord(
                    name=log_entry.component,
                    level=getattr(logging, log_entry.level.upper()),
                    pathname="",
                    lineno=0,
                    msg=log_message,
                    args=(),
                    exc_info=None
                )
                handler.emit(record)
        
        except Exception as e:
            logger.error(f"Failed to write log to file: {e}")
    
    async def _write_audit_to_file(self, audit_entry: AuditLogEntry) -> None:
        """Write audit entry to file"""
        try:
            handler = self.handlers.get("audit")
            
            if handler:
                # Format audit entry
                audit_message = json.dumps(asdict(audit_entry), default=str)
                
                # Write using the handler
                record = logging.LogRecord(
                    name="audit",
                    level=logging.INFO,
                    pathname="",
                    lineno=0,
                    msg=audit_message,
                    args=(),
                    exc_info=None
                )
                handler.emit(record)
        
        except Exception as e:
            logger.error(f"Failed to write audit to file: {e}")
    
    def _format_log_entry(self, log_entry: LogEntry) -> str:
        """Format log entry for output"""
        try:
            log_dict = {
                "timestamp": log_entry.timestamp.isoformat(),
                "level": log_entry.level.value,
                "category": log_entry.category.value,
                "component": log_entry.component,
                "message": log_entry.message,
                "data": log_entry.data,
                "user_id": log_entry.user_id,
                "session_id": log_entry.session_id,
                "request_id": log_entry.request_id,
                "tags": log_entry.tags
            }
            
            if log_entry.exception:
                log_dict["exception"] = log_entry.exception
            
            if log_entry.stack_trace:
                log_dict["stack_trace"] = log_entry.stack_trace
            
            return json.dumps(log_dict, default=str)
        
        except Exception as e:
            logger.error(f"Failed to format log entry: {e}")
            return str(log_entry)
    
    async def _rotation_loop(self) -> None:
        """Log rotation loop"""
        while self.running:
            try:
                await asyncio.sleep(self.log_rotation_interval)
                
                # Rotate logs if needed
                for handler in self.handlers.values():
                    if isinstance(handler, logging.handlers.RotatingFileHandler):
                        if handler.stream and handler.stream.tell() > self.max_log_size:
                            handler.doRollover()
                
                logger.debug("Log rotation completed")
            
            except Exception as e:
                logger.error(f"Error in log rotation loop: {e}")
    
    async def _analysis_loop(self) -> None:
        """Log analysis loop"""
        while self.running:
            try:
                await asyncio.sleep(3600)  # Run every hour
                
                # Perform error analysis
                await self.analyze_logs("error_analysis", duration_hours=24)
                
                # Perform performance analysis
                await self.analyze_logs("performance_analysis", duration_hours=24)
            
            except Exception as e:
                logger.error(f"Error in analysis loop: {e}")
    
    async def _cleanup_loop(self) -> None:
        """Cleanup loop for old logs"""
        while self.running:
            try:
                await asyncio.sleep(86400)  # Run every day
                
                cutoff_time = datetime.now(timezone.utc) - timedelta(days=self.retention_days)
                
                # Clean up old logs from memory
                for component, logs in self.logs.items():
                    self.logs[component] = [
                        log for log in logs
                        if log.timestamp >= cutoff_time
                    ]
                
                # Clean up old audit logs
                self.audit_logs = [
                    audit for audit in self.audit_logs
                    if audit.timestamp >= cutoff_time
                ]
                
                # Clean up old analyses
                self.analyses = {
                    analysis_id: analysis
                    for analysis_id, analysis in self.analyses.items()
                    if analysis.created_at >= cutoff_time
                }
                
                # Clean up old log files
                for log_file in self.log_dir.glob("*.log.*"):
                    if log_file.stat().st_mtime < (datetime.now().timestamp() - self.retention_days * 86400):
                        log_file.unlink()
                
                logger.info("Log cleanup completed")
            
            except Exception as e:
                logger.error(f"Error in cleanup loop: {e}")
    
    # Convenience methods for common logging operations
    async def debug(self, component: str, message: str, **kwargs) -> str:
        """Log debug message"""
        return await self.log(LogLevel.DEBUG, LogCategory.SYSTEM, component, message, **kwargs)
    
    async def info(self, component: str, message: str, **kwargs) -> str:
        """Log info message"""
        return await self.log(LogLevel.INFO, LogCategory.SYSTEM, component, message, **kwargs)
    
    async def warning(self, component: str, message: str, **kwargs) -> str:
        """Log warning message"""
        return await self.log(LogLevel.WARNING, LogCategory.SYSTEM, component, message, **kwargs)
    
    async def error(self, component: str, message: str, exception: Optional[Exception] = None, **kwargs) -> str:
        """Log error message"""
        return await self.log(LogLevel.ERROR, LogCategory.SYSTEM, component, message, exception=exception, **kwargs)
    
    async def critical(self, component: str, message: str, exception: Optional[Exception] = None, **kwargs) -> str:
        """Log critical message"""
        return await self.log(LogLevel.CRITICAL, LogCategory.SYSTEM, component, message, exception=exception, **kwargs)
