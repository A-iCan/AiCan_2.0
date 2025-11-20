"""
ML Ops Module for AiCan 2.0

Production-grade ML Operations infrastructure for agent deployment and monitoring.

H65 MLOps Automation Layer:
- Scheduler: Autonomous agent execution with cron-based scheduling
- Event Hook: Priority-based event processing and triage
- Agent Deployer: Production deployment with health monitoring
"""

# H65 Components (Lightweight, no heavy dependencies)
from .scheduler import (
    get_scheduled_jobs,
    trigger_scheduled_job,
    MLOpsScheduler,
    ScheduledJob,
    SchedulerStatus,
)

from .event_hook import (
    process_event,
    EventHookManager,
    MLOpsEvent,
    EventPriority,
    EventAction,
)

# Core deployment components (require pydantic, prometheus_client)
try:
    from .agent_deployer import (
        CoreSubagentDeployer,
        DeploymentConfig,
        DeploymentMetrics,
        DeploymentStatus,
        HealthStatus,
        MLOpsAgentDeployer,
    )

    __all__ = [
        # H65 Scheduler
        "get_scheduled_jobs",
        "trigger_scheduled_job",
        "MLOpsScheduler",
        "ScheduledJob",
        "SchedulerStatus",
        # H65 Event Hook
        "process_event",
        "EventHookManager",
        "MLOpsEvent",
        "EventPriority",
        "EventAction",
        # Agent Deployer
        "MLOpsAgentDeployer",
        "CoreSubagentDeployer",
        "DeploymentConfig",
        "DeploymentMetrics",
        "DeploymentStatus",
        "HealthStatus",
    ]
except ImportError as e:
    # If heavy dependencies not available, export H65 components only
    __all__ = [
        "get_scheduled_jobs",
        "trigger_scheduled_job",
        "MLOpsScheduler",
        "ScheduledJob",
        "SchedulerStatus",
        "process_event",
        "EventHookManager",
        "MLOpsEvent",
        "EventPriority",
        "EventAction",
    ]
