"""
Scientific Method Pipeline

Unified pipeline connecting all phases:
Generate → Execute → Measure → Decide → Deploy → Learn

This is the main entry point for the AiCan Dev Scientific Method framework.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Tuple
from uuid import uuid4

from .h0m import H0MFramework, Hypothesis, HypothesisStatus, StatisticalResult
from .kio import KIODecisionEngine, KIODecision, ComponentAssessment
from .experiment import ExperimentExecutor, ExperimentConfig, ExperimentResult, ExecutionMode
from .guardrails import RegressionPreventionSystem, GuardrailResult, BaselineMetric


@dataclass
class PipelineResult:
    """Complete result from scientific method pipeline"""
    pipeline_id: str
    hypothesis: Hypothesis
    experiment_result: ExperimentResult
    statistical_results: Dict[str, StatisticalResult]
    guardrail_results: List[GuardrailResult]
    assessments: Dict[str, ComponentAssessment]
    decisions: Dict[str, KIODecision]
    overall_recommendation: str  # "DEPLOY", "HOLD", "ROLLBACK"
    started_at: datetime
    completed_at: datetime
    execution_time_seconds: float
    success: bool
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for persistence"""
        return {
            "pipeline_id": self.pipeline_id,
            "hypothesis_id": self.hypothesis.hypothesis_id,
            "experiment_id": self.experiment_result.experiment_id,
            "overall_recommendation": self.overall_recommendation,
            "started_at": self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat(),
            "execution_time_seconds": self.execution_time_seconds,
            "success": self.success,
            "error_message": self.error_message,
            "statistical_results_count": len(self.statistical_results),
            "guardrail_results_count": len(self.guardrail_results),
            "decisions_count": len(self.decisions),
            "metadata": self.metadata,
        }


class ScientificMethodPipeline:
    """
    Production-grade scientific method pipeline.

    Phases:
    1. GENERATE: Create hypothesis (user-provided or auto-generated)
    2. EXECUTE: Run experiment with A/B testing
    3. MEASURE: Collect measurements and validate
    4. ANALYZE: Statistical analysis (H0M framework)
    5. DECIDE: Make KIO decision (Keep/Integrate/Omit)
    6. REPORT: Generate comprehensive report

    Future: DEPLOY → LEARN feedback loop
    """

    def __init__(
        self,
        min_samples: int = 30,
        confidence_level: float = 0.95,
        keep_threshold: float = 0.70,
        integrate_threshold: float = 0.40,
        circuit_breaker_threshold: float = 0.5
    ):
        """
        Initialize scientific method pipeline.

        Args:
            min_samples: Minimum samples for statistical validity (default: 30)
            confidence_level: Confidence level for statistical tests (default: 0.95)
            keep_threshold: NNP threshold for KEEP decision (default: 0.70)
            integrate_threshold: NNP threshold for INTEGRATE decision (default: 0.40)
            circuit_breaker_threshold: Error rate threshold to auto-stop (default: 0.5)
        """
        self.h0m = H0MFramework(min_samples=min_samples, confidence_level=confidence_level)
        self.kio = KIODecisionEngine(
            keep_threshold=keep_threshold,
            integrate_threshold=integrate_threshold
        )
        self.executor = ExperimentExecutor(circuit_breaker_threshold=circuit_breaker_threshold)
        self.guardrails = RegressionPreventionSystem()
        self._baselines: Dict[str, BaselineMetric] = {}

    def run_full_pipeline(
        self,
        hypothesis: Hypothesis,
        variant_a_func: Callable[[], Dict[str, float]],
        variant_b_func: Callable[[], Dict[str, float]],
        metrics_to_collect: List[str],
        cost: float,
        sample_size: Optional[int] = None,
        execution_mode: ExecutionMode = ExecutionMode.PARALLEL,
        baselines: Optional[Dict[str, BaselineMetric]] = None
    ) -> PipelineResult:
        """
        Run complete scientific method pipeline.

        Args:
            hypothesis: Hypothesis to test
            variant_a_func: Function that executes variant A (baseline)
            variant_b_func: Function that executes variant B (treatment)
            metrics_to_collect: List of metric names to collect
            cost: Cost of deploying this experiment
            sample_size: Optional sample size (default: hypothesis.min_samples)
            execution_mode: Execution mode (default: PARALLEL)
            baselines: Optional dict mapping metric_name to BaselineMetric

        Returns:
            PipelineResult with complete analysis and recommendations
        """
        pipeline_id = f"pipeline_{uuid4().hex[:16]}"
        started_at = datetime.utcnow()

        try:
            # Phase 1: Validate hypothesis
            self._validate_hypothesis(hypothesis)

            # Phase 2: Execute experiment
            sample_size = sample_size or hypothesis.min_samples
            config = ExperimentConfig(
                hypothesis=hypothesis,
                sample_size=sample_size,
                mode=execution_mode
            )

            experiment_result = self.executor.run(
                config=config,
                variant_a_func=variant_a_func,
                variant_b_func=variant_b_func,
                metrics_to_collect=metrics_to_collect
            )

            # Phase 3: Validate measurements with guardrails
            guardrail_results = []
            if baselines:
                self._baselines.update(baselines)

            for metric_name, (meas_a, meas_b) in experiment_result.measurements.items():
                baseline = self._baselines.get(metric_name)
                # Validate both variants
                guardrail_results.extend(
                    self.guardrails.validate_measurements(meas_a, baseline)
                )
                guardrail_results.extend(
                    self.guardrails.validate_measurements(meas_b, baseline)
                )

            # Phase 4: Statistical analysis (H0M)
            statistical_results = {}
            for metric_name, (meas_a, meas_b) in experiment_result.measurements.items():
                # Create guardrail check dict
                guardrail_checks = {
                    r.guardrail_name: r.passed
                    for r in guardrail_results
                    if metric_name in r.guardrail_name or "overall" in r.guardrail_name.lower()
                }

                # Analyze
                stat_result = self.h0m.analyze(meas_a, meas_b, guardrail_checks)
                statistical_results[metric_name] = stat_result

                # Validate statistical result with guardrails
                stat_guardrails = self.guardrails.validate_statistical_result(stat_result)
                guardrail_results.extend(stat_guardrails)

            # Phase 5: Make KIO decisions
            assessments = {}
            decisions = {}

            for metric_name, stat_result in statistical_results.items():
                # Assess component
                assessment = self.kio.assess_component(
                    component_name=f"{hypothesis.hypothesis_id}_{metric_name}",
                    statistical_result=stat_result,
                    cost=cost,
                    metadata={"metric_name": metric_name}
                )
                assessments[metric_name] = assessment

                # Make decision
                decision = self.kio.make_decision(assessment)
                decisions[metric_name] = decision

            # Phase 6: Determine overall recommendation
            overall_recommendation = self._determine_overall_recommendation(
                decisions, guardrail_results
            )

            # Update hypothesis status
            hypothesis.status = self._determine_hypothesis_status(overall_recommendation)

            # Create pipeline result
            completed_at = datetime.utcnow()
            execution_time = (completed_at - started_at).total_seconds()

            return PipelineResult(
                pipeline_id=pipeline_id,
                hypothesis=hypothesis,
                experiment_result=experiment_result,
                statistical_results=statistical_results,
                guardrail_results=guardrail_results,
                assessments=assessments,
                decisions=decisions,
                overall_recommendation=overall_recommendation,
                started_at=started_at,
                completed_at=completed_at,
                execution_time_seconds=execution_time,
                success=True,
                metadata={
                    "metrics_analyzed": len(metrics_to_collect),
                    "guardrails_passed": self.guardrails.all_guardrails_passed(guardrail_results),
                    "sample_size": sample_size,
                    "execution_mode": execution_mode.value
                }
            )

        except Exception as e:
            # Pipeline failed
            hypothesis.status = HypothesisStatus.INCONCLUSIVE
            completed_at = datetime.utcnow()
            execution_time = (completed_at - started_at).total_seconds()

            return PipelineResult(
                pipeline_id=pipeline_id,
                hypothesis=hypothesis,
                experiment_result=ExperimentResult(
                    experiment_id="failed",
                    hypothesis_id=hypothesis.hypothesis_id,
                    measurements={},
                    execution_time_seconds=execution_time,
                    samples_collected_a=0,
                    samples_collected_b=0,
                    status="failed",
                    error_message=str(e)
                ),
                statistical_results={},
                guardrail_results=[],
                assessments={},
                decisions={},
                overall_recommendation="ROLLBACK",
                started_at=started_at,
                completed_at=completed_at,
                execution_time_seconds=execution_time,
                success=False,
                error_message=str(e)
            )

    def _validate_hypothesis(self, hypothesis: Hypothesis) -> None:
        """Validate hypothesis before execution"""
        if not hypothesis.statement:
            raise ValueError("Hypothesis statement cannot be empty")
        if not hypothesis.success_criteria:
            raise ValueError("Success criteria must be defined")
        if not hypothesis.baseline_metrics:
            raise ValueError("Baseline metrics must be defined")

    def _determine_overall_recommendation(
        self,
        decisions: Dict[str, KIODecision],
        guardrail_results: List[GuardrailResult]
    ) -> str:
        """
        Determine overall recommendation from individual metric decisions.

        Logic:
        - If any guardrail CRITICAL failure → ROLLBACK
        - If all decisions are KEEP → DEPLOY
        - If any decision is OMIT → ROLLBACK
        - If mix of KEEP and INTEGRATE → HOLD
        - Otherwise → HOLD
        """
        # Check for critical guardrail failures
        critical_failures = self.guardrails.get_critical_failures(guardrail_results)
        if critical_failures:
            return "ROLLBACK"

        if not decisions:
            return "HOLD"

        decision_actions = [d.action.value for d in decisions.values()]

        # If any OMIT → ROLLBACK
        if "omit" in decision_actions:
            return "ROLLBACK"

        # If all KEEP → DEPLOY
        if all(action == "keep" for action in decision_actions):
            return "DEPLOY"

        # Otherwise → HOLD
        return "HOLD"

    def _determine_hypothesis_status(self, recommendation: str) -> HypothesisStatus:
        """Determine hypothesis status from recommendation"""
        if recommendation == "DEPLOY":
            return HypothesisStatus.SUPPORTED
        elif recommendation == "ROLLBACK":
            return HypothesisStatus.REFUTED
        else:  # HOLD
            return HypothesisStatus.INCONCLUSIVE

    def register_baseline(self, metric_name: str, baseline: BaselineMetric) -> None:
        """Register a baseline metric for comparison"""
        self._baselines[metric_name] = baseline

    def calculate_and_register_baseline(
        self,
        component_name: str,
        metric_name: str,
        historical_samples: List[float],
        validity_days: int = 30
    ) -> BaselineMetric:
        """
        Calculate baseline from historical data and register it.

        Returns:
            BaselineMetric object
        """
        baseline = self.guardrails.calculate_baseline(
            component_name=component_name,
            metric_name=metric_name,
            historical_samples=historical_samples,
            validity_days=validity_days
        )
        self._baselines[metric_name] = baseline
        return baseline

    def format_pipeline_report(self, result: PipelineResult) -> str:
        """
        Format complete pipeline result as human-readable report.

        Args:
            result: PipelineResult to format

        Returns:
            Formatted string report
        """
        report = f"""
{'=' * 80}
AiCan Dev Scientific Method - Pipeline Report
{'=' * 80}

Pipeline ID: {result.pipeline_id}
Started: {result.started_at.isoformat()}
Completed: {result.completed_at.isoformat()}
Execution Time: {result.execution_time_seconds:.2f}s
Status: {'✅ SUCCESS' if result.success else '❌ FAILED'}

{'=' * 80}
HYPOTHESIS
{'=' * 80}

ID: {result.hypothesis.hypothesis_id}
Statement: {result.hypothesis.statement}
Status: {result.hypothesis.status.value.upper()}

Success Criteria:
"""
        for criterion, value in result.hypothesis.success_criteria.items():
            report += f"  - {criterion}: {value}\n"

        report += f"""
Baseline Metrics:
"""
        for metric, value in result.hypothesis.baseline_metrics.items():
            report += f"  - {metric}: {value}\n"

        if not result.success:
            report += f"""
{'=' * 80}
ERROR
{'=' * 80}

{result.error_message}
"""
            return report

        report += f"""
{'=' * 80}
EXPERIMENT RESULTS
{'=' * 80}

Experiment ID: {result.experiment_result.experiment_id}
Samples Collected (A): {result.experiment_result.samples_collected_a}
Samples Collected (B): {result.experiment_result.samples_collected_b}
Metrics Analyzed: {len(result.statistical_results)}
"""

        # Statistical results
        for metric_name, stat_result in result.statistical_results.items():
            report += f"""
{'-' * 80}
Metric: {metric_name}
{'-' * 80}

{self.h0m.format_result_report(stat_result)}

"""

        # Guardrails
        report += f"""
{'=' * 80}
GUARDRAILS
{'=' * 80}

{self.guardrails.format_guardrail_report(result.guardrail_results)}

"""

        # KIO Decisions
        report += f"""
{'=' * 80}
KIO DECISIONS
{'=' * 80}
"""
        for metric_name, decision in result.decisions.items():
            report += f"""
{self.kio.format_decision_report(decision)}

"""

        # Overall Recommendation
        emoji_map = {
            "DEPLOY": "✅",
            "HOLD": "⚠️",
            "ROLLBACK": "❌"
        }
        emoji = emoji_map.get(result.overall_recommendation, "❓")

        report += f"""
{'=' * 80}
OVERALL RECOMMENDATION
{'=' * 80}

{emoji} {result.overall_recommendation}

"""

        if result.overall_recommendation == "DEPLOY":
            report += """
✅ All metrics show positive results with statistical significance.
✅ All guardrails passed.
✅ Recommended for production deployment.

Next Steps:
1. Begin gradual rollout (5% → 20% → 50% → 100%)
2. Monitor metrics at each stage
3. Update baseline metrics after successful deployment
"""
        elif result.overall_recommendation == "ROLLBACK":
            report += """
❌ Experiment failed or showed regression.
❌ Immediate rollback recommended.

Next Steps:
1. Rollback to baseline immediately
2. Analyze failure modes
3. Generate new hypothesis addressing issues
"""
        else:  # HOLD
            report += """
⚠️  Results are inconclusive or mixed.
⚠️  Additional testing recommended.

Next Steps:
1. Deploy to 20% for extended testing
2. Collect additional metrics (7 days)
3. Re-evaluate after extended period
"""

        report += f"\n{'=' * 80}\n"
        return report
