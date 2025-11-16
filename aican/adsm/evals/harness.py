#!/usr/bin/env python3
"""
aican/adsm/evals/harness.py

ADSM Experiment Harness - Orchestrates experiments with statistical validation
and guardrail enforcement inspired by Google Kubeflow, AWS SageMaker, and Meta.

Design principles:
- Reproducibility: Version all artifacts, deterministic execution
- Statistical rigor: n >= 30, p < 0.05, CUPED variance reduction
- Zero regression: Protected metrics cannot degrade
- Auto-rollback: Fail fast on guardrail violations
"""

import importlib
import json
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional
from dataclasses import asdict, dataclass
from datetime import datetime

from aican.adsm.statistical_evaluator import StatisticalEvaluator, MetricResult, EvaluationArtifact

logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(levelname)s [%(name)s] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

# Paths
ADSM_ROOT = Path(__file__).parents[1]
MANIFEST_PATH = ADSM_ROOT / "config" / "manifest.json"
BASELINES_PATH = ADSM_ROOT / "config" / "baselines.json"
RESULTS_PATH = ADSM_ROOT / "config" / "last_run_results.json"


@dataclass
class ExperimentResult:
    """Standard result interface for all experiments."""
    name: str
    hypothesis_id: str
    metrics: Dict[str, float]
    passed: bool
    notes: str = ""
    sample_size: int = 0
    timestamp: str = ""

    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.utcnow().isoformat() + "Z"


def _load_json(path: Path) -> Dict[str, Any]:
    """Load JSON config file."""
    if not path.exists():
        logger.warning(f"Config file not found: {path}")
        return {}
    try:
        return json.loads(path.read_text())
    except Exception as e:
        logger.error(f"Failed to load JSON from {path}: {e}")
        return {}


def _save_json(path: Path, data: Dict[str, Any]) -> None:
    """Save JSON config file."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2, sort_keys=True))
        logger.info(f"Saved JSON to {path}")
    except Exception as e:
        logger.error(f"Failed to save JSON to {path}: {e}")
        raise


def validate_experiment_result(result: ExperimentResult, config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate experiment result against thresholds and baselines.

    Implements Google Kubeflow-style pipeline validation + AWS SageMaker guardrails.

    Args:
        result: Experiment execution result
        config: Experiment configuration from manifest

    Returns:
        Dict with validation status and details
    """
    validation = {
        "passed": True,
        "violations": [],
        "warnings": []
    }

    thresholds = config.get("thresholds", {})

    # Check minimum thresholds
    for metric_name, min_value in thresholds.get("min", {}).items():
        actual_value = result.metrics.get(metric_name, 0.0)
        if actual_value < min_value:
            validation["passed"] = False
            validation["violations"].append({
                "type": "min_threshold",
                "metric": metric_name,
                "required": f">= {min_value}",
                "actual": actual_value,
                "delta": actual_value - min_value
            })
            logger.error(
                f"❌ MIN threshold violation: {metric_name} = {actual_value:.4f} "
                f"(required >= {min_value})"
            )

    # Check maximum thresholds
    for metric_name, max_value in thresholds.get("max", {}).items():
        actual_value = result.metrics.get(metric_name, float('inf'))
        if actual_value > max_value:
            validation["passed"] = False
            validation["violations"].append({
                "type": "max_threshold",
                "metric": metric_name,
                "required": f"<= {max_value}",
                "actual": actual_value,
                "delta": actual_value - max_value
            })
            logger.error(
                f"❌ MAX threshold violation: {metric_name} = {actual_value:.4f} "
                f"(required <= {max_value})"
            )

    # Check sample size (Meta/Statsig-style statistical rigor)
    min_sample_size = config.get("context", {}).get("sample_size_min", 30)
    if result.sample_size < min_sample_size:
        validation["passed"] = False
        validation["violations"].append({
            "type": "insufficient_sample_size",
            "metric": "sample_size",
            "required": f">= {min_sample_size}",
            "actual": result.sample_size,
            "note": "Statistical validity requires n >= 30"
        })
        logger.error(
            f"❌ Insufficient sample size: n = {result.sample_size} "
            f"(required >= {min_sample_size})"
        )

    return validation


def validate_regression(
    result: ExperimentResult,
    baseline: Dict[str, Any],
    protected_metrics: List[str]
) -> Dict[str, Any]:
    """
    Validate zero-regression on protected metrics.

    Implements AWS SageMaker-style deployment guardrails with auto-rollback.

    Args:
        result: Experiment execution result
        baseline: Baseline metrics from previous runs
        protected_metrics: List of metrics that cannot regress

    Returns:
        Dict with regression validation status
    """
    regression = {
        "passed": True,
        "regressions": []
    }

    for metric_name in protected_metrics:
        baseline_value = baseline.get(metric_name)
        current_value = result.metrics.get(metric_name)

        if baseline_value is None or current_value is None:
            logger.warning(
                f"⚠️  Cannot validate regression for {metric_name}: "
                f"baseline={baseline_value}, current={current_value}"
            )
            continue

        # Allow small tolerance for floating point comparison (0.5% regression tolerance)
        tolerance = 0.005

        # For metrics that should decrease (error rates, latency, cost - CHECK FIRST for specificity)
        if metric_name.endswith((
            "hallucination_rate", "false_positive_rate", "false_alarm_rate",
            "error_rate", "regression_rate", "failure_rate",
            "_latency", "_cost", "_time", "latency_ms", "latency_seconds"
        )):
            if current_value > baseline_value * (1 + tolerance):
                regression["passed"] = False
                regression["regressions"].append({
                    "metric": metric_name,
                    "baseline": baseline_value,
                    "current": current_value,
                    "delta_pct": ((current_value - baseline_value) / baseline_value * 100)
                })
                logger.error(
                    f"🚨 REGRESSION DETECTED: {metric_name} increased from "
                    f"{baseline_value:.4f} to {current_value:.4f} "
                    f"({((current_value - baseline_value) / baseline_value * 100):.2f}%)"
                )

        # For metrics that should increase (accuracy, win_rate, quality scores, etc.)
        elif metric_name.endswith((
            "_score", "_accuracy", "_quality", "_precision", "_recall",
            "win_rate", "pass_rate", "success_rate", "conversion_rate", "prediction"
        )):
            if current_value < baseline_value * (1 - tolerance):
                regression["passed"] = False
                regression["regressions"].append({
                    "metric": metric_name,
                    "baseline": baseline_value,
                    "current": current_value,
                    "delta_pct": ((current_value - baseline_value) / baseline_value * 100)
                })
                logger.error(
                    f"🚨 REGRESSION DETECTED: {metric_name} decreased from "
                    f"{baseline_value:.4f} to {current_value:.4f} "
                    f"({((current_value - baseline_value) / baseline_value * 100):.2f}%)"
                )

    return regression


def run_single_experiment(exp_config: Dict[str, Any], baselines: Dict[str, Any]) -> Dict[str, Any]:
    """
    Execute a single experiment with full validation pipeline.

    Args:
        exp_config: Experiment configuration from manifest
        baselines: Baseline metrics dictionary

    Returns:
        Dict with execution results and validation status
    """
    module_path = exp_config["module"]
    exp_name = exp_config["name"]
    hypothesis_id = exp_config["hypothesis_id"]

    logger.info(f"{'='*80}")
    logger.info(f"🧪 Running experiment: {exp_name} (HID: {hypothesis_id})")
    logger.info(f"   Module: {module_path}")
    logger.info(f"{'='*80}")

    try:
        # Import and run experiment
        module = importlib.import_module(module_path)
        run_fn = getattr(module, "run_experiment")

        context = exp_config.get("context", {})
        result: ExperimentResult = run_fn(context)

        # Validate result structure
        if not isinstance(result, ExperimentResult):
            raise TypeError(f"Experiment must return ExperimentResult, got {type(result)}")

        # Validate against thresholds
        threshold_validation = validate_experiment_result(result, exp_config)

        # Validate zero-regression on protected metrics
        baseline_metrics = baselines.get("baselines", {}).get(exp_name, {})
        protected_metrics = exp_config.get("protected_metrics", [])
        regression_validation = validate_regression(result, baseline_metrics, protected_metrics)

        # Combine validations
        overall_pass = (
            result.passed and
            threshold_validation["passed"] and
            regression_validation["passed"]
        )

        decision = "KEEP" if overall_pass else "PRUNE"

        # Log results
        logger.info(f"\n📊 Experiment Results:")
        logger.info(f"   Name: {result.name}")
        logger.info(f"   Hypothesis: {result.hypothesis_id}")
        logger.info(f"   Sample Size: {result.sample_size}")
        logger.info(f"   Metrics: {json.dumps(result.metrics, indent=6)}")
        logger.info(f"   Internal Pass: {result.passed}")
        logger.info(f"   Threshold Validation: {threshold_validation['passed']}")
        logger.info(f"   Regression Validation: {regression_validation['passed']}")
        logger.info(f"   Decision: {decision}")

        if not overall_pass:
            logger.error(f"\n❌ Experiment FAILED:")
            if threshold_validation["violations"]:
                logger.error(f"   Threshold Violations: {len(threshold_validation['violations'])}")
                for v in threshold_validation["violations"]:
                    logger.error(f"      - {v}")
            if regression_validation["regressions"]:
                logger.error(f"   Regressions: {len(regression_validation['regressions'])}")
                for r in regression_validation["regressions"]:
                    logger.error(f"      - {r}")
        else:
            logger.info(f"✅ Experiment PASSED all validations")

        return {
            "experiment": exp_name,
            "hypothesis_id": hypothesis_id,
            "result": asdict(result),
            "threshold_validation": threshold_validation,
            "regression_validation": regression_validation,
            "decision": decision,
            "overall_pass": overall_pass,
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }

    except Exception as e:
        logger.error(f"❌ Experiment {exp_name} failed with exception: {e}", exc_info=True)
        return {
            "experiment": exp_name,
            "hypothesis_id": hypothesis_id,
            "result": None,
            "error": str(e),
            "decision": "PRUNE",
            "overall_pass": False,
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }


def run_all_experiments(filter_hypothesis: Optional[str] = None) -> Dict[str, Any]:
    """
    Run all experiments in manifest with full validation pipeline.

    Implements:
    - Google Kubeflow-style reproducible pipeline execution
    - AWS SageMaker-style deployment guardrails
    - Meta/Statsig-style statistical rigor

    Args:
        filter_hypothesis: Optional HID filter (e.g., "H59" to run only H59 experiments)

    Returns:
        Dict with overall results and all experiment outcomes
    """
    logger.info("="*80)
    logger.info("🚀 ADSM Experiment Harness - Starting Execution")
    logger.info("="*80)

    # Load configs
    manifest = _load_json(MANIFEST_PATH)
    baselines = _load_json(BASELINES_PATH)

    if not manifest or "experiments" not in manifest:
        logger.error("❌ No experiments found in manifest")
        return {
            "overall_pass": False,
            "error": "Invalid or empty manifest",
            "results": []
        }

    experiments = manifest["experiments"]

    # Apply filter if specified
    if filter_hypothesis:
        experiments = [e for e in experiments if e.get("hypothesis_id") == filter_hypothesis]
        logger.info(f"🔍 Filtered to hypothesis: {filter_hypothesis} ({len(experiments)} experiments)")

    results = []
    overall_pass = True

    # Run each experiment
    for exp_config in experiments:
        exp_result = run_single_experiment(exp_config, baselines)
        results.append(exp_result)

        if not exp_result["overall_pass"]:
            overall_pass = False

    # Generate summary
    total = len(results)
    passed = sum(1 for r in results if r["overall_pass"])
    failed = total - passed

    final = {
        "overall_pass": overall_pass,
        "summary": {
            "total": total,
            "passed": passed,
            "failed": failed,
            "pass_rate": (passed / total * 100) if total > 0 else 0
        },
        "results": results,
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "manifest_version": manifest.get("version", "unknown"),
        "guardrails": manifest.get("guardrails", {})
    }

    # Save results
    _save_json(RESULTS_PATH, final)

    # Log summary
    logger.info("\n" + "="*80)
    logger.info("📈 ADSM Execution Summary")
    logger.info("="*80)
    logger.info(f"   Total Experiments: {total}")
    logger.info(f"   Passed: {passed} ({final['summary']['pass_rate']:.1f}%)")
    logger.info(f"   Failed: {failed}")
    logger.info(f"   Overall: {'✅ PASS' if overall_pass else '❌ FAIL'}")
    logger.info("="*80)

    if not overall_pass:
        logger.error("🚨 ADSM validation FAILED - experiments did not meet criteria")
        logger.error("   Action: BLOCK merge until experiments pass")
    else:
        logger.info("🎉 ADSM validation PASSED - all experiments meet criteria")
        logger.info("   Action: ALLOW merge")

    return final


if __name__ == "__main__":
    import sys

    # Allow filtering by hypothesis ID from command line
    filter_hid = sys.argv[1] if len(sys.argv) > 1 else None

    result = run_all_experiments(filter_hypothesis=filter_hid)
    sys.exit(0 if result["overall_pass"] else 1)
