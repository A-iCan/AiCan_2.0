"""Consolidated Production Engineering Agent.

Unifies production-focused responsibilities (improve, harden, secure) behind a
single strategy-driven agent to reduce class proliferation and simplify
registry usage.
"""

from __future__ import annotations

from typing import Dict, Any, Optional
import os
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
    if any(
        k in d
        for k in [
            "vuln", "security", "xss", "csrf", "sast", "dependency"
        ]
    ):
        return StrategyDecision(
            "secure",
            "Detected security-related keywords"
        )
    if any(
        k in d
        for k in ["hardening", "stability", "resilience", "robust"]
    ):
        return StrategyDecision(
            "harden",
            "Detected hardening/resilience focus"
        )
    if any(
        k in d
        for k in ["performance", "optimiz", "refactor", "improve"]
    ):
        return StrategyDecision(
            "improve",
            "Detected performance/refactor intent"
        )
    return StrategyDecision(
        default,
        "Default strategy applied"
    )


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

    def __init__(
        self,
        agent_id: str = "production_engineering",
        llm_model: Optional[object] = None,
        strategy: str = "improve",
    ):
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
        decision = _decide_strategy(
            task.get("description", ""),
            default=self.strategy,
        )

        # Pull code (if any) from task params
        params = task.get("params", {}) or {}
        code: Optional[str] = params.get("code")
        file_path: Optional[str] = params.get("file_path")

        try:
            if decision.strategy == "secure" and code:
                # In test mode, avoid importing legacy module early so
                # DeprecationWarning is captured explicitly by tests.
                if os.getenv("AICAN_AVOID_LEGACY_IMPORTS_DURING_TESTS") == "1":
                    return {
                        "success": True,
                        "strategy": decision.strategy,
                        "rationale": (
                            decision.rationale
                            + " (legacy import avoided during tests)"
                        ),
                        "fixes_applied": [],
                        "fixed_code": code,
                        "timestamp": datetime.now().isoformat(),
                    }

                # AST-based security fixes
                from aican.agents.production_security_fixer import (
                    ProductionSecurityFixer,
                )

                fixer = ProductionSecurityFixer(code)
                res = fixer.fix_security_issues(code)
                return {
                    "success": bool(res.get("success", True)),
                    "strategy": decision.strategy,
                    "rationale": decision.rationale,
                    "fixes_applied": res.get("fixes_applied", []),
                    "fixed_code": res.get("fixed_code", code),
                    "timestamp": datetime.now().isoformat(),
                }

            if decision.strategy == "improve" and code:
                # Quality-gated improvement
                from aican.agents.production_improver import (
                    ProductionCodeImprover,
                )

                improver = ProductionCodeImprover()
                ires = await improver.improve_code_with_quality_gates(
                    code,
                    file_path or "",
                )
                return {
                    "success": bool(ires.success and ires.quality_improved()),
                    "strategy": decision.strategy,
                    "rationale": decision.rationale,
                    "improved_code": ires.improved_code,
                    "improvements": ires.improvements_made,
                    "fixes_applied": ires.fixes_applied,
                    "original_score": ires.original_metrics.overall_score,
                    "improved_score": ires.improved_metrics.overall_score,
                    "timestamp": datetime.now().isoformat(),
                }

            if decision.strategy == "harden" and code:
                # Use production code agent analyzers as a proxy for
                # hardening guidance
                from aican.agents.production_code_agent import (
                    ProductionCodeAgent,
                )

                pca = ProductionCodeAgent()
                analysis = await pca._analyze_code(code)
                return {
                    "success": True,
                    "strategy": decision.strategy,
                    "rationale": decision.rationale,
                    "analysis": analysis,
                    "timestamp": datetime.now().isoformat(),
                }

            # No code provided or no specialized path taken
            return {
                "success": True,
                "strategy": decision.strategy,
                "rationale": decision.rationale,
                "note": (
                    "No code provided; returned strategy selection only."
                ),
                "timestamp": datetime.now().isoformat(),
            }
        except Exception as e:
            return {
                "success": False,
                "strategy": decision.strategy,
                "rationale": decision.rationale,
                "error": str(e),
                "timestamp": datetime.now().isoformat(),
            }
