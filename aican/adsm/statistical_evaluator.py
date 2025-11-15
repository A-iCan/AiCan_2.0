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
        Run t-test on primary metric.
        
        Args:
            metric_name: Name of the metric (e.g., 'accuracy')
            baseline_data: Baseline measurements
            treatment_data: Treatment measurements
            p_threshold: Significance threshold (default 0.05)
        
        Returns:
            MetricResult with statistical test outcome
        """
        from scipy import stats
        
        try:
            # Calculate means
            baseline_mean = sum(baseline_data) / len(baseline_data)
            treatment_mean = sum(treatment_data) / len(treatment_data)
            
            # Run t-test
            t_stat, p_value = stats.ttest_ind(baseline_data, treatment_data)
            
            # Calculate delta percentage
            delta_pct = ((treatment_mean - baseline_mean) / baseline_mean * 100) if baseline_mean != 0 else 0
            
            # Determine significance
            significant = p_value < p_threshold
            
            logger.info(
                f"Primary metric '{metric_name}': baseline={baseline_mean:.4f}, "
                f"treatment={treatment_mean:.4f}, delta={delta_pct:.2f}%, "
                f"p_value={p_value:.6f}, significant={significant}"
            )
            
            return MetricResult(
                name=metric_name,
                baseline_mean=baseline_mean,
                treatment_mean=treatment_mean,
                p_value=p_value,
                significant=significant,
                delta_pct=delta_pct
            )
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
                if guardrail_name not in treatment_metrics:
                    logger.warning(f"Guardrail '{guardrail_name}' not found in treatment metrics")
                    continue
                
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
            except Exception as e:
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
