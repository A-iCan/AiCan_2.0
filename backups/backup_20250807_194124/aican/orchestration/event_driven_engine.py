"""
Event-Driven Orchestration Engine for AiCan 2.0

Implements enterprise-grade event-driven orchestration system as specified
in the workflow manual, providing real-time event processing, intelligent
routing, and adaptive workflow execution capabilities.

Features:
- Event-driven architecture with reactive patterns
- Real-time event processing and routing
- Adaptive workflow execution based on events
- Event sourcing and replay capabilities
- Circuit breaker and resilience patterns
- Tu Agent oversight integration

Chain of Command: All critical events and orchestration decisions
subject to Tu Agent oversight for system integrity and security.
"""

import asyncio
import json
import logging
import time
import uuid
import hashlib
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Callable, Union, Tuple, Set
from dataclasses import dataclass, asdict, field
from enum import Enum
import weakref
from collections import defaultdict, deque
from abc import ABC, abstractmethod
import threading
import pickle

# Event processing imports
try:
    import aiohttp
    import websockets
    import asyncpg
    # Handle aioredis Python 3.13 compatibility issue
    try:
        from aioredis import Redis
        EVENT_FEATURES = True
    except (ImportError, TypeError):
        # Fallback for Python 3.13 compatibility or missing aioredis
        EVENT_FEATURES = False
        class MockRedis:
            async def publish(self, channel, message): pass
            async def subscribe(self, channel): return MockSubscriber()
            async def set(self, key, value): pass
            async def get(self, key): return None
        Redis = MockRedis
except ImportError:
    # Fallback for development
    EVENT_FEATURES = False
    class MockRedis:
        async def publish(self, channel, message): pass
        async def subscribe(self, channel): return MockSubscriber()
        async def set(self, key, value): pass
        async def get(self, key): return None
    
    class MockSubscriber:
        async def get_message(self): return None
    
    Redis = MockRedis


class EventType(Enum):
    """Event types in the system"""
    WORKFLOW_STARTED = "workflow_started"
    WORKFLOW_COMPLETED = "workflow_completed"
    WORKFLOW_FAILED = "workflow_failed"
    TASK_ASSIGNED = "task_assigned"
    TASK_COMPLETED = "task_completed"
    TASK_FAILED = "task_failed"
    AGENT_CREATED = "agent_created"
    AGENT_TERMINATED = "agent_terminated"
    AGENT_OVERLOADED = "agent_overloaded"
    RESOURCE_EXHAUSTED = "resource_exhausted"
    SYSTEM_ERROR = "system_error"
    SECURITY_ALERT = "security_alert"
    PERFORMANCE_DEGRADATION = "performance_degradation"
    COMMUNICATION_FAILURE = "communication_failure"
    ESCALATION_REQUIRED = "escalation_required"
    TU_AGENT_INTERVENTION = "tu_agent_intervention"


class EventPriority(Enum):
    """Event priority levels"""
    LOW = 1
    NORMAL = 2
    HIGH = 3
    CRITICAL = 4
    EMERGENCY = 5


class EventStatus(Enum):
    """Event processing status"""
    PENDING = "pending"
    PROCESSING = "processing"
    PROCESSED = "processed"
    FAILED = "failed"
    RETRYING = "retrying"
    DISCARDED = "discarded"


class EventPattern(Enum):
    """Event processing patterns"""
    SIMPLE = "simple"              # Single event processing
    AGGREGATION = "aggregation"    # Multiple event aggregation
    CORRELATION = "correlation"    # Event correlation
    SEQUENCE = "sequence"          # Event sequence processing
    PARALLEL = "parallel"          # Parallel event processing
    CONDITIONAL = "conditional"    # Conditional event routing


@dataclass
class Event:
    """Event data structure"""
    id: str
    type: EventType
    priority: EventPriority
    source: str
    target: Optional[str]
    payload: Dict[str, Any]
    metadata: Dict[str, Any]
    timestamp: datetime
    correlation_id: Optional[str]
    causation_id: Optional[str]
    ttl: Optional[datetime]
    retry_count: int = 0
    max_retries: int = 3
    requires_tu_approval: bool = False


@dataclass
class EventHandler:
    """Event handler definition"""
    id: str
    name: str
    event_types: List[EventType]
    priority: int
    handler_func: Callable
    conditions: Dict[str, Any]
    circuit_breaker: bool
    timeout_seconds: float
    retry_policy: Dict[str, Any]
    metadata: Dict[str, Any]


@dataclass
class EventRule:
    """Event processing rule"""
    id: str
    name: str
    pattern: EventPattern
    conditions: Dict[str, Any]
    actions: List[Dict[str, Any]]
    enabled: bool
    priority: int
    created_at: datetime
    last_modified: datetime


@dataclass
class EventStream:
    """Event stream definition"""
    id: str
    name: str
    source_pattern: str
    target_pattern: str
    transformation: Optional[Callable]
    filters: List[Callable]
    buffer_size: int
    batch_size: int
    batch_timeout: float


@dataclass
class CircuitBreakerState:
    """Circuit breaker state"""
    name: str
    state: str  # closed, open, half_open
    failure_count: int
    failure_threshold: int
    recovery_timeout: float
    last_failure_time: Optional[datetime]
    success_count: int


class EventProcessor(ABC):
    """Abstract event processor"""
    
    @abstractmethod
    async def process_event(self, event: Event) -> bool:
        """Process event"""
        pass
    
    @abstractmethod
    async def can_handle(self, event: Event) -> bool:
        """Check if processor can handle event"""
        pass


class WorkflowEventProcessor(EventProcessor):
    """Processor for workflow-related events"""
    
    def __init__(self, orchestration_engine):
        self.engine = orchestration_engine
        self.logger = logging.getLogger(__name__)
    
    async def can_handle(self, event: Event) -> bool:
        """Check if can handle workflow events"""
        workflow_events = [
            EventType.WORKFLOW_STARTED,
            EventType.WORKFLOW_COMPLETED,
            EventType.WORKFLOW_FAILED
        ]
        return event.type in workflow_events
    
    async def process_event(self, event: Event) -> bool:
        """Process workflow events"""
        try:
            if event.type == EventType.WORKFLOW_STARTED:
                return await self._handle_workflow_started(event)
            elif event.type == EventType.WORKFLOW_COMPLETED:
                return await self._handle_workflow_completed(event)
            elif event.type == EventType.WORKFLOW_FAILED:
                return await self._handle_workflow_failed(event)
            
            return False
            
        except Exception as e:
            self.logger.error(f"Workflow event processing error: {e}")
            return False
    
    async def _handle_workflow_started(self, event: Event) -> bool:
        """Handle workflow started event"""
        workflow_id = event.payload.get("workflow_id")
        self.logger.info(f"Workflow {workflow_id} started")
        
        # Emit monitoring events
        await self.engine.emit_event(
            event_type=EventType.TASK_ASSIGNED,
            source="workflow_processor",
            payload={"workflow_id": workflow_id, "monitoring": "enabled"},
            priority=EventPriority.NORMAL
        )
        
        return True
    
    async def _handle_workflow_completed(self, event: Event) -> bool:
        """Handle workflow completed event"""
        workflow_id = event.payload.get("workflow_id")
        result = event.payload.get("result", {})
        
        self.logger.info(f"Workflow {workflow_id} completed successfully")
        
        # Update metrics
        self.engine.performance_metrics["workflows_completed"] += 1
        
        return True
    
    async def _handle_workflow_failed(self, event: Event) -> bool:
        """Handle workflow failed event"""
        workflow_id = event.payload.get("workflow_id")
        error = event.payload.get("error")
        
        self.logger.error(f"Workflow {workflow_id} failed: {error}")
        
        # Escalate critical failures
        if event.priority >= EventPriority.CRITICAL:
            await self.engine.emit_event(
                event_type=EventType.ESCALATION_REQUIRED,
                source="workflow_processor",
                target="tu_agent",
                payload={
                    "workflow_id": workflow_id,
                    "error": error,
                    "escalation_reason": "critical_workflow_failure"
                },
                priority=EventPriority.EMERGENCY
            )
        
        self.engine.performance_metrics["workflows_failed"] += 1
        return True


class AgentEventProcessor(EventProcessor):
    """Processor for agent-related events"""
    
    def __init__(self, orchestration_engine):
        self.engine = orchestration_engine
        self.logger = logging.getLogger(__name__)
    
    async def can_handle(self, event: Event) -> bool:
        """Check if can handle agent events"""
        agent_events = [
            EventType.AGENT_CREATED,
            EventType.AGENT_TERMINATED,
            EventType.AGENT_OVERLOADED
        ]
        return event.type in agent_events
    
    async def process_event(self, event: Event) -> bool:
        """Process agent events"""
        try:
            if event.type == EventType.AGENT_CREATED:
                return await self._handle_agent_created(event)
            elif event.type == EventType.AGENT_TERMINATED:
                return await self._handle_agent_terminated(event)
            elif event.type == EventType.AGENT_OVERLOADED:
                return await self._handle_agent_overloaded(event)
            
            return False
            
        except Exception as e:
            self.logger.error(f"Agent event processing error: {e}")
            return False
    
    async def _handle_agent_created(self, event: Event) -> bool:
        """Handle agent created event"""
        agent_id = event.payload.get("agent_id")
        agent_type = event.payload.get("agent_type")
        
        self.logger.info(f"Agent {agent_id} of type {agent_type} created")
        
        # Update agent registry
        self.engine.performance_metrics["active_agents"] += 1
        
        return True
    
    async def _handle_agent_terminated(self, event: Event) -> bool:
        """Handle agent terminated event"""
        agent_id = event.payload.get("agent_id")
        reason = event.payload.get("reason", "unknown")
        
        self.logger.info(f"Agent {agent_id} terminated: {reason}")
        
        # Update metrics
        self.engine.performance_metrics["active_agents"] = max(0, self.engine.performance_metrics["active_agents"] - 1)
        
        return True
    
    async def _handle_agent_overloaded(self, event: Event) -> bool:
        """Handle agent overloaded event"""
        agent_id = event.payload.get("agent_id")
        load = event.payload.get("current_load", 0.0)
        
        self.logger.warning(f"Agent {agent_id} overloaded: {load:.2%}")
        
        # Trigger load balancing
        await self.engine.emit_event(
            event_type=EventType.RESOURCE_EXHAUSTED,
            source="agent_processor",
            payload={
                "agent_id": agent_id,
                "resource_type": "processing_capacity",
                "current_load": load,
                "action_required": "load_balancing"
            },
            priority=EventPriority.HIGH
        )
        
        return True


class SystemEventProcessor(EventProcessor):
    """Processor for system-level events"""
    
    def __init__(self, orchestration_engine):
        self.engine = orchestration_engine
        self.logger = logging.getLogger(__name__)
    
    async def can_handle(self, event: Event) -> bool:
        """Check if can handle system events"""
        system_events = [
            EventType.SYSTEM_ERROR,
            EventType.SECURITY_ALERT,
            EventType.PERFORMANCE_DEGRADATION,
            EventType.COMMUNICATION_FAILURE,
            EventType.ESCALATION_REQUIRED
        ]
        return event.type in system_events
    
    async def process_event(self, event: Event) -> bool:
        """Process system events"""
        try:
            if event.type == EventType.SYSTEM_ERROR:
                return await self._handle_system_error(event)
            elif event.type == EventType.SECURITY_ALERT:
                return await self._handle_security_alert(event)
            elif event.type == EventType.PERFORMANCE_DEGRADATION:
                return await self._handle_performance_degradation(event)
            elif event.type == EventType.COMMUNICATION_FAILURE:
                return await self._handle_communication_failure(event)
            elif event.type == EventType.ESCALATION_REQUIRED:
                return await self._handle_escalation_required(event)
            
            return False
            
        except Exception as e:
            self.logger.error(f"System event processing error: {e}")
            return False
    
    async def _handle_system_error(self, event: Event) -> bool:
        """Handle system error event"""
        error_type = event.payload.get("error_type")
        component = event.payload.get("component")
        
        self.logger.error(f"System error in {component}: {error_type}")
        
        # Auto-recovery attempt
        if event.payload.get("auto_recovery", True):
            recovery_action = event.payload.get("recovery_action")
            if recovery_action:
                await self._trigger_recovery_action(recovery_action, event)
        
        self.engine.performance_metrics["system_errors"] += 1
        return True
    
    async def _handle_security_alert(self, event: Event) -> bool:
        """Handle security alert event"""
        alert_type = event.payload.get("alert_type")
        severity = event.payload.get("severity", "medium")
        
        self.logger.warning(f"Security alert: {alert_type} (severity: {severity})")
        
        # Immediate Tu Agent notification for high severity
        if severity in ["high", "critical"]:
            await self.engine.emit_event(
                event_type=EventType.TU_AGENT_INTERVENTION,
                source="security_processor",
                target="tu_agent",
                payload={
                    "alert_type": alert_type,
                    "severity": severity,
                    "immediate_action_required": True
                },
                priority=EventPriority.EMERGENCY
            )
        
        return True
    
    async def _handle_performance_degradation(self, event: Event) -> bool:
        """Handle performance degradation event"""
        metric = event.payload.get("metric")
        current_value = event.payload.get("current_value")
        threshold = event.payload.get("threshold")
        
        self.logger.warning(f"Performance degradation: {metric} = {current_value} (threshold: {threshold})")
        
        # Trigger optimization
        await self.engine.emit_event(
            event_type=EventType.RESOURCE_EXHAUSTED,
            source="performance_processor",
            payload={
                "metric": metric,
                "current_value": current_value,
                "threshold": threshold,
                "optimization_required": True
            },
            priority=EventPriority.HIGH
        )
        
        return True
    
    async def _handle_communication_failure(self, event: Event) -> bool:
        """Handle communication failure event"""
        endpoint = event.payload.get("endpoint")
        failure_type = event.payload.get("failure_type")
        
        self.logger.error(f"Communication failure to {endpoint}: {failure_type}")
        
        # Attempt failover if available
        failover_endpoint = event.payload.get("failover_endpoint")
        if failover_endpoint:
            await self._trigger_failover(endpoint, failover_endpoint)
        
        return True
    
    async def _handle_escalation_required(self, event: Event) -> bool:
        """Handle escalation required event"""
        reason = event.payload.get("escalation_reason")
        component = event.payload.get("component", "unknown")
        
        self.logger.critical(f"Escalation required: {reason} (component: {component})")
        
        # Forward to Tu Agent
        await self.engine.emit_event(
            event_type=EventType.TU_AGENT_INTERVENTION,
            source="escalation_processor",
            target="tu_agent",
            payload=event.payload,
            priority=EventPriority.EMERGENCY
        )
        
        self.engine.performance_metrics["escalations"] += 1
        return True
    
    async def _trigger_recovery_action(self, recovery_action: str, event: Event):
        """Trigger recovery action"""
        self.logger.info(f"Triggering recovery action: {recovery_action}")
        
        # Simulate recovery actions
        recovery_actions = {
            "restart_component": self._restart_component,
            "failover": self._initiate_failover,
            "scale_up": self._scale_up_resources,
            "clear_cache": self._clear_cache
        }
        
        action_func = recovery_actions.get(recovery_action)
        if action_func:
            await action_func(event)
    
    async def _restart_component(self, event: Event):
        """Restart component recovery action"""
        component = event.payload.get("component")
        self.logger.info(f"Restarting component: {component}")
        # Simulate restart
        await asyncio.sleep(0.1)
    
    async def _initiate_failover(self, event: Event):
        """Initiate failover recovery action"""
        primary = event.payload.get("primary_endpoint")
        backup = event.payload.get("backup_endpoint")
        self.logger.info(f"Initiating failover from {primary} to {backup}")
        await asyncio.sleep(0.05)
    
    async def _scale_up_resources(self, event: Event):
        """Scale up resources recovery action"""
        resource_type = event.payload.get("resource_type", "compute")
        self.logger.info(f"Scaling up {resource_type} resources")
        await asyncio.sleep(0.1)
    
    async def _clear_cache(self, event: Event):
        """Clear cache recovery action"""
        cache_type = event.payload.get("cache_type", "memory")
        self.logger.info(f"Clearing {cache_type} cache")
        await asyncio.sleep(0.02)
    
    async def _trigger_failover(self, primary_endpoint: str, failover_endpoint: str):
        """Trigger failover to backup endpoint"""
        self.logger.info(f"Triggering failover from {primary_endpoint} to {failover_endpoint}")
        await asyncio.sleep(0.05)


class EventDrivenOrchestrationEngine:
    """
    Enterprise-grade event-driven orchestration engine implementing
    reactive patterns and adaptive workflow execution.
    
    Features:
    - Event-driven architecture with reactive patterns
    - Real-time event processing and routing
    - Circuit breaker and resilience patterns
    - Event sourcing and replay capabilities
    - Adaptive workflow execution
    - Tu Agent oversight integration
    - Performance monitoring and analytics
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # Core event infrastructure
        self.event_queue = asyncio.Queue(maxsize=10000)
        self.event_store: Dict[str, Event] = {}
        self.event_history = deque(maxlen=50000)
        self.handlers: Dict[str, EventHandler] = {}
        self.rules: Dict[str, EventRule] = {}
        self.streams: Dict[str, EventStream] = {}
        
        # Event processors
        self.processors: List[EventProcessor] = [
            WorkflowEventProcessor(self),
            AgentEventProcessor(self),
            SystemEventProcessor(self)
        ]
        
        # Circuit breakers
        self.circuit_breakers: Dict[str, CircuitBreakerState] = {}
        
        # Event correlation and aggregation
        self.correlation_cache: Dict[str, List[Event]] = defaultdict(list)
        self.aggregation_windows: Dict[str, List[Event]] = defaultdict(list)
        
        # Configuration
        self.config = {
            "max_event_queue_size": 10000,
            "event_retention_hours": 24,
            "processing_timeout_seconds": 30,
            "max_retry_attempts": 3,
            "circuit_breaker_enabled": True,
            "tu_agent_oversight": True,
            "event_sourcing_enabled": True,
            "correlation_window_seconds": 300,
            "aggregation_window_seconds": 60,
            "performance_monitoring": True
        }
        
        # Performance metrics
        self.performance_metrics = {
            "events_processed": 0,
            "events_failed": 0,
            "average_processing_time": 0.0,
            "circuit_breaker_trips": 0,
            "escalations": 0,
            "workflows_completed": 0,
            "workflows_failed": 0,
            "active_agents": 0,
            "system_errors": 0,
            "tu_agent_interventions": 0
        }
        
        # Background services
        self._orchestration_tasks = []
        self._start_orchestration_services()
    
    def _start_orchestration_services(self):
        """Start background orchestration services"""
        # Event processing service
        task = asyncio.create_task(self._event_processing_service())
        self._orchestration_tasks.append(task)
        
        # Event correlation service
        task = asyncio.create_task(self._event_correlation_service())
        self._orchestration_tasks.append(task)
        
        # Circuit breaker monitoring
        if self.config["circuit_breaker_enabled"]:
            task = asyncio.create_task(self._circuit_breaker_service())
            self._orchestration_tasks.append(task)
        
        # Performance monitoring
        if self.config["performance_monitoring"]:
            task = asyncio.create_task(self._performance_monitoring_service())
            self._orchestration_tasks.append(task)
        
        # Event cleanup service
        task = asyncio.create_task(self._event_cleanup_service())
        self._orchestration_tasks.append(task)
        
        self.logger.info(f"Started {len(self._orchestration_tasks)} orchestration services")
    
    async def emit_event(self, event_type: EventType, source: str,
                        payload: Dict[str, Any], priority: EventPriority = EventPriority.NORMAL,
                        target: Optional[str] = None, correlation_id: Optional[str] = None,
                        causation_id: Optional[str] = None, metadata: Dict[str, Any] = None,
                        ttl_seconds: Optional[int] = None) -> str:
        """Emit event into the orchestration system"""
        try:
            # Generate event ID
            event_id = str(uuid.uuid4())
            
            # Calculate TTL
            ttl = None
            if ttl_seconds:
                ttl = datetime.now() + timedelta(seconds=ttl_seconds)
            
            # Check Tu Agent approval requirement
            requires_approval = (
                priority >= EventPriority.CRITICAL or
                event_type in [EventType.SECURITY_ALERT, EventType.ESCALATION_REQUIRED] or
                (self.config["tu_agent_oversight"] and target == "tu_agent")
            )
            
            # Create event
            event = Event(
                id=event_id,
                type=event_type,
                priority=priority,
                source=source,
                target=target,
                payload=payload,
                metadata=metadata or {},
                timestamp=datetime.now(),
                correlation_id=correlation_id,
                causation_id=causation_id,
                ttl=ttl,
                requires_tu_approval=requires_approval
            )
            
            # Request Tu Agent approval if needed
            if requires_approval and self.config["tu_agent_oversight"]:
                approved = await self._request_tu_agent_approval(event)
                if not approved:
                    self.logger.warning(f"Tu Agent denied event emission: {event_id}")
                    return ""
            
            # Add to queue
            try:
                await asyncio.wait_for(
                    self.event_queue.put(event),
                    timeout=1.0
                )
                
                # Store in event store
                self.event_store[event_id] = event
                
                self.logger.debug(f"Emitted event {event_id}: {event_type.value}")
                return event_id
                
            except asyncio.TimeoutError:
                self.logger.error(f"Event queue full, dropping event {event_id}")
                return ""
                
        except Exception as e:
            self.logger.error(f"Event emission failed: {e}")
            return ""
    
    async def register_handler(self, name: str, event_types: List[EventType],
                             handler_func: Callable, priority: int = 100,
                             conditions: Dict[str, Any] = None,
                             circuit_breaker: bool = True,
                             timeout_seconds: float = 30.0,
                             retry_policy: Dict[str, Any] = None) -> str:
        """Register event handler"""
        try:
            handler_id = str(uuid.uuid4())
            
            handler = EventHandler(
                id=handler_id,
                name=name,
                event_types=event_types,
                priority=priority,
                handler_func=handler_func,
                conditions=conditions or {},
                circuit_breaker=circuit_breaker,
                timeout_seconds=timeout_seconds,
                retry_policy=retry_policy or {"max_retries": 3, "delay": 1.0},
                metadata={}
            )
            
            self.handlers[handler_id] = handler
            
            # Initialize circuit breaker if enabled
            if circuit_breaker:
                self.circuit_breakers[handler_id] = CircuitBreakerState(
                    name=name,
                    state="closed",
                    failure_count=0,
                    failure_threshold=5,
                    recovery_timeout=60.0,
                    last_failure_time=None,
                    success_count=0
                )
            
            self.logger.info(f"Registered event handler: {name}")
            return handler_id
            
        except Exception as e:
            self.logger.error(f"Handler registration failed: {e}")
            return ""
    
    async def add_rule(self, name: str, pattern: EventPattern,
                      conditions: Dict[str, Any], actions: List[Dict[str, Any]],
                      priority: int = 100) -> str:
        """Add event processing rule"""
        try:
            rule_id = str(uuid.uuid4())
            
            rule = EventRule(
                id=rule_id,
                name=name,
                pattern=pattern,
                conditions=conditions,
                actions=actions,
                enabled=True,
                priority=priority,
                created_at=datetime.now(),
                last_modified=datetime.now()
            )
            
            self.rules[rule_id] = rule
            self.logger.info(f"Added event rule: {name}")
            return rule_id
            
        except Exception as e:
            self.logger.error(f"Rule addition failed: {e}")
            return ""
    
    async def create_stream(self, name: str, source_pattern: str, target_pattern: str,
                           transformation: Optional[Callable] = None,
                           filters: List[Callable] = None,
                           buffer_size: int = 1000,
                           batch_size: int = 10,
                           batch_timeout: float = 5.0) -> str:
        """Create event stream"""
        try:
            stream_id = str(uuid.uuid4())
            
            stream = EventStream(
                id=stream_id,
                name=name,
                source_pattern=source_pattern,
                target_pattern=target_pattern,
                transformation=transformation,
                filters=filters or [],
                buffer_size=buffer_size,
                batch_size=batch_size,
                batch_timeout=batch_timeout
            )
            
            self.streams[stream_id] = stream
            self.logger.info(f"Created event stream: {name}")
            return stream_id
            
        except Exception as e:
            self.logger.error(f"Stream creation failed: {e}")
            return ""
    
    async def _event_processing_service(self):
        """Main event processing service"""
        while True:
            try:
                # Get event from queue
                event = await asyncio.wait_for(self.event_queue.get(), timeout=1.0)
                
                # Process event
                await self._process_event(event)
                
            except asyncio.TimeoutError:
                # No events in queue
                continue
            except Exception as e:
                self.logger.error(f"Event processing service error: {e}")
                await asyncio.sleep(1)
    
    async def _process_event(self, event: Event):
        """Process individual event"""
        start_time = time.time()
        
        try:
            # Check TTL
            if event.ttl and datetime.now() > event.ttl:
                self.logger.debug(f"Event {event.id} expired")
                return
            
            # Add to history
            self.event_history.append(event)
            
            # Process with registered processors
            processed = False
            for processor in self.processors:
                if await processor.can_handle(event):
                    success = await processor.process_event(event)
                    if success:
                        processed = True
                        break
            
            # Process with registered handlers
            await self._process_with_handlers(event)
            
            # Apply rules
            await self._apply_rules(event)
            
            # Update correlation cache
            if event.correlation_id:
                self.correlation_cache[event.correlation_id].append(event)
            
            # Update performance metrics
            processing_time = time.time() - start_time
            self._update_processing_metrics(processing_time, True)
            
            self.logger.debug(f"Processed event {event.id} in {processing_time:.3f}s")
            
        except Exception as e:
            self.logger.error(f"Event processing error: {e}")
            processing_time = time.time() - start_time
            self._update_processing_metrics(processing_time, False)
            
            # Retry if configured
            if event.retry_count < event.max_retries:
                event.retry_count += 1
                await asyncio.sleep(2 ** event.retry_count)  # Exponential backoff
                await self.event_queue.put(event)
    
    async def _process_with_handlers(self, event: Event):
        """Process event with registered handlers"""
        # Find matching handlers
        matching_handlers = []
        for handler in self.handlers.values():
            if event.type in handler.event_types:
                if self._check_handler_conditions(event, handler):
                    matching_handlers.append(handler)
        
        # Sort by priority
        matching_handlers.sort(key=lambda h: h.priority)
        
        # Process with each handler
        for handler in matching_handlers:
            await self._invoke_handler(handler, event)
    
    async def _invoke_handler(self, handler: EventHandler, event: Event):
        """Invoke event handler with circuit breaker protection"""
        try:
            # Check circuit breaker
            if handler.circuit_breaker and handler.id in self.circuit_breakers:
                cb_state = self.circuit_breakers[handler.id]
                if not self._check_circuit_breaker(cb_state):
                    self.logger.warning(f"Circuit breaker open for handler {handler.name}")
                    return
            
            # Invoke handler with timeout
            await asyncio.wait_for(
                handler.handler_func(event),
                timeout=handler.timeout_seconds
            )
            
            # Update circuit breaker on success
            if handler.circuit_breaker and handler.id in self.circuit_breakers:
                cb_state = self.circuit_breakers[handler.id]
                cb_state.success_count += 1
                cb_state.failure_count = 0
                if cb_state.state == "half_open" and cb_state.success_count >= 3:
                    cb_state.state = "closed"
            
        except asyncio.TimeoutError:
            self.logger.error(f"Handler {handler.name} timed out")
            await self._handle_circuit_breaker_failure(handler)
        except Exception as e:
            self.logger.error(f"Handler {handler.name} failed: {e}")
            await self._handle_circuit_breaker_failure(handler)
    
    def _check_handler_conditions(self, event: Event, handler: EventHandler) -> bool:
        """Check if event meets handler conditions"""
        conditions = handler.conditions
        
        # Priority condition
        if "min_priority" in conditions:
            if event.priority.value < conditions["min_priority"]:
                return False
        
        # Source condition
        if "source_pattern" in conditions:
            import re
            if not re.match(conditions["source_pattern"], event.source):
                return False
        
        # Payload conditions
        if "payload_conditions" in conditions:
            payload_conditions = conditions["payload_conditions"]
            for key, expected_value in payload_conditions.items():
                if key not in event.payload or event.payload[key] != expected_value:
                    return False
        
        return True
    
    async def _apply_rules(self, event: Event):
        """Apply event processing rules"""
        # Sort rules by priority
        sorted_rules = sorted(self.rules.values(), key=lambda r: r.priority)
        
        for rule in sorted_rules:
            if not rule.enabled:
                continue
            
            if await self._evaluate_rule_conditions(event, rule):
                await self._execute_rule_actions(event, rule)
    
    async def _evaluate_rule_conditions(self, event: Event, rule: EventRule) -> bool:
        """Evaluate rule conditions against event"""
        conditions = rule.conditions
        
        # Event type condition
        if "event_types" in conditions:
            if event.type not in conditions["event_types"]:
                return False
        
        # Source condition
        if "source" in conditions:
            if event.source != conditions["source"]:
                return False
        
        # Priority condition
        if "min_priority" in conditions:
            if event.priority.value < conditions["min_priority"]:
                return False
        
        # Time-based conditions
        if "time_window" in conditions:
            window_start = datetime.now() - timedelta(seconds=conditions["time_window"])
            if event.timestamp < window_start:
                return False
        
        return True
    
    async def _execute_rule_actions(self, event: Event, rule: EventRule):
        """Execute rule actions"""
        for action in rule.actions:
            action_type = action.get("type")
            
            if action_type == "emit_event":
                await self._execute_emit_action(event, action)
            elif action_type == "log":
                await self._execute_log_action(event, action)
            elif action_type == "escalate":
                await self._execute_escalate_action(event, action)
            elif action_type == "transform":
                await self._execute_transform_action(event, action)
    
    async def _execute_emit_action(self, trigger_event: Event, action: Dict[str, Any]):
        """Execute emit event action"""
        event_type_str = action.get("event_type")
        event_type = EventType(event_type_str) if event_type_str else trigger_event.type
        
        payload = action.get("payload", {})
        # Merge with trigger event payload if specified
        if action.get("merge_payload", False):
            payload = {**trigger_event.payload, **payload}
        
        await self.emit_event(
            event_type=event_type,
            source=action.get("source", "rule_engine"),
            payload=payload,
            priority=EventPriority(action.get("priority", trigger_event.priority.value)),
            correlation_id=trigger_event.correlation_id,
            causation_id=trigger_event.id
        )
    
    async def _execute_log_action(self, event: Event, action: Dict[str, Any]):
        """Execute log action"""
        level = action.get("level", "info")
        message = action.get("message", f"Rule triggered by event {event.id}")
        
        if level == "debug":
            self.logger.debug(message)
        elif level == "info":
            self.logger.info(message)
        elif level == "warning":
            self.logger.warning(message)
        elif level == "error":
            self.logger.error(message)
    
    async def _execute_escalate_action(self, event: Event, action: Dict[str, Any]):
        """Execute escalate action"""
        await self.emit_event(
            event_type=EventType.ESCALATION_REQUIRED,
            source="rule_engine",
            target=action.get("target", "tu_agent"),
            payload={
                "original_event_id": event.id,
                "escalation_reason": action.get("reason", "rule_triggered"),
                "original_payload": event.payload
            },
            priority=EventPriority.CRITICAL
        )
    
    async def _execute_transform_action(self, event: Event, action: Dict[str, Any]):
        """Execute transform action"""
        transformation = action.get("transformation")
        if transformation and callable(transformation):
            transformed_payload = transformation(event.payload)
            event.payload.update(transformed_payload)
    
    def _check_circuit_breaker(self, cb_state: CircuitBreakerState) -> bool:
        """Check circuit breaker state"""
        current_time = datetime.now()
        
        if cb_state.state == "closed":
            return True
        elif cb_state.state == "open":
            # Check if recovery timeout has passed
            if (cb_state.last_failure_time and
                current_time - cb_state.last_failure_time > timedelta(seconds=cb_state.recovery_timeout)):
                cb_state.state = "half_open"
                cb_state.success_count = 0
                return True
            return False
        elif cb_state.state == "half_open":
            return True
        
        return False
    
    async def _handle_circuit_breaker_failure(self, handler: EventHandler):
        """Handle circuit breaker failure"""
        if handler.id in self.circuit_breakers:
            cb_state = self.circuit_breakers[handler.id]
            cb_state.failure_count += 1
            cb_state.last_failure_time = datetime.now()
            
            if cb_state.failure_count >= cb_state.failure_threshold:
                cb_state.state = "open"
                self.performance_metrics["circuit_breaker_trips"] += 1
                self.logger.warning(f"Circuit breaker opened for handler {handler.name}")
    
    async def _event_correlation_service(self):
        """Service for event correlation and aggregation"""
        while True:
            try:
                current_time = datetime.now()
                correlation_window = timedelta(seconds=self.config["correlation_window_seconds"])
                
                # Process correlation cache
                for correlation_id, events in list(self.correlation_cache.items()):
                    # Remove old events
                    events[:] = [e for e in events if current_time - e.timestamp < correlation_window]
                    
                    # Check for correlation patterns
                    if len(events) >= 2:
                        await self._analyze_correlation(correlation_id, events)
                    
                    # Clean up empty correlations
                    if not events:
                        del self.correlation_cache[correlation_id]
                
                await asyncio.sleep(30)  # 30-second intervals
                
            except Exception as e:
                self.logger.error(f"Event correlation service error: {e}")
                await asyncio.sleep(60)
    
    async def _analyze_correlation(self, correlation_id: str, events: List[Event]):
        """Analyze correlated events"""
        # Simple pattern detection
        if len(events) >= 3:
            # Check for error cascade
            error_events = [e for e in events if "error" in e.type.value or e.priority >= EventPriority.HIGH]
            if len(error_events) >= 2:
                await self.emit_event(
                    event_type=EventType.SYSTEM_ERROR,
                    source="correlation_analyzer",
                    payload={
                        "pattern": "error_cascade",
                        "correlation_id": correlation_id,
                        "event_count": len(error_events),
                        "time_span": (events[-1].timestamp - events[0].timestamp).total_seconds()
                    },
                    priority=EventPriority.HIGH
                )
    
    async def _circuit_breaker_service(self):
        """Service for monitoring circuit breakers"""
        while True:
            try:
                current_time = datetime.now()
                
                for cb_state in self.circuit_breakers.values():
                    # Auto-recovery for half-open state
                    if (cb_state.state == "half_open" and
                        cb_state.last_failure_time and
                        current_time - cb_state.last_failure_time > timedelta(minutes=5)):
                        cb_state.state = "closed"
                        cb_state.failure_count = 0
                        self.logger.info(f"Circuit breaker recovered: {cb_state.name}")
                
                await asyncio.sleep(60)  # 1-minute intervals
                
            except Exception as e:
                self.logger.error(f"Circuit breaker service error: {e}")
                await asyncio.sleep(120)
    
    async def _performance_monitoring_service(self):
        """Service for performance monitoring"""
        while True:
            try:
                # Monitor queue size
                queue_size = self.event_queue.qsize()
                if queue_size > self.config["max_event_queue_size"] * 0.8:
                    await self.emit_event(
                        event_type=EventType.PERFORMANCE_DEGRADATION,
                        source="performance_monitor",
                        payload={
                            "metric": "event_queue_size",
                            "current_value": queue_size,
                            "threshold": self.config["max_event_queue_size"] * 0.8
                        },
                        priority=EventPriority.HIGH
                    )
                
                # Monitor processing metrics
                if self.performance_metrics["events_failed"] > 0:
                    error_rate = (self.performance_metrics["events_failed"] / 
                                 max(1, self.performance_metrics["events_processed"]))
                    
                    if error_rate > 0.1:  # 10% error rate threshold
                        await self.emit_event(
                            event_type=EventType.PERFORMANCE_DEGRADATION,
                            source="performance_monitor",
                            payload={
                                "metric": "event_error_rate",
                                "current_value": error_rate,
                                "threshold": 0.1
                            },
                            priority=EventPriority.HIGH
                        )
                
                await asyncio.sleep(60)  # 1-minute intervals
                
            except Exception as e:
                self.logger.error(f"Performance monitoring service error: {e}")
                await asyncio.sleep(120)
    
    async def _event_cleanup_service(self):
        """Service for cleaning up old events"""
        while True:
            try:
                current_time = datetime.now()
                retention_period = timedelta(hours=self.config["event_retention_hours"])
                cutoff_time = current_time - retention_period
                
                # Clean up event store
                old_event_ids = [
                    event_id for event_id, event in self.event_store.items()
                    if event.timestamp < cutoff_time
                ]
                
                for event_id in old_event_ids:
                    del self.event_store[event_id]
                
                # Clean up correlation cache
                for correlation_id, events in list(self.correlation_cache.items()):
                    events[:] = [e for e in events if e.timestamp >= cutoff_time]
                    if not events:
                        del self.correlation_cache[correlation_id]
                
                if old_event_ids:
                    self.logger.info(f"Cleaned up {len(old_event_ids)} old events")
                
                await asyncio.sleep(3600)  # 1-hour intervals
                
            except Exception as e:
                self.logger.error(f"Event cleanup service error: {e}")
                await asyncio.sleep(3600)
    
    async def _request_tu_agent_approval(self, event: Event) -> bool:
        """Request Tu Agent approval for critical events"""
        # Simulate Tu Agent approval process
        await asyncio.sleep(0.02)
        
        # Auto-approve most events, require manual approval for emergency
        if event.priority == EventPriority.EMERGENCY:
            return False  # Requires manual approval
        
        return True  # Auto-approved
    
    def _update_processing_metrics(self, processing_time: float, success: bool):
        """Update event processing metrics"""
        if success:
            self.performance_metrics["events_processed"] += 1
        else:
            self.performance_metrics["events_failed"] += 1
        
        # Update rolling average processing time
        current_avg = self.performance_metrics["average_processing_time"]
        current_count = self.performance_metrics["events_processed"]
        
        if current_count > 0:
            new_avg = ((current_avg * (current_count - 1)) + processing_time) / current_count
            self.performance_metrics["average_processing_time"] = new_avg
    
    def get_orchestration_stats(self) -> Dict[str, Any]:
        """Get comprehensive orchestration statistics"""
        current_time = datetime.now()
        
        # Event statistics
        event_stats = {
            "queue_size": self.event_queue.qsize(),
            "events_in_store": len(self.event_store),
            "events_in_history": len(self.event_history),
            "correlation_groups": len(self.correlation_cache)
        }
        
        # Handler statistics
        handler_stats = {
            "total_handlers": len(self.handlers),
            "active_handlers": len([h for h in self.handlers.values()]),
            "total_rules": len(self.rules),
            "active_rules": len([r for r in self.rules.values() if r.enabled])
        }
        
        # Circuit breaker statistics
        cb_stats = {
            "total_circuit_breakers": len(self.circuit_breakers),
            "open_circuit_breakers": len([cb for cb in self.circuit_breakers.values() if cb.state == "open"]),
            "half_open_circuit_breakers": len([cb for cb in self.circuit_breakers.values() if cb.state == "half_open"])
        }
        
        return {
            "timestamp": current_time.isoformat(),
            "events": event_stats,
            "handlers": handler_stats,
            "circuit_breakers": cb_stats,
            "performance": self.performance_metrics.copy(),
            "configuration": self.config.copy()
        }
    
    async def replay_events(self, correlation_id: str, from_time: datetime, to_time: datetime) -> List[Event]:
        """Replay events for analysis or recovery"""
        try:
            # Filter events by criteria
            matching_events = []
            
            for event in self.event_history:
                if (event.correlation_id == correlation_id and
                    from_time <= event.timestamp <= to_time):
                    matching_events.append(event)
            
            # Sort by timestamp
            matching_events.sort(key=lambda e: e.timestamp)
            
            self.logger.info(f"Replaying {len(matching_events)} events for correlation {correlation_id}")
            
            # Optionally re-process events
            for event in matching_events:
                # Create replay event
                replay_event = Event(
                    id=f"replay_{event.id}",
                    type=event.type,
                    priority=event.priority,
                    source=f"replay_{event.source}",
                    target=event.target,
                    payload={**event.payload, "replay": True},
                    metadata={**event.metadata, "original_id": event.id},
                    timestamp=datetime.now(),
                    correlation_id=event.correlation_id,
                    causation_id=event.id
                )
                
                await self.event_queue.put(replay_event)
            
            return matching_events
            
        except Exception as e:
            self.logger.error(f"Event replay failed: {e}")
            return []
    
    async def shutdown(self):
        """Shutdown orchestration engine"""
        self.logger.info("Shutting down event-driven orchestration engine")
        
        # Cancel background tasks
        for task in self._orchestration_tasks:
            task.cancel()
        
        # Wait for tasks to complete
        if self._orchestration_tasks:
            await asyncio.gather(*self._orchestration_tasks, return_exceptions=True)
        
        # Process remaining events
        remaining_events = []
        while not self.event_queue.empty():
            try:
                event = self.event_queue.get_nowait()
                remaining_events.append(event)
            except asyncio.QueueEmpty:
                break
        
        if remaining_events:
            self.logger.info(f"Processing {len(remaining_events)} remaining events")
            for event in remaining_events:
                await self._process_event(event)
        
        self.logger.info("Event-driven orchestration engine shutdown complete")


# Factory function for creating production orchestration engine
def create_production_orchestration_engine() -> EventDrivenOrchestrationEngine:
    """Create production orchestration engine with optimal configuration"""
    engine = EventDrivenOrchestrationEngine()
    
    # Configure for production
    engine.config.update({
        "max_event_queue_size": 50000,
        "event_retention_hours": 48,
        "processing_timeout_seconds": 60,
        "max_retry_attempts": 5,
        "circuit_breaker_enabled": True,
        "tu_agent_oversight": True,
        "event_sourcing_enabled": True,
        "correlation_window_seconds": 600,
        "aggregation_window_seconds": 120,
        "performance_monitoring": True
    })
    
    # Add default event rules
    asyncio.create_task(engine.add_rule(
        name="escalate_critical_failures",
        pattern=EventPattern.SIMPLE,
        conditions={
            "event_types": [EventType.WORKFLOW_FAILED, EventType.SYSTEM_ERROR],
            "min_priority": EventPriority.CRITICAL.value
        },
        actions=[
            {
                "type": "escalate",
                "target": "tu_agent",
                "reason": "critical_system_failure"
            }
        ],
        priority=1
    ))
    
    asyncio.create_task(engine.add_rule(
        name="auto_scale_on_overload",
        pattern=EventPattern.AGGREGATION,
        conditions={
            "event_types": [EventType.AGENT_OVERLOADED],
            "time_window": 300  # 5 minutes
        },
        actions=[
            {
                "type": "emit_event",
                "event_type": "resource_scaling_required",
                "source": "auto_scaler",
                "payload": {"action": "scale_up", "reason": "agent_overload"}
            }
        ],
        priority=2
    ))
    
    return engine


# Example usage and integration
async def example_usage():
    """Example usage of the event-driven orchestration engine"""
    engine = create_production_orchestration_engine()
    
    # Register custom handler
    async def custom_workflow_handler(event: Event):
        print(f"Custom handler processing: {event.type.value} from {event.source}")
        await asyncio.sleep(0.01)  # Simulate processing
    
    await engine.register_handler(
        name="custom_workflow_processor",
        event_types=[EventType.WORKFLOW_STARTED, EventType.WORKFLOW_COMPLETED],
        handler_func=custom_workflow_handler,
        priority=50
    )
    
    # Emit various events
    await engine.emit_event(
        event_type=EventType.WORKFLOW_STARTED,
        source="workflow_engine",
        payload={"workflow_id": "wf_001", "type": "data_processing"},
        priority=EventPriority.NORMAL,
        correlation_id="corr_001"
    )
    
    await engine.emit_event(
        event_type=EventType.AGENT_CREATED,
        source="agent_manager",
        payload={"agent_id": "agent_001", "agent_type": "analysis"},
        priority=EventPriority.NORMAL
    )
    
    await engine.emit_event(
        event_type=EventType.SYSTEM_ERROR,
        source="monitoring_system",
        payload={"error_type": "memory_leak", "component": "data_processor"},
        priority=EventPriority.CRITICAL
    )
    
    # Wait for event processing
    await asyncio.sleep(2)
    
    # Get statistics
    stats = engine.get_orchestration_stats()
    print("Orchestration Engine Statistics:")
    print(json.dumps(stats, indent=2, default=str))
    
    # Shutdown
    await engine.shutdown()


if __name__ == "__main__":
    asyncio.run(example_usage())