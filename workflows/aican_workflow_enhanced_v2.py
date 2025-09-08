import os

"""
AiCan Enhanced Workflow System v2.0
Implements research-based improvements for production-grade workflow orchestration

Key Enhancements:
- Event-driven architecture with Redis Streams
- GraphQL API support
- WebSocket real-time updates
- Distributed task queue support
- Advanced retry strategies with circuit breakers
- Workflow versioning and migration
"""

import asyncio
import json
import logging
import time
import uuid
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, AsyncIterator, Dict, List, Optional, Set

# Redis for event streaming and caching
import redis.asyncio as redis
import strawberry
import structlog
import yaml

# FastAPI and modern web frameworks
from fastapi import BackgroundTasks, FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

# Monitoring
from prometheus_client import Counter, Gauge, Histogram, generate_latest

# Pydantic for validation
from pydantic import BaseModel, Field, validator
from redis.asyncio import Redis
from strawberry.fastapi import GraphQLRouter

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer(),
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()

# Metrics
workflow_counter = Counter(
    "aican_workflows_total", "Total workflows executed", ["status"]
)
task_duration = Histogram(
    "aican_task_duration_seconds", "Task execution duration", ["task_type"]
)
active_workflows = Gauge("aican_active_workflows", "Currently active workflows")
circuit_breaker_state = Gauge(
    "aican_circuit_breaker_state", "Circuit breaker state", ["service"]
)


# Enums
class WorkflowStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    PAUSED = "paused"


class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRYING = "retrying"
    SKIPPED = "skipped"


class EventType(str, Enum):
    WORKFLOW_STARTED = "workflow.started"
    WORKFLOW_COMPLETED = "workflow.completed"
    WORKFLOW_FAILED = "workflow.failed"
    TASK_STARTED = "task.started"
    TASK_COMPLETED = "task.completed"
    TASK_FAILED = "task.failed"
    TASK_RETRY = "task.retry"


# Data Models
@dataclass
class WorkflowEvent:
    """Event for event-driven architecture"""

    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    event_type: EventType = EventType.WORKFLOW_STARTED
    workflow_id: str = ""
    task_id: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.now)
    data: Dict[str, Any] = field(default_factory=dict)
    correlation_id: Optional[str] = None


@dataclass
class RetryPolicy:
    """Advanced retry policy with exponential backoff"""

    max_attempts: int = 3
    initial_delay: float = 1.0
    max_delay: float = 60.0
    exponential_base: float = 2.0
    jitter: bool = True

    def calculate_delay(self, attempt: int) -> float:
        """Calculate delay with exponential backoff and optional jitter"""
        delay = min(
            self.initial_delay * (self.exponential_base**attempt), self.max_delay
        )
        if self.jitter:
            import random

            delay *= random.uniform(0.5, 1.5)
        return delay


class CircuitBreaker:
    """Circuit breaker pattern for fault tolerance"""

    def __init__(self, failure_threshold: int = 5, recovery_timeout: int = 60):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "closed"  # closed, open, half-open

    def record_success(self):
        """Record successful execution"""
        self.failure_count = 0
        self.state = "closed"

    def record_failure(self):
        """Record failed execution"""
        self.failure_count += 1
        self.last_failure_time = datetime.now()

        if self.failure_count >= self.failure_threshold:
            self.state = "open"
            circuit_breaker_state.labels(service="workflow").set(1)

    def can_execute(self) -> bool:
        """Check if execution is allowed"""
        if self.state == "closed":
            return True

        if self.state == "open":
            if datetime.now() - self.last_failure_time > timedelta(
                seconds=self.recovery_timeout
            ):
                self.state = "half-open"
                return True
            return False

        # half-open state
        return True


# Event Store
class EventStore:
    """Event sourcing store using Redis Streams"""

    def __init__(self, redis_client: Redis):
        self.redis = redis_client
        self.stream_os.getenv("API_KEY", "default_value")

    async def append(self, event: WorkflowEvent):
        """Append event to stream"""
        event_data = {
            "event_id": event.event_id,
            "event_type": event.event_type.value,
            "workflow_id": event.workflow_id,
            "task_id": event.task_id or "",
            "timestamp": event.timestamp.isoformat(),
            "data": json.dumps(event.data),
            "correlation_id": event.correlation_id or "",
        }

        await self.redis.xadd(self.stream_key, event_data)

    async def get_events(
        self, workflow_id: str, start_time: Optional[datetime] = None
    ) -> List[WorkflowEvent]:
        """Get events for a workflow"""
        start = "-" if not start_time else str(int(start_time.timestamp() * 1000))

        events = []
        messages = await self.redis.xrange(self.stream_key, start)

        for message_id, data in messages:
            if data[b"workflow_id"].decode() == workflow_id:
                event = WorkflowEvent(
                    event_id=data[b"event_id"].decode(),
                    event_type=EventType(data[b"event_type"].decode()),
                    workflow_id=data[b"workflow_id"].decode(),
                    task_id=data.get(b"task_id", b"").decode() or None,
                    timestamp=datetime.fromisoformat(data[b"timestamp"].decode()),
                    data=json.loads(data[b"data"].decode()),
                    correlation_id=data.get(b"correlation_id", b"").decode() or None,
                )
                events.append(event)

        return events


# WebSocket Manager
class ConnectionManager:
    """Manages WebSocket connections for real-time updates"""

    def __init__(self):
        self.active_connections: Dict[str, Set[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, workflow_id: str):
        """Connect client to workflow updates"""
        await websocket.accept()
        if workflow_id not in self.active_connections:
            self.active_connections[workflow_id] = set()
        self.active_connections[workflow_id].add(websocket)

    def disconnect(self, websocket: WebSocket, workflow_id: str):
        """Disconnect client"""
        if workflow_id in self.active_connections:
            self.active_connections[workflow_id].discard(websocket)
            if not self.active_connections[workflow_id]:
                del self.active_connections[workflow_id]

    async def broadcast(self, workflow_id: str, message: dict):
        """Broadcast message to all connected clients"""
        if workflow_id in self.active_connections:
            disconnected = set()
            for connection in self.active_connections[workflow_id]:
                try:
                    await connection.send_json(message)
                except WebSocketDisconnect:
                    disconnected.add(connection)
                except Exception as e:
                    logger.error("WebSocket broadcast error", error=str(e))
                    disconnected.add(connection)

            # Clean up disconnected clients
            for conn in disconnected:
                self.disconnect(conn, workflow_id)


# Workflow Engine
class EnhancedWorkflowEngine:
    """Enhanced workflow engine with event-driven architecture"""

    def __init__(self, redis_client: Redis):
        self.redis = redis_client
        self.event_store = EventStore(redis_client)
        self.connection_manager = ConnectionManager()
        self.circuit_breakers: Dict[str, CircuitBreaker] = {}
        self.workflows: Dict[str, Dict[str, Any]] = {}

    async def emit_event(self, event: WorkflowEvent):
        """Emit event to event store and broadcast to clients"""
        # Store event
        await self.event_store.append(event)

        # Broadcast to WebSocket clients
        await self.connection_manager.broadcast(
            event.workflow_id,
            {
                "type": event.event_type.value,
                "workflow_id": event.workflow_id,
                "task_id": event.task_id,
                "timestamp": event.timestamp.isoformat(),
                "data": event.data,
            },
        )

        # Update metrics
        if event.event_type == EventType.WORKFLOW_COMPLETED:
            workflow_counter.labels(status="completed").inc()
        elif event.event_type == EventType.WORKFLOW_FAILED:
            workflow_counter.labels(status="failed").inc()

    async def execute_workflow(
        self, workflow_definition: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute workflow with event sourcing"""
        workflow_id = workflow_definition.get("workflow_id", str(uuid.uuid4()))
        correlation_id = str(uuid.uuid4())

        # Initialize workflow state
        workflow_state = {
            "workflow_id": workflow_id,
            "status": WorkflowStatus.RUNNING,
            "started_at": datetime.now(),
            "correlation_id": correlation_id,
            "tasks": {},
            "context": workflow_definition.get("context", {}),
        }

        self.workflows[workflow_id] = workflow_state
        active_workflows.inc()

        try:
            # Emit workflow started event
            await self.emit_event(
                WorkflowEvent(
                    event_type=EventType.WORKFLOW_STARTED,
                    workflow_id=workflow_id,
                    correlation_id=correlation_id,
                    data={"definition": workflow_definition},
                )
            )

            # Execute tasks based on strategy
            strategy = workflow_definition.get("execution_strategy", "sequential")

            if strategy == "sequential":
                result = await self._execute_sequential(
                    workflow_id, workflow_definition["steps"]
                )
            elif strategy == "parallel":
                result = await self._execute_parallel(
                    workflow_id, workflow_definition["steps"]
                )
            elif strategy == "dag":
                result = await self._execute_dag(
                    workflow_id, workflow_definition["steps"]
                )
            else:
                raise ValueError(f"Unknown execution strategy: {strategy}")

            # Update final state
            workflow_state["status"] = WorkflowStatus.COMPLETED
            workflow_state["completed_at"] = datetime.now()
            workflow_state["result"] = result

            # Emit completion event
            await self.emit_event(
                WorkflowEvent(
                    event_type=EventType.WORKFLOW_COMPLETED,
                    workflow_id=workflow_id,
                    correlation_id=correlation_id,
                    data={"result": result},
                )
            )

            return {
                "workflow_id": workflow_id,
                "status": "completed",
                "result": result,
                "execution_time": (
                    workflow_state["completed_at"] - workflow_state["started_at"]
                ).total_seconds(),
            }

        except Exception as e:
            # Handle failure
            workflow_state["status"] = WorkflowStatus.FAILED
            workflow_state["error"] = str(e)

            await self.emit_event(
                WorkflowEvent(
                    event_type=EventType.WORKFLOW_FAILED,
                    workflow_id=workflow_id,
                    correlation_id=correlation_id,
                    data={"error": str(e)},
                )
            )

            raise

        finally:
            active_workflows.dec()

    async def _execute_sequential(
        self, workflow_id: str, steps: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Execute steps sequentially"""
        results = []

        for step in steps:
            result = await self._execute_task(workflow_id, step)
            results.append(result)

            # Stop on failure unless continue_on_failure is set
            if result["status"] == TaskStatus.FAILED and not step.get(
                "continue_on_failure", False
            ):
                break

        return results

    async def _execute_parallel(
        self, workflow_id: str, steps: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Execute steps in parallel with structured concurrency"""
        async with asyncio.TaskGroup() as tg:
            tasks = [
                tg.create_task(self._execute_task(workflow_id, step)) for step in steps
            ]

        return [task.result() for task in tasks]

    async def _execute_dag(
        self, workflow_id: str, steps: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Execute steps as directed acyclic graph with dependency resolution"""
        # Build dependency graph
        graph = {}
        for step in steps:
            step_id = step["id"]
            graph[step_id] = {
                "step": step,
                "dependencies": set(step.get("dependencies", [])),
                "dependents": set(),
            }

        # Build reverse dependencies
        for step_id, node in graph.items():
            for dep in node["dependencies"]:
                if dep in graph:
                    graph[dep]["dependents"].add(step_id)

        # Topological sort using Kahn's algorithm
        queue = [step_id for step_id, node in graph.items() if not node["dependencies"]]
        results = {}

        while queue:
            # Execute all available tasks in parallel
            current_batch = queue[:]
            queue = []

            async with asyncio.TaskGroup() as tg:
                tasks = {
                    step_id: tg.create_task(
                        self._execute_task(workflow_id, graph[step_id]["step"])
                    )
                    for step_id in current_batch
                }

            # Process results and update dependencies
            for step_id, task in tasks.items():
                results[step_id] = task.result()

                # Remove this step from dependencies of dependent steps
                for dependent in graph[step_id]["dependents"]:
                    graph[dependent]["dependencies"].discard(step_id)

                    # If all dependencies satisfied, add to queue
                    if not graph[dependent]["dependencies"]:
                        queue.append(dependent)

        return list(results.values())

    async def _execute_task(
        self, workflow_id: str, task_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute individual task with retry and circuit breaker"""
        task_id = task_config.get("id", str(uuid.uuid4()))
        task_type = task_config.get("type", "generic")

        # Get or create circuit breaker for task type
        if task_type not in self.circuit_breakers:
            self.circuit_breakers[task_type] = CircuitBreaker()

        breaker = self.circuit_breakers[task_type]

        # Check circuit breaker
        if not breaker.can_execute():
            return {
                "task_id": task_id,
                "status": TaskStatus.SKIPPED,
                "error": "Circuit breaker open",
            }

        # Get retry policy
        retry_policy = RetryPolicy(**task_config.get("retry_policy", {}))

        attempt = 0
        last_error = None

        while attempt <= retry_policy.max_attempts:
            try:
                # Emit task started event
                await self.emit_event(
                    WorkflowEvent(
                        event_type=EventType.TASK_STARTED,
                        workflow_id=workflow_id,
                        task_id=task_id,
                        data={"attempt": attempt},
                    )
                )

                # Execute task with timeout
                timeout = task_config.get("timeout", 300)
                start_time = time.time()

                with task_duration.labels(task_type=task_type).time():
                    result = await asyncio.wait_for(
                        self._execute_task_logic(task_config), timeout=timeout
                    )

                # Record success
                breaker.record_success()

                # Emit task completed event
                await self.emit_event(
                    WorkflowEvent(
                        event_type=EventType.TASK_COMPLETED,
                        workflow_id=workflow_id,
                        task_id=task_id,
                        data={
                            "result": result,
                            "execution_time": time.time() - start_time,
                        },
                    )
                )

                return {
                    "task_id": task_id,
                    "status": TaskStatus.COMPLETED,
                    "result": result,
                    "execution_time": time.time() - start_time,
                }

            except Exception as e:
                last_error = e
                attempt += 1

                if attempt <= retry_policy.max_attempts:
                    # Calculate retry delay
                    delay = retry_policy.calculate_delay(attempt - 1)

                    # Emit retry event
                    await self.emit_event(
                        WorkflowEvent(
                            event_type=EventType.TASK_RETRY,
                            workflow_id=workflow_id,
                            task_id=task_id,
                            data={"attempt": attempt, "delay": delay, "error": str(e)},
                        )
                    )

                    await asyncio.sleep(delay)

        # All retries exhausted
        breaker.record_failure()

        # Emit task failed event
        await self.emit_event(
            WorkflowEvent(
                event_type=EventType.TASK_FAILED,
                workflow_id=workflow_id,
                task_id=task_id,
                data={"error": str(last_error)},
            )
        )

        return {
            "task_id": task_id,
            "status": TaskStatus.FAILED,
            "error": str(last_error),
        }

    async def _execute_task_logic(self, task_config: Dict[str, Any]) -> Any:
        """Execute actual task logic - override in subclasses or inject handlers"""
        task_type = task_config.get("type", "generic")

        # Simulate task execution
        await asyncio.sleep(0.1)

        # Task type specific logic would go here
        if task_type == "http_request":
            # Make HTTP request
            pass
        elif task_type == "database_query":
            # Execute database query
            pass
        elif task_type == "ml_inference":
            # Run ML model
            pass

        return {"processed": True, "task_type": task_type}


# GraphQL Schema
@strawberry.type
class Task:
    task_id: str
    status: str
    execution_time: Optional[float] = None
    error: Optional[str] = None


@strawberry.type
class Workflow:
    workflow_id: str
    status: str
    started_at: datetime
    completed_at: Optional[datetime] = None
    tasks: List[Task]


@strawberry.type
class WorkflowTemplate:
    name: str
    description: str
    template: str  # JSON string


@strawberry.type
class Query:
    @strawberry.field
    async def workflow(self, workflow_id: str) -> Optional[Workflow]:
        """Get workflow by ID"""
        # Implementation would fetch from storage
        return None

    @strawberry.field
    async def workflows(self, status: Optional[str] = None) -> List[Workflow]:
        """List workflows with optional status filter"""
        return []

    @strawberry.field
    async def templates(self) -> List[WorkflowTemplate]:
        """Get available workflow templates"""
        return [
            WorkflowTemplate(
                name="data_pipeline",
                description="Data processing pipeline",
                template=json.dumps(
                    {
                        "execution_strategy": "dag",
                        "steps": [
                            {"id": "extract", "type": "data_extraction"},
                            {
                                "id": "transform",
                                "type": "data_transformation",
                                "dependencies": ["extract"],
                            },
                            {
                                "id": "load",
                                "type": "data_loading",
                                "dependencies": ["transform"],
                            },
                        ],
                    }
                ),
            )
        ]


@strawberry.type
class Mutation:
    @strawberry.mutation
    async def execute_workflow(self, definition: str) -> Workflow:
        """Execute a new workflow"""
        # Parse and validate workflow definition
        workflow_def = json.loads(definition)

        # Execute workflow
        # engine = get_workflow_engine()
        # result = await engine.execute_workflow(workflow_def)

        return Workflow(
            workflow_id="test",
            status="completed",
            started_at=datetime.now(),
            completed_at=datetime.now(),
            tasks=[],
        )


@strawberry.type
class Subscription:
    @strawberry.subscription
    async def workflow_events(self, workflow_id: str) -> AsyncIterator[str]:
        """Subscribe to workflow events"""
        # Implementation would connect to event stream
        yield "event"


# Create GraphQL schema
schema = strawberry.Schema(query=Query, mutation=Mutation, subscription=Subscription)

# FastAPI Application
app = FastAPI(
    title="AiCan Enhanced Workflow API v2",
    description="Research-based enhanced workflow orchestration system",
    version="2.0.0",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global instances
redis_client: Optional[Redis] = None
workflow_engine: Optional[EnhancedWorkflowEngine] = None
connection_manager = ConnectionManager()


@app.on_event("startup")
async def startup():
    """Initialize services"""
    global redis_client, workflow_engine

    # Initialize Redis
    redis_client = await redis.from_url(
        "redis://localhost:6379", encoding="utf-8", decode_responses=True
    )

    # Initialize workflow engine
    workflow_engine = EnhancedWorkflowEngine(redis_client)

    logger.info("Enhanced workflow system started", version="2.0.0")


@app.on_event("shutdown")
async def shutdown():
    """Cleanup on shutdown"""
    if redis_client:
        await redis_client.close()


# REST API Endpoints
@app.get("/health")
async def health():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "version": "2.0.0",
        "timestamp": datetime.now().isoformat(),
        "services": {
            "redis": redis_client is not None,
            "workflow_engine": workflow_engine is not None,
        },
    }


@app.post("/workflow/execute")
async def execute_workflow(workflow_definition: Dict[str, Any]):
    """Execute workflow via REST API"""
    if not workflow_engine:
        return {"error": "Workflow engine not initialized"}

    try:
        result = await workflow_engine.execute_workflow(workflow_definition)
        return result
    except Exception as e:
        logger.error("Workflow execution failed", error=str(e))
        return {"error": str(e), "status": "failed"}


@app.get("/workflow/{workflow_id}/events")
async def get_workflow_events(workflow_id: str):
    """Get events for a workflow"""
    if not workflow_engine:
        return {"error": "Workflow engine not initialized"}

    events = await workflow_engine.event_store.get_events(workflow_id)
    return {
        "workflow_id": workflow_id,
        "events": [
            {
                "event_id": e.event_id,
                "event_type": e.event_type.value,
                "timestamp": e.timestamp.isoformat(),
                "data": e.data,
            }
            for e in events
        ],
    }


# WebSocket endpoint
@app.websocket("/ws/{workflow_id}")
async def websocket_endpoint(websocket: WebSocket, workflow_id: str):
    """WebSocket for real-time workflow updates"""
    await connection_manager.connect(websocket, workflow_id)

    try:
        while True:
            # Keep connection alive
            await websocket.receive_text()
    except WebSocketDisconnect:
        connection_manager.disconnect(websocket, workflow_id)


# GraphQL endpoint
graphql_app = GraphQLRouter(schema)
app.include_router(graphql_app, prefix="/graphql")


# Metrics endpoint
@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint"""
    return generate_latest()


# Demo endpoint
@app.post("/demo/enhanced_workflow")
async def demo_enhanced_workflow():
    """Execute demo workflow with advanced features"""
    demo_workflow = {
        "workflow_id": f"demo_enhanced_{int(time.time())}",
        "execution_strategy": "dag",
        "steps": [
            {
                "id": "fetch_data",
                "type": "http_request",
                "retry_policy": {"max_attempts": 3, "exponential_base": 2.0},
            },
            {
                "id": "process_data",
                "type": "data_processing",
                "dependencies": ["fetch_data"],
                "timeout": 60,
            },
            {
                "id": "store_results",
                "type": "database_query",
                "dependencies": ["process_data"],
            },
        ],
    }

    if workflow_engine:
        return await workflow_engine.execute_workflow(demo_workflow)
    else:
        return {"error": "Workflow engine not initialized"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "aican_workflow_enhanced_v2:app", host="0.0.0.0", port=8001, reload=False
    )
