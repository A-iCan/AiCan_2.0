#!/usr/bin/env python3
"""
SOLID-compliant Code Quality Researcher Agent.
Refactored to follow all SOLID principles.
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from aiohttp import web

from .analyzers.solid_analyzer import SOLIDAnalyzerFactory
from .interfaces import (
    AnalysisResult,
    BaseAgent,
    HealthStatus,
    IHealthChecker,
    IMetricsCollector,
    ITaskProcessor,
    TaskRequest,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("code_quality_agent")


class MetricsCollector(IMetricsCollector):
    """Single Responsibility: Collect and manage quality metrics"""

    def __init__(self):
        self._metrics: Dict[str, float] = {
            "solid_compliance": 0.0,
            "test_coverage": 0.0,
            "complexity_score": 0.0,
            "security_score": 0.0,
            "maintainability_index": 0.0,
        }

    def collect_metrics(self) -> Dict[str, float]:
        """Collect current metrics"""
        return self._metrics.copy()

    def update_metric(self, metric_name: str, value: float) -> None:
        """Update a specific metric"""
        self._metrics[metric_name] = value

    def get_metric(self, metric_name: str) -> float:
        """Get a specific metric value"""
        return self._metrics.get(metric_name, 0.0)


class ResearchDataStore:
    """Single Responsibility: Manage research data storage and retrieval"""

    def __init__(self):
        self._data: Dict[str, Any] = {}

    async def store(self, key: str, data: Any) -> bool:
        """Store research data"""
        try:
            self._data[key] = {
                "data": data,
                "timestamp": datetime.now(),
                "type": type(data).__name__,
            }
            return True
        except Exception as e:
            logger.error(f"Failed to store research data: {e}")
            return False

    async def retrieve(self, key: str) -> Optional[Any]:
        """Retrieve research data"""
        entry = self._data.get(key)
        return entry["data"] if entry else None

    def get_entry_count(self) -> int:
        """Get total number of research entries"""
        return len(self._data)


class TaskOrchestrator:
    """
    Single Responsibility: Orchestrate task processing across analyzers.
    Open/Closed: Open for extension (new analyzers), closed for modification.
    """

    def __init__(self, analyzers: Dict[str, Any], metrics_collector: IMetricsCollector):
        self._analyzers = analyzers  # Dependency injection
        self._metrics_collector = metrics_collector  # Dependency injection
        self._task_history: List[Dict[str, Any]] = []

    async def process_task(self, task: TaskRequest) -> AnalysisResult:
        """Process task using appropriate analyzer"""
        logger.info(f"Processing task: {task.task_id} of type: {task.task_type}")

        # Record task start
        task_start = datetime.now()

        try:
            # Route to appropriate analyzer
            result = await self._route_task(task)

            # Update metrics
            if result.score > 0:
                self._metrics_collector.update_metric("solid_compliance", result.score)

            # Record task completion
            self._task_history.append(
                {
                    "task_id": task.task_id,
                    "task_type": task.task_type,
                    "score": result.score,
                    "issues_count": len(result.issues),
                    "completed_at": datetime.now(),
                    "duration": (datetime.now() - task_start).total_seconds(),
                }
            )

            return result

        except Exception as e:
            logger.error(f"Task processing failed: {e}")
            return AnalysisResult(
                score=0.0,
                issues=[f"Task processing error: {str(e)}"],
                recommendations=["Check task format and try again"],
                metadata={"error": str(e), "task_id": task.task_id},
                timestamp=datetime.now(),
            )

    async def _route_task(self, task: TaskRequest) -> AnalysisResult:
        """Route task to appropriate analyzer"""
        task_type = task.task_type.lower()

        if task_type == "solid_analysis" and "solid" in self._analyzers:
            code = task.data.get("code", "")
            return await self._analyzers["solid"].analyze_solid_compliance(code)

        # Default fallback
        return AnalysisResult(
            score=0.0,
            issues=[f"Unknown task type: {task_type}"],
            recommendations=[f"Supported task types: {list(self._analyzers.keys())}"],
            metadata={"task_type": task_type},
            timestamp=datetime.now(),
        )

    def get_task_count(self) -> int:
        """Get total completed tasks count"""
        return len(self._task_history)


class HTTPServerManager:
    """Single Responsibility: Manage HTTP server lifecycle and routing"""

    def __init__(self, agent: "CodeQualityAgent"):
        self._agent = agent  # Dependency injection
        self._app = None
        self._runner = None
        self._site = None

    def create_app(self) -> web.Application:
        """Create aiohttp application with routes"""
        app = web.Application()

        # Add routes
        app.router.add_get("/health", self._health_handler)
        app.router.add_post("/analyze", self._analyze_handler)
        app.router.add_get("/metrics", self._metrics_handler)

        return app

    async def _health_handler(self, request):
        """HTTP handler for health checks"""
        health_status = await self._agent.check_health()
        return web.json_response(
            {
                "agent": health_status.agent_name,
                "status": health_status.status,
                "tasks_completed": health_status.tasks_completed,
                "current_task": health_status.current_task,
                "timestamp": health_status.timestamp.isoformat(),
                "capabilities": health_status.capabilities,
            }
        )

    async def _analyze_handler(self, request):
        """HTTP handler for analysis requests"""
        try:
            data = await request.json()

            # Create task request
            task = TaskRequest(
                task_id=data.get("task_id", f"task_{datetime.now().timestamp()}"),
                task_type=data.get("task_type", "solid_analysis"),
                data=data,
            )

            # Process task
            result = await self._agent.process_task(task)

            return web.json_response(
                {
                    "score": result.score,
                    "issues": result.issues,
                    "recommendations": result.recommendations,
                    "metadata": result.metadata,
                    "timestamp": result.timestamp.isoformat(),
                }
            )

        except Exception as e:
            return web.json_response(
                {"error": str(e), "timestamp": datetime.now().isoformat()}, status=400
            )

    async def _metrics_handler(self, request):
        """HTTP handler for metrics requests"""
        metrics = self._agent.collect_metrics()
        return web.json_response(metrics)

    async def start(self, port: int):
        """Start HTTP server"""
        self._app = self.create_app()
        self._runner = web.AppRunner(self._app)
        await self._runner.setup()

        self._site = web.TCPSite(self._runner, "localhost", port)
        await self._site.start()

        logger.info(f"Code Quality Agent server started on port {port}")

    async def stop(self):
        """Stop HTTP server"""
        if self._site:
            await self._site.stop()
        if self._runner:
            await self._runner.cleanup()


class CodeQualityAgent(BaseAgent, ITaskProcessor, IHealthChecker, IMetricsCollector):
    """
    SOLID-compliant Code Quality Agent.

    Single Responsibility: Coordinates code quality analysis (orchestration only).
    Open/Closed: Open for extension (new analyzers), closed for modification.
    Liskov Substitution: Properly implements BaseAgent interface.
    Interface Segregation: Implements only needed interfaces.
    Dependency Inversion: Depends on abstractions, not concretions.
    """

    def __init__(
        self,
        metrics_collector: IMetricsCollector,
        research_store: ResearchDataStore,
        analyzers: Optional[Dict[str, Any]] = None,
    ):
        super().__init__("code_quality_researcher", 8101)

        # Dependency injection
        self._metrics_collector = metrics_collector
        self._research_store = research_store

        # Initialize analyzers with factory pattern
        if analyzers is None:
            self._analyzers = {"solid": SOLIDAnalyzerFactory.create()}
        else:
            self._analyzers = analyzers

        # Single responsibility components
        self._task_orchestrator = TaskOrchestrator(
            self._analyzers, self._metrics_collector
        )
        self._server_manager = HTTPServerManager(self)

        # Agent capabilities
        self._capabilities = [
            "solid_compliance_monitoring",
            "research_backed_recommendations",
            "code_quality_analysis",
        ]
        self._status = "active"

    async def process_task(self, task: TaskRequest) -> AnalysisResult:
        """Process analysis task (delegated to orchestrator)"""
        self._current_task = task.task_id
        result = await self._task_orchestrator.process_task(task)
        self._tasks_completed = self._task_orchestrator.get_task_count()
        self._current_task = None
        return result

    def collect_metrics(self) -> Dict[str, float]:
        """Collect metrics (delegated to metrics collector)"""
        base_metrics = self._metrics_collector.collect_metrics()

        # Add agent-specific metrics
        agent_metrics = {
            "research_entries": self._research_store.get_entry_count(),
            "tasks_completed": self._tasks_completed,
        }

        return {**base_metrics, **agent_metrics}

    async def check_health(self) -> HealthStatus:
        """Check agent health status"""
        return await super().check_health()

    async def start_server(self):
        """Start the HTTP server"""
        await self._server_manager.start(self._port)

    async def stop_server(self):
        """Stop the HTTP server"""
        await self._server_manager.stop()


# Factory for creating the complete agent with all dependencies
class CodeQualityAgentFactory:
    """Factory for creating code quality agents with proper dependency injection"""

    @staticmethod
    def create() -> CodeQualityAgent:
        """Create a fully configured code quality agent"""
        # Create dependencies
        metrics_collector = MetricsCollector()
        research_store = ResearchDataStore()

        # Create analyzers
        analyzers = {"solid": SOLIDAnalyzerFactory.create()}

        # Create agent with dependency injection
        return CodeQualityAgent(
            metrics_collector=metrics_collector,
            research_store=research_store,
            analyzers=analyzers,
        )


# Main entry point
async def main():
    """Main entry point for the agent"""
    # Create agent using factory
    agent = CodeQualityAgentFactory.create()

    try:
        # Start server
        await agent.start_server()
        logger.info("Code Quality Agent is running...")

        # Keep running
        while True:
            await asyncio.sleep(1)

    except KeyboardInterrupt:
        logger.info("Shutting down...")
    finally:
        await agent.stop_server()


if __name__ == "__main__":
    asyncio.run(main())
