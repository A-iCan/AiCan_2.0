"""
Agent Orchestration Module

Implements industry best practices from:
- Anthropic: Orchestrator-worker pattern (90.2% performance improvement)
- Google/AWS/Microsoft: OpenTelemetry observability
- Salesforce: Trust Layer integration

Includes:
- CG Orchestrator: Coordination Gateway for bus message processing
"""

# Import existing orchestrator components (may have dependencies)
try:
    from aican.orchestrator.orchestrator import (
        AgentOrchestrator,
        ExecutionPlan,
        SubTask,
        TaskStatus,
    )
    _ORCHESTRATOR_AVAILABLE = True
except ImportError:
    _ORCHESTRATOR_AVAILABLE = False

# Import CG orchestrator (minimal dependencies)
from aican.orchestration.cg_orchestrator import (
    CGOrchestrator,
    CGOrchestratorConfig,
)

# Export all available components
__all__ = [
    "CGOrchestrator",
    "CGOrchestratorConfig",
]

if _ORCHESTRATOR_AVAILABLE:
    __all__.extend([
        "AgentOrchestrator",
        "ExecutionPlan",
        "SubTask",
        "TaskStatus",
    ])
