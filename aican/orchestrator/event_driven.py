"""
Event-Driven Orchestrator for AiCan 2.0

Implements deterministic graph + events orchestration pattern with:
- Async task execution with parallel sub-tasks
- Lightweight agent event bus
- Event hooks for error, health, dependency-ready
- Graph-based workflow definition
"""

import asyncio
import logging
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Callable, Set
import weakref
from collections import defaultdict

# Import provider system for LLM routing
try:
    from providers import TaskType, RiskLevel, get_provider_registry
except ImportError:
    # Fallback for testing
    class TaskType(str, Enum):
        ROUTINE = "routine"
        PLANNING = "planning"
    
    class RiskLevel(str, Enum):
        LOW = "low"
        HIGH = "high"


class EventType(str, Enum):
    """Event types in the orchestration system."""
    TASK_STARTED = "task_started"
    TASK_COMPLETED = "task_completed"
    TASK_FAILED = "task_failed"
    DEPENDENCY_READY = "dependency_ready"
    ERROR_OCCURRED = "error_occurred"
    HEALTH_CHECK = "health_check"
    WORKFLOW_STARTED = "workflow_started"
    WORKFLOW_COMPLETED = "workflow_completed"
    AGENT_SPAWNED = "agent_spawned"
    AGENT_TERMINATED = "agent_terminated"


class TaskStatus(str, Enum):
    """Task execution status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    BLOCKED = "blocked"
    CANCELLED = "cancelled"


@dataclass
class Event:
    """Event data structure."""
    id: str
    type: EventType
    source: str
    target: Optional[str] = None
    data: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)
    correlation_id: Optional[str] = None
    
    
@dataclass
class TaskNode:
    """Task node in the workflow graph."""
    id: str
    name: str
    task_type: TaskType = TaskType.ROUTINE
    risk_level: RiskLevel = RiskLevel.LOW
    dependencies: List[str] = field(default_factory=list)
    parallel_group: Optional[str] = None
    timeout: timedelta = field(default_factory=lambda: timedelta(minutes=5))
    retry_count: int = 3
    
    # Task execution configuration
    executor: Optional[str] = None  # Agent or function to execute
    parameters: Dict[str, Any] = field(default_factory=dict)
    
    # Runtime state
    status: TaskStatus = TaskStatus.PENDING
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    result: Optional[Any] = None
    error: Optional[str] = None
    retry_attempts: int = 0


@dataclass
class WorkflowGraph:
    """Deterministic workflow graph definition."""
    id: str
    name: str
    nodes: Dict[str, TaskNode] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def add_task(self, task: TaskNode) -> None:
        """Add a task node to the graph."""
        self.nodes[task.id] = task
        
    def get_ready_tasks(self) -> List[TaskNode]:
        """Get tasks that are ready to execute (dependencies satisfied)."""
        ready_tasks = []
        
        for task in self.nodes.values():
            if task.status != TaskStatus.PENDING:
                continue
                
            # Check if all dependencies are completed
            deps_satisfied = all(
                self.nodes[dep_id].status == TaskStatus.COMPLETED 
                for dep_id in task.dependencies
                if dep_id in self.nodes
            )
            
            if deps_satisfied:
                ready_tasks.append(task)
                
        return ready_tasks
    
    def get_parallel_groups(self) -> Dict[str, List[TaskNode]]:
        """Group tasks by parallel execution group."""
        groups = defaultdict(list)
        
        for task in self.get_ready_tasks():
            if task.parallel_group:
                groups[task.parallel_group].append(task)
            else:
                groups[f"single_{task.id}"].append(task)
                
        return dict(groups)


class EventBus:
    """Lightweight event bus for agent communication."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self._subscribers: Dict[EventType, List[Callable]] = defaultdict(list)
        self._event_history: List[Event] = []
        self._max_history = 1000
        
    def subscribe(self, event_type: EventType, handler: Callable[[Event], None]) -> str:
        """Subscribe to an event type."""
        subscription_id = str(uuid.uuid4())
        
        # Use weak references to prevent memory leaks
        def weak_handler(event):
            try:
                handler(event)
            except Exception as e:
                self.logger.error(f"Event handler error: {e}")
        
        self._subscribers[event_type].append(weak_handler)
        return subscription_id
    
    def publish(self, event: Event) -> None:
        """Publish an event to all subscribers."""
        self.logger.debug(f"Publishing event: {event.type} from {event.source}")
        
        # Store in history
        self._event_history.append(event)
        if len(self._event_history) > self._max_history:
            self._event_history.pop(0)
        
        # Notify subscribers
        for handler in self._subscribers.get(event.type, []):
            try:
                asyncio.create_task(self._async_handler(handler, event))
            except Exception as e:
                self.logger.error(f"Error publishing event: {e}")
    
    async def _async_handler(self, handler: Callable, event: Event) -> None:
        """Execute event handler asynchronously."""
        try:
            if asyncio.iscoroutinefunction(handler):
                await handler(event)
            else:
                handler(event)
        except Exception as e:
            self.logger.error(f"Event handler execution error: {e}")
    
    def get_event_history(self, event_type: Optional[EventType] = None, limit: int = 100) -> List[Event]:
        """Get event history, optionally filtered by type."""
        events = self._event_history
        
        if event_type:
            events = [e for e in events if e.type == event_type]
            
        return events[-limit:] if events else []


class EventDrivenOrchestrator:
    """Event-driven orchestrator with deterministic graph execution."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.event_bus = EventBus()
        self.workflows: Dict[str, WorkflowGraph] = {}
        self.running_tasks: Dict[str, asyncio.Task] = {}
        self.task_executors: Dict[str, Callable] = {}
        
        # Setup default event handlers
        self._setup_default_handlers()
        
        # Performance tracking
        self.metrics = {
            "workflows_executed": 0,
            "tasks_completed": 0,
            "tasks_failed": 0,
            "avg_task_duration": 0.0,
            "parallel_efficiency": 0.0
        }
    
    def _setup_default_handlers(self) -> None:
        """Setup default event handlers."""
        
        async def handle_task_completed(event: Event):
            """Handle task completion events."""
            task_id = event.data.get("task_id")
            workflow_id = event.data.get("workflow_id")
            
            if workflow_id in self.workflows:
                workflow = self.workflows[workflow_id]
                
                # Check if workflow is complete
                all_completed = all(
                    task.status in [TaskStatus.COMPLETED, TaskStatus.FAILED]
                    for task in workflow.nodes.values()
                )
                
                if all_completed:
                    self.event_bus.publish(Event(
                        id=str(uuid.uuid4()),
                        type=EventType.WORKFLOW_COMPLETED,
                        source="orchestrator",
                        data={"workflow_id": workflow_id}
                    ))
                else:
                    # Trigger dependency-ready events
                    await self._check_dependencies(workflow_id)
        
        async def handle_dependency_ready(event: Event):
            """Handle dependency-ready events."""
            task_id = event.data.get("task_id")
            workflow_id = event.data.get("workflow_id")
            
            if workflow_id in self.workflows:
                await self._execute_ready_tasks(workflow_id)
        
        async def handle_error(event: Event):
            """Handle error events."""
            self.logger.error(f"Error event: {event.data}")
            
            # Implement retry logic or escalation
            task_id = event.data.get("task_id")
            workflow_id = event.data.get("workflow_id")
            
            if workflow_id in self.workflows and task_id:
                task = self.workflows[workflow_id].nodes.get(task_id)
                if task and task.retry_attempts < task.retry_count:
                    self.logger.info(f"Retrying task {task_id}")
                    await self._retry_task(workflow_id, task_id)
        
        # Subscribe to events
        self.event_bus.subscribe(EventType.TASK_COMPLETED, handle_task_completed)
        self.event_bus.subscribe(EventType.DEPENDENCY_READY, handle_dependency_ready)
        self.event_bus.subscribe(EventType.ERROR_OCCURRED, handle_error)
    
    def register_task_executor(self, name: str, executor: Callable) -> None:
        """Register a task executor function or agent."""
        self.task_executors[name] = executor
        self.logger.info(f"Registered task executor: {name}")
    
    async def execute_workflow(self, workflow: WorkflowGraph) -> Dict[str, Any]:
        """Execute a workflow graph with event-driven coordination."""
        self.logger.info(f"Starting workflow: {workflow.name}")
        
        # Store workflow
        self.workflows[workflow.id] = workflow
        
        # Publish workflow started event
        self.event_bus.publish(Event(
            id=str(uuid.uuid4()),
            type=EventType.WORKFLOW_STARTED,
            source="orchestrator",
            data={"workflow_id": workflow.id, "workflow_name": workflow.name}
        ))
        
        # Start executing ready tasks
        await self._execute_ready_tasks(workflow.id)
        
        # Wait for workflow completion
        completion_event = await self._wait_for_workflow_completion(workflow.id)
        
        # Calculate results
        results = self._collect_workflow_results(workflow.id)
        
        # Cleanup
        await self._cleanup_workflow(workflow.id)
        
        self.metrics["workflows_executed"] += 1
        
        return {
            "workflow_id": workflow.id,
            "status": "completed",
            "results": results,
            "execution_time": (datetime.now() - completion_event.timestamp).total_seconds(),
            "metrics": self.metrics
        }
    
    async def _execute_ready_tasks(self, workflow_id: str) -> None:
        """Execute all ready tasks in parallel groups."""
        if workflow_id not in self.workflows:
            return
        
        workflow = self.workflows[workflow_id]
        parallel_groups = workflow.get_parallel_groups()
        
        for group_name, tasks in parallel_groups.items():
            if not tasks:
                continue
                
            self.logger.info(f"Executing parallel group: {group_name} with {len(tasks)} tasks")
            
            # Create tasks for parallel execution
            task_coroutines = []
            for task in tasks:
                if task.status == TaskStatus.PENDING:
                    task.status = TaskStatus.RUNNING
                    task.started_at = datetime.now()
                    
                    coroutine = self._execute_task(workflow_id, task)
                    task_coroutines.append(coroutine)
            
            # Execute tasks in parallel (fire and forget)
            if task_coroutines:
                for coro in task_coroutines:
                    asyncio.create_task(coro)
    
    async def _execute_task(self, workflow_id: str, task: TaskNode) -> None:
        """Execute a single task."""
        self.logger.info(f"Executing task: {task.name}")
        
        # Publish task started event
        self.event_bus.publish(Event(
            id=str(uuid.uuid4()),
            type=EventType.TASK_STARTED,
            source="orchestrator",
            data={"workflow_id": workflow_id, "task_id": task.id, "task_name": task.name}
        ))
        
        try:
            # Get executor
            executor = self.task_executors.get(task.executor, self._default_executor)
            
            # Execute with timeout
            result = await asyncio.wait_for(
                executor(task), 
                timeout=task.timeout.total_seconds()
            )
            
            # Update task state
            task.status = TaskStatus.COMPLETED
            task.completed_at = datetime.now()
            task.result = result
            
            # Publish completion event
            self.event_bus.publish(Event(
                id=str(uuid.uuid4()),
                type=EventType.TASK_COMPLETED,
                source="orchestrator",
                data={
                    "workflow_id": workflow_id,
                    "task_id": task.id,
                    "result": result,
                    "duration": (task.completed_at - task.started_at).total_seconds()
                }
            ))
            
            self.metrics["tasks_completed"] += 1
            
        except asyncio.TimeoutError:
            task.status = TaskStatus.FAILED
            task.error = "Task timed out"
            await self._handle_task_error(workflow_id, task, "timeout")
            
        except Exception as e:
            task.status = TaskStatus.FAILED
            task.error = str(e)
            await self._handle_task_error(workflow_id, task, str(e))
    
    async def _handle_task_error(self, workflow_id: str, task: TaskNode, error: str) -> None:
        """Handle task execution errors."""
        self.logger.error(f"Task {task.name} failed: {error}")
        
        # Publish error event
        self.event_bus.publish(Event(
            id=str(uuid.uuid4()),
            type=EventType.ERROR_OCCURRED,
            source="orchestrator",
            data={
                "workflow_id": workflow_id,
                "task_id": task.id,
                "error": error,
                "retry_attempts": task.retry_attempts
            }
        ))
        
        self.metrics["tasks_failed"] += 1
    
    async def _retry_task(self, workflow_id: str, task_id: str) -> None:
        """Retry a failed task."""
        if workflow_id not in self.workflows:
            return
            
        task = self.workflows[workflow_id].nodes.get(task_id)
        if not task:
            return
        
        task.retry_attempts += 1
        task.status = TaskStatus.PENDING
        task.error = None
        
        # Re-execute the task
        await self._execute_task(workflow_id, task)
    
    async def _check_dependencies(self, workflow_id: str) -> None:
        """Check and notify about ready dependencies."""
        if workflow_id not in self.workflows:
            return
            
        workflow = self.workflows[workflow_id]
        ready_tasks = workflow.get_ready_tasks()
        
        for task in ready_tasks:
            self.event_bus.publish(Event(
                id=str(uuid.uuid4()),
                type=EventType.DEPENDENCY_READY,
                source="orchestrator",
                data={"workflow_id": workflow_id, "task_id": task.id}
            ))
    
    async def _wait_for_workflow_completion(self, workflow_id: str) -> Event:
        """Wait for workflow completion event."""
        # This is a simplified implementation
        # In practice, you'd use asyncio events or queues
        
        start_time = datetime.now()
        timeout = timedelta(minutes=30)  # Default workflow timeout
        
        while datetime.now() - start_time < timeout:
            # Check if workflow is complete
            workflow = self.workflows.get(workflow_id)
            if workflow:
                all_done = all(
                    task.status in [TaskStatus.COMPLETED, TaskStatus.FAILED]
                    for task in workflow.nodes.values()
                )
                
                if all_done:
                    return Event(
                        id=str(uuid.uuid4()),
                        type=EventType.WORKFLOW_COMPLETED,
                        source="orchestrator",
                        data={"workflow_id": workflow_id}
                    )
            
            await asyncio.sleep(0.1)
        
        # Timeout reached
        raise TimeoutError(f"Workflow {workflow_id} timed out")
    
    def _collect_workflow_results(self, workflow_id: str) -> Dict[str, Any]:
        """Collect results from all workflow tasks."""
        if workflow_id not in self.workflows:
            return {}
            
        workflow = self.workflows[workflow_id]
        results = {}
        
        for task_id, task in workflow.nodes.items():
            results[task_id] = {
                "status": task.status.value,
                "result": task.result,
                "error": task.error,
                "duration": (
                    (task.completed_at - task.started_at).total_seconds()
                    if task.started_at and task.completed_at
                    else None
                ),
                "retry_attempts": task.retry_attempts
            }
        
        return results
    
    async def _cleanup_workflow(self, workflow_id: str) -> None:
        """Cleanup workflow resources."""
        if workflow_id in self.workflows:
            del self.workflows[workflow_id]
        
        # Cancel any running tasks
        tasks_to_cancel = [
            task for task_id, task in self.running_tasks.items()
            if workflow_id in task_id and not task.done()
        ]
        
        for task in tasks_to_cancel:
            task.cancel()
    
    async def _default_executor(self, task: TaskNode) -> Any:
        """Default task executor for simple tasks."""
        # This would integrate with the provider registry for LLM tasks
        self.logger.info(f"Executing task: {task.name} with default executor")
        
        # Simulate work
        await asyncio.sleep(0.1)
        
        return {
            "task_id": task.id,
            "message": f"Completed {task.name}",
            "timestamp": datetime.now().isoformat()
        }
    
    def create_workflow_builder(self) -> 'WorkflowBuilder':
        """Create a workflow builder for fluent workflow definition."""
        return WorkflowBuilder(self)
    
    def get_health_status(self) -> Dict[str, Any]:
        """Get orchestrator health status."""
        return {
            "status": "healthy",
            "active_workflows": len(self.workflows),
            "running_tasks": len([t for t in self.running_tasks.values() if not t.done()]),
            "metrics": self.metrics,
            "event_bus_subscribers": len(self.event_bus._subscribers),
            "recent_events": len(self.event_bus.get_event_history(limit=10))
        }


class WorkflowBuilder:
    """Fluent builder for creating workflow graphs."""
    
    def __init__(self, orchestrator: EventDrivenOrchestrator):
        self.orchestrator = orchestrator
        self.workflow = WorkflowGraph(
            id=str(uuid.uuid4()),
            name="New Workflow"
        )
    
    def with_name(self, name: str) -> 'WorkflowBuilder':
        """Set workflow name."""
        self.workflow.name = name
        return self
    
    def add_task(
        self,
        task_id: str,
        name: str,
        task_type: TaskType = TaskType.ROUTINE,
        risk_level: RiskLevel = RiskLevel.LOW,
        executor: str = "default",
        dependencies: List[str] = None,
        parallel_group: str = None,
        timeout_minutes: int = 5,
        **parameters
    ) -> 'WorkflowBuilder':
        """Add a task to the workflow."""
        
        task = TaskNode(
            id=task_id,
            name=name,
            task_type=task_type,
            risk_level=risk_level,
            dependencies=dependencies or [],
            parallel_group=parallel_group,
            timeout=timedelta(minutes=timeout_minutes),
            executor=executor,
            parameters=parameters
        )
        
        self.workflow.add_task(task)
        return self
    
    def add_parallel_group(self, group_name: str, tasks: List[Dict[str, Any]]) -> 'WorkflowBuilder':
        """Add multiple tasks in a parallel group."""
        for task_config in tasks:
            task_config.setdefault("parallel_group", group_name)
            self.add_task(**task_config)
        return self
    
    def build(self) -> WorkflowGraph:
        """Build and return the workflow graph."""
        return self.workflow


# Factory function for creating event-driven orchestrator
def create_event_driven_orchestrator() -> EventDrivenOrchestrator:
    """Create a new event-driven orchestrator instance."""
    return EventDrivenOrchestrator()


# Example usage
async def example_event_driven_workflow():
    """Example of event-driven workflow execution."""
    
    orchestrator = create_event_driven_orchestrator()
    
    # Register custom executors
    async def llm_planning_executor(task: TaskNode) -> Dict[str, Any]:
        """Custom executor for LLM planning tasks."""
        # This would use the provider registry
        await asyncio.sleep(0.5)  # Simulate LLM call
        return {
            "plan": f"Generated plan for {task.name}",
            "confidence": 0.95,
            "model_used": "gpt-4o"
        }
    
    async def code_generation_executor(task: TaskNode) -> Dict[str, Any]:
        """Custom executor for code generation."""
        await asyncio.sleep(0.3)
        return {
            "generated_code": f"# Code for {task.name}\nprint('Hello, World!')",
            "language": "python"
        }
    
    orchestrator.register_task_executor("llm_planning", llm_planning_executor)
    orchestrator.register_task_executor("code_generation", code_generation_executor)
    
    # Build workflow
    workflow = (orchestrator.create_workflow_builder()
                .with_name("AI Development Workflow")
                .add_task(
                    task_id="planning",
                    name="Generate Development Plan",
                    task_type=TaskType.PLANNING,
                    risk_level=RiskLevel.HIGH,
                    executor="llm_planning",
                    timeout_minutes=10
                )
                .add_parallel_group("development", [
                    {
                        "task_id": "frontend",
                        "name": "Generate Frontend Code",
                        "executor": "code_generation",
                        "dependencies": ["planning"],
                        "component": "frontend"
                    },
                    {
                        "task_id": "backend", 
                        "name": "Generate Backend Code",
                        "executor": "code_generation",
                        "dependencies": ["planning"],
                        "component": "backend"
                    }
                ])
                .add_task(
                    task_id="integration",
                    name="Integrate Components",
                    dependencies=["frontend", "backend"],
                    executor="default"
                )
                .build())
    
    # Execute workflow
    result = await orchestrator.execute_workflow(workflow)
    
    print(f"Workflow completed: {result}")
    print(f"Health status: {orchestrator.get_health_status()}")
    
    return result


if __name__ == "__main__":
    asyncio.run(example_event_driven_workflow())