"""
Plugin Coordination Layer for SRO App V2

Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

import asyncio
import logging
import threading
import time
from typing import Dict, List, Optional, Any, Callable, Set
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from collections import defaultdict, deque
import psutil

logger = logging.getLogger(__name__)


class ResourceType(Enum):
    """Types of resources that can be coordinated"""
    MEMORY = "memory"
    CPU = "cpu"
    DISK = "disk"
    NETWORK = "network"
    DATABASE = "database"
    FILES = "files"
    SEMAPHORES = "semaphores"
    LOCKS = "locks"


class CoordinationMode(Enum):
    """Coordination modes"""
    COOPERATIVE = "cooperative"
    COMPETITIVE = "competitive"
    SEQUENTIAL = "sequential"
    PARALLEL = "parallel"
    PRIORITY_BASED = "priority_based"


class ConflictResolution(Enum):
    """Conflict resolution strategies"""
    FIRST_COME_FIRST_SERVE = "first_come_first_serve"
    PRIORITY_OVERRIDE = "priority_override"
    RESOURCE_SHARING = "resource_sharing"
    TIME_SLICING = "time_slicing"
    NEGOTIATION = "negotiation"
    ARBITRATION = "arbitration"


@dataclass
class ResourceAllocation:
    """Resource allocation information"""
    plugin_id: str
    resource_type: ResourceType
    amount: float
    allocated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: Optional[datetime] = None
    priority: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ResourceRequest:
    """Resource request from plugin"""
    request_id: str
    plugin_id: str
    resource_type: ResourceType
    amount: float
    priority: int = 0
    timeout: float = 30.0
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ResourceLimit:
    """Resource limit definition"""
    resource_type: ResourceType
    total_amount: float
    per_plugin_limit: Optional[float] = None
    reservation_amount: float = 0.0
    emergency_reserve: float = 0.0
    description: str = ""


@dataclass
class SynchronizationPoint:
    """Synchronization point for plugins"""
    point_id: str
    participating_plugins: Set[str]
    required_count: int
    current_count: int = 0
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    timeout: float = 30.0
    callback: Optional[Callable] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ConflictInfo:
    """Resource conflict information"""
    conflict_id: str
    resource_type: ResourceType
    conflicting_plugins: List[str]
    total_requested: float
    available_amount: float
    detected_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    resolution_strategy: ConflictResolution = ConflictResolution.FIRST_COME_FIRST_SERVE
    resolved: bool = False
    resolution_details: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PerformanceMetrics:
    """Performance metrics for coordination"""
    total_requests: int = 0
    successful_allocations: int = 0
    failed_allocations: int = 0
    conflicts_detected: int = 0
    conflicts_resolved: int = 0
    average_allocation_time: float = 0.0
    resource_utilization: Dict[str, float] = field(default_factory=lambda: defaultdict(float))
    synchronization_points: int = 0
    last_updated: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class ResourcePool:
    """Resource pool for managing shared resources"""
    
    def __init__(
        self,
        resource_type: ResourceType,
        total_amount: float,
        per_plugin_limit: Optional[float] = None,
        emergency_reserve: float = 0.0
    ):
        self.resource_type = resource_type
        self.total_amount = total_amount
        self.per_plugin_limit = per_plugin_limit
        self.emergency_reserve = emergency_reserve
        
        self._available_amount = total_amount - emergency_reserve
        self._allocations: Dict[str, ResourceAllocation] = {}
        self._requests: deque = deque()
        self._lock = threading.RLock()
    
    def request_resource(self, request: ResourceRequest) -> bool:
        """Request resource allocation"""
        with self._lock:
            # Check if request can be satisfied immediately
            if self._can_allocate(request):
                allocation = ResourceAllocation(
                    plugin_id=request.plugin_id,
                    resource_type=request.resource_type,
                    amount=request.amount,
                    priority=request.priority,
                    expires_at=request.expires_at,
                    metadata=request.metadata
                )
                
                self._allocations[request.request_id] = allocation
                self._available_amount -= request.amount
                
                logger.debug(f"Allocated {request.amount} {request.resource_type.value} to {request.plugin_id}")
                return True
            else:
                # Add to request queue
                self._requests.append(request)
                logger.debug(f"Queued resource request from {request.plugin_id}")
                return False
    
    def release_resource(self, request_id: str) -> bool:
        """Release allocated resource"""
        with self._lock:
            if request_id not in self._allocations:
                return False
            
            allocation = self._allocations[request_id]
            self._available_amount += allocation.amount
            del self._allocations[request_id]
            
            # Try to satisfy queued requests
            self._process_queue()
            
            logger.debug(f"Released {allocation.amount} {allocation.resource_type.value} from {allocation.plugin_id}")
            return True
    
    def get_allocation(self, request_id: str) -> Optional[ResourceAllocation]:
        """Get resource allocation"""
        with self._lock:
            return self._allocations.get(request_id)
    
    def get_plugin_allocations(self, plugin_id: str) -> List[ResourceAllocation]:
        """Get all allocations for a plugin"""
        with self._lock:
            return [alloc for alloc in self._allocations.values() if alloc.plugin_id == plugin_id]
    
    def get_utilization(self) -> float:
        """Get current resource utilization"""
        with self._lock:
            used_amount = self.total_amount - self._available_amount
            return (used_amount / self.total_amount) * 100.0
    
    def _can_allocate(self, request: ResourceRequest) -> bool:
        """Check if request can be allocated"""
        # Check available amount
        if request.amount > self._available_amount:
            return False
        
        # Check per-plugin limit
        if self.per_plugin_limit:
            current_usage = sum(
                alloc.amount for alloc in self._allocations.values()
                if alloc.plugin_id == request.plugin_id
            )
            if current_usage + request.amount > self.per_plugin_limit:
                return False
        
        return True
    
    def _process_queue(self):
        """Process queued requests"""
        processed = []
        
        for request in self._requests:
            if self._can_allocate(request):
                allocation = ResourceAllocation(
                    plugin_id=request.plugin_id,
                    resource_type=request.resource_type,
                    amount=request.amount,
                    priority=request.priority,
                    expires_at=request.expires_at,
                    metadata=request.metadata
                )
                
                self._allocations[request.request_id] = allocation
                self._available_amount -= request.amount
                processed.append(request)
        
        # Remove processed requests from queue
        for request in processed:
            self._requests.remove(request)


class PluginCoordination:
    """Plugin coordination system for managing shared resources and synchronization"""
    
    def __init__(
        self,
        coordination_mode: CoordinationMode = CoordinationMode.COOPERATIVE,
        conflict_resolution: ConflictResolution = ConflictResolution.FIRST_COME_FIRST_SERVE,
        enable_monitoring: bool = True,
        monitoring_interval: float = 5.0
    ):
        self.coordination_mode = coordination_mode
        self.conflict_resolution = conflict_resolution
        self.enable_monitoring = enable_monitoring
        self.monitoring_interval = monitoring_interval
        
        # Resource management
        self._resource_pools: Dict[ResourceType, ResourcePool] = {}
        self._resource_limits: Dict[ResourceType, ResourceLimit] = {}
        
        # Synchronization
        self._synchronization_points: Dict[str, SynchronizationPoint] = {}
        self._sync_callbacks: Dict[str, List[Callable]] = defaultdict(list)
        
        # Conflict management
        self._conflicts: Dict[str, ConflictInfo] = {}
        self._conflict_handlers: Dict[ConflictResolution, Callable] = {}
        
        # Performance tracking
        self._metrics = PerformanceMetrics()
        self._allocation_times: deque = deque(maxlen=1000)
        
        # Plugin state
        self._plugin_priorities: Dict[str, int] = {}
        self._plugin_dependencies: Dict[str, Set[str]] = defaultdict(set)
        
        # Monitoring
        self._monitoring_task: Optional[asyncio.Task] = None
        self._running = False
        
        # Locks
        self._coordination_lock = threading.RLock()
        self._metrics_lock = threading.Lock()
        
        # Initialize default resource limits
        self._initialize_default_limits()
        
        # Initialize conflict handlers
        self._initialize_conflict_handlers()
        
        logger.info("Initialized PluginCoordination")
    
    async def start(self) -> bool:
        """Start coordination system"""
        try:
            self._running = True
            
            # Start monitoring task
            if self.enable_monitoring:
                self._monitoring_task = asyncio.create_task(self._monitoring_worker())
            
            logger.info("PluginCoordination started")
            return True
        
        except Exception as e:
            logger.error(f"Failed to start PluginCoordination: {e}")
            return False
    
    async def stop(self) -> bool:
        """Stop coordination system"""
        try:
            self._running = False
            
            # Cancel monitoring task
            if self._monitoring_task:
                self._monitoring_task.cancel()
                try:
                    await self._monitoring_task
                except asyncio.CancelledError:
                    pass
            
            # Clean up all resources
            await self.cleanup_all_resources()
            
            logger.info("PluginCoordination stopped")
            return True
        
        except Exception as e:
            logger.error(f"Failed to stop PluginCoordination: {e}")
            return False
    
    async def request_resource(
        self,
        plugin_id: str,
        resource_type: ResourceType,
        amount: float,
        priority: int = 0,
        timeout: float = 30.0,
        expires_at: Optional[datetime] = None
    ) -> Optional[str]:
        """Request resource allocation"""
        try:
            start_time = time.time()
            
            request_id = f"{plugin_id}_{resource_type.value}_{int(time.time() * 1000)}"
            
            request = ResourceRequest(
                request_id=request_id,
                plugin_id=plugin_id,
                resource_type=resource_type,
                amount=amount,
                priority=priority,
                timeout=timeout,
                expires_at=expires_at
            )
            
            # Get or create resource pool
            if resource_type not in self._resource_pools:
                if not await self._create_resource_pool(resource_type):
                    return None
            
            pool = self._resource_pools[resource_type]
            
            # Try to allocate immediately
            if pool.request_resource(request):
                self._update_metrics("success", time.time() - start_time)
                return request_id
            
            # Wait for allocation with timeout
            future = asyncio.Future()
            
            # Add to monitoring queue
            # In a real implementation, you'd have a more sophisticated waiting mechanism
            
            try:
                await asyncio.wait_for(future, timeout)
                self._update_metrics("success", time.time() - start_time)
                return request_id
            except asyncio.TimeoutError:
                self._update_metrics("failure", time.time() - start_time)
                return None
        
        except Exception as e:
            logger.error(f"Failed to request resource: {e}")
            self._update_metrics("failure", 0)
            return None
    
    async def release_resource(self, request_id: str) -> bool:
        """Release allocated resource"""
        try:
            # Find the resource pool and release
            for pool in self._resource_pools.values():
                if pool.release_resource(request_id):
                    logger.debug(f"Released resource: {request_id}")
                    return True
            
            return False
        
        except Exception as e:
            logger.error(f"Failed to release resource: {e}")
            return False
    
    async def create_synchronization_point(
        self,
        point_id: str,
        participating_plugins: List[str],
        required_count: int,
        timeout: float = 30.0,
        callback: Optional[Callable] = None
    ) -> bool:
        """Create synchronization point"""
        try:
            sync_point = SynchronizationPoint(
                point_id=point_id,
                participating_plugins=set(participating_plugins),
                required_count=required_count,
                timeout=timeout,
                callback=callback
            )
            
            with self._coordination_lock:
                self._synchronization_points[point_id] = sync_point
            
            logger.debug(f"Created synchronization point: {point_id}")
            return True
        
        except Exception as e:
            logger.error(f"Failed to create synchronization point: {e}")
            return False
    
    async def wait_at_synchronization_point(
        self,
        plugin_id: str,
        point_id: str,
        timeout: Optional[float] = None
    ) -> bool:
        """Wait at synchronization point"""
        try:
            with self._coordination_lock:
                if point_id not in self._synchronization_points:
                    return False
                
                sync_point = self._synchronization_points[point_id]
                
                if plugin_id not in sync_point.participating_plugins:
                    return False
                
                sync_point.current_count += 1
                
                # Check if synchronization condition is met
                if sync_point.current_count >= sync_point.required_count:
                    # Trigger callback
                    if sync_point.callback:
                        if asyncio.iscoroutinefunction(sync_point.callback):
                            await sync_point.callback()
                        else:
                            sync_point.callback()
                    
                    # Clean up synchronization point
                    del self._synchronization_points[point_id]
                    self._metrics.synchronization_points += 1
                    
                    logger.debug(f"Synchronization point reached: {point_id}")
                    return True
                
                return True
        
        except Exception as e:
            logger.error(f"Failed to wait at synchronization point: {e}")
            return False
    
    async def set_plugin_priority(self, plugin_id: str, priority: int) -> bool:
        """Set plugin priority"""
        try:
            self._plugin_priorities[plugin_id] = priority
            logger.debug(f"Set priority for {plugin_id}: {priority}")
            return True
        
        except Exception as e:
            logger.error(f"Failed to set plugin priority: {e}")
            return False
    
    async def add_plugin_dependency(self, plugin_id: str, dependency_id: str) -> bool:
        """Add plugin dependency"""
        try:
            self._plugin_dependencies[plugin_id].add(dependency_id)
            logger.debug(f"Added dependency: {plugin_id} -> {dependency_id}")
            return True
        
        except Exception as e:
            logger.error(f"Failed to add plugin dependency: {e}")
            return False
    
    async def get_resource_utilization(self) -> Dict[str, float]:
        """Get current resource utilization"""
        try:
            utilization = {}
            for resource_type, pool in self._resource_pools.items():
                utilization[resource_type.value] = pool.get_utilization()
            
            return utilization
        
        except Exception as e:
            logger.error(f"Failed to get resource utilization: {e}")
            return {}
    
    async def get_plugin_allocations(self, plugin_id: str) -> Dict[str, ResourceAllocation]:
        """Get all resource allocations for a plugin"""
        try:
            allocations = {}
            for resource_type, pool in self._resource_pools.items():
                for alloc in pool.get_plugin_allocations(plugin_id):
                    allocations[alloc.request_id] = alloc
            
            return allocations
        
        except Exception as e:
            logger.error(f"Failed to get plugin allocations: {e}")
            return {}
    
    def get_metrics(self) -> PerformanceMetrics:
        """Get coordination metrics"""
        with self._metrics_lock:
            # Update resource utilization
            for resource_type, pool in self._resource_pools.items():
                self._metrics.resource_utilization[resource_type.value] = pool.get_utilization()
            
            return self._metrics
    
    async def detect_conflicts(self) -> List[ConflictInfo]:
        """Detect resource conflicts"""
        try:
            conflicts = []
            
            for resource_type, pool in self._resource_pools.items():
                # Check for over-allocation
                total_requested = sum(alloc.amount for alloc in pool._allocations.values())
                available_amount = pool.total_amount
                
                if total_requested > available_amount:
                    conflict = ConflictInfo(
                        conflict_id=f"conflict_{resource_type.value}_{int(time.time())}",
                        resource_type=resource_type,
                        conflicting_plugins=list(set(alloc.plugin_id for alloc in pool._allocations.values())),
                        total_requested=total_requested,
                        available_amount=available_amount,
                        resolution_strategy=self.conflict_resolution
                    )
                    conflicts.append(conflict)
            
            return conflicts
        
        except Exception as e:
            logger.error(f"Failed to detect conflicts: {e}")
            return []
    
    async def resolve_conflicts(self, conflicts: List[ConflictInfo]) -> bool:
        """Resolve resource conflicts"""
        try:
            for conflict in conflicts:
                handler = self._conflict_handlers.get(conflict.resolution_strategy)
                if handler:
                    await handler(conflict)
                    conflict.resolved = True
                    self._metrics.conflicts_resolved += 1
            
            return True
        
        except Exception as e:
            logger.error(f"Failed to resolve conflicts: {e}")
            return False
    
    async def cleanup_plugin_resources(self, plugin_id: str) -> bool:
        """Clean up all resources for a plugin"""
        try:
            released_count = 0
            
            for pool in self._resource_pools.values():
                allocations = pool.get_plugin_allocations(plugin_id)
                for alloc in allocations:
                    if pool.release_resource(alloc.request_id):
                        released_count += 1
            
            # Remove plugin from dependencies
            self._plugin_dependencies.pop(plugin_id, None)
            self._plugin_priorities.pop(plugin_id, None)
            
            logger.debug(f"Cleaned up {released_count} resources for {plugin_id}")
            return True
        
        except Exception as e:
            logger.error(f"Failed to cleanup plugin resources: {e}")
            return False
    
    async def cleanup_all_resources(self) -> bool:
        """Clean up all resources"""
        try:
            for pool in self._resource_pools.values():
                pool._allocations.clear()
                pool._available_amount = pool.total_amount - pool.emergency_reserve
            
            self._synchronization_points.clear()
            self._conflicts.clear()
            
            logger.info("Cleaned up all resources")
            return True
        
        except Exception as e:
            logger.error(f"Failed to cleanup all resources: {e}")
            return False
    
    def _initialize_default_limits(self):
        """Initialize default resource limits"""
        try:
            # Get system resources
            memory = psutil.virtual_memory()
            cpu_count = psutil.cpu_count()
            disk = psutil.disk_usage('/')
            
            # Set default limits
            self._resource_limits[ResourceType.MEMORY] = ResourceLimit(
                resource_type=ResourceType.MEMORY,
                total_amount=memory.total,
                per_plugin_limit=memory.total * 0.1,  # 10% per plugin
                emergency_reserve=memory.total * 0.1,  # 10% emergency reserve
                description="System memory"
            )
            
            self._resource_limits[ResourceType.CPU] = ResourceLimit(
                resource_type=ResourceType.CPU,
                total_amount=cpu_count * 100.0,  # CPU percentage
                per_plugin_limit=80.0,  # 80% per plugin
                emergency_reserve=20.0,  # 20% emergency reserve
                description="CPU resources"
            )
            
            self._resource_limits[ResourceType.DISK] = ResourceLimit(
                resource_type=ResourceType.DISK,
                total_amount=disk.free,
                per_plugin_limit=disk.free * 0.05,  # 5% per plugin
                emergency_reserve=disk.free * 0.1,  # 10% emergency reserve
                description="Disk space"
            )
            
            # Create resource pools
            for resource_type, limit in self._resource_limits.items():
                self._resource_pools[resource_type] = ResourcePool(
                    resource_type=resource_type,
                    total_amount=limit.total_amount,
                    per_plugin_limit=limit.per_plugin_limit,
                    emergency_reserve=limit.emergency_reserve
                )
        
        except Exception as e:
            logger.error(f"Failed to initialize default limits: {e}")
    
    def _initialize_conflict_handlers(self):
        """Initialize conflict resolution handlers"""
        self._conflict_handlers[ConflictResolution.FIRST_COME_FIRST_SERVE] = self._handle_fcfs_conflict
        self._conflict_handlers[ConflictResolution.PRIORITY_OVERRIDE] = self._handle_priority_conflict
        self._conflict_handlers[ConflictResolution.RESOURCE_SHARING] = self._handle_sharing_conflict
        self._conflict_handlers[ConflictResolution.TIME_SLICING] = self._handle_timeslicing_conflict
    
    async def _create_resource_pool(self, resource_type: ResourceType) -> bool:
        """Create resource pool if not exists"""
        try:
            if resource_type in self._resource_limits:
                limit = self._resource_limits[resource_type]
                self._resource_pools[resource_type] = ResourcePool(
                    resource_type=resource_type,
                    total_amount=limit.total_amount,
                    per_plugin_limit=limit.per_plugin_limit,
                    emergency_reserve=limit.emergency_reserve
                )
                return True
            return False
        
        except Exception as e:
            logger.error(f"Failed to create resource pool: {e}")
            return False
    
    def _update_metrics(self, result: str, processing_time: float):
        """Update performance metrics"""
        with self._metrics_lock:
            self._metrics.total_requests += 1
            self._metrics.last_updated = datetime.now(timezone.utc)
            
            if result == "success":
                self._metrics.successful_allocations += 1
            else:
                self._metrics.failed_allocations += 1
            
            if processing_time > 0:
                self._allocation_times.append(processing_time)
                
                # Update average allocation time
                if len(self._allocation_times) > 0:
                    self._metrics.average_allocation_time = sum(self._allocation_times) / len(self._allocation_times)
    
    async def _monitoring_worker(self):
        """Monitoring worker for resource utilization and conflicts"""
        while self._running:
            try:
                await asyncio.sleep(self.monitoring_interval)
                
                # Detect conflicts
                conflicts = await self.detect_conflicts()
                if conflicts:
                    self._metrics.conflicts_detected += len(conflicts)
                    await self.resolve_conflicts(conflicts)
                
                # Log resource utilization
                utilization = await self.get_resource_utilization()
                if utilization:
                    logger.debug(f"Resource utilization: {utilization}")
            
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Monitoring worker error: {e}")
                await asyncio.sleep(1)
    
    async def _handle_fcfs_conflict(self, conflict: ConflictInfo):
        """Handle first-come-first-serve conflict resolution"""
        # Implementation would prioritize existing allocations
        logger.info(f"Resolving FCFS conflict: {conflict.conflict_id}")
    
    async def _handle_priority_conflict(self, conflict: ConflictInfo):
        """Handle priority-based conflict resolution"""
        # Implementation would prioritize based on plugin priorities
        logger.info(f"Resolving priority conflict: {conflict.conflict_id}")
    
    async def _handle_sharing_conflict(self, conflict: ConflictInfo):
        """Handle resource sharing conflict resolution"""
        # Implementation would try to share resources
        logger.info(f"Resolving sharing conflict: {conflict.conflict_id}")
    
    async def _handle_timeslicing_conflict(self, conflict: ConflictInfo):
        """Handle time-slicing conflict resolution"""
        # Implementation would allocate time slices
        logger.info(f"Resolving timeslicing conflict: {conflict.conflict_id}")
