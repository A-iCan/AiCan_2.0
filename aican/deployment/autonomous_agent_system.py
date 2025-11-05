"""
Autonomous Agent Deployment System

This module provides a complete autonomous deployment system for all AiCan agents,
enabling them to run independently with service discovery, health monitoring,
auto-restart capabilities, and distributed coordination.

Chain of Command: All agent operations follow Claude Code → Tu Agent → User approval flow.
Tu Agent has primary approval authority for deployment and system operations.
"""

import asyncio
import json
import logging
import signal
import sys
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional, Set

# Handle aioredis Python 3.13 compatibility
try:
    import redis.asyncio as aioredis
except ImportError:
    try:
        import aioredis
    except (ImportError, TypeError):
        # Fallback: Redis not available
        aioredis = None

import psutil
import uvicorn
from fastapi import BackgroundTasks, FastAPI, HTTPException
from pydantic import BaseModel

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent.parent))

from aican.agents.registry import AGENT_REGISTRY, create_agent
from aican.state.models import create_initial_state

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class AgentConfig(BaseModel):
    """Configuration for an autonomous agent"""

    agent_type: str
    enabled: bool = True
    port: int
    health_check_interval: int = 30
    max_concurrent_tasks: int = 5
    auto_restart: bool = True
    restart_delay: int = 5
    resource_limits: Dict[str, Any] = {"max_memory_mb": 512, "max_cpu_percent": 50}


class TaskRequest(BaseModel):
    """Task request model"""

    task_id: str
    description: str
    priority: str = "medium"
    metadata: Dict[str, Any] = {}


class AgentStatus(BaseModel):
    """Agent status model"""

    agent_type: str
    status: str
    uptime: float
    tasks_completed: int
    tasks_failed: int
    current_tasks: int
    resource_usage: Dict[str, float]
    last_health_check: str


class AutonomousAgent:
    """Autonomous agent wrapper with health monitoring and auto-restart"""

    def __init__(self, agent_type: str, config: AgentConfig):
        self.agent_type = agent_type
        self.config = config
        self.agent = None
        self.app = None
        self.server = None
        self.redis = None
        self.running = False
        self.start_time = datetime.now()
        self.tasks_completed = 0
        self.tasks_failed = 0
        self.current_tasks: Set[str] = set()
        self.task_queue = asyncio.Queue()
        self.health_check_task = None
        self.worker_tasks = []

    async def initialize(self):
        """Initialize the autonomous agent"""
        try:
            # Create agent instance
            self.agent = create_agent(self.agent_type)

            # Initialize Redis connection (redis.asyncio API) - optional
            try:
                if aioredis:
                    self.redis = aioredis.from_url("redis://localhost", decode_responses=True)
                else:
                    self.redis = None
            except Exception as e:
                logger.warning(f"Redis not available: {e}. Continuing without service discovery.")
                self.redis = None

            # Register agent in service registry (if Redis available)
            if self.redis:
                await self._register_agent()

            # Initialize FastAPI app
            self._setup_api()

            logger.info(f"Initialized {self.agent_type} agent")

        except Exception as e:
            logger.error(f"Failed to initialize {self.agent_type}: {e}")
            raise

    def _setup_api(self):
        """Set up FastAPI endpoints for the agent"""

        @asynccontextmanager
        async def lifespan(app: FastAPI):
            # Startup
            yield
            # Shutdown
            await self.shutdown()

        self.app = FastAPI(title=f"{self.agent_type.title()} Agent API", lifespan=lifespan)

        @self.app.post("/task")
        async def submit_task(task: TaskRequest, background_tasks: BackgroundTasks):
            """Submit a task to the agent"""
            if len(self.current_tasks) >= self.config.max_concurrent_tasks:
                raise HTTPException(status_code=503, detail="Agent at capacity")

            # Add task to queue
            await self.task_queue.put(task)
            self.current_tasks.add(task.task_id)

            return {"task_id": task.task_id, "status": "queued", "agent": self.agent_type}

        @self.app.get("/status")
        async def get_status():
            """Get agent status"""
            return self._get_status()

        @self.app.get("/health")
        async def health_check():
            """Health check endpoint"""
            if not self.running:
                raise HTTPException(status_code=503, detail="Agent not running")

            # Check resource usage
            resource_usage = self._get_resource_usage()
            if resource_usage["memory_mb"] > self.config.resource_limits["max_memory_mb"]:
                raise HTTPException(status_code=503, detail="Memory limit exceeded")

            return {"status": "healthy", "agent": self.agent_type}

        @self.app.post("/shutdown")
        async def shutdown():
            """Graceful shutdown"""
            await self.shutdown()
            return {"status": "shutting down"}

    async def start(self):
        """Start the autonomous agent"""
        try:
            self.running = True

            # Start worker tasks
            for i in range(self.config.max_concurrent_tasks):
                task = asyncio.create_task(self._process_tasks())
                self.worker_tasks.append(task)

            # Start health monitoring
            self.health_check_task = asyncio.create_task(self._health_monitor())

            # Start API server
            config = uvicorn.Config(
                app=self.app, host="0.0.0.0", port=self.config.port, log_level="info"
            )
            self.server = uvicorn.Server(config)

            logger.info(f"Starting {self.agent_type} agent on port {self.config.port}")
            await self.server.serve()

        except Exception as e:
            logger.error(f"Failed to start {self.agent_type}: {e}")
            await self.shutdown()
            raise

    async def shutdown(self):
        """Graceful shutdown"""
        logger.info(f"Shutting down {self.agent_type} agent")
        self.running = False

        # Cancel health monitoring
        if self.health_check_task:
            self.health_check_task.cancel()

        # Cancel worker tasks
        for task in self.worker_tasks:
            task.cancel()

        # Wait for current tasks to complete
        await asyncio.gather(*self.worker_tasks, return_exceptions=True)

        # Deregister from service registry
        if self.redis:
            await self._deregister_agent()
            await self.redis.aclose()

        # Stop server
        if self.server:
            await self.server.shutdown()

    async def _process_tasks(self):
        """Process tasks from the queue"""
        while self.running:
            try:
                # Get task from queue with timeout
                task = await asyncio.wait_for(self.task_queue.get(), timeout=1.0)

                # Create state for task
                state = create_initial_state(task.task_id, task.description)
                state["metadata"].update(task.metadata)

                # Execute agent
                logger.info(f"{self.agent_type} processing task {task.task_id}")
                result = await self.agent.run(state)

                if result["success"]:
                    self.tasks_completed += 1
                    await self._publish_result(task.task_id, result)
                else:
                    self.tasks_failed += 1
                    await self._publish_error(task.task_id, result.get("error"))

                # Remove from current tasks
                self.current_tasks.discard(task.task_id)

            except asyncio.TimeoutError:
                continue
            except Exception as e:
                logger.error(f"Error processing task: {e}")
                self.tasks_failed += 1

    async def _health_monitor(self):
        """Monitor agent health and restart if needed"""
        while self.running:
            try:
                await asyncio.sleep(self.config.health_check_interval)

                # Check resource usage
                resource_usage = self._get_resource_usage()

                # Update health status in Redis
                await self._update_health_status(resource_usage)

                # Check if restart needed
                if self._should_restart(resource_usage):
                    logger.warning(f"Restarting {self.agent_type} due to resource limits")
                    if self.config.auto_restart:
                        await self._restart()

            except Exception as e:
                logger.error(f"Health monitor error: {e}")

    def _get_resource_usage(self) -> Dict[str, float]:
        """Get current resource usage"""
        process = psutil.Process()
        return {
            "memory_mb": process.memory_info().rss / 1024 / 1024,
            "cpu_percent": process.cpu_percent(interval=1),
            "num_threads": process.num_threads(),
            "open_files": len(process.open_files()),
        }

    def _should_restart(self, resource_usage: Dict[str, float]) -> bool:
        """Check if agent should be restarted"""
        limits = self.config.resource_limits

        if resource_usage["memory_mb"] > limits["max_memory_mb"]:
            return True

        if resource_usage["cpu_percent"] > limits["max_cpu_percent"]:
            return True

        return False

    async def _restart(self):
        """Restart the agent"""
        logger.info(f"Restarting {self.agent_type} agent")

        # Wait for current tasks
        while self.current_tasks:
            await asyncio.sleep(1)

        # Re-initialize agent
        self.agent = create_agent(self.agent_type)

        # Reset counters
        self.start_time = datetime.now()
        self.tasks_completed = 0
        self.tasks_failed = 0

    def _get_status(self) -> AgentStatus:
        """Get current agent status"""
        uptime = (datetime.now() - self.start_time).total_seconds()

        return AgentStatus(
            agent_type=self.agent_type,
            status="running" if self.running else "stopped",
            uptime=uptime,
            tasks_completed=self.tasks_completed,
            tasks_failed=self.tasks_failed,
            current_tasks=len(self.current_tasks),
            resource_usage=self._get_resource_usage(),
            last_health_check=datetime.now().isoformat(),
        )

    async def _register_agent(self):
        """Register agent in service registry (gracefully handle Redis unavailability)"""
        try:
            agent_info = {
                "type": self.agent_type,
                "host": "localhost",
                "port": self.config.port,
                "status": "running",
                "registered_at": datetime.now().isoformat(),
            }

            await self.redis.setex(
                f"agent:{self.agent_type}", 300, json.dumps(agent_info)  # 5 minute TTL
            )
            logger.info(f"Registered {self.agent_type} in service registry")
        except Exception as e:
            logger.warning(f"Service registry unavailable for {self.agent_type}: {e}")
            # Continue without service registry
            pass

    async def _deregister_agent(self):
        """Remove agent from service registry (gracefully handle Redis unavailability)"""
        try:
            await self.redis.delete(f"agent:{self.agent_type}")
            logger.info(f"Deregistered {self.agent_type} from service registry")
        except Exception as e:
            logger.warning(f"Could not deregister {self.agent_type}: {e}")
            pass

    async def _update_health_status(self, resource_usage: Dict[str, float]):
        """Update health status in Redis (gracefully handle Redis unavailability)"""
        if not self.redis:
            return  # Skip if Redis not available
            
        try:
            health_info = {
                "status": "healthy",
                "resource_usage": resource_usage,
                "tasks_completed": self.tasks_completed,
                "tasks_failed": self.tasks_failed,
                "current_tasks": len(self.current_tasks),
                "timestamp": datetime.now().isoformat(),
            }

            await self.redis.setex(
                f"health:{self.agent_type}", 60, json.dumps(health_info)  # 1 minute TTL
            )
        except Exception as e:
            logger.warning(f"Could not update health status for {self.agent_type}: {e}")
            pass

    async def _publish_result(self, task_id: str, result: Dict[str, Any]):
        """Publish task result to Redis"""
        await self.redis.publish(
            f"task_result:{task_id}",
            json.dumps(
                {
                    "task_id": task_id,
                    "agent": self.agent_type,
                    "result": result,
                    "timestamp": datetime.now().isoformat(),
                }
            ),
        )

    async def _publish_error(self, task_id: str, error: str):
        """Publish task error to Redis"""
        await self.redis.publish(
            f"task_error:{task_id}",
            json.dumps(
                {
                    "task_id": task_id,
                    "agent": self.agent_type,
                    "error": error,
                    "timestamp": datetime.now().isoformat(),
                }
            ),
        )


class AutonomousAgentManager:
    """Manager for all autonomous agents"""

    def __init__(self, config_path: Optional[str] = None):
        self.agents: Dict[str, AutonomousAgent] = {}
        self.config = self._load_config(config_path)
        self.redis = None
        self.monitoring_task = None
        self.running = False

    def _load_config(self, config_path: Optional[str]) -> Dict[str, AgentConfig]:
        """Load agent configurations"""
        if config_path and Path(config_path).exists():
            with open(config_path) as f:
                config_data = json.load(f)
        else:
            # Default configuration
            config_data = {
                "research": {"port": 8001, "max_concurrent_tasks": 10},
                "code": {"port": 8002, "max_concurrent_tasks": 5},
                "data": {"port": 8003, "max_concurrent_tasks": 8},
                "testing": {"port": 8004, "max_concurrent_tasks": 10},
                "deployment": {"port": 8005, "max_concurrent_tasks": 3},
                "monitoring": {"port": 8006, "max_concurrent_tasks": 5},
                "code_generation": {"port": 8007, "max_concurrent_tasks": 5},
                "code_analysis": {"port": 8008, "max_concurrent_tasks": 8},
                "test_generation": {"port": 8009, "max_concurrent_tasks": 5},
                "documentation": {"port": 8010, "max_concurrent_tasks": 5},
                "vscode_remote": {"port": 8011, "max_concurrent_tasks": 3},
                "remote_security": {"port": 8012, "max_concurrent_tasks": 3},
                "ai_integration": {"port": 8013, "max_concurrent_tasks": 3},
                "remote_monitoring": {"port": 8014, "max_concurrent_tasks": 5},
            }

        # Convert to AgentConfig objects
        configs = {}
        for agent_type, config in config_data.items():
            if agent_type in AGENT_REGISTRY:
                configs[agent_type] = AgentConfig(agent_type=agent_type, **config)

        return configs

    async def initialize(self):
        """Initialize the agent manager"""
        # Initialize Redis (redis.asyncio API) - optional
        try:
            if aioredis:
                self.redis = aioredis.from_url("redis://localhost", decode_responses=True)
            else:
                self.redis = None
        except Exception as e:
            logger.warning(f"Redis not available: {e}. Continuing without service discovery.")
            self.redis = None

        # Create autonomous agents
        for agent_type, config in self.config.items():
            if config.enabled:
                agent = AutonomousAgent(agent_type, config)
                await agent.initialize()
                self.agents[agent_type] = agent

        logger.info(f"Initialized {len(self.agents)} autonomous agents")

    async def start_all(self):
        """Start all autonomous agents"""
        self.running = True

        # Start monitoring
        self.monitoring_task = asyncio.create_task(self._monitor_agents())

        # Start all agents
        tasks = []
        for agent_type, agent in self.agents.items():
            task = asyncio.create_task(agent.start())
            tasks.append(task)

        logger.info("Starting all autonomous agents")

        # Wait for all agents to start
        await asyncio.gather(*tasks, return_exceptions=True)

    async def stop_all(self):
        """Stop all autonomous agents"""
        self.running = False

        # Stop monitoring
        if self.monitoring_task:
            self.monitoring_task.cancel()

        # Stop all agents
        tasks = []
        for agent in self.agents.values():
            task = asyncio.create_task(agent.shutdown())
            tasks.append(task)

        await asyncio.gather(*tasks, return_exceptions=True)

        # Close Redis (redis.asyncio API)
        if self.redis:
            await self.redis.aclose()

        logger.info("All agents stopped")

    async def _monitor_agents(self):
        """Monitor all agents and restart failed ones"""
        while self.running:
            try:
                await asyncio.sleep(30)

                # Check each agent
                for agent_type, agent in self.agents.items():
                    if not agent.running and agent.config.auto_restart:
                        logger.warning(f"Agent {agent_type} is not running, restarting...")
                        await agent.initialize()
                        asyncio.create_task(agent.start())

                # Publish system status
                await self._publish_system_status()

            except Exception as e:
                logger.error(f"Monitoring error: {e}")

    async def _publish_system_status(self):
        """Publish overall system status"""
        status = {
            "total_agents": len(self.agents),
            "running_agents": sum(1 for a in self.agents.values() if a.running),
            "total_tasks_completed": sum(a.tasks_completed for a in self.agents.values()),
            "total_tasks_failed": sum(a.tasks_failed for a in self.agents.values()),
            "timestamp": datetime.now().isoformat(),
        }

        await self.redis.setex("system:status", 60, json.dumps(status))

    def get_agent_statuses(self) -> Dict[str, AgentStatus]:
        """Get status of all agents"""
        return {agent_type: agent._get_status() for agent_type, agent in self.agents.items()}


# Signal handlers for graceful shutdown
def setup_signal_handlers(manager: AutonomousAgentManager):
    """Set up signal handlers for graceful shutdown"""

    def signal_handler(sig, frame):
        logger.info(f"Received signal {sig}, shutting down...")
        asyncio.create_task(manager.stop_all())
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)


async def main():
    """Main entry point for autonomous agent system"""
    # Parse command line arguments
    import argparse

    parser = argparse.ArgumentParser(description="AiCan Autonomous Agent System")
    parser.add_argument("--config", help="Path to configuration file")
    parser.add_argument("--agents", nargs="+", help="Specific agents to start")
    args = parser.parse_args()

    # Create manager
    manager = AutonomousAgentManager(args.config)

    # Initialize
    await manager.initialize()

    # Set up signal handlers
    setup_signal_handlers(manager)

    # Start agents
    await manager.start_all()


if __name__ == "__main__":
    asyncio.run(main())
