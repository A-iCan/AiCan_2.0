#!/usr/bin/env python3
"""
Auto-Merge Safe Log Analyzer

Analyzes audit logs from the auto-merge-safe workflow to provide insights and metrics.

Usage:
    python3 scripts/analyze_auto_merge_logs.py
    python3 scripts/analyze_auto_merge_logs.py --log-dir .github/workflow-logs
    python3 scripts/analyze_auto_merge_logs.py --json-only
    python3 scripts/analyze_auto_merge_logs.py --summary
"""

import os
import sys
import json
import argparse
from pathlib import Path
from typing import List, Dict, Any, Tuple
from datetime import datetime
from collections import defaultdict


def find_log_files(log_dir: str) -> Tuple[List[Path], List[Path]]:
    """Find all log and JSON files in the directory"""
    log_path = Path(log_dir)
    if not log_path.exists():
        return [], []
    
    log_files = sorted(log_path.glob("auto-merge-*.log"))
    json_files = sorted(log_path.glob("auto-merge-*.json"))
    return log_files, json_files


def parse_json_result(json_file: Path) -> Dict[str, Any]:
    """Parse a JSON result file"""
    try:
        with open(json_file, 'r') as f:
            return json.load(f)
    except Exception as e:
        print(f"⚠️  Failed to parse {json_file}: {e}", file=sys.stderr)
        return {}


def analyze_results(json_files: List[Path]) -> Dict[str, Any]:
    """Analyze all JSON result files and compute metrics"""
    if not json_files:
        return {"total_runs": 0}
    
    total_runs = len(json_files)
    total_prs_evaluated = 0
    total_eligible = 0
    total_merged = 0
    dry_runs = 0
    live_runs = 0
    
    rejection_reasons = defaultdict(int)
    merged_prs = []
    actors = defaultdict(int)
    
    for json_file in json_files:
        result = parse_json_result(json_file)
        if not result:
            continue
        
        total_prs_evaluated += result.get("total_prs", 0)
        total_eligible += result.get("eligible_count", 0)
        total_merged += result.get("merged_count", 0)
        
        if result.get("dry_run", True):
            dry_runs += 1
        else:
            live_runs += 1
        
        actor = result.get("actor", "unknown")
        actors[actor] += 1
        
        # Analyze individual PR results
        for pr_result in result.get("results", []):
            if not pr_result.get("eligible", False):
                # Track rejection reasons
                reasons = pr_result.get("reasons", ["Unknown"])
                for reason in reasons:
                    rejection_reasons[reason] += 1
            elif pr_result.get("action") == "MERGED":
                merged_prs.append({
                    "pr_number": pr_result.get("pr_number"),
                    "title": pr_result.get("title"),
                    "timestamp": result.get("timestamp"),
                    "run_id": result.get("run_id")
                })
    
    return {
        "total_runs": total_runs,
        "total_prs_evaluated": total_prs_evaluated,
        "total_eligible": total_eligible,
        "total_merged": total_merged,
        "dry_runs": dry_runs,
        "live_runs": live_runs,
        "actors": dict(actors),
        "rejection_reasons": dict(rejection_reasons),
        "merged_prs": merged_prs,
        "eligibility_rate": (total_eligible / total_prs_evaluated * 100) if total_prs_evaluated > 0 else 0,
        "merge_success_rate": (total_merged / total_eligible * 100) if total_eligible > 0 else 0,
    }


def print_summary(analysis: Dict[str, Any]):
    """Print human-readable summary"""
    print("=" * 70)
    print("Auto-Merge Safe Workflow - Analytics Summary")
    print("=" * 70)
    print()
    
    print(f"📊 Overall Metrics")
    print(f"   Total workflow runs:    {analysis['total_runs']}")
    print(f"   Dry runs:               {analysis['dry_runs']}")
    print(f"   Live runs:              {analysis['live_runs']}")
    print(f"   PRs evaluated:          {analysis['total_prs_evaluated']}")
    print(f"   PRs eligible:           {analysis['total_eligible']}")
    print(f"   PRs merged:             {analysis['total_merged']}")
    print(f"   Eligibility rate:       {analysis['eligibility_rate']:.1f}%")
    if analysis['total_eligible'] > 0:
        print(f"   Merge success rate:     {analysis['merge_success_rate']:.1f}%")
    print()
    
    if analysis['actors']:
        print(f"👤 Actors (who triggered runs)")
        for actor, count in sorted(analysis['actors'].items(), key=lambda x: x[1], reverse=True):
            print(f"   {actor}: {count} run(s)")
        print()
    
    if analysis['rejection_reasons']:
        print(f"🚫 Top Rejection Reasons")
        for reason, count in sorted(analysis['rejection_reasons'].items(), key=lambda x: x[1], reverse=True)[:10]:
            print(f"   {count:3d}x - {reason}")
        print()
    
    if analysis['merged_prs']:
        print(f"✅ Successfully Merged PRs ({len(analysis['merged_prs'])})")
        for pr in analysis['merged_prs'][-10:]:  # Last 10
            timestamp = pr.get('timestamp', 'unknown')
            print(f"   PR #{pr['pr_number']}: {pr['title'][:60]}")
            print(f"       Merged: {timestamp} (run {pr['run_id']})")
        print()


def print_json_summary(analysis: Dict[str, Any]):
    """Print JSON summary"""
    print(json.dumps(analysis, indent=2))


def main():
    parser = argparse.ArgumentParser(
        description="Analyze auto-merge-safe workflow audit logs"
    )
    parser.add_argument(
        "--log-dir",
        default=".github/workflow-logs",
        help="Directory containing log files (default: .github/workflow-logs)"
    )
    parser.add_argument(
        "--json-only",
        action="store_true",
        help="Only output JSON (machine-readable)"
    )
    parser.add_argument(
        "--summary",
        action="store_true",
        help="Show summary only (default: True)"
    )
    
    args = parser.parse_args()
    
    # Find log files
    log_files, json_files = find_log_files(args.log_dir)
    
    if not json_files:
        print(f"ℹ️  No auto-merge log files found in {args.log_dir}", file=sys.stderr)
        print(f"   Run the auto-merge-safe workflow to generate logs.", file=sys.stderr)
        return 0
    
    # Analyze
    analysis = analyze_results(json_files)
    
    # Output
    if args.json_only:
        print_json_summary(analysis)
    else:
        print_summary(analysis)
        print(f"📁 Log directory: {args.log_dir}")
        print(f"   Log files: {len(log_files)}")
        print(f"   JSON files: {len(json_files)}")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
