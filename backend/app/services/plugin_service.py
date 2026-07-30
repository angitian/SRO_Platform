"""
Plugin Service for SRO App V2

Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

import logging
from typing import Dict, Optional, Any
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from sqlalchemy.orm import selectinload

from app.models.plugin import (
    Plugin, PluginDependency, 
    PluginStatusHistory, PluginExecutionLog, PluginMetrics
)
from app.core.plugins import PluginManager, PluginRegistry, PluginLoader, PluginType
from app.schemas.plugin import (
    PluginCreate, PluginUpdate, PluginResponse,
    PluginExecutionRequest, PluginExecutionResponse
)

logger = logging.getLogger(__name__)


class PluginService:
    """Service for managing plugins in the database.

    Session ownership: The AsyncSession passed to __init__ is borrowed from
    the caller (typically FastAPI DI). Callers are responsible for closing it
    via the dependency lifecycle. Use ``close()`` only when PluginService
    creates its own session internally.
    """

    def __init__(self, db: AsyncSession):
        self.db = db
        self.plugin_manager: Optional[PluginManager] = None

    async def close(self) -> None:
        """Close the database session if it is still active."""
        if self.db.is_active:
            await self.db.close()
    
    async def initialize_plugin_manager(self) -> bool:
        """Initialize plugin manager with registry and loader"""
        try:
            registry = PluginRegistry()
            loader = PluginLoader()
            self.plugin_manager = PluginManager(registry, loader)
            await self.plugin_manager.initialize()
            return True
        except Exception as e:
            logger.error(f"Failed to initialize plugin manager: {e}")
            return False
    
    async def create_plugin(self, plugin_data: PluginCreate) -> PluginResponse:
        """Create a new plugin record"""
        try:
            # Check if plugin already exists
            existing = await self.db.execute(
                select(Plugin).where(Plugin.plugin_id == plugin_data.plugin_id)
            )
            if existing.scalar_one_or_none():
                return PluginResponse(
                    success=False,
                    error=f"Plugin {plugin_data.plugin_id} already exists"
                )
            
            # Create plugin record
            plugin = Plugin(
                plugin_id=plugin_data.plugin_id,
                name=plugin_data.name,
                version=plugin_data.version,
                description=plugin_data.description,
                author=plugin_data.author,
                plugin_type=plugin_data.plugin_type.value,
                dependencies=plugin_data.dependencies,
                config_schema=plugin_data.config_schema,
                supported_formats=plugin_data.supported_formats,
                min_system_version=plugin_data.min_system_version,
                file_path=plugin_data.file_path,
                file_hash=plugin_data.file_hash,
                file_size=plugin_data.file_size
            )
            
            self.db.add(plugin)
            await self.db.commit()
            await self.db.refresh(plugin)
            
            # Create initial status history
            status_history = PluginStatusHistory(
                plugin_id=plugin.id,
                old_status=None,
                new_status="installed",
                reason="Plugin installed"
            )
            self.db.add(status_history)
            await self.db.commit()
            
            logger.info(f"Plugin {plugin.name} created successfully")
            return PluginResponse(
                success=True,
                data={"plugin_id": plugin.plugin_id, "id": str(plugin.id)}
            )
            
        except Exception as e:
            await self.db.rollback()
            error_msg = f"Failed to create plugin: {str(e)}"
            logger.error(error_msg)
            return PluginResponse(success=False, error=error_msg)
    
    async def get_plugin(self, plugin_id: str) -> PluginResponse:
        """Get plugin by ID"""
        try:
            result = await self.db.execute(
                select(Plugin)
                .options(
                    selectinload(Plugin.configurations),
                    selectinload(Plugin.dependencies_map),
                    selectinload(Plugin.status_history)
                )
                .where(Plugin.plugin_id == plugin_id)
            )
            
            plugin = result.scalar_one_or_none()
            if not plugin:
                return PluginResponse(
                    success=False,
                    error=f"Plugin {plugin_id} not found"
                )
            
            return PluginResponse(
                success=True,
                data=self._plugin_to_dict(plugin)
            )
            
        except Exception as e:
            error_msg = f"Failed to get plugin: {str(e)}"
            logger.error(error_msg)
            return PluginResponse(success=False, error=error_msg)
    
    async def list_plugins(
        self, 
        plugin_type: Optional[PluginType] = None,
        status: Optional[str] = None,
        skip: int = 0,
        limit: int = 100
    ) -> PluginResponse:
        """List plugins with filters"""
        try:
            query = select(Plugin).options(
                selectinload(Plugin.configurations),
                selectinload(Plugin.dependencies_map)
            )
            
            # Apply filters
            if plugin_type:
                query = query.where(Plugin.plugin_type == plugin_type.value)
            
            if status:
                query = query.where(Plugin.status == status)
            
            # Apply pagination
            query = query.offset(skip).limit(limit)
            
            result = await self.db.execute(query)
            plugins = result.scalars().all()
            
            # Get total count
            count_query = select(func.count(Plugin.id))
            if plugin_type:
                count_query = count_query.where(Plugin.plugin_type == plugin_type.value)
            if status:
                count_query = count_query.where(Plugin.status == status)
            
            count_result = await self.db.execute(count_query)
            total = count_result.scalar()
            
            return PluginResponse(
                success=True,
                data={
                    "plugins": [self._plugin_to_dict(plugin) for plugin in plugins],
                    "total": total,
                    "skip": skip,
                    "limit": limit
                }
            )
            
        except Exception as e:
            error_msg = f"Failed to list plugins: {str(e)}"
            logger.error(error_msg)
            return PluginResponse(success=False, error=error_msg)
    
    async def update_plugin(self, plugin_id: str, plugin_data: PluginUpdate) -> PluginResponse:
        """Update plugin"""
        try:
            result = await self.db.execute(
                select(Plugin).where(Plugin.plugin_id == plugin_id)
            )
            plugin = result.scalar_one_or_none()
            
            if not plugin:
                return PluginResponse(
                    success=False,
                    error=f"Plugin {plugin_id} not found"
                )
            
            # Update fields
            update_data = plugin_data.dict(exclude_unset=True)
            for field, value in update_data.items():
                if hasattr(plugin, field):
                    setattr(plugin, field, value)
            
            plugin.updated_at = datetime.now(timezone.utc)
            
            await self.db.commit()
            await self.db.refresh(plugin)
            
            logger.info(f"Plugin {plugin.name} updated successfully")
            return PluginResponse(
                success=True,
                data=self._plugin_to_dict(plugin)
            )
            
        except Exception as e:
            await self.db.rollback()
            error_msg = f"Failed to update plugin: {str(e)}"
            logger.error(error_msg)
            return PluginResponse(success=False, error=error_msg)
    
    async def delete_plugin(self, plugin_id: str) -> PluginResponse:
        """Delete plugin"""
        try:
            result = await self.db.execute(
                select(Plugin).where(Plugin.plugin_id == plugin_id)
            )
            plugin = result.scalar_one_or_none()
            
            if not plugin:
                return PluginResponse(
                    success=False,
                    error=f"Plugin {plugin_id} not found"
                )
            
            # Check dependencies
            dependents_result = await self.db.execute(
                select(PluginDependency).where(PluginDependency.dependency_id == plugin.id)
            )
            dependents = dependents_result.scalars().all()
            
            if dependents:
                dependent_names = []
                for dep in dependents:
                    dep_result = await self.db.execute(
                        select(Plugin).where(Plugin.id == dep.dependent_id)
                    )
                    dep_plugin = dep_result.scalar_one_or_none()
                    if dep_plugin:
                        dependent_names.append(dep_plugin.name)
                
                return PluginResponse(
                    success=False,
                    error=f"Cannot delete plugin {plugin.name}: required by {', '.join(dependent_names)}"
                )
            
            # Delete plugin (cascade will delete related records)
            await self.db.delete(plugin)
            await self.db.commit()
            
            logger.info(f"Plugin {plugin.name} deleted successfully")
            return PluginResponse(
                success=True,
                data={"plugin_id": plugin_id}
            )
            
        except Exception as e:
            await self.db.rollback()
            error_msg = f"Failed to delete plugin: {str(e)}"
            logger.error(error_msg)
            return PluginResponse(success=False, error=error_msg)
    
    async def enable_plugin(self, plugin_id: str) -> PluginResponse:
        """Enable plugin"""
        try:
            result = await self.db.execute(
                select(Plugin).where(Plugin.plugin_id == plugin_id)
            )
            plugin = result.scalar_one_or_none()
            
            if not plugin:
                return PluginResponse(
                    success=False,
                    error=f"Plugin {plugin_id} not found"
                )
            
            # Update status
            old_status = plugin.status
            plugin.status = "active"
            plugin.is_active = True
            plugin.updated_at = datetime.now(timezone.utc)
            
            # Create status history
            status_history = PluginStatusHistory(
                plugin_id=plugin.id,
                old_status=old_status,
                new_status="active",
                reason="Plugin enabled by user"
            )
            self.db.add(status_history)
            
            await self.db.commit()
            
            # Enable in plugin manager if available
            if self.plugin_manager:
                await self.plugin_manager.enable_plugin(plugin_id)
            
            logger.info(f"Plugin {plugin.name} enabled successfully")
            return PluginResponse(
                success=True,
                data={"plugin_id": plugin_id, "status": "active"}
            )
            
        except Exception as e:
            await self.db.rollback()
            error_msg = f"Failed to enable plugin: {str(e)}"
            logger.error(error_msg)
            return PluginResponse(success=False, error=error_msg)
    
    async def disable_plugin(self, plugin_id: str) -> PluginResponse:
        """Disable plugin"""
        try:
            result = await self.db.execute(
                select(Plugin).where(Plugin.plugin_id == plugin_id)
            )
            plugin = result.scalar_one_or_none()
            
            if not plugin:
                return PluginResponse(
                    success=False,
                    error=f"Plugin {plugin_id} not found"
                )
            
            # Check dependents
            dependents_result = await self.db.execute(
                select(PluginDependency)
                .join(Plugin, PluginDependency.dependent_id == Plugin.id)
                .where(
                    and_(
                        PluginDependency.dependency_id == plugin.id,
                        Plugin.is_active
                    )
                )
            )
            dependents = dependents_result.scalars().all()
            
            if dependents:
                return PluginResponse(
                    success=False,
                    error=f"Cannot disable plugin {plugin.name}: required by active plugins"
                )
            
            # Update status
            old_status = plugin.status
            plugin.status = "inactive"
            plugin.is_active = False
            plugin.updated_at = datetime.now(timezone.utc)
            
            # Create status history
            status_history = PluginStatusHistory(
                plugin_id=plugin.id,
                old_status=old_status,
                new_status="inactive",
                reason="Plugin disabled by user"
            )
            self.db.add(status_history)
            
            await self.db.commit()
            
            # Disable in plugin manager if available
            if self.plugin_manager:
                await self.plugin_manager.disable_plugin(plugin_id)
            
            logger.info(f"Plugin {plugin.name} disabled successfully")
            return PluginResponse(
                success=True,
                data={"plugin_id": plugin_id, "status": "inactive"}
            )
            
        except Exception as e:
            await self.db.rollback()
            error_msg = f"Failed to disable plugin: {str(e)}"
            logger.error(error_msg)
            return PluginResponse(success=False, error=error_msg)
    
    async def execute_plugin(self, request: PluginExecutionRequest) -> PluginExecutionResponse:
        """Execute a plugin"""
        try:
            if not self.plugin_manager:
                return PluginExecutionResponse(
                    success=False,
                    error="Plugin manager not initialized"
                )
            
            # Log execution start
            execution_log = PluginExecutionLog(
                plugin_id=request.plugin_id,
                execution_id=request.execution_id,
                input_data_hash=request.input_data_hash,
                input_data_size=request.input_data_size,
                started_at=datetime.now(timezone.utc)
            )
            self.db.add(execution_log)
            await self.db.commit()
            
            # Execute plugin
            result = await self.plugin_manager.execute_plugin(
                request.plugin_id,
                request.data,
                request.timeout
            )
            
            # Update execution log
            execution_log.success = result.success
            execution_log.result_data = result.data
            execution_log.error_message = result.error
            execution_log.execution_time = result.execution_time
            execution_log.completed_at = datetime.now(timezone.utc)
            execution_log.metadata = result.metadata
            
            await self.db.commit()
            
            # Update plugin statistics
            await self._update_plugin_statistics(request.plugin_id, result)
            
            return PluginExecutionResponse(
                success=result.success,
                data=result.data,
                error=result.error,
                execution_time=result.execution_time,
                execution_id=request.execution_id
            )
            
        except Exception as e:
            error_msg = f"Failed to execute plugin: {str(e)}"
            logger.error(error_msg)
            
            # Update execution log with error
            if 'execution_log' in locals():
                execution_log.success = False
                execution_log.error_message = error_msg
                execution_log.completed_at = datetime.now(timezone.utc)
                await self.db.commit()
            
            return PluginExecutionResponse(success=False, error=error_msg)
    
    async def get_plugin_metrics(self, plugin_id: str, period: str = "day") -> PluginResponse:
        """Get plugin metrics"""
        try:
            result = await self.db.execute(
                select(PluginMetrics)
                .where(
                    and_(
                        PluginMetrics.plugin_id == plugin_id,
                        PluginMetrics.period_type == period
                    )
                )
                .order_by(PluginMetrics.period_start.desc())
                .limit(30)  # Last 30 periods
            )
            
            metrics = result.scalars().all()
            
            return PluginResponse(
                success=True,
                data={
                    "metrics": [self._metrics_to_dict(metric) for metric in metrics],
                    "period": period
                }
            )
            
        except Exception as e:
            error_msg = f"Failed to get plugin metrics: {str(e)}"
            logger.error(error_msg)
            return PluginResponse(success=False, error=error_msg)
    
    async def get_plugin_status_history(self, plugin_id: str, limit: int = 50) -> PluginResponse:
        """Get plugin status history"""
        try:
            result = await self.db.execute(
                select(PluginStatusHistory)
                .where(PluginStatusHistory.plugin_id == plugin_id)
                .order_by(PluginStatusHistory.changed_at.desc())
                .limit(limit)
            )
            
            history = result.scalars().all()
            
            return PluginResponse(
                success=True,
                data={
                    "history": [self._status_history_to_dict(h) for h in history],
                    "total": len(history)
                }
            )
            
        except Exception as e:
            error_msg = f"Failed to get plugin status history: {str(e)}"
            logger.error(error_msg)
            return PluginResponse(success=False, error=error_msg)
    
    async def _update_plugin_statistics(self, plugin_id: str, result):
        """Update plugin execution statistics"""
        try:
            # Get plugin
            plugin_result = await self.db.execute(
                select(Plugin).where(Plugin.plugin_id == plugin_id)
            )
            plugin = plugin_result.scalar_one_or_none()
            
            if not plugin:
                return
            
            # Update execution statistics
            plugin.execution_count += 1
            plugin.total_execution_time += result.execution_time or 0.0
            plugin.average_execution_time = (
                plugin.total_execution_time / plugin.execution_count
            )
            plugin.last_execution_at = datetime.now(timezone.utc)
            
            if not result.success:
                plugin.error_count += 1
                plugin.last_error = result.error
            
            await self.db.commit()
            
        except Exception as e:
            logger.error(f"Failed to update plugin statistics: {e}")
    
    def _plugin_to_dict(self, plugin: Plugin) -> Dict[str, Any]:
        """Convert plugin to dictionary"""
        return {
            "id": str(plugin.id),
            "plugin_id": plugin.plugin_id,
            "name": plugin.name,
            "version": plugin.version,
            "description": plugin.description,
            "author": plugin.author,
            "plugin_type": plugin.plugin_type,
            "dependencies": plugin.dependencies,
            "config_schema": plugin.config_schema,
            "supported_formats": plugin.supported_formats,
            "min_system_version": plugin.min_system_version,
            "is_active": plugin.is_active,
            "is_enabled": plugin.is_enabled,
            "status": plugin.status,
            "file_path": plugin.file_path,
            "execution_count": plugin.execution_count,
            "total_execution_time": plugin.total_execution_time,
            "average_execution_time": plugin.average_execution_time,
            "last_execution_at": plugin.last_execution_at.isoformat() if plugin.last_execution_at else None,
            "last_error": plugin.last_error,
            "error_count": plugin.error_count,
            "installed_at": plugin.installed_at.isoformat() if plugin.installed_at else None,
            "updated_at": plugin.updated_at.isoformat() if plugin.updated_at else None,
            "created_at": plugin.created_at.isoformat() if plugin.created_at else None
        }
    
    def _metrics_to_dict(self, metrics: PluginMetrics) -> Dict[str, Any]:
        """Convert metrics to dictionary"""
        return {
            "period_start": metrics.period_start.isoformat(),
            "period_end": metrics.period_end.isoformat(),
            "period_type": metrics.period_type,
            "total_executions": metrics.total_executions,
            "successful_executions": metrics.successful_executions,
            "failed_executions": metrics.failed_executions,
            "avg_execution_time": metrics.avg_execution_time,
            "min_execution_time": metrics.min_execution_time,
            "max_execution_time": metrics.max_execution_time,
            "avg_memory_usage": metrics.avg_memory_usage,
            "avg_cpu_usage": metrics.avg_cpu_usage,
            "error_rate": metrics.error_rate,
            "most_common_error": metrics.most_common_error
        }
    
    def _status_history_to_dict(self, history: PluginStatusHistory) -> Dict[str, Any]:
        """Convert status history to dictionary"""
        return {
            "old_status": history.old_status,
            "new_status": history.new_status,
            "reason": history.reason,
            "metadata": history.metadata,
            "changed_at": history.changed_at.isoformat()
        }
