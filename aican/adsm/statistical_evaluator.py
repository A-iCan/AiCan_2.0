#!/usr/bin/env python3
"""
aican/adsm/statistical_evaluator.py

H63 Phase E: Statistical Evaluator Component
Implements ADSM V (Evaluation) state logic with rigorous statistical validation.
"""

import json
import uuid
from typing import Dict, List, Tuple, Any
from datetime import datetime
from dataclasses import dataclass, asdict
import logging

logger = logging.getLogger(__name__)


@dataclass
class MetricResult:
    """Result of a statistical test on a metric."""
    name: str
    baseline_mean: float
    treatment_mean: float
    p_value: float
    significant: bool
    delta_pct: float
    threshold: float = None
    ok: bool = True


@dataclass
class EvaluationArtifact:
    """Immutable record of experiment evaluation."""
    experiment_id: str
    execution_count: int
    primary_metric: MetricResult
    guardrails: Dict[str, MetricResult]
    conclusion: Dict[str, Any]
    timestamp: str
    artifact_id: str = None

    def __post_init__(self):
        if self.artifact_id is None:
            self.artifact_id = str(uuid.uuid4())[:8]
        if self.timestamp == "":
            self.timestamp = datetime.utcnow().isoformat() + "Z"


class StatisticalEvaluator:
    """ADSM Phase V: Statistical validation of experiment results."""

    def __init__(self, experiment_id: str, baseline_metrics: List[float], treatment_metrics: List[float]):
        """Initialize evaluator with baseline and treatment data."""
        self.experiment_id = experiment_id
        self.baseline = baseline_metrics
        self.treatment = treatment_metrics
        self.artifact = None

    def evaluate_primary_metric(
        self,
        metric_name: str,
        baseline_data: List[float],
        treatment_data: List[float],
        p_threshold: float = 0.05
    ) -> MetricResult:
        """
        Run t-test on primary metric with rigorous statistical validation.

        Args:
            metric_name: Name of the metric (e.g., 'accuracy')
            baseline_data: Baseline measurements
            treatment_data: Treatment measurements
            p_threshold: Significance threshold (default 0.05)

        Returns:
            MetricResult with statistical test outcome

        Raises:
            ValueError: If sample sizes are insufficient (n < 30)
        """
        from scipy import stats

        try:
            # CRITICAL: Enforce minimum sample size (n >= 30 for reliable t-test)
            if len(baseline_data) < 30 or len(treatment_data) < 30:
                raise ValueError(
                    f"Insufficient sample size: baseline n={len(baseline_data)}, treatment n={len(treatment_data)}. "
                    f"Minimum n=30 required for statistical validity."
                )

            # Calculate means
            baseline_mean = sum(baseline_data) / len(baseline_data)
            treatment_mean = sum(treatment_data) / len(treatment_data)

            # Check normality assumption using Shapiro-Wilk test
            baseline_shapiro_p = stats.shapiro(baseline_data)[1]
            treatment_shapiro_p = stats.shapiro(treatment_data)[1]

            # If either distribution is non-normal (p < 0.05), use Mann-Whitney U instead
            if baseline_shapiro_p < 0.05 or treatment_shapiro_p < 0.05:
                logger.warning(
                    f"Non-normal distribution detected (baseline_shapiro={baseline_shapiro_p:.4f}, "
                    f"treatment_shapiro={treatment_shapiro_p:.4f}). Using Mann-Whitney U test instead of t-test."
                )
                t_stat, p_value = stats.mannwhitneyu(baseline_data, treatment_data, alternative='two-sided')
            else:
                # Run standard t-test (independent samples)
                t_stat, p_value = stats.ttest_ind(baseline_data, treatment_data)

            # Calculate delta percentage
            delta_pct = ((treatment_mean - baseline_mean) / baseline_mean * 100) if baseline_mean != 0 else 0

            # Calculate 95% confidence interval for the difference
            pooled_std = ((sum((x - baseline_mean)**2 for x in baseline_data) +
                          sum((x - treatment_mean)**2 for x in treatment_data)) /
                         (len(baseline_data) + len(treatment_data) - 2)) ** 0.5
            se_diff = pooled_std * ((1/len(baseline_data)) + (1/len(treatment_data))) ** 0.5
            ci_95_lower = (treatment_mean - baseline_mean) - 1.96 * se_diff
            ci_95_upper = (treatment_mean - baseline_mean) + 1.96 * se_diff

            # Determine significance
            significant = p_value < p_threshold

            logger.info(
                f"Primary metric '{metric_name}': baseline={baseline_mean:.4f} (n={len(baseline_data)}), "
                f"treatment={treatment_mean:.4f} (n={len(treatment_data)}), delta={delta_pct:.2f}%, "
                f"p_value={p_value:.6f}, significant={significant}, "
                f"95% CI=[{ci_95_lower:.4f}, {ci_95_upper:.4f}]"
            )

            return MetricResult(
                name=metric_name,
                baseline_mean=baseline_mean,
                treatment_mean=treatment_mean,
                p_value=p_value,
                significant=significant,
                delta_pct=delta_pct,
                threshold=ci_95_upper  # Store CI upper bound for reference
            )
        except ValueError as e:
            logger.error(f"Statistical validation failed for '{metric_name}': {e}")
            raise
        except Exception as e:
            logger.error(f"Failed to evaluate primary metric '{metric_name}': {e}")
            raise

    def evaluate_guardrails(
        self,
        guardrail_config: Dict[str, Dict[str, float]],
        treatment_metrics: Dict[str, List[float]]
    ) -> Dict[str, MetricResult]:
        """
        Validate that treatment doesn't regress on secondary metrics.
        
        Args:
            guardrail_config: Dict with guardrail thresholds
            treatment_metrics: Treatment measurement data
        
        Returns:
            Dict of guardrail validation results
        """
        results = {}
        
        for guardrail_name, config in guardrail_config.items():
            try:
                # P0 FIX (PR #2112): FAIL FAST when guardrails are missing (Google SRE + AWS Bedrock pattern)
                # Industry Best Practice: Circuit Breaker - block experiments when guardrails can't be evaluated
                # This prevents silent failures and ensures MLOps reliability
                if guardrail_name not in treatment_metrics:
                    error_msg = (
                        f"CRITICAL GUARDRAIL FAILURE: Guardrail '{guardrail_name}' configured but not found in treatment metrics. "
                        f"Available metrics: {list(treatment_metrics.keys())}. "
                        f"This experiment MUST be blocked to prevent unvalidated deployment. "
                        f"Fix: Ensure all configured guardrails have corresponding metric measurements."
                    )
                    logger.error(error_msg)
                    # FAIL FAST: Raise exception instead of silently skipping (Meta LlamaFirewall + AWS Bedrock Block Mode pattern)
                    raise ValueError(error_msg)
                
                treatment_data = treatment_metrics[guardrail_name]
                treatment_mean = sum(treatment_data) / len(treatment_data)
                threshold = config.get("max", float('inf'))
                
                ok = treatment_mean <= threshold
                
                logger.info(
                    f"Guardrail '{guardrail_name}': value={treatment_mean:.2f}, "
                    f"threshold={threshold:.2f}, ok={ok}"
                )
                
                results[guardrail_name] = MetricResult(
                    name=guardrail_name,
                    baseline_mean=config.get("baseline", 0),
                    treatment_mean=treatment_mean,
                    p_value=1.0,  # Guardrails are threshold-based, not statistical
                    significant=True,
                    delta_pct=0,
                    threshold=threshold,
                    ok=ok
                )
            except ValueError:
                # P0 FIX: Re-raise ValueError for critical guardrail failures (FAIL FAST)
                # ValueError indicates a missing guardrail, which is a BLOCKING issue
                # This exception must propagate to halt the experiment
                raise
            except Exception as e:
                # Catch other exceptions (calculation errors, etc.) but still fail the guardrail
                logger.error(f"Failed to evaluate guardrail '{guardrail_name}': {e}")
                results[guardrail_name] = MetricResult(
                    name=guardrail_name,
                    baseline_mean=0,
                    treatment_mean=0,
                    p_value=1.0,
                    significant=False,
                    delta_pct=0,
                    ok=False
                )
        
        return results

    def generate_artifact(
        self,
        primary_metric: MetricResult,
        guardrails: Dict[str, MetricResult],
        execution_count: int = 42
    ) -> EvaluationArtifact:
        """
        Generate immutable evaluation artifact.
        
        Args:
            primary_metric: Result of primary metric evaluation
            guardrails: Dict of guardrail evaluation results
            execution_count: Number of experiment executions
        
        Returns:
            EvaluationArtifact ready for storage
        """
        # Determine promotion decision
        guardrails_ok = all(g.ok for g in guardrails.values())
        promote = primary_metric.significant and guardrails_ok
        
        conclusion = {
            "promote": promote,
            "reason": (
                f"Primary metric {'significant' if primary_metric.significant else 'NOT significant'} (p={primary_metric.p_value:.6f}) "
                f"AND guardrails {'OK' if guardrails_ok else 'VIOLATED'}"
            ),
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }
        
        artifact = EvaluationArtifact(
            experiment_id=self.experiment_id,
            execution_count=execution_count,
            primary_metric=primary_metric,
            guardrails=guardrails,
            conclusion=conclusion,
            timestamp=datetime.utcnow().isoformat() + "Z"
        )
        
        logger.info(
            f"Evaluation artifact generated: experiment={self.experiment_id}, "
            f"promote={promote}, guardrails_ok={guardrails_ok}"
        )
        
        self.artifact = artifact
        return artifact

    def to_json(self) -> str:
        """Export artifact as JSON."""
        if not self.artifact:
            raise ValueError("No artifact generated. Call generate_artifact() first.")
        
        artifact_dict = asdict(self.artifact)
        artifact_dict['primary_metric'] = asdict(self.artifact.primary_metric)
        artifact_dict['guardrails'] = {
            k: asdict(v) for k, v in self.artifact.guardrails.items()
        }
        
        return json.dumps(artifact_dict, indent=2)
