#!/usr/bin/env python3
"""
Orchestration Guardrails Wrapper - SOP v25.2 Compliance

Enforces guardrails and claims validation for orchestrator workflows.
Implements 3-phase validation pipeline:
1. Claims Validation Gate - blocks false claims per anti-hallucination protocol
2. Metrics Guardrails - validates against 7 baseline guardrails
3. Workflow Execution - executes only if both phases pass
"""

import asyncio
from typing import Dict, Any, Tuple, Optional, Callable
from datetime import datetime, timezone


class GuardrailsValidator:
    """Validate workflow metrics against baseline guardrails per SOP v25.2."""

    GUARDRAILS = {
        "error_rate": {"baseline": 0.01, "tolerance": 0.50, "threshold": 0.015},
        "latency_p95_ms": {"baseline": 5000.0, "tolerance": 0.20, "threshold": 6000.0},
        "cost_per_request": {"baseline": 0.10, "tolerance": 0.50, "threshold": 0.15},
        "success_rate": {"baseline": 0.99, "tolerance": -0.05, "threshold": 0.94, "is_minimum": True},
        "validation_score": {"baseline": 1.0, "tolerance": -0.30, "threshold": 0.70, "is_minimum": True},
        "performance_regression_pct": {"baseline": 0.0, "tolerance": 20.0, "threshold": 20.0},
        "reliability_regression_pct": {"baseline": 0.0, "tolerance": 10.0, "threshold": 10.0}
    }

    async def validate_workflow_metrics(self, metrics: Dict[str, Any]) -> Tuple[bool, Dict[str, Any]]:
        """
        Validate all 7 baseline guardrails.

        Args:
            metrics: Dictionary with all metric values

        Returns:
            Tuple of (is_valid, result_dict) where result_dict contains:
            - violations: List of failed guardrail violations
            - passed_checks: List of passed guardrails
            - timestamp: When validation occurred
        """
        violations = []
        passed_checks = []

        for guardrail_name, guardrail_config in self.GUARDRAILS.items():
            if guardrail_name not in metrics:
                violations.append(f"{guardrail_name}: missing from metrics")
                continue

            value = metrics[guardrail_name]
            threshold = guardrail_config["threshold"]
            is_minimum = guardrail_config.get("is_minimum", False)

            # Check threshold
            if is_minimum:
                # For minimum thresholds (success_rate, validation_score)
                if value < threshold:
                    violations.append(f"{guardrail_name}: {value} below minimum {threshold}")
                else:
                    passed_checks.append(guardrail_name)
            else:
                # For maximum thresholds (error_rate, latency, cost, regression)
                if value > threshold:
                    violations.append(f"{guardrail_name}: {value} exceeds maximum {threshold}")
                else:
                    passed_checks.append(guardrail_name)

        is_valid = len(violations) == 0

        return is_valid, {
            "violations": violations,
            "passed_checks": passed_checks,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }


class ClaimsValidationGate:
    """Validate workflow claims per SOP v25.2 anti-hallucination protocol."""

    FORBIDDEN_CLAIMS = [
        "production-ready",
        "fully autonomous",
        "100% operational",
        "ready-to-merge",
        "enterprise-grade",
        "autonomous agent",
        "fully automated",
        "self-driving",
    ]

    async def validate_workflow_definition(self, workflow_config: Dict[str, Any]) -> Tuple[bool, Dict[str, Any]]:
        """
        Validate workflow definition against forbidden claims.

        Args:
            workflow_config: Dictionary with workflow configuration including name/description

        Returns:
            Tuple of (is_valid, result_dict) where result_dict contains:
            - blocked_claims: List of forbidden claims detected
            - timestamp: When validation occurred
        """
        blocked_claims = []
        config_text = str(workflow_config).lower()

        for forbidden_claim in self.FORBIDDEN_CLAIMS:
            if forbidden_claim.lower() in config_text:
                blocked_claims.append(forbidden_claim)

        is_valid = len(blocked_claims) == 0

        return is_valid, {
            "blocked_claims": blocked_claims,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }


class OrchestrationGuardrailsWrapper:
    """Wrapper enforcing SOP v25.2 pre-execution validation gates."""

    def __init__(self):
        """Initialize wrapper with validator and claims gate."""
        self.validator = GuardrailsValidator()
        self.claims_gate = ClaimsValidationGate()

    async def validate_only(
        self,
        workflow_config: Dict[str, Any],
        workflow_metrics: Dict[str, Any]
    ) -> Tuple[bool, Dict[str, Any]]:
        """
        Validate workflow without executing it.

        Args:
            workflow_config: Workflow configuration
            workflow_metrics: Workflow metrics

        Returns:
            Tuple of (success, result_dict)
        """
        # Phase 1: Claims validation
        claims_valid, claims_result = await self.claims_gate.validate_workflow_definition(workflow_config)

        if not claims_valid:
            return False, {
                "status": "blocked",
                "phase": "claims",
                "claims_result": {
                    "is_valid": False,
                    "blocked_claims": claims_result["blocked_claims"]
                }
            }

        # Phase 2: Metrics guardrails
        metrics_valid, metrics_result = await self.validator.validate_workflow_metrics(workflow_metrics)

        if not metrics_valid:
            return False, {
                "status": "blocked",
                "phase": "guardrails",
                "metrics_result": {
                    "is_valid": False,
                    "violations": metrics_result["violations"]
                }
            }

        # Both phases passed
        return True, {
            "status": "validated",
            "phase": "complete",
            "claims_result": {
                "is_valid": True,
                "blocked_claims": []
            },
            "metrics_result": {
                "is_valid": True,
                "violations": []
            }
        }

    async def execute_workflow(
        self,
        workflow_config: Dict[str, Any],
        workflow_metrics: Dict[str, Any],
        workflow_func: Optional[Callable] = None
    ) -> Tuple[bool, Dict[str, Any]]:
        """
        Validate and execute a workflow with guardrails enforcement.

        Args:
            workflow_config: Workflow configuration
            workflow_metrics: Workflow metrics for validation
            workflow_func: Optional async function to execute if validation passes

        Returns:
            Tuple of (success, result_dict)
        """
        # Phase 1: Claims validation
        claims_valid, claims_result = await self.claims_gate.validate_workflow_definition(workflow_config)

        if not claims_valid:
            return False, {
                "status": "blocked",
                "phase": "claims",
                "reason": "Forbidden claims detected",
                "blocked_claims": claims_result["blocked_claims"]
            }

        # Phase 2: Metrics guardrails
        metrics_valid, metrics_result = await self.validator.validate_workflow_metrics(workflow_metrics)

        if not metrics_valid:
            return False, {
                "status": "blocked",
                "phase": "guardrails",
                "reason": "Metrics violate guardrails",
                "violations": metrics_result["violations"]
            }

        # Phase 3: Execute workflow if validation passes
        if workflow_func is not None:
            try:
                result = await workflow_func()
                return True, {
                    "status": "success",
                    "phase": "execution",
                    "result": result,
                    "timestamp": datetime.now(timezone.utc).isoformat()
                }
            except Exception as e:
                return False, {
                    "status": "failed",
                    "phase": "execution",
                    "error": str(e),
                    "timestamp": datetime.now(timezone.utc).isoformat()
                }
        else:
            return True, {
                "status": "validated",
                "phase": "complete",
                "timestamp": datetime.now(timezone.utc).isoformat()
            }


# Singleton instance
_guardrails_wrapper_instance: Optional[OrchestrationGuardrailsWrapper] = None


def get_guardrails_wrapper() -> OrchestrationGuardrailsWrapper:
    """
    Get singleton instance of OrchestrationGuardrailsWrapper.

    Returns:
        Singleton wrapper instance
    """
    global _guardrails_wrapper_instance
    if _guardrails_wrapper_instance is None:
        _guardrails_wrapper_instance = OrchestrationGuardrailsWrapper()
    return _guardrails_wrapper_instance
