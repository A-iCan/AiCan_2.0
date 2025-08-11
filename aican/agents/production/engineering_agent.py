"""Consolidated Production Engineering Agent.

Unifies production-focused responsibilities (improve, harden, secure) behind a
single strategy-driven agent to reduce class proliferation and simplify
registry usage.
"""

from __future__ import annotations

from typing import Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime

from aican.agents.specialized import BaseSpecializedAgent
from aican.agents.registry_utils import register_agent


@dataclass
class StrategyDecision:
    strategy: str
    rationale: str


def _decide_strategy(description: str, default: str = "improve") -> StrategyDecision:
    d = description.lower()
    if any(k in d for k in ["vuln", "security", "xss", "csrf", "sast", "dependency"]):
        return StrategyDecision("secure", "Detected security-related keywords")
    if any(k in d for k in ["hardening", "stability", "resilience", "robust"]):
        return StrategyDecision("harden", "Detected hardening/resilience focus")
    if any(k in d for k in ["performance", "optimiz", "refactor", "improve"]):
        return StrategyDecision("improve", "Detected performance/refactor intent")
    return StrategyDecision(default, "Default strategy applied")


@register_agent(
    "production_engineering",
    aliases=[
        "production_code",
        "production_hardening",
        "production_security",
        "production_improver",
    ],
)
class ProductionEngineeringAgent(BaseSpecializedAgent):
    """Single production agent with strategy: improve, harden, secure."""

    def __init__(self, agent_id: str = "production_engineering", llm_model: Optional[object] = None, strategy: str = "improve"):
        super().__init__(agent_id, llm_model)
        self.strategy = strategy

    def _define_capabilities(self) -> Dict[str, float]:
        return {
            "code_improvement": 0.9,
            "hardening": 0.88,
            "security_fixing": 0.9,
            "refactoring": 0.85,
            "performance_optimization": 0.86,
        }

    async def execute(self, state) -> Dict[str, Any]:
        task = state["tasks"][-1]
        decision = _decide_strategy(task.get("description", ""), default=self.strategy)

        # Placeholder action: In future, dispatch to specific routines or modules.
        result = {
            "success": True,
            "strategy": decision.strategy,
            "rationale": decision.rationale,
            "timestamp": datetime.now().isoformat(),
        }
        return result

