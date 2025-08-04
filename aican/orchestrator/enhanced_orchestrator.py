#!/usr/bin/env python3
"""
Enhanced Tu Agent Orchestrator
Implements state-of-the-art workflow orchestration patterns based on 2024-2025 research
"""

import asyncio
import logging
import json
import time
from typing import Dict, List, Any, Optional, Callable, Union
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import uuid
from collections import defaultdict, deque
import threading
from pathlib import Path
import hashlib

# Event-driven architecture components
from asyncio import Queue, Event
import weakref

logger = logging.getLogger(__name__)


class EventType(Enum):
    """Event types for the event-driven architecture"""
    APPROVAL_REQUEST = "approval_request"
    APPROVAL_RESPONSE = "approval_response"
    AGENT_STATUS_CHANGE = "agent_status_change"
    WORKFLOW_START = "workflow_start"
    WORKFLOW_COMPLETE = "workflow_complete"
    RISK_ASSESSMENT = "risk_assessment"
    SECURITY_ALERT = "security_alert"
    PERFORMANCE_METRIC = "performance_metric"


class CircuitBreakerState(Enum):
    """Enhanced circuit breaker states"""
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"
    FORCED_OPEN = "forced_open"


@dataclass
class WorkflowEvent:
    """Enhanced event structure for event-driven orchestration"""
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    event_type: EventType = EventType.APPROVAL_REQUEST
    source_agent: str = ""
    target_agent: Optional[str] = None
    payload: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.utcnow)
    correlation_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    trace_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    priority: int = 1  # 1-10, 10 being highest
    retry_count: int = 0
    max_retries: int = 3
    timeout: float = 30.0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ApprovalPath:
    """Dynamic approval routing path"""
    path_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    approvers: List[str] = field(default_factory=list)
    risk_score: float = 0.0
    estimated_time: float = 0.0
    parallel_steps: List[List[str]] = field(default_factory=list)
    conditions: List[str] = field(default_factory=list)
    escalation_rules: Dict[str, Any] = field(default_factory=dict)


class AdvancedCircuitBreaker:
    """Enhanced circuit breaker with predictive capabilities"""
    
    def __init__(self, 
                 failure_threshold: int = 5,
                 recovery_timeout: int = 60,
                 half_open_max_calls: int = 3,
                 slow_call_threshold: float = 2.0,
                 slow_call_rate_threshold: float = 0.5):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.half_open_max_calls = half_open_max_calls
        self.slow_call_threshold = slow_call_threshold
        self.slow_call_rate_threshold = slow_call_rate_threshold
        
        self.state = CircuitBreakerState.CLOSED
        self.failure_count = 0
        self.success_count = 0
        self.slow_call_count = 0
        self.total_calls = 0
        self.last_failure_time = None
        self.last_state_change = time.time()
        
        # Enhanced metrics
        self.call_history = deque(maxlen=100)
        self.response_times = deque(maxlen=50)
        self._lock = asyncio.Lock()
    
    async def call(self, func: Callable, *args, **kwargs):
        """Execute function with enhanced circuit breaker protection"""
        async with self._lock:
            if self.state == CircuitBreakerState.OPEN:
                if self._should_attempt_reset():
                    self.state = CircuitBreakerState.HALF_OPEN
                    self.success_count = 0
                    logger.info("Circuit breaker transitioned to HALF_OPEN")
                else:
                    raise Exception(f"Circuit breaker is OPEN (failures: {self.failure_count})")
            
            elif self.state == CircuitBreakerState.HALF_OPEN:
                if self.success_count >= self.half_open_max_calls:
                    raise Exception("Circuit breaker HALF_OPEN: max calls exceeded")
        
        start_time = time.time()
        try:
            result = await func(*args, **kwargs)
            execution_time = time.time() - start_time
            await self._on_success(execution_time)
            return result
        except Exception as e:
            execution_time = time.time() - start_time
            await self._on_failure(execution_time)
            raise e
    
    async def _on_success(self, execution_time: float):
        """Handle successful call with enhanced metrics"""
        async with self._lock:
            self.total_calls += 1
            self.response_times.append(execution_time)
            
            # Check for slow calls
            if execution_time > self.slow_call_threshold:
                self.slow_call_count += 1
            
            if self.state == CircuitBreakerState.HALF_OPEN:
                self.success_count += 1
                if self.success_count >= self.half_open_max_calls:
                    self.state = CircuitBreakerState.CLOSED
                    self.failure_count = 0
                    self.slow_call_count = 0
                    logger.info("Circuit breaker transitioned to CLOSED")
            
            # Record call history
            self.call_history.append({
                "timestamp": time.time(),
                "success": True,
                "execution_time": execution_time
            })
    
    async def _on_failure(self, execution_time: float):
        """Handle failed call with enhanced analysis"""
        async with self._lock:
            self.failure_count += 1
            self.total_calls += 1
            self.last_failure_time = time.time()
            
            # Record failure in history
            self.call_history.append({
                "timestamp": time.time(),
                "success": False,
                "execution_time": execution_time
            })
            
            # Check if should open circuit breaker
            failure_rate = self.failure_count / max(self.total_calls, 1)
            slow_call_rate = self.slow_call_count / max(self.total_calls, 1)
            
            should_open = (
                self.failure_count >= self.failure_threshold or
                (failure_rate > 0.5 and self.total_calls >= 10) or
                (slow_call_rate > self.slow_call_rate_threshold and self.total_calls >= 10)
            )
            
            if should_open and self.state != CircuitBreakerState.OPEN:
                self.state = CircuitBreakerState.OPEN
                self.last_state_change = time.time()
                logger.warning(f"Circuit breaker opened: failures={self.failure_count}, "
                             f"failure_rate={failure_rate:.2f}, slow_call_rate={slow_call_rate:.2f}")
    
    def _should_attempt_reset(self) -> bool:
        """Enhanced reset logic with predictive analysis"""
        if self.last_failure_time is None:
            return True
        
        time_since_failure = time.time() - self.last_failure_time
        return time_since_failure >= self.recovery_timeout
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get comprehensive circuit breaker metrics"""
        recent_calls = [call for call in self.call_history 
                       if time.time() - call["timestamp"] < 300]  # Last 5 minutes
        
        if recent_calls:
            recent_success_rate = sum(1 for call in recent_calls if call["success"]) / len(recent_calls)
            recent_avg_time = sum(call["execution_time"] for call in recent_calls) / len(recent_calls)
        else:
            recent_success_rate = 1.0
            recent_avg_time = 0.0
        
        return {
            "state": self.state.value,
            "failure_count": self.failure_count,
            "success_count": self.success_count,
            "total_calls": self.total_calls,
            "recent_success_rate": recent_success_rate,
            "recent_avg_response_time": recent_avg_time,
            "slow_call_count": self.slow_call_count,
            "last_failure_time": self.last_failure_time,
            "time_in_current_state": time.time() - self.last_state_change
        }


class IntelligentApprovalRouter:
    """AI-powered dynamic approval routing system"""
    
    def __init__(self):
        self.routing_history = deque(maxlen=1000)
        self.approval_patterns = defaultdict(list)
        self.performance_metrics = defaultdict(dict)
        
    async def route_approval(self, request: Dict[str, Any]) -> ApprovalPath:
        """Determine optimal approval path using AI-driven analysis"""
        
        # Calculate risk score with enhanced factors
        risk_score = await self._calculate_enhanced_risk_score(request)
        
        # Determine approval path based on risk and context
        if risk_score < 0.3:
            # Low risk: Fast track
            path = ApprovalPath(
                approvers=["tu_agent"],
                risk_score=risk_score,
                estimated_time=1.0,
                conditions=["automated_approval"]
            )
        elif risk_score < 0.6:
            # Medium risk: Standard approval
            path = ApprovalPath(
                approvers=["tu_agent", "security_validator"],
                risk_score=risk_score,
                estimated_time=5.0,
                conditions=["security_scan", "impact_assessment"]
            )
        elif risk_score < 0.8:
            # High risk: Enhanced approval
            path = ApprovalPath(
                approvers=["tu_agent", "security_validator", "compliance_checker"],
                risk_score=risk_score,
                estimated_time=15.0,
                parallel_steps=[["security_validator", "compliance_checker"]],
                conditions=["full_audit", "rollback_plan"]
            )
        else:
            # Critical risk: Full review + user escalation
            path = ApprovalPath(
                approvers=["tu_agent", "security_validator", "compliance_checker", "user"],
                risk_score=risk_score,
                estimated_time=30.0,
                conditions=["manual_review", "senior_approval"],
                escalation_rules={"requires_user_approval": True}
            )
        
        # Record routing decision for learning
        self.routing_history.append({
            "timestamp": time.time(),
            "request_type": request.get("operation_type", "unknown"),
            "risk_score": risk_score,
            "path_id": path.path_id,
            "estimated_time": path.estimated_time
        })
        
        return path
    
    async def _calculate_enhanced_risk_score(self, request: Dict[str, Any]) -> float:
        """Enhanced risk calculation with historical analysis"""
        base_risk = 0.0
        
        # Operation type risk
        operation_risks = {
            "CODE_GENERATION": 0.2,
            "CODE_MODIFICATION": 0.4,
            "DEPLOYMENT_OPERATION": 0.6,
            "SECURITY_OPERATION": 0.8,
            "INFRASTRUCTURE_CHANGE": 0.7,
            "DATA_PROCESSING": 0.3,
            "API_INTEGRATION": 0.4,
            "USER_COMMUNICATION": 0.1
        }
        
        operation_type = request.get("operation_type", "unknown")
        base_risk = operation_risks.get(operation_type, 0.5)
        
        # Environmental factors
        environment = request.get("details", {}).get("environment", "development")
        if environment == "production":
            base_risk += 0.3
        elif environment == "staging":
            base_risk += 0.1
        
        # Historical performance
        agent = request.get("requesting_agent", "unknown")
        if agent in self.performance_metrics:
            agent_metrics = self.performance_metrics[agent]
            failure_rate = agent_metrics.get("failure_rate", 0.0)
            base_risk += failure_rate * 0.2
        
        # Time-based factors (higher risk during off-hours)
        current_hour = datetime.now().hour
        if current_hour < 8 or current_hour > 18:
            base_risk += 0.1
        
        # Complexity factors
        details = request.get("details", {})
        if details.get("involves_external_services"):
            base_risk += 0.2
        if details.get("affects_multiple_systems"):
            base_risk += 0.15
        
        return min(base_risk, 1.0)


class MultiLayerCache:
    """Advanced multi-layer caching system"""
    
    def __init__(self):
        # L1: In-memory LRU cache
        self.l1_cache = {}
        self.l1_access_times = {}
        self.l1_max_size = 1000
        
        # L2: Distributed cache (simulated)
        self.l2_cache = {}
        self.l2_ttl = 3600  # 1 hour
        
        # L3: Persistent cache
        self.l3_cache = {}
        
        # Cache statistics
        self.stats = {
            "l1_hits": 0,
            "l1_misses": 0,
            "l2_hits": 0,
            "l2_misses": 0,
            "l3_hits": 0,
            "l3_misses": 0
        }
        
        self._lock = asyncio.Lock()
    
    async def get(self, key: str) -> Optional[Any]:
        """Multi-layer cache lookup with intelligent promotion"""
        async with self._lock:
            # L1 Cache lookup
            if self._is_l1_valid(key):
                self.stats["l1_hits"] += 1
                self.l1_access_times[key] = time.time()
                return self.l1_cache[key]["value"]
            else:
                self.stats["l1_misses"] += 1
            
            # L2 Cache lookup
            if self._is_l2_valid(key):
                self.stats["l2_hits"] += 1
                value = self.l2_cache[key]["value"]
                # Promote to L1
                await self._set_l1(key, value)
                return value
            else:
                self.stats["l2_misses"] += 1
            
            # L3 Cache lookup
            if key in self.l3_cache:
                self.stats["l3_hits"] += 1
                value = self.l3_cache[key]
                # Promote to L2 and L1
                await self._set_l2(key, value)
                await self._set_l1(key, value)
                return value
            else:
                self.stats["l3_misses"] += 1
            
            return None
    
    async def set(self, key: str, value: Any, ttl: int = 300):
        """Set value in all cache layers"""
        async with self._lock:
            await self._set_l1(key, value)
            await self._set_l2(key, value, ttl)
            await self._set_l3(key, value)
    
    async def _set_l1(self, key: str, value: Any):
        """Set L1 cache with LRU eviction"""
        if len(self.l1_cache) >= self.l1_max_size:
            # Evict least recently used
            lru_key = min(self.l1_access_times.keys(), 
                         key=lambda k: self.l1_access_times[k])
            del self.l1_cache[lru_key]
            del self.l1_access_times[lru_key]
        
        self.l1_cache[key] = {
            "value": value,
            "timestamp": time.time()
        }
        self.l1_access_times[key] = time.time()
    
    async def _set_l2(self, key: str, value: Any, ttl: int = 3600):
        """Set L2 distributed cache"""
        self.l2_cache[key] = {
            "value": value,
            "timestamp": time.time(),
            "ttl": ttl
        }
    
    async def _set_l3(self, key: str, value: Any):
        """Set L3 persistent cache"""
        self.l3_cache[key] = value
    
    def _is_l1_valid(self, key: str) -> bool:
        """Check if L1 cache entry is valid"""
        if key not in self.l1_cache:
            return False
        
        # L1 has 5-minute TTL
        age = time.time() - self.l1_cache[key]["timestamp"]
        return age < 300
    
    def _is_l2_valid(self, key: str) -> bool:
        """Check if L2 cache entry is valid"""
        if key not in self.l2_cache:
            return False
        
        entry = self.l2_cache[key]
        age = time.time() - entry["timestamp"]
        return age < entry["ttl"]
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get comprehensive cache statistics"""
        total_requests = sum(self.stats.values())
        
        if total_requests > 0:
            l1_hit_rate = self.stats["l1_hits"] / (self.stats["l1_hits"] + self.stats["l1_misses"])
            l2_hit_rate = self.stats["l2_hits"] / (self.stats["l2_hits"] + self.stats["l2_misses"])
            l3_hit_rate = self.stats["l3_hits"] / (self.stats["l3_hits"] + self.stats["l3_misses"])
            overall_hit_rate = (self.stats["l1_hits"] + self.stats["l2_hits"] + self.stats["l3_hits"]) / total_requests
        else:
            l1_hit_rate = l2_hit_rate = l3_hit_rate = overall_hit_rate = 0.0
        
        return {
            **self.stats,
            "l1_hit_rate": l1_hit_rate,
            "l2_hit_rate": l2_hit_rate,
            "l3_hit_rate": l3_hit_rate,
            "overall_hit_rate": overall_hit_rate,
            "l1_size": len(self.l1_cache),
            "l2_size": len(self.l2_cache),
            "l3_size": len(self.l3_cache)
        }


class AsyncEventBus:
    """High-performance event bus for event-driven architecture"""
    
    def __init__(self):
        self.subscribers = defaultdict(list)
        self.event_queue = Queue()
        self.dead_letter_queue = Queue()
        self.processing_tasks = []
        self.metrics = {
            "events_published": 0,
            "events_processed": 0,
            "events_failed": 0,
            "processing_time": deque(maxlen=100)
        }
        self._running = False
    
    async def subscribe(self, event_type: EventType, handler: Callable):
        """Subscribe to specific event types"""
        self.subscribers[event_type].append(handler)
        logger.info(f"Subscribed handler to {event_type.value}")
    
    async def publish(self, event: WorkflowEvent):
        """Publish event to the bus"""
        await self.event_queue.put(event)
        self.metrics["events_published"] += 1
        logger.debug(f"Published event {event.event_id} of type {event.event_type.value}")
    
    async def start_processing(self, num_workers: int = 3):
        """Start event processing workers"""
        self._running = True
        
        for i in range(num_workers):
            task = asyncio.create_task(self._process_events(f"worker_{i}"))
            self.processing_tasks.append(task)
        
        logger.info(f"Started {num_workers} event processing workers")
    
    async def stop_processing(self):
        """Stop event processing gracefully"""
        self._running = False
        
        # Wait for all processing tasks to complete
        if self.processing_tasks:
            await asyncio.gather(*self.processing_tasks, return_exceptions=True)
        
        logger.info("Stopped event processing")
    
    async def _process_events(self, worker_id: str):
        """Process events from the queue"""
        logger.info(f"Event processor {worker_id} started")
        
        while self._running:
            try:
                # Get event with timeout
                event = await asyncio.wait_for(self.event_queue.get(), timeout=1.0)
                
                start_time = time.time()
                await self._handle_event(event)
                processing_time = time.time() - start_time
                
                self.metrics["events_processed"] += 1
                self.metrics["processing_time"].append(processing_time)
                
                # Mark task as done
                self.event_queue.task_done()
                
            except asyncio.TimeoutError:
                # No events available, continue
                continue
            except Exception as e:
                logger.error(f"Event processor {worker_id} error: {e}")
                self.metrics["events_failed"] += 1
    
    async def _handle_event(self, event: WorkflowEvent):
        """Handle individual event"""
        handlers = self.subscribers.get(event.event_type, [])
        
        if not handlers:
            logger.warning(f"No handlers for event type {event.event_type.value}")
            return
        
        # Execute all handlers concurrently
        handler_tasks = []
        for handler in handlers:
            task = asyncio.create_task(self._execute_handler(handler, event))
            handler_tasks.append(task)
        
        # Wait for all handlers to complete
        results = await asyncio.gather(*handler_tasks, return_exceptions=True)
        
        # Check for failures
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"Handler {i} failed for event {event.event_id}: {result}")
                # Add to dead letter queue for retry
                if event.retry_count < event.max_retries:
                    event.retry_count += 1
                    await self.dead_letter_queue.put(event)
    
    async def _execute_handler(self, handler: Callable, event: WorkflowEvent):
        """Execute event handler with timeout"""
        try:
            await asyncio.wait_for(handler(event), timeout=event.timeout)
        except asyncio.TimeoutError:
            raise Exception(f"Handler timeout for event {event.event_id}")
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get event bus metrics"""
        processing_times = list(self.metrics["processing_time"])
        
        return {
            "events_published": self.metrics["events_published"],
            "events_processed": self.metrics["events_processed"],
            "events_failed": self.metrics["events_failed"],
            "queue_size": self.event_queue.qsize(),
            "dead_letter_queue_size": self.dead_letter_queue.qsize(),
            "avg_processing_time": sum(processing_times) / len(processing_times) if processing_times else 0,
            "active_workers": len(self.processing_tasks),
            "subscribers_count": sum(len(handlers) for handlers in self.subscribers.values())
        }


class EnhancedTuAgentOrchestrator:
    """Enhanced Tu Agent Orchestrator with state-of-the-art patterns"""
    
    def __init__(self):
        self.event_bus = AsyncEventBus()
        self.approval_router = IntelligentApprovalRouter()
        self.cache = MultiLayerCache()
        self.circuit_breakers = {}
        
        # Enhanced monitoring
        self.performance_metrics = {
            "approval_latency": deque(maxlen=1000),
            "throughput": deque(maxlen=100),
            "error_rate": deque(maxlen=100),
            "cache_hit_rate": deque(maxlen=100)
        }
        
        # Distributed tracing simulation
        self.active_traces = {}
        
        logger.info("Enhanced Tu Agent Orchestrator initialized")
    
    async def initialize(self):
        """Initialize the enhanced orchestrator"""
        # Start event processing
        await self.event_bus.start_processing(num_workers=5)
        
        # Initialize circuit breakers for critical components
        self.circuit_breakers = {
            "approval_processing": AdvancedCircuitBreaker(
                failure_threshold=3,
                recovery_timeout=30,
                slow_call_threshold=2.0
            ),
            "agent_communication": AdvancedCircuitBreaker(
                failure_threshold=5,
                recovery_timeout=60,
                slow_call_threshold=1.0
            ),
            "cache_operations": AdvancedCircuitBreaker(
                failure_threshold=10,
                recovery_timeout=30,
                slow_call_threshold=0.5
            )
        }
        
        # Subscribe to key events
        await self.event_bus.subscribe(EventType.APPROVAL_REQUEST, self._handle_approval_request)
        await self.event_bus.subscribe(EventType.AGENT_STATUS_CHANGE, self._handle_agent_status_change)
        await self.event_bus.subscribe(EventType.PERFORMANCE_METRIC, self._handle_performance_metric)
        
        logger.info("Enhanced orchestrator initialized successfully")
    
    async def process_approval_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Process approval request with enhanced orchestration"""
        trace_id = str(uuid.uuid4())
        start_time = time.time()
        
        try:
            # Create workflow event
            event = WorkflowEvent(
                event_type=EventType.APPROVAL_REQUEST,
                source_agent=request.get("requesting_agent", "unknown"),
                payload=request,
                trace_id=trace_id,
                priority=request.get("priority", 1)
            )
            
            # Check cache first
            cache_key = self._generate_cache_key(request)
            cached_result = await self.cache.get(cache_key)
            
            if cached_result:
                logger.info(f"Cache hit for request {event.event_id}")
                return cached_result
            
            # Determine approval path
            approval_path = await self.approval_router.route_approval(request)
            
            # Process through circuit breaker
            breaker = self.circuit_breakers["approval_processing"]
            result = await breaker.call(
                self._execute_approval_workflow,
                event,
                approval_path
            )
            
            # Cache successful results
            if result.get("success", False):
                await self.cache.set(cache_key, result, ttl=300)
            
            # Record performance metrics
            processing_time = time.time() - start_time
            self.performance_metrics["approval_latency"].append(processing_time)
            
            return result
            
        except Exception as e:
            logger.error(f"Approval processing failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "trace_id": trace_id,
                "processing_time": time.time() - start_time
            }
    
    async def _execute_approval_workflow(self, event: WorkflowEvent, approval_path: ApprovalPath) -> Dict[str, Any]:
        """Execute the approval workflow"""
        # Publish event to start workflow
        await self.event_bus.publish(event)
        
        # Simulate approval processing
        await asyncio.sleep(0.1)  # Simulate processing time
        
        # Generate approval decision based on risk score
        if approval_path.risk_score < 0.4:
            decision = "approved"
        elif approval_path.risk_score < 0.8:
            decision = "approved_with_conditions"
        else:
            decision = "escalate_to_user"
        
        return {
            "success": True,
            "decision": decision,
            "approval_path_id": approval_path.path_id,
            "risk_score": approval_path.risk_score,
            "estimated_time": approval_path.estimated_time,
            "conditions": approval_path.conditions,
            "trace_id": event.trace_id
        }
    
    async def _handle_approval_request(self, event: WorkflowEvent):
        """Handle approval request events"""
        logger.info(f"Processing approval request {event.event_id}")
        # Implementation would integrate with Tu Agent
        pass
    
    async def _handle_agent_status_change(self, event: WorkflowEvent):
        """Handle agent status change events"""
        logger.info(f"Agent status change: {event.payload}")
        # Update routing decisions based on agent availability
        pass
    
    async def _handle_performance_metric(self, event: WorkflowEvent):
        """Handle performance metric events"""
        metric_data = event.payload
        metric_type = metric_data.get("type")
        
        if metric_type in self.performance_metrics:
            self.performance_metrics[metric_type].append(metric_data.get("value", 0))
    
    def _generate_cache_key(self, request: Dict[str, Any]) -> str:
        """Generate cache key for request"""
        key_data = {
            "operation_type": request.get("operation_type"),
            "requesting_agent": request.get("requesting_agent"),
            "details_hash": hashlib.md5(
                json.dumps(request.get("details", {}), sort_keys=True).encode()
            ).hexdigest()
        }
        
        return hashlib.sha256(json.dumps(key_data, sort_keys=True).encode()).hexdigest()
    
    async def get_comprehensive_metrics(self) -> Dict[str, Any]:
        """Get comprehensive system metrics"""
        # Event bus metrics
        event_metrics = self.event_bus.get_metrics()
        
        # Cache metrics
        cache_metrics = self.cache.get_cache_stats()
        
        # Circuit breaker metrics
        breaker_metrics = {}
        for name, breaker in self.circuit_breakers.items():
            breaker_metrics[name] = breaker.get_metrics()
        
        # Performance metrics
        perf_metrics = {}
        for metric_name, values in self.performance_metrics.items():
            if values:
                perf_metrics[metric_name] = {
                    "avg": sum(values) / len(values),
                    "min": min(values),
                    "max": max(values),
                    "count": len(values)
                }
            else:
                perf_metrics[metric_name] = {
                    "avg": 0, "min": 0, "max": 0, "count": 0
                }
        
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "event_bus": event_metrics,
            "cache": cache_metrics,
            "circuit_breakers": breaker_metrics,
            "performance": perf_metrics,
            "system_health": "operational"
        }
    
    async def shutdown(self):
        """Graceful shutdown"""
        await self.event_bus.stop_processing()
        logger.info("Enhanced orchestrator shutdown complete")


# Factory function
def create_enhanced_orchestrator() -> EnhancedTuAgentOrchestrator:
    """Create enhanced orchestrator instance"""
    return EnhancedTuAgentOrchestrator()


if __name__ == "__main__":
    # Example usage
    async def test_enhanced_orchestrator():
        orchestrator = create_enhanced_orchestrator()
        await orchestrator.initialize()
        
        # Test approval request
        request = {
            "operation_type": "CODE_GENERATION",
            "requesting_agent": "test_agent",
            "details": {"language": "python", "complexity": "medium"},
            "priority": 5
        }
        
        result = await orchestrator.process_approval_request(request)
        print(f"Approval result: {result}")
        
        # Get metrics
        metrics = await orchestrator.get_comprehensive_metrics()
        print(f"System metrics: {json.dumps(metrics, indent=2)}")
        
        await orchestrator.shutdown()
    
    asyncio.run(test_enhanced_orchestrator())