"""
Base Processing Agent for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Base Processing Agent
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.2.3: สร้าง Processing Agents
"""

import time
from typing import Dict, Any, Optional
import logging

from ...base_agent import BaseAgent
from ..agent_capabilities import AgentCapabilities, CapabilityType

logger = logging.getLogger(__name__)


class BaseProcessingAgent(BaseAgent):
    """
    Base class for specialized processing agents
    
    Implements:
    - Specialized algorithms
    - Domain-specific knowledge
    - Quality assurance protocols
    - Performance monitoring
    - Error handling
    """
    
    def __init__(
        self,
        agent_id: str,
        processing_type: str,
        domain_knowledge: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            agent_id=agent_id,
            agent_type="PROCESSING"
        )
        
        self._processing_type = processing_type
        self._domain_knowledge = domain_knowledge or {}
        self._capabilities = AgentCapabilities(agent_id)
        
        # Initialize processing-specific capabilities
        self._initialize_processing_capabilities()
        
        # Performance metrics
        self._processing_metrics = {
            'total_processed': 0,
            'successful_processed': 0,
            'failed_processed': 0,
            'average_processing_time': 0.0,
            'total_processing_time': 0.0
        }
        
        logger.info(f"BaseProcessingAgent '{agent_id}' created with type '{processing_type}'")
    
    def _initialize_processing_capabilities(self) -> None:
        """Initialize processing-specific capabilities"""
        self._capabilities.add_capability(
            self._capabilities.Capability(
                name=f"{self._processing_type}_processing",
                capability_type=CapabilityType.PROCESSING,
                enabled=True,
                priority=9,
                resource_cost=1.5,
                max_concurrent=5
            )
        )
        
        self._capabilities.add_capability(
            self._capabilities.Capability(
                name=f"{self._processing_type}_analysis",
                capability_type=CapabilityType.ANALYSIS,
                enabled=True,
                priority=8,
                resource_cost=1.0,
                max_concurrent=3
            )
        )
    
    def get_processing_type(self) -> str:
        """Get processing type"""
        return self._processing_type
    
    def get_domain_knowledge(self) -> Dict[str, Any]:
        """Get domain knowledge"""
        return self._domain_knowledge
    
    def add_domain_knowledge(self, key: str, value: Any) -> None:
        """
        Add domain knowledge
        
        Args:
            key: Knowledge key
            value: Knowledge value
        """
        self._domain_knowledge[key] = value
        logger.debug(f"Added domain knowledge '{key}' to agent '{self._agent_id}'")
    
    async def process(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process data with specialized algorithm
        
        Args:
            data: Input data to process
        
        Returns:
            Processing result
        """
        start_time = time.time()
        
        try:
            # Validate input
            validation_result = self._validate_input(data)
            if not validation_result['valid']:
                return {
                    'success': False,
                    'error': 'Invalid input',
                    'validation_errors': validation_result['errors']
                }
            
            # Apply specialized algorithm
            result = await self._apply_algorithm(data)
            
            # Quality assurance
            qa_result = self._quality_assurance(result)
            
            # Update metrics
            processing_time = time.time() - start_time
            self._update_processing_metrics(processing_time, success=True)
            
            return {
                'success': True,
                'result': result,
                'quality_score': qa_result['score'],
                'processing_time': processing_time,
                'agent_id': self._agent_id
            }
        
        except Exception as e:
            logger.error(f"Error processing data: {e}")
            processing_time = time.time() - start_time
            self._update_processing_metrics(processing_time, success=False)
            
            return {
                'success': False,
                'error': str(e),
                'processing_time': processing_time,
                'agent_id': self._agent_id
            }
    
    def _validate_input(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate input data
        
        Args:
            data: Input data to validate
        
        Returns:
            Validation result
        """
        # Base validation - override in subclasses
        errors = []
        
        if not data:
            errors.append("Empty input data")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors
        }
    
    async def _apply_algorithm(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Apply specialized processing algorithm
        
        Args:
            data: Input data
        
        Returns:
            Processing result
        """
        # Override in subclasses
        return {'processed_data': data}
    
    def _quality_assurance(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Perform quality assurance on result
        
        Args:
            result: Processing result
        
        Returns:
            Quality assurance result
        """
        # Base QA - override in subclasses
        return {
            'score': 1.0,
            'issues': []
        }
    
    def _update_processing_metrics(self, processing_time: float, success: bool) -> None:
        """
        Update processing metrics
        
        Args:
            processing_time: Time taken to process
            success: Whether processing was successful
        """
        with self._lock:
            self._processing_metrics['total_processed'] += 1
            self._processing_metrics['total_processing_time'] += processing_time
            
            if success:
                self._processing_metrics['successful_processed'] += 1
            else:
                self._processing_metrics['failed_processed'] += 1
            
            # Calculate average
            total = self._processing_metrics['total_processed']
            if total > 0:
                self._processing_metrics['average_processing_time'] = \
                    self._processing_metrics['total_processing_time'] / total
    
    def get_processing_metrics(self) -> Dict[str, Any]:
        """Get processing metrics"""
        with self._lock:
            return self._processing_metrics.copy()
    
    def reset_processing_metrics(self) -> None:
        """Reset processing metrics"""
        with self._lock:
            self._processing_metrics = {
                'total_processed': 0,
                'successful_processed': 0,
                'failed_processed': 0,
                'average_processing_time': 0.0,
                'total_processing_time': 0.0
            }
        
        logger.info(f"Processing metrics reset for agent '{self._agent_id}'")
