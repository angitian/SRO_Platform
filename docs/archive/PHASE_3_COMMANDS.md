# Phase 3: Multi-Agent Orchestrator (Advanced AI Debate System) - Windsurf Commands

## ภาพรวม Phase 3
สร้าง multi-agent system ขั้นสูงด้วย AI Debate V3.0 architecture พร้อม intelligent request queue, TPM management, และ 429 error prevention

---

## 📋 รอบที่ 1: Intelligent Request Queue System

### คำสั่งที่ 3.1.1: สร้าง Global Request Queue
```
สร้างระบบจัดการ request queue แบบ centralized (อ้างอิงจาก AI_DEBATE_SYSTEM_ARCHITECTURE.md):

1. backend/core_system/agent_core/utils/request_queue.py:
- สร้าง RequestQueue singleton class ตาม AI_DEBATE_SYSTEM_ARCHITECTURE.md
- สร้าง sliding window TPM tracking (60-second windows)
- สร้าง priority-based scheduling (HIGH/MEDIUM/LOW)
- สร้าง circuit breaker pattern สำหรับ 429 prevention
- เพิ่อ thread-safe processing สำหรับ concurrent operations
- ใช้ Global Singleton Pattern จาก architecture

2. backend/core_system/agent_core/utils/tpm_tracker.py:
- สร้าง TPMTracker class ตาม AI_DEBATE_SYSTEM_ARCHITECTURE.md
- สร้าง real-time token usage monitoring
- เพิ่อ predictive throttling
- สร้าง usage trend analysis
- เพิ่อ automatic rate adjustment
- ตั้งค่า TPM target: 80% of 4M (3.2M tokens/minute)

3. backend/core_system/agent_core/utils/circuit_breaker.py:
- สร้าง CircuitBreaker class ตาม AI_DEBATE_SYSTEM_ARCHITECTURE.md
- สร้าง failure detection logic
- เพิ่อ automatic recovery mechanisms
- สร้าง health monitoring
- เพิ่อ fallback strategies

4. backend/core_system/agent_core/utils/priority_scheduler.py:
- สร้าง PriorityScheduler class ตาม AI_DEBATE_SYSTEM_ARCHITECTURE.md
- สร้าง intelligent task prioritization
- เพิ่อ dynamic priority adjustment
- สร้าง resource-aware scheduling
- เพิ่อ deadline management

📋 **อ้างอิงจาก**: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Request Queue System, TPM Management, Circuit Breaker
```

### คำสั่งที่ 3.1.2: สร้าง Queue Management System
```
สร้างระบบจัดการคิวขั้นสูง:

1. backend/core_system/agent_core/utils/queue_manager.py:
- สร้าง QueueManager class
- สร้าง queue overflow protection (max 100 requests)
- เพิ่ม queue monitoring และ analytics
- สร้าง dynamic queue sizing
- เพิ่ม queue performance optimization

2. backend/core_system/agent_core/utils/load_balancer.py:
- สร้าง LoadBalancer class
- สร้าง intelligent request distribution
- เพิ่อ resource utilization monitoring
- สร้าง adaptive load balancing
- เพิ่อ bottleneck detection

3. backend/core_system/agent_core/utils/metrics_collector.py:
- สร้าง MetricsCollector class
- สร้าง real-time performance metrics
- เพิ่อ queue efficiency tracking
- สร้าง resource usage analytics
- เพิ่อ performance trend analysis
```

### คำสั่งที่ 3.1.3: สร้าง Configuration Management
```
สร้างระบบจัดการค่าตั้งค่าสำหรับ request queue:

1. config/system.yaml:
- สร้าง centralized configuration
- กำหนด TPM target percentage (80% of 4M)
- ตั้งค่า sliding window parameters
- กำหนด circuit breaker thresholds
- สร้าง priority scheduling rules

2. backend/core_system/agent_core/config/queue_config.py:
- สร้าง QueueConfig class
- สร้าง dynamic configuration loading
- เพิ่อ environment-specific settings
- สร้าง configuration validation
- เพิ่อ hot-reload capabilities

3. backend/core_system/agent_core/config/parameter_optimizer.py:
- สร้าง ParameterOptimizer class
- สร้าง automatic parameter tuning
- เพิ่อ performance-based optimization
- สร้าง A/B testing framework
- เพิ่อ recommendation system
```

---

## 📋 รอบที่ 2: Advanced Agent System Implementation

### คำสั่งที่ 3.2.1: สร้าง Enhanced Base Agent
```
สร้าง base agent ที่รองรับ TPM awareness:

1. backend/core_system/agent_core/base_agent.py:
- สร้าง BaseAgent class พร้อม TPM awareness
- สร้าง agent lifecycle management
- เพิ่อ resource monitoring และ optimization
- สร้าง performance tracking
- เพิ่อ error recovery mechanisms

2. backend/core_system/agent_core/agent_capabilities.py:
- สร้าง AgentCapabilities class
- สร้าง capability definition system
- เพิ่อ dynamic capability adjustment
- สร้าง resource allocation
- เพิ่อ performance benchmarking

3. backend/core_system/agent_core/agent_factory.py:
- สร้าง AgentFactory class
- สร้าง dynamic agent creation
- เพิ่อ agent specialization
- สร้าง agent configuration
- เพิ่อ agent pool management
```

### คำสั่งที่ 3.2.2: สร้าง Specialized Debate Agents
```
สร้าง debate agents หลากหลายประเภท (อ้างอิงจาก ORCHESTRATION_LOGIC.md):

1. backend/core_system/agent_core/agents/debate_agents/:
- user_representative.py: User perspective agent
- ux_designer.py: UX design perspective agent
- system_architect.py: System architecture perspective agent
- business_analyst.py: Business analysis perspective agent
- quality_assurance.py: Quality assurance perspective agent
- devops_engineer.py: DevOps perspective agent

2. สำหรับแต่ละ agent:
- สร้าง perspective-specific prompt templates
- เพิ่อ domain knowledge integration
- สร้าง argument generation logic
- เพิ่อ evidence-based reasoning
- สร้าง collaboration protocols
- ใช้ AgentRole enum จาก ORCHESTRATION_LOGIC.md (EXTRACTION_SPECIALIST, DOMAIN_EXPERT, etc.)
- ใช้ AgentPersona enum (PEDAGOGY, DATA_DRIVEN, SKEPTICAL, etc.)

3. backend/core_system/agent_core/agents/debate_agents/debate_coordinator.py:
- สร้าง DebateCoordinator class ตาม ORCHESTRATION_LOGIC.md
- สร้าง agent communication protocols
- เพิ่อ debate flow management
- สร้าง consensus building mechanisms
- เพิ่อ conflict resolution
- ใช้ AgentCapability class สำหรับ constraints

📋 **อ้างอิงจาก**: ORCHESTRATION_LOGIC.md - Agent Types and Roles, Agent Persona, AgentCapability
```

### คำสั่งที่ 3.2.3: สร้าง Processing Agents
```
สร้าง processing agents สำหรับงานเฉพาะทาง:

1. backend/core_system/agent_core/agents/processing_agents/:
- sro_extractor_agent.py: SRO extraction specialist
- logic_processor_agent.py: Logic processing specialist
- probabilistic_filter_agent.py: Probabilistic filtering specialist
- scoring_engine_agent.py: Scoring and evaluation specialist
- validation_agent.py: Quality validation specialist

2. backend/core_system/agent_core/agents/processing_agents/processing_coordinator.py:
- สร้าง ProcessingCoordinator class
- สร้าง task distribution logic
- เพิ่อ result aggregation
- สร้าง quality control
- เพิ่อ performance optimization

3. Processing agent capabilities:
- สร้าง specialized algorithms
- เพิ่อ domain-specific knowledge
- สร้าง quality assurance protocols
- เพิ่อ performance monitoring
- สร้าง error handling
```

### คำสั่งที่ 3.2.4: สร้าง Management Agents
```
สร้าง management agents สำหรับระบบ:

1. backend/core_system/agent_core/agents/management_agents/:
- session_manager.py: Session and state management
- queue_manager.py: Queue and priority management
- performance_monitor.py: Performance monitoring agent
- circuit_breaker.py: Circuit breaker management
- resource_manager.py: Resource allocation agent

2. backend/core_system/agent_core/agents/management_agents/system_coordinator.py:
- สร้าง SystemCoordinator class
- สร้าง system-wide monitoring
- เพิ่อ resource optimization
- สร้าง load balancing
- เพิ่อ system health management

3. Management features:
- สร้าง real-time monitoring
- เพิ่อ predictive analytics
- สร้าง automated optimization
- เพิ่อ alert generation
- สร้าง system recovery
```

---

## 📋 รอบที่ 3: Enhanced Debate Engine

### คำสั่งที่ 3.3.1: สร้าง Recursive Debate Engine
```
สร้าง debate engine แบบ recursive:

1. backend/core_system/agent_core/debate_engine.py:
- สร้าง DebateEngine class
- สร้าง recursive session management
- เพิ่อ automatic analysis loops
- สร้าง context-aware response generation
- เพิ่อ goal evaluation mechanisms

2. backend/core_system/agent_core/debate_engine/debate_session.py:
- สร้าง DebateSession class
- สร้าง session state management
- เพิ่อ turn-based processing
- สร้าง context accumulation
- เพิ่อ session persistence

3. backend/core_system/agent_core/debate_engine/debate_flow.py:
- สร้าง DebateFlow class
- สร้าง debate flow control
- เพิ่อ dynamic agenda management
- สร้าง interruption handling
- เพิ่อ flow optimization
```

### คำสั่งที่ 3.3.2: สร้าง Multi-Agent Coordination
```
สร้างระบบประสานงาน multi-agent:

1. backend/core_system/agent_core/orchestrator.py:
- สร้าง MultiAgentOrchestrator class
- สร้าง agent communication protocols
- เพิ่อ task distribution logic
- สร้าง result aggregation
- เพิ่อ conflict resolution

2. backend/core_system/agent_core/coordination/agent_communicator.py:
- สร้าง AgentCommunicator class
- สร้าง message passing system
- เพิ่อ protocol negotiation
- สร้าง message routing
- เพิ่อ communication monitoring

3. backend/core_system/agent_core/coordination/consensus_builder.py:
- สร้าง ConsensusBuilder class
- สร้าง consensus algorithms
- เพิ่อ voting mechanisms
- สร้าง agreement detection
- เพิ่อ conflict mediation
```

### คำสั่งที่ 3.3.3: สร้าง Context Management System
```
สร้างระบบจัดการ context:

1. backend/core_system/agent_core/context_buffer.py:
- สร้าง ContextBuffer class
- สร้าง sliding window context management
- เพิ่อ context compression
- สร้าง relevance scoring
- เพิ่อ context optimization

2. backend/core_system/agent_core/context/context_manager.py:
- สร้าง ContextManager class
- สร้าง context lifecycle management
- เพิ่อ context versioning
- สร้าง context sharing
- เพิ่อ context cleanup

3. backend/core_system/agent_core/context/context_optimizer.py:
- สร้าง ContextOptimizer class
- สร้าง intelligent context pruning
- เพิ่อ semantic compression
- สร้าง token optimization
- เพิ่อ quality preservation
```

---

## 📋 รอบที่ 4: Advanced SRO Extractor

### คำสั่งที่ 3.4.1: สร้าง Enhanced SRO Extraction
```
สร้าง SRO extractor ขั้นสูง:

1. backend/core_system/agent_core/sro_extractor.py:
- สร้าง EnhancedSROExtractor class
- สร้าง multi-model support
- เพิ่อ ensemble extraction methods
- สร้าง confidence calibration
- เพิ่อ quality assurance

2. backend/core_system/agent_core/sro_extractor/ensemble_extractor.py:
- สร้าง EnsembleExtractor class
- สร้าง multiple model integration
- เพิ่อ result aggregation
- สร้าง conflict resolution
- เพิ่อ quality scoring

3. backend/core_system/agent_core/sro_extractor/domain_adapters.py:
- สร้าง domain-specific adapters
- สร้าง KRU domain adapter
- สร้าง Paper domain adapter
- เพิ่อ custom domain support
- สร้าง adapter registry
```

### คำสั่งที่ 3.4.2: สร้าง JSON Repair System
```
สร้างระบบซ่อมแซม JSON:

1. backend/core_system/agent_core/json_repair.py:
- สร้าง JSONRepairSystem class
- สร้าง pattern-based repair
- เพิ่อ semantic validation
- สร้าง fallback strategies
- เพิ่อ learning mechanisms

2. backend/core_system/agent_core/json_repair/repair_patterns.py:
- สร้าง RepairPatterns class
- สร้าง common error patterns
- เพิ่อ pattern matching
- สร้าง automated fixes
- เพิ่อ pattern learning

3. backend/core_system/agent_core/json_repair/validation_engine.py:
- สร้าง ValidationEngine class
- สร้าง schema validation
- เพิ่อ semantic validation
- สร้าง consistency checking
- เพิ่อ error reporting
```

### คำสั่งที่ 3.4.3: สร้าง Confidence Scoring System
```
สร้างระบบให้คะแนนความมั่นใจ:

1. backend/core_system/agent_core/confidence_scorer.py:
- สร้าง ConfidenceScorer class
- สร้าง multi-factor scoring
- เพิ่อ ensemble scoring methods
- สร้าง calibration algorithms
- เพิ่อ uncertainty quantification

2. backend/core_system/agent_core/confidence/scoring_factors.py:
- สร้าง ScoringFactors class
- สร้าง evidence strength scoring
- เพิ่อ source reliability scoring
- สร้าง consistency scoring
- เพิ่อ contextual scoring

3. backend/core_system/agent_core/confidence/calibration_engine.py:
- สร้าง CalibrationEngine class
- สร้าง confidence calibration
- เพิ่อ bias correction
- สร้าง performance tracking
- เพิ่อ adaptive tuning
```

---

## 📋 รอบที่ 5: Performance Monitor & Risk Analysis

### คำสั่งที่ 3.5.1: สร้าง Performance Monitor สำหรับ PostgreSQL
```
สร้างระบบ monitoring ขั้นสูงพร้อม PostgreSQL integration:

1. backend/core_system/agent_core/performance_monitor.py:
- สร้าง PerformanceMonitor class พร้อม PostgreSQL metrics
- สร้าง real-time metrics collection จาก PostgreSQL
- เพิ่อ PostgreSQL performance trend analysis
- สร้าง PostgreSQL query anomaly detection
- เพิ่อ PostgreSQL performance predictive analytics

2. backend/core_system/agent_core/monitoring/metrics_dashboard.py:
- สร้าง MetricsDashboard class พร้อม PostgreSQL data
- สร้าง real-time dashboard data จาก PostgreSQL
- เพิ่อ PostgreSQL interactive visualizations
- สร้าง PostgreSQL custom metrics
- เพิ่อ PostgreSQL alert configurations

3. backend/core_system/agent_core/monitoring/performance_analyzer.py:
- สร้าง PerformanceAnalyzer class สำหรับ PostgreSQL
- สร้าง PostgreSQL bottleneck detection
- เพิ่อ PostgreSQL optimization recommendations
- สร้าง PostgreSQL capacity planning
- เพิ่อ PostgreSQL performance forecasting

4. PostgreSQL monitoring integration:
- สร้าง PostgreSQL pg_stat_statements monitoring
- เพิ่อ PostgreSQL connection pool monitoring
- สร้าง PostgreSQL lock detection
- เพิ่อ PostgreSQL slow query tracking
```

### คำสั่งที่ 3.5.2: สร้าง Risk Analysis System
```
สร้างระบบวิเคราะห์ความเสี่ยง:

1. backend/core_system/agent_core/risk_analyzer.py:
- สร้าง RiskAnalyzer class
- สร้าง 429 risk prediction
- เพิ่อ multi-factor risk assessment
- สร้าง risk mitigation strategies
- เพิ่อ risk reporting

2. backend/core_system/agent_core/risk/risk_factors.py:
- สร้าง RiskFactors class
- สร้าง usage risk analysis (40% weight)
- เพิ่อ peak pattern analysis (30% weight)
- สร้าง error rate analysis (20% weight)
- เพิ่อ trend analysis (10% weight)

3. backend/core_system/agent_core/risk/mitigation_engine.py:
- สร้าง MitigationEngine class
- สร้าง automatic mitigation
- เพิ่อ preventive measures
- สร้าง recovery strategies
- เพิ่อ risk learning
```

### คำสั่งที่ 3.5.3: สร้าง Alert System
```
สร้างระบบแจ้งเตือน:

1. backend/core_system/agent_core/alert_system.py:
- สร้าง AlertSystem class
- สร้าง multi-channel alerting
- เพิ่อ alert prioritization
- สร้าง alert escalation
- เพิ่อ alert analytics

2. backend/core_system/agent_core/alerts/alert_manager.py:
- สร้าง AlertManager class
- สร้าง alert routing
- เพิ่อ alert aggregation
- สร้าง alert suppression
- เพิ่อ alert history

3. backend/core_system/agent_core/alerts/notification_engine.py:
- สร้าง NotificationEngine class
- สร้าง multi-format notifications
- เพิ่อ delivery tracking
- สร้าง notification templates
- เพิ่อ user preferences
```

---

## 📋 รอบที่ 6: Error 429 Prevention & Management

### คำสั่งที่ 3.6.1: สร้าง Multi-Layer Protection
```
สร้างระบบป้องกัน 429 หลายชั้น:

1. backend/core_system/agent_core/protection/layer1_protection.py:
- สร้าง Layer1Protection class
- สร้าง sliding window algorithm
- เพิ่อ priority throttling
- สร้าง queue size limits
- เพิ่อ real-time monitoring

2. backend/core_system/agent_core/protection/layer2_protection.py:
- สร้าง Layer2Protection class
- สร้าง exponential backoff
- เพิ่อ jitter addition
- สร้าง retry limits
- เพิ่อ graceful degradation

3. backend/core_system/agent_core/protection/layer3_protection.py:
- สร้าง Layer3Protection class
- สร้าง dynamic parameter adjustment
- เพิ่อ real-time threshold tuning
- สร้าง emergency mode activation
- เพิ่อ system-wide coordination
```

### คำสั่งที่ 3.6.2: สร้าง Recovery Strategies
```
สร้างกลยุทธ์การกู้คืน:

1. backend/core_system/agent_core/recovery/recovery_manager.py:
- สร้าง RecoveryManager class
- สร้าง immediate recovery strategies
- เพิ่อ short-term recovery
- สร้าง medium-term recovery
- เพิ่อ long-term recovery

2. backend/core_system/agent_core/recovery/fallback_system.py:
- สร้าง FallbackSystem class
- สร้าง model fallback mechanisms
- เพิ่อ service fallback
- สร้าง data fallback
- เพิ่อ functionality degradation

3. backend/core_system/agent_core/recovery/resilience_engine.py:
- สร้าง ResilienceEngine class
- สร้าง system resilience metrics
- เพิ่อ resilience testing
- สร้าง resilience improvement
- เพิ่อ resilience reporting
```

---

## 📋 รอบที่ 7: Token Management Strategy

### คำสั่งที่ 3.7.1: สร้าง Context Optimization
```
สร้างระบบจัดการ context:

1. backend/core_system/agent_core/token/context_manager.py:
- สร้าง ContextManager class
- สร้าง sliding window context (last 5 messages)
- เพิ่อ content truncation (1,500 characters)
- สร้าง intelligent summarization
- เพิ่อ priority-based content

2. backend/core_system/agent_core/token/compression_engine.py:
- สร้าง CompressionEngine class
- สร้าง semantic compression
- เพิ่อ lossless compression
- สร้าง adaptive compression
- เพิ่อ quality preservation

3. backend/core_system/agent_core/token/summarization_engine.py:
- สร้าง SummarizationEngine class
- สร้าง intelligent summarization
- เพิ่อ context preservation
- สร้าง key information retention
- เพิ่อ summary quality scoring
```

### คำสั่งที่ 3.7.2: สร้าง Request Optimization
```
สร้างระบบ优化 requests:

1. backend/core_system/agent_core/token/request_optimizer.py:
- สร้าง RequestOptimizer class
- สร้าง batch processing
- เพิ่อ intelligent caching
- สร้าง request compression
- เพิ่อ selective processing

2. backend/core_system/agent_core/token/cache_manager.py:
- สร้าง CacheManager class
- สร้าง multi-level caching
- เพิ่อ cache invalidation
- สร้าง cache warming
- เพิ่อ cache analytics

3. backend/core_system/agent_core/token/efficiency_analyzer.py:
- สร้าง EfficiencyAnalyzer class
- สร้าง token efficiency metrics
- เพิ่อ cost optimization
- สร้าง performance analysis
- เพิ่อ improvement recommendations
```

---

## 📋 รอบที่ 8: Integration & Testing

### คำสั่งที่ 3.8.1: สร้าง API Integration
```
เชื่อมต่อ multi-agent system กับ API:

1. backend/app/api/v1/agents.py:
- สร้าง agent management endpoints
- GET /agents: List available agents
- POST /agents/{agent_id}/activate: Activate agent
- GET /agents/{agent_id}/status: Get agent status
- POST /agents/{agent_id}/configure: Configure agent

2. backend/app/api/v1/debate.py:
- สร้าง debate management endpoints
- POST /debate/start: Start new debate
- GET /debate/{debate_id}/status: Get debate status
- POST /debate/{debate_id}/contribute: Add contribution
- GET /debate/{debate_id}/results: Get debate results

3. backend/app/api/v1/monitoring.py:
- สร้าง monitoring endpoints
- GET /monitoring/metrics: Get system metrics
- GET /monitoring/risks: Get risk analysis
- GET /monitoring/alerts: Get active alerts
- POST /monitoring/acknowledge: Acknowledge alerts
```

### คำสั่งที่ 3.8.2: สร้าง Agent Services สำหรับ PostgreSQL
```
สร้าง services สำหรับ multi-agent system พร้อม PostgreSQL:

1. backend/app/services/agent_service.py:
- สร้าง AgentService class พร้อม PostgreSQL storage
- สร้าง agent lifecycle management ใน PostgreSQL
- เพิ่อ agent coordination พร้อม PostgreSQL transactions
- สร้าง agent monitoring จาก PostgreSQL
- เพิ่อ agent troubleshooting พร้อม PostgreSQL logs

2. backend/app/services/debate_service.py:
- สร้าง DebateService class พร้อม PostgreSQL persistence
- สร้าง debate orchestration ด้วย PostgreSQL queues
- เพิ่อ debate monitoring จาก PostgreSQL
- สร้าง result aggregation ใน PostgreSQL
- เพิ่อ debate analytics จาก PostgreSQL data

3. backend/app/services/monitoring_service.py:
- สร้าง MonitoringService class สำหรับ PostgreSQL
- สร้าง metrics collection จาก PostgreSQL
- เพิ่อ risk analysis ด้วย PostgreSQL analytics
- สร้าง alert management ใน PostgreSQL
- เพิ่อ performance optimization สำหรับ PostgreSQL

4. PostgreSQL service optimization:
- สร้าง PostgreSQL connection pooling สำหรับ services
- เพิ่อ PostgreSQL transaction management
- สร้าง PostgreSQL query optimization สำหรับ services
- เพิ่อ PostgreSQL backup และ recovery สำหรับ services
```

### คำสั่งที่ 3.8.3: สร้าง Comprehensive Testing
```
สร้างการทดสอบสำหรับ multi-agent system:

1. backend/tests/test_agents/:
- test_base_agent.py: ทดสอบ base agent functionality
- test_debate_agents.py: ทดสอบ debate agents
- test_processing_agents.py: ทดสอบ processing agents
- test_management_agents.py: ทดสอบ management agents

2. backend/tests/test_debate_system/:
- test_debate_engine.py: ทดสอบ debate engine
- test_orchestrator.py: ทดสอบ multi-agent orchestration
- test_consensus.py: ทดสอบ consensus building
- test_coordination.py: ทดสอบ agent coordination

3. backend/tests/test_request_queue/:
- test_request_queue.py: ทดสอบ request queue
- test_tpm_tracker.py: ทดสอบ TPM tracking
- test_circuit_breaker.py: ทดสอบ circuit breaker
- test_priority_scheduler.py: ทดสอบ priority scheduling

4. backend/tests/test_performance/:
- test_performance_monitor.py: ทดสอบ performance monitoring
- test_risk_analyzer.py: ทดสอบ risk analysis
- test_429_prevention.py: ทดสอบ 429 prevention
- test_token_management.py: ทดสอบ token management

5. Integration tests:
- test_full_debate_workflow.py: ทดสอบ debate workflow แบบ end-to-end
- test_multi_agent_scalability.py: ทดสอบ scalability
- test_error_recovery.py: ทดสอบ error recovery
- test_performance_under_load.py: ทดสอบ performance under load
```

---

## ✅ เงื่อนไขการสำเร็จ Phase 3

### Technical Requirements:
- [x] Intelligent request queue พร้อม TPM management สมบูรณ์
- [x] Multi-agent system รองรับ 10+ agents พร้อม coordination
- [x] Debate engine พร้อม recursive analysis และ consensus building
- [x] 429 error prevention พร้อม multi-layer protection
- [x] Performance monitoring พร้อม real-time analytics

### Performance Requirements:
- [x] TPM utilization ≤ 80% of 4M limit
- [x] Request success rate ≥ 95%
- [x] Average response time ≤ 10 seconds
- [x] Circuit breaker trips < 1% of requests
- [x] Concurrent debate sessions ≥ 10

### Quality Requirements:
- [x] Debate coherence score ≥ 8/10
- [x] Agent coordination success rate ≥ 95%
- [x] Risk prediction accuracy ≥ 90%
- [x] Token optimization efficiency ≥ 30%
- [x] Error recovery success rate ≥ 98%

### Scalability Requirements:
- [x] Support 50+ concurrent tasks
- [x] Agent pool scaling to 20+ agents
- [x] Queue processing 100+ requests/minute
- [x] Memory usage < 4GB under normal load
- [x] CPU utilization < 80% under peak load

### Integration Requirements:
- [x] API endpoints สำหรับ agent management สมบูรณ์
- [x] Real-time monitoring dashboard ทำงานได้
- [x] Alert system พร้อม multi-channel notifications
- [x] Comprehensive error handling และ logging
- [x] Performance analytics พร้อม actionable insights

---

## 🚀 การเตรียมพร้อมสำหรับ Phase 4

### สิ่งที่ต้องเตรียม:
1. Frontend architecture foundation
2. Real-time WebSocket connections
3. Dashboard UI components
4. Visualization libraries integration

### Dependencies สำหรับ Phase 4:
- Multi-agent system ต้อง stable และ optimized
- Request queue ต้อง handle high load
- Performance monitoring ต้อง comprehensive
- API endpoints ต้อง support real-time updates

---

**Phase 3 Duration: 4-5 weeks | Priority: HIGH | Success Rate Target: 95%**
