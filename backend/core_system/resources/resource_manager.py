"""
Resource Manager for SRO App V2
Resource allocation and management

Reference: KRU_Architecture_Summary.md - Database Schema, API Endpoints, Core Models
Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

import logging
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
import asyncio
import threading

logger = logging.getLogger(__name__)


class ResourceType(Enum):
    """Resource types"""
    MEMORY = "memory"
    CPU = "cpu"
    IO = "io"
    NETWORK = "network"
    DATABASE = "database"
    CACHE = "cache"


class AllocationStatus(Enum):
    """Allocation status"""
    PENDING = "pending"
    ALLOCATED = "allocated"
    RELEASED = "released"
    FAILED = "failed"


@dataclass
class ResourceRequest:
    """Resource request"""
    resource_type: ResourceType
    amount: float
    priority: int = 0
    requester_id: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
    timeout: int = 60


@dataclass
class ResourceAllocation:
    """Resource allocation"""
    request_id: str
    resource_type: ResourceType
    amount: float
    status: AllocationStatus
    allocated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    released_at: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class ResourceManager:
    """Resource allocation and management"""
    
    def __init__(self):
        self.allocations: Dict[str, ResourceAllocation] = {}
        self.pending_requests: List[ResourceRequest] = []
        self.resource_limits: Dict[ResourceType, float] = {
            ResourceType.MEMORY: 2.0,  # 2GB
            ResourceType.CPU: 0.8,     # 80%
            ResourceType.IO: 100,     # 100 IOPS
            ResourceType.NETWORK: 1000,  # 1000 Mbps
            ResourceType.DATABASE: 50,    # 50 connections
            ResourceType.CACHE: 1000      # 1000 MB
        }
        self.current_usage: Dict[ResourceType, float] = {
            ResourceType.MEMORY: 0,
            ResourceType.CPU: 0,
            ResourceType.IO: 0,
            ResourceType.NETWORK: 0,
            ResourceType.DATABASE: 0,
            ResourceType.CACHE: 0
        }
        self.lock = threading.Lock()
        self.callbacks: List[Callable] = []
        logger.info("ResourceManager initialized")
    
    async def request_resource(self, request: ResourceRequest) -> Optional[ResourceAllocation]:
        """Request resource allocation"""
        try:
            # Check if resource is available
            if not self._check_availability(request):
                # Add to pending queue
                self.pending_requests.append(request)
                logger.warning(f"Resource request queued: {request.resource_type.value}")
                return None
            
            # Allocate resource
            allocation = ResourceAllocation(
                request_id=self._generate_request_id(),
                resource_type=request.resource_type,
                amount=request.amount,
                status=AllocationStatus.ALLOCATED,
                metadata=request.metadata
            )
            
            with self.lock:
                self.allocations[allocation.request_id] = allocation
                self.current_usage[request.resource_type] += request.amount
            
            # Notify callbacks
            await self._notify_callbacks(allocation)
            
            logger.info(f"Resource allocated: {request.resource_type.value} - {request.amount}")
            return allocation
        
        except Exception as e:
            logger.error(f"Error requesting resource: {e}")
            return None
    
    async def release_resource(self, request_id: str) -> bool:
        """Release allocated resource"""
        try:
            if request_id not in self.allocations:
                logger.warning(f"Allocation not found: {request_id}")
                return False
            
            allocation = self.allocations[request_id]
            
            with self.lock:
                self.current_usage[allocation.resource_type] -= allocation.amount
                allocation.status = AllocationStatus.RELEASED
                allocation.released_at = datetime.now(timezone.utc)
                del self.allocations[request_id]
            
            # Process pending requests
            await self._process_pending_requests()
            
            logger.info(f"Resource released: {request_id}")
            return True
        
        except Exception as e:
            logger.error(f"Error releasing resource: {e}")
            return False
    
    def set_resource_limit(self, resource_type: ResourceType, limit: float) -> None:
        """Set resource limit"""
        self.resource_limits[resource_type] = limit
        logger.info(f"Resource limit set: {resource_type.value} - {limit}")
    
    def get_resource_usage(self) -> Dict[str, Dict[str, Any]]:
        """Get current resource usage"""
        usage = {}
        for resource_type in ResourceType:
            current = self.current_usage.get(resource_type, 0)
            limit = self.resource_limits.get(resource_type, 0)
            percentage = (current / limit * 100) if limit > 0 else 0
            
            usage[resource_type.value] = {
                "current": current,
                "limit": limit,
                "percentage": percentage,
                "available": max(0, limit - current)
            }
        
        return usage
    
    def get_allocations(self) -> List[ResourceAllocation]:
        """Get all active allocations"""
        return list(self.allocations.values())
    
    def register_callback(self, callback: Callable) -> None:
        """Register callback for allocation events"""
        self.callbacks.append(callback)
    
    def _check_availability(self, request: ResourceRequest) -> bool:
        """Check if resource is available"""
        current = self.current_usage.get(request.resource_type, 0)
        limit = self.resource_limits.get(request.resource_type, 0)
        return (current + request.amount) <= limit
    
    async def _process_pending_requests(self) -> None:
        """Process pending resource requests"""
        processed = []
        
        for request in self.pending_requests:
            if self._check_availability(request):
                allocation = await self.request_resource(request)
                if allocation:
                    processed.append(request)
        
        # Remove processed requests
        for request in processed:
            self.pending_requests.remove(request)
    
    async def _notify_callbacks(self, allocation: ResourceAllocation) -> None:
        """Notify callbacks of allocation"""
        for callback in self.callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(allocation)
                else:
                    callback(allocation)
            except Exception as e:
                logger.error(f"Error in callback: {e}")
    
    def _generate_request_id(self) -> str:
        """Generate unique request ID"""
        import uuid
        return str(uuid.uuid4())
    
    async def cleanup_expired_allocations(self, timeout_seconds: int = 3600) -> int:
        """Clean up expired allocations"""
        try:
            now = datetime.now(timezone.utc)
            expired = []
            
            for request_id, allocation in self.allocations.items():
                if allocation.allocated_at:
                    elapsed = (now - allocation.allocated_at).total_seconds()
                    if elapsed > timeout_seconds:
                        expired.append(request_id)
            
            for request_id in expired:
                await self.release_resource(request_id)
            
            logger.info(f"Cleaned up {len(expired)} expired allocations")
            return len(expired)
        
        except Exception as e:
            logger.error(f"Error cleaning up allocations: {e}")
            return 0
