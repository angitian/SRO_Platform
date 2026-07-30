"""StructuredLogger — core logging system with log aggregation and file management."""

import logging
import logging.handlers
import asyncio
import json
import uuid
import traceback
import sys
from pathlib import Path
from collections import defaultdict, deque
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Any

from .models import (
    LogLevel, LogCategory, LogEntry, LogAnalysis,
)
from .audit_logger import AuditMixin
from .query_filter import QueryMixin

logger = logging.getLogger(__name__)


class StructuredLogger(AuditMixin, QueryMixin):
    """Structured logging system with log aggregation, analysis, and audit trails"""

    def __init__(self, log_dir: str = "logs", retention_days: int = 30):
        self.log_dir = Path(log_dir)
        self.retention_days = retention_days

        # Log storage
        self.logs: Dict[str, List[LogEntry]] = defaultdict(list)
        self.audit_logs: List = []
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
            await self._setup_handlers()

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

            for task in [self._rotation_task, self._analysis_task, self._cleanup_task]:
                if task:
                    task.cancel()
                    try:
                        await task
                    except asyncio.CancelledError:
                        pass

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

            self.logs[component].append(log_entry)
            self.log_history.append(log_entry)

            self.log_stats["total_logs"] += 1
            self.log_stats["logs_by_level"][level.value] += 1
            self.log_stats["logs_by_category"][category.value] += 1
            self.log_stats["logs_by_component"][component] += 1

            if level in [LogLevel.ERROR, LogLevel.CRITICAL]:
                self.log_stats["error_count"] += 1
            elif level == LogLevel.WARNING:
                self.log_stats["warning_count"] += 1

            await self._write_log_to_file(log_entry)

            return log_entry.log_id

        except Exception as e:
            logger.error(f"Failed to log message: {e}")
            raise

    async def _setup_handlers(self) -> None:
        """Setup log handlers"""
        try:
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setLevel(logging.INFO)
            console_formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            console_handler.setFormatter(console_formatter)
            self.handlers["console"] = console_handler

            general_log_file = self.log_dir / "general.log"
            file_handler = logging.handlers.RotatingFileHandler(
                general_log_file,
                maxBytes=self.max_log_size,
                backupCount=self.max_log_files
            )
            file_handler.setLevel(logging.INFO)
            file_handler.setFormatter(console_formatter)
            self.handlers["general"] = file_handler

            error_log_file = self.log_dir / "error.log"
            error_handler = logging.handlers.RotatingFileHandler(
                error_log_file,
                maxBytes=self.max_log_size,
                backupCount=self.max_log_files
            )
            error_handler.setLevel(logging.ERROR)
            error_handler.setFormatter(console_formatter)
            self.handlers["error"] = error_handler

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
            if log_entry.level in [LogLevel.ERROR, LogLevel.CRITICAL]:
                handler = self.handlers.get("error")
            else:
                handler = self.handlers.get("general")

            if handler:
                log_message = self._format_log_entry(log_entry)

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
                await asyncio.sleep(3600)

                await self.analyze_logs("error_analysis", duration_hours=24)
                await self.analyze_logs("performance_analysis", duration_hours=24)

            except Exception as e:
                logger.error(f"Error in analysis loop: {e}")

    async def _cleanup_loop(self) -> None:
        """Cleanup loop for old logs"""
        while self.running:
            try:
                await asyncio.sleep(86400)

                cutoff_time = datetime.now(timezone.utc) - timedelta(days=self.retention_days)

                for component, logs in self.logs.items():
                    self.logs[component] = [
                        log for log in logs
                        if log.timestamp >= cutoff_time
                    ]

                self.audit_logs = [
                    audit for audit in self.audit_logs
                    if audit.timestamp >= cutoff_time
                ]

                self.analyses = {
                    analysis_id: analysis
                    for analysis_id, analysis in self.analyses.items()
                    if analysis.created_at >= cutoff_time
                }

                for log_file in self.log_dir.glob("*.log.*"):
                    if log_file.stat().st_mtime < (
                        datetime.now().timestamp() - self.retention_days * 86400
                    ):
                        log_file.unlink()

                logger.info("Log cleanup completed")

            except Exception as e:
                logger.error(f"Error in cleanup loop: {e}")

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
