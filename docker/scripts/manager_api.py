
# Enterprise Security Headers
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "X-XSS-Protection": "1; mode=block",
    "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
    "Content-Security-Policy": "default-src 'self'",
    "Referrer-Policy": "strict-origin-when-cross-origin"
}

def add_security_headers(response):
    """Add enterprise security headers to response"""
    for header, value in SECURITY_HEADERS.items():
        response.headers[header] = value
    return response

#!/usr/bin/env python3
"""
Manager API for coordinating autonomous agents
"""

import asyncio
import json
import logging
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

# Add project root to path
sys.path.append("/app")

import aioredis
import uvicorn
from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from aican.deployment.service_discovery import (
    RedisServiceRegistry,
    ServiceDiscovery,
    ServiceMesh,
)
from aican.orchestrator.core import AiCanOrchestrator

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class SystemStatus(BaseModel):
    """System status model"""

    total_agents: int
    running_agents: int
    total_tasks_completed: int
    total_tasks_failed: int
    agent_statuses: Dict[str, Any]
    timestamp: str


class WorkflowRequest(BaseModel):
    """Workflow request model"""

    workflow_type: str
    description: str
    requirements: Optional[Dict[str, Any]] = {}
    priority: str = "medium"


class TaskDistribution(BaseModel):
    """Task distribution request"""

    task_description: str
    agent_types: Optional[List[str]] = None
    strategy: str = "load_balanced"  # random, round_robin, load_balanced


class ManagerAPI:
    """Manager API for autonomous agent system"""

    def __init__(self):
        self.app = FastAPI(title="AiCan Agent Manager API")
        self.redis = None
        self.registry = None
        self.discovery = None
        self.mesh = None
        self.orchestrator = None
        self.monitoring_task = None
        self._setup_routes()

    async def initialize(self):
        """Initialize manager components"""
        # Initialize Redis
        redis_url = os.environ.get("REDIS_URL", "redis://localhost:6379")
        self.redis = await aioredis.create_redis_pool(redis_url, encoding="utf-8")

        # Initialize service registry
        self.registry = RedisServiceRegistry(redis_url)
        await self.registry.initialize()

        # Initialize service discovery
        self.discovery = ServiceDiscovery(self.registry)

        # Initialize service mesh
        self.mesh = ServiceMesh(self.registry)

        # Configure circuit breakers
        for agent_type in [
            "research",
            "code",
            "data",
            "testing",
            "deployment",
            "monitoring",
        ]:
            await self.mesh.configure_circuit_breaker(agent_type, failure_threshold=5)
            await self.mesh.configure_retry(agent_type, max_retries=3)

        # Initialize orchestrator
        self.orchestrator = AiCanOrchestrator()

        # Start monitoring
        self.monitoring_task = asyncio.create_task(self._monitor_system())

        logger.info("Manager API initialized")

    def _setup_routes(self):
        """Set up API routes"""

        @self.app.get("/health")
        async def health_check():
            """Health check endpoint"""
            return {"status": "healthy", "service": "agent-manager"}

        @self.app.get("/status", response_model=SystemStatus)
        async def get_system_status():
            """Get overall system status"""
            # Get system status from Redis
            status_data = await self.redis.get("system:status")
            if status_data:
                status = json.loads(status_data)
            else:
                status = {
                    "total_agents": 0,
                    "running_agents": 0,
                    "total_tasks_completed": 0,
                    "total_tasks_failed": 0,
                }

            # Get individual agent statuses
            agent_statuses = {}
            for agent_type in [
                "research",
                "code",
                "data",
                "testing",
                "deployment",
                "monitoring",
                "code_generation",
                "code_analysis",
                "test_generation",
                "documentation",
            ]:
                health_data = await self.redis.get(f"health:{agent_type}")
                if health_data:
                    agent_statuses[agent_type] = json.loads(health_data)

            return SystemStatus(
                total_agents=status["total_agents"],
                running_agents=status["running_agents"],
                total_tasks_completed=status["total_tasks_completed"],
                total_tasks_failed=status["total_tasks_failed"],
                agent_statuses=agent_statuses,
                timestamp=datetime.now().isoformat(),
            )

        @self.app.get("/agents")
        async def list_agents():
            """List all registered agents"""
            agents = {}

            for agent_type in [
                "research",
                "code",
                "data",
                "testing",
                "deployment",
                "monitoring",
                "code_generation",
                "code_analysis",
                "test_generation",
                "documentation",
            ]:
                services = await self.discovery.get_services(agent_type)
                agents[agent_type] = services

            return {"agents": agents}

        @self.app.get("/agents/{agent_type}")
        async def get_agent_info(agent_type: str):
            """Get information about specific agent type"""
            services = await self.discovery.get_services(agent_type)
            if not services:
                raise HTTPException(
                    status_code=404, detail=f"No agents of type {agent_type} found"
                )

            return {"agent_type": agent_type, "instances": services}

        @self.app.post("/workflow")
        async def execute_workflow(
            request: WorkflowRequest, background_tasks: BackgroundTasks
        ):
            """Execute a workflow using the orchestrator"""
            workflow_id = f"workflow_{datetime.now().timestamp()}"

            # Add to background tasks
            background_tasks.add_task(
                self._execute_workflow_async, workflow_id, request
            )

            return {
                "workflow_id": workflow_id,
                "status": "initiated",
                "workflow_type": request.workflow_type,
            }

        @self.app.post("/distribute")
        async def distribute_task(request: TaskDistribution):
            """Distribute a task across agents"""
            results = {}

            # Determine which agents to use
            if request.agent_types:
                agent_types = request.agent_types
            else:
                # Use all available agent types
                agent_types = ["research", "code", "data", "testing"]

            # Distribute task to each agent type
            for agent_type in agent_types:
                try:
                    # Find best agent based on strategy
                    if request.strategy == "load_balanced":
                        strategy = "least_loaded"
                    else:
                        strategy = request.strategy

                    # Call agent via service mesh
                    result = await self.mesh.call_with_resilience(
                        agent_type,
                        "/task",
                        {
                            "task_id": f"{agent_type}_{datetime.now().timestamp()}",
                            "description": request.task_description,
                            "priority": "medium",
                        },
                    )

                    results[agent_type] = result

                except Exception as e:
                    results[agent_type] = {"error": str(e)}

            return {"distribution": results}

        @self.app.get("/metrics")
        async def get_metrics():
            """Get system metrics"""
            metrics = {
                "agents": {},
                "tasks": {
                    "total_submitted": 0,
                    "total_completed": 0,
                    "total_failed": 0,
                    "average_completion_time": 0,
                },
                "resources": {"total_memory_mb": 0, "total_cpu_percent": 0},
            }

            # Aggregate metrics from all agents
            for agent_type in [
                "research",
                "code",
                "data",
                "testing",
                "deployment",
                "monitoring",
            ]:
                health_data = await self.redis.get(f"health:{agent_type}")
                if health_data:
                    health = json.loads(health_data)
                    metrics["agents"][agent_type] = {
                        "tasks_completed": health.get("tasks_completed", 0),
                        "tasks_failed": health.get("tasks_failed", 0),
                        "current_tasks": health.get("current_tasks", 0),
                        "resource_usage": health.get("resource_usage", {}),
                    }

                    # Update totals
                    metrics["tasks"]["total_completed"] += health.get(
                        "tasks_completed", 0
                    )
                    metrics["tasks"]["total_failed"] += health.get("tasks_failed", 0)

                    if "resource_usage" in health:
                        metrics["resources"]["total_memory_mb"] += health[
                            "resource_usage"
                        ].get("memory_mb", 0)
                        metrics["resources"]["total_cpu_percent"] += health[
                            "resource_usage"
                        ].get("cpu_percent", 0)

            return metrics

        @self.app.post("/scale/{agent_type}")
        async def scale_agent(agent_type: str, replicas: int):
            """Scale agent replicas (placeholder for Kubernetes integration)"""
            return {
                "agent_type": agent_type,
                "target_replicas": replicas,
                "message": "Scaling command sent to orchestration layer",
            }

    async def _execute_workflow_async(self, workflow_id: str, request: WorkflowRequest):
        """Execute workflow asynchronously"""
        try:
            # Create workflow task
            task = f"{request.workflow_type}: {request.description}"

            # Execute via orchestrator
            result = await self.orchestrator.run(task)

            # Store result
            await self.redis.setex(
                f"workflow:{workflow_id}:result",
                3600,  # 1 hour TTL
                json.dumps(
                    {
                        "workflow_id": workflow_id,
                        "status": "completed" if result.get("success") else "failed",
                        "result": result,
                        "completed_at": datetime.now().isoformat(),
                    }
                ),
            )

        except Exception as e:
            logger.error(f"Workflow {workflow_id} failed: {e}")
            await self.redis.setex(
                f"workflow:{workflow_id}:result",
                3600,
                json.dumps(
                    {
                        "workflow_id": workflow_id,
                        "status": "failed",
                        "error": str(e),
                        "completed_at": datetime.now().isoformat(),
                    }
                ),
            )

    async def _monitor_system(self):
        """Monitor system health and performance"""
        while True:
            try:
                await asyncio.sleep(30)

                # Check for stuck tasks
                for agent_type in [
                    "research",
                    "code",
                    "data",
                    "testing",
                    "deployment",
                    "monitoring",
                ]:
                    health_data = await self.redis.get(f"health:{agent_type}")
                    if health_data:
                        health = json.loads(health_data)

                        # Alert if too many current tasks
                        if health.get("current_tasks", 0) > 10:
                            logger.warning(
                                f"Agent {agent_type} has {health['current_tasks']} tasks queued"
                            )

                # Log system metrics
                metrics = await self.get_metrics()
                logger.info(f"System metrics: {json.dumps(metrics, indent=2)}")

            except Exception as e:
                logger.error(f"Monitoring error: {e}")

    async def run(self):
        """Run the manager API"""
        await self.initialize()

        config = uvicorn.Config(
            app=self.app,
            host="0.0.0.0",
            port=int(os.environ.get("API_PORT", 8000)),
            log_level="info",
        )

        server = uvicorn.Server(config)
        await server.serve()


async def main():
    """Main entry point"""
    manager = ManagerAPI()
    await manager.run()


if __name__ == "__main__":
    asyncio.run(main())
