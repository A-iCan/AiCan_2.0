#!/usr/bin/env python3
"""
AiCan Fly Autonomous Agent Orchestrator - Lite Version
Simplified enterprise-grade multi-agent orchestration without external dependencies
"""
import asyncio
import json
import logging
import os
import queue
import sqlite3
import threading
import time
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import requests

# Set up logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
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
class Task:
    id: str
    type: str
    priority: TaskPriority
    payload: Dict[str, Any]
    created_at: datetime
    deadline: Optional[datetime] = None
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
    endpoint: str
    max_concurrent: int = 3
    current_tasks: List[str] = None
    health_score: float = 100.0
    last_heartbeat: datetime = None

    def __post_init__(self):
        if self.current_tasks is None:
            self.current_tasks = []


class SharedMemoryLite:
    """Simplified shared memory using SQLite"""

    def __init__(self, db_path: str = "aican_memory.db"):
        self.db_path = db_path
        self.init_database()

    def init_database(self):
        """Initialize SQLite database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS agent_memory (
                    agent_id TEXT,
                    context_key TEXT,
                    context_value TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    expires_at TIMESTAMP,
                    PRIMARY KEY (agent_id, context_key)
                );

                CREATE TABLE IF NOT EXISTS shared_knowledge (
                    id TEXT PRIMARY KEY,
                    knowledge_type TEXT,
                    content TEXT,
                    created_by TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS orchestrator_metrics (
                    id TEXT PRIMARY KEY,
                    metric_type TEXT,
                    value TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """
            )

    def store_context(
        self, agent_id: str, key: str, value: Dict[str, Any], ttl_seconds: int = 3600
    ):
        """Store agent context"""
        expires_at = datetime.now() + timedelta(seconds=ttl_seconds)

        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO agent_memory (agent_id, context_key, context_value, expires_at)
                VALUES (?, ?, ?, ?)
            """,
                (agent_id, key, json.dumps(value), expires_at),
            )

    def get_context(self, agent_id: str, key: str) -> Optional[Dict[str, Any]]:
        """Get agent context"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                """
                SELECT context_value FROM agent_memory
                WHERE agent_id = ? AND context_key = ?
                AND (expires_at IS NULL OR expires_at > CURRENT_TIMESTAMP)
            """,
                (agent_id, key),
            )

            row = cursor.fetchone()
            if row:
                return json.loads(row[0])

        return None

    def store_knowledge(
        self, knowledge_type: str, content: Dict[str, Any], created_by: str
    ):
        """Store shared knowledge"""
        knowledge_id = str(uuid.uuid4())

        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO shared_knowledge (id, knowledge_type, content, created_by)
                VALUES (?, ?, ?, ?)
            """,
                (knowledge_id, knowledge_type, json.dumps(content), created_by),
            )

    def store_metrics(self, metric_type: str, value: Dict[str, Any]):
        """Store orchestrator metrics"""
        metric_id = str(uuid.uuid4())

        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO orchestrator_metrics (id, metric_type, value)
                VALUES (?, ?, ?)
            """,
                (metric_id, metric_type, json.dumps(value)),
            )


class EventBusLite:
    """Simplified event bus using threading"""

    def __init__(self):
        self.subscribers: Dict[str, List[Callable]] = {}
        self.event_queue = queue.Queue()
        self.running = False
        self.processor_thread = None

    def subscribe(self, topic: str, callback: Callable):
        """Subscribe to events"""
        if topic not in self.subscribers:
            self.subscribers[topic] = []
        self.subscribers[topic].append(callback)

    def publish(self, topic: str, event: Dict[str, Any]):
        """Publish event"""
        self.event_queue.put((topic, event))

    def start(self):
        """Start event processing"""
        if not self.running:
            self.running = True
            self.processor_thread = threading.Thread(
                target=self._process_events, daemon=True
            )
            self.processor_thread.start()

    def _process_events(self):
        """Process events in background thread"""
        while self.running:
            try:
                topic, event = self.event_queue.get(timeout=1.0)

                if topic in self.subscribers:
                    for callback in self.subscribers[topic]:
                        try:
                            callback(topic, event)
                        except Exception as e:
                            logger.error(f"Error in event callback: {e}")

            except queue.Empty:
                continue
            except Exception as e:
                logger.error(f"Error processing events: {e}")


class AutonomousOrchestratorLite:
    """Simplified autonomous orchestrator"""

    def __init__(self):
        self.agents: Dict[str, Agent] = {}
        self.tasks: Dict[str, Task] = {}
        self.task_queue = queue.Queue()

        # Initialize components
        self.memory = SharedMemoryLite()
        self.event_bus = EventBusLite()

        self.running = False

        # Worker threads
        self.task_processor_thread = None
        self.health_monitor_thread = None
        self.metrics_collector_thread = None

    def initialize(self):
        """Initialize orchestrator"""
        logger.info("🚀 Initializing Autonomous Agent Orchestrator Lite...")

        # Setup event subscriptions
        self.event_bus.subscribe("agent.heartbeat", self._handle_heartbeat)
        self.event_bus.subscribe("agent.task.completed", self._handle_task_completed)
        self.event_bus.subscribe("agent.task.failed", self._handle_task_failed)

        # Start event bus
        self.event_bus.start()

        # Discover existing agents
        self._discover_agents()

        logger.info("✅ Orchestrator initialized successfully")

    def _discover_agents(self):
        """Discover existing autonomous agents"""
        agent_configs = [
            {
                "id": "general_purpose",
                "name": "General Purpose Agent",
                "type": "general",
                "endpoint": "http://localhost:8104",
            },
            {
                "id": "code_quality_researcher",
                "name": "Code Quality Researcher",
                "type": "quality",
                "endpoint": "http://localhost:8102",
            },
            {
                "id": "workflow_manager",
                "name": "Workflow Manager",
                "type": "workflow",
                "endpoint": "http://localhost:8103",
            },
            {
                "id": "email_triage_assessor",
                "name": "Email Triage Assessor",
                "type": "communication",
                "endpoint": "http://localhost:8105",
            },
            {
                "id": "notion_integration",
                "name": "Notion Integration Agent",
                "type": "integration",
                "endpoint": "http://localhost:8106",
            },
        ]

        for config in agent_configs:
            agent = Agent(
                id=config["id"],
                name=config["name"],
                type=config["type"],
                status=AgentStatus.IDLE,
                endpoint=config["endpoint"],
            )

            # Check agent health
            health_score = self._check_agent_health(agent)
            agent.health_score = health_score
            agent.status = AgentStatus.IDLE if health_score > 50 else AgentStatus.ERROR

            self.agents[agent.id] = agent

        logger.info(f"🔍 Discovered {len(self.agents)} autonomous agents")

    def _check_agent_health(self, agent: Agent) -> float:
        """Check agent health"""
        try:
            response = requests.get(f"{agent.endpoint}/health", timeout=5)
            if response.status_code == 200:
                agent.last_heartbeat = datetime.now()
                return 100.0
        except Exception as e:
            logger.warning(f"⚠️ Agent {agent.id} health check failed: {e}")

        return 0.0

    def create_task(
        self,
        task_type: str,
        payload: Dict[str, Any],
        priority: TaskPriority = TaskPriority.NORMAL,
    ) -> str:
        """Create a new task"""
        task_id = str(uuid.uuid4())

        task = Task(
            id=task_id,
            type=task_type,
            priority=priority,
            payload=payload,
            created_at=datetime.now(),
        )

        self.tasks[task_id] = task
        self.task_queue.put(task)

        # Publish event
        self.event_bus.publish(
            "task.created",
            {
                "task_id": task_id,
                "type": task_type,
                "priority": priority.name,
                "created_at": task.created_at.isoformat(),
            },
        )

        logger.info(f"📝 Task created: {task_id} ({task_type})")
        return task_id

    def _assign_task(self, task: Task) -> Optional[Agent]:
        """Assign task to best available agent"""
        best_agent = None
        best_score = 0

        for agent in self.agents.values():
            if agent.status not in [AgentStatus.IDLE, AgentStatus.ACTIVE]:
                continue

            if len(agent.current_tasks) >= agent.max_concurrent:
                continue

            # Calculate suitability score
            score = agent.health_score * 0.6  # Health weight

            # Type match bonus
            if agent.type in task.type.lower():
                score += 30

            # Load balancing
            load_factor = 1 - (len(agent.current_tasks) / agent.max_concurrent)
            score += load_factor * 10

            if score > best_score:
                best_score = score
                best_agent = agent

        if best_agent:
            task.assigned_agent = best_agent.id
            best_agent.current_tasks.append(task.id)
            best_agent.status = AgentStatus.ACTIVE

            # Store task context - convert task to JSON-serializable dict
            task_dict = asdict(task)
            task_dict["priority"] = task.priority.name
            task_dict["created_at"] = task.created_at.isoformat()
            if task.deadline:
                task_dict["deadline"] = task.deadline.isoformat()
            self.memory.store_context(best_agent.id, f"task:{task.id}", task_dict)

            logger.info(f"👨‍💻 Task {task.id} assigned to {best_agent.name}")

        return best_agent

    def _execute_task(self, task: Task, agent: Agent):
        """Execute task on agent"""
        try:
            logger.info(f"⚡ Executing task {task.id} on {agent.name}")

            # Prepare payload
            task_payload = {
                "task_id": task.id,
                "type": task.type,
                "payload": task.payload,
            }

            # Send to agent
            response = requests.post(
                f"{agent.endpoint}/task", json=task_payload, timeout=60
            )

            if response.status_code == 200:
                result = response.json()

                task.status = "completed"
                task.result = result

                # Store result
                self.memory.store_context(agent.id, f"task_result:{task.id}", result)

                # Share knowledge if applicable
                if "knowledge" in result:
                    self.memory.store_knowledge(
                        f"task_result:{task.type}", result["knowledge"], agent.id
                    )

                logger.info(f"✅ Task {task.id} completed successfully")

                # Publish completion event
                self.event_bus.publish(
                    "agent.task.completed",
                    {"agent_id": agent.id, "task_id": task.id, "result": result},
                )

            else:
                error_msg = f"Agent returned status {response.status_code}"
                task.status = "failed"
                task.error = error_msg

                logger.error(f"❌ Task {task.id} failed: {error_msg}")

                self.event_bus.publish(
                    "agent.task.failed",
                    {"agent_id": agent.id, "task_id": task.id, "error": error_msg},
                )

        except Exception as e:
            task.status = "failed"
            task.error = str(e)

            logger.error(f"❌ Task execution failed: {e}")

            self.event_bus.publish(
                "agent.task.failed",
                {"agent_id": agent.id, "task_id": task.id, "error": str(e)},
            )

        finally:
            # Clean up
            if task.id in agent.current_tasks:
                agent.current_tasks.remove(task.id)

            if not agent.current_tasks:
                agent.status = AgentStatus.IDLE

    def _handle_heartbeat(self, topic: str, event: Dict[str, Any]):
        """Handle agent heartbeat"""
        agent_id = event.get("agent_id")
        if agent_id in self.agents:
            self.agents[agent_id].last_heartbeat = datetime.now()
            self.agents[agent_id].health_score = event.get("health_score", 100.0)

    def _handle_task_completed(self, topic: str, event: Dict[str, Any]):
        """Handle task completion"""
        task_id = event.get("task_id")
        if task_id in self.tasks:
            self.tasks[task_id].status = "completed"
            self.tasks[task_id].result = event.get("result")

    def _handle_task_failed(self, topic: str, event: Dict[str, Any]):
        """Handle task failure"""
        task_id = event.get("task_id")
        if task_id in self.tasks:
            self.tasks[task_id].status = "failed"
            self.tasks[task_id].error = event.get("error")

    def start(self):
        """Start the orchestrator"""
        if self.running:
            return

        self.running = True
        logger.info("🚀 Starting Autonomous Agent Orchestrator...")

        # Start worker threads
        self.task_processor_thread = threading.Thread(
            target=self._task_processing_loop, daemon=True
        )
        self.health_monitor_thread = threading.Thread(
            target=self._health_monitoring_loop, daemon=True
        )
        self.metrics_collector_thread = threading.Thread(
            target=self._metrics_collection_loop, daemon=True
        )

        self.task_processor_thread.start()
        self.health_monitor_thread.start()
        self.metrics_collector_thread.start()

        logger.info("✅ Orchestrator started successfully")

        # Create demonstration tasks
        self._create_demo_tasks()

    def _task_processing_loop(self):
        """Main task processing loop"""
        logger.info("🔄 Task processing loop started")

        while self.running:
            try:
                task = self.task_queue.get(timeout=1.0)

                # Assign task to agent
                agent = self._assign_task(task)

                if agent:
                    # Execute task in background thread
                    execution_thread = threading.Thread(
                        target=self._execute_task, args=(task, agent), daemon=True
                    )
                    execution_thread.start()
                else:
                    # Put task back in queue for retry
                    time.sleep(5)
                    self.task_queue.put(task)

            except queue.Empty:
                continue
            except Exception as e:
                logger.error(f"❌ Error in task processing loop: {e}")
                time.sleep(1)

    def _health_monitoring_loop(self):
        """Monitor agent health"""
        logger.info("🏥 Health monitoring loop started")

        while self.running:
            try:
                for agent in self.agents.values():
                    old_health = agent.health_score
                    new_health = self._check_agent_health(agent)

                    if new_health != old_health:
                        agent.health_score = new_health

                        if new_health > 80:
                            agent.status = (
                                AgentStatus.IDLE
                                if not agent.current_tasks
                                else AgentStatus.ACTIVE
                            )
                        elif new_health > 50:
                            agent.status = AgentStatus.ACTIVE
                        else:
                            agent.status = AgentStatus.ERROR

                        self.event_bus.publish(
                            "agent.health.updated",
                            {
                                "agent_id": agent.id,
                                "health_score": new_health,
                                "status": agent.status.value,
                            },
                        )

                time.sleep(30)  # Check every 30 seconds

            except Exception as e:
                logger.error(f"❌ Error in health monitoring: {e}")
                time.sleep(10)

    def _metrics_collection_loop(self):
        """Collect orchestrator metrics"""
        logger.info("📊 Metrics collection loop started")

        while self.running:
            try:
                metrics = {
                    "timestamp": datetime.now().isoformat(),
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

                # Store metrics
                self.memory.store_metrics("orchestrator_status", metrics)

                # Publish metrics
                self.event_bus.publish("orchestrator.metrics", metrics)

                logger.info(
                    f"📊 Metrics: {metrics['agents']['healthy']}/{metrics['agents']['total']} agents healthy, "
                    f"{metrics['tasks']['completed']}/{metrics['tasks']['total']} tasks completed"
                )

                time.sleep(60)  # Collect every minute

            except Exception as e:
                logger.error(f"❌ Error collecting metrics: {e}")
                time.sleep(30)

    def _create_demo_tasks(self):
        """Create demonstration tasks"""
        demo_tasks = [
            {
                "type": "system_health_check",
                "payload": {"component": "all", "deep_scan": True},
                "priority": TaskPriority.HIGH,
            },
            {
                "type": "code_quality_analysis",
                "payload": {"repository": "aican-dev", "branch": "main"},
                "priority": TaskPriority.NORMAL,
            },
            {
                "type": "workflow_optimization",
                "payload": {"target": "ci_cd_pipeline", "focus": "performance"},
                "priority": TaskPriority.NORMAL,
            },
            {
                "type": "content_organization",
                "payload": {"platform": "notion", "action": "optimize_workspace"},
                "priority": TaskPriority.LOW,
            },
            {
                "type": "communication_monitoring",
                "payload": {
                    "channels": ["email", "notifications"],
                    "priority_filter": "high",
                },
                "priority": TaskPriority.NORMAL,
            },
        ]

        for task_config in demo_tasks:
            self.create_task(
                task_config["type"], task_config["payload"], task_config["priority"]
            )

        logger.info(f"🎯 Created {len(demo_tasks)} demonstration tasks")

    def get_status(self) -> Dict[str, Any]:
        """Get orchestrator status"""
        agent_statuses = {}
        for agent_id, agent in self.agents.items():
            agent_statuses[agent_id] = {
                "name": agent.name,
                "status": agent.status.value,
                "health_score": agent.health_score,
                "current_tasks": len(agent.current_tasks),
                "last_heartbeat": agent.last_heartbeat.isoformat()
                if agent.last_heartbeat
                else None,
            }

        task_statuses = {}
        for task_id, task in self.tasks.items():
            task_statuses[task_id] = {
                "type": task.type,
                "status": task.status,
                "priority": task.priority.name,
                "assigned_agent": task.assigned_agent,
                "created_at": task.created_at.isoformat(),
            }

        return {
            "orchestrator_status": "running" if self.running else "stopped",
            "agents": agent_statuses,
            "tasks": task_statuses,
            "queue_size": self.task_queue.qsize(),
        }

    def stop(self):
        """Stop orchestrator"""
        logger.info("🛑 Stopping Autonomous Agent Orchestrator...")
        self.running = False

        # Wait for threads to finish
        if self.task_processor_thread and self.task_processor_thread.is_alive():
            self.task_processor_thread.join(timeout=5)

        logger.info("✅ Orchestrator stopped")


def main():
    """Main entry point"""
    orchestrator = AutonomousOrchestratorLite()

    try:
        orchestrator.initialize()
        orchestrator.start()

        logger.info("🎯 Orchestrator running autonomously. Press Ctrl+C to stop.")

        # Keep running and show status updates
        while True:
            time.sleep(10)
            status = orchestrator.get_status()
            healthy_agents = sum(
                1 for a in status["agents"].values() if a["health_score"] > 80
            )
            total_agents = len(status["agents"])
            completed_tasks = sum(
                1 for t in status["tasks"].values() if t["status"] == "completed"
            )
            total_tasks = len(status["tasks"])

            logger.info(
                f"🔄 Status: {healthy_agents}/{total_agents} agents healthy, "
                f"{completed_tasks}/{total_tasks} tasks completed, "
                f"queue: {status['queue_size']}"
            )

    except KeyboardInterrupt:
        logger.info("👋 Shutdown requested")
    except Exception as e:
        logger.error(f"❌ Orchestrator error: {e}")
    finally:
        orchestrator.stop()


if __name__ == "__main__":
    main()
