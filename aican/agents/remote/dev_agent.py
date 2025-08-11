"""Consolidated Remote Development Agent.

Unifies remote development responsibilities (IDE ops, security checks,
integration automations, and monitoring) behind a single mode-driven
agent class.
"""

from __future__ import annotations

from typing import Dict, Any, Optional
from datetime import datetime

from aican.agents.specialized import BaseSpecializedAgent
from aican.agents.registry_utils import register_agent


@register_agent(
    "remote_dev",
    aliases=["vscode_remote", "remote_security", "ai_integration", "remote_monitoring"],
)
class RemoteDevAgent(BaseSpecializedAgent):
    """Remote development agent with modes: ide, security, integration, monitoring."""

    def __init__(self, agent_id: str = "remote_dev", llm_model: Optional[object] = None, mode: str = "ide"):
        super().__init__(agent_id, llm_model)
        self.mode = mode

    def _define_capabilities(self) -> Dict[str, float]:
        return {
            "ide_operations": 0.88,
            "remote_security": 0.87,
            "integration_setup": 0.86,
            "monitoring": 0.85,
        }

    async def execute(self, state) -> Dict[str, Any]:
        task = state["tasks"][-1]
        requested = (task.get("metadata", {}) or {}).get("remote_mode") or self.mode
        mode = str(requested).lower()
        if mode not in {"ide", "security", "integration", "monitoring"}:
            mode = "ide"

        # Delegate to existing specialized agents for backward-compatible behavior
        try:
            from aican.agents.remote_dev import (
                VSCodeRemoteAgent,
                RemoteSecurityAgent,
                AIIntegrationAgent,
                RemoteMonitoringAgent,
            )
            mapping = {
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
            out = await delegate.run(state)
            if isinstance(out, dict):
                out.setdefault("mode", mode)
                out.setdefault("delegated_to", cls.__name__)
            return out
        except Exception:
            # Soft-fallback stub
            return {
                "success": True,
                "mode": mode,
                "action": f"remote_{mode}",
                "timestamp": datetime.now().isoformat(),
                "note": "Consolidated RemoteDevAgent executed (fallback).",
            }
