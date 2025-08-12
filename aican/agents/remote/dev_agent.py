"""Consolidated Remote Development Agent.

Unifies remote development responsibilities (IDE ops, security checks,
integration automations, and monitoring) behind a single mode-driven
agent class.
"""

from __future__ import annotations

from typing import Dict, Any, Optional, cast
import os
from datetime import datetime

from aican.agents.specialized import BaseSpecializedAgent
from aican.state.models import AiCanAgentState
from aican.agents.registry_utils import register_agent


@register_agent(
    "remote_dev",
    aliases=[
        "vscode_remote",
        "remote_security",
        "ai_integration",
        "remote_monitoring",
    ],
)
class RemoteDevAgent(BaseSpecializedAgent):
    """Remote development agent with modes: ide, security, integration,
    monitoring.
    """

    def __init__(
        self,
        agent_id: str = "remote_dev",
        llm_model: Optional[object] = None,
        mode: str = "ide",
    ) -> None:
        super().__init__(agent_id, llm_model)
        self.mode = mode

    def _define_capabilities(self) -> Dict[str, float]:
        return {
            "ide_operations": 0.88,
            "remote_security": 0.87,
            "integration_setup": 0.86,
            "monitoring": 0.85,
        }

    async def execute(self, state: AiCanAgentState) -> Dict[str, Any]:
        # state is AiCanAgentState; use loose typing for optional extras
        task = cast(Dict[str, Any], state["tasks"][-1])
        # Pull optional remote_mode from task metadata if present
        meta = cast(Dict[str, Any], task.get("metadata", {}) or {})
        requested = meta.get("remote_mode") or self.mode
        mode = str(requested).lower()
        if mode not in {"ide", "security", "integration", "monitoring"}:
            mode = "ide"

        # Delegate to existing specialized agents for backward-compatible
        # behavior. To preserve DeprecationWarning capture in tests, avoid
        # importing legacy aican.agents.remote_dev unless explicitly enabled.
        try:
            legacy_ok = os.getenv(
                "AICAN_ENABLE_LEGACY_REMOTE_DEV", ""
            ).lower() in {
                "1",
                "true",
                "yes",
            }
            if not legacy_ok:
                raise ImportError("legacy remote_dev delegation disabled")

            from aican.agents.remote_dev import (
                VSCodeRemoteAgent,
                RemoteSecurityAgent,
                AIIntegrationAgent,
                RemoteMonitoringAgent,
            )
            mapping: Dict[str, Any] = {
                "ide": VSCodeRemoteAgent,
                "security": RemoteSecurityAgent,
                "integration": AIIntegrationAgent,
                "monitoring": RemoteMonitoringAgent,
            }
            cls = mapping.get(mode)
            if cls is None:
                raise RuntimeError("no_delegate")
            delegate = cls(f"remote_{mode}", self.llm)
            await delegate.initialize()
            out: Dict[str, Any] = await delegate.run(state)
            out.setdefault("mode", mode)
            out.setdefault("delegated_to", cls.__name__)
            return out
        except ImportError as e:
            # Return proper error instead of wrapped success
            return {
                "success": False,
                "error": f"ImportError: {str(e)}",
                "mode": mode,
                "action": f"remote_{mode}",
                "timestamp": datetime.now().isoformat(),
                "note": "Failed to import legacy RemoteDevAgent",
            }
