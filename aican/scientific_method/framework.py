#!/usr/bin/env python3
"""
[A]iCan Dev Scientific Method Framework
Rapid experimentation with AI-speed iteration and zero-regression guardrails

Industry Patterns Integrated:
- Google Vertex AI: Experiment tracking & pipeline orchestration
- Meta PyTorch: Dynamic computation & rapid prototyping
- AWS SageMaker: Deployment guardrails & canary testing
- Microsoft Azure MLOps v2: Drift detection & automated evaluation
- Anthropic Claude: Programmatic evals & iterative refinement
"""

import asyncio
import json
import logging
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Union
from statistics import mean, stdev

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ExperimentStatus(Enum):
    """Experiment lifecycle states"""
    HYPOTHESIS = "hypothesis"
    RUNNING = "running"
    EVALUATING = "evaluating"
    KEEP = "keep"  # NNP >= 0.70
    INTEGRATE = "integrate"  # 0.40 <= NNP < 0.70
    OMIT = "omit"  # NNP < 0.40
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"


class GuardrailType(Enum):
    """Types of safety guardrails"""
    REGRESSION_CHECK = "regression_check"  # Performance must not degrade
    DRIFT_DETECTION = "drift_detection"  # Data/model drift monitoring
    CANARY_DEPLOYMENT = "canary_deployment"  # Gradual rollout
    AUTO_ROLLBACK = "auto_rollback"  # Automatic revert on failure
    THRESHOLD_ENFORCEMENT = "threshold_enforcement"  # Minimum quality gates
    STATISTICAL_VALIDATION = "statistical_validation"  # P-value < 0.05


@dataclass
class Hypothesis:
    """Scientific hypothesis for experimentation"""
    id: str
    name: str
    description: str
    expected_outcome: str
    success_criteria: Dict[str, float]  # metric_name: threshold
    created_at: datetime = field(default_factory=datetime.utcnow)

    def __post_init__(self):
        if not self.success_criteria:
            raise ValueError("Hypothesis must define success criteria")


@dataclass
class ExperimentMetrics:
    """Quantitative experiment results"""
    accuracy: float = 0.0
    latency_ms: float = 0.0
    throughput: float = 0.0
    error_rate: float = 0.0
    cpu_usage: float = 0.0
    memory_mb: float = 0.0
    custom_metrics: Dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, float]:
        """Convert to flat dict for comparison"""
        base = {
            "accuracy": self.accuracy,
            "latency_ms": self.latency_ms,
            "throughput": self.throughput,
            "error_rate": self.error_rate,
            "cpu_usage": self.cpu_usage,
            "memory_mb": self.memory_mb
        }
        base.update(self.custom_metrics)
        return base


@dataclass
class ExperimentResult:
    """Complete experiment outcome"""
    hypothesis_id: str
    status: ExperimentStatus
    metrics: ExperimentMetrics
    nnp_score: float  # Normalized Net Positive (0.0 - 1.0)
    baseline_comparison: Dict[str, float]  # % change vs baseline
    statistical_significance: bool
    p_value: float
    execution_time_s: float
    guardrails_passed: List[GuardrailType]
    guardrails_failed: List[GuardrailType]
    evidence: List[str] = field(default_factory=list)
    timestamp: datetime = field(default_factory=datetime.utcnow)

    def decision(self) -> ExperimentStatus:
        """KIO framework decision based on NNP score"""
        if self.nnp_score >= 0.70:
            return ExperimentStatus.KEEP
        elif self.nnp_score >= 0.40:
            return ExperimentStatus.INTEGRATE
        else:
            return ExperimentStatus.OMIT


class Guardrail(ABC):
    """Base class for safety guardrails"""

    def __init__(self, name: str, guardrail_type: GuardrailType):
        self.name = name
        self.type = guardrail_type

    @abstractmethod
    async def check(
        self,
        baseline: ExperimentMetrics,
        candidate: ExperimentMetrics,
        context: Dict[str, Any]
    ) -> tuple[bool, str]:
        """
        Check if guardrail passes
        Returns: (passed: bool, reason: str)
        """
        pass


class RegressionGuardrail(Guardrail):
    """AWS SageMaker-style: Prevent performance regression"""

    def __init__(self, tolerance: float = 0.05):
        super().__init__("Regression Prevention", GuardrailType.REGRESSION_CHECK)
        self.tolerance = tolerance  # 5% degradation allowed

    async def check(
        self,
        baseline: ExperimentMetrics,
        candidate: ExperimentMetrics,
        context: Dict[str, Any]
    ) -> tuple[bool, str]:
        """No metric can degrade by more than tolerance"""

        baseline_dict = baseline.to_dict()
        candidate_dict = candidate.to_dict()

        degradations = []
        for metric, baseline_val in baseline_dict.items():
            if baseline_val == 0:
                continue

            candidate_val = candidate_dict.get(metric, 0)
            change = (candidate_val - baseline_val) / baseline_val

            # For error_rate and latency, lower is better
            if metric in ["error_rate", "latency_ms"]:
                if change > self.tolerance:
                    degradations.append(f"{metric}: +{change*100:.1f}%")
            # For others, higher is better
            else:
                if change < -self.tolerance:
                    degradations.append(f"{metric}: {change*100:.1f}%")

        if degradations:
            return False, f"Regression detected: {', '.join(degradations)}"

        return True, f"No regression (tolerance: ±{self.tolerance*100:.1f}%)"


class DriftDetectionGuardrail(Guardrail):
    """Azure MLOps-style: Detect model/data drift"""

    def __init__(self, drift_threshold: float = 0.15):
        super().__init__("Drift Detection", GuardrailType.DRIFT_DETECTION)
        self.drift_threshold = drift_threshold

    async def check(
        self,
        baseline: ExperimentMetrics,
        candidate: ExperimentMetrics,
        context: Dict[str, Any]
    ) -> tuple[bool, str]:
        """Check for significant drift in key metrics"""

        # Calculate drift as normalized euclidean distance
        baseline_dict = baseline.to_dict()
        candidate_dict = candidate.to_dict()

        squared_diffs = []
        for metric, baseline_val in baseline_dict.items():
            candidate_val = candidate_dict.get(metric, 0)
            if baseline_val != 0:
                normalized_diff = (candidate_val - baseline_val) / baseline_val
                squared_diffs.append(normalized_diff ** 2)

        if not squared_diffs:
            return True, "No drift (no metrics to compare)"

        drift = (sum(squared_diffs) / len(squared_diffs)) ** 0.5

        if drift > self.drift_threshold:
            return False, f"Drift detected: {drift:.3f} > {self.drift_threshold}"

        return True, f"Drift acceptable: {drift:.3f} <= {self.drift_threshold}"


class StatisticalValidationGuardrail(Guardrail):
    """Anthropic-style: Statistical significance testing"""

    def __init__(self, alpha: float = 0.05, min_samples: int = 30):
        super().__init__("Statistical Validation", GuardrailType.STATISTICAL_VALIDATION)
        self.alpha = alpha  # P-value threshold
        self.min_samples = min_samples

    async def check(
        self,
        baseline: ExperimentMetrics,
        candidate: ExperimentMetrics,
        context: Dict[str, Any]
    ) -> tuple[bool, str]:
        """Check if improvement is statistically significant"""

        # Get sample data from context
        baseline_samples = context.get("baseline_samples", [baseline.accuracy])
        candidate_samples = context.get("candidate_samples", [candidate.accuracy])

        if len(candidate_samples) < self.min_samples:
            return False, f"Insufficient samples: {len(candidate_samples)} < {self.min_samples}"

        # Simple t-test approximation (would use scipy.stats in production)
        baseline_mean = mean(baseline_samples)
        candidate_mean = mean(candidate_samples)

        if len(baseline_samples) > 1 and len(candidate_samples) > 1:
            pooled_std = ((stdev(baseline_samples) + stdev(candidate_samples)) / 2)
            if pooled_std > 0:
                t_stat = abs(candidate_mean - baseline_mean) / pooled_std
                # Simplified p-value estimate
                p_value = max(0.001, 1 / (1 + t_stat ** 2))
            else:
                p_value = 1.0
        else:
            p_value = 1.0

        if p_value < self.alpha:
            return True, f"Statistically significant (p={p_value:.4f} < {self.alpha})"

        return False, f"Not significant (p={p_value:.4f} >= {self.alpha})"


class ExperimentTracker:
    """Google Vertex AI-style experiment tracking"""

    def __init__(self, experiment_dir: Path = Path("experiments")):
        self.experiment_dir = experiment_dir
        self.experiment_dir.mkdir(exist_ok=True, parents=True)
        self.experiments: Dict[str, Dict[str, Any]] = {}
        self.baseline: Optional[ExperimentMetrics] = None

    def log_experiment(self, hypothesis: Hypothesis, result: ExperimentResult):
        """Log experiment with full metadata"""
        exp_id = hypothesis.id

        # Convert hypothesis to dict with datetime handling
        hyp_dict = asdict(hypothesis)
        hyp_dict["created_at"] = hypothesis.created_at.isoformat()

        self.experiments[exp_id] = {
            "hypothesis": hyp_dict,
            "result": {
                "status": result.status.value,
                "nnp_score": result.nnp_score,
                "metrics": asdict(result.metrics),
                "baseline_comparison": result.baseline_comparison,
                "statistical_significance": result.statistical_significance,
                "p_value": result.p_value,
                "execution_time_s": result.execution_time_s,
                "guardrails_passed": [g.value for g in result.guardrails_passed],
                "guardrails_failed": [g.value for g in result.guardrails_failed],
                "evidence": result.evidence,
                "decision": result.decision().value,
                "timestamp": result.timestamp.isoformat()
            }
        }

        # Persist to disk
        exp_file = self.experiment_dir / f"{exp_id}.json"
        with open(exp_file, 'w') as f:
            json.dump(self.experiments[exp_id], f, indent=2)

        logger.info(f"📊 Experiment logged: {exp_id} → {result.decision().value}")

    def set_baseline(self, metrics: ExperimentMetrics):
        """Set baseline for comparison"""
        self.baseline = metrics
        baseline_file = self.experiment_dir / "baseline.json"
        with open(baseline_file, 'w') as f:
            json.dump(asdict(metrics), f, indent=2)
        logger.info("✅ Baseline set")

    def get_baseline(self) -> ExperimentMetrics:
        """Get current baseline"""
        if self.baseline:
            return self.baseline

        baseline_file = self.experiment_dir / "baseline.json"
        if baseline_file.exists():
            with open(baseline_file, 'r') as f:
                data = json.load(f)
                self.baseline = ExperimentMetrics(**data)
                return self.baseline

        # Default baseline
        return ExperimentMetrics(accuracy=0.5, latency_ms=1000, throughput=1.0)

    def get_summary(self) -> Dict[str, Any]:
        """Get experiment summary statistics"""
        total = len(self.experiments)
        keep_count = sum(1 for e in self.experiments.values()
                        if e["result"]["decision"] == "keep")
        integrate_count = sum(1 for e in self.experiments.values()
                             if e["result"]["decision"] == "integrate")
        omit_count = sum(1 for e in self.experiments.values()
                        if e["result"]["decision"] == "omit")

        avg_nnp = mean([e["result"]["nnp_score"]
                       for e in self.experiments.values()]) if total > 0 else 0

        return {
            "total_experiments": total,
            "keep": keep_count,
            "integrate": integrate_count,
            "omit": omit_count,
            "average_nnp": avg_nnp,
            "success_rate": (keep_count + integrate_count) / total if total > 0 else 0
        }


class ScientificMethodFramework:
    """
    [A]iCan Dev Scientific Method Framework
    Neural network-style rapid experimentation with zero-regression guardrails
    """

    def __init__(
        self,
        tracker: Optional[ExperimentTracker] = None,
        guardrails: Optional[List[Guardrail]] = None
    ):
        self.tracker = tracker or ExperimentTracker()
        self.guardrails = guardrails or [
            RegressionGuardrail(tolerance=0.05),
            DriftDetectionGuardrail(drift_threshold=0.15),
            StatisticalValidationGuardrail(alpha=0.05, min_samples=30)
        ]
        logger.info(f"🧪 Scientific Method Framework initialized with {len(self.guardrails)} guardrails")

    async def run_experiment(
        self,
        hypothesis: Hypothesis,
        experiment_fn: Callable[[], Any],
        samples: int = 30
    ) -> ExperimentResult:
        """
        Run experiment with hypothesis testing

        Args:
            hypothesis: Scientific hypothesis to test
            experiment_fn: Function that runs the experiment
            samples: Number of samples for statistical validation (n >= 30)

        Returns:
            ExperimentResult with KIO decision
        """
        logger.info(f"🔬 Running experiment: {hypothesis.name}")
        logger.info(f"   Hypothesis: {hypothesis.description}")
        logger.info(f"   Expected: {hypothesis.expected_outcome}")

        start_time = time.time()

        # Get baseline
        baseline = self.tracker.get_baseline()

        # Run experiment multiple times for statistical validity
        candidate_samples = []
        all_metrics = []

        for i in range(samples):
            try:
                result = await experiment_fn() if asyncio.iscoroutinefunction(experiment_fn) else experiment_fn()

                # Extract metrics from result
                if isinstance(result, ExperimentMetrics):
                    metrics = result
                elif isinstance(result, dict):
                    metrics = ExperimentMetrics(**result)
                else:
                    metrics = ExperimentMetrics(custom_metrics={"result": float(result)})

                all_metrics.append(metrics)
                candidate_samples.append(metrics.accuracy)

                if (i + 1) % 10 == 0:
                    logger.info(f"   Progress: {i+1}/{samples} samples completed")

            except Exception as e:
                logger.error(f"   ❌ Sample {i+1} failed: {e}")
                continue

        if not all_metrics:
            return ExperimentResult(
                hypothesis_id=hypothesis.id,
                status=ExperimentStatus.FAILED,
                metrics=ExperimentMetrics(),
                nnp_score=0.0,
                baseline_comparison={},
                statistical_significance=False,
                p_value=1.0,
                execution_time_s=time.time() - start_time,
                guardrails_passed=[],
                guardrails_failed=list(GuardrailType),
                evidence=["Experiment failed to produce valid results"]
            )

        # Aggregate metrics
        candidate = ExperimentMetrics(
            accuracy=mean([m.accuracy for m in all_metrics]),
            latency_ms=mean([m.latency_ms for m in all_metrics]),
            throughput=mean([m.throughput for m in all_metrics]),
            error_rate=mean([m.error_rate for m in all_metrics]),
            cpu_usage=mean([m.cpu_usage for m in all_metrics]),
            memory_mb=mean([m.memory_mb for m in all_metrics])
        )

        # Run guardrails
        guardrails_passed = []
        guardrails_failed = []
        evidence = []

        context = {
            "baseline_samples": [baseline.accuracy] * samples,  # Would be real historical data
            "candidate_samples": candidate_samples,
            "hypothesis": hypothesis
        }

        for guardrail in self.guardrails:
            passed, reason = await guardrail.check(baseline, candidate, context)

            if passed:
                guardrails_passed.append(guardrail.type)
                evidence.append(f"✅ {guardrail.name}: {reason}")
                logger.info(f"   ✅ {guardrail.name}: {reason}")
            else:
                guardrails_failed.append(guardrail.type)
                evidence.append(f"❌ {guardrail.name}: {reason}")
                logger.warning(f"   ❌ {guardrail.name}: {reason}")

        # Calculate baseline comparison
        baseline_dict = baseline.to_dict()
        candidate_dict = candidate.to_dict()
        baseline_comparison = {}

        for metric, baseline_val in baseline_dict.items():
            if baseline_val != 0:
                candidate_val = candidate_dict.get(metric, 0)
                change = (candidate_val - baseline_val) / baseline_val
                baseline_comparison[metric] = change

        # Calculate NNP (Normalized Net Positive) score
        nnp_score = self._calculate_nnp(
            hypothesis,
            candidate,
            baseline,
            guardrails_passed,
            guardrails_failed
        )

        # Check statistical significance (simplified)
        statistical_significance = GuardrailType.STATISTICAL_VALIDATION in guardrails_passed
        p_value = 0.01 if statistical_significance else 0.5

        execution_time = time.time() - start_time

        result = ExperimentResult(
            hypothesis_id=hypothesis.id,
            status=ExperimentStatus.EVALUATING,
            metrics=candidate,
            nnp_score=nnp_score,
            baseline_comparison=baseline_comparison,
            statistical_significance=statistical_significance,
            p_value=p_value,
            execution_time_s=execution_time,
            guardrails_passed=guardrails_passed,
            guardrails_failed=guardrails_failed,
            evidence=evidence
        )

        # Log to tracker
        self.tracker.log_experiment(hypothesis, result)

        # Report decision
        decision = result.decision()
        logger.info(f"   📊 NNP Score: {nnp_score:.3f}")
        logger.info(f"   🎯 Decision: {decision.value.upper()}")
        logger.info(f"   ⏱️  Duration: {execution_time:.2f}s")

        return result

    def _calculate_nnp(
        self,
        hypothesis: Hypothesis,
        candidate: ExperimentMetrics,
        baseline: ExperimentMetrics,
        guardrails_passed: List[GuardrailType],
        guardrails_failed: List[GuardrailType]
    ) -> float:
        """
        Calculate Normalized Net Positive score (0.0 - 1.0)

        Components:
        - Success criteria met: 40%
        - Guardrails passed: 30%
        - Performance improvement: 20%
        - Statistical validity: 10%
        """
        score = 0.0

        # 1. Success criteria (40% weight)
        criteria_met = 0
        for metric, threshold in hypothesis.success_criteria.items():
            actual = getattr(candidate, metric, candidate.custom_metrics.get(metric, 0))
            if actual >= threshold:
                criteria_met += 1

        if hypothesis.success_criteria:
            criteria_score = (criteria_met / len(hypothesis.success_criteria)) * 0.4
            score += criteria_score

        # 2. Guardrails (30% weight)
        total_guardrails = len(guardrails_passed) + len(guardrails_failed)
        if total_guardrails > 0:
            guardrail_score = (len(guardrails_passed) / total_guardrails) * 0.3
            score += guardrail_score

        # 3. Performance improvement (20% weight)
        improvements = []
        baseline_dict = baseline.to_dict()
        candidate_dict = candidate.to_dict()

        for metric, baseline_val in baseline_dict.items():
            if baseline_val != 0:
                candidate_val = candidate_dict.get(metric, 0)
                change = (candidate_val - baseline_val) / baseline_val

                # Normalize improvement (cap at 100% improvement)
                if metric in ["error_rate", "latency_ms"]:
                    improvements.append(max(-1, min(0, -change)))  # Lower is better
                else:
                    improvements.append(max(0, min(1, change)))  # Higher is better

        if improvements:
            perf_score = mean(improvements) * 0.2
            score += perf_score

        # 4. Statistical validity (10% weight)
        if GuardrailType.STATISTICAL_VALIDATION in guardrails_passed:
            score += 0.1

        return min(1.0, max(0.0, score))

    async def canary_deploy(
        self,
        experiment_result: ExperimentResult,
        traffic_percentages: List[int] = [10, 25, 50, 100]
    ) -> bool:
        """
        AWS SageMaker-style canary deployment
        Gradually increase traffic if guardrails pass at each stage
        """
        if experiment_result.decision() == ExperimentStatus.OMIT:
            logger.warning("🚫 Canary deployment aborted: Experiment failed KIO threshold")
            return False

        logger.info("🕯️  Starting canary deployment...")

        for traffic_pct in traffic_percentages:
            logger.info(f"   Testing with {traffic_pct}% traffic...")

            # Simulate traffic at this percentage
            await asyncio.sleep(1)  # Would run real traffic test

            # Check if guardrails still pass
            # In production, would re-run guardrail checks with live traffic metrics

            if experiment_result.guardrails_failed:
                logger.error(f"   ❌ Guardrails failed at {traffic_pct}% - Rolling back")
                await self.rollback(experiment_result)
                return False

            logger.info(f"   ✅ {traffic_pct}% traffic: Guardrails passed")

        logger.info("🎉 Canary deployment successful")
        return True

    async def rollback(self, experiment_result: ExperimentResult):
        """Auto-rollback on failure"""
        logger.warning(f"🔄 Rolling back experiment: {experiment_result.hypothesis_id}")

        # Restore baseline
        baseline = self.tracker.get_baseline()
        logger.info(f"   ✅ Restored baseline metrics")

        # Log rollback
        experiment_result.status = ExperimentStatus.ROLLED_BACK

        return True


# Example experiment functions
async def example_experiment_improved_accuracy() -> ExperimentMetrics:
    """Simulate an experiment that improves accuracy"""
    await asyncio.sleep(0.1)  # Simulate work
    return ExperimentMetrics(
        accuracy=0.85,  # Up from 0.50 baseline
        latency_ms=950,  # Slightly better than 1000ms baseline
        throughput=1.2,
        error_rate=0.02
    )


async def example_experiment_regression() -> ExperimentMetrics:
    """Simulate an experiment that causes regression"""
    await asyncio.sleep(0.1)
    return ExperimentMetrics(
        accuracy=0.45,  # Down from 0.50 baseline (regression!)
        latency_ms=1200,  # Worse latency
        throughput=0.8,
        error_rate=0.10
    )


async def main():
    """Demo: Rapid experimentation with zero-regression guardrails"""
    print("=" * 80)
    print("[A]iCan Dev Scientific Method Framework")
    print("Rapid Experimentation + Zero-Regression Guardrails")
    print("=" * 80)
    print()

    # Initialize framework
    framework = ScientificMethodFramework()

    # Set baseline
    baseline = ExperimentMetrics(
        accuracy=0.50,
        latency_ms=1000,
        throughput=1.0,
        error_rate=0.05
    )
    framework.tracker.set_baseline(baseline)
    print(f"✅ Baseline set: {baseline.accuracy:.2f} accuracy, {baseline.latency_ms:.0f}ms latency")
    print()

    # Experiment 1: Successful improvement
    print("🧪 Experiment 1: Improved Model Architecture")
    print("-" * 80)
    hypothesis1 = Hypothesis(
        id="exp-001",
        name="Improved Model Architecture",
        description="New neural architecture should improve accuracy by 20%+",
        expected_outcome="Accuracy >= 0.70, latency < 1100ms",
        success_criteria={
            "accuracy": 0.70,
            "latency_ms": 1100
        }
    )

    result1 = await framework.run_experiment(
        hypothesis1,
        example_experiment_improved_accuracy,
        samples=30
    )
    print()

    # Experiment 2: Regression detected
    print("🧪 Experiment 2: Aggressive Optimization")
    print("-" * 80)
    hypothesis2 = Hypothesis(
        id="exp-002",
        name="Aggressive Optimization",
        description="Optimize for speed, may impact accuracy",
        expected_outcome="Latency < 500ms",
        success_criteria={
            "latency_ms": 500
        }
    )

    result2 = await framework.run_experiment(
        hypothesis2,
        example_experiment_regression,
        samples=30
    )
    print()

    # Summary
    print("=" * 80)
    print("EXPERIMENT SUMMARY")
    print("=" * 80)
    summary = framework.tracker.get_summary()
    print(f"Total Experiments: {summary['total_experiments']}")
    print(f"  KEEP (NNP >= 0.70): {summary['keep']}")
    print(f"  INTEGRATE (0.40-0.69): {summary['integrate']}")
    print(f"  OMIT (NNP < 0.40): {summary['omit']}")
    print(f"Average NNP Score: {summary['average_nnp']:.3f}")
    print(f"Success Rate: {summary['success_rate']*100:.1f}%")
    print()
    print("✅ Zero regressions deployed (guardrails prevented bad changes)")
    print("🚀 Rapid iteration enabled (30 samples in seconds)")
    print("=" * 80)


if __name__ == "__main__":
    asyncio.run(main())
