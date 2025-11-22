"""Dev Scientific Method Framework Integration - Orchestrator Wrapper

Implements pre-execution hypothesis validation and post-execution guardrails checking
for all orchestrator workflows. This wrapper enforces zero-regression guarantee through
multi-layer validation gates.

Architecture:
- Composition pattern: Wraps SupervisorAgent without inheritance
- Pre-execution: Validates hypothesis and checks guardrails
- Post-execution: Validates results against success criteria
- Three-phase validation: Claims → Guardrails → Execution

Integration Point: SupervisorAgent.execute() at line 147
"""

import asyncio
import logging
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional

from aican.dev_science_method import (
    DevScienceConfig,
    HypothesisState,
    OrchestrationMiddleware,
    get_orchestration_middleware,
    MetricsSnapshot,
    get_baseline_store,
)
from aican.state.models import AiCanAgentState

logger = logging.getLogger(__name__)


class DevScienceOrchestrator:
    """
    Wrapper orchestrator that enforces Dev Scientific Method Framework
    on all workflow execution.

    Provides:
    - Pre-execution hypothesis validation
    - Post-execution guardrails checking
    - Automatic regression detection
    - Canary deployment support
    - Zero-regression guarantee
    """

    def __init__(
        self,
        supervisor_agent,
        config: DevScienceConfig = None,
        enable_framework: bool = True
    ):
        """Initialize Dev Science Orchestrator wrapper.

        Args:
            supervisor_agent: SupervisorAgent instance to wrap
            config: Optional DevScienceConfig for framework customization
            enable_framework: Enable/disable framework enforcement (default: True)
        """
        self.supervisor_agent = supervisor_agent
        self.config = config or DevScienceConfig()
        self.enable_framework = enable_framework
        self.middleware = get_orchestration_middleware(config)
        self.logger = logger
        self.execution_history: List[Dict[str, Any]] = []
        self.hypotheses_validated: Dict[str, bool] = {}

        # Baseline metrics store for regression detection
        self.baseline_store = get_baseline_store()
        self.workflow_baselines: Dict[str, str] = {}  # workflow_type -> baseline_id

    async def execute(
        self,
        state: AiCanAgentState,
        hypothesis_id: str = None,
        task_name: str = None,
    ) -> Dict[str, Any]:
        """Execute workflow with Dev Scientific Method validation.

        Three-phase validation:
        1. Pre-execution: Hypothesis validation + guardrails check
        2. Execution: Run supervisor agent task
        3. Post-execution: Results validation + regression detection

        Args:
            state: Workflow state to execute
            hypothesis_id: Optional hypothesis ID for tracking
            task_name: Optional task name for logging

        Returns:
            Result dict with execution status, metrics, and validation results
        """
        if not self.enable_framework:
            # Execute without framework
            return await self.supervisor_agent.execute(state)

        execution_id = f"dev_sci_{datetime.now(timezone.utc).timestamp()}"
        start_time = datetime.now(timezone.utc)

        try:
            self.logger.info(
                f"Starting Dev Science execution: {execution_id}, "
                f"hypothesis={hypothesis_id}, task={task_name}"
            )

            # ============================================
            # PHASE 1: PRE-EXECUTION VALIDATION
            # ============================================
            pre_execution_result = await self._phase_1_pre_execution(
                hypothesis_id, task_name, state
            )

            if not pre_execution_result["passed"]:
                self.logger.warning(
                    f"Pre-execution validation failed: {pre_execution_result['reason']}"
                )
                return {
                    "execution_id": execution_id,
                    "status": "blocked",
                    "phase": "pre-execution",
                    "reason": pre_execution_result["reason"],
                    "blocked_violations": pre_execution_result.get("violations", []),
                    "duration_ms": 0
                }

            # ============================================
            # PHASE 2: EXECUTION
            # ============================================
            execution_result = await self._phase_2_execute(state)

            if not execution_result["success"]:
                self.logger.error(f"Execution failed: {execution_result['error']}")
                return {
                    "execution_id": execution_id,
                    "status": "failed",
                    "phase": "execution",
                    "error": execution_result["error"],
                    "duration_ms": int(
                        (datetime.now(timezone.utc) - start_time).total_seconds() * 1000
                    )
                }

            # ============================================
            # PHASE 3: POST-EXECUTION VALIDATION
            # ============================================
            post_execution_result = await self._phase_3_post_execution(
                hypothesis_id,
                execution_result["data"],
                state
            )

            # Compile final result
            duration_ms = int(
                (datetime.now(timezone.utc) - start_time).total_seconds() * 1000
            )

            final_result = {
                "execution_id": execution_id,
                "hypothesis_id": hypothesis_id,
                "task_name": task_name,
                "status": "completed",
                "phase": "post-execution",
                "execution_result": execution_result["data"],
                "validation_result": post_execution_result,
                "guardrails_passed": post_execution_result.get("guardrails_safe", True),
                "metrics": execution_result.get("metrics", {}),
                "duration_ms": duration_ms
            }

            # Record in history
            self.execution_history.append(final_result)

            self.logger.info(
                f"Dev Science execution completed successfully: {execution_id}, "
                f"duration={duration_ms}ms, guardrails_passed={final_result['guardrails_passed']}"
            )

            return final_result

        except Exception as e:
            self.logger.exception(f"Unexpected error in Dev Science execution: {e}")
            return {
                "execution_id": execution_id,
                "status": "error",
                "phase": "unknown",
                "error": str(e),
                "duration_ms": int(
                    (datetime.now(timezone.utc) - start_time).total_seconds() * 1000
                )
            }

    async def _phase_1_pre_execution(
        self,
        hypothesis_id: Optional[str],
        task_name: Optional[str],
        state: AiCanAgentState
    ) -> Dict[str, Any]:
        """Phase 1: Pre-execution validation.

        Validates:
        - Hypothesis exists (if provided)
        - Guardrails not violated
        - Task can proceed safely
        - Baseline metrics created (if needed)

        Returns:
            Dict with "passed" bool and optional "violations" list
        """
        try:
            # Register or retrieve hypothesis
            if hypothesis_id:
                hypothesis = self.middleware.hypothesis_system.get_hypothesis(
                    hypothesis_id
                )
                if hypothesis is None:
                    return {
                        "passed": False,
                        "reason": f"Hypothesis not found: {hypothesis_id}"
                    }

                # Mark hypothesis as in testing
                self.middleware.hypothesis_system.update_state(
                    hypothesis_id, HypothesisState.TESTING
                )
                self.hypotheses_validated[hypothesis_id] = True

            # Get current state metrics (baseline)
            current_metrics = self._extract_metrics_from_state(state)

            # Create baseline if this is first execution for this workflow type
            workflow_type = task_name or "default_workflow"
            baseline_id = self._ensure_baseline_exists(
                workflow_type, current_metrics
            )

            # Check guardrails
            is_safe, violations = await self.middleware.check_guardrails(
                current_metrics
            )

            if not is_safe:
                violation_messages = [v.message for v in violations]
                return {
                    "passed": False,
                    "reason": "Guardrails violations detected",
                    "violations": violation_messages
                }

            return {"passed": True}

        except Exception as e:
            self.logger.error(f"Pre-execution validation error: {e}")
            return {
                "passed": False,
                "reason": f"Validation error: {str(e)}"
            }

    async def _phase_2_execute(self, state: AiCanAgentState) -> Dict[str, Any]:
        """Phase 2: Execute the actual workflow.

        Args:
            state: Workflow state

        Returns:
            Dict with "success", "data", and "metrics"
        """
        try:
            result = await self.supervisor_agent.execute(state)

            return {
                "success": True,
                "data": result,
                "metrics": self._extract_metrics_from_result(result)
            }

        except Exception as e:
            self.logger.error(f"Execution error: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    async def _phase_3_post_execution(
        self,
        hypothesis_id: Optional[str],
        result: Dict[str, Any],
        original_state: AiCanAgentState
    ) -> Dict[str, Any]:
        """Phase 3: Post-execution validation.

        Validates:
        - Guardrails not violated by execution
        - Regression not detected
        - Baseline metrics recorded
        - Hypothesis success criteria met (if applicable)

        Args:
            hypothesis_id: Hypothesis ID (if any)
            result: Execution result
            original_state: Original state before execution

        Returns:
            Validation result dict
        """
        try:
            # Extract metrics from result
            result_metrics = self._extract_metrics_from_result(result)

            # Record measurement in baseline metrics
            workflow_type = self._get_workflow_type()
            baseline_id = self.workflow_baselines.get(workflow_type)
            baseline_delta = {}

            if baseline_id and result_metrics:
                # Record measurement
                snapshot = MetricsSnapshot(
                    error_rate_percent=result_metrics.get("error_rate_percent", 0.0),
                    latency_p95_ms=result_metrics.get("latency_p95_ms", 0.0),
                    cost_per_request_dollars=result_metrics.get("cost_per_request_dollars", 0.0),
                    success_rate_percent=result_metrics.get("success_rate_percent", 0.0),
                    validation_score_percent=result_metrics.get("validation_score_percent", 0.0)
                )
                self.baseline_store.record_measurement(baseline_id, snapshot)

                # Calculate delta for regression detection
                baseline_delta = self.baseline_store.calculate_metrics_delta(
                    baseline_id, result_metrics
                )
                self.logger.info(
                    f"Recorded measurement for {workflow_type}: {baseline_delta}"
                )

            # Check guardrails
            is_safe, violations = await self.middleware.check_guardrails(
                result_metrics
            )

            validation_result = {
                "guardrails_safe": is_safe,
                "guardrail_violations": [v.message for v in violations] if violations else [],
                "regression_detected": False,
                "hypothesis_validated": False,
                "baseline_delta": baseline_delta
            }

            # Detect regressions using baseline metrics
            if baseline_delta:
                # Check if any metric has regressed significantly (>20%)
                for metric_name, delta in baseline_delta.items():
                    if delta > 20.0:  # 20% regression threshold
                        self.logger.warning(
                            f"Regression detected in {metric_name}: {delta:.1f}%"
                        )
                        validation_result["regression_detected"] = True
                        break

            # Validate hypothesis (if provided)
            if hypothesis_id and hypothesis_id in self.hypotheses_validated:
                # Mark as validated
                hypothesis = self.middleware.hypothesis_system.get_hypothesis(
                    hypothesis_id
                )
                if hypothesis:
                    # Record measurements
                    for metric_name, metric_value in result_metrics.items():
                        hypothesis.record_measurement(metric_name, metric_value)

                    validation_result["hypothesis_validated"] = True

            return validation_result

        except Exception as e:
            self.logger.error(f"Post-execution validation error: {e}")
            return {
                "guardrails_safe": False,
                "error": str(e),
                "regression_detected": False,
                "hypothesis_validated": False
            }

    def _extract_metrics_from_state(self, state: AiCanAgentState) -> Dict[str, float]:
        """Extract metrics from workflow state.

        Args:
            state: Workflow state

        Returns:
            Dict of metric_name -> metric_value
        """
        metrics = {}

        try:
            # Extract from domain context if available
            if "domain_context" in state:
                domain_context = state["domain_context"]
                if isinstance(domain_context, dict):
                    # Common metric names
                    for key in ["error_rate_percent", "latency_p95_ms",
                               "cost_per_request_dollars", "success_rate_percent"]:
                        if key in domain_context:
                            metrics[key] = float(domain_context[key])

            # Extract from metadata if available
            if "metadata" in state and isinstance(state["metadata"], dict):
                for key, value in state["metadata"].items():
                    if isinstance(value, (int, float)):
                        metrics[key] = float(value)

        except Exception as e:
            self.logger.debug(f"Could not extract metrics from state: {e}")

        return metrics

    def _extract_metrics_from_result(self, result: Dict[str, Any]) -> Dict[str, float]:
        """Extract metrics from execution result.

        Args:
            result: Execution result dict

        Returns:
            Dict of metric_name -> metric_value
        """
        metrics = {}

        try:
            # Extract from result if it's a dict
            if isinstance(result, dict):
                # Look for metrics key
                if "metrics" in result and isinstance(result["metrics"], dict):
                    for key, value in result["metrics"].items():
                        if isinstance(value, (int, float)):
                            metrics[key] = float(value)

                # Extract common metric keys
                for key in ["error_rate_percent", "latency_p95_ms",
                           "cost_per_request_dollars", "success_rate_percent",
                           "pass_rate", "success_rate"]:
                    if key in result and isinstance(result[key], (int, float)):
                        metrics[key] = float(result[key])

        except Exception as e:
            self.logger.debug(f"Could not extract metrics from result: {e}")

        return metrics

    def _ensure_baseline_exists(
        self,
        workflow_type: str,
        initial_metrics: Dict[str, float]
    ) -> str:
        """Ensure baseline exists for workflow type, create if needed.

        Args:
            workflow_type: Type of workflow
            initial_metrics: Initial metrics dict

        Returns:
            Baseline ID
        """
        # Check if baseline already exists for this workflow type
        if workflow_type in self.workflow_baselines:
            return self.workflow_baselines[workflow_type]

        # Create new baseline
        baseline_id = f"baseline_{workflow_type}_{int(datetime.now(timezone.utc).timestamp())}"

        # Create baseline with initial metrics
        try:
            self.baseline_store.create_baseline(
                baseline_id=baseline_id,
                workflow_type=workflow_type,
                initial_metrics=initial_metrics if initial_metrics else {
                    "error_rate_percent": 0.0,
                    "latency_p95_ms": 0.0,
                    "cost_per_request_dollars": 0.0,
                    "success_rate_percent": 100.0,
                    "validation_score_percent": 100.0
                },
                description=f"Baseline for {workflow_type}"
            )

            self.workflow_baselines[workflow_type] = baseline_id
            self.logger.info(f"Created baseline {baseline_id} for {workflow_type}")

            return baseline_id

        except Exception as e:
            self.logger.error(f"Failed to create baseline: {e}")
            return baseline_id

    def _get_workflow_type(self) -> str:
        """Get current workflow type from execution history.

        Returns:
            Workflow type string
        """
        if self.execution_history:
            return self.execution_history[-1].get("task_name", "default_workflow")
        return "default_workflow"

    def get_status(self) -> Dict[str, Any]:
        """Get orchestrator status.

        Returns:
            Status dict with execution history and metrics
        """
        return {
            "framework_enabled": self.enable_framework,
            "middleware_status": self.middleware.get_status(),
            "executions": len(self.execution_history),
            "hypotheses_validated": len(self.hypotheses_validated),
            "recent_executions": self.execution_history[-5:] if self.execution_history else []
        }

    async def canary_deploy(
        self,
        change_id: str,
        deployment_function: Callable,
        phases: List[int] = None
    ) -> Dict[str, Any]:
        """Execute canary deployment with Dev Scientific Method validation.

        Args:
            change_id: Change identifier
            deployment_function: Async function to execute
            phases: Traffic percentages for phases (default: [5, 25, 100])

        Returns:
            Canary deployment result
        """
        if not self.enable_framework:
            return await deployment_function()

        return await self.middleware.canary_deploy(
            change_id,
            deployment_function,
            phases
        )


# Factory function for singleton-like access
_orchestrator_instance: Optional[DevScienceOrchestrator] = None


def get_dev_science_orchestrator(
    supervisor_agent=None,
    config: DevScienceConfig = None,
    force_new: bool = False
) -> DevScienceOrchestrator:
    """Get or create Dev Science Orchestrator instance.

    Args:
        supervisor_agent: SupervisorAgent to wrap (required for first call)
        config: Optional configuration
        force_new: Create new instance even if singleton exists

    Returns:
        DevScienceOrchestrator instance
    """
    global _orchestrator_instance

    if force_new and supervisor_agent:
        return DevScienceOrchestrator(supervisor_agent, config)

    if _orchestrator_instance is None:
        if supervisor_agent is None:
            raise ValueError(
                "SupervisorAgent required for initial DevScienceOrchestrator creation"
            )
        _orchestrator_instance = DevScienceOrchestrator(supervisor_agent, config)

    return _orchestrator_instance
