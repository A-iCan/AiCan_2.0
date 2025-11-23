#!/usr/bin/env python3
"""
Aggregate MergeProof trials across subjects into a research dataset.

This script reads audit_runs.jsonl and aggregates summary.json files
into a unified dataset for research and marketing purposes.

Usage:
    python DevAge/mergeproof_notebook/aggregate_trials.py
"""

import csv
import json
import sys
from pathlib import Path

# Add scripts directory to path for imports
scripts_dir = Path(__file__).parent.parent.parent / "scripts"
if str(scripts_dir) not in sys.path:
    sys.path.insert(0, str(scripts_dir))

# Paths relative to workspace root
WORKSPACE_ROOT = Path(__file__).parent.parent.parent
EXPERIMENTS_DIR = WORKSPACE_ROOT / "DevAge" / "mergeproof_notebook" / "experiments"
RUNS_LOG = EXPERIMENTS_DIR / "audit_runs.jsonl"
OUT_JSON = EXPERIMENTS_DIR / "aggregate_trials.json"
OUT_CSV = EXPERIMENTS_DIR / "aggregate_trials.csv"


def main() -> None:
    """Aggregate trials from audit_runs.jsonl into a unified dataset."""
    rows: list[dict] = []

    if not RUNS_LOG.exists():
        print(f"No runs log found at {RUNS_LOG}", file=sys.stderr)
        return

    print(f"[Aggregator] Reading audit runs from {RUNS_LOG}...")
    
    with RUNS_LOG.open() as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            
            try:
                run = json.loads(line)
            except json.JSONDecodeError as e:
                print(f"Warning: Skipping invalid JSON on line {line_num}: {e}", file=sys.stderr)
                continue

            summary_path_str = run.get("summary_path")
            if summary_path_str:
                # Resolve path relative to workspace root
                if Path(summary_path_str).is_absolute():
                    summary_path = Path(summary_path_str)
                else:
                    summary_path = WORKSPACE_ROOT / summary_path_str
            else:
                # If summary_path is not recorded, skip
                print(f"Warning: No summary_path in run record on line {line_num}, skipping", file=sys.stderr)
                continue

            if not summary_path.is_file():
                print(f"Warning: Summary file not found: {summary_path}, skipping", file=sys.stderr)
                continue

            try:
                with summary_path.open("r", encoding="utf-8") as sf:
                    summary = json.load(sf)
            except Exception as e:
                print(f"Warning: Failed to load summary from {summary_path}: {e}, skipping", file=sys.stderr)
                continue

            metrics = summary.get("metrics", {})
            findings = summary.get("findings", [])

            row = {
                "subject_id": summary.get("subject_id", run.get("repo_slug", "UNKNOWN")),
                "repo_url": summary.get("repo_url"),
                "branch": summary.get("branch"),
                "audit_date": summary.get("audit_date"),
                "verdict": summary.get("verdict"),
                "risk_score": summary.get("risk_score"),
                "num_tests": metrics.get("num_tests"),
                "num_failures": metrics.get("num_failures"),
                "num_findings": len(findings) if isinstance(findings, list) else None,
                "client_commit": summary.get("client_commit"),
                "engine_commit": summary.get("engine_commit", run.get("engine_commit")),
                "engine_version": summary.get("engine_version", run.get("engine_version")),
            }

            rows.append(row)

    print(f"[Aggregator] Aggregated {len(rows)} trial(s)")

    if not rows:
        print("No trials to aggregate", file=sys.stderr)
        return

    # Write JSON output
    print(f"[Aggregator] Writing JSON to {OUT_JSON}...")
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    with OUT_JSON.open("w", encoding="utf-8") as f:
        json.dump(rows, f, indent=2, ensure_ascii=False)

    # Write CSV output
    print(f"[Aggregator] Writing CSV to {OUT_CSV}...")
    if rows:
        fieldnames = list(rows[0].keys())
        with OUT_CSV.open("w", newline="", encoding="utf-8") as f_csv:
            writer = csv.DictWriter(f_csv, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)

    print(f"\n✅ Aggregation complete!")
    print(f"   Trials: {len(rows)}")
    print(f"   JSON: {OUT_JSON}")
    print(f"   CSV: {OUT_CSV}")


if __name__ == "__main__":
    main()

