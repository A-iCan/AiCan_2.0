#!/usr/bin/env python3
"""
Unified Claude Deployment Manager
Replaces individual Claude agent instances with a single configurable deployment system
"""

import asyncio
import json
import logging
import os
import sys
from datetime import datetime
from typing import Dict, List, Optional

import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from aican.execution.real_execution_engine import ToolExecutor

# Import AiCan components
from aican.security.constitutional_ai import SafetyConstraintEngine

logger = logging.getLogger(__name__)


class AgentProfile(BaseModel):
    """Configuration profile for a Claude agent instance"""

    name: str
    id: str
    port: int
    max_concurrent_tasks: int
    priority_weight: float
    capabilities: List[str]
    specialization: str
    resource_limits: Dict[str, int]


class TaskRequest(BaseModel):
    """Task request format"""

    task_id: str
    content: str
    task_type: str
    metadata: Dict = {}


class TaskResponse(BaseModel):
    """Task response format"""

    task_id: str
    status: str
    result: Optional[str] = None
    error: Optional[str] = None
    execution_time: Optional[float] = None


class ClaudeDeploymentManager:
    """Unified manager for Claude agent deployments"""

    # Predefined agent profiles
    AGENT_PROFILES = {
        "primary": AgentProfile(
            name="claude-primary",
            id="claude-001",
            port=8001,
            max_concurrent_tasks=5,
            priority_weight=1.0,
            capabilities=[
                "code_generation",
                "code_analysis",
                "debugging",
                "optimization",
                "architecture_design",
            ],
            specialization="general_purpose",
            resource_limits={"memory_mb": 2048, "cpu_cores": 2, "execution_timeout": 600},
        ),
        "data": AgentProfile(
            name="claude-data",
            id="claude-005",
            port=8005,
            max_concurrent_tasks=3,
            priority_weight=1.1,
            capabilities=[
                "data_analysis",
                "data_processing",
                "database_operations",
                "etl_operations",
                "analytics",
            ],
            specialization="data_operations",
            resource_limits={"memory_mb": 3072, "cpu_cores": 2, "execution_timeout": 1200},
        ),
        "security": AgentProfile(
            name="claude-security",
            id="claude-003",
            port=8003,
            max_concurrent_tasks=4,
            priority_weight=1.3,
            capabilities=[
                "security_analysis",
                "vulnerability_assessment",
                "threat_detection",
                "compliance_checking",
            ],
            specialization="security_operations",
            resource_limits={"memory_mb": 2048, "cpu_cores": 2, "execution_timeout": 800},
        ),
        "documentation": AgentProfile(
            name="claude-documentation",
            id="claude-004",
            port=8004,
            max_concurrent_tasks=6,
            priority_weight=0.8,
            capabilities=[
                "documentation_generation",
                "api_documentation",
                "code_documentation",
                "user_guides",
            ],
            specialization="documentation",
            resource_limits={"memory_mb": 1536, "cpu_cores": 1, "execution_timeout": 400},
        ),
        "testing": AgentProfile(
            name="claude-testing",
            id="claude-002",
            port=8002,
            max_concurrent_tasks=4,
            priority_weight=1.2,
            capabilities=[
                "test_generation",
                "test_execution",
                "coverage_analysis",
                "quality_assurance",
            ],
            specialization="testing",
            resource_limits={"memory_mb": 2048, "cpu_cores": 2, "execution_timeout": 900},
        ),
    }

    def __init__(self, profile_name: str = "primary"):
        """Initialize with a specific agent profile"""
        if profile_name not in self.AGENT_PROFILES:
            raise ValueError(
                f"Unknown profile: {profile_name}. Available: {list(self.AGENT_PROFILES.keys())}"
            )

        self.profile = self.AGENT_PROFILES[profile_name]
        self.safety_engine = SafetyConstraintEngine()
        self.tool_executor = ToolExecutor()
        self.active_tasks = {}

        # Create FastAPI app with profile-specific configuration
        self.app = FastAPI(
            title=self.profile.name,
            description=f"AiCan 2.0 Claude Agent - {self.profile.specialization}",
            version="2.0.0",
        )

        self._setup_routes()

        logger.info(f"Initialized Claude agent with profile: {profile_name}")

    def _setup_routes(self):
        """Setup FastAPI routes"""

        @self.app.get("/health")
        async def health_check():
            return {
                "status": "healthy",
                "agent": self.profile.name,
                "specialization": self.profile.specialization,
                "active_tasks": len(self.active_tasks),
                "max_concurrent": self.profile.max_concurrent_tasks,
                "capabilities": self.profile.capabilities,
                "timestamp": datetime.utcnow().isoformat(),
            }

        @self.app.get("/info")
        async def get_agent_info():
            return {
                "profile": self.profile.dict(),
                "status": "ready",
                "available_slots": self.profile.max_concurrent_tasks - len(self.active_tasks),
            }

        @self.app.post("/task", response_model=TaskResponse)
        async def execute_task(task: TaskRequest):
            """Execute a task using the agent's capabilities"""

            # Check capacity
            if len(self.active_tasks) >= self.profile.max_concurrent_tasks:
                raise HTTPException(status_code=503, detail="Agent at maximum capacity")

            # Check if agent can handle this task type
            if task.task_type not in self.profile.capabilities:
                raise HTTPException(
                    status_code=400,
                    detail=f"Agent {self.profile.name} cannot handle task type: {task.task_type}",
                )

            # Add to active tasks
            self.active_tasks[task.task_id] = {
                "start_time": datetime.utcnow(),
                "task_type": task.task_type,
                "status": "executing",
            }

            try:
                # Execute task
                start_time = datetime.utcnow()
                result = await self._execute_task_logic(task)
                execution_time = (datetime.utcnow() - start_time).total_seconds()

                # Clean up
                del self.active_tasks[task.task_id]

                return TaskResponse(
                    task_id=task.task_id,
                    status="completed",
                    result=result,
                    execution_time=execution_time,
                )

            except Exception as e:
                # Clean up on error
                if task.task_id in self.active_tasks:
                    del self.active_tasks[task.task_id]

                logger.error(f"Task {task.task_id} failed: {str(e)}")
                return TaskResponse(task_id=task.task_id, status="failed", error=str(e))

        @self.app.get("/tasks")
        async def get_active_tasks():
            """Get information about active tasks"""
            return {
                "active_tasks": self.active_tasks,
                "capacity_used": len(self.active_tasks),
                "capacity_total": self.profile.max_concurrent_tasks,
                "capacity_available": self.profile.max_concurrent_tasks - len(self.active_tasks),
            }

    async def _execute_task_logic(self, task: TaskRequest) -> str:
        """Execute the actual task logic based on specialization"""

        # Safety check
        safety_result = await self.safety_engine.check_content(task.content)
        if not safety_result.is_safe:
            raise ValueError(f"Task failed safety check: {safety_result.reason}")

        # Specialization-specific logic
        if self.profile.specialization == "general_purpose":
            return await self._handle_general_purpose_task(task)
        elif self.profile.specialization == "data_operations":
            return await self._handle_data_task(task)
        elif self.profile.specialization == "security_operations":
            return await self._handle_security_task(task)
        elif self.profile.specialization == "documentation":
            return await self._handle_documentation_task(task)
        elif self.profile.specialization == "testing":
            return await self._handle_testing_task(task)
        else:
            raise ValueError(f"Unknown specialization: {self.profile.specialization}")

    async def _handle_general_purpose_task(self, task: TaskRequest) -> str:
        """Handle general purpose tasks"""
        # Simulate task processing
        await asyncio.sleep(0.1)  # Simulated processing time
        return f"General purpose task '{task.task_type}' completed: {task.content[:100]}..."

    async def _handle_data_task(self, task: TaskRequest) -> str:
        """Handle data operation tasks"""
        await asyncio.sleep(0.2)  # Simulated processing time
        return f"Data operation '{task.task_type}' completed: {task.content[:100]}..."

    async def _handle_security_task(self, task: TaskRequest) -> str:
        """Handle security operation tasks"""
        await asyncio.sleep(0.15)  # Simulated processing time
        return f"Security analysis '{task.task_type}' completed: {task.content[:100]}..."

    async def _handle_documentation_task(self, task: TaskRequest) -> str:
        """Handle documentation tasks"""
        await asyncio.sleep(0.05)  # Simulated processing time
        return f"Documentation '{task.task_type}' completed: {task.content[:100]}..."

    async def _handle_testing_task(self, task: TaskRequest) -> str:
        """Handle testing tasks"""
        await asyncio.sleep(0.12)  # Simulated processing time
        return f"Testing '{task.task_type}' completed: {task.content[:100]}..."

    def run(self):
        """Run the agent server"""
        logger.info(f"Starting {self.profile.name} on port {self.profile.port}")
        uvicorn.run(self.app, host="0.0.0.0", port=self.profile.port, log_level="info")


def create_agent(profile_name: str = "primary") -> ClaudeDeploymentManager:
    """Factory function to create a Claude agent with specified profile"""
    return ClaudeDeploymentManager(profile_name)


def main():
    """Main entry point"""
    import argparse

    parser = argparse.ArgumentParser(description="Claude Deployment Manager")
    parser.add_argument(
        "--profile",
        choices=list(ClaudeDeploymentManager.AGENT_PROFILES.keys()),
        default="primary",
        help="Agent profile to use",
    )

    args = parser.parse_args()

    # Create and run agent
    agent = create_agent(args.profile)
    agent.run()


if __name__ == "__main__":
    main()
