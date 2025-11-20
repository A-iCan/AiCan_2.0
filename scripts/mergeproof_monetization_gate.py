#!/usr/bin/env python3
"""
Scientific gate for MergeProof monetization experiments.

This script operationalizes the monetization guardrail described in the Deep
Analysis and validation docs by reading experiment definitions plus aggregated
metrics, computing Wilson-bounded ratios, and exiting non-zero if any live,
CI-blocking experiment violates its configured thresholds.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    import yaml  # type: ignore
except Exception:  # pragma: no cover
    yaml = None


# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------


@dataclass
class RatioMetricConfig:
    """Configuration for ratio metrics computed from two numeric fields."""

    numerator: str
    denominator: str
    min: Optional[float] = None
    max: Optional[float] = None


@dataclass
class ValueMetricConfig:
    """Configuration for guardrail metrics that rely on single numeric fields."""

    field: str
    min: Optional[float] = None
    max: Optional[float] = None


@dataclass
class EVModelConfig:
    """Configuration for optional expected value calculations."""

    leads_field: str = "n_visits"
    paid_field: str = "n_paid"
    price_per_sale: float = 0.0
    revshare_rate: float = 0.0


@dataclass
class ExperimentConfig:
    """Definition of a MergeProof experiment and its guardrail rules."""

    id: str
    name: str
    hypothesis: str
    stage: str = "idea"
    min_samples_field: str = "n_visits"
    min_samples: int = 30
    metrics: Dict[str, RatioMetricConfig] = field(default_factory=dict)
    guardrails: Dict[str, ValueMetricConfig] = field(default_factory=dict)
    ev_model: Optional[EVModelConfig] = None
    ci_blocking: bool = True


@dataclass
class ExperimentResult:
    """Outcome of evaluating a single experiment."""

    experiment_id: str
    name: str
    hypothesis: str
    stage: str
    status: str
    reason: str
    samples: int
    metrics: Dict[str, Dict[str, Any]]
    guardrails: Dict[str, Dict[str, Any]]
    ev_estimate_per_100_leads: Optional[float] = None


# ---------------------------------------------------------------------------
# Loaders
# ---------------------------------------------------------------------------


def load_experiments_config(path: Path) -> Dict[str, ExperimentConfig]:
    """Load MergeProof experiment definitions."""

    if not path.exists():
        raise FileNotFoundError(f"Experiment config file not found: {path}")

    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() in {".yaml", ".yml"}:
        if yaml is None:
            raise RuntimeError(
                "PyYAML is required to read YAML experiment configs; install with `pip install PyYAML`."
            )
        raw = yaml.safe_load(text)
    else:
        raw = json.loads(text)

    if not isinstance(raw, dict) or "experiments" not in raw:
        raise ValueError("Experiment config must contain an 'experiments' list.")

    experiments: Dict[str, ExperimentConfig] = {}
    for exp in raw["experiments"]:
        if not isinstance(exp, dict):
            raise ValueError("Each experiment entry must be an object.")

        exp_id = str(exp.get("id"))
        if not exp_id or exp_id == "None":
            raise ValueError("Experiment entry missing required field 'id'.")

        name = str(exp.get("name") or exp_id)
        hypothesis = str(exp.get("hypothesis") or "")
        stage = str(exp.get("stage", "idea")).lower()
        min_samples_field = str(exp.get("min_samples_field") or "n_visits")
        min_samples = int(exp.get("min_samples", 30))
        ci_blocking = bool(exp.get("ci_blocking", True))

        metrics_cfg: Dict[str, RatioMetricConfig] = {}
        guardrails_cfg: Dict[str, ValueMetricConfig] = {}

        raw_metrics = exp.get("metrics") or {}
        if isinstance(raw_metrics, dict):
            for metric_name, metric_cfg in raw_metrics.items():
                if isinstance(metric_cfg, dict):
                    numerator = metric_cfg.get("numerator")
                    denominator = metric_cfg.get("denominator")
                    if numerator and denominator:
                        metrics_cfg[metric_name] = RatioMetricConfig(
                            numerator=str(numerator),
                            denominator=str(denominator),
                            min=metric_cfg.get("min"),
                            max=metric_cfg.get("max"),
                        )
                    else:
                        field_name = metric_cfg.get("field") or metric_cfg.get("key") or metric_name
                        guardrails_cfg[f"{metric_name}:{field_name}"] = ValueMetricConfig(
                            field=str(field_name),
                            min=metric_cfg.get("target_min") or metric_cfg.get("min"),
                            max=metric_cfg.get("target_max") or metric_cfg.get("max"),
                        )
                elif isinstance(metric_cfg, list):
                    for idx, entry in enumerate(metric_cfg):
                        if not isinstance(entry, dict):
                            continue
                        field_name = entry.get("key") or entry.get("field") or entry.get("name") or f"{metric_name}_{idx}"
                        guardrails_cfg[f"{metric_name}:{field_name}"] = ValueMetricConfig(
                            field=str(field_name),
                            min=entry.get("target_min") or entry.get("min"),
                            max=entry.get("target_max") or entry.get("max"),
                        )
        elif isinstance(raw_metrics, list):
            for idx, entry in enumerate(raw_metrics):
                if not isinstance(entry, dict):
                    continue
                field_name = entry.get("key") or entry.get("field") or entry.get("name") or f"metric_{idx}"
                guardrails_cfg[f"metric:{field_name}"] = ValueMetricConfig(
                    field=str(field_name),
                    min=entry.get("target_min") or entry.get("min"),
                    max=entry.get("target_max") or entry.get("max"),
                )

        raw_guardrails = exp.get("guardrails") or {}
        if isinstance(raw_guardrails, dict):
            guardrail_iter = raw_guardrails.items()
        elif isinstance(raw_guardrails, list):
            guardrail_iter = []
            for idx, guardrail_cfg in enumerate(raw_guardrails):
                if not isinstance(guardrail_cfg, dict):
                    continue
                name = guardrail_cfg.get("name") or guardrail_cfg.get("key") or f"guardrail_{idx}"
                guardrail_iter.append((name, guardrail_cfg))
        else:
            guardrail_iter = []

        for guardrail_name, guardrail_cfg in guardrail_iter:
            if not isinstance(guardrail_cfg, dict):
                continue
            field_name = guardrail_cfg.get("field") or guardrail_cfg.get("key") or guardrail_name
            guardrails_cfg[guardrail_name] = ValueMetricConfig(
                field=str(field_name),
                min=guardrail_cfg.get("min"),
                max=guardrail_cfg.get("max"),
            )

        ev_model_cfg: Optional[EVModelConfig] = None
        if exp.get("ev_model") is not None:
            raw_ev = exp["ev_model"]
            if not isinstance(raw_ev, dict):
                raise ValueError("ev_model must be an object when provided.")
            ev_model_cfg = EVModelConfig(
                leads_field=str(raw_ev.get("leads_field", "n_visits")),
                paid_field=str(raw_ev.get("paid_field", "n_paid")),
                price_per_sale=float(raw_ev.get("price_per_sale", 0.0)),
                revshare_rate=float(raw_ev.get("revshare_rate", 0.0)),
            )

        experiments[exp_id] = ExperimentConfig(
            id=exp_id,
            name=name,
            hypothesis=hypothesis,
            stage=stage,
            min_samples_field=min_samples_field,
            min_samples=min_samples,
            metrics=metrics_cfg,
            guardrails=guardrails_cfg,
            ev_model=ev_model_cfg,
            ci_blocking=ci_blocking,
        )

    return experiments


def load_metrics(path: Path) -> List[Dict[str, Any]]:
    """Load aggregated metrics records from JSON or JSONL."""

    if not path.exists():
        return []

    records: List[Dict[str, Any]] = []
    if path.suffix.lower() in {".jsonl", ".ndjson"}:
        with path.open("r", encoding="utf-8") as handle:
            for line in handle:
                stripped = line.strip()
                if not stripped:
                    continue
                records.append(json.loads(stripped))
    else:
        text = path.read_text(encoding="utf-8")
        raw = json.loads(text)
        if isinstance(raw, list):
            records.extend(obj for obj in raw if isinstance(obj, dict))
        elif isinstance(raw, dict):
            records.append(raw)
        else:
            raise ValueError("Metrics JSON must be an object or list.")

    return records


# ---------------------------------------------------------------------------
# Aggregation and statistics
# ---------------------------------------------------------------------------


def aggregate_metrics(records: List[Dict[str, Any]]) -> Dict[str, Dict[str, float]]:
    """Aggregate numeric fields by experiment identifier via summation."""

    aggregates: Dict[str, Dict[str, float]] = {}
    for record in records:
        exp_id = record.get("experiment_id")
        if not exp_id:
            continue

        bucket = aggregates.setdefault(str(exp_id), {})
        for key, value in record.items():
            if key == "experiment_id":
                continue
            if isinstance(value, (int, float)):
                bucket[key] = bucket.get(key, 0.0) + float(value)

    return aggregates


def wilson_interval(successes: int, trials: int, confidence: float = 0.95) -> Tuple[float, float]:
    """Compute the Wilson score interval for a binomial proportion."""

    if trials <= 0:
        return 0.0, 0.0

    z = 1.96 if confidence == 0.95 else 1.96
    p_hat = successes / trials
    denom = 1 + z**2 / trials
    centre = p_hat + z**2 / (2 * trials)
    margin = z * math.sqrt((p_hat * (1 - p_hat) + z**2 / (4 * trials)) / trials)
    lower = (centre - margin) / denom
    upper = (centre + margin) / denom
    return max(0.0, lower), min(1.0, upper)


# ---------------------------------------------------------------------------
# Evaluation helpers
# ---------------------------------------------------------------------------


def evaluate_experiment(
    config: ExperimentConfig,
    aggregate: Optional[Dict[str, float]],
    use_confidence_bounds: bool = True,
) -> ExperimentResult:
    """Evaluate a single experiment against its guardrails."""

    if config.stage not in {"live", "active", "running"}:
        return ExperimentResult(
            experiment_id=config.id,
            name=config.name,
            hypothesis=config.hypothesis,
            stage=config.stage,
            status="SKIPPED",
            reason=f"Stage '{config.stage}' not live; skipping.",
            samples=0,
            metrics={},
            guardrails={},
        )

    if aggregate is None:
        return ExperimentResult(
            experiment_id=config.id,
            name=config.name,
            hypothesis=config.hypothesis,
            stage=config.stage,
            status="NO_DATA",
            reason="No metrics found for experiment.",
            samples=0,
            metrics={},
            guardrails={},
        )

    samples = int(aggregate.get(config.min_samples_field, 0.0))
    result_status = "PASS"
    reasons: List[str] = []
    metrics_out: Dict[str, Dict[str, Any]] = {}
    guardrails_out: Dict[str, Dict[str, Any]] = {}

    if samples < config.min_samples:
        result_status = "INCONCLUSIVE"
        reasons.append(
            f"min_samples not met: {samples} < {config.min_samples} "
            f"(field='{config.min_samples_field}')"
        )

    for metric_name, metric_cfg in config.metrics.items():
        numerator = float(aggregate.get(metric_cfg.numerator, 0.0))
        denominator = float(aggregate.get(metric_cfg.denominator, 0.0))
        value = numerator / denominator if denominator else 0.0
        if use_confidence_bounds:
            ci_lower, ci_upper = wilson_interval(int(numerator), int(denominator))
        else:
            ci_lower = ci_upper = value

        metric_status = "OK"
        metric_reasons: List[str] = []
        if metric_cfg.min is not None and ci_lower < metric_cfg.min and samples >= config.min_samples:
            metric_status = "FAIL"
            metric_reasons.append(f"lower CI {ci_lower:.4f} < min {metric_cfg.min:.4f}")
        if metric_cfg.max is not None and ci_upper > metric_cfg.max and samples >= config.min_samples:
            metric_status = "FAIL"
            metric_reasons.append(f"upper CI {ci_upper:.4f} > max {metric_cfg.max:.4f}")
        if metric_status == "FAIL" and result_status == "PASS":
            result_status = "FAIL"
        if metric_reasons:
            reasons.append(f"[metric {metric_name}] " + "; ".join(metric_reasons))

        metrics_out[metric_name] = {
            "numerator_field": metric_cfg.numerator,
            "denominator_field": metric_cfg.denominator,
            "numerator": numerator,
            "denominator": denominator,
            "value": value,
            "ci_lower": ci_lower,
            "ci_upper": ci_upper,
            "min": metric_cfg.min,
            "max": metric_cfg.max,
            "status": metric_status,
        }

    for guardrail_name, guardrail_cfg in config.guardrails.items():
        value = float(aggregate.get(guardrail_cfg.field, 0.0))
        guardrail_status = "OK"
        guardrail_reasons: List[str] = []
        if guardrail_cfg.min is not None and value < guardrail_cfg.min and samples >= config.min_samples:
            guardrail_status = "FAIL"
            guardrail_reasons.append(f"value {value:.4f} < min {guardrail_cfg.min:.4f}")
        if guardrail_cfg.max is not None and value > guardrail_cfg.max and samples >= config.min_samples:
            guardrail_status = "FAIL"
            guardrail_reasons.append(f"value {value:.4f} > max {guardrail_cfg.max:.4f}")
        if guardrail_status == "FAIL" and result_status == "PASS":
            result_status = "FAIL"
        if guardrail_reasons:
            reasons.append(f"[guardrail {guardrail_name}] " + "; ".join(guardrail_reasons))

        guardrails_out[guardrail_name] = {
            "field": guardrail_cfg.field,
            "value": value,
            "min": guardrail_cfg.min,
            "max": guardrail_cfg.max,
            "status": guardrail_status,
        }

    ev_estimate = None
    if config.ev_model is not None:
        leads = float(aggregate.get(config.ev_model.leads_field, 0.0))
        paid = float(aggregate.get(config.ev_model.paid_field, 0.0))
        conversion_rate = paid / leads if leads else 0.0
        price = config.ev_model.price_per_sale
        revshare = config.ev_model.revshare_rate
        ev_per_lead = price * conversion_rate + price * revshare * conversion_rate
        ev_estimate = ev_per_lead * 100.0

    reason_str = "; ".join(reasons) if reasons else "All criteria satisfied."
    return ExperimentResult(
        experiment_id=config.id,
        name=config.name,
        hypothesis=config.hypothesis,
        stage=config.stage,
        status=result_status,
        reason=reason_str,
        samples=samples,
        metrics=metrics_out,
        guardrails=guardrails_out,
        ev_estimate_per_100_leads=ev_estimate,
    )


def evaluate_all(
    configs: Dict[str, ExperimentConfig],
    aggregates: Dict[str, Dict[str, float]],
    use_confidence_bounds: bool,
) -> List[ExperimentResult]:
    """Evaluate every configured experiment."""

    results: List[ExperimentResult] = []
    for exp_id, config in configs.items():
        results.append(evaluate_experiment(config, aggregates.get(exp_id), use_confidence_bounds))
    results.sort(key=lambda item: item.experiment_id)
    return results


# ---------------------------------------------------------------------------
# CLI helpers
# ---------------------------------------------------------------------------


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    """Parse command line arguments."""

    parser = argparse.ArgumentParser(
        description="MergeProof monetization guardrail for Scientific Gate CI."
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml"),
        help="Path to MergeProof experiments config (YAML or JSON).",
    )
    parser.add_argument(
        "--metrics",
        type=Path,
        default=Path("DevAge/monetization/logs/mergeproof_experiments.jsonl"),
        help="Path to aggregated experiment metrics (JSON or JSONL).",
    )
    parser.add_argument(
        "--output-json",
        type=Path,
        default=Path("DevAge/monetization/logs/mergeproof_experiments_summary.json"),
        help="Path to write JSON summary output for dashboards.",
    )
    parser.add_argument(
        "--no-confidence-bounds",
        action="store_true",
        help="Use point estimates only instead of Wilson intervals.",
    )
    return parser.parse_args(argv)


def print_human_table(results: List[ExperimentResult]) -> None:
    """Print a compact summary table for human review."""

    header = (
        f"{'ID':20}  {'STAGE':8}  {'STATUS':12}  {'SAMPLES':8}  {'EV/100':12}  REASON"
    )
    print(header)
    print("-" * len(header))
    for result in results:
        ev_str = (
            f"{result.ev_estimate_per_100_leads:,.2f}"
            if result.ev_estimate_per_100_leads is not None
            else "-"
        )
        reason = result.reason
        if len(reason) > 120:
            reason = reason[:117] + "..."
        print(
            f"{result.experiment_id:20}  {result.stage:8}  {result.status:12}  "
            f"{result.samples:8d}  {ev_str:12}  {reason}"
        )


def main(argv: Optional[List[str]] = None) -> int:
    """Entry point for CLI execution."""

    args = parse_args(argv)
    try:
        configs = load_experiments_config(args.config)
    except Exception as exc:
        print(f"[ERROR] Failed to load experiments config: {exc}", file=sys.stderr)
        return 2

    try:
        records = load_metrics(args.metrics)
    except Exception as exc:
        print(f"[ERROR] Failed to load metrics: {exc}", file=sys.stderr)
        return 2

    aggregates = aggregate_metrics(records)
    use_confidence = not args.no_confidence_bounds
    results = evaluate_all(configs, aggregates, use_confidence)
    print_human_table(results)

    summary = {"results": [dataclasses.asdict(result) for result in results]}
    try:
        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        args.output_json.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    except Exception as exc:  # pragma: no cover - best effort
        print(f"[WARN] Failed to write JSON summary: {exc}", file=sys.stderr)

    exit_code = 0
    for result in results:
        config = configs.get(result.experiment_id)
        if not config:
            continue
        if not config.ci_blocking:
            continue
        if config.stage not in {"live", "active", "running"}:
            continue
        if result.status == "FAIL":
            exit_code = 1
            break
    return exit_code


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())

