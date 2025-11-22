"""
Orchestration Integration - Wire Dev Scientific Method Framework into main orchestration system

Provides middleware layer that integrates hypothesis validation, metrics collection,
regression detection, and guardrail enforcement into workflow execution.
"""

import asyncio
import logging
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional
from datetime import datetime, timezone

from .hypothesis_system import HypothesisSystem, HypothesisState
from .experimentation import ExperimentRunner, ExperimentTracker, Experiment
from .metrics_engine import MetricsCollector
from .pruning_system import RegressionDetector, AutomaticPruner
from .guardrails import GuardrailEngine, create_standard_guardrails
from .integration_pipeline import CanaryDeployment, CanaryPhase, ValidationGate

logger = logging.getLogger(__name__)


@dataclass
class DevScienceConfig:
    """Configuration for Dev Scientific Method integration"""
    enable_hypothesis_validation: bool = True
    enable_metrics_collection: bool = True
    enable_regression_detection: bool = True
    enable_guardrails_enforcement: bool = True
    enable_canary_deployment: bool = True
    experiment_timeout_seconds: int = 300
    metrics_baseline: Dict[str, float] = None


class OrchestrationMiddleware:
    """Middleware that enforces Dev Scientific Method in workflow execution"""

    def __init__(self, config: DevScienceConfig = None):
        """Initialize orchestration middleware"""
        self.config = config or DevScienceConfig()
        self.hypothesis_system = HypothesisSystem()
        self.experiment_runner = ExperimentRunner(
            timeout_seconds=self.config.experiment_timeout_seconds
        )
        self.experiment_tracker = ExperimentTracker()
        self.metrics_collector = MetricsCollector()
        self.regression_detector = RegressionDetector(regression_threshold_percent=0.2)
        self.automatic_pruner = AutomaticPruner(self.regression_detector)
        self.guardrail_engine = create_standard_guardrails()
        self.validation_gate = ValidationGate(pass_rate_threshold=0.95)
        self.logger = logger

    async def validate_hypothesis(
        self,
        hypothesis_id: str,
        title: str,
        description: str,
        hypothesis_statement: str,
        success_criteria: str,
        sample_size: int = 30
    ) -> bool:
        """Validate and register a new hypothesis"""
        if not self.config.enable_hypothesis_validation:
            return True

        try:
            hypothesis = self.hypothesis_system.create_hypothesis(
                hypothesis_id=hypothesis_id,
                title=title,
                description=description,
                hypothesis_statement=hypothesis_statement,
                success_criteria=success_criteria,
                sample_size=sample_size
            )
            self.logger.info(f"Registered hypothesis: {hypothesis_id}")
            return True
        except ValueError as e:
            self.logger.error(f"Hypothesis validation failed: {e}")
            return False

    async def execute_with_hypothesis(
        self,
        hypothesis_id: str,
        task: Callable,
        task_args: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Execute a task with hypothesis validation and experiment tracking"""
        if task_args is None:
            task_args = {}

        # Check if hypothesis exists
        hypothesis = self.hypothesis_system.get_hypothesis(hypothesis_id)
        if hypothesis is None:
            self.logger.error(f"Hypothesis not found: {hypothesis_id}")
            return {"status": "failed", "error": "Hypothesis not found"}

        # Update hypothesis state to TESTING
        self.hypothesis_system.update_state(hypothesis_id, HypothesisState.TESTING)

        # Create and run experiment
        experiment_id = f"exp_{datetime.now(timezone.utc).timestamp()}"
        experiment = Experiment(
            experiment_id=experiment_id,
            name=hypothesis.title,
            hypothesis_id=hypothesis_id
        )

        # Execute task with metrics collection
        if self.config.enable_metrics_collection:
            experiment = await self.experiment_runner.run(experiment, task)
            self.experiment_tracker.record_experiment(experiment)

            # Log experiment results
            self.logger.info(
                f"Experiment completed: {experiment_id}, "
                f"status={experiment.status}, duration={experiment.duration_ms}ms"
            )

            # Update hypothesis with measurements
            for metric_name, metric_value in experiment.metrics.items():
                hypothesis.record_measurement(metric_name, metric_value)
        else:
            # Execute without tracking
            try:
                result = await task() if asyncio.iscoroutinefunction(task) else task()
                experiment.status = "completed"
                experiment.metrics = result if isinstance(result, dict) else {}
            except Exception as e:
                experiment.status = "failed"
                experiment.error = str(e)

        return {
            "experiment_id": experiment_id,
            "hypothesis_id": hypothesis_id,
            "status": experiment.status,
            "metrics": experiment.metrics,
            "error": experiment.error,
            "duration_ms": experiment.duration_ms
        }

    async def check_guardrails(
        self,
        metrics: Dict[str, float],
        deployment_id: str = None
    ) -> tuple[bool, List[Dict[str, Any]]]:
        """Check if metrics violate any guardrails"""
        if not self.config.enable_guardrails_enforcement:
            return True, []

        is_safe, violations = self.guardrail_engine.check_all_guardrails(metrics)

        if not is_safe:
            self.logger.warning(
                f"Guardrail violations detected for deployment {deployment_id}: "
                f"{len(violations)} violations"
            )
            for violation in violations:
                self.logger.warning(f"  - {violation.guardrail_name}: {violation.message}")

        return is_safe, violations

    async def detect_regressions(
        self,
        baseline_metrics: Dict[str, float],
        current_metrics: Dict[str, float],
        change_id: str = None
    ) -> bool:
        """Detect regressions and auto-prune if necessary"""
        if not self.config.enable_regression_detection:
            return True

        # Use automatic pruner to evaluate change
        should_keep = self.automatic_pruner.evaluate_change(
            change_id or f"change_{datetime.now(timezone.utc).timestamp()}",
            baseline_metrics,
            current_metrics
        )

        if not should_keep:
            self.logger.warning(f"Change pruned due to regression: {change_id}")

        return should_keep

    async def canary_deploy(
        self,
        change_id: str,
        deployment_function: Callable,
        phases: List[int] = None
    ) -> Dict[str, Any]:
        """Execute canary deployment with progressive rollout"""
        if not self.config.enable_canary_deployment:
            # Execute directly without canary
            return await deployment_function()

        if phases is None:
            phases = [5, 25, 100]  # 5%, 25%, 100% traffic

        deployment_id = f"dep_{datetime.now(timezone.utc).timestamp()}"
        results = {"deployment_id": deployment_id, "phases": []}

        for phase_idx, traffic_percent in enumerate(phases):
            phase = CanaryPhase.PHASE1 if traffic_percent == 5 else \
                    CanaryPhase.PHASE2 if traffic_percent == 25 else \
                    CanaryPhase.PHASE3

            canary = CanaryDeployment(
                deployment_id=deployment_id,
                change_id=change_id,
                phase=phase,
                traffic_percent=traffic_percent
            )

            self.logger.info(
                f"Canary deployment {deployment_id}: "
                f"Phase {phase_idx + 1} ({traffic_percent}% traffic)"
            )

            # Execute with metrics collection
            try:
                phase_result = await deployment_function()

                # Extract metrics
                if isinstance(phase_result, dict):
                    canary.pass_rate = phase_result.get("pass_rate", 0.95)
                    canary.error_rate = phase_result.get("error_rate", 0.01)

                # Check if we can promote to next phase
                if not self.validation_gate.can_promote(canary):
                    self.logger.warning(
                        f"Canary deployment blocked at phase {phase}: "
                        f"pass_rate {canary.pass_rate} < threshold 0.95"
                    )
                    return {
                        "status": "blocked",
                        "deployment_id": deployment_id,
                        "blocked_at_phase": phase,
                        "phases": [{
                            "phase": phase.value,
                            "traffic_percent": traffic_percent,
                            "status": "blocked",
                            "pass_rate": canary.pass_rate,
                            "error_rate": canary.error_rate
                        }],
                        "metrics": {
                            "pass_rate": canary.pass_rate,
                            "error_rate": canary.error_rate
                        }
                    }

                results["phases"].append({
                    "phase": phase.value,
                    "traffic_percent": traffic_percent,
                    "status": "completed",
                    "pass_rate": canary.pass_rate,
                    "error_rate": canary.error_rate
                })

            except Exception as e:
                self.logger.error(f"Canary phase {phase} failed: {e}")
                return {
                    "status": "failed",
                    "deployment_id": deployment_id,
                    "error": str(e),
                    "failed_at_phase": phase.value
                }

        results["status"] = "completed"
        return results

    def get_status(self) -> Dict[str, Any]:
        """Get middleware status"""
        return {
            "hypothesis_count": len(self.hypothesis_system.hypotheses),
            "experiment_count": len(self.experiment_tracker.experiments),
            "pruned_changes": len(self.automatic_pruner.pruned_changes),
            "guardrails_registered": len(self.guardrail_engine.guardrails),
            "config": {
                "enable_hypothesis_validation": self.config.enable_hypothesis_validation,
                "enable_metrics_collection": self.config.enable_metrics_collection,
                "enable_regression_detection": self.config.enable_regression_detection,
                "enable_guardrails_enforcement": self.config.enable_guardrails_enforcement,
                "enable_canary_deployment": self.config.enable_canary_deployment,
            }
        }


# Singleton instance
_middleware_instance: Optional[OrchestrationMiddleware] = None


def get_orchestration_middleware(config: DevScienceConfig = None) -> OrchestrationMiddleware:
    """Get or create singleton middleware instance

    If config is provided, creates a new instance (for testing purposes).
    This allows tests to instantiate middleware with different configs.
    """
    global _middleware_instance
    # Allow explicit config override for testing
    if config is not None:
        return OrchestrationMiddleware(config)
    # Return singleton for normal operation
    if _middleware_instance is None:
        _middleware_instance = OrchestrationMiddleware()
    return _middleware_instance


async def integrate_dev_science_method(orchestrator_class):
    """Decorator to integrate Dev Scientific Method into orchestrator class"""
    def decorator(execute_func):
        async def wrapped(*args, **kwargs):
            middleware = get_orchestration_middleware()
            
            # Extract config if provided
            config = kwargs.get("dev_science_config", DevScienceConfig())
            
            # Execute original function
            result = await execute_func(*args, **kwargs)
            
            # Post-process with framework
            if config.enable_guardrails_enforcement and isinstance(result, dict):
                metrics = result.get("metrics", {})
                is_safe, violations = await middleware.check_guardrails(metrics)
                result["guardrails_safe"] = is_safe
                result["guardrail_violations"] = violations
            
            return result
        
        return wrapped
    
    return decorator


