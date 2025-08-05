#!/usr/bin/env python3
"""
Event-Driven Workflow System for AiCan 2.0

This module provides a complete event-driven workflow orchestration system
that integrates with all workflow components through events.

Chain of Command: All operations follow Claude Code → Tu Agent → User approval flow.
"""

import asyncio
import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum, auto
from typing import Dict, List, Any, Optional, Set, Callable, Awaitable
from uuid import uuid4
import traceback

from aican.orchestration.event_driven_engine import (
    EventDrivenOrchestrationEngine, Event, EventType, EventPriority
)
from aican.workflows.complete_workflow_system import (
    CompleteWorkflowSystem, WorkflowConfiguration, WorkflowStatus
)
from aican.tools.complete_tool_set import register_all_tools
from aican.agents.complete_workflow_agents import register_workflow_agents

# Configure logging
logger = logging.getLogger(__name__)


class WorkflowEventType(Enum):
    """Workflow-specific event types"""
    # Workflow lifecycle events
    WORKFLOW_CREATED = auto()
    WORKFLOW_STARTED = auto()
    WORKFLOW_PAUSED = auto()
    WORKFLOW_RESUMED = auto()
    WORKFLOW_COMPLETED = auto()
    WORKFLOW_FAILED = auto()
    WORKFLOW_CANCELLED = auto()
    
    # Phase events
    PHASE_STARTED = auto()
    PHASE_COMPLETED = auto()
    PHASE_FAILED = auto()
    
    # Task events
    TASK_CREATED = auto()
    TASK_ASSIGNED = auto()
    TASK_STARTED = auto()
    TASK_COMPLETED = auto()
    TASK_FAILED = auto()
    TASK_RETRYING = auto()
    
    # Tool events
    TOOL_ASSIGNED = auto()
    TOOL_EXECUTION_STARTED = auto()
    TOOL_EXECUTION_COMPLETED = auto()
    TOOL_EXECUTION_FAILED = auto()
    
    # Agent events
    AGENT_ASSIGNED = auto()
    AGENT_TASK_RECEIVED = auto()
    AGENT_TASK_COMPLETED = auto()
    
    # Monitoring events
    METRIC_THRESHOLD_EXCEEDED = auto()
    ALERT_TRIGGERED = auto()
    HEALTH_CHECK_FAILED = auto()
    
    # Approval events
    APPROVAL_REQUESTED = auto()
    APPROVAL_GRANTED = auto()
    APPROVAL_DENIED = auto()
    
    # Resource events
    RESOURCE_ALLOCATED = auto()
    RESOURCE_RELEASED = auto()
    RESOURCE_EXHAUSTED = auto()


@dataclass
class WorkflowEvent(Event):
    """Extended event for workflow operations"""
    workflow_id: Optional[str] = None
    phase: Optional[str] = None
    task_id: Optional[str] = None
    agent_id: Optional[str] = None
    tool_id: Optional[str] = None
    error: Optional[Exception] = None
    retry_count: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class EventHandler:
    """Event handler registration"""
    handler_id: str = field(default_factory=lambda: str(uuid4()))
    name: str = ""
    event_types: List[WorkflowEventType] = field(default_factory=list)
    handler_func: Optional[Callable[[WorkflowEvent], Awaitable[Any]]] = None
    filter_func: Optional[Callable[[WorkflowEvent], bool]] = None
    priority: int = 100
    active: bool = True


class EventDrivenWorkflowSystem(CompleteWorkflowSystem):
    """Event-driven workflow system with comprehensive event handling"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        
        # Event handling
        self._event_handlers: Dict[str, EventHandler] = {}
        self._event_queue: asyncio.Queue = asyncio.Queue()
        self._event_history: List[WorkflowEvent] = []
        self._event_processing_task: Optional[asyncio.Task] = None
        
        # Event statistics
        self._event_stats = {
            "total_events": 0,
            "processed_events": 0,
            "failed_events": 0,
            "event_types": {},
            "handler_executions": {}
        }
        
        # Built-in handlers
        self._register_builtin_handlers()
    
    async def initialize(self) -> None:
        """Initialize event-driven workflow system"""
        await super().initialize()
        
        # Start event processing
        self._event_processing_task = asyncio.create_task(self._process_events())
        
        # Register workflow event handlers with event engine
        if self.event_engine:
            await self._register_engine_handlers()
        
        logger.info("Event-driven workflow system initialized")
    
    def _register_builtin_handlers(self) -> None:
        """Register built-in event handlers"""
        # Workflow lifecycle handlers
        self.register_event_handler(
            name="workflow_lifecycle_handler",
            event_types=[
                WorkflowEventType.WORKFLOW_STARTED,
                WorkflowEventType.WORKFLOW_COMPLETED,
                WorkflowEventType.WORKFLOW_FAILED
            ],
            handler_func=self._handle_workflow_lifecycle,
            priority=10
        )
        
        # Phase transition handlers
        self.register_event_handler(
            name="phase_transition_handler",
            event_types=[
                WorkflowEventType.PHASE_STARTED,
                WorkflowEventType.PHASE_COMPLETED,
                WorkflowEventType.PHASE_FAILED
            ],
            handler_func=self._handle_phase_transition,
            priority=20
        )
        
        # Task execution handlers
        self.register_event_handler(
            name="task_execution_handler",
            event_types=[
                WorkflowEventType.TASK_ASSIGNED,
                WorkflowEventType.TASK_STARTED,
                WorkflowEventType.TASK_COMPLETED,
                WorkflowEventType.TASK_FAILED
            ],
            handler_func=self._handle_task_execution,
            priority=30
        )
        
        # Monitoring handlers
        self.register_event_handler(
            name="monitoring_handler",
            event_types=[
                WorkflowEventType.METRIC_THRESHOLD_EXCEEDED,
                WorkflowEventType.ALERT_TRIGGERED,
                WorkflowEventType.HEALTH_CHECK_FAILED
            ],
            handler_func=self._handle_monitoring_event,
            priority=40
        )
        
        # Approval handlers
        self.register_event_handler(
            name="approval_handler",
            event_types=[
                WorkflowEventType.APPROVAL_REQUESTED,
                WorkflowEventType.APPROVAL_GRANTED,
                WorkflowEventType.APPROVAL_DENIED
            ],
            handler_func=self._handle_approval_event,
            priority=5  # High priority for approvals
        )
    
    async def _register_engine_handlers(self) -> None:
        """Register handlers with the event engine"""
        # Map engine events to workflow events
        async def engine_event_adapter(event: Event):
            workflow_event = WorkflowEvent(
                event_id=event.event_id,
                event_type=event.event_type,
                timestamp=event.timestamp,
                source=event.source,
                payload=event.payload,
                priority=event.priority,
                correlation_id=event.correlation_id,
                workflow_id=event.payload.get("workflow_id")
            )
            
            # Emit as workflow event
            await self.emit_event(self._map_engine_event_type(event.event_type), workflow_event.payload)
        
        # Register adapter with event engine
        await self.event_engine.register_handler(
            name="workflow_event_adapter",
            event_types=[EventType.TASK_STARTED, EventType.TASK_COMPLETED, EventType.TASK_FAILED],
            handler_func=engine_event_adapter,
            priority=50
        )
    
    def register_event_handler(self,
                             name: str,
                             event_types: List[WorkflowEventType],
                             handler_func: Callable[[WorkflowEvent], Awaitable[Any]],
                             filter_func: Optional[Callable[[WorkflowEvent], bool]] = None,
                             priority: int = 100) -> str:
        """Register an event handler"""
        handler = EventHandler(
            name=name,
            event_types=event_types,
            handler_func=handler_func,
            filter_func=filter_func,
            priority=priority
        )
        
        self._event_handlers[handler.handler_id] = handler
        logger.info(f"Registered event handler: {name} for {len(event_types)} event types")
        
        return handler.handler_id
    
    def unregister_event_handler(self, handler_id: str) -> bool:
        """Unregister an event handler"""
        if handler_id in self._event_handlers:
            del self._event_handlers[handler_id]
            return True
        return False
    
    async def emit_event(self,
                        event_type: WorkflowEventType,
                        payload: Dict[str, Any],
                        workflow_id: Optional[str] = None,
                        priority: EventPriority = EventPriority.NORMAL) -> None:
        """Emit a workflow event"""
        event = WorkflowEvent(
            event_type=event_type,
            timestamp=datetime.now(),
            source="workflow_system",
            payload=payload,
            priority=priority,
            workflow_id=workflow_id,
            phase=payload.get("phase"),
            task_id=payload.get("task_id"),
            agent_id=payload.get("agent_id"),
            tool_id=payload.get("tool_id")
        )
        
        # Add to queue
        await self._event_queue.put(event)
        
        # Update statistics
        self._event_stats["total_events"] += 1
        event_type_name = event_type.name
        self._event_stats["event_types"][event_type_name] = \
            self._event_stats["event_types"].get(event_type_name, 0) + 1
        
        # Also emit to event engine if available
        if self.event_engine:
            engine_event_type = self._map_workflow_event_type(event_type)
            await self.event_engine.emit_event(
                event_type=engine_event_type,
                source="workflow_system",
                payload=payload,
                priority=priority
            )
    
    async def _process_events(self) -> None:
        """Process events from the queue"""
        while not self._shutdown:
            try:
                # Get event with timeout
                event = await asyncio.wait_for(self._event_queue.get(), timeout=1.0)
                
                # Add to history
                self._event_history.append(event)
                if len(self._event_history) > 10000:  # Keep last 10k events
                    self._event_history = self._event_history[-10000:]
                
                # Find matching handlers
                handlers = self._get_matching_handlers(event)
                
                # Sort by priority (lower number = higher priority)
                handlers.sort(key=lambda h: h.priority)
                
                # Execute handlers
                for handler in handlers:
                    if handler.active:
                        try:
                            # Apply filter if present
                            if handler.filter_func and not handler.filter_func(event):
                                continue
                            
                            # Execute handler
                            await handler.handler_func(event)
                            
                            # Update statistics
                            handler_name = handler.name
                            self._event_stats["handler_executions"][handler_name] = \
                                self._event_stats["handler_executions"].get(handler_name, 0) + 1
                            
                        except Exception as e:
                            logger.error(f"Handler {handler.name} failed for event {event.event_type}: {e}")
                            self._event_stats["failed_events"] += 1
                
                self._event_stats["processed_events"] += 1
                
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                logger.error(f"Event processing error: {e}")
                await asyncio.sleep(1)
    
    def _get_matching_handlers(self, event: WorkflowEvent) -> List[EventHandler]:
        """Get handlers matching the event type"""
        matching = []
        
        for handler in self._event_handlers.values():
            if event.event_type in handler.event_types:
                matching.append(handler)
        
        return matching
    
    async def execute_workflow(self, configuration: WorkflowConfiguration) -> Dict[str, Any]:
        """Execute workflow with event emissions"""
        # Emit workflow created event
        await self.emit_event(
            WorkflowEventType.WORKFLOW_CREATED,
            {"configuration": configuration.__dict__},
            workflow_id=configuration.workflow_id
        )
        
        # Emit workflow started event
        await self.emit_event(
            WorkflowEventType.WORKFLOW_STARTED,
            {"start_time": datetime.now().isoformat()},
            workflow_id=configuration.workflow_id
        )
        
        try:
            # Execute workflow
            result = await super().execute_workflow(configuration)
            
            # Emit workflow completed event
            await self.emit_event(
                WorkflowEventType.WORKFLOW_COMPLETED,
                {
                    "result": result,
                    "end_time": datetime.now().isoformat()
                },
                workflow_id=configuration.workflow_id
            )
            
            return result
            
        except Exception as e:
            # Emit workflow failed event
            await self.emit_event(
                WorkflowEventType.WORKFLOW_FAILED,
                {
                    "error": str(e),
                    "traceback": traceback.format_exc(),
                    "end_time": datetime.now().isoformat()
                },
                workflow_id=configuration.workflow_id,
                priority=EventPriority.HIGH
            )
            raise
    
    async def _execute_planning_phase(self, context) -> Dict[str, Any]:
        """Execute planning phase with events"""
        await self.emit_event(
            WorkflowEventType.PHASE_STARTED,
            {"phase": "planning"},
            workflow_id=context.workflow_id
        )
        
        try:
            result = await super()._execute_planning_phase(context)
            
            await self.emit_event(
                WorkflowEventType.PHASE_COMPLETED,
                {"phase": "planning", "result": result},
                workflow_id=context.workflow_id
            )
            
            return result
            
        except Exception as e:
            await self.emit_event(
                WorkflowEventType.PHASE_FAILED,
                {"phase": "planning", "error": str(e)},
                workflow_id=context.workflow_id
            )
            raise
    
    async def _execute_tool_assignment_phase(self, context) -> Dict[str, Any]:
        """Execute tool assignment phase with events"""
        await self.emit_event(
            WorkflowEventType.PHASE_STARTED,
            {"phase": "tool_assignment"},
            workflow_id=context.workflow_id
        )
        
        try:
            result = await super()._execute_tool_assignment_phase(context)
            
            # Emit tool assignment events
            for agent_id, tool_id in context.tool_assignments.items():
                await self.emit_event(
                    WorkflowEventType.TOOL_ASSIGNED,
                    {
                        "agent_id": agent_id,
                        "tool_id": tool_id
                    },
                    workflow_id=context.workflow_id
                )
            
            await self.emit_event(
                WorkflowEventType.PHASE_COMPLETED,
                {"phase": "tool_assignment", "result": result},
                workflow_id=context.workflow_id
            )
            
            return result
            
        except Exception as e:
            await self.emit_event(
                WorkflowEventType.PHASE_FAILED,
                {"phase": "tool_assignment", "error": str(e)},
                workflow_id=context.workflow_id
            )
            raise
    
    async def _handle_workflow_lifecycle(self, event: WorkflowEvent) -> None:
        """Handle workflow lifecycle events"""
        workflow_id = event.workflow_id
        
        if event.event_type == WorkflowEventType.WORKFLOW_STARTED:
            logger.info(f"Workflow {workflow_id} started")
            
            # Initialize monitoring
            if self.config.get("auto_monitoring", True):
                await self._start_workflow_monitoring(workflow_id)
        
        elif event.event_type == WorkflowEventType.WORKFLOW_COMPLETED:
            logger.info(f"Workflow {workflow_id} completed successfully")
            
            # Generate final report
            if self.config.get("auto_reporting", True):
                await self._generate_workflow_report(workflow_id)
        
        elif event.event_type == WorkflowEventType.WORKFLOW_FAILED:
            logger.error(f"Workflow {workflow_id} failed: {event.payload.get('error')}")
            
            # Trigger recovery if enabled
            if self.config.get("auto_recovery", True):
                await self._trigger_workflow_recovery(workflow_id, event.payload.get("error"))
    
    async def _handle_phase_transition(self, event: WorkflowEvent) -> None:
        """Handle phase transition events"""
        workflow_id = event.workflow_id
        phase = event.payload.get("phase")
        
        if event.event_type == WorkflowEventType.PHASE_STARTED:
            logger.info(f"Phase {phase} started for workflow {workflow_id}")
            
            # Update workflow status
            if workflow_id in self._active_workflows:
                self._active_workflows[workflow_id].status = self._map_phase_to_status(phase)
        
        elif event.event_type == WorkflowEventType.PHASE_COMPLETED:
            logger.info(f"Phase {phase} completed for workflow {workflow_id}")
            
            # Check if next phase should start
            await self._check_next_phase(workflow_id, phase)
        
        elif event.event_type == WorkflowEventType.PHASE_FAILED:
            logger.error(f"Phase {phase} failed for workflow {workflow_id}")
            
            # Determine if phase can be retried
            if self._can_retry_phase(phase):
                await self._retry_phase(workflow_id, phase)
    
    async def _handle_task_execution(self, event: WorkflowEvent) -> None:
        """Handle task execution events"""
        task_id = event.task_id
        
        if event.event_type == WorkflowEventType.TASK_STARTED:
            logger.debug(f"Task {task_id} started")
            
            # Start task timer
            await self._start_task_timer(task_id)
        
        elif event.event_type == WorkflowEventType.TASK_COMPLETED:
            logger.debug(f"Task {task_id} completed")
            
            # Update task metrics
            await self._update_task_metrics(task_id, success=True)
        
        elif event.event_type == WorkflowEventType.TASK_FAILED:
            logger.warning(f"Task {task_id} failed")
            
            # Update task metrics
            await self._update_task_metrics(task_id, success=False)
            
            # Check retry policy
            if event.retry_count < self.config.get("max_task_retries", 3):
                await self.emit_event(
                    WorkflowEventType.TASK_RETRYING,
                    {
                        "task_id": task_id,
                        "retry_count": event.retry_count + 1
                    },
                    workflow_id=event.workflow_id
                )
    
    async def _handle_monitoring_event(self, event: WorkflowEvent) -> None:
        """Handle monitoring events"""
        if event.event_type == WorkflowEventType.METRIC_THRESHOLD_EXCEEDED:
            metric = event.payload.get("metric")
            value = event.payload.get("value")
            threshold = event.payload.get("threshold")
            
            logger.warning(f"Metric {metric} exceeded threshold: {value} > {threshold}")
            
            # Take corrective action
            await self._handle_metric_threshold(event.workflow_id, metric, value)
        
        elif event.event_type == WorkflowEventType.ALERT_TRIGGERED:
            alert = event.payload.get("alert")
            severity = event.payload.get("severity", "warning")
            
            logger.warning(f"Alert triggered: {alert} (severity: {severity})")
            
            # Route alert based on severity
            if severity == "critical":
                await self._escalate_critical_alert(event.workflow_id, alert)
        
        elif event.event_type == WorkflowEventType.HEALTH_CHECK_FAILED:
            component = event.payload.get("component")
            reason = event.payload.get("reason")
            
            logger.error(f"Health check failed for {component}: {reason}")
            
            # Attempt component recovery
            await self._recover_component(component)
    
    async def _handle_approval_event(self, event: WorkflowEvent) -> None:
        """Handle approval events"""
        workflow_id = event.workflow_id
        
        if event.event_type == WorkflowEventType.APPROVAL_REQUESTED:
            approval_type = event.payload.get("approval_type")
            details = event.payload.get("details")
            
            logger.info(f"Approval requested for {approval_type} in workflow {workflow_id}")
            
            # Request approval through Tu Agent
            if self.tu_agent_integration:
                approval_result = await self.tu_agent_integration.request_approval(
                    operation_type=approval_type,
                    operation_details=details,
                    priority=event.priority.value
                )
                
                # Emit approval result
                if approval_result.get("approved"):
                    await self.emit_event(
                        WorkflowEventType.APPROVAL_GRANTED,
                        {"approval_id": approval_result.get("approval_id")},
                        workflow_id=workflow_id
                    )
                else:
                    await self.emit_event(
                        WorkflowEventType.APPROVAL_DENIED,
                        {"reason": approval_result.get("reason")},
                        workflow_id=workflow_id
                    )
        
        elif event.event_type == WorkflowEventType.APPROVAL_GRANTED:
            logger.info(f"Approval granted for workflow {workflow_id}")
            
            # Resume workflow execution
            await self._resume_workflow_after_approval(workflow_id)
        
        elif event.event_type == WorkflowEventType.APPROVAL_DENIED:
            reason = event.payload.get("reason")
            logger.warning(f"Approval denied for workflow {workflow_id}: {reason}")
            
            # Cancel or modify workflow
            await self._handle_approval_denial(workflow_id, reason)
    
    def _map_engine_event_type(self, engine_type: EventType) -> WorkflowEventType:
        """Map engine event type to workflow event type"""
        mapping = {
            EventType.TASK_STARTED: WorkflowEventType.TASK_STARTED,
            EventType.TASK_COMPLETED: WorkflowEventType.TASK_COMPLETED,
            EventType.TASK_FAILED: WorkflowEventType.TASK_FAILED
        }
        return mapping.get(engine_type, WorkflowEventType.TASK_STARTED)
    
    def _map_workflow_event_type(self, workflow_type: WorkflowEventType) -> EventType:
        """Map workflow event type to engine event type"""
        mapping = {
            WorkflowEventType.TASK_STARTED: EventType.TASK_STARTED,
            WorkflowEventType.TASK_COMPLETED: EventType.TASK_COMPLETED,
            WorkflowEventType.TASK_FAILED: EventType.TASK_FAILED,
            WorkflowEventType.WORKFLOW_STARTED: EventType.WORKFLOW_STARTED,
            WorkflowEventType.WORKFLOW_COMPLETED: EventType.WORKFLOW_COMPLETED
        }
        return mapping.get(workflow_type, EventType.CUSTOM)
    
    def _map_phase_to_status(self, phase: str) -> WorkflowStatus:
        """Map phase name to workflow status"""
        mapping = {
            "planning": WorkflowStatus.PLANNING,
            "execution": WorkflowStatus.EXECUTING,
            "monitoring": WorkflowStatus.MONITORING,
            "synthesis": WorkflowStatus.COMPLETING
        }
        return mapping.get(phase, WorkflowStatus.EXECUTING)
    
    async def _start_workflow_monitoring(self, workflow_id: str) -> None:
        """Start monitoring for a workflow"""
        # This would start actual monitoring
        logger.debug(f"Started monitoring for workflow {workflow_id}")
    
    async def _generate_workflow_report(self, workflow_id: str) -> None:
        """Generate final workflow report"""
        # This would generate actual report
        logger.debug(f"Generated report for workflow {workflow_id}")
    
    async def _trigger_workflow_recovery(self, workflow_id: str, error: str) -> None:
        """Trigger workflow recovery"""
        # This would trigger actual recovery
        logger.debug(f"Triggered recovery for workflow {workflow_id}: {error}")
    
    async def _check_next_phase(self, workflow_id: str, completed_phase: str) -> None:
        """Check and start next phase if appropriate"""
        # This would check phase dependencies and start next phase
        logger.debug(f"Checking next phase after {completed_phase} for workflow {workflow_id}")
    
    def _can_retry_phase(self, phase: str) -> bool:
        """Check if phase can be retried"""
        # Some phases might not be retriable
        non_retriable = ["planning", "synthesis"]
        return phase not in non_retriable
    
    async def _retry_phase(self, workflow_id: str, phase: str) -> None:
        """Retry a failed phase"""
        logger.info(f"Retrying phase {phase} for workflow {workflow_id}")
    
    async def _start_task_timer(self, task_id: str) -> None:
        """Start timer for task execution"""
        # This would track task execution time
        pass
    
    async def _update_task_metrics(self, task_id: str, success: bool) -> None:
        """Update task execution metrics"""
        # This would update actual metrics
        pass
    
    async def _handle_metric_threshold(self, workflow_id: str, metric: str, value: float) -> None:
        """Handle metric threshold exceeded"""
        # This would take corrective action based on metric
        logger.debug(f"Handling threshold for {metric} = {value} in workflow {workflow_id}")
    
    async def _escalate_critical_alert(self, workflow_id: str, alert: str) -> None:
        """Escalate critical alert"""
        logger.critical(f"Escalating critical alert for workflow {workflow_id}: {alert}")
    
    async def _recover_component(self, component: str) -> None:
        """Attempt to recover failed component"""
        logger.info(f"Attempting to recover component: {component}")
    
    async def _resume_workflow_after_approval(self, workflow_id: str) -> None:
        """Resume workflow after approval"""
        logger.info(f"Resuming workflow {workflow_id} after approval")
    
    async def _handle_approval_denial(self, workflow_id: str, reason: str) -> None:
        """Handle approval denial"""
        logger.warning(f"Handling approval denial for workflow {workflow_id}: {reason}")
    
    def get_event_statistics(self) -> Dict[str, Any]:
        """Get event processing statistics"""
        return {
            **self._event_stats,
            "active_handlers": len(self._event_handlers),
            "event_queue_size": self._event_queue.qsize(),
            "event_history_size": len(self._event_history),
            "top_event_types": sorted(
                self._event_stats["event_types"].items(),
                key=lambda x: x[1],
                reverse=True
            )[:10],
            "top_handlers": sorted(
                self._event_stats["handler_executions"].items(),
                key=lambda x: x[1],
                reverse=True
            )[:10]
        }
    
    def get_workflow_events(self, workflow_id: str, limit: int = 100) -> List[Dict[str, Any]]:
        """Get events for a specific workflow"""
        workflow_events = [
            {
                "event_type": e.event_type.name,
                "timestamp": e.timestamp.isoformat(),
                "payload": e.payload,
                "priority": e.priority.name if hasattr(e.priority, 'name') else str(e.priority)
            }
            for e in self._event_history
            if e.workflow_id == workflow_id
        ]
        
        return workflow_events[-limit:]
    
    async def shutdown(self) -> None:
        """Shutdown event-driven workflow system"""
        # Stop event processing
        if self._event_processing_task:
            self._event_processing_task.cancel()
            try:
                await self._event_processing_task
            except asyncio.CancelledError:
                pass
        
        # Shutdown parent
        await super().shutdown()


async def create_event_driven_workflow_system(config: Optional[Dict[str, Any]] = None) -> EventDrivenWorkflowSystem:
    """Factory function to create event-driven workflow system"""
    system = EventDrivenWorkflowSystem(config)
    await system.initialize()
    return system


async def demonstrate_event_driven_workflow():
    """Demonstrate event-driven workflow system"""
    logger.info("🚀 Starting Event-Driven Workflow System Demonstration")
    
    # Create configuration
    config = {
        "max_workers": 4,
        "enable_monitoring": True,
        "auto_monitoring": True,
        "auto_reporting": True,
        "auto_recovery": True,
        "max_task_retries": 3
    }
    
    # Create and initialize system
    system = await create_event_driven_workflow_system(config)
    
    try:
        # Register custom event handler
        def create_custom_handler():
            events_received = []
            
            async def custom_handler(event: WorkflowEvent):
                events_received.append(event)
                logger.info(f"Custom handler received: {event.event_type.name}")
            
            return custom_handler, events_received
        
        handler_func, events_received = create_custom_handler()
        
        handler_id = system.register_event_handler(
            name="custom_demo_handler",
            event_types=[
                WorkflowEventType.WORKFLOW_STARTED,
                WorkflowEventType.PHASE_STARTED,
                WorkflowEventType.TASK_COMPLETED
            ],
            handler_func=handler_func,
            priority=50
        )
        
        # Create workflow configuration
        workflow_config = WorkflowConfiguration(
            name="event_driven_demo",
            description="Demonstrate event-driven workflow execution",
            workflow_type="demonstration",
            priority=8,
            goals=[
                "Initialize workflow with events",
                "Execute phases with event tracking",
                "Monitor execution through events",
                "Generate event-based report"
            ],
            timeout_seconds=300,
            require_tu_approval=False,  # Skip for demo
            enable_monitoring=True,
            enable_error_recovery=True
        )
        
        logger.info(f"📋 Created workflow: {workflow_config.name}")
        
        # Execute workflow
        logger.info("⚙️ Executing event-driven workflow...")
        result = await system.execute_workflow(workflow_config)
        
        # Wait for events to process
        await asyncio.sleep(2)
        
        # Display results
        logger.info("✅ Workflow completed!")
        logger.info(f"📊 Execution time: {result['execution_time_seconds']:.2f} seconds")
        
        # Show event statistics
        event_stats = system.get_event_statistics()
        logger.info(f"\n📈 Event Statistics:")
        logger.info(f"  Total events: {event_stats['total_events']}")
        logger.info(f"  Processed events: {event_stats['processed_events']}")
        logger.info(f"  Active handlers: {event_stats['active_handlers']}")
        logger.info(f"  Custom handler received: {len(events_received)} events")
        
        # Show top event types
        logger.info(f"\n🏆 Top Event Types:")
        for event_type, count in event_stats["top_event_types"][:5]:
            logger.info(f"  {event_type}: {count}")
        
        # Get workflow events
        workflow_events = system.get_workflow_events(workflow_config.workflow_id, limit=10)
        logger.info(f"\n📋 Recent Workflow Events ({len(workflow_events)}):")
        for event in workflow_events[-5:]:
            logger.info(f"  {event['timestamp']}: {event['event_type']}")
        
    except Exception as e:
        logger.error(f"❌ Workflow execution failed: {e}")
        traceback.print_exc()
    
    finally:
        # Cleanup
        logger.info("\n🔄 Shutting down event-driven workflow system...")
        await system.shutdown()
        logger.info("✅ Shutdown complete")


if __name__ == "__main__":
    asyncio.run(demonstrate_event_driven_workflow())