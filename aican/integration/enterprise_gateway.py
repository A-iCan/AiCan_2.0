"""
Enterprise Integration Gateway

Facade layer integrating enterprise features into production API.
Provides unified interface for hierarchical orchestration, A2A delegation,
multi-model routing, and sandboxed execution.

Architecture:
    API Endpoints → EnterpriseGateway → Enterprise Features → Agents
                                       → ModelRouter
                                       → A2ARegistry
                                       → MCPAdapter
                                       → SandboxedExecutor

Based on: ENTERPRISE_AI_BEST_PRACTICES_2025.md
Status: Phase 1 integration (minimal viable)
"""

from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from datetime import datetime
import asyncio

# Import enterprise features
try:
    from aican.routing.model_router import ModelRouter, ModelCapability
except ImportError:
    ModelRouter = None
    ModelCapability = None

try:
    from aican.protocols.a2a_protocol import AgentRegistry, AgentMetadata
except ImportError:
    AgentRegistry = None
    AgentMetadata = None


@dataclass
class EnterpriseRequest:
    """Unified request format for enterprise gateway."""

    task_id: str
    task_type: str  # "workflow" | "delegation" | "code_execution" | "query"
    payload: Dict[str, Any]
    priority: str = "normal"  # "low" | "normal" | "high" | "critical"
    timeout_ms: int = 30000
    metadata: Dict[str, Any] = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


@dataclass
class EnterpriseResponse:
    """Unified response format from enterprise gateway."""

    task_id: str
    status: str  # "success" | "partial" | "failed"
    result: Any
    execution_time_ms: float
    model_used: Optional[str] = None
    agents_involved: List[str] = None
    metadata: Dict[str, Any] = None

    def __post_init__(self):
        if self.agents_involved is None:
            self.agents_involved = []
        if self.metadata is None:
            self.metadata = {}


class EnterpriseGateway:
    """
    Production integration gateway for enterprise features.

    Responsibilities:
    - Route requests to appropriate enterprise features
    - Handle model selection and failover
    - Coordinate multi-agent workflows
    - Provide unified error handling and observability
    """

    def __init__(self):
        """Initialize enterprise gateway with feature detection."""
        self.features_available = {
            "model_router": ModelRouter is not None,
            "a2a_protocol": AgentRegistry is not None,
            "hierarchical_orchestration": False,  # TODO: Fix imports
            "mcp_adapter": False,  # TODO: Fix imports
            "sandboxed_execution": False,  # TODO: Fix imports
        }

        # Initialize available features
        self.model_router = ModelRouter() if self.features_available["model_router"] else None
        self.agent_registry = AgentRegistry() if self.features_available["a2a_protocol"] else None

    def get_feature_status(self) -> Dict[str, bool]:
        """Get current status of enterprise features."""
        return self.features_available.copy()

    async def execute(self, request: EnterpriseRequest) -> EnterpriseResponse:
        """
        Execute request through enterprise features.

        Routing logic:
        - workflow → hierarchical orchestration
        - delegation → A2A protocol
        - code_execution → sandboxed executor
        - query → model router
        """
        start_time = datetime.utcnow()

        try:
            if request.task_type == "query" and self.model_router:
                result = await self._execute_with_model_router(request)
            elif request.task_type == "delegation" and self.agent_registry:
                result = await self._execute_with_a2a(request)
            elif request.task_type == "workflow":
                result = await self._execute_workflow(request)
            else:
                result = await self._fallback_execution(request)

            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000

            return EnterpriseResponse(
                task_id=request.task_id,
                status="success",
                result=result,
                execution_time_ms=execution_time,
                metadata={"features_used": self._get_used_features()},
            )

        except Exception as e:
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000

            return EnterpriseResponse(
                task_id=request.task_id,
                status="failed",
                result={"error": str(e), "type": type(e).__name__},
                execution_time_ms=execution_time,
                metadata={"error_details": str(e)},
            )

    async def _execute_with_model_router(self, request: EnterpriseRequest) -> Dict[str, Any]:
        """Execute using multi-model router."""
        if not self.model_router:
            raise ValueError("ModelRouter not available")

        # TODO: Implement actual model routing
        # For now, return placeholder
        return {
            "message": "ModelRouter integration - placeholder",
            "note": "Actual routing requires LLM client integration",
        }

    async def _execute_with_a2a(self, request: EnterpriseRequest) -> Dict[str, Any]:
        """Execute using A2A protocol."""
        if not self.agent_registry:
            raise ValueError("A2A Registry not available")

        # Find capable agents
        required_capability = request.payload.get("capability", "general")
        agents = self.agent_registry.find_agents(capability=required_capability)

        return {
            "message": "A2A delegation - placeholder",
            "found_agents": len(agents),
            "agents": [{"id": a.agent_id, "capabilities": a.capabilities} for a in agents[:5]],
        }

    async def _execute_workflow(self, request: EnterpriseRequest) -> Dict[str, Any]:
        """Execute hierarchical workflow."""
        # TODO: Wire hierarchical orchestrator
        return {
            "message": "Hierarchical orchestration - placeholder",
            "note": "Requires import fixes in orchestrator.hierarchical",
        }

    async def _fallback_execution(self, request: EnterpriseRequest) -> Dict[str, Any]:
        """Fallback for requests when enterprise features unavailable."""
        return {
            "message": "Fallback execution",
            "task_type": request.task_type,
            "note": "Enterprise features not yet fully integrated",
            "features_available": self.features_available,
        }

    def _get_used_features(self) -> List[str]:
        """Get list of features that were used."""
        return [name for name, available in self.features_available.items() if available]


# Singleton instance
_enterprise_gateway = None


def get_enterprise_gateway() -> EnterpriseGateway:
    """Get singleton enterprise gateway instance."""
    global _enterprise_gateway
    if _enterprise_gateway is None:
        _enterprise_gateway = EnterpriseGateway()
    return _enterprise_gateway
