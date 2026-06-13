"""
Scaling Strategies for SRO App V2
Horizontal scaling, load balancing, resource pooling, auto-scaling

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


class ScalingStrategy(Enum):
    """Scaling strategies"""
    HORIZONTAL = "horizontal"
    VERTICAL = "vertical"
    AUTO = "auto"


class LoadBalancingAlgorithm(Enum):
    """Load balancing algorithms"""
    ROUND_ROBIN = "round_robin"
    LEAST_CONNECTIONS = "least_connections"
    WEIGHTED_ROUND_ROBIN = "weighted_round_robin"
    IP_HASH = "ip_hash"
    CONSISTENT_HASH = "consistent_hash"


@dataclass
class ScalingEvent:
    """Scaling event"""
    event_type: str
    message: str
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Node:
    """Scaling node"""
    node_id: str
    address: str
    port: int
    weight: int = 1
    active_connections: int = 0
    status: str = "active"
    last_heartbeat: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class HorizontalScalingManager:
    """Horizontal scaling preparation"""
    
    def __init__(self):
        self.nodes: Dict[str, Node] = {}
        self.events: List[ScalingEvent] = []
        self.max_nodes = 10
        self.min_nodes = 1
        self.callbacks: List[Callable] = []
        self.lock = threading.Lock()
        logger.info("HorizontalScalingManager initialized")
    
    def add_node(self, node: Node) -> bool:
        """Add a scaling node"""
        try:
            with self.lock:
                if len(self.nodes) >= self.max_nodes:
                    logger.warning("Max nodes reached")
                    return False
                
                self.nodes[node.node_id] = node
                self._record_event("node_added", f"Node {node.node_id} added")
            
            logger.info(f"Node added: {node.node_id}")
            return True
        
        except Exception as e:
            logger.error(f"Error adding node: {e}")
            return False
    
    def remove_node(self, node_id: str) -> bool:
        """Remove a scaling node"""
        try:
            with self.lock:
                if len(self.nodes) <= self.min_nodes:
                    logger.warning("Min nodes reached")
                    return False
                
                if node_id in self.nodes:
                    del self.nodes[node_id]
                    self._record_event("node_removed", f"Node {node_id} removed")
            
            logger.info(f"Node removed: {node_id}")
            return True
        
        except Exception as e:
            logger.error(f"Error removing node: {e}")
            return False
    
    def get_nodes(self) -> List[Node]:
        """Get all nodes"""
        with self.lock:
            return list(self.nodes.values())
    
    def scale_up(self, count: int = 1) -> bool:
        """Scale up by adding nodes"""
        try:
            for _ in range(count):
                node_id = f"node_{len(self.nodes) + 1}"
                node = Node(
                    node_id=node_id,
                    address="localhost",
                    port=8000 + len(self.nodes),
                    weight=1
                )
                if not self.add_node(node):
                    break
            
            logger.info(f"Scaled up by {count} nodes")
            return True
        
        except Exception as e:
            logger.error(f"Error scaling up: {e}")
            return False
    
    def scale_down(self, count: int = 1) -> bool:
        """Scale down by removing nodes"""
        try:
            nodes = self.get_nodes()
            for node in nodes[-count:]:
                self.remove_node(node.node_id)
            
            logger.info(f"Scaled down by {count} nodes")
            return True
        
        except Exception as e:
            logger.error(f"Error scaling down: {e}")
            return False
    
    def _record_event(self, event_type: str, message: str) -> None:
        """Record scaling event"""
        event = ScalingEvent(event_type=event_type, message=message)
        self.events.append(event)
    
    def get_events(self, limit: int = 100) -> List[ScalingEvent]:
        """Get scaling events"""
        return self.events[-limit:]


class LoadBalancer:
    """Load balancing strategies"""
    
    def __init__(self, algorithm: LoadBalancingAlgorithm = LoadBalancingAlgorithm.ROUND_ROBIN):
        self.algorithm = algorithm
        self.nodes: List[Node] = []
        self.current_index = 0
        self.lock = threading.Lock()
        logger.info(f"LoadBalancer initialized with {algorithm.value} algorithm")
    
    def add_node(self, node: Node) -> None:
        """Add node to load balancer"""
        with self.lock:
            self.nodes.append(node)
    
    def remove_node(self, node_id: str) -> None:
        """Remove node from load balancer"""
        with self.lock:
            self.nodes = [n for n in self.nodes if n.node_id != node_id]
    
    def get_next_node(self) -> Optional[Node]:
        """Get next node based on algorithm"""
        with self.lock:
            if not self.nodes:
                return None
            
            if self.algorithm == LoadBalancingAlgorithm.ROUND_ROBIN:
                return self._round_robin()
            elif self.algorithm == LoadBalancingAlgorithm.LEAST_CONNECTIONS:
                return self._least_connections()
            elif self.algorithm == LoadBalancingAlgorithm.WEIGHTED_ROUND_ROBIN:
                return self._weighted_round_robin()
            elif self.algorithm == LoadBalancingAlgorithm.IP_HASH:
                return self._ip_hash("default")
            else:
                return self._round_robin()
    
    def _round_robin(self) -> Node:
        """Round robin algorithm"""
        node = self.nodes[self.current_index]
        self.current_index = (self.current_index + 1) % len(self.nodes)
        return node
    
    def _least_connections(self) -> Node:
        """Least connections algorithm"""
        return min(self.nodes, key=lambda n: n.active_connections)
    
    def _weighted_round_robin(self) -> Node:
        """Weighted round robin algorithm"""
        total_weight = sum(n.weight for n in self.nodes)
        import random
        rand = random.uniform(0, total_weight)
        cumulative = 0
        
        for node in self.nodes:
            cumulative += node.weight
            if rand <= cumulative:
                return node
        
        return self.nodes[0]
    
    def _ip_hash(self, ip: str) -> Node:
        """IP hash algorithm"""
        import hashlib
        hash_value = int(hashlib.md5(ip.encode()).hexdigest(), 16)
        index = hash_value % len(self.nodes)
        return self.nodes[index]


class ResourcePool:
    """Resource pooling"""
    
    def __init__(self, pool_size: int = 10):
        self.pool_size = pool_size
        self.available: List[Any] = []
        self.in_use: Dict[str, Any] = {}
        self.lock = threading.Lock()
        logger.info(f"ResourcePool initialized with size {pool_size}")
    
    def acquire(self) -> Optional[Any]:
        """Acquire resource from pool"""
        with self.lock:
            if self.available:
                resource = self.available.pop()
                resource_id = id(resource)
                self.in_use[resource_id] = resource
                return resource
            return None
    
    def release(self, resource: Any) -> bool:
        """Release resource back to pool"""
        with self.lock:
            resource_id = id(resource)
            if resource_id in self.in_use:
                del self.in_use[resource_id]
                if len(self.available) < self.pool_size:
                    self.available.append(resource)
                return True
            return False
    
    def get_pool_status(self) -> Dict[str, int]:
        """Get pool status"""
        with self.lock:
            return {
                "available": len(self.available),
                "in_use": len(self.in_use),
                "total": len(self.available) + len(self.in_use),
                "pool_size": self.pool_size
            }


class AutoScalingManager:
    """Auto-scaling foundations"""
    
    def __init__(self, scaling_manager: HorizontalScalingManager):
        self.scaling_manager = scaling_manager
        self.metrics: Dict[str, List[float]] = {
            "cpu": [],
            "memory": [],
            "requests": []
        }
        self.max_metrics = 100
        self.scale_up_threshold = 80
        self.scale_down_threshold = 30
        self.monitoring_enabled = True
        self.monitor_interval = 30
        self.monitor_task: Optional[asyncio.Task] = None
        self.lock = threading.Lock()
        logger.info("AutoScalingManager initialized")
    
    async def start(self) -> None:
        """Start auto-scaling monitoring"""
        if self.monitoring_enabled:
            self.monitor_task = asyncio.create_task(self._monitor_loop())
            logger.info("Auto-scaling monitoring started")
    
    async def stop(self) -> None:
        """Stop auto-scaling monitoring"""
        if self.monitor_task:
            self.monitor_task.cancel()
            try:
                await self.monitor_task
            except asyncio.CancelledError:
                pass
            logger.info("Auto-scaling monitoring stopped")
    
    def record_metric(self, metric_name: str, value: float) -> None:
        """Record metric value"""
        with self.lock:
            if metric_name not in self.metrics:
                self.metrics[metric_name] = []
            
            self.metrics[metric_name].append(value)
            if len(self.metrics[metric_name]) > self.max_metrics:
                self.metrics[metric_name].pop(0)
    
    def get_metric_average(self, metric_name: str, window: int = 10) -> float:
        """Get average metric value"""
        with self.lock:
            values = self.metrics.get(metric_name, [])[-window:]
            return sum(values) / len(values) if values else 0
    
    def should_scale_up(self) -> bool:
        """Check if scaling up is needed"""
        cpu_avg = self.get_metric_average("cpu")
        mem_avg = self.get_metric_average("memory")
        
        return cpu_avg > self.scale_up_threshold or mem_avg > self.scale_up_threshold
    
    def should_scale_down(self) -> bool:
        """Check if scaling down is needed"""
        cpu_avg = self.get_metric_average("cpu")
        mem_avg = self.get_metric_average("memory")
        
        return cpu_avg < self.scale_down_threshold and mem_avg < self.scale_down_threshold
    
    async def _monitor_loop(self) -> None:
        """Background monitoring loop"""
        while True:
            try:
                await asyncio.sleep(self.monitor_interval)
                
                if self.should_scale_up():
                    self.scaling_manager.scale_up()
                    logger.info("Auto-scaled up")
                
                elif self.should_scale_down():
                    self.scaling_manager.scale_down()
                    logger.info("Auto-scaled down")
            
            except Exception as e:
                logger.error(f"Error in monitor loop: {e}")
    
    def get_scaling_status(self) -> Dict[str, Any]:
        """Get scaling status"""
        return {
            "nodes": len(self.scaling_manager.get_nodes()),
            "cpu_average": self.get_metric_average("cpu"),
            "memory_average": self.get_metric_average("memory"),
            "scale_up_threshold": self.scale_up_threshold,
            "scale_down_threshold": self.scale_down_threshold
        }
