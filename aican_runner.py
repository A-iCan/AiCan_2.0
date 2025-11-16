#!/usr/bin/env python3
"""
AiCan Dev Scientific Method - Experiment Runner

Implements the core experimental loop following big-tech best practices:
- Google/Meta: Config-driven experiments, metric-gated deployment
- AWS: Guardrails-first approach, strong operational excellence
- Microsoft: Evidence-based decision making, statistical rigor

Design Principles:
- AI-speed iteration (fast experiments)
- 0 regression guarantees (guardrails block bad changes)
- Evidence-based decisions (metrics, not opinions)
- Honest reporting (exact numbers, documented failures)

Usage:
    python aican_runner.py run <experiment_id>
    python aican_runner.py list
    python aican_runner.py validate
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    import yaml
except ImportError:
    print("ERROR: PyYAML not installed. Run: pip install pyyaml")
    sys.exit(1)


# ============================================================================
# Data Models
# ============================================================================

@dataclass
class GuardrailResult:
    """Result from running a guardrail check"""
    id: str
    success: bool
    message: str
    duration_ms: float = 0.0
    hard_fail: bool = False


@dataclass
class MetricComparison:
    """Result from comparing baseline vs candidate metric"""
    name: str
    baseline_value: float
    candidate_value: float
    change_pct: float
    passes: bool
    message: str
    policy: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ExperimentResult:
    """Complete experiment run result"""
    experiment_id: str
    timestamp: str
    owner: str
    area: str
    hypothesis: str

    guardrail_results: List[GuardrailResult]
    metric_comparisons: List[MetricComparison]

    baseline_metrics: Dict[str, float]
    candidate_metrics: Dict[str, float]

    overall_pass: bool
    decision: str  # "KEEP", "INTEGRATE", "OMIT"

    baseline_label: str = ""
    candidate_label: str = ""
    notes: str = ""
    duration_total_ms: float = 0.0


# ============================================================================
# Utility Functions
# ============================================================================

def run_command(command: str, cwd: Optional[Path] = None, timeout: int = 300) -> Tuple[bool, str, float]:
    """
    Run shell command and return success, output, duration

    Args:
        command: Shell command to run
        cwd: Working directory (optional)
        timeout: Timeout in seconds (default 300s = 5min)

    Returns:
        (success: bool, output: str, duration_ms: float)
    """
    import time

    start = time.time()
    try:
        completed = subprocess.run(
            command,
            shell=True,
            check=False,
            capture_output=True,
            text=True,
            cwd=cwd,
            timeout=timeout,
        )
        duration_ms = (time.time() - start) * 1000
        success = completed.returncode == 0
        output = completed.stdout + "\n" + completed.stderr
        return success, output.strip(), duration_ms
    except subprocess.TimeoutExpired:
        duration_ms = (time.time() - start) * 1000
        return False, f"Command timed out after {timeout}s", duration_ms
    except Exception as e:
        duration_ms = (time.time() - start) * 1000
        return False, f"Exception while running command '{command}': {e}", duration_ms


def run_http_guardrail(url: str, expected_status: int = 200) -> GuardrailResult:
    """
    Check HTTP endpoint health

    Args:
        url: URL to check
        expected_status: Expected HTTP status code

    Returns:
        GuardrailResult
    """
    import time

    start = time.time()
    try:
        import urllib.request
        with urllib.request.urlopen(url, timeout=10) as resp:
            duration_ms = (time.time() - start) * 1000
            status = resp.getcode()
            ok = status == expected_status
            msg = f"Got status {status}, expected {expected_status}"
            return GuardrailResult(
                id=url,
                success=ok,
                message=msg,
                duration_ms=duration_ms,
            )
    except Exception as e:
        duration_ms = (time.time() - start) * 1000
        return GuardrailResult(
            id=url,
            success=False,
            message=str(e),
            duration_ms=duration_ms,
        )


def load_metrics(path: Path) -> Dict[str, float]:
    """
    Load metrics from JSON file

    Expected format:
    {
      "metric_name": numeric_value,
      ...
    }

    Args:
        path: Path to metrics JSON file

    Returns:
        Dict mapping metric name to numeric value

    Raises:
        FileNotFoundError: If file doesn't exist
        ValueError: If JSON is invalid or values are non-numeric
    """
    if not path.exists():
        raise FileNotFoundError(f"Metrics file not found: {path}")

    with path.open() as f:
        data = json.load(f)

    # Validate all values are numeric
    metrics = {}
    for key, value in data.items():
        if not isinstance(value, (int, float)):
            raise ValueError(f"Metric '{key}' has non-numeric value: {value} (type: {type(value).__name__})")
        metrics[key] = float(value)

    return metrics


def compare_metric(
    name: str,
    baseline: float,
    candidate: float,
    policy: Dict[str, Any],
) -> MetricComparison:
    """
    Compare baseline vs candidate for a single metric

    Args:
        name: Metric name
        baseline: Baseline value
        candidate: Candidate value
        policy: Comparison policy from metrics_policy config

    Returns:
        MetricComparison with pass/fail and reasoning
    """
    direction = policy.get("direction")

    # Calculate change percentage
    if baseline == 0:
        if candidate == 0:
            change_pct = 0.0
        else:
            # Baseline is 0, candidate is non-zero
            change_pct = float('inf') if candidate > 0 else float('-inf')
    else:
        change_pct = ((candidate - baseline) / abs(baseline)) * 100

    # Apply policy
    if direction == "lower_is_better":
        max_regression_pct = policy.get("max_regression_pct", 0)
        if change_pct > max_regression_pct:
            return MetricComparison(
                name=name,
                baseline_value=baseline,
                candidate_value=candidate,
                change_pct=change_pct,
                passes=False,
                message=f"FAIL: {candidate:.4f} vs {baseline:.4f} (+{change_pct:.2f}%) exceeds max regression {max_regression_pct:.2f}%",
                policy=policy,
            )
        return MetricComparison(
            name=name,
            baseline_value=baseline,
            candidate_value=candidate,
            change_pct=change_pct,
            passes=True,
            message=f"PASS: {candidate:.4f} vs {baseline:.4f} ({change_pct:+.2f}%) within allowed regression",
            policy=policy,
        )

    elif direction == "higher_is_better":
        min_improvement_pct = policy.get("min_improvement_pct", 0)
        if change_pct < min_improvement_pct:
            return MetricComparison(
                name=name,
                baseline_value=baseline,
                candidate_value=candidate,
                change_pct=change_pct,
                passes=False,
                message=f"FAIL: {candidate:.4f} vs {baseline:.4f} ({change_pct:+.2f}%) below min improvement {min_improvement_pct:.2f}%",
                policy=policy,
            )
        return MetricComparison(
            name=name,
            baseline_value=baseline,
            candidate_value=candidate,
            change_pct=change_pct,
            passes=True,
            message=f"PASS: {candidate:.4f} vs {baseline:.4f} ({change_pct:+.2f}%) meets improvement policy",
            policy=policy,
        )

    else:
        # No policy → require equality
        if candidate != baseline:
            return MetricComparison(
                name=name,
                baseline_value=baseline,
                candidate_value=candidate,
                change_pct=change_pct,
                passes=False,
                message=f"FAIL: {candidate} != {baseline} (no policy, expected equality)",
                policy=policy,
            )
        return MetricComparison(
            name=name,
            baseline_value=baseline,
            candidate_value=candidate,
            change_pct=0.0,
            passes=True,
            message=f"PASS: {candidate} == {baseline} (no policy, equality check)",
            policy=policy,
        )


def run_guardrails(
    config: Dict[str, Any],
    experiment_guardrail_ids: List[str],
) -> List[GuardrailResult]:
    """
    Run all guardrails for an experiment

    Args:
        config: Full aican.config.yaml as dict
        experiment_guardrail_ids: List of guardrail IDs to run

    Returns:
        List of GuardrailResult
    """
    guardrails_by_id = {g["id"]: g for g in config.get("global_guardrails", [])}
    results: List[GuardrailResult] = []

    for gid in experiment_guardrail_ids:
        g = guardrails_by_id.get(gid)
        if not g:
            results.append(GuardrailResult(
                id=gid,
                success=False,
                message="Guardrail not found in config",
                hard_fail=False,
            ))
            continue

        gtype = g.get("type")
        hard_fail = g.get("hard_fail", False)

        if gtype == "command":
            ok, output, duration_ms = run_command(g["command"])
            results.append(GuardrailResult(
                id=gid,
                success=ok,
                message=output if not ok else f"Command passed ({duration_ms:.0f}ms)",
                duration_ms=duration_ms,
                hard_fail=hard_fail,
            ))
        elif gtype == "http":
            res = run_http_guardrail(g["url"], g.get("expected_status", 200))
            res.id = gid
            res.hard_fail = hard_fail
            results.append(res)
        else:
            results.append(GuardrailResult(
                id=gid,
                success=False,
                message=f"Unknown guardrail type: {gtype}",
                hard_fail=hard_fail,
            ))

    return results


def save_experiment_result(result: ExperimentResult, output_dir: Path) -> Path:
    """
    Save experiment result to disk for future analysis

    Args:
        result: ExperimentResult to save
        output_dir: Directory to save results (.aican/runs)

    Returns:
        Path to saved file
    """
    output_dir.mkdir(parents=True, exist_ok=True)

    # Create timestamped filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{result.experiment_id}_{timestamp}.json"
    output_path = output_dir / filename

    # Convert to dict
    data = {
        "experiment_id": result.experiment_id,
        "timestamp": result.timestamp,
        "owner": result.owner,
        "area": result.area,
        "hypothesis": result.hypothesis,
        "baseline_label": result.baseline_label,
        "candidate_label": result.candidate_label,
        "overall_pass": result.overall_pass,
        "decision": result.decision,
        "duration_total_ms": result.duration_total_ms,
        "notes": result.notes,
        "guardrail_results": [
            {
                "id": gr.id,
                "success": gr.success,
                "message": gr.message,
                "duration_ms": gr.duration_ms,
                "hard_fail": gr.hard_fail,
            }
            for gr in result.guardrail_results
        ],
        "metric_comparisons": [
            {
                "name": mc.name,
                "baseline_value": mc.baseline_value,
                "candidate_value": mc.candidate_value,
                "change_pct": mc.change_pct,
                "passes": mc.passes,
                "message": mc.message,
            }
            for mc in result.metric_comparisons
        ],
        "baseline_metrics": result.baseline_metrics,
        "candidate_metrics": result.candidate_metrics,
    }

    with output_path.open("w") as f:
        json.dump(data, f, indent=2)

    return output_path


# ============================================================================
# Main Runner Logic
# ============================================================================

def run_experiment(experiment_id: str, config_path: Path) -> ExperimentResult:
    """
    Run a single experiment end-to-end

    Args:
        experiment_id: Experiment ID from config
        config_path: Path to aican.config.yaml

    Returns:
        ExperimentResult

    Raises:
        ValueError: If experiment not found or config invalid
    """
    import time
    start_time = time.time()

    # Load config
    if not config_path.exists():
        raise ValueError(f"Config not found: {config_path}")

    config = yaml.safe_load(config_path.read_text())

    # Find experiment
    experiments = config.get("experiments", [])
    experiment = next((e for e in experiments if e["id"] == experiment_id), None)
    if not experiment:
        raise ValueError(f"Experiment '{experiment_id}' not found in config")

    # Check if experiment is explicitly disabled
    if not experiment.get("enabled", True):
        print(f"[AiCan] WARNING: Experiment '{experiment_id}' is disabled in config")
        print(f"[AiCan] Set 'enabled: true' to run this experiment")
        sys.exit(1)

    print(f"\n{'='*70}")
    print(f"AiCan Dev Scientific Method - Experiment Runner")
    print(f"{'='*70}\n")
    print(f"Experiment ID : {experiment_id}")
    print(f"Owner         : {experiment.get('owner')}")
    print(f"Area          : {experiment.get('area')}")
    print(f"Hypothesis    : {experiment.get('hypothesis', '').strip()}")
    print(f"\n{'='*70}\n")

    # Initialize result
    result = ExperimentResult(
        experiment_id=experiment_id,
        timestamp=datetime.now().isoformat(),
        owner=experiment.get("owner", "unknown"),
        area=experiment.get("area", "unknown"),
        hypothesis=experiment.get("hypothesis", "").strip(),
        baseline_label=experiment["baseline"]["label"],
        candidate_label=experiment["candidate"]["label"],
        notes=experiment.get("notes", ""),
        guardrail_results=[],
        metric_comparisons=[],
        baseline_metrics={},
        candidate_metrics={},
        overall_pass=False,
        decision="OMIT",
    )

    # Step 1: Run guardrails
    print("[AiCan] Step 1: Running guardrails...")
    guardrail_ids = experiment.get("guardrails", [])
    result.guardrail_results = run_guardrails(config, guardrail_ids)

    hard_fail = False
    for gr in result.guardrail_results:
        status = "✓ PASS" if gr.success else "✗ FAIL"
        print(f"  {status} | {gr.id} ({gr.duration_ms:.0f}ms)")
        if not gr.success:
            print(f"         └─ {gr.message[:100]}")
            if gr.hard_fail:
                hard_fail = True
                print(f"         └─ ⚠️  HARD FAIL - experiment blocked")

    if hard_fail:
        print(f"\n[AiCan] EXPERIMENT BLOCKED: Hard guardrail failure")
        print(f"[AiCan] Decision: OMIT (0 regression guarantee)")
        result.decision = "OMIT"
        result.overall_pass = False
        result.duration_total_ms = (time.time() - start_time) * 1000
        return result

    # Step 2: Run baseline
    print(f"\n[AiCan] Step 2: Running baseline ({result.baseline_label})...")
    baseline_cfg = experiment["baseline"]
    ok, output, duration_ms = run_command(baseline_cfg["run_command"])

    if not ok:
        print(f"[AiCan] BASELINE RUN FAILED ({duration_ms:.0f}ms)")
        print(f"[AiCan] Output:\n{output}")
        result.decision = "OMIT"
        result.overall_pass = False
        result.duration_total_ms = (time.time() - start_time) * 1000
        return result

    print(f"[AiCan] Baseline complete ({duration_ms:.0f}ms)")

    # Step 3: Run candidate
    print(f"\n[AiCan] Step 3: Running candidate ({result.candidate_label})...")
    candidate_cfg = experiment["candidate"]
    ok, output, duration_ms = run_command(candidate_cfg["run_command"])

    if not ok:
        print(f"[AiCan] CANDIDATE RUN FAILED ({duration_ms:.0f}ms)")
        print(f"[AiCan] Output:\n{output}")
        result.decision = "OMIT"
        result.overall_pass = False
        result.duration_total_ms = (time.time() - start_time) * 1000
        return result

    print(f"[AiCan] Candidate complete ({duration_ms:.0f}ms)")

    # Step 4: Load and compare metrics
    print(f"\n[AiCan] Step 4: Comparing metrics...")

    try:
        result.baseline_metrics = load_metrics(Path(baseline_cfg["metrics_file"]))
        result.candidate_metrics = load_metrics(Path(candidate_cfg["metrics_file"]))
    except Exception as e:
        print(f"[AiCan] ERROR loading metrics: {e}")
        result.decision = "OMIT"
        result.overall_pass = False
        result.duration_total_ms = (time.time() - start_time) * 1000
        return result

    metrics_policy = config.get("metrics_policy", {})
    all_metrics_pass = True

    for metric_name in experiment.get("metrics", []):
        if metric_name not in result.baseline_metrics:
            print(f"  ✗ MISSING | {metric_name} (not in baseline)")
            all_metrics_pass = False
            continue
        if metric_name not in result.candidate_metrics:
            print(f"  ✗ MISSING | {metric_name} (not in candidate)")
            all_metrics_pass = False
            continue

        policy = metrics_policy.get(metric_name, {})
        comparison = compare_metric(
            metric_name,
            result.baseline_metrics[metric_name],
            result.candidate_metrics[metric_name],
            policy,
        )
        result.metric_comparisons.append(comparison)

        status = "✓ PASS" if comparison.passes else "✗ FAIL"
        print(f"  {status} | {metric_name}")
        print(f"         └─ {comparison.message}")

        if not comparison.passes:
            all_metrics_pass = False

    # Step 5: Make decision
    print(f"\n[AiCan] Step 5: Decision...")

    if all_metrics_pass:
        result.overall_pass = True
        result.decision = "KEEP"
        print(f"  ✓ All metrics passed")
        print(f"  ✓ Decision: KEEP (candidate approved for merge)")
    else:
        result.overall_pass = False
        result.decision = "INTEGRATE"  # Needs work
        print(f"  ✗ Some metrics failed")
        print(f"  ✗ Decision: INTEGRATE (candidate needs improvement)")

    result.duration_total_ms = (time.time() - start_time) * 1000

    print(f"\n{'='*70}")
    print(f"EXPERIMENT COMPLETE ({result.duration_total_ms:.0f}ms total)")
    print(f"Decision: {result.decision}")
    print(f"{'='*70}\n")

    return result


def list_experiments(config_path: Path) -> None:
    """List all experiments in config"""
    if not config_path.exists():
        print(f"Config not found: {config_path}")
        sys.exit(1)

    config = yaml.safe_load(config_path.read_text())
    experiments = config.get("experiments", [])

    print(f"\n{'='*70}")
    print(f"Available Experiments ({len(experiments)})")
    print(f"{'='*70}\n")

    for exp in experiments:
        enabled = exp.get("enabled", True)
        status = "✓ ENABLED" if enabled else "✗ DISABLED"
        print(f"{status} | {exp['id']}")
        print(f"         Owner: {exp.get('owner')}")
        print(f"         Area:  {exp.get('area')}")
        if exp.get("hypothesis"):
            print(f"         Hyp:   {exp.get('hypothesis', '').strip()[:60]}...")
        print()


def validate_config(config_path: Path) -> None:
    """Validate config file structure"""
    print(f"[AiCan] Validating config: {config_path}")

    if not config_path.exists():
        print(f"✗ FAIL: Config file not found")
        sys.exit(1)

    try:
        config = yaml.safe_load(config_path.read_text())
    except Exception as e:
        print(f"✗ FAIL: Invalid YAML: {e}")
        sys.exit(1)

    # Check required top-level keys
    required_keys = ["version", "global_guardrails", "metrics_policy", "experiments"]
    for key in required_keys:
        if key not in config:
            print(f"✗ FAIL: Missing required key: {key}")
            sys.exit(1)

    print(f"✓ Config structure valid")
    print(f"  Version: {config['version']}")
    print(f"  Guardrails: {len(config.get('global_guardrails', []))}")
    print(f"  Metrics: {len(config.get('metrics_policy', []))}")
    print(f"  Experiments: {len(config.get('experiments', []))}")
    print(f"\n✓ PASS: Config validation complete")


def main():
    """Main CLI entry point"""
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python aican_runner.py run <experiment_id>")
        print("  python aican_runner.py list")
        print("  python aican_runner.py validate")
        sys.exit(1)

    command = sys.argv[1]
    config_path = Path("aican.config.yaml")

    if command == "list":
        list_experiments(config_path)
        sys.exit(0)

    elif command == "validate":
        validate_config(config_path)
        sys.exit(0)

    elif command == "run":
        if len(sys.argv) < 3:
            print("Usage: python aican_runner.py run <experiment_id>")
            sys.exit(1)

        experiment_id = sys.argv[2]

        try:
            result = run_experiment(experiment_id, config_path)

            # Save result
            output_dir = Path(config_path.parent) / ".aican" / "runs"
            saved_path = save_experiment_result(result, output_dir)
            print(f"[AiCan] Result saved: {saved_path}")

            # Exit code: 0 if KEEP, 1 if INTEGRATE/OMIT
            sys.exit(0 if result.decision == "KEEP" else 1)

        except Exception as e:
            print(f"\n[AiCan] FATAL ERROR: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)

    else:
        print(f"Unknown command: {command}")
        print("Valid commands: run, list, validate")
        sys.exit(1)


if __name__ == "__main__":
    main()
