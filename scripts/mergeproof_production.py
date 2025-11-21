#!/usr/bin/env python3
"""
MergeProof Production CLI - Single entrypoint for customer engagements.

Reads project + experiment config, runs baseline/after audits,
calls append_science_notebook.py, and writes a human-readable report.

Usage:
    python -m scripts.mergeproof_production \
        --project-id P001_MERGEPROOF \
        --experiment-id HN_SHOW_MERGEPROOF \
        --url https://customer.com \
        --repo-name customer_repo \
        --time-hours 3.5

This script orchestrates the entire MergeProof production workflow:
1. Validates project and experiment configs
2. Runs baseline audit (via audit_wrapper.py)
3. (Pauses for manual fixes - prints instructions)
4. Runs after audit (via audit_wrapper.py)
5. Validates claims (via validate_mergeproof_claims.py)
6. Appends to science notebook (via append_science_notebook.py)
7. Generates customer-facing report (MERGEPROOF_AUDIT_REPORT.md)
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, Optional

import yaml

BASE_DIR = Path(__file__).resolve().parent.parent
PROJECTS_PATH = BASE_DIR / "DevAge" / "monetization" / "PROJECTS.yaml"
EXPERIMENTS_PATH = BASE_DIR / "DevAge" / "monetization" / "EXPERIMENTS_MERGEPROOF.yaml"
EVAL_DIR = BASE_DIR / "DevAge" / "mergeproof_evals"


def load_projects() -> Dict[str, Any]:
    """Load PROJECTS.yaml."""
    if not PROJECTS_PATH.exists():
        raise FileNotFoundError(f"PROJECTS.yaml not found: {PROJECTS_PATH}")
    with open(PROJECTS_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_experiments() -> Dict[str, Any]:
    """Load EXPERIMENTS_MERGEPROOF.yaml."""
    if not EXPERIMENTS_PATH.exists():
        raise FileNotFoundError(f"EXPERIMENTS_MERGEPROOF.yaml not found: {EXPERIMENTS_PATH}")
    with open(EXPERIMENTS_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def find_project(projects_data: Dict[str, Any], project_id: str) -> Optional[Dict[str, Any]]:
    """Find project by ID."""
    projects = projects_data.get("projects", [])
    for project in projects:
        if project.get("id") == project_id:
            return project
    return None


def find_experiment(experiments_data: Dict[str, Any], experiment_id: str) -> Optional[Dict[str, Any]]:
    """Find experiment by ID or alias."""
    experiments = experiments_data.get("experiments", [])
    for exp in experiments:
        if exp.get("id") == experiment_id:
            return exp
        # Check aliases
        aliases = exp.get("aliases", [])
        if experiment_id in aliases:
            return exp
    return None


def run_audit(url: str, repo_name: str, phase: str) -> Path:
    """Run audit via audit_wrapper.py and return path to output JSON."""
    output_path = EVAL_DIR / repo_name / f"{phase}.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        sys.executable,
        "scripts/audit_wrapper.py",
        "--url", url,
        "--repo-name", repo_name,
        "--phase", phase,
        "--out", str(output_path),
    ]

    print(f"[mergeproof_production] Running {phase} audit...")
    try:
        result = subprocess.run(
            cmd,
            check=True,
            capture_output=True,
            text=True,
        )
        print(result.stdout)
        return output_path
    except subprocess.CalledProcessError as e:
        print(f"[mergeproof_production] ❌ Audit failed: {e.stderr}", file=sys.stderr)
        raise


def validate_claims(baseline_json: Path, after_json: Path) -> bool:
    """Validate claims via validate_mergeproof_claims.py."""
    cmd = [
        sys.executable,
        "scripts/validate_mergeproof_claims.py",
        "--baseline-json", str(baseline_json),
        "--after-json", str(after_json),
        "--fail-on-any",  # Strict mode for production
    ]

    print(f"[mergeproof_production] Validating claims...")
    try:
        result = subprocess.run(
            cmd,
            check=True,
            capture_output=True,
            text=True,
        )
        print(result.stdout)
        return True
    except subprocess.CalledProcessError as e:
        print(f"[mergeproof_production] ⚠️  Claims validation failed: {e.stdout}", file=sys.stderr)
        print(f"[mergeproof_production] Continuing with notebook entry (claims noted as failed)")
        return False


def append_science_notebook(
    project_id: str,
    experiment_id: str,
    repo: str,
    url: str,
    baseline_json: Path,
    after_json: Path,
    time_hours: float,
) -> None:
    """Append to science notebook via append_science_notebook.py."""
    cmd = [
        sys.executable,
        "scripts/append_science_notebook.py",
        "--project-id", project_id,
        "--experiment-id", experiment_id,
        "--repo", repo,
        "--url", url,
        "--baseline-json", str(baseline_json),
        "--after-json", str(after_json),
        "--time-hours", str(time_hours),
    ]

    print(f"[mergeproof_production] Appending to science notebook...")
    try:
        result = subprocess.run(
            cmd,
            check=True,
            capture_output=True,
            text=True,
        )
        print(result.stdout)
    except subprocess.CalledProcessError as e:
        print(f"[mergeproof_production] ❌ Notebook append failed: {e.stderr}", file=sys.stderr)
        raise


def generate_report(
    repo_name: str,
    url: str,
    baseline_json: Path,
    after_json: Path,
    claims_passed: bool,
    output_path: Path,
) -> None:
    """Generate a simple customer-facing report."""
    with open(baseline_json, "r") as f:
        baseline_data = json.load(f)
    with open(after_json, "r") as f:
        after_data = json.load(f)

    baseline_metrics = baseline_data.get("metrics", {})
    after_metrics = after_data.get("metrics", {})

    report_lines = [
        "# MergeProof Audit Report",
        "",
        f"**Repository:** {repo_name}",
        f"**URL:** {url}",
        f"**Baseline Audit:** {baseline_data.get('timestamp', 'N/A')}",
        f"**After Audit:** {after_data.get('timestamp', 'N/A')}",
        "",
        "## Metrics Summary",
        "",
        "| Metric | Baseline | After | Delta |",
        "|--------|----------|-------|-------|",
    ]

    # Category scores
    categories = ["performance", "accessibility", "best_practices", "seo"]
    for cat in categories:
        baseline_val = baseline_metrics.get(cat, 0)
        after_val = after_metrics.get(cat, 0)
        delta = after_val - baseline_val
        delta_str = f"{delta:+.3f}" if delta != 0 else "0.000"
        report_lines.append(f"| {cat.replace('_', ' ').title()} | {baseline_val:.3f} | {after_val:.3f} | {delta_str} |")

    # Web vitals
    if "lcp_ms" in baseline_metrics or "lcp_ms" in after_metrics:
        baseline_lcp = baseline_metrics.get("lcp_ms", 0)
        after_lcp = after_metrics.get("lcp_ms", 0)
        delta_lcp = after_lcp - baseline_lcp
        report_lines.append(f"| LCP (ms) | {baseline_lcp:.0f} | {after_lcp:.0f} | {delta_lcp:+.0f} |")

    if "cls" in baseline_metrics or "cls" in after_metrics:
        baseline_cls = baseline_metrics.get("cls", 0)
        after_cls = after_metrics.get("cls", 0)
        delta_cls = after_cls - baseline_cls
        report_lines.append(f"| CLS | {baseline_cls:.3f} | {after_cls:.3f} | {delta_cls:+.3f} |")

    report_lines.extend([
        "",
        "## Claims Validation",
        "",
        f"**Status:** {'✅ All claims passed' if claims_passed else '⚠️  Some claims failed'}",
        "",
        "---",
        "",
        f"*Generated by MergeProof Production CLI*",
    ])

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(report_lines))

    print(f"[mergeproof_production] ✅ Generated report: {output_path}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="MergeProof Production CLI - Orchestrate customer engagement workflow"
    )
    parser.add_argument("--project-id", required=True, help="Project ID (e.g., P001_MERGEPROOF)")
    parser.add_argument("--experiment-id", required=True, help="Experiment ID from EXPERIMENTS_MERGEPROOF.yaml")
    parser.add_argument("--url", required=True, help="Target URL to audit")
    parser.add_argument("--repo-name", required=True, help="Repository/customer identifier")
    parser.add_argument("--time-hours", type=float, required=True, help="Time spent in hours")
    parser.add_argument(
        "--skip-baseline",
        action="store_true",
        help="Skip baseline audit (use existing baseline.json)",
    )
    parser.add_argument(
        "--skip-after",
        action="store_true",
        help="Skip after audit (use existing after.json)",
    )
    args = parser.parse_args()

    print("=== MergeProof Production CLI ===")
    print()

    # Step 1: Load and validate configs
    try:
        projects_data = load_projects()
        experiments_data = load_experiments()
    except FileNotFoundError as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        return 1

    project = find_project(projects_data, args.project_id)
    if not project:
        print(f"❌ Project '{args.project_id}' not found in PROJECTS.yaml", file=sys.stderr)
        return 1

    experiment = find_experiment(experiments_data, args.experiment_id)
    if not experiment:
        print(f"❌ Experiment '{args.experiment_id}' not found in EXPERIMENTS_MERGEPROOF.yaml", file=sys.stderr)
        return 1

    print(f"✅ Project: {args.project_id} ({project.get('name', 'N/A')})")
    print(f"✅ Experiment: {args.experiment_id}")
    print()

    # Step 2: Run baseline audit
    baseline_json = EVAL_DIR / args.repo_name / "baseline.json"
    if not args.skip_baseline:
        try:
            baseline_json = run_audit(args.url, args.repo_name, "baseline")
        except Exception as e:
            print(f"❌ Baseline audit failed: {e}", file=sys.stderr)
            return 1
    else:
        if not baseline_json.exists():
            print(f"❌ Baseline JSON not found: {baseline_json}", file=sys.stderr)
            return 1
        print(f"[mergeproof_production] Using existing baseline: {baseline_json}")

    print()
    print("=== MANUAL FIXES PHASE ===")
    print("Please apply MergeProof recommendations to the target site.")
    print("When ready, run this script again with --skip-baseline to run the after audit.")
    print()
    input("Press Enter when fixes are complete and ready for after audit...")
    print()

    # Step 3: Run after audit
    after_json = EVAL_DIR / args.repo_name / "after.json"
    if not args.skip_after:
        try:
            after_json = run_audit(args.url, args.repo_name, "after")
        except Exception as e:
            print(f"❌ After audit failed: {e}", file=sys.stderr)
            return 1
    else:
        if not after_json.exists():
            print(f"❌ After JSON not found: {after_json}", file=sys.stderr)
            return 1
        print(f"[mergeproof_production] Using existing after: {after_json}")

    # Step 4: Validate claims
    claims_passed = validate_claims(baseline_json, after_json)
    print()

    # Step 5: Append to science notebook
    try:
        append_science_notebook(
            args.project_id,
            args.experiment_id,
            args.repo_name,
            args.url,
            baseline_json,
            after_json,
            args.time_hours,
        )
    except Exception as e:
        print(f"❌ Notebook append failed: {e}", file=sys.stderr)
        return 1
    print()

    # Step 6: Generate report
    report_path = EVAL_DIR / args.repo_name / "MERGEPROOF_AUDIT_REPORT.md"
    generate_report(
        args.repo_name,
        args.url,
        baseline_json,
        after_json,
        claims_passed,
        report_path,
    )

    print()
    print("=== MergeProof Production Workflow Complete ===")
    print(f"✅ Baseline audit: {baseline_json}")
    print(f"✅ After audit: {after_json}")
    print(f"✅ Claims validation: {'PASSED' if claims_passed else 'FAILED'}")
    print(f"✅ Science notebook: Entry appended")
    print(f"✅ Customer report: {report_path}")
    print()
    print("Next steps:")
    print(f"  1. Review report: {report_path}")
    print(f"  2. Share with customer (if appropriate)")
    print(f"  3. Use science notebook entry for future case studies")

    return 0


if __name__ == "__main__":
    sys.exit(main())

