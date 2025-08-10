# AiCan Workflow Error Handling Guide

## Table of Contents

1. [Overview](#overview)
2. [Error Categories](#error-categories)
3. [Error Handling Patterns](#error-handling-patterns)
4. [Recovery Strategies](#recovery-strategies)
5. [Circuit Breaker Implementation](#circuit-breaker-implementation)
6. [Distributed System Challenges](#distributed-system-challenges)
7. [Monitoring and Alerting](#monitoring-and-alerting)
8. [Best Practices](#best-practices)

## Overview

This guide provides comprehensive error handling strategies for the AiCan Workflow system, ensuring robust operation in production environments. Following these patterns will help achieve the target 95% error recovery rate and 99.9% uptime.

## Error Categories

### 1. Agent-Level Errors

#### Agent Initialization Failures
```python
class AgentInitializationError(Exception):
    """Raised when an agent fails to initialize properly"""
    
    def __init__(self, agent_type: str, reason: str, recovery_hint: str = ""):
        self.agent_type = agent_type
        self.reason = reason
        self.recovery_hint = recovery_hint
        super().__init__(f"Agent {agent_type} initialization failed: {reason}")

# Usage example
async def initialize_agent_with_recovery(agent_type: str, max_retries: int = 3):
    """Initialize agent with automatic recovery"""
    for attempt in range(max_retries):
        try:
            agent = create_agent(agent_type)
            await agent.initialize()
            return agent
        except AgentInitializationError as e:
            logger.error(f"Attempt {attempt + 1} failed: {e}")
            if attempt < max_retries - 1:
                await asyncio.sleep(2 ** attempt)  # Exponential backoff
            else:
                # Fallback to basic agent
                logger.warning(f"Using fallback agent for {agent_type}")
                return create_fallback_agent(agent_type)
```

#### Agent Execution Errors
```python
class AgentExecutionError(Exception):
    """Raised when an agent fails during task execution"""
    
    def __init__(self, agent_id: str, task_id: str, error_type: str):
        self.agent_id = agent_id
        self.task_id = task_id
        self.error_type = error_type
        self.timestamp = datetime.now()

# Recovery pattern
async def execute_with_fallback(agent: BaseAgent, task: Task) -> Dict[str, Any]:
    """Execute task with fallback mechanisms"""
    try:
        return await agent.execute(task)
    except AgentExecutionError as e:
        # Log error with context
        logger.error(f"Agent {e.agent_id} failed on task {e.task_id}: {e.error_type}")
        
        # Try alternative agent
        alternative_agent = await find_alternative_agent(agent, task)
        if alternative_agent:
            return await alternative_agent.execute(task)
        
        # Decompose task and retry
        subtasks = await decompose_task(task)
        results = []
        for subtask in subtasks:
            result = await execute_with_simpler_agent(subtask)
            results.append(result)
        return synthesize_results(results)
```

### 2. Communication Errors

#### Protocol Negotiation Failures
```python
class ProtocolNegotiationError(Exception):
    """Raised when agents cannot agree on communication protocol"""

async def negotiate_protocol_with_fallback(agent_a: BaseAgent, agent_b: BaseAgent):
    """Negotiate protocol with multiple fallback options"""
    protocols = ["mcp", "acp", "anp", "a2a", "http_rest"]  # Ordered by preference
    
    for protocol in protocols:
        try:
            if await can_use_protocol(agent_a, protocol) and \
               await can_use_protocol(agent_b, protocol):
                return await establish_protocol(agent_a, agent_b, protocol)
        except ProtocolNegotiationError:
            continue
    
    # Ultimate fallback: JSON over HTTP
    return JSONHTTPProtocol()
```

#### Network Failures
```python
class NetworkError(Exception):
    """Network-related errors with retry logic"""

async def resilient_network_call(
    func: Callable,
    *args,
    max_retries: int = 5,
    timeout: float = 30.0,
    **kwargs
):
    """Make network calls with automatic retry and timeout"""
    retry_delays = [1, 2, 4, 8, 16]  # Exponential backoff
    
    for attempt in range(max_retries):
        try:
            return await asyncio.wait_for(
                func(*args, **kwargs),
                timeout=timeout
            )
        except asyncio.TimeoutError:
            logger.warning(f"Timeout on attempt {attempt + 1}")
        except NetworkError as e:
            logger.warning(f"Network error on attempt {attempt + 1}: {e}")
        
        if attempt < max_retries - 1:
            await asyncio.sleep(retry_delays[attempt])
    
    raise NetworkError(f"Failed after {max_retries} attempts")
```

### 3. State Management Errors

#### State Consistency Errors
```python
class StateConsistencyError(Exception):
    """Raised when state becomes inconsistent"""

class StateManager:
    def __init__(self):
        self.state_versions = {}
        self.state_history = deque(maxlen=100)
    
    async def update_state_with_validation(
        self,
        state_id: str,
        updates: Dict[str, Any]
    ) -> AiCanAgentState:
        """Update state with consistency validation"""
        # Create backup
        current_state = await self.get_state(state_id)
        self.state_history.append((state_id, current_state, datetime.now()))
        
        try:
            # Apply updates
            new_state = apply_updates(current_state, updates)
            
            # Validate consistency
            if not await self.validate_state(new_state):
                raise StateConsistencyError("State validation failed")
            
            # Persist
            await self.persist_state(state_id, new_state)
            return new_state
            
        except Exception as e:
            # Rollback
            logger.error(f"State update failed, rolling back: {e}")
            await self.rollback_state(state_id, current_state)
            raise
    
    async def validate_state(self, state: AiCanAgentState) -> bool:
        """Validate state consistency"""
        validations = [
            self._validate_task_order(state),
            self._validate_agent_assignments(state),
            self._validate_resource_allocation(state),
            self._validate_workflow_integrity(state)
        ]
        return all(await asyncio.gather(*validations))
```

### 4. Resource Errors

#### Resource Exhaustion
```python
class ResourceExhaustedError(Exception):
    """Raised when system resources are exhausted"""

class ResourceManager:
    def __init__(self):
        self.resource_limits = {
            "memory_mb": 8192,
            "cpu_cores": 4,
            "concurrent_agents": 50,
            "api_calls_per_minute": 1000
        }
        self.current_usage = defaultdict(float)
    
    async def allocate_resources_with_queuing(
        self,
        resource_type: str,
        amount: float,
        priority: int = 5
    ):
        """Allocate resources with queuing for overload"""
        if self.can_allocate(resource_type, amount):
            self.current_usage[resource_type] += amount
            return ResourceAllocation(resource_type, amount)
        
        # Queue the request
        return await self.queue_resource_request(
            resource_type, amount, priority
        )
    
    async def handle_resource_pressure(self):
        """Handle high resource pressure"""
        if self.get_resource_pressure() > 0.8:
            # Scale down non-critical operations
            await self.scale_down_operations()
            
            # Notify monitoring
            await self.alert_high_pressure()
            
            # Consider horizontal scaling
            if await self.can_scale_horizontally():
                await self.trigger_horizontal_scaling()
```

## Error Handling Patterns

### 1. Retry with Exponential Backoff
```python
async def retry_with_backoff(
    func: Callable,
    max_attempts: int = 5,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
    exponential_base: float = 2.0,
    jitter: bool = True
):
    """Generic retry with exponential backoff"""
    attempt = 0
    
    while attempt < max_attempts:
        try:
            return await func()
        except Exception as e:
            attempt += 1
            
            if attempt >= max_attempts:
                raise
            
            # Calculate delay
            delay = min(base_delay * (exponential_base ** (attempt - 1)), max_delay)
            
            # Add jitter to prevent thundering herd
            if jitter:
                delay *= (0.5 + random.random())
            
            logger.warning(f"Attempt {attempt} failed, retrying in {delay:.1f}s: {e}")
            await asyncio.sleep(delay)
```

### 2. Circuit Breaker Pattern
```python
class CircuitBreaker:
    """Circuit breaker for preventing cascading failures"""
    
    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: float = 60.0,
        expected_exception: Type[Exception] = Exception
    ):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.expected_exception = expected_exception
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "closed"  # closed, open, half-open
    
    async def call(self, func: Callable, *args, **kwargs):
        """Execute function with circuit breaker protection"""
        if self.state == "open":
            if self._should_attempt_reset():
                self.state = "half-open"
            else:
                raise CircuitOpenError("Circuit breaker is open")
        
        try:
            result = await func(*args, **kwargs)
            self._on_success()
            return result
        except self.expected_exception as e:
            self._on_failure()
            raise
    
    def _should_attempt_reset(self) -> bool:
        """Check if circuit should attempt reset"""
        return (
            self.last_failure_time and
            datetime.now().timestamp() - self.last_failure_time > self.recovery_timeout
        )
    
    def _on_success(self):
        """Handle successful call"""
        self.failure_count = 0
        self.state = "closed"
    
    def _on_failure(self):
        """Handle failed call"""
        self.failure_count += 1
        self.last_failure_time = datetime.now().timestamp()
        
        if self.failure_count >= self.failure_threshold:
            self.state = "open"
            logger.error(f"Circuit breaker opened after {self.failure_count} failures")
```

### 3. Bulkhead Pattern
```python
class Bulkhead:
    """Isolate resources to prevent total system failure"""
    
    def __init__(self, max_concurrent: int = 10):
        self.semaphore = asyncio.Semaphore(max_concurrent)
        self.active_calls = 0
        self.rejected_calls = 0
    
    async def execute(self, func: Callable, *args, **kwargs):
        """Execute with bulkhead protection"""
        try:
            await self.semaphore.acquire()
            self.active_calls += 1
            
            return await func(*args, **kwargs)
        except asyncio.TimeoutError:
            self.rejected_calls += 1
            raise BulkheadRejectedError("Bulkhead at capacity")
        finally:
            self.active_calls -= 1
            self.semaphore.release()
```

## Recovery Strategies

### 1. Graceful Degradation
```python
class GracefulDegradation:
    """Provide reduced functionality during failures"""
    
    def __init__(self):
        self.feature_flags = {
            "advanced_analysis": True,
            "ml_predictions": True,
            "real_time_updates": True,
            "collaborative_features": True
        }
        self.degradation_levels = ["full", "reduced", "minimal", "emergency"]
        self.current_level = "full"
    
    async def adjust_functionality(self, system_health: float):
        """Adjust functionality based on system health"""
        if system_health > 0.9:
            self.current_level = "full"
            self._enable_all_features()
        elif system_health > 0.7:
            self.current_level = "reduced"
            self.feature_flags["real_time_updates"] = False
        elif system_health > 0.5:
            self.current_level = "minimal"
            self.feature_flags["ml_predictions"] = False
            self.feature_flags["collaborative_features"] = False
        else:
            self.current_level = "emergency"
            self._enable_only_core_features()
```

### 2. Compensating Transactions
```python
class CompensatingTransaction:
    """Undo operations when workflow fails"""
    
    def __init__(self):
        self.completed_steps = []
        self.compensation_map = {}
    
    async def execute_with_compensation(self, workflow: List[WorkflowStep]):
        """Execute workflow with automatic compensation on failure"""
        try:
            for step in workflow:
                result = await step.execute()
                self.completed_steps.append(step)
                
                # Register compensation
                if hasattr(step, 'compensate'):
                    self.compensation_map[step.id] = step.compensate
                
            return "success"
            
        except Exception as e:
            logger.error(f"Workflow failed at step {len(self.completed_steps)}: {e}")
            
            # Execute compensations in reverse order
            for step in reversed(self.completed_steps):
                if step.id in self.compensation_map:
                    try:
                        await self.compensation_map[step.id]()
                        logger.info(f"Compensated step {step.id}")
                    except Exception as comp_error:
                        logger.error(f"Compensation failed for {step.id}: {comp_error}")
            
            raise WorkflowFailedError(f"Workflow failed and compensated: {e}")
```

## Circuit Breaker Implementation

### Complete Circuit Breaker System
```python
class EnhancedCircuitBreaker:
    """Production-ready circuit breaker with monitoring"""
    
    def __init__(
        self,
        name: str,
        failure_threshold: int = 5,
        success_threshold: int = 3,
        timeout: float = 60.0,
        half_open_max_calls: int = 3
    ):
        self.name = name
        self.failure_threshold = failure_threshold
        self.success_threshold = success_threshold
        self.timeout = timeout
        self.half_open_max_calls = half_open_max_calls
        
        self.state = "closed"
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time = None
        self.half_open_calls = 0
        
        # Metrics
        self.metrics = {
            "total_calls": 0,
            "successful_calls": 0,
            "failed_calls": 0,
            "rejected_calls": 0,
            "state_changes": []
        }
    
    async def call(self, func: Callable, *args, **kwargs):
        """Execute with circuit breaker protection"""
        self.metrics["total_calls"] += 1
        
        # Check state
        if self.state == "open":
            if self._should_transition_to_half_open():
                self._transition_to_half_open()
            else:
                self.metrics["rejected_calls"] += 1
                raise CircuitOpenError(
                    f"Circuit {self.name} is open. "
                    f"Retry after {self._time_until_retry():.1f}s"
                )
        
        if self.state == "half-open" and self.half_open_calls >= self.half_open_max_calls:
            self.metrics["rejected_calls"] += 1
            raise CircuitOpenError(f"Circuit {self.name} half-open limit reached")
        
        # Execute function
        try:
            if self.state == "half-open":
                self.half_open_calls += 1
            
            result = await func(*args, **kwargs)
            self._record_success()
            return result
            
        except Exception as e:
            self._record_failure()
            raise
    
    def _record_success(self):
        """Record successful call"""
        self.metrics["successful_calls"] += 1
        self.success_count += 1
        self.failure_count = 0
        
        if self.state == "half-open" and self.success_count >= self.success_threshold:
            self._transition_to_closed()
    
    def _record_failure(self):
        """Record failed call"""
        self.metrics["failed_calls"] += 1
        self.failure_count += 1
        self.success_count = 0
        self.last_failure_time = datetime.now()
        
        if self.failure_count >= self.failure_threshold:
            self._transition_to_open()
    
    def _transition_to_open(self):
        """Transition to open state"""
        self.state = "open"
        self.metrics["state_changes"].append({
            "from": "closed",
            "to": "open",
            "timestamp": datetime.now().isoformat(),
            "reason": f"Failure threshold ({self.failure_threshold}) exceeded"
        })
        logger.warning(f"Circuit {self.name} opened")
    
    def _transition_to_half_open(self):
        """Transition to half-open state"""
        self.state = "half-open"
        self.half_open_calls = 0
        self.failure_count = 0
        self.success_count = 0
        self.metrics["state_changes"].append({
            "from": "open",
            "to": "half-open",
            "timestamp": datetime.now().isoformat()
        })
        logger.info(f"Circuit {self.name} half-open")
    
    def _transition_to_closed(self):
        """Transition to closed state"""
        previous_state = self.state
        self.state = "closed"
        self.failure_count = 0
        self.success_count = 0
        self.metrics["state_changes"].append({
            "from": previous_state,
            "to": "closed",
            "timestamp": datetime.now().isoformat()
        })
        logger.info(f"Circuit {self.name} closed")
```

## Distributed System Challenges

### 1. Network Partitions
```python
class PartitionHandler:
    """Handle network partitions in distributed systems"""
    
    async def handle_partition(self, partition_info: Dict[str, Any]):
        """Handle detected network partition"""
        affected_nodes = partition_info["affected_nodes"]
        
        # 1. Identify critical services
        critical_services = await self.identify_critical_services(affected_nodes)
        
        # 2. Reroute traffic
        for service in critical_services:
            await self.reroute_traffic(service)
        
        # 3. Activate local fallbacks
        await self.activate_local_fallbacks(affected_nodes)
        
        # 4. Queue operations for later
        await self.queue_operations_for_partition(affected_nodes)
        
        # 5. Monitor for partition healing
        asyncio.create_task(self.monitor_partition_healing(partition_info))
```

### 2. Consensus Failures
```python
class ConsensusManager:
    """Manage consensus in distributed agent systems"""
    
    async def achieve_consensus_with_fallback(
        self,
        agents: List[BaseAgent],
        proposal: Dict[str, Any],
        timeout: float = 5.0
    ):
        """Achieve consensus with fallback mechanisms"""
        try:
            # Try Raft consensus
            return await self.raft_consensus(agents, proposal, timeout)
        except ConsensusTimeoutError:
            logger.warning("Raft consensus failed, trying Byzantine fault tolerance")
            
            try:
                # Fallback to Byzantine fault tolerant consensus
                return await self.byzantine_consensus(agents, proposal, timeout * 2)
            except ConsensusTimeoutError:
                logger.error("Byzantine consensus failed, using leader election")
                
                # Ultimate fallback: leader election
                leader = await self.elect_leader(agents)
                return await leader.decide(proposal)
```

### 3. Split-Brain Resolution
```python
class SplitBrainResolver:
    """Resolve split-brain scenarios"""
    
    async def resolve_split_brain(self, clusters: List[AgentCluster]):
        """Resolve split-brain between multiple clusters"""
        # 1. Identify authoritative cluster
        authoritative = await self.identify_authoritative_cluster(clusters)
        
        # 2. Fence non-authoritative clusters
        for cluster in clusters:
            if cluster != authoritative:
                await self.fence_cluster(cluster)
        
        # 3. Merge states carefully
        merged_state = await self.merge_cluster_states(clusters, authoritative)
        
        # 4. Propagate merged state
        await self.propagate_state(merged_state, clusters)
        
        # 5. Resume operations
        await self.resume_operations(clusters)
```

## Monitoring and Alerting

### 1. Error Metrics Collection
```python
class ErrorMetricsCollector:
    """Collect and analyze error metrics"""
    
    def __init__(self):
        self.metrics = defaultdict(lambda: defaultdict(int))
        self.error_patterns = []
        self.alert_thresholds = {
            "error_rate": 0.05,  # 5% error rate
            "error_spike": 3.0,  # 3x normal rate
            "circuit_breaker_opens": 5  # 5 opens per hour
        }
    
    async def collect_error(self, error: Exception, context: Dict[str, Any]):
        """Collect error with context"""
        error_type = type(error).__name__
        
        # Update metrics
        self.metrics["errors"][error_type] += 1
        self.metrics["errors"]["total"] += 1
        
        # Pattern detection
        pattern = await self.detect_error_pattern(error, context)
        if pattern:
            self.error_patterns.append(pattern)
        
        # Check alert conditions
        await self.check_alert_conditions()
    
    async def check_alert_conditions(self):
        """Check if alerts should be triggered"""
        # Calculate error rate
        error_rate = self.calculate_error_rate()
        if error_rate > self.alert_thresholds["error_rate"]:
            await self.trigger_alert("high_error_rate", {
                "rate": error_rate,
                "threshold": self.alert_thresholds["error_rate"]
            })
        
        # Check for error spikes
        if self.detect_error_spike():
            await self.trigger_alert("error_spike", {
                "current_rate": self.get_current_error_rate(),
                "baseline": self.get_baseline_error_rate()
            })
```

### 2. Health Checks
```python
class HealthChecker:
    """Comprehensive health checking system"""
    
    async def perform_health_check(self) -> Dict[str, Any]:
        """Perform complete system health check"""
        checks = {
            "agents": self.check_agent_health(),
            "orchestrator": self.check_orchestrator_health(),
            "state_store": self.check_state_store_health(),
            "network": self.check_network_health(),
            "resources": self.check_resource_health()
        }
        
        results = await asyncio.gather(*checks.values(), return_exceptions=True)
        
        health_status = {
            name: result if not isinstance(result, Exception) else {
                "status": "error",
                "error": str(result)
            }
            for name, result in zip(checks.keys(), results)
        }
        
        # Calculate overall health score
        health_score = self.calculate_health_score(health_status)
        
        return {
            "timestamp": datetime.now().isoformat(),
            "health_score": health_score,
            "status": self.get_status_from_score(health_score),
            "checks": health_status
        }
```

## Best Practices

### 1. Error Logging
```python
# Structured error logging
logger.error(
    "Agent execution failed",
    extra={
        "agent_id": agent.id,
        "agent_type": agent.type,
        "task_id": task.id,
        "error_type": type(e).__name__,
        "error_message": str(e),
        "traceback": traceback.format_exc(),
        "context": {
            "workflow_id": workflow_id,
            "user_id": user_id,
            "timestamp": datetime.now().isoformat()
        }
    }
)
```

### 2. Error Context Preservation
```python
class ErrorContext:
    """Preserve context across error boundaries"""
    
    def __init__(self):
        self.context_stack = []
    
    @contextmanager
    def add_context(self, **kwargs):
        """Add context that will be included in errors"""
        self.context_stack.append(kwargs)
        try:
            yield
        except Exception as e:
            # Enhance error with context
            if not hasattr(e, 'context'):
                e.context = {}
            
            for context in self.context_stack:
                e.context.update(context)
            
            raise
        finally:
            self.context_stack.pop()
```

### 3. Error Recovery Documentation
```python
class RecoverableError(Exception):
    """Base class for recoverable errors"""
    
    def __init__(self, message: str, recovery_hints: List[str], retry_after: Optional[float] = None):
        super().__init__(message)
        self.recovery_hints = recovery_hints
        self.retry_after = retry_after
    
    def get_recovery_instructions(self) -> str:
        """Get human-readable recovery instructions"""
        instructions = ["Error recovery options:"]
        for i, hint in enumerate(self.recovery_hints, 1):
            instructions.append(f"{i}. {hint}")
        
        if self.retry_after:
            instructions.append(f"\nRetry after: {self.retry_after} seconds")
        
        return "\n".join(instructions)
```

### 4. Testing Error Scenarios
```python
class ErrorScenarioTester:
    """Test error handling scenarios"""
    
    async def test_circuit_breaker_behavior(self):
        """Test circuit breaker opens and closes correctly"""
        breaker = EnhancedCircuitBreaker("test", failure_threshold=3)
        
        # Simulate failures
        for _ in range(3):
            with pytest.raises(TestError):
                await breaker.call(failing_function)
        
        # Circuit should be open
        assert breaker.state == "open"
        
        # Wait for timeout
        await asyncio.sleep(breaker.timeout)
        
        # Circuit should transition to half-open
        await breaker.call(successful_function)
        assert breaker.state == "half-open"
    
    async def test_graceful_degradation(self):
        """Test system degrades gracefully under load"""
        degradation = GracefulDegradation()
        
        # Simulate decreasing health
        for health in [0.95, 0.8, 0.6, 0.3]:
            await degradation.adjust_functionality(health)
            
            # Verify appropriate features are disabled
            if health < 0.9:
                assert not degradation.feature_flags["real_time_updates"]
            if health < 0.7:
                assert not degradation.feature_flags["ml_predictions"]
```

## Summary

This comprehensive error handling guide provides:

1. **Categorized error types** with specific handling strategies
2. **Recovery patterns** including retry, circuit breaker, and bulkhead
3. **Distributed system** error handling for partitions and consensus
4. **Monitoring and alerting** for proactive error management
5. **Best practices** for logging, context preservation, and testing

Implementing these patterns will ensure the AiCan Workflow system maintains high reliability and gracefully handles failures in production environments.