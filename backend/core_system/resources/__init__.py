"""
Resource Management for SRO App V2

Provides resource management and scaling tools including:
- Resource allocation and management
- Memory usage monitoring
- CPU usage optimization
- I/O optimization
- Horizontal scaling preparation
- Load balancing strategies
- Resource pooling
- Auto-scaling foundations

Reference: KRU_Architecture_Summary.md - Database Schema, API Endpoints, Core Models
Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

from .resource_manager import (
    ResourceManager,
    ResourceType,
    AllocationStatus,
    ResourceRequest,
    ResourceAllocation
)
from .memory_manager import MemoryManager, MemorySnapshot, MemoryAlert
from .cpu_manager import CPUManager, CPUSnapshot, CPUAlert
from .io_manager import IOManager, IOSnapshot, IOAlert
from .scaling import (
    HorizontalScalingManager,
    LoadBalancer,
    ResourcePool,
    AutoScalingManager,
    ScalingStrategy,
    LoadBalancingAlgorithm,
    ScalingEvent,
    Node
)

__all__ = [
    'ResourceManager',
    'ResourceType',
    'AllocationStatus',
    'ResourceRequest',
    'ResourceAllocation',
    'MemoryManager',
    'MemorySnapshot',
    'MemoryAlert',
    'CPUManager',
    'CPUSnapshot',
    'CPUAlert',
    'IOManager',
    'IOSnapshot',
    'IOAlert',
    'HorizontalScalingManager',
    'LoadBalancer',
    'ResourcePool',
    'AutoScalingManager',
    'ScalingStrategy',
    'LoadBalancingAlgorithm',
    'ScalingEvent',
    'Node',
]
