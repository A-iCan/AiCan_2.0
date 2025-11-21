#!/usr/bin/env python3
"""
MergeProof Case Study Metrics Calculator

Purpose: Compute metrics for A-iCan/AiCan_2.0 internal case study (H1-H4).

Usage:
    python3 scripts/mergeproof_case_study_metrics.py \
        --baseline-start 2025-10-21 \
        --baseline-end 2025-11-20 \
        --treatment-start 2025-11-21 \
        --treatment-end 2025-12-21 \
        --output-json DevAge/mergeproof_evals/aican_case_study/metrics_report.json

Output: Metrics report JSON and markdown summary for H1-H4 hypotheses.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    import yaml
except ImportError:
    yaml = None

BASE_DIR = Path(__file__).resolve().parent.parent
BUS_EVENTS_FILE = BASE_DIR / "bus" / "events.jsonl"
MONETIZATION_LOG_DIR = BASE_DIR / "DevAge" / "monetization"


def parse_date(date_str: str) -> datetime:
    """Parse date string in YYYY-MM-DD format."""
    return datetime.strptime(date_str, "%Y-%m-%d")


def load_bus_events(start_date: datetime, end_date: datetime) -> List[Dict[str, Any]]:
    """Load bus events within date range."""
    events = []
    if not BUS_EVENTS_FILE.exists():
        return events
    
    with open(BUS_EVENTS_FILE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                event = json.loads(line)
                ts_str = event.get("ts", "")
                if not ts_str:
                    continue
                # Parse ISO8601 timestamp
                ts = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
                if start_date <= ts <= end_date:
                    events.append(event)
            except (json.JSONDecodeError, ValueError):
                continue
    
    return events


def load_monetization_logs(start_date: datetime, end_date: datetime) -> List[Dict[str, Any]]:
    """Load monetization logs within date range."""
    logs = []
    if not MONETIZATION_LOG_DIR.exists():
        return logs
    
    # Find all monetization log CSV files
    log_files = sorted(MONETIZATION_LOG_DIR.glob("monetization_log_*.csv"))
    
    for log_file in log_files:
        try:
            # Parse date from filename: monetization_log_YYYYMMDD.csv
            date_str = log_file.stem.replace("monetization_log_", "")
            file_date = datetime.strptime(date_str, "%Y%m%d")
            if start_date.date() <= file_date.date() <= end_date.date():
                # Read CSV (simplified - assume header exists)
                import csv
                with open(log_file, "r", encoding="utf-8") as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        logs.append(row)
        except (ValueError, Exception):
            continue
    
    return logs


def compute_h1_ci_quality_metrics(events: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    H1: CI Quality Hypothesis
    
    Measures: post-merge CI regressions, hotfix PRs, revert rate
    """
    mergeproof_evals = [e for e in events if e.get("event_type") == "MERGEPROOF_EVAL"]
    ci_regressions = [e for e in events if e.get("event_type") == "CI_REGRESSION"]
    
    # Count PRs with MergeProof eval
    prs_evaluated = len(mergeproof_evals)
    
    # Count regressions
    regressions = len(ci_regressions)
    
    # Compute regression rate
    regression_rate = regressions / prs_evaluated if prs_evaluated > 0 else 0.0
    
    # Count hotfix PRs (regressions with hotfix_pr_number)
    hotfixes = sum(1 for r in ci_regressions if r.get("payload", {}).get("hotfix_pr_number"))
    hotfix_rate = hotfixes / prs_evaluated if prs_evaluated > 0 else 0.0
    
    return {
        "prs_evaluated": prs_evaluated,
        "regressions": regressions,
        "regression_rate": regression_rate,
        "hotfixes": hotfixes,
        "hotfix_rate": hotfix_rate,
    }


def compute_h2_review_efficiency_metrics(events: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    H2: Review Efficiency Hypothesis
    
    Measures: review time, merge time
    Note: Requires PR metadata (can be enriched via GitHub API)
    """
    mergeproof_evals = [e for e in events if e.get("event_type") == "MERGEPROOF_EVAL"]
    
    # Extract review times from PR metadata (if available in events)
    review_times = []
    for eval_event in mergeproof_evals:
        payload = eval_event.get("payload", {})
        # If PR metadata includes timestamps, compute review time
        # For now, return placeholder
        pass
    
    return {
        "prs_evaluated": len(mergeproof_evals),
        "review_times_available": 0,  # Placeholder - requires GitHub API
        "median_review_time_hours": None,
    }


def compute_h3_claims_hygiene_metrics(events: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    H3: Claims Hygiene Hypothesis
    
    Measures: unsupported claims flagged vs fixed
    """
    claims_violations = [e for e in events if e.get("event_type") == "CLAIMS_VIOLATION"]
    
    flagged = [v for v in claims_violations if v.get("payload", {}).get("status") == "flagged"]
    fixed = [v for v in claims_violations if v.get("payload", {}).get("status") == "fixed"]
    
    violation_rate = len(flagged) / max(1, len(claims_violations))
    fix_rate = len(fixed) / max(1, len(claims_violations))
    
    return {
        "total_violations": len(claims_violations),
        "flagged": len(flagged),
        "fixed": len(fixed),
        "violation_rate": violation_rate,
        "fix_rate": fix_rate,
    }


def compute_h4_monetization_metrics(logs: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    H4: Monetization Feedback Hypothesis
    
    Measures: close rate with vs without case study mention
    """
    total_leads = len(logs)
    
    # Filter leads with case study mentioned
    case_study_leads = [l for l in logs if l.get("case_study_mentioned", "").lower() == "true"]
    no_case_study_leads = [l for l in logs if l.get("case_study_mentioned", "").lower() != "true"]
    
    # Compute close rates
    case_study_deals = sum(int(l.get("deals", 0) or 0) for l in case_study_leads)
    no_case_study_deals = sum(int(l.get("deals", 0) or 0) for l in no_case_study_leads)
    
    case_study_close_rate = case_study_deals / len(case_study_leads) if case_study_leads else 0.0
    no_case_study_close_rate = no_case_study_deals / len(no_case_study_leads) if no_case_study_leads else 0.0
    
    relative_improvement = (
        (case_study_close_rate - no_case_study_close_rate) / no_case_study_close_rate
        if no_case_study_close_rate > 0
        else 0.0
    )
    
    return {
        "total_leads": total_leads,
        "case_study_leads": len(case_study_leads),
        "no_case_study_leads": len(no_case_study_leads),
        "case_study_deals": case_study_deals,
        "no_case_study_deals": no_case_study_deals,
        "case_study_close_rate": case_study_close_rate,
        "no_case_study_close_rate": no_case_study_close_rate,
        "relative_improvement_pct": relative_improvement * 100,
    }


def compare_periods(
    baseline_metrics: Dict[str, Any],
    treatment_metrics: Dict[str, Any],
    hypothesis: str,
) -> Dict[str, Any]:
    """Compare baseline vs treatment periods for a hypothesis."""
    if hypothesis == "H1":
        # H1: Regression rate reduction
        baseline_rate = baseline_metrics.get("regression_rate", 0.0)
        treatment_rate = treatment_metrics.get("regression_rate", 0.0)
        reduction_pct = (
            (baseline_rate - treatment_rate) / baseline_rate * 100
            if baseline_rate > 0
            else 0.0
        )
        success = reduction_pct >= 50.0
        return {
            "baseline_rate": baseline_rate,
            "treatment_rate": treatment_rate,
            "reduction_pct": reduction_pct,
            "success": success,
            "target": "≥50% reduction",
        }
    elif hypothesis == "H2":
        # H2: Review time reduction
        baseline_time = baseline_metrics.get("median_review_time_hours")
        treatment_time = treatment_metrics.get("median_review_time_hours")
        if baseline_time and treatment_time:
            reduction_pct = (baseline_time - treatment_time) / baseline_time * 100
            success = reduction_pct >= 20.0
        else:
            reduction_pct = 0.0
            success = False
        return {
            "baseline_time": baseline_time,
            "treatment_time": treatment_time,
            "reduction_pct": reduction_pct,
            "success": success,
            "target": "≥20% reduction",
        }
    elif hypothesis == "H3":
        # H3: Claims violation reduction
        baseline_rate = baseline_metrics.get("violation_rate", 0.0)
        treatment_rate = treatment_metrics.get("violation_rate", 0.0)
        reduction_pct = (
            (baseline_rate - treatment_rate) / baseline_rate * 100
            if baseline_rate > 0
            else 0.0
        )
        success = reduction_pct >= 80.0
        return {
            "baseline_rate": baseline_rate,
            "treatment_rate": treatment_rate,
            "reduction_pct": reduction_pct,
            "success": success,
            "target": "≥80% reduction",
        }
    elif hypothesis == "H4":
        # H4: Close rate improvement
        improvement_pct = treatment_metrics.get("relative_improvement_pct", 0.0)
        success = improvement_pct >= 10.0
        return {
            "improvement_pct": improvement_pct,
            "success": success,
            "target": "≥10% improvement",
        }
    else:
        return {"success": False, "error": f"Unknown hypothesis: {hypothesis}"}


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Compute MergeProof case study metrics (H1-H4)"
    )
    parser.add_argument(
        "--baseline-start",
        required=True,
        type=str,
        help="Baseline period start (YYYY-MM-DD)",
    )
    parser.add_argument(
        "--baseline-end",
        required=True,
        type=str,
        help="Baseline period end (YYYY-MM-DD)",
    )
    parser.add_argument(
        "--treatment-start",
        required=True,
        type=str,
        help="Treatment period start (YYYY-MM-DD)",
    )
    parser.add_argument(
        "--treatment-end",
        required=True,
        type=str,
        help="Treatment period end (YYYY-MM-DD)",
    )
    parser.add_argument(
        "--output-json",
        type=Path,
        help="Output path for JSON metrics report",
    )
    args = parser.parse_args()

    # Parse dates
    baseline_start = parse_date(args.baseline_start)
    baseline_end = parse_date(args.baseline_end)
    treatment_start = parse_date(args.treatment_start)
    treatment_end = parse_date(args.treatment_end)

    print("=== MERGEPROOF CASE STUDY METRICS ===\n")
    print(f"Baseline period: {baseline_start.date()} to {baseline_end.date()}")
    print(f"Treatment period: {treatment_start.date()} to {treatment_end.date()}\n")

    # Load data
    print("Loading bus events...")
    baseline_events = load_bus_events(baseline_start, baseline_end)
    treatment_events = load_bus_events(treatment_start, treatment_end)

    print("Loading monetization logs...")
    baseline_logs = load_monetization_logs(baseline_start, baseline_end)
    treatment_logs = load_monetization_logs(treatment_start, treatment_end)

    print(f"Baseline: {len(baseline_events)} events, {len(baseline_logs)} log entries")
    print(f"Treatment: {len(treatment_events)} events, {len(treatment_logs)} log entries\n")

    # Compute metrics
    print("Computing H1 (CI Quality)...")
    h1_baseline = compute_h1_ci_quality_metrics(baseline_events)
    h1_treatment = compute_h1_ci_quality_metrics(treatment_events)
    h1_comparison = compare_periods(h1_baseline, h1_treatment, "H1")

    print("Computing H2 (Review Efficiency)...")
    h2_baseline = compute_h2_review_efficiency_metrics(baseline_events)
    h2_treatment = compute_h2_review_efficiency_metrics(treatment_events)
    h2_comparison = compare_periods(h2_baseline, h2_treatment, "H2")

    print("Computing H3 (Claims Hygiene)...")
    h3_baseline = compute_h3_claims_hygiene_metrics(baseline_events)
    h3_treatment = compute_h3_claims_hygiene_metrics(treatment_events)
    h3_comparison = compare_periods(h3_baseline, h3_treatment, "H3")

    print("Computing H4 (Monetization)...")
    h4_baseline = compute_h4_monetization_metrics(baseline_logs)
    h4_treatment = compute_h4_monetization_metrics(treatment_logs)
    h4_comparison = compare_periods(h4_baseline, h4_treatment, "H4")

    # Build report
    report = {
        "timestamp": datetime.now().isoformat(),
        "baseline_period": {
            "start": baseline_start.isoformat(),
            "end": baseline_end.isoformat(),
        },
        "treatment_period": {
            "start": treatment_start.isoformat(),
            "end": treatment_end.isoformat(),
        },
        "hypotheses": {
            "H1_CI_Quality": {
                "baseline": h1_baseline,
                "treatment": h1_treatment,
                "comparison": h1_comparison,
            },
            "H2_Review_Efficiency": {
                "baseline": h2_baseline,
                "treatment": h2_treatment,
                "comparison": h2_comparison,
            },
            "H3_Claims_Hygiene": {
                "baseline": h3_baseline,
                "treatment": h3_treatment,
                "comparison": h3_comparison,
            },
            "H4_Monetization": {
                "baseline": h4_baseline,
                "treatment": h4_treatment,
                "comparison": h4_comparison,
            },
        },
    }

    # Print summary
    print("\n=== CASE STUDY RESULTS ===\n")
    for h_id, h_name in [
        ("H1", "CI Quality"),
        ("H2", "Review Efficiency"),
        ("H3", "Claims Hygiene"),
        ("H4", "Monetization"),
    ]:
        comparison = report["hypotheses"][f"{h_id}_{h_name.replace(' ', '_')}"]["comparison"]
        status = "✅ PASS" if comparison.get("success") else "❌ FAIL"
        target = comparison.get("target", "N/A")
        print(f"{status}: {h_id} ({h_name}) - Target: {target}")

    # Write output
    if args.output_json:
        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        with open(args.output_json, "w", encoding="utf-8") as f:
            json.dump(report, indent=2, fp=f)
        print(f"\n✅ Metrics report written to {args.output_json}")
    else:
        print(json.dumps(report, indent=2))

    return 0


if __name__ == "__main__":
    sys.exit(main())

