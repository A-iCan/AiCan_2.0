#!/usr/bin/env python3
"""Scientific gate for MergeProof monetization experiments."""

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


@dataclass
class RatioMetricConfig:
    numerator: str
    denominator: str
    min: Optional[float] = None
    max: Optional[float] = None


@dataclass
class ValueMetricConfig:
    field: str
    min: Optional[float] = None
    max: Optional[float] = None


@dataclass
class EVModelConfig:
    leads_field: str = "n_visits"
    paid_field: str = "n_paid"
    price_per_sale: float = 0.0
    revshare_rate: float = 0.0


@dataclass
class ExperimentConfig:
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


def load_experiments_config(path: Path) -> Dict[str, ExperimentConfig]:
    if not path.exists():
        raise FileNotFoundError(f"Experiment config file not found: {path}")

    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() in {".yml", ".yaml"}:
        if yaml is None:
            raise RuntimeError("PyYAML required to parse YAML configs")
        raw = yaml.safe_load(text)
    else:
        raw = json.loads(text)

    if not isinstance(raw, dict) or "experiments" not in raw:
        raise ValueError("Experiment config must contain an 'experiments' list")

    experiments: Dict[str, ExperimentConfig] = {}
    for exp in raw["experiments"]:
        if not isinstance(exp, dict):
            continue
        exp_id = str(exp.get("id"))
        if not exp_id or exp_id == "None":
            raise ValueError("Experiment entry missing id")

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
                raise ValueError("ev_model must be an object")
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
        raw = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(raw, list):
            records.extend(obj for obj in raw if isinstance(obj, dict))
        elif isinstance(raw, dict):
            records.append(raw)
    return records


def aggregate_metrics(records: List[Dict[str, Any]]) -> Dict[str, Dict[str, float]]:
    aggregates: Dict[str, Dict[str, float]] = {}
    for record in records:
        exp_id = record.get("experiment_id")
        if not exp_id:
            continue
        bucket = aggregates.setdefault(str(exp_id), {})
        for key, value in record.items():
            if key == "experiment_id" or not isinstance(value, (int, float)):
                continue
            bucket[key] = bucket.get(key, 0.0) + float(value)
    return aggregates


def wilson_interval(successes: int, trials: int, confidence: float = 0.95) -> Tuple[float, float]:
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


def evaluate_experiment(
    config: ExperimentConfig,
    aggregate: Optional[Dict[str, float]],
    use_confidence_bounds: bool = True,
) -> ExperimentResult:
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
            f"min_samples not met: {samples} < {config.min_samples} (field='{config.min_samples_field}')"
        )

    for metric_name, metric_cfg in config.metrics.items():
        numerator = float(aggregate.get(metric_cfg.numerator, 0.0))
        denominator = float(aggregate.get(metric_cfg.denominator, 0.0))
        value = numerator / denominator if denominator else 0.0
        if use_confidence_bounds:
            ci_lower, ci_upper = wilson_interval(int(numerator), int(denominator))
        else:
            ci_lower = ci_upper = value
        metrics_out[metric_name] = {
            "value": value,
            "ci_lower": ci_lower,
            "ci_upper": ci_upper,
            "min": metric_cfg.min,
            "max": metric_cfg.max,
        }
        if metric_cfg.min is not None and ci_lower < metric_cfg.min:
            result_status = "FAIL"
            reasons.append(f"{metric_name} ci_lower {ci_lower:.3f} < min {metric_cfg.min}")
        if metric_cfg.max is not None and ci_upper > metric_cfg.max:
            result_status = "FAIL"
            reasons.append(f"{metric_name} ci_upper {ci_upper:.3f} > max {metric_cfg.max}")

    for guardrail_name, guardrail_cfg in config.guardrails.items():
        value = float(aggregate.get(guardrail_cfg.field, 0.0))
        guardrails_out[guardrail_name] = {
            "value": value,
            "min": guardrail_cfg.min,
            "max": guardrail_cfg.max,
        }
        if guardrail_cfg.min is not None and value < guardrail_cfg.min:
            result_status = "FAIL"
            reasons.append(f"{guardrail_name} value {value:.3f} < min {guardrail_cfg.min}")
        if guardrail_cfg.max is not None and value > guardrail_cfg.max:
            result_status = "FAIL"
            reasons.append(f"{guardrail_name} value {value:.3f} > max {guardrail_cfg.max}")

    ev_estimate: Optional[float] = None
    if config.ev_model:
        leads = aggregate.get(config.ev_model.leads_field, 0.0)
        paid = aggregate.get(config.ev_model.paid_field, 0.0)
        if leads:
            conversion = paid / leads
        else:
            conversion = 0.0
        ev_estimate = conversion * config.ev_model.price_per_sale * (1 - config.ev_model.revshare_rate)

    return ExperimentResult(
        experiment_id=config.id,
        name=config.name,
        hypothesis=config.hypothesis,
        stage=config.stage,
        status=result_status,
        reason="; ".join(reasons) if reasons else "OK",
        samples=samples,
        metrics=metrics_out,
        guardrails=guardrails_out,
        ev_estimate_per_100_leads=(ev_estimate * 100) if ev_estimate is not None else None,
    )


def run_gate(config_path: Path, metrics_path: Path, output_path: Optional[Path], use_confidence_bounds: bool = True) -> int:
    experiments = load_experiments_config(config_path)
    aggregates = aggregate_metrics(load_metrics(metrics_path))
    results: List[ExperimentResult] = []

    failing = False
    for exp in experiments.values():
        aggregate = aggregates.get(exp.id)
        result = evaluate_experiment(exp, aggregate, use_confidence_bounds)
        results.append(result)
        if result.status == "FAIL" and exp.ci_blocking:
            failing = True

    header = f"{'ID':<22} {'STAGE':<9} {'STATUS':<12} {'SAMPLES':>8} {'EV/100':>10}        REASON"
    print(header)
    print("-" * len(header))
    for result in results:
        ev_str = "-" if result.ev_estimate_per_100_leads is None else f"{result.ev_estimate_per_100_leads:>10.2f}"
        print(
            f"{result.experiment_id:<22} {result.stage:<9} {result.status:<12} "
            f"{result.samples:>8} {ev_str}        {result.reason}"
        )

    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(
            json.dumps([dataclasses.asdict(result) for result in results], indent=2)
        )

    return 1 if failing else 0


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="MergeProof monetization scientific gate")
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--metrics", type=Path, required=True)
    parser.add_argument("--output-json", type=Path)
    parser.add_argument("--no-confidence", action="store_true")
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    return run_gate(args.config, args.metrics, args.output_json, use_confidence_bounds=not args.no_confidence)


if __name__ == "__main__":
    raise SystemExit(main())
