"""
Agent Capabilities for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Agent Capabilities
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.2.1: สร้าง Enhanced Base Agent
"""

import time
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class CapabilityType(str, Enum):
    """Types of agent capabilities"""
    PROCESSING = "PROCESSING"
    ANALYSIS = "ANALYSIS"
    GENERATION = "GENERATION"
    COORDINATION = "COORDINATION"
    MONITORING = "MONITORING"
    OPTIMIZATION = "OPTIMIZATION"


@dataclass
class Capability:
    """Agent capability definition"""
    name: str
    capability_type: CapabilityType
    enabled: bool = True
    priority: int = 5  # 1-10, higher is more important
    resource_cost: float = 1.0  # Resource cost multiplier
    max_concurrent: int = 1
    current_usage: int = 0
    performance_score: float = 1.0  # 0-1, higher is better
    last_used: float = field(default_factory=time.time)


@dataclass
class ResourceAllocation:
    """Resource allocation for capabilities"""
    capability_name: str
    cpu_percent: float
    memory_mb: float
    max_concurrent: int
    allocated: bool = False


@dataclass
class BenchmarkResult:
    """Performance benchmark result"""
    capability_name: str
    throughput: float  # requests per second
    latency: float  # average latency in seconds
    error_rate: float  # 0-1
    timestamp: float = field(default_factory=time.time)


class AgentCapabilities:
    """
    Agent Capabilities Manager
    
    Implements:
    - Capability definition system
    - Dynamic capability adjustment
    - Resource allocation
    - Performance benchmarking
    """
    
    def __init__(self, agent_id: str):
        self._agent_id = agent_id
        self._capabilities: Dict[str, Capability] = {}
        self._resource_allocations: Dict[str, ResourceAllocation] = {}
        self._benchmark_results: Dict[str, List[BenchmarkResult]] = {}
        
        # Default capabilities
        self._initialize_default_capabilities()
        
        logger.info(f"AgentCapabilities initialized for agent '{agent_id}'")
    
    def _initialize_default_capabilities(self) -> None:
        """Initialize default capabilities"""
        default_capabilities = [
            Capability(
                name="text_processing",
                capability_type=CapabilityType.PROCESSING,
                enabled=True,
                priority=8,
                resource_cost=1.0,
                max_concurrent=5
            ),
            Capability(
                name="data_analysis",
                capability_type=CapabilityType.ANALYSIS,
                enabled=True,
                priority=7,
                resource_cost=1.5,
                max_concurrent=3
            ),
            Capability(
                name="content_generation",
                capability_type=CapabilityType.GENERATION,
                enabled=True,
                priority=6,
                resource_cost=2.0,
                max_concurrent=2
            ),
            Capability(
                name="task_coordination",
                capability_type=CapabilityType.COORDINATION,
                enabled=True,
                priority=9,
                resource_cost=0.5,
                max_concurrent=10
            ),
            Capability(
                name="performance_monitoring",
                capability_type=CapabilityType.MONITORING,
                enabled=True,
                priority=5,
                resource_cost=0.3,
                max_concurrent=1
            )
        ]
        
        for cap in default_capabilities:
            self._capabilities[cap.name] = cap
    
    def add_capability(self, capability: Capability) -> None:
        """
        Add a new capability
        
        Args:
            capability: Capability to add
        """
        self._capabilities[capability.name] = capability
        logger.info(f"Added capability '{capability.name}' for agent '{self._agent_id}'")
    
    def remove_capability(self, capability_name: str) -> bool:
        """
        Remove a capability
        
        Args:
            capability_name: Name of capability to remove
        
        Returns:
            True if capability was removed
        """
        if capability_name in self._capabilities:
            del self._capabilities[capability_name]
            logger.info(f"Removed capability '{capability_name}' from agent '{self._agent_id}'")
            return True
        return False
    
    def enable_capability(self, capability_name: str) -> bool:
        """
        Enable a capability
        
        Args:
            capability_name: Name of capability to enable
        
        Returns:
            True if capability was enabled
        """
        if capability_name in self._capabilities:
            self._capabilities[capability_name].enabled = True
            logger.info(f"Enabled capability '{capability_name}' for agent '{self._agent_id}'")
            return True
        return False
    
    def disable_capability(self, capability_name: str) -> bool:
        """
        Disable a capability
        
        Args:
            capability_name: Name of capability to disable
        
        Returns:
            True if capability was disabled
        """
        if capability_name in self._capabilities:
            self._capabilities[capability_name].enabled = False
            logger.info(f"Disabled capability '{capability_name}' for agent '{self._agent_id}'")
            return True
        return False
    
    def get_capability(self, capability_name: str) -> Optional[Capability]:
        """
        Get a capability by name
        
        Args:
            capability_name: Name of capability
        
        Returns:
            Capability or None if not found
        """
        return self._capabilities.get(capability_name)
    
    def get_all_capabilities(self) -> Dict[str, Capability]:
        """Get all capabilities"""
        return self._capabilities.copy()
    
    def get_enabled_capabilities(self) -> Dict[str, Capability]:
        """Get only enabled capabilities"""
        return {
            name: cap for name, cap in self._capabilities.items()
            if cap.enabled
        }
    
    def get_capabilities_by_type(self, capability_type: CapabilityType) -> List[Capability]:
        """
        Get capabilities by type
        
        Args:
            capability_type: Type of capability
        
        Returns:
            List of capabilities of the specified type
        """
        return [
            cap for cap in self._capabilities.values()
            if cap.capability_type == capability_type and cap.enabled
        ]
    
    def adjust_capability_priority(self, capability_name: str, new_priority: int) -> bool:
        """
        Adjust capability priority
        
        Args:
            capability_name: Name of capability
            new_priority: New priority value (1-10)
        
        Returns:
            True if priority was adjusted
        """
        if capability_name in self._capabilities:
            if 1 <= new_priority <= 10:
                self._capabilities[capability_name].priority = new_priority
                logger.info(f"Adjusted priority of '{capability_name}' to {new_priority}")
                return True
        return False
    
    def adjust_capability_resource_cost(self, capability_name: str, new_cost: float) -> bool:
        """
        Adjust capability resource cost
        
        Args:
            capability_name: Name of capability
            new_cost: New resource cost multiplier
        
        Returns:
            True if cost was adjusted
        """
        if capability_name in self._capabilities:
            if new_cost > 0:
                self._capabilities[capability_name].resource_cost = new_cost
                logger.info(f"Adjusted resource cost of '{capability_name}' to {new_cost}")
                return True
        return False
    
    def allocate_resources(self, capability_name: str, cpu_percent: float, memory_mb: float) -> bool:
        """
        Allocate resources to a capability
        
        Args:
            capability_name: Name of capability
            cpu_percent: CPU percentage to allocate
            memory_mb: Memory in MB to allocate
        
        Returns:
            True if resources were allocated
        """
        if capability_name not in self._capabilities:
            return False
        
        capability = self._capabilities[capability_name]
        
        allocation = ResourceAllocation(
            capability_name=capability_name,
            cpu_percent=cpu_percent,
            memory_mb=memory_mb,
            max_concurrent=capability.max_concurrent,
            allocated=True
        )
        
        self._resource_allocations[capability_name] = allocation
        logger.info(f"Allocated resources to '{capability_name}': {cpu_percent}% CPU, {memory_mb}MB memory")
        return True
    
    def get_resource_allocation(self, capability_name: str) -> Optional[ResourceAllocation]:
        """
        Get resource allocation for a capability
        
        Args:
            capability_name: Name of capability
        
        Returns:
            Resource allocation or None if not found
        """
        return self._resource_allocations.get(capability_name)
    
    def get_all_resource_allocations(self) -> Dict[str, ResourceAllocation]:
        """Get all resource allocations"""
        return self._resource_allocations.copy()
    
    def release_resources(self, capability_name: str) -> bool:
        """
        Release resources from a capability
        
        Args:
            capability_name: Name of capability
        
        Returns:
            True if resources were released
        """
        if capability_name in self._resource_allocations:
            del self._resource_allocations[capability_name]
            logger.info(f"Released resources from '{capability_name}'")
            return True
        return False
    
    def benchmark_capability(
        self,
        capability_name: str,
        throughput: float,
        latency: float,
        error_rate: float
    ) -> bool:
        """
        Record benchmark result for a capability
        
        Args:
            capability_name: Name of capability
            throughput: Requests per second
            latency: Average latency in seconds
            error_rate: Error rate (0-1)
        
        Returns:
            True if benchmark was recorded
        """
        if capability_name not in self._capabilities:
            return False
        
        result = BenchmarkResult(
            capability_name=capability_name,
            throughput=throughput,
            latency=latency,
            error_rate=error_rate
        )
        
        if capability_name not in self._benchmark_results:
            self._benchmark_results[capability_name] = []
        
        self._benchmark_results[capability_name].append(result)
        
        # Keep only last 10 results
        if len(self._benchmark_results[capability_name]) > 10:
            self._benchmark_results[capability_name] = \
                self._benchmark_results[capability_name][-10:]
        
        # Update capability performance score
        self._update_capability_performance_score(capability_name)
        
        logger.info(f"Benchmarked '{capability_name}': {throughput:.2f} req/s, {latency:.3f}s latency, {error_rate:.1%} error rate")
        return True
    
    def _update_capability_performance_score(self, capability_name: str) -> None:
        """
        Update capability performance score based on benchmarks
        
        Args:
            capability_name: Name of capability
        """
        if capability_name not in self._benchmark_results:
            return
        
        results = self._benchmark_results[capability_name]
        if not results:
            return
        
        # Calculate average metrics
        avg_throughput = sum(r.throughput for r in results) / len(results)
        avg_latency = sum(r.latency for r in results) / len(results)
        avg_error_rate = sum(r.error_rate for r in results) / len(results)
        
        # Calculate performance score (0-1)
        # Higher throughput, lower latency, lower error rate = better score
        throughput_score = min(avg_throughput / 100.0, 1.0)  # Normalize to 100 req/s
        latency_score = max(1.0 - avg_latency / 10.0, 0.0)  # Normalize to 10s
        error_score = max(1.0 - avg_error_rate, 0.0)
        
        performance_score = (throughput_score * 0.4 + latency_score * 0.3 + error_score * 0.3)
        
        if capability_name in self._capabilities:
            self._capabilities[capability_name].performance_score = performance_score
    
    def get_benchmark_results(self, capability_name: str) -> List[BenchmarkResult]:
        """
        Get benchmark results for a capability
        
        Args:
            capability_name: Name of capability
        
        Returns:
            List of benchmark results
        """
        return self._benchmark_results.get(capability_name, []).copy()
    
    def get_average_performance(self, capability_name: str) -> Optional[Dict[str, float]]:
        """
        Get average performance metrics for a capability
        
        Args:
            capability_name: Name of capability
        
        Returns:
            Dictionary with average metrics or None if no benchmarks
        """
        results = self._benchmark_results.get(capability_name)
        if not results:
            return None
        
        return {
            "throughput": sum(r.throughput for r in results) / len(results),
            "latency": sum(r.latency for r in results) / len(results),
            "error_rate": sum(r.error_rate for r in results) / len(results)
        }
    
    def get_highest_priority_capability(self) -> Optional[Capability]:
        """
        Get the highest priority enabled capability
        
        Returns:
            Highest priority capability or None if no capabilities
        """
        enabled = self.get_enabled_capabilities()
        if not enabled:
            return None
        
        return max(enabled.values(), key=lambda x: x.priority)
    
    def get_most_efficient_capability(self, capability_type: Optional[CapabilityType] = None) -> Optional[Capability]:
        """
        Get the most efficient capability (highest performance score)
        
        Args:
            capability_type: Optional type filter
        
        Returns:
            Most efficient capability or None if no capabilities
        """
        capabilities = self.get_enabled_capabilities()
        
        if capability_type:
            capabilities = {
                name: cap for name, cap in capabilities.items()
                if cap.capability_type == capability_type
            }
        
        if not capabilities:
            return None
        
        return max(capabilities.values(), key=lambda x: x.performance_score)
    
    def get_status(self) -> Dict[str, Any]:
        """
        Get capabilities status
        
        Returns:
            Dictionary with capabilities status
        """
        return {
            "agent_id": self._agent_id,
            "total_capabilities": len(self._capabilities),
            "enabled_capabilities": len(self.get_enabled_capabilities()),
            "capabilities": {
                name: {
                    "type": cap.capability_type.value,
                    "enabled": cap.enabled,
                    "priority": cap.priority,
                    "resource_cost": cap.resource_cost,
                    "max_concurrent": cap.max_concurrent,
                    "performance_score": cap.performance_score
                }
                for name, cap in self._capabilities.items()
            },
            "resource_allocations": {
                name: {
                    "cpu_percent": alloc.cpu_percent,
                    "memory_mb": alloc.memory_mb,
                    "max_concurrent": alloc.max_concurrent
                }
                for name, alloc in self._resource_allocations.items()
            }
        }
