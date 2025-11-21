#!/usr/bin/env python3
"""
Append Science Notebook Entry (JSONL Writer)

Purpose:
    Append a JSONL entry to the science notebook path defined in PROJECTS.yaml.
    Aligns with EXPERIMENTS_MERGEPROOF.yaml for EV/hour calculation.

Design:
    - Reads PROJECTS.yaml to find science_notebook path for project_id
    - Computes EV/hour from experiment parameters
    - Appends structured JSONL entry with baseline/after metrics
    - Creates directory if missing (non-fatal)

Dependencies:
    pip install pyyaml

Usage:
    python scripts/append_science_notebook.py \
        --project-id P001_MERGEPROOF \
        --experiment-id HN_SHOW_MERGEPROOF \
        --repo org/repo \
        --url https://example.com \
        --baseline-json DevAge/mergeproof_evals/repo/baseline.json \
        --after-json DevAge/mergeproof_evals/repo/after.json \
        --time-hours 3.5
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

import yaml  # type: ignore

ROOT = Path(__file__).resolve().parents[1]
PROJECTS_PATH = ROOT / "DevAge" / "monetization" / "PROJECTS.yaml"
EXPERIMENTS_PATH = ROOT / "DevAge" / "monetization" / "EXPERIMENTS_MERGEPROOF.yaml"


def load_projects() -> Dict[str, Any]:
    """Load PROJECTS.yaml and return parsed data."""
    if not PROJECTS_PATH.exists():
        raise SystemExit(f"PROJECTS.yaml not found: {PROJECTS_PATH}")
    
    with open(PROJECTS_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_experiments() -> Dict[str, Any]:
    """Load EXPERIMENTS_MERGEPROOF.yaml and return parsed data."""
    if not EXPERIMENTS_PATH.exists():
        raise SystemExit(f"EXPERIMENTS_MERGEPROOF.yaml not found: {EXPERIMENTS_PATH}")
    
    with open(EXPERIMENTS_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def find_project(projects_data: Dict[str, Any], project_id: str) -> Optional[Dict[str, Any]]:
    """Find project by ID in PROJECTS.yaml."""
    projects = projects_data.get("projects", [])
    for project in projects:
        if project.get("id") == project_id:
            return project
    return None


def find_experiment(experiments_data: Dict[str, Any], experiment_id: str) -> Optional[Dict[str, Any]]:
    """Find experiment by ID in EXPERIMENTS_MERGEPROOF.yaml."""
    experiments = experiments_data.get("experiments", [])
    for exp in experiments:
        if exp.get("id") == experiment_id:
            return exp
        # Check aliases
        aliases = exp.get("aliases", [])
        if experiment_id in aliases:
            return exp
    return None


def compute_ev_per_hour(experiment: Dict[str, Any], time_hours: float) -> float:
    """
    Compute EV per hour from experiment parameters.
    
    Prefers pre-calculated baseline_ev_per_hour if available.
    Falls back to manual calculation: EV = (expected_leads * prob_lead_to_call * prob_call_to_deal * avg_deal_revenue) / time_cost_hours
    """
    # Use pre-calculated if available (from EXPERIMENTS_MERGEPROOF.yaml)
    baseline_ev = experiment.get("baseline_ev_per_hour")
    if baseline_ev is not None and isinstance(baseline_ev, (int, float)):
        return float(baseline_ev)
    
    # Fallback to manual calculation
    expected_leads = float(experiment.get("expected_leads", 0))
    prob_lead_to_call = float(experiment.get("prob_lead_to_call", 0))
    prob_call_to_deal = float(experiment.get("prob_call_to_deal", 0))
    avg_deal_revenue = float(experiment.get("avg_deal_revenue", 0))
    time_cost_hours = float(experiment.get("time_cost_hours", 1.0))
    
    if time_cost_hours <= 0:
        return 0.0
    
    ev = (expected_leads * prob_lead_to_call * prob_call_to_deal * avg_deal_revenue) / time_cost_hours
    return ev


def compute_nnp(baseline: Dict[str, Any], after: Dict[str, Any]) -> float:
    """
    Compute NNP (Net New Positive) score from baseline vs after metrics.
    
    Simple heuristic: (after_score - baseline_score) / max(baseline_score, 0.01)
    Uses performance score as primary metric.
    """
    baseline_perf = float(baseline.get("performance", {}).get("score", 0))
    after_perf = float(after.get("performance", {}).get("score", 0))
    
    if baseline_perf <= 0:
        baseline_perf = 0.01  # Avoid division by zero
    
    nnp = (after_perf - baseline_perf) / baseline_perf
    return max(-1.0, min(1.0, nnp))  # Clamp to [-1, 1]


def adapt_audit_wrapper_format(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Convert audit_wrapper.py output format to append_science_notebook.py expected format.
    
    Input: { "scores": { "performance": 61, "accessibility": 78, ... } }
    Output: { "performance": { "score": 0.61 }, "accessibility": { "score": 0.78 }, ... }
    """
    if "scores" in data:
        # audit_wrapper.py format: flat scores dict with 0-100 scale
        scores = data["scores"]
        return {
            category: {"score": float(score) / 100.0}  # Normalize 0-100 to 0-1
            for category, score in scores.items()
            if isinstance(score, (int, float)) and score is not None
        }
    elif "performance" in data and isinstance(data.get("performance"), dict):
        # Already in expected format: nested structure with 0-1 scale
        return data
    else:
        raise ValueError(f"Unknown metrics format: {list(data.keys())}")


def load_metrics_json(path: Path) -> Dict[str, Any]:
    """
    Load metrics JSON from baseline/after audit file and adapt to expected format.
    
    Handles both audit_wrapper.py format and already-adapted format.
    """
    if not path.exists():
        raise SystemExit(f"Metrics file not found: {path}")
    
    with open(path, "r", encoding="utf-8") as f:
        raw_data = json.load(f)
    
    # Adapt format if needed (audit_wrapper.py → expected format)
    try:
        adapted = adapt_audit_wrapper_format(raw_data)
    except ValueError as e:
        raise SystemExit(f"Failed to adapt metrics format from {path}: {e}")
    
    # Validate structure
    if "performance" not in adapted:
        raise SystemExit(f"Metrics file missing 'performance' key: {path}")
    
    return adapted


def append_notebook_entry(
    notebook_path: Path,
    project_id: str,
    experiment_id: str,
    repo: str,
    url: str,
    baseline: Dict[str, Any],
    after: Dict[str, Any],
    time_hours: float,
    experiment: Optional[Dict[str, Any]] = None,
) -> None:
    """
    Append a JSONL entry to the science notebook.
    
    Schema:
    {
        "ts": "2025-11-19T14:32:05Z",
        "project_id": "P001_MERGEPROOF",
        "experiment_id": "HN_SHOW_MERGEPROOF",
        "repo": "org/repo",
        "url": "https://example.com",
        "baseline": { "performance": {...}, "accessibility": {...}, ... },
        "after": { "performance": {...}, "accessibility": {...}, ... },
        "time_hours": 3.5,
        "ev_per_hour": 220.0,
        "nnp": 0.72
    }
    """
    # Compute EV/hour if experiment data available
    ev_per_hour = 0.0
    if experiment:
        ev_per_hour = compute_ev_per_hour(experiment, time_hours)
    
    # Compute NNP
    nnp = compute_nnp(baseline, after)
    
    # Build entry
    entry = {
        "ts": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "project_id": project_id,
        "experiment_id": experiment_id,
        "repo": repo,
        "url": url,
        "baseline": baseline,
        "after": after,
        "time_hours": time_hours,
        "ev_per_hour": ev_per_hour,
        "nnp": nnp,
    }
    
    # Ensure directory exists
    notebook_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Append to JSONL file
    with open(notebook_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    
    print(f"✅ Appended entry to {notebook_path}")
    print(f"   Project: {project_id}")
    print(f"   Experiment: {experiment_id}")
    print(f"   EV/hour: ${ev_per_hour:.2f}")
    print(f"   NNP: {nnp:.3f}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Append JSONL entry to science notebook from PROJECTS.yaml"
    )
    parser.add_argument("--project-id", required=True, help="Project ID (e.g., P001_MERGEPROOF)")
    parser.add_argument("--experiment-id", required=True, help="Experiment ID from EXPERIMENTS_MERGEPROOF.yaml")
    parser.add_argument("--repo", required=True, help="Repository identifier (e.g., org/repo)")
    parser.add_argument("--url", required=True, help="Target URL that was audited")
    parser.add_argument("--baseline-json", required=True, type=Path, help="Path to baseline metrics JSON")
    parser.add_argument("--after-json", required=True, type=Path, help="Path to after metrics JSON")
    parser.add_argument("--time-hours", type=float, required=True, help="Time spent in hours")
    
    args = parser.parse_args()
    
    # Load configs
    projects_data = load_projects()
    experiments_data = load_experiments()
    
    # Find project
    project = find_project(projects_data, args.project_id)
    if not project:
        print(f"❌ Project '{args.project_id}' not found in PROJECTS.yaml", file=sys.stderr)
        return 1
    
    # Get science notebook path
    notebook_path_str = project.get("science_notebook")
    if not notebook_path_str:
        print(f"❌ Project '{args.project_id}' has no 'science_notebook' path", file=sys.stderr)
        return 1
    
    notebook_path = ROOT / notebook_path_str
    
    # Find experiment (optional, for EV calculation)
    experiment = find_experiment(experiments_data, args.experiment_id)
    if not experiment:
        print(f"⚠️  Experiment '{args.experiment_id}' not found in EXPERIMENTS_MERGEPROOF.yaml", file=sys.stderr)
        print(f"   Continuing without EV/hour calculation", file=sys.stderr)
    
    # Load metrics
    baseline = load_metrics_json(args.baseline_json)
    after = load_metrics_json(args.after_json)
    
    # Append entry
    append_notebook_entry(
        notebook_path=notebook_path,
        project_id=args.project_id,
        experiment_id=args.experiment_id,
        repo=args.repo,
        url=args.url,
        baseline=baseline,
        after=after,
        time_hours=args.time_hours,
        experiment=experiment,
    )
    
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

