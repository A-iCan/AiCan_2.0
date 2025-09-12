#!/usr/bin/env python3
"""
Enhanced Integration System
Integrates all enhanced architecture components into a cohesive system

This module provides:
- Unified API for all enhanced components
- Service discovery and registration
- Load balancing and failover
- Circuit breaker integration
- Monitoring and observability
- Configuration management
- Event-driven communication
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

import redis
from aican.architecture.enhanced_architecture_design import (
    CircuitBreaker,
    CircuitBreakerConfig,
    EventBus,
    EventType,
    RetryPolicy,
    create_enhanced_architecture,
)
from aican.architecture.enhanced_configuration import (
    EnhancedConfigurationManager,
    create_config_manager,
)
from aican.architecture.enhanced_monitoring import (
    EnhancedMonitoringSystem,
    create_enhanced_monitoring_system,
)
from aican.architecture.enhanced_orchestration import (
    EnhancedWorkflowOrchestrator,
    WorkflowTemplate,
    create_enhanced_orchestrator,
)


class EnhancedAiCanSystem:
    """Enhanced AiCan system integrating all architecture components"""

    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.redis_client = None
        self.config_manager = None
        self.monitoring_system = None
        self.orchestrator = None
        self.architecture_components = None
        self.initialized = False

        # Service registry
        self.services = {}
        self.health_checks = {}

        # Event handlers
        self.event_handlers = {}

    async def initialize(self):
        """Initialize the enhanced AiCan system"""
        if self.initialized:
            return

        try:
            # Initialize Redis if configured
            if self.config.get("redis", {}).get("enabled"):
                self.redis_client = redis.Redis(
                    host=self.config["redis"]["host"],
                    port=self.config["redis"]["port"],
                    password=self.config["redis"].get("password"),
                )

            # Initialize configuration manager
            self.config_manager = create_config_manager(
                environment=self.config.get("environment", "development"),
                config_source=self.config.get("config_source", "file"),
                redis_url=self.config.get("redis", {}).get("url"),
            )

            # Load configuration
            config_path = self.config.get(
                "config_path", "configs/aios_workflow_config.yaml"
            )
            await self.config_manager.load_config(config_path)

            # Initialize monitoring system
            self.monitoring_system = create_enhanced_monitoring_system(
                redis_url=self.config.get("redis", {}).get("url")
            )

            # Initialize orchestrator
            self.orchestrator = create_enhanced_orchestrator(
                redis_url=self.config.get("redis", {}).get("url")
            )

            # Initialize architecture components
            self.architecture_components = create_enhanced_architecture(self.config)

            # Set up event handlers
            await self._setup_event_handlers()

            # Start monitoring
            await self.monitoring_system.start_monitoring()

            self.initialized = True
            logging.info("Enhanced AiCan system initialized successfully")

        except Exception as e:
            logging.error(f"Failed to initialize Enhanced AiCan system: {e}")
            raise

    async def _setup_event_handlers(self):
        """Set up event handlers for system integration"""
        event_bus = self.architecture_components["event_bus"]

        # Workflow events
        await event_bus.subscribe(
            EventType.WORKFLOW_STARTED, self._handle_workflow_started
        )
        await event_bus.subscribe(
            EventType.WORKFLOW_COMPLETED, self._handle_workflow_completed
        )
        await event_bus.subscribe(EventType.ERROR_OCCURRED, self._handle_error_occurred)

        # Monitoring events
        await event_bus.subscribe(
            EventType.METRICS_UPDATED, self._handle_metrics_updated
        )

    async def _handle_workflow_started(self, event):
        """Handle workflow started event"""
        logging.info(f"Workflow started: {event.data}")

        # Record metrics
        await self.monitoring_system.metrics_collector.record_counter(
            "workflows_started", tags={"workflow_id": event.data.get("workflow_id")}
        )

    async def _handle_workflow_completed(self, event):
        """Handle workflow completed event"""
        logging.info(f"Workflow completed: {event.data}")

        # Record metrics
        await self.monitoring_system.metrics_collector.record_counter(
            "workflows_completed", tags={"workflow_id": event.data.get("workflow_id")}
        )

    async def _handle_error_occurred(self, event):
        """Handle error occurred event"""
        logging.error(f"Error occurred: {event.data}")

        # Record error metrics
        await self.monitoring_system.metrics_collector.record_counter(
            "errors_total", tags={"error_type": event.data.get("error_type", "unknown")}
        )

    async def _handle_metrics_updated(self, event):
        """Handle metrics updated event"""
        # Process metrics updates
        pass

    async def start_workflow(
        self,
        workflow_id: str,
        template_id: str,
        context: Dict[str, Any] = None,
        tenant_id: str = None,
    ) -> str:
        """Start a workflow execution"""
        if not self.initialized:
            await self.initialize()

        return await self.orchestrator.start_workflow(
            workflow_id, template_id, context, tenant_id
        )

    async def get_workflow_status(self, execution_id: str) -> Optional[Dict[str, Any]]:
        """Get workflow execution status"""
        if not self.initialized:
            await self.initialize()

        execution = await self.orchestrator.get_execution_status(execution_id)
        if not execution:
            return None

        return {
            "id": execution.id,
            "workflow_id": execution.workflow_id,
            "status": execution.status.value,
            "current_step": execution.current_step,
            "started_at": execution.started_at.isoformat(),
            "completed_at": (
                execution.completed_at.isoformat() if execution.completed_at else None
            ),
            "error_message": execution.error_message,
            "retry_count": execution.retry_count,
            "step_results": execution.step_results,
        }

    async def cancel_workflow(self, execution_id: str):
        """Cancel workflow execution"""
        if not self.initialized:
            await self.initialize()

        await self.orchestrator.cancel_workflow(execution_id)

    async def retry_workflow(self, execution_id: str):
        """Retry failed workflow"""
        if not self.initialized:
            await self.initialize()

        await self.orchestrator.retry_workflow(execution_id)

    def register_workflow_template(self, template: WorkflowTemplate):
        """Register a workflow template"""
        if not self.initialized:
            raise RuntimeError("System not initialized")

        self.orchestrator.register_template(template)

    def register_tenant(
        self, tenant_id: str, quota: int = 100, priority: str = "medium"
    ):
        """Register a tenant for multi-tenant execution"""
        if not self.initialized:
            raise RuntimeError("System not initialized")

        from aican.architecture.enhanced_orchestration import WorkflowPriority

        priority_enum = WorkflowPriority(priority)
        self.orchestrator.register_tenant(tenant_id, quota, priority_enum)

    async def get_system_status(self) -> Dict[str, Any]:
        """Get overall system status"""
        if not self.initialized:
            return {"status": "not_initialized"}

        # Get monitoring status
        monitoring_status = self.monitoring_system.get_system_status()

        # Get orchestrator metrics
        orchestrator_metrics = await self.orchestrator.get_system_metrics()

        # Get configuration status
        config_metadata = self.config_manager.get_metadata()

        return {
            "status": "running",
            "initialized": self.initialized,
            "monitoring": monitoring_status,
            "orchestrator": orchestrator_metrics,
            "configuration": {
                "version": config_metadata.version if config_metadata else "unknown",
                "environment": (
                    config_metadata.environment.value if config_metadata else "unknown"
                ),
                "source": (
                    config_metadata.source.value if config_metadata else "unknown"
                ),
            },
            "timestamp": datetime.now().isoformat(),
        }

    async def get_health_status(self) -> Dict[str, Any]:
        """Get system health status"""
        if not self.initialized:
            return {"status": "unhealthy", "reason": "not_initialized"}

        # Get health status from monitoring system
        health_status = self.monitoring_system.health_checker.get_health_status()

        # Determine overall health
        if not health_status:
            overall_health = "unknown"
        elif all(h.status.value == "healthy" for h in health_status.values()):
            overall_health = "healthy"
        elif any(h.status.value == "unhealthy" for h in health_status.values()):
            overall_health = "unhealthy"
        else:
            overall_health = "degraded"

        return {
            "status": overall_health,
            "services": {
                name: status.status.value for name, status in health_status.items()
            },
            "timestamp": datetime.now().isoformat(),
        }

    async def get_metrics(
        self,
        metric_name: str = None,
        start_time: datetime = None,
        end_time: datetime = None,
    ) -> Dict[str, Any]:
        """Get system metrics"""
        if not self.initialized:
            return {}

        if not start_time:
            start_time = datetime.now() - timedelta(hours=1)
        if not end_time:
            end_time = datetime.now()

        if metric_name:
            metrics = await self.monitoring_system.metrics_collector.get_metrics(
                metric_name, start_time, end_time
            )
            return {metric_name: [m.__dict__ for m in metrics]}
        else:
            # Get all available metrics
            return {
                "workflows_started": await self.monitoring_system.metrics_collector.get_metrics(
                    "workflows_started", start_time, end_time
                ),
                "workflows_completed": await self.monitoring_system.metrics_collector.get_metrics(
                    "workflows_completed", start_time, end_time
                ),
                "errors_total": await self.monitoring_system.metrics_collector.get_metrics(
                    "errors_total", start_time, end_time
                ),
            }

    async def shutdown(self):
        """Shutdown the enhanced AiCan system"""
        if not self.initialized:
            return

        try:
            # Stop monitoring
            if self.monitoring_system:
                await self.monitoring_system.stop_monitoring()

            # Cleanup configuration manager
            if self.config_manager:
                self.config_manager.cleanup()

            # Close Redis connection
            if self.redis_client:
                self.redis_client.close()

            self.initialized = False
            logging.info("Enhanced AiCan system shutdown completed")

        except Exception as e:
            logging.error(f"Error during shutdown: {e}")


# ============================================================================
# FACTORY FUNCTIONS
# ============================================================================


def create_enhanced_aican_system(config: Dict[str, Any] = None) -> EnhancedAiCanSystem:
    """Create enhanced AiCan system with configuration"""
    return EnhancedAiCanSystem(config)


# ============================================================================
# USAGE EXAMPLE
# ============================================================================


async def main():
    """Example usage of enhanced AiCan system"""

    # Configuration
    config = {
        "environment": "development",
        "config_source": "file",
        "config_path": "configs/aios_workflow_config.yaml",
        "redis": {"enabled": True, "host": "localhost", "port": 6379},
    }

    # Create enhanced system
    system = create_enhanced_aican_system(config)

    try:
        # Initialize system
        await system.initialize()

        # Get system status
        status = await system.get_system_status()
        print(f"System status: {json.dumps(status, indent=2)}")

        # Get health status
        health = await system.get_health_status()
        print(f"Health status: {json.dumps(health, indent=2)}")

        # Create a sample workflow template
        from aican.architecture.enhanced_orchestration import (
            WorkflowTemplate,
            WorkflowStep,
        )

        template = WorkflowTemplate(
            id="sample_workflow",
            name="Sample Workflow",
            version="1.0.0",
            description="A sample workflow for testing",
            steps=[
                WorkflowStep(
                    id="step1",
                    name="Step 1",
                    step_type="delay",
                    config={"delay_seconds": 1},
                ),
                WorkflowStep(
                    id="step2",
                    name="Step 2",
                    step_type="delay",
                    config={"delay_seconds": 1},
                    dependencies=["step1"],
                ),
            ],
        )

        # Register template
        system.register_workflow_template(template)

        # Register a tenant
        system.register_tenant("test_tenant", quota=10, priority="high")

        # Start workflow
        execution_id = await system.start_workflow(
            "test_workflow",
            "sample_workflow",
            {"test": "data"},
            tenant_id="test_tenant",
        )

        print(f"Started workflow: {execution_id}")

        # Monitor workflow
        while True:
            workflow_status = await system.get_workflow_status(execution_id)
            if workflow_status:
                print(f"Workflow status: {workflow_status['status']}")
                if workflow_status["status"] in ["completed", "failed"]:
                    break
            await asyncio.sleep(1)

        # Get final metrics
        metrics = await system.get_metrics()
        print(f"Metrics: {json.dumps(metrics, indent=2)}")

    finally:
        # Shutdown system
        await system.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
