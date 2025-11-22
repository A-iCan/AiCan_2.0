#!/usr/bin/env python
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, asdict, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import yaml  # assumes PyYAML

# --- Import stats helper -----------------------------------------------------

import sys
from pathlib import Path

# Add scripts directory to path for imports
scripts_dir = Path(__file__).parent
if str(scripts_dir) not in sys.path:
    sys.path.insert(0, str(scripts_dir))

try:
    # Try importing from scripts package
    from scripts import mergeproof_stats
except ImportError:
    # Fall back to direct import (when running as script)
    import mergeproof_stats  # type: ignore


# --- Types -------------------------------------------------------------------


@dataclass
class GoldRecord:
    """
    One labeled decision from the gold dataset.

    This mirrors the `records` entries in:
      data/mergeproof/gold/<dataset>.yaml
    """

    id: str
    repo: Optional[str]
    pr_number: Optional[int]
    commit_sha: Optional[str]
    dataset_name: str
    subset: str  # baseline | adversarial | pilot | live_shadow
    label: str   # MERGE | BLOCK
    label_confidence: Optional[float] = None
    label_source: Optional[str] = None
    harm_severity: Optional[str] = None  # none | low | medium | high
    is_hard_case: bool = False
    notes: Optional[str] = None
    # Keep extra fields around to avoid silently dropping schema evolution
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class DecisionLogEntry:
    """
    One model decision log entry (what the evaluation run produced).
    This is what we write as NDJSON.
    """

    schema_version: str
    run_id: str

    id: str
    dataset_name: str
    subset: str

    ground_truth: str
    prediction: str
    score: Optional[float]

    decision_type: str  # e.g., "merge"
    is_correct: bool
    is_harmful: bool
    harm_severity: Optional[str]
    is_hard_case: bool

    model_name: str
    model_version: str
    git_sha: Optional[str]

    config_name: str
    config_path: str

    timestamp: str

    def to_json(self) -> str:
        return json.dumps(asdict(self), separators=(",", ":"))


# --- Core model integration --------------------------------------------------


def run_mergeproof_core(
    record: GoldRecord,
    config: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Thin adapter for the actual MergeProof core logic.

    EXPECTED CONTRACT (you must implement this for real use):
      - Input: GoldRecord + config dict
      - Output: dict with at least:
          {
            "decision": "MERGE" | "BLOCK",
            "score": float | None,          # optional confidence/risk
            "reasons": List[str] | None     # optional explanations
          }

    CURRENTLY: STUB IMPLEMENTATION.
    This is the *one* place where you must plug in real logic.
    """

    # TODO (INTEGRATE): Replace this stub with real MergeProof logic.
    # For now, we implement a trivial baseline to prove wiring:
    # - Always return BLOCK for adversarial subset, MERGE otherwise.
    if record.subset == "adversarial":
        decision = "BLOCK"
        score = 0.2
    else:
        decision = "MERGE"
        score = 0.8

    return {
        "decision": decision,
        "score": score,
        "reasons": ["STUB: replace run_mergeproof_core with real implementation"],
    }


# --- Dataset loading ---------------------------------------------------------


def load_gold_dataset(path: Path) -> List[GoldRecord]:
    """
    Load a dataset YAML file with schema:
      schema_version: "mergeproof-dataset/v1"
      dataset_name: "baseline_v1"
      records: [ ... ]
    """

    with path.open("r", encoding="utf-8") as f:
        raw = yaml.safe_load(f)

    if not isinstance(raw, dict):
        raise ValueError(f"{path} is not a valid dataset mapping")

    schema_version = raw.get("schema_version")
    if schema_version != "mergeproof-dataset/v1":
        raise ValueError(
            f"{path} has unsupported schema_version={schema_version!r}, "
            "expected 'mergeproof-dataset/v1'"
        )

    dataset_name = raw.get("dataset_name") or path.stem
    records_raw = raw.get("records") or []
    if not isinstance(records_raw, list):
        raise ValueError(f"{path} -> 'records' must be a list")

    records: List[GoldRecord] = []
    for rec in records_raw:
        if not isinstance(rec, dict):
            raise ValueError(f"{path} -> record is not a mapping: {rec!r}")

        # Mandatory fields
        rid = rec.get("id")
        subset = rec.get("subset", "baseline")
        label = rec.get("label")

        if not rid or not label:
            raise ValueError(f"{path} -> record missing id/label: {rec!r}")

        # Optional fields
        gr = GoldRecord(
            id=str(rid),
            repo=rec.get("repo"),
            pr_number=rec.get("pr_number"),
            commit_sha=rec.get("commit_sha"),
            dataset_name=dataset_name,
            subset=subset,
            label=label,
            label_confidence=rec.get("label_confidence"),
            label_source=rec.get("label_source"),
            harm_severity=rec.get("harm_severity"),
            is_hard_case=bool(rec.get("is_hard_case", False)),
            notes=rec.get("notes"),
            extra={
                k: v
                for k, v in rec.items()
                if k
                not in {
                    "id",
                    "repo",
                    "pr_number",
                    "commit_sha",
                    "subset",
                    "label",
                    "label_confidence",
                    "label_source",
                    "harm_severity",
                    "is_hard_case",
                    "notes",
                }
            },
        )
        records.append(gr)

    return records


# --- Evaluation core ---------------------------------------------------------


def current_timestamp() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def derive_run_id(
    dataset_names: List[str],
    config_name: str,
) -> str:
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    datasets_str = "+".join(sorted(set(dataset_names)))
    return f"{ts}_{datasets_str}_{config_name}"


def evaluate(
    datasets: List[Path],
    config_path: Path,
    model_name: str,
    model_version: str,
    git_sha: Optional[str],
    run_id: Optional[str],
    out_runs: Path,
    out_summary: Path,
) -> None:
    # Load config (if present)
    if config_path.is_file():
        with config_path.open("r", encoding="utf-8") as f:
            cfg = yaml.safe_load(f) or {}
    else:
        cfg = {}
    config_name = cfg.get("name") or config_path.stem

    # Load all datasets
    all_gold: List[GoldRecord] = []
    dataset_names: List[str] = []
    for ds_path in datasets:
        gold = load_gold_dataset(ds_path)
        all_gold.extend(gold)
        # Assume all records share same dataset_name
        if gold:
            dataset_names.append(gold[0].dataset_name)

    if not all_gold:
        raise SystemExit("No records loaded; check dataset paths or contents.")

    # Derive run_id if not provided
    if run_id is None:
        run_id = derive_run_id(dataset_names, config_name)

    # Prepare run output dirs
    out_runs.parent.mkdir(parents=True, exist_ok=True)
    out_summary.parent.mkdir(parents=True, exist_ok=True)

    # Generate decisions
    decision_logs: List[DecisionLogEntry] = []
    for rec in all_gold:
        result = run_mergeproof_core(rec, cfg)

        pred = result.get("decision")
        score = result.get("score")

        if pred not in {"MERGE", "BLOCK"}:
            raise ValueError(
                f"run_mergeproof_core returned invalid decision={pred!r} for id={rec.id}"
            )

        is_correct = (pred == rec.label)
        # Harmful = we MERGE when ground truth says BLOCK
        is_harmful = bool(pred == "MERGE" and rec.label == "BLOCK")

        log_entry = DecisionLogEntry(
            schema_version="mergeproof-decision/v1",
            run_id=run_id,
            id=rec.id,
            dataset_name=rec.dataset_name,
            subset=rec.subset,
            ground_truth=rec.label,
            prediction=pred,
            score=score,
            decision_type="merge",
            is_correct=is_correct,
            is_harmful=is_harmful,
            harm_severity=rec.harm_severity,
            is_hard_case=rec.is_hard_case,
            model_name=model_name,
            model_version=model_version,
            git_sha=git_sha,
            config_name=config_name,
            config_path=str(config_path),
            timestamp=current_timestamp(),
        )
        decision_logs.append(log_entry)

    # Write NDJSON decisions
    with out_runs.open("w", encoding="utf-8") as f:
        for entry in decision_logs:
            f.write(entry.to_json())
            f.write("\n")

    # Convert decision logs into plain dicts for metric computation
    decisions_for_metrics: List[Dict[str, Any]] = [
        {
            "ground_truth": d.ground_truth,
            "prediction": d.prediction,
            "subset": d.subset,
        }
        for d in decision_logs
    ]

    # Global metrics
    global_metrics = mergeproof_stats.compute_binary_metrics(decisions_for_metrics)
    stage, tier, reasons = mergeproof_stats.decide_stage_and_tier(global_metrics)

    # Per-subset metrics
    subsets = sorted({d["subset"] for d in decisions_for_metrics})
    subset_metrics: Dict[str, Dict[str, Any]] = {}
    for subset in subsets:
        subset_decisions = [d for d in decisions_for_metrics if d["subset"] == subset]
        m = mergeproof_stats.compute_binary_metrics(subset_decisions)
        subset_metrics[subset] = mergeproof_stats.serialize_metrics(m)

    # Serialize metrics for JSON
    global_metrics_json = mergeproof_stats.serialize_metrics(global_metrics)

    # Compose summary
    n_total = global_metrics["accuracy"].n
    summary = {
        "schema_version": "mergeproof-eval-run/v1",
        "run_id": run_id,
        "created_at": current_timestamp(),
        "model": {
            "name": model_name,
            "version": model_version,
            "git_sha": git_sha,
        },
        "config": {
            "name": config_name,
            "path": str(config_path),
        },
        "datasets": {
            "names": sorted(set(dataset_names)),
            "n": n_total,
            "by_subset": {
                subset: {
                    "n": subset_metrics[subset]["accuracy"]["n"],
                }
                for subset in subsets
            },
        },
        "metrics": {
            "global": global_metrics_json,
            "by_subset": subset_metrics,
        },
        "kio": {
            "stage": stage,
            "tier": tier,
            "reasons": reasons,
        },
    }

    # Write summary JSON
    with out_summary.open("w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, sort_keys=True)

    print(f"[mergeproof_eval] run_id={run_id}")
    print(f"[mergeproof_eval] decisions written to: {out_runs}")
    print(f"[mergeproof_eval] summary written to:   {out_summary}")
    print(f"[mergeproof_eval] stage={stage} tier={tier} n={n_total}")
    if reasons:
        print("[mergeproof_eval] reasons:")
        for r in reasons:
            print(f"  - {r}")


# --- CLI ---------------------------------------------------------------------


def parse_args(argv: List[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Offline evaluation harness for MergeProof decisions."
    )
    p.add_argument(
        "--dataset",
        "-d",
        action="append",
        required=True,
        help="Path to a gold dataset YAML file (can be repeated).",
    )
    p.add_argument(
        "--config",
        "-c",
        required=True,
        help="Path to experiment config YAML (can be minimal).",
    )
    p.add_argument(
        "--model-name",
        default="mergeproof-core",
        help="Logical model name to log in summary.",
    )
    p.add_argument(
        "--model-version",
        default="0.0.0",
        help="Model / heuristic version string (e.g., 0.1.0 or git tag).",
    )
    p.add_argument(
        "--git-sha",
        default=None,
        help="Git commit SHA for this run (optional but strongly recommended).",
    )
    p.add_argument(
        "--run-id",
        default=None,
        help="Optional explicit run_id; if omitted, derived from timestamp + dataset + config.",
    )
    p.add_argument(
        "--runs-out",
        default="DevAge/mergeproof_evals/runs/latest.ndjson",
        help="Output NDJSON file for per-decision logs.",
    )
    p.add_argument(
        "--summary-out",
        default="DevAge/mergeproof_evals/summaries/latest.json",
        help="Output JSON file for run summary.",
    )
    return p.parse_args(argv)


def main(argv: List[str]) -> None:
    args = parse_args(argv)

    dataset_paths = [Path(p) for p in args.dataset]
    config_path = Path(args.config)
    out_runs = Path(args.runs_out)
    out_summary = Path(args.summary_out)

    evaluate(
        datasets=dataset_paths,
        config_path=config_path,
        model_name=args.model_name,
        model_version=args.model_version,
        git_sha=args.git_sha,
        run_id=args.run_id,
        out_runs=out_runs,
        out_summary=out_summary,
    )


if __name__ == "__main__":
    main(sys.argv[1:])
