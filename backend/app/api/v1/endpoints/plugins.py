"""
Plugin API Endpoints for SRO App V2

Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.database import get_database_session
from app.services.plugin_service import PluginService
from app.schemas.plugin import (
    PluginCreate, PluginUpdate, PluginResponse, PluginListResponse,
    PluginExecutionRequest, PluginExecutionResponse,
    PluginMetricsResponse, PluginStatusHistoryResponse,
    PluginSearchRequest, PluginSearchResponse,
    PluginBatchRequest, PluginBatchResponse,
    PluginManagementRequest, PluginManagementResponse,
    PluginValidationRequest, PluginValidationResponse
)
from app.core.security import get_current_user
from app.models.user import User

router = APIRouter()


@router.post("/", response_model=PluginResponse)
async def create_plugin(
    plugin_data: PluginCreate,
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(get_current_user)
):
    """Create a new plugin"""
    try:
        service = PluginService(db)
        result = await service.create_plugin(plugin_data)
        
        if not result.success:
            raise HTTPException(status_code=400, detail=result.error)
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/", response_model=PluginListResponse)
async def list_plugins(
    plugin_type: Optional[str] = Query(None, description="Filter by plugin type"),
    status: Optional[str] = Query(None, description="Filter by status"),
    skip: int = Query(0, ge=0, description="Number of items to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of items to return"),
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(get_current_user)
):
    """List all plugins with optional filtering"""
    try:
        service = PluginService(db)
        result = await service.list_plugins(
            plugin_type=plugin_type,
            status=status,
            skip=skip,
            limit=limit
        )
        
        if not result.success:
            raise HTTPException(status_code=400, detail=result.error)
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{plugin_id}", response_model=PluginResponse)
async def get_plugin(
    plugin_id: str,
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(get_current_user)
):
    """Get plugin by ID"""
    try:
        service = PluginService(db)
        result = await service.get_plugin(plugin_id)
        
        if not result.success:
            raise HTTPException(status_code=404, detail=result.error)
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/{plugin_id}", response_model=PluginResponse)
async def update_plugin(
    plugin_id: str,
    plugin_data: PluginUpdate,
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(get_current_user)
):
    """Update plugin"""
    try:
        service = PluginService(db)
        result = await service.update_plugin(plugin_id, plugin_data)
        
        if not result.success:
            raise HTTPException(status_code=400, detail=result.error)
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{plugin_id}", response_model=PluginResponse)
async def delete_plugin(
    plugin_id: str,
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(get_current_user)
):
    """Delete plugin"""
    try:
        service = PluginService(db)
        result = await service.delete_plugin(plugin_id)
        
        if not result.success:
            raise HTTPException(status_code=400, detail=result.error)
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{plugin_id}/enable", response_model=PluginResponse)
async def enable_plugin(
    plugin_id: str,
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(get_current_user)
):
    """Enable a plugin"""
    try:
        service = PluginService(db)
        result = await service.enable_plugin(plugin_id)
        
        if not result.success:
            raise HTTPException(status_code=400, detail=result.error)
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{plugin_id}/disable", response_model=PluginResponse)
async def disable_plugin(
    plugin_id: str,
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(get_current_user)
):
    """Disable a plugin"""
    try:
        service = PluginService(db)
        result = await service.disable_plugin(plugin_id)
        
        if not result.success:
            raise HTTPException(status_code=400, detail=result.error)
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{plugin_id}/execute", response_model=PluginExecutionResponse)
async def execute_plugin(
    plugin_id: str,
    request: PluginExecutionRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(get_current_user)
):
    """Execute a plugin"""
    try:
        # Validate plugin_id matches request
        if plugin_id != request.plugin_id:
            raise HTTPException(
                status_code=400, 
                detail="Plugin ID in URL does not match request body"
            )
        
        service = PluginService(db)
        result = await service.execute_plugin(request)
        
        if not result.success:
            raise HTTPException(status_code=400, detail=result.error)
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{plugin_id}/metrics", response_model=PluginMetricsResponse)
async def get_plugin_metrics(
    plugin_id: str,
    period: str = Query("day", regex="^(hour|day|week|month)$"),
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(get_current_user)
):
    """Get plugin metrics"""
    try:
        service = PluginService(db)
        result = await service.get_plugin_metrics(plugin_id, period)
        
        if not result.success:
            raise HTTPException(status_code=400, detail=result.error)
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{plugin_id}/status-history", response_model=PluginStatusHistoryResponse)
async def get_plugin_status_history(
    plugin_id: str,
    limit: int = Query(50, ge=1, le=1000),
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(get_current_user)
):
    """Get plugin status history"""
    try:
        service = PluginService(db)
        result = await service.get_plugin_status_history(plugin_id, limit)
        
        if not result.success:
            raise HTTPException(status_code=400, detail=result.error)
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/search", response_model=PluginSearchResponse)
async def search_plugins(
    search_request: PluginSearchRequest,
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(get_current_user)
):
    """Search plugins"""
    try:
        service = PluginService(db)
        result = await service.list_plugins(
            plugin_type=search_request.plugin_type,
            status=search_request.status,
            skip=search_request.skip,
            limit=search_request.limit
        )
        
        if not result.success:
            raise HTTPException(status_code=400, detail=result.error)
        
        # Filter results based on search query (simple implementation)
        plugins = result.data.get("plugins", [])
        if search_request.query:
            filtered_plugins = []
            query_lower = search_request.query.lower()
            for plugin in plugins:
                if (query_lower in plugin.get("name", "").lower() or
                    query_lower in plugin.get("description", "").lower() or
                    query_lower in plugin.get("author", "").lower()):
                    filtered_plugins.append(plugin)
            plugins = filtered_plugins
        
        return PluginSearchResponse(
            success=True,
            data={
                "plugins": plugins,
                "total": len(plugins),
                "skip": search_request.skip,
                "limit": search_request.limit
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/batch", response_model=PluginBatchResponse)
async def batch_plugin_operations(
    batch_request: PluginBatchRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(get_current_user)
):
    """Perform batch operations on plugins"""
    try:
        service = PluginService(db)
        results = []
        errors = []
        
        for plugin_id in batch_request.plugin_ids:
            try:
                if batch_request.action == "enable":
                    result = await service.enable_plugin(plugin_id)
                elif batch_request.action == "disable":
                    result = await service.disable_plugin(plugin_id)
                elif batch_request.action == "delete":
                    result = await service.delete_plugin(plugin_id)
                else:
                    errors.append(f"Plugin {plugin_id}: Invalid action {batch_request.action}")
                    continue
                
                if result.success:
                    results.append({"plugin_id": plugin_id, "success": True})
                else:
                    errors.append(f"Plugin {plugin_id}: {result.error}")
                    
            except Exception as e:
                errors.append(f"Plugin {plugin_id}: {str(e)}")
        
        return PluginBatchResponse(
            success=len(errors) == 0,
            data={
                "processed": len(batch_request.plugin_ids),
                "successful": len(results),
                "failed": len(errors),
                "results": results,
                "errors": errors
            }
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/manage", response_model=PluginManagementResponse)
async def manage_plugin(
    management_request: PluginManagementRequest,
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(get_current_user)
):
    """Manage plugin (enable/disable/reload/uninstall)"""
    try:
        service = PluginService(db)
        
        if management_request.action == "enable":
            result = await service.enable_plugin(management_request.plugin_id)
        elif management_request.action == "disable":
            result = await service.disable_plugin(management_request.plugin_id)
        elif management_request.action == "reload":
            # TODO: Implement plugin reload functionality
            result = PluginResponse(
                success=False,
                error="Plugin reload not yet implemented"
            )
        elif management_request.action == "uninstall":
            result = await service.delete_plugin(management_request.plugin_id)
        else:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid action: {management_request.action}"
            )
        
        if not result.success:
            raise HTTPException(status_code=400, detail=result.error)
        
        return PluginManagementResponse(
            success=True,
            data={
                "plugin_id": management_request.plugin_id,
                "action": management_request.action,
                "result": result.data
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/validate", response_model=PluginValidationResponse)
async def validate_plugin(
    validation_request: PluginValidationRequest,
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(get_current_user)
):
    """Validate plugin file"""
    try:
        # TODO: Implement plugin validation functionality
        # This would use the PluginLoader to validate the plugin file
        return PluginValidationResponse(
            success=False,
            error="Plugin validation not yet implemented"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/types/list", response_model=PluginResponse)
async def list_plugin_types(
    current_user: User = Depends(get_current_user)
):
    """List available plugin types"""
    try:
        plugin_types = [
            {"value": "sro_extractor", "label": "SRO Extractor"},
            {"value": "document_processor", "label": "Document Processor"},
            {"value": "kru_plugin", "label": "KRU Plugin"},
            {"value": "paper_plugin", "label": "Paper Plugin"},
            {"value": "utility", "label": "Utility"}
        ]
        
        return PluginResponse(
            success=True,
            data={"plugin_types": plugin_types}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/statistics", response_model=PluginResponse)
async def get_plugin_statistics(
    plugin_type: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(get_current_user)
):
    """Get plugin statistics"""
    try:
        service = PluginService(db)
        
        # Get all plugins
        result = await service.list_plugins(plugin_type=plugin_type, skip=0, limit=1000)
        
        if not result.success:
            raise HTTPException(status_code=400, detail=result.error)
        
        plugins = result.data.get("plugins", [])
        
        # Calculate statistics
        total_plugins = len(plugins)
        active_plugins = len([p for p in plugins if p.get("is_active", False)])
        inactive_plugins = total_plugins - active_plugins
        
        # Count by type
        type_counts = {}
        for plugin in plugins:
            plugin_type = plugin.get("plugin_type", "unknown")
            type_counts[plugin_type] = type_counts.get(plugin_type, 0) + 1
        
        # Calculate execution statistics
        total_executions = sum(p.get("execution_count", 0) for p in plugins)
        avg_execution_time = sum(p.get("average_execution_time", 0) for p in plugins) / total_plugins if total_plugins > 0 else 0
        
        statistics = {
            "total_plugins": total_plugins,
            "active_plugins": active_plugins,
            "inactive_plugins": inactive_plugins,
            "type_distribution": type_counts,
            "total_executions": total_executions,
            "average_execution_time": avg_execution_time
        }
        
        return PluginResponse(
            success=True,
            data=statistics
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
