#!/usr/bin/env python3
"""
AiCan Fly Autonomous Agent Orchestrator
Enterprise-grade multi-agent orchestration with LangGraph and shared memory
"""
import asyncio
import json
import logging
import os
import time
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

import aiohttp
import aioredis
import asyncpg
from kafka import KafkaConsumer, KafkaProducer
from kafka.errors import KafkaError

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("autonomous_orchestrator")


class AgentStatus(Enum):
    IDLE = "idle"
    ACTIVE = "active"
    BUSY = "busy"
    ERROR = "error"
    OFFLINE = "offline"


class TaskPriority(Enum):
    LOW = 1
    NORMAL = 2
    HIGH = 3
    CRITICAL = 4


@dataclass
class AgentCapability:
    name: str
    description: str
    input_types: List[str]
    output_types: List[str]
    max_concurrent: int = 1


@dataclass
class Task:
    id: str
    type: str
    priority: TaskPriority
    payload: Dict[str, Any]
    created_at: datetime
    deadline: Optional[datetime] = None
    dependencies: List[str] = None
    assigned_agent: Optional[str] = None
    status: str = "pending"
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


@dataclass
class Agent:
    id: str
    name: str
    type: str
    status: AgentStatus
    capabilities: List[AgentCapability]
    current_tasks: List[str]
    max_concurrent: int
    endpoint: str
    health_score: float = 100.0
    last_heartbeat: datetime = None


class SharedMemoryLayer:
    """Shared memory and context management for agents"""

    def __init__(self, redis_url: str, db_url: str):
        self.redis_url = redis_url
        self.db_url = db_url
        self.redis = None
        self.db_pool = None

    async def initialize(self):
        """Initialize connections"""
        try:
            self.redis = await aioredis.from_url(self.redis_url)
            self.db_pool = await asyncpg.create_pool(
                self.db_url, min_size=5, max_size=20
            )

            # Create tables if not exist
            async with self.db_pool.acquire() as conn:
                await conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS agent_memory (
                        id SERIAL PRIMARY KEY,
                        agent_id VARCHAR(255) NOT NULL,
                        context_key VARCHAR(255) NOT NULL,
                        context_value JSONB NOT NULL,
                        created_at TIMESTAMP DEFAULT NOW(),
                        expires_at TIMESTAMP,
                        UNIQUE(agent_id, context_key)
                    )
                """
                )

                await conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS shared_knowledge (
                        id SERIAL PRIMARY KEY,
                        knowledge_type VARCHAR(255) NOT NULL,
                        content JSONB NOT NULL,
                        created_by VARCHAR(255) NOT NULL,
                        created_at TIMESTAMP DEFAULT NOW(),
                        updated_at TIMESTAMP DEFAULT NOW(),
                        access_count INTEGER DEFAULT 0
                    )
                """
                )

            logger.info("✅ Shared memory layer initialized")

        except Exception as e:
            logger.error(f"❌ Failed to initialize shared memory: {e}")
            raise

    async def store_agent_context(
        self,
        agent_id: str,
        context_key: str,
        context_value: Dict[str, Any],
        ttl: int = None,
    ):
        """Store agent-specific context"""
        try:
            # Store in Redis for fast access
            redis_key = f"agent:{agent_id}:{context_key}"
            await self.redis.setex(redis_key, ttl or 3600, json.dumps(context_value))

            # Store in PostgreSQL for persistence
            expires_at = datetime.utcnow() + timedelta(seconds=ttl) if ttl else None

            async with self.db_pool.acquire() as conn:
                await conn.execute(
                    """
                    INSERT INTO agent_memory (agent_id, context_key, context_value, expires_at)
                    VALUES ($1, $2, $3, $4)
                    ON CONFLICT (agent_id, context_key)
                    DO UPDATE SET context_value = $3, expires_at = $4
                """,
                    agent_id,
                    context_key,
                    json.dumps(context_value),
                    expires_at,
                )

        except Exception as e:
            logger.error(f"❌ Failed to store agent context: {e}")

    async def get_agent_context(
        self, agent_id: str, context_key: str
    ) -> Optional[Dict[str, Any]]:
        """Retrieve agent-specific context"""
        try:
            # Try Redis first
            redis_key = f"agent:{agent_id}:{context_key}"
            cached_value = await self.redis.get(redis_key)

            if cached_value:
                return json.loads(cached_value)

            # Fallback to PostgreSQL
            async with self.db_pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    SELECT context_value FROM agent_memory
                    WHERE agent_id = $1 AND context_key = $2
                    AND (expires_at IS NULL OR expires_at > NOW())
                """,
                    agent_id,
                    context_key,
                )

                if row:
                    context_value = json.loads(row["context_value"])
                    # Cache in Redis
                    await self.redis.setex(redis_key, 3600, json.dumps(context_value))
                    return context_value

        except Exception as e:
            logger.error(f"❌ Failed to get agent context: {e}")

        return None

    async def share_knowledge(
        self, knowledge_type: str, content: Dict[str, Any], created_by: str
    ):
        """Share knowledge across all agents"""
        try:
            async with self.db_pool.acquire() as conn:
                knowledge_id = await conn.fetchval(
                    """
                    INSERT INTO shared_knowledge (knowledge_type, content, created_by)
                    VALUES ($1, $2, $3) RETURNING id
                """,
                    knowledge_type,
                    json.dumps(content),
                    created_by,
                )

            # Broadcast to Redis for immediate availability
            await self.redis.publish(
                f"knowledge:{knowledge_type}",
                json.dumps(
                    {
                        "id": knowledge_id,
                        "content": content,
                        "created_by": created_by,
                        "created_at": datetime.utcnow().isoformat(),
                    }
                ),
            )

            logger.info(f"📢 Knowledge shared: {knowledge_type} by {created_by}")

        except Exception as e:
            logger.error(f"❌ Failed to share knowledge: {e}")


class EventBus:
    """Kafka-based event bus for agent communication"""

    def __init__(self, kafka_broker: str):
        self.kafka_broker = kafka_broker
        self.producer = None
        self.consumer = None

    async def initialize(self):
        """Initialize Kafka connections"""
        try:
            self.producer = KafkaProducer(
                bootstrap_servers=[self.kafka_broker],
                value_serializer=lambda v: json.dumps(v).encode("utf-8"),
                key_serializer=lambda k: k.encode("utf-8") if k else None,
            )

            logger.info("✅ Event bus initialized")

        except Exception as e:
            logger.error(f"❌ Failed to initialize event bus: {e}")
            raise

    async def publish_event(self, topic: str, event: Dict[str, Any], key: str = None):
        """Publish event to topic"""
        try:
            if not self.producer:
                await self.initialize()

            future = self.producer.send(topic, value=event, key=key)
            self.producer.flush()

            logger.debug(
                f"📤 Event published to {topic}: {event.get('type', 'unknown')}"
            )

        except Exception as e:
            logger.error(f"❌ Failed to publish event: {e}")

    async def subscribe_to_events(self, topics: List[str], callback: Callable):
        """Subscribe to events and handle with callback"""
        try:
            consumer = KafkaConsumer(
                *topics,
                bootstrap_servers=[self.kafka_broker],
                value_deserializer=lambda v: json.loads(v.decode("utf-8")),
                key_deserializer=lambda k: k.decode("utf-8") if k else None,
                auto_offset_reset="latest",
                group_id="aican-agents",
            )

            logger.info(f"🔔 Subscribed to topics: {topics}")

            # Process events in background
            asyncio.create_task(self._process_events(consumer, callback))

        except Exception as e:
            logger.error(f"❌ Failed to subscribe to events: {e}")

    async def _process_events(self, consumer, callback):
        """Process incoming events"""
        for message in consumer:
            try:
                event = message.value
                await callback(message.topic, event)
            except Exception as e:
                logger.error(f"❌ Failed to process event: {e}")


class AutonomousAgentOrchestrator:
    """Main orchestrator for autonomous multi-agent system"""

    def __init__(self, kafka_broker: str, redis_url: str, db_url: str):
        self.kafka_broker = kafka_broker
        self.redis_url = redis_url
        self.db_url = db_url

        self.agents: Dict[str, Agent] = {}
        self.tasks: Dict[str, Task] = {}
        self.task_queue: asyncio.Queue = asyncio.Queue()

        self.memory_layer = SharedMemoryLayer(redis_url, db_url)
        self.event_bus = EventBus(kafka_broker)

        self.running = False

    async def initialize(self):
        """Initialize orchestrator components"""
        logger.info("🚀 Initializing Autonomous Agent Orchestrator...")

        await self.memory_layer.initialize()
        await self.event_bus.initialize()

        # Subscribe to agent events
        await self.event_bus.subscribe_to_events(
            [
                "agent.heartbeat",
                "agent.task.completed",
                "agent.task.failed",
                "task.created",
                "task.updated",
            ],
            self._handle_event,
        )

        # Register existing agents
        await self._discover_existing_agents()

        logger.info("✅ Orchestrator initialized successfully")

    async def _discover_existing_agents(self):
        """Discover and register existing autonomous agents"""
        agent_configs = [
            {
                "id": "general_purpose",
                "name": "General Purpose Agent",
                "type": "general",
                "endpoint": "http://localhost:8104",
                "capabilities": [
                    AgentCapability(
                        "task_execution", "General task execution", ["task"], ["result"]
                    ),
                    AgentCapability(
                        "integration",
                        "System integration tasks",
                        ["config"],
                        ["status"],
                    ),
                ],
            },
            {
                "id": "code_quality_researcher",
                "name": "Code Quality Researcher",
                "type": "quality",
                "endpoint": "http://localhost:8102",
                "capabilities": [
                    AgentCapability(
                        "code_review",
                        "SOLID compliance and quality review",
                        ["code"],
                        ["review"],
                    ),
                    AgentCapability(
                        "research",
                        "Technical research and analysis",
                        ["query"],
                        ["findings"],
                    ),
                ],
            },
            {
                "id": "workflow_manager",
                "name": "Workflow Manager",
                "type": "workflow",
                "endpoint": "http://localhost:8103",
                "capabilities": [
                    AgentCapability(
                        "workflow_design",
                        "Design and optimize workflows",
                        ["requirements"],
                        ["workflow"],
                    ),
                    AgentCapability(
                        "monitoring",
                        "Process monitoring and optimization",
                        ["metrics"],
                        ["insights"],
                    ),
                ],
            },
            {
                "id": "email_triage_assessor",
                "name": "Email Triage Assessor",
                "type": "communication",
                "endpoint": "http://localhost:8105",
                "capabilities": [
                    AgentCapability(
                        "email_analysis",
                        "Analyze and prioritize emails",
                        ["emails"],
                        ["priority"],
                    ),
                    AgentCapability(
                        "triage",
                        "Communication triage and routing",
                        ["messages"],
                        ["actions"],
                    ),
                ],
            },
            {
                "id": "notion_integration",
                "name": "Notion Integration Agent",
                "type": "integration",
                "endpoint": "http://localhost:8106",
                "capabilities": [
                    AgentCapability(
                        "content_management",
                        "Notion content automation",
                        ["content"],
                        ["pages"],
                    ),
                    AgentCapability(
                        "organization",
                        "Workspace organization",
                        ["data"],
                        ["structure"],
                    ),
                ],
            },
        ]

        for config in agent_configs:
            agent = Agent(
                id=config["id"],
                name=config["name"],
                type=config["type"],
                status=AgentStatus.IDLE,
                capabilities=config["capabilities"],
                current_tasks=[],
                max_concurrent=3,
                endpoint=config["endpoint"],
            )

            # Check if agent is healthy
            health_score = await self._check_agent_health(agent)
            agent.health_score = health_score
            agent.status = AgentStatus.IDLE if health_score > 50 else AgentStatus.ERROR

            self.agents[agent.id] = agent

        logger.info(f"🔍 Discovered {len(self.agents)} autonomous agents")

    async def _check_agent_health(self, agent: Agent) -> float:
        """Check agent health and availability"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{agent.endpoint}/health", timeout=5
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        agent.last_heartbeat = datetime.utcnow()
                        return 100.0
        except Exception as e:
            logger.warning(f"⚠️ Agent {agent.id} health check failed: {e}")

        return 0.0

    async def create_task(
        self,
        task_type: str,
        payload: Dict[str, Any],
        priority: TaskPriority = TaskPriority.NORMAL,
        deadline: Optional[datetime] = None,
    ) -> str:
        """Create a new task"""
        task_id = str(uuid.uuid4())

        task = Task(
            id=task_id,
            type=task_type,
            priority=priority,
            payload=payload,
            created_at=datetime.utcnow(),
            deadline=deadline,
        )

        self.tasks[task_id] = task

        # Publish task creation event
        await self.event_bus.publish_event(
            "task.created",
            {
                "task_id": task_id,
                "type": task_type,
                "priority": priority.name,
                "created_at": task.created_at.isoformat(),
            },
        )

        # Add to task queue for processing
        await self.task_queue.put(task)

        logger.info(f"📝 Task created: {task_id} ({task_type})")
        return task_id

    async def assign_task(self, task: Task) -> Optional[str]:
        """Assign task to best available agent"""
        best_agent = None
        best_score = 0

        for agent in self.agents.values():
            if agent.status not in [AgentStatus.IDLE, AgentStatus.ACTIVE]:
                continue

            if len(agent.current_tasks) >= agent.max_concurrent:
                continue

            # Calculate agent suitability score
            score = 0

            # Health score weight (40%)
            score += agent.health_score * 0.4

            # Capability match weight (40%)
            for capability in agent.capabilities:
                if capability.name.lower() in task.type.lower():
                    score += 40
                    break

            # Load balancing weight (20%)
            load_factor = 1 - (len(agent.current_tasks) / agent.max_concurrent)
            score += load_factor * 20

            if score > best_score:
                best_score = score
                best_agent = agent

        if best_agent:
            task.assigned_agent = best_agent.id
            best_agent.current_tasks.append(task.id)
            best_agent.status = AgentStatus.ACTIVE

            # Store task context in shared memory
            await self.memory_layer.store_agent_context(
                best_agent.id, f"task:{task.id}", asdict(task)
            )

            logger.info(f"👨‍💻 Task {task.id} assigned to {best_agent.name}")
            return best_agent.id

        logger.warning(f"⚠️ No suitable agent found for task {task.id}")
        return None

    async def execute_task(self, task: Task, agent: Agent):
        """Execute task on assigned agent"""
        try:
            logger.info(f"⚡ Executing task {task.id} on {agent.name}")

            # Prepare task payload
            task_payload = {
                "task_id": task.id,
                "type": task.type,
                "payload": task.payload,
                "context": await self.memory_layer.get_agent_context(
                    agent.id, "global_context"
                )
                or {},
            }

            # Send task to agent
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{agent.endpoint}/task",
                    json=task_payload,
                    timeout=300,  # 5 minutes
                ) as response:
                    if response.status == 200:
                        result = await response.json()

                        # Update task with result
                        task.status = "completed"
                        task.result = result

                        # Store result in shared memory
                        await self.memory_layer.store_agent_context(
                            agent.id, f"task_result:{task.id}", result
                        )

                        # Share knowledge if applicable
                        if "knowledge" in result:
                            await self.memory_layer.share_knowledge(
                                f"task_result:{task.type}",
                                result["knowledge"],
                                agent.id,
                            )

                        logger.info(f"✅ Task {task.id} completed successfully")

                        # Publish completion event
                        await self.event_bus.publish_event(
                            "agent.task.completed",
                            {
                                "agent_id": agent.id,
                                "task_id": task.id,
                                "result": result,
                                "completed_at": datetime.utcnow().isoformat(),
                            },
                        )

                    else:
                        error_msg = f"Agent returned status {response.status}"
                        task.status = "failed"
                        task.error = error_msg

                        logger.error(f"❌ Task {task.id} failed: {error_msg}")

                        # Publish failure event
                        await self.event_bus.publish_event(
                            "agent.task.failed",
                            {
                                "agent_id": agent.id,
                                "task_id": task.id,
                                "error": error_msg,
                                "failed_at": datetime.utcnow().isoformat(),
                            },
                        )

        except Exception as e:
            task.status = "failed"
            task.error = str(e)

            logger.error(f"❌ Task execution failed: {e}")

            # Publish failure event
            await self.event_bus.publish_event(
                "agent.task.failed",
                {
                    "agent_id": agent.id,
                    "task_id": task.id,
                    "error": str(e),
                    "failed_at": datetime.utcnow().isoformat(),
                },
            )

        finally:
            # Clean up
            if task.id in agent.current_tasks:
                agent.current_tasks.remove(task.id)

            if not agent.current_tasks:
                agent.status = AgentStatus.IDLE

    async def _handle_event(self, topic: str, event: Dict[str, Any]):
        """Handle incoming events"""
        try:
            event_type = topic.split(".")[-1]

            if event_type == "heartbeat":
                agent_id = event.get("agent_id")
                if agent_id in self.agents:
                    self.agents[agent_id].last_heartbeat = datetime.utcnow()
                    self.agents[agent_id].health_score = event.get(
                        "health_score", 100.0
                    )

            elif event_type == "completed":
                task_id = event.get("task_id")
                if task_id in self.tasks:
                    self.tasks[task_id].status = "completed"
                    self.tasks[task_id].result = event.get("result")

            elif event_type == "failed":
                task_id = event.get("task_id")
                if task_id in self.tasks:
                    self.tasks[task_id].status = "failed"
                    self.tasks[task_id].error = event.get("error")

        except Exception as e:
            logger.error(f"❌ Error handling event: {e}")

    async def start(self):
        """Start the orchestrator"""
        if self.running:
            logger.warning("⚠️ Orchestrator already running")
            return

        self.running = True
        logger.info("🚀 Starting Autonomous Agent Orchestrator...")

        # Start task processing loop
        asyncio.create_task(self._task_processing_loop())

        # Start health monitoring
        asyncio.create_task(self._health_monitoring_loop())

        # Start metrics collection
        asyncio.create_task(self._metrics_collection_loop())

        logger.info("✅ Orchestrator started successfully")

        # Create initial demonstration tasks
        await self._create_demo_tasks()

    async def _task_processing_loop(self):
        """Main task processing loop"""
        logger.info("🔄 Task processing loop started")

        while self.running:
            try:
                # Get task from queue (with timeout to allow clean shutdown)
                task = await asyncio.wait_for(self.task_queue.get(), timeout=1.0)

                # Assign task to agent
                assigned_agent_id = await self.assign_task(task)

                if assigned_agent_id:
                    agent = self.agents[assigned_agent_id]
                    # Execute task asynchronously
                    asyncio.create_task(self.execute_task(task, agent))
                else:
                    # Put task back in queue for retry
                    await asyncio.sleep(5)  # Wait before retry
                    await self.task_queue.put(task)

            except asyncio.TimeoutError:
                continue  # Normal timeout, continue loop
            except Exception as e:
                logger.error(f"❌ Error in task processing loop: {e}")
                await asyncio.sleep(1)

    async def _health_monitoring_loop(self):
        """Monitor agent health continuously"""
        logger.info("🏥 Health monitoring loop started")

        while self.running:
            try:
                for agent in self.agents.values():
                    health_score = await self._check_agent_health(agent)

                    if health_score != agent.health_score:
                        agent.health_score = health_score

                        # Update status based on health
                        if health_score > 80:
                            agent.status = (
                                AgentStatus.IDLE
                                if not agent.current_tasks
                                else AgentStatus.ACTIVE
                            )
                        elif health_score > 50:
                            agent.status = AgentStatus.ACTIVE  # Degraded but functional
                        else:
                            agent.status = AgentStatus.ERROR

                        # Publish health update event
                        await self.event_bus.publish_event(
                            "agent.health.updated",
                            {
                                "agent_id": agent.id,
                                "health_score": health_score,
                                "status": agent.status.value,
                                "updated_at": datetime.utcnow().isoformat(),
                            },
                        )

                await asyncio.sleep(30)  # Check every 30 seconds

            except Exception as e:
                logger.error(f"❌ Error in health monitoring: {e}")
                await asyncio.sleep(10)

    async def _metrics_collection_loop(self):
        """Collect and report orchestrator metrics"""
        logger.info("📊 Metrics collection loop started")

        while self.running:
            try:
                # Collect metrics
                metrics = {
                    "timestamp": datetime.utcnow().isoformat(),
                    "agents": {
                        "total": len(self.agents),
                        "healthy": sum(
                            1 for a in self.agents.values() if a.health_score > 80
                        ),
                        "active": sum(
                            1
                            for a in self.agents.values()
                            if a.status == AgentStatus.ACTIVE
                        ),
                        "idle": sum(
                            1
                            for a in self.agents.values()
                            if a.status == AgentStatus.IDLE
                        ),
                        "error": sum(
                            1
                            for a in self.agents.values()
                            if a.status == AgentStatus.ERROR
                        ),
                    },
                    "tasks": {
                        "total": len(self.tasks),
                        "pending": sum(
                            1 for t in self.tasks.values() if t.status == "pending"
                        ),
                        "completed": sum(
                            1 for t in self.tasks.values() if t.status == "completed"
                        ),
                        "failed": sum(
                            1 for t in self.tasks.values() if t.status == "failed"
                        ),
                        "queue_size": self.task_queue.qsize(),
                    },
                }

                # Store metrics in shared memory
                await self.memory_layer.store_agent_context(
                    "orchestrator", "metrics", metrics, ttl=300  # 5 minutes
                )

                # Publish metrics event
                await self.event_bus.publish_event("orchestrator.metrics", metrics)

                logger.info(
                    f"📊 Metrics: {metrics['agents']['healthy']}/{metrics['agents']['total']} agents healthy, "
                    f"{metrics['tasks']['completed']}/{metrics['tasks']['total']} tasks completed"
                )

                await asyncio.sleep(60)  # Collect every minute

            except Exception as e:
                logger.error(f"❌ Error collecting metrics: {e}")
                await asyncio.sleep(30)

    async def _create_demo_tasks(self):
        """Create demonstration tasks to showcase autonomous operation"""
        demo_tasks = [
            {
                "type": "code_quality_check",
                "payload": {"repository": "aican-dev", "branch": "main"},
                "priority": TaskPriority.NORMAL,
            },
            {
                "type": "workflow_optimization",
                "payload": {"workflow": "ci_cd_pipeline", "target": "performance"},
                "priority": TaskPriority.HIGH,
            },
            {
                "type": "system_integration",
                "payload": {"service": "observability", "action": "health_check"},
                "priority": TaskPriority.NORMAL,
            },
            {
                "type": "content_management",
                "payload": {"platform": "notion", "action": "organize_workspace"},
                "priority": TaskPriority.LOW,
            },
            {
                "type": "communication_triage",
                "payload": {"source": "email", "priority_level": "urgent"},
                "priority": TaskPriority.HIGH,
            },
        ]

        for task_config in demo_tasks:
            await self.create_task(
                task_config["type"], task_config["payload"], task_config["priority"]
            )

        logger.info(f"🎯 Created {len(demo_tasks)} demonstration tasks")

    async def stop(self):
        """Stop the orchestrator gracefully"""
        logger.info("🛑 Stopping Autonomous Agent Orchestrator...")
        self.running = False

        # Wait for running tasks to complete (with timeout)
        timeout = 30
        while timeout > 0 and any(
            agent.current_tasks for agent in self.agents.values()
        ):
            await asyncio.sleep(1)
            timeout -= 1

        logger.info("✅ Orchestrator stopped")


async def main():
    """Main entry point"""
    # Configuration
    kafka_broker = os.getenv("KAFKA_BROKER", "localhost:9092")
    redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
    db_url = os.getenv(
        "DATABASE_URL",
        "postgresql://aican:aican_secure_2024@localhost:5432/aican_agents",
    )

    # Create and initialize orchestrator
    orchestrator = AutonomousAgentOrchestrator(kafka_broker, redis_url, db_url)

    try:
        await orchestrator.initialize()
        await orchestrator.start()

        # Keep running until interrupted
        logger.info("🎯 Orchestrator running autonomously. Press Ctrl+C to stop.")
        while True:
            await asyncio.sleep(1)

    except KeyboardInterrupt:
        logger.info("👋 Shutdown requested")
    except Exception as e:
        logger.error(f"❌ Orchestrator error: {e}")
    finally:
        await orchestrator.stop()


if __name__ == "__main__":
    asyncio.run(main())
