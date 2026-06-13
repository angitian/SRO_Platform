# Orchestration Logic Documentation

## Overview
This document designs the orchestration system for v.2, focusing on multi-agent debate architecture, task pipeline management, and agent role switching. The orchestration layer ensures efficient parallel processing and intelligent agent collaboration without system bottlenecks.

## Multi-Agent Debate System Architecture

### 1. Agent Types and Roles

#### Primary Agent Classes
```python
from enum import Enum
from dataclasses import dataclass
from typing import List, Dict, Any, Optional
import asyncio

class AgentRole(Enum):
    """Specialized agent roles for different tasks"""
    EXTRACTION_SPECIALIST = "extraction_specialist"
    DOMAIN_EXPERT = "domain_expert"
    VALIDATION_CRITIC = "validation_critic"
    SYNTHESIS_ARCHITECT = "synthesis_architect"
    QUALITY_ASSESSOR = "quality_assessor"
    DEBATE_MODERATOR = "debate_moderator"
    KNOWLEDGE_INTEGRATOR = "knowledge_integrator"

class AgentPersona(Enum):
    """Agent personas for different perspectives"""
    PEDAGOGY = "pedagogy"  # Educational, explanatory focus
    DATA_DRIVEN = "data_driven"  # Statistical, evidence-based
    SKEPTICAL = "skeptical"  # Critical, questioning approach
    INTEGRATIVE = "integrative"  # Holistic, connection-focused
    TECHNICAL = "technical"  # Mechanistic, process-oriented

@dataclass
class AgentCapability:
    """Defines agent capabilities and constraints"""
    max_concurrent_tasks: int = 3
    memory_limit_mb: int = 512
    timeout_seconds: int = 300
    confidence_threshold: float = 0.7
    specialization_domains: List[str] = None
    
    def __post_init__(self):
        if self.specialization_domains is None:
            self.specialization_domains = []

class BaseAgent:
    """Base class for all agents in the system"""
    
    def __init__(self, agent_id: str, role: AgentRole, persona: AgentPersona, 
                 capabilities: AgentCapability, ai_service: Any):
        self.agent_id = agent_id
        self.role = role
        self.persona = persona
        self.capabilities = capabilities
        self.ai_service = ai_service
        self.current_tasks = []
        self.completed_tasks = []
        self.performance_metrics = {
            'tasks_completed': 0,
            'average_confidence': 0.0,
            'average_time': 0.0,
            'success_rate': 0.0
        }
    
    async def process_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Process a task with agent-specific logic"""
        raise NotImplementedError("Subclasses must implement process_task")
    
    async def debate_contribution(self, debate_context: Dict[str, Any]) -> Dict[str, Any]:
        """Contribute to a multi-agent debate"""
        raise NotImplementedError("Subclasses must implement debate_contribution")
```

#### Specialized Agent Implementations
```python
class ExtractionSpecialistAgent(BaseAgent):
    """Agent specialized in SRO extraction with domain expertise"""
    
    def __init__(self, agent_id: str, domain: str, ai_service: Any):
        super().__init__(
            agent_id=agent_id,
            role=AgentRole.EXTRACTION_SPECIALIST,
            persona=AgentPersona.DATA_DRIVEN,
            capabilities=AgentCapability(
                max_concurrent_tasks=5,
                specialization_domains=[domain]
            ),
            ai_service=ai_service
        )
        self.domain = domain
        self.extraction_templates = self._load_domain_templates(domain)
    
    async def process_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Extract SROs from document chunks"""
        chunk_text = task.get('chunk_text', '')
        context = task.get('context', {})
        
        # Apply domain-specific extraction
        sros = await self._extract_sros_with_domain_knowledge(chunk_text, context)
        
        # Validate and score SROs
        validated_sros = await self._validate_sros(sros)
        
        return {
            'agent_id': self.agent_id,
            'task_id': task.get('task_id'),
            'sros': validated_sros,
            'confidence': self._calculate_overall_confidence(validated_sros),
            'processing_time': task.get('processing_time', 0)
        }
    
    async def debate_contribution(self, debate_context: Dict[str, Any]) -> Dict[str, Any]:
        """Contribute extraction expertise to debate"""
        topic = debate_context.get('topic', '')
        existing_sros = debate_context.get('sros', [])
        
        # Provide expert opinion on SRO quality and completeness
        contribution = {
            'agent_id': self.agent_id,
            'role': 'extraction_expert',
            'analysis': self._analyze_sro_quality(existing_sros),
            'suggestions': self._suggest_improvements(existing_sros),
            'confidence': self._assess_debate_confidence(debate_context)
        }
        
        return contribution

class ValidationCriticAgent(BaseAgent):
    """Agent specialized in critical validation and quality assessment"""
    
    def __init__(self, agent_id: str, ai_service: Any):
        super().__init__(
            agent_id=agent_id,
            role=AgentRole.VALIDATION_CRITIC,
            persona=AgentPersona.SKEPTICAL,
            capabilities=AgentCapability(max_concurrent_tasks=10),
            ai_service=ai_service
        )
    
    async def process_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Critically validate SROs from other agents"""
        sros = task.get('sros', [])
        source_context = task.get('source_context', {})
        
        validation_results = []
        for sro in sros:
            validation = await self._critical_validation(sro, source_context)
            validation_results.append(validation)
        
        return {
            'agent_id': self.agent_id,
            'task_id': task.get('task_id'),
            'validations': validation_results,
            'overall_quality_score': self._calculate_quality_score(validation_results),
            'recommendations': self._generate_recommendations(validation_results)
        }
    
    async def debate_contribution(self, debate_context: Dict[str, Any]) -> Dict[str, Any]:
        """Provide critical perspective in debates"""
        return {
            'agent_id': self.agent_id,
            'role': 'critical_validator',
            'critique': self._generate_critique(debate_context),
            'concerns': self._identify_concerns(debate_context),
            'minimum_requirements': self._define_minimum_standards(debate_context)
        }

class SynthesisArchitectAgent(BaseAgent):
    """Agent specialized in synthesizing information and creating insights"""
    
    def __init__(self, agent_id: str, ai_service: Any):
        super().__init__(
            agent_id=agent_id,
            role=AgentRole.SYNTHESIS_ARCHITECT,
            persona=AgentPersona.INTEGRATIVE,
            capabilities=AgentCapability(max_concurrent_tasks=2),
            ai_service=ai_service
        )
    
    async def process_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Synthesize SROs into higher-level insights"""
        sros = task.get('sros', [])
        synthesis_type = task.get('synthesis_type', 'summary')
        
        if synthesis_type == 'summary':
            result = await self._create_summary(sros)
        elif synthesis_type == 'patterns':
            result = await self._identify_patterns(sros)
        elif synthesis_type == 'insights':
            result = await self._generate_insights(sros)
        else:
            result = await self._custom_synthesis(sros, synthesis_type)
        
        return {
            'agent_id': self.agent_id,
            'task_id': task.get('task_id'),
            'synthesis_type': synthesis_type,
            'result': result,
            'confidence': result.get('confidence', 0.7)
        }
```

### 2. Debate Management System

#### Debate Orchestrator
```python
class DebateOrchestrator:
    """Manages multi-agent debates with structured protocols"""
    
    def __init__(self, max_rounds: int = 3, consensus_threshold: float = 0.8):
        self.max_rounds = max_rounds
        self.consensus_threshold = consensus_threshold
        self.debate_history = []
        self.active_debates = {}
    
    async def initiate_debate(self, topic: str, participants: List[BaseAgent], 
                            context: Dict[str, Any]) -> Dict[str, Any]:
        """Start a new debate between agents"""
        debate_id = self._generate_debate_id(topic)
        
        debate_config = {
            'debate_id': debate_id,
            'topic': topic,
            'participants': participants,
            'context': context,
            'current_round': 0,
            'contributions': [],
            'status': 'active'
        }
        
        self.active_debates[debate_id] = debate_config
        
        # Run debate rounds
        result = await self._conduct_debate(debate_config)
        
        return result
    
    async def _conduct_debate(self, debate_config: Dict[str, Any]) -> Dict[str, Any]:
        """Conduct debate rounds until consensus or max rounds"""
        for round_num in range(self.max_rounds):
            debate_config['current_round'] = round_num + 1
            
            # Collect contributions from all participants
            round_contributions = await self._collect_round_contributions(debate_config)
            debate_config['contributions'].extend(round_contributions)
            
            # Check for consensus
            if self._check_consensus(round_contributions):
                debate_config['status'] = 'consensus_reached'
                break
            
            # Prepare context for next round
            debate_config['context']['previous_contributions'] = round_contributions
        
        # Generate final synthesis
        final_result = await self._synthesize_debate_results(debate_config)
        
        # Store debate history
        self.debate_history.append(debate_config)
        del self.active_debates[debate_config['debate_id']]
        
        return final_result
    
    async def _collect_round_contributions(self, debate_config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Collect contributions from all agents for current round"""
        tasks = []
        
        for agent in debate_config['participants']:
            task = agent.debate_contribution(debate_config['context'])
            tasks.append(task)
        
        # Execute all contributions in parallel
        contributions = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Filter out exceptions and format results
        valid_contributions = []
        for i, contribution in enumerate(contributions):
            if isinstance(contribution, Exception):
                logger.error(f"Agent {debate_config['participants'][i].agent_id} failed: {contribution}")
            else:
                valid_contributions.append(contribution)
        
        return valid_contributions
    
    def _check_consensus(self, contributions: List[Dict[str, Any]]) -> bool:
        """Check if agents have reached consensus"""
        if len(contributions) < 2:
            return False
        
        # Extract confidence scores and key agreements
        confidences = [c.get('confidence', 0.0) for c in contributions]
        avg_confidence = sum(confidences) / len(confidences)
        
        # Check for minimum confidence threshold
        if avg_confidence < self.consensus_threshold:
            return False
        
        # Check for agreement on key points (simplified)
        key_points = []
        for contribution in contributions:
            if 'key_points' in contribution:
                key_points.extend(contribution['key_points'])
        
        # If enough common key points, consider consensus reached
        if len(set(key_points)) / len(key_points) > 0.7:  # 70% overlap
            return True
        
        return False
```

### 3. Task Pipeline Management

#### Pipeline Orchestrator
```python
class TaskPipelineOrchestrator:
    """Manages task distribution and execution across agents"""
    
    def __init__(self, max_concurrent_tasks: int = 50):
        self.max_concurrent_tasks = max_concurrent_tasks
        self.task_queue = asyncio.Queue()
        self.active_tasks = {}
        self.completed_tasks = []
        self.agent_pool = {}
        self.task_semaphore = asyncio.Semaphore(max_concurrent_tasks)
    
    def register_agent(self, agent: BaseAgent):
        """Register an agent in the pool"""
        self.agent_pool[agent.agent_id] = {
            'agent': agent,
            'current_tasks': 0,
            'max_tasks': agent.capabilities.max_concurrent_tasks,
            'last_used': None
        }
    
    async def submit_task(self, task: Dict[str, Any], required_role: Optional[AgentRole] = None) -> str:
        """Submit a task to the pipeline"""
        task_id = self._generate_task_id(task)
        
        task_config = {
            'task_id': task_id,
            'task_data': task,
            'required_role': required_role,
            'status': 'queued',
            'created_at': datetime.now(),
            'assigned_agent': None,
            'result': None
        }
        
        await self.task_queue.put(task_config)
        
        # Trigger task processing
        asyncio.create_task(self._process_task_queue())
        
        return task_id
    
    async def _process_task_queue(self):
        """Process tasks from the queue"""
        while not self.task_queue.empty():
            async with self.task_semaphore:
                try:
                    task_config = await asyncio.wait_for(
                        self.task_queue.get(), 
                        timeout=1.0
                    )
                    
                    # Find suitable agent
                    agent = self._find_available_agent(task_config['required_role'])
                    
                    if agent:
                        # Assign task to agent
                        task_config['assigned_agent'] = agent.agent_id
                        task_config['status'] = 'assigned'
                        
                        # Execute task
                        asyncio.create_task(self._execute_task(task_config, agent))
                    else:
                        # No available agent, put back in queue
                        await self.task_queue.put(task_config)
                        await asyncio.sleep(0.1)  # Brief delay before retry
                        
                except asyncio.TimeoutError:
                    break
                except Exception as e:
                    logger.error(f"Error processing task queue: {e}")
    
    async def _execute_task(self, task_config: Dict[str, Any], agent: BaseAgent):
        """Execute a task with an agent"""
        try:
            # Update agent task count
            self.agent_pool[agent.agent_id]['current_tasks'] += 1
            self.agent_pool[agent.agent_id]['last_used'] = datetime.now()
            
            # Execute task with timeout
            result = await asyncio.wait_for(
                agent.process_task(task_config['task_data']),
                timeout=agent.capabilities.timeout_seconds
            )
            
            # Store result
            task_config['result'] = result
            task_config['status'] = 'completed'
            task_config['completed_at'] = datetime.now()
            
            # Update agent metrics
            agent.performance_metrics['tasks_completed'] += 1
            agent.performance_metrics['success_rate'] = (
                agent.performance_metrics['tasks_completed'] / 
                (agent.performance_metrics['tasks_completed'] + 1)
            )
            
        except asyncio.TimeoutError:
            task_config['status'] = 'timeout'
            task_config['error'] = 'Task execution timeout'
        except Exception as e:
            task_config['status'] = 'failed'
            task_config['error'] = str(e)
        finally:
            # Update agent task count
            self.agent_pool[agent.agent_id]['current_tasks'] -= 1
            
            # Move to completed tasks
            self.completed_tasks.append(task_config)
            if task_config['task_id'] in self.active_tasks:
                del self.active_tasks[task_config['task_id']]
    
    def _find_available_agent(self, required_role: Optional[AgentRole]) -> Optional[BaseAgent]:
        """Find an available agent for the task"""
        suitable_agents = []
        
        for agent_id, agent_info in self.agent_pool.items():
            agent = agent_info['agent']
            
            # Check role requirement
            if required_role and agent.role != required_role:
                continue
            
            # Check availability
            if agent_info['current_tasks'] >= agent_info['max_tasks']:
                continue
            
            suitable_agents.append((agent, agent_info['current_tasks']))
        
        if not suitable_agents:
            return None
        
        # Select agent with fewest current tasks (load balancing)
        suitable_agents.sort(key=lambda x: x[1])
        return suitable_agents[0][0]
```

### 4. Agent Role Switching System

#### Role Manager
```python
class AgentRoleManager:
    """Manages dynamic role switching for agents"""
    
    def __init__(self):
        self.role_switching_rules = {
            'high_error_rate': {
                'condition': lambda metrics: metrics.get('error_rate', 0) > 0.3,
                'action': 'switch_to_validation',
                'reason': 'High error rate detected, switching to validation role'
            },
            'low_confidence': {
                'condition': lambda metrics: metrics.get('average_confidence', 0) < 0.6,
                'action': 'switch_to_domain_expert',
                'reason': 'Low confidence output, requesting domain expertise'
            },
            'bottleneck_detected': {
                'condition': lambda metrics: metrics.get('queue_time', 0) > 60,
                'action': 'add_more_agents',
                'reason': 'Bottleneck detected, scaling up agent pool'
            }
        }
        
        self.persona_switching_matrix = {
            (AgentPersona.DATA_DRIVEN, AgentPersona.SKEPTICAL): {
                'trigger': 'validation_needed',
                'duration_minutes': 30
            },
            (AgentPersona.PEDAGOGY, AgentPersona.INTEGRATIVE): {
                'trigger': 'synthesis_phase',
                'duration_minutes': 45
            }
        }
    
    async def evaluate_agent_performance(self, agent: BaseAgent) -> List[str]:
        """Evaluate agent and recommend role changes"""
        recommendations = []
        
        for rule_name, rule_config in self.role_switching_rules.items():
            if rule_config['condition'](agent.performance_metrics):
                recommendations.append({
                    'rule': rule_name,
                    'action': rule_config['action'],
                    'reason': rule_config['reason']
                })
        
        return recommendations
    
    async def switch_agent_role(self, agent: BaseAgent, new_role: AgentRole, 
                              new_persona: Optional[AgentPersona] = None) -> bool:
        """Switch agent to a new role/persona"""
        try:
            # Save current state
            previous_role = agent.role
            previous_persona = agent.persona
            
            # Update agent configuration
            agent.role = new_role
            if new_persona:
                agent.persona = new_persona
            
            # Reinitialize agent with new role
            await self._reinitialize_agent(agent)
            
            # Log the change
            logger.info(f"Agent {agent.agent_id} switched from {previous_role}/{previous_persona} "
                       f"to {new_role}/{new_persona}")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to switch agent {agent.agent_id} role: {e}")
            return False
    
    async def _reinitialize_agent(self, agent: BaseAgent):
        """Reinitialize agent with new role configuration"""
        # Update capabilities based on new role
        if agent.role == AgentRole.VALIDATION_CRITIC:
            agent.capabilities.max_concurrent_tasks = 10
            agent.capabilities.confidence_threshold = 0.8
        elif agent.role == AgentRole.SYNTHESIS_ARCHITECT:
            agent.capabilities.max_concurrent_tasks = 2
            agent.capabilities.confidence_threshold = 0.7
        elif agent.role == AgentRole.EXTRACTION_SPECIALIST:
            agent.capabilities.max_concurrent_tasks = 5
            agent.capabilities.confidence_threshold = 0.6
        
        # Clear current tasks if any
        agent.current_tasks.clear()
```

### 5. System Performance Monitoring

#### Performance Monitor
```python
class SystemPerformanceMonitor:
    """Monitors system performance and agent health"""
    
    def __init__(self):
        self.metrics_collector = MetricsCollector()
        self.alert_thresholds = {
            'task_failure_rate': 0.1,  # 10%
            'average_task_time': 120,   # 2 minutes
            'agent_utilization': 0.9,   # 90%
            'memory_usage': 0.8,        # 80%
            'queue_length': 100
        }
    
    async def monitor_system_health(self) -> Dict[str, Any]:
        """Monitor overall system health"""
        metrics = await self.metrics_collector.collect_all_metrics()
        
        health_status = {
            'overall_status': 'healthy',
            'alerts': [],
            'recommendations': [],
            'metrics': metrics
        }
        
        # Check each metric against thresholds
        for metric_name, threshold in self.alert_thresholds.items():
            if metric_name in metrics:
                value = metrics[metric_name]
                
                if metric_name == 'task_failure_rate' and value > threshold:
                    health_status['alerts'].append(
                        f"High task failure rate: {value:.2%} > {threshold:.2%}"
                    )
                    health_status['recommendations'].append(
                        "Consider adding validation agents or reviewing task complexity"
                    )
                
                elif metric_name == 'average_task_time' and value > threshold:
                    health_status['alerts'].append(
                        f"Slow task processing: {value}s > {threshold}s"
                    )
                    health_status['recommendations'].append(
                        "Consider optimizing prompts or increasing agent capabilities"
                    )
                
                elif metric_name == 'agent_utilization' and value > threshold:
                    health_status['alerts'].append(
                        f"High agent utilization: {value:.2%} > {threshold:.2%}"
                    )
                    health_status['recommendations'].append(
                        "Scale up agent pool or optimize task distribution"
                    )
        
        # Determine overall status
        if health_status['alerts']:
            health_status['overall_status'] = 'degraded' if len(health_status['alerts']) < 3 else 'critical'
        
        return health_status
    
    async def generate_performance_report(self) -> Dict[str, Any]:
        """Generate detailed performance report"""
        metrics = await self.metrics_collector.collect_all_metrics()
        
        report = {
            'timestamp': datetime.now().isoformat(),
            'summary': {
                'total_tasks_processed': metrics.get('total_tasks', 0),
                'average_task_time': metrics.get('average_task_time', 0),
                'success_rate': metrics.get('success_rate', 0),
                'active_agents': metrics.get('active_agents', 0)
            },
            'agent_performance': metrics.get('agent_metrics', {}),
            'task_distribution': metrics.get('task_distribution', {}),
            'system_resources': metrics.get('system_resources', {}),
            'trends': await self._calculate_trends(metrics)
        }
        
        return report
```

## Implementation Strategy

### Phase 1: Core Agent Framework
1. Implement BaseAgent and specialized agent classes
2. Create agent registration and management system
3. Build basic task execution framework
4. Implement role-based task distribution

### Phase 2: Debate System
1. Implement DebateOrchestrator with structured protocols
2. Create contribution collection and consensus mechanisms
3. Build debate history and learning systems
4. Add debate quality assessment

### Phase 3: Pipeline Optimization
1. Implement TaskPipelineOrchestrator with load balancing
2. Add intelligent task scheduling and prioritization
3. Build agent performance monitoring
4. Implement automatic scaling mechanisms

### Phase 4: Advanced Features
1. Implement AgentRoleManager with dynamic switching
2. Add performance-based role optimization
3. Build system health monitoring and alerting
4. Create comprehensive analytics dashboard

## Performance Targets

| Metric | v.1 Current | v.2 Target | Improvement |
|--------|-------------|------------|-------------|
| Concurrent Tasks | 1 | 50+ | 50x |
| Agent Utilization | N/A | 85% | New |
| Debate Consensus Rate | N/A | 80% | New |
| Task Completion Time | Variable | < 60 sec | Consistent |
| System Scalability | Linear | Exponential | 10x+ |

## Conclusion

The orchestration system for v.2 provides:
- **Intelligent Collaboration**: Multi-agent debates improve quality through diverse perspectives
- **Dynamic Adaptation**: Role switching optimizes performance based on system needs
- **Scalable Architecture**: Parallel processing supports high-volume workloads
- **Quality Assurance**: Continuous monitoring and validation ensure reliable results
- **Flexibility**: Plugin-ready design supports future enhancements

This orchestration logic enables the SRO system to handle complex, large-scale knowledge extraction and synthesis tasks while maintaining high quality and reliability.
