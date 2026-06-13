"""
Agent Factory for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Agent Factory
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.2.1: สร้าง Enhanced Base Agent
"""

import time
import asyncio
from typing import Dict, List, Optional, Any, Type
from dataclasses import dataclass, field
from enum import Enum
import logging

from .base_agent import BaseAgent

logger = logging.getLogger(__name__)


class AgentType(str, Enum):
    """Types of agents"""
    BASE = "BASE"
    DEBATE = "DEBATE"
    ANALYSIS = "ANALYSIS"
    GENERATION = "GENERATION"
    COORDINATION = "COORDINATION"
    MONITORING = "MONITORING"


@dataclass
class AgentConfig:
    """Agent configuration"""
    agent_type: AgentType
    agent_id: Optional[str] = None
    specialization: Optional[str] = None
    max_concurrent_tasks: int = 5
    enable_tpm_awareness: bool = True
    enable_circuit_breaker: bool = True
    capabilities: Optional[List[str]] = None
    resource_limits: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentPool:
    """Agent pool for managing multiple agents"""
    pool_id: str
    agents: Dict[str, BaseAgent] = field(default_factory=dict)
    max_agents: int = 10
    created_at: float = field(default_factory=time.time)
    last_used: float = field(default_factory=time.time)


class AgentFactory:
    """
    Agent Factory for dynamic agent creation
    
    Implements:
    - Dynamic agent creation
    - Agent specialization
    - Agent configuration
    - Agent pool management
    """
    
    def __init__(self):
        self._agent_classes: Dict[AgentType, Type[BaseAgent]] = {}
        self._agent_pools: Dict[str, AgentPool] = {}
        self._agent_configs: Dict[str, AgentConfig] = {}
        self._agent_counter = 0
        
        # Register default agent class
        self._register_default_agent_class()
        
        logger.info("AgentFactory initialized")
    
    def _register_default_agent_class(self) -> None:
        """Register default BaseAgent class"""
        self._agent_classes[AgentType.BASE] = BaseAgent
        logger.info("Registered default BaseAgent class")
    
    def register_agent_class(self, agent_type: AgentType, agent_class: Type[BaseAgent]) -> None:
        """
        Register a custom agent class
        
        Args:
            agent_type: Type of agent
            agent_class: Agent class to register
        """
        self._agent_classes[agent_type] = agent_class
        logger.info(f"Registered agent class for type '{agent_type}'")
    
    def create_agent(self, config: AgentConfig) -> Optional[BaseAgent]:
        """
        Create an agent with the given configuration
        
        Args:
            config: Agent configuration
        
        Returns:
            Created agent or None if creation failed
        """
        try:
            # Generate agent ID if not provided
            if not config.agent_id:
                config.agent_id = f"{config.agent_type.value}_{self._agent_counter}"
                self._agent_counter += 1
            
            # Get agent class
            agent_class = self._agent_classes.get(config.agent_type)
            if not agent_class:
                logger.error(f"No agent class registered for type '{config.agent_type}'")
                return None
            
            # Create agent
            agent = agent_class(
                agent_id=config.agent_id,
                agent_type=config.agent_type.value
            )
            
            # Store configuration
            self._agent_configs[config.agent_id] = config
            
            logger.info(f"Created agent '{config.agent_id}' of type '{config.agent_type}'")
            return agent
        
        except Exception as e:
            logger.error(f"Error creating agent: {e}")
            return None
    
    async def create_and_initialize_agent(self, config: AgentConfig) -> Optional[BaseAgent]:
        """
        Create and initialize an agent
        
        Args:
            config: Agent configuration
        
        Returns:
            Initialized agent or None if creation/initialization failed
        """
        agent = self.create_agent(config)
        if agent:
            try:
                await agent.initialize()
                return agent
            except Exception as e:
                logger.error(f"Error initializing agent '{config.agent_id}': {e}")
                return None
        return None
    
    def create_specialized_agent(
        self,
        agent_type: AgentType,
        specialization: str,
        agent_id: Optional[str] = None,
        **kwargs
    ) -> Optional[BaseAgent]:
        """
        Create a specialized agent
        
        Args:
            agent_type: Type of agent
            specialization: Specialization string
            agent_id: Optional agent ID
            **kwargs: Additional configuration parameters
        
        Returns:
            Created specialized agent or None
        """
        config = AgentConfig(
            agent_type=agent_type,
            agent_id=agent_id,
            specialization=specialization,
            **kwargs
        )
        
        return self.create_agent(config)
    
    def create_agent_pool(self, pool_id: str, max_agents: int = 10) -> AgentPool:
        """
        Create an agent pool
        
        Args:
            pool_id: Pool identifier
            max_agents: Maximum number of agents in pool
        
        Returns:
            Created agent pool
        """
        if pool_id in self._agent_pools:
            logger.warning(f"Agent pool '{pool_id}' already exists")
            return self._agent_pools[pool_id]
        
        pool = AgentPool(
            pool_id=pool_id,
            max_agents=max_agents
        )
        
        self._agent_pools[pool_id] = pool
        logger.info(f"Created agent pool '{pool_id}' with max_agents={max_agents}")
        return pool
    
    def add_agent_to_pool(self, pool_id: str, agent: BaseAgent) -> bool:
        """
        Add an agent to a pool
        
        Args:
            pool_id: Pool identifier
            agent: Agent to add
        
        Returns:
            True if agent was added successfully
        """
        if pool_id not in self._agent_pools:
            logger.error(f"Agent pool '{pool_id}' not found")
            return False
        
        pool = self._agent_pools[pool_id]
        
        if len(pool.agents) >= pool.max_agents:
            logger.warning(f"Agent pool '{pool_id}' is at capacity")
            return False
        
        pool.agents[agent.get_agent_id()] = agent
        pool.last_used = time.time()
        
        logger.info(f"Added agent '{agent.get_agent_id()}' to pool '{pool_id}'")
        return True
    
    def remove_agent_from_pool(self, pool_id: str, agent_id: str) -> bool:
        """
        Remove an agent from a pool
        
        Args:
            pool_id: Pool identifier
            agent_id: Agent identifier
        
        Returns:
            True if agent was removed successfully
        """
        if pool_id not in self._agent_pools:
            logger.error(f"Agent pool '{pool_id}' not found")
            return False
        
        pool = self._agent_pools[pool_id]
        
        if agent_id not in pool.agents:
            logger.warning(f"Agent '{agent_id}' not found in pool '{pool_id}'")
            return False
        
        del pool.agents[agent_id]
        pool.last_used = time.time()
        
        logger.info(f"Removed agent '{agent_id}' from pool '{pool_id}'")
        return True
    
    def get_agent_from_pool(self, pool_id: str, agent_id: str) -> Optional[BaseAgent]:
        """
        Get an agent from a pool
        
        Args:
            pool_id: Pool identifier
            agent_id: Agent identifier
        
        Returns:
            Agent or None if not found
        """
        if pool_id not in self._agent_pools:
            return None
        
        return self._agent_pools[pool_id].agents.get(agent_id)
    
    def get_all_agents_in_pool(self, pool_id: str) -> Dict[str, BaseAgent]:
        """
        Get all agents in a pool
        
        Args:
            pool_id: Pool identifier
        
        Returns:
            Dictionary of agents in the pool
        """
        if pool_id not in self._agent_pools:
            return {}
        
        return self._agent_pools[pool_id].agents.copy()
    
    def get_pool_status(self, pool_id: str) -> Optional[Dict[str, Any]]:
        """
        Get pool status
        
        Args:
            pool_id: Pool identifier
        
        Returns:
            Pool status or None if pool not found
        """
        if pool_id not in self._agent_pools:
            return None
        
        pool = self._agent_pools[pool_id]
        
        return {
            "pool_id": pool.pool_id,
            "agent_count": len(pool.agents),
            "max_agents": pool.max_agents,
            "capacity_utilization": len(pool.agents) / pool.max_agents if pool.max_agents > 0 else 0,
            "created_at": pool.created_at,
            "last_used": pool.last_used,
            "agent_ids": list(pool.agents.keys())
        }
    
    def get_all_pools(self) -> Dict[str, AgentPool]:
        """Get all agent pools"""
        return self._agent_pools.copy()
    
    def destroy_pool(self, pool_id: str) -> bool:
        """
        Destroy an agent pool
        
        Args:
            pool_id: Pool identifier
        
        Returns:
            True if pool was destroyed
        """
        if pool_id not in self._agent_pools:
            return False
        
        # Shutdown all agents in pool
        pool = self._agent_pools[pool_id]
        for agent in pool.agents.values():
            try:
                asyncio.create_task(agent.shutdown())
            except Exception as e:
                logger.error(f"Error shutting down agent: {e}")
        
        del self._agent_pools[pool_id]
        logger.info(f"Destroyed agent pool '{pool_id}'")
        return True
    
    def get_agent_config(self, agent_id: str) -> Optional[AgentConfig]:
        """
        Get agent configuration
        
        Args:
            agent_id: Agent identifier
        
        Returns:
            Agent configuration or None if not found
        """
        return self._agent_configs.get(agent_id)
    
    def update_agent_config(self, agent_id: str, config: AgentConfig) -> bool:
        """
        Update agent configuration
        
        Args:
            agent_id: Agent identifier
            config: New configuration
        
        Returns:
            True if configuration was updated
        """
        if agent_id not in self._agent_configs:
            return False
        
        self._agent_configs[agent_id] = config
        logger.info(f"Updated configuration for agent '{agent_id}'")
        return True
    
    def get_factory_status(self) -> Dict[str, Any]:
        """
        Get factory status
        
        Returns:
            Factory status information
        """
        return {
            "registered_agent_types": list(self._agent_classes.keys()),
            "total_pools": len(self._agent_pools),
            "total_agents": sum(len(pool.agents) for pool in self._agent_pools.values()),
            "agent_counter": self._agent_counter,
            "total_configs": len(self._agent_configs)
        }
    
    def reset(self) -> None:
        """Reset factory state"""
        # Destroy all pools
        for pool_id in list(self._agent_pools.keys()):
            self.destroy_pool(pool_id)
        
        # Clear configurations
        self._agent_configs.clear()
        self._agent_counter = 0
        
        logger.info("AgentFactory reset")
