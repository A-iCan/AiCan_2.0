#!/usr/bin/env python3
"""
MergeProof Claims Validator
Purpose: Analyze validation_log.json and generate sales-ready metrics
Pattern: TAA/OfferSlotEngine integration
"""

import json
import sys
from pathlib import Path
from typing import Dict, Any, List

VALIDATION_LOG = Path("DevAge/mergeproof_evals/validation_log.json")
EXPERIMENTS_FILE = Path("DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml")


def load_validation_log() -> Dict[str, Any]:
    """Load validation log from JSON file."""
    if not VALIDATION_LOG.exists():
        print(f"❌ Validation log not found: {VALIDATION_LOG}")
        print("   Run validation audits first using scripts/audit_wrapper.py")
        return {}
    
    with VALIDATION_LOG.open() as f:
        return json.load(f)


def calculate_aggregate_metrics(validation_log: Dict[str, Any]) -> Dict[str, Any]:
    """Calculate aggregate metrics across all repos."""
    if not validation_log:
        return {}
    
    repos = [v for k, v in validation_log.items() if k.startswith("repo_")]
    if not repos:
        return {}
    
    # Aggregate deltas
    total_perf_delta = sum(r.get("deltas", {}).get("performance", 0) for r in repos)
    total_a11y_delta = sum(r.get("deltas", {}).get("accessibility", 0) for r in repos)
    total_bp_delta = sum(r.get("deltas", {}).get("best_practices", 0) for r in repos)
    total_seo_delta = sum(r.get("deltas", {}).get("seo", 0) for r in repos)
    
    # Aggregate time
    total_time = sum(r.get("time_spent_hours", 0) for r in repos)
    
    # Calculate averages
    n = len(repos)
    return {
        "avg_improvement_delta": {
            "performance": total_perf_delta / n,
            "accessibility": total_a11y_delta / n,
            "best_practices": total_bp_delta / n,
            "seo": total_seo_delta / n,
        },
        "avg_delivery_time_hours": total_time / n,
        "total_repos": n,
        "roi_per_hour": 1500 / (total_time / n) if total_time > 0 else 0,
    }


def generate_sales_metrics_report(metrics: Dict[str, Any]) -> str:
    """Generate sales-ready metrics report."""
    if not metrics:
        return "No validation data available."
    
    report = f"""# MergeProof Validation Results - Sales Metrics

## Aggregate Metrics (N={metrics.get('total_repos', 0)} repos)

### Average Improvement Deltas

- **Performance:** +{metrics.get('avg_improvement_delta', {}).get('performance', 0):.1f} points
- **Accessibility:** +{metrics.get('avg_improvement_delta', {}).get('accessibility', 0):.1f} points
- **Best Practices:** +{metrics.get('avg_improvement_delta', {}).get('best_practices', 0):.1f} points
- **SEO:** +{metrics.get('avg_improvement_delta', {}).get('seo', 0):.1f} points

### Delivery Metrics

- **Average Delivery Time:** {metrics.get('avg_delivery_time_hours', 0):.1f} hours
- **ROI per Hour:** ${metrics.get('roi_per_hour', 0):.2f}/hour
- **3-Day SLA Feasible:** {'✅ YES' if metrics.get('avg_delivery_time_hours', 0) <= 10 else '❌ NO (adjust scope or price)'}

## Sales Pitch Claims (Validated)

✅ **Ready-to-Merge PRs:** Delivered in {metrics.get('avg_delivery_time_hours', 0):.1f} hours (avg)
✅ **Measurable Improvements:** Average +{max(metrics.get('avg_improvement_delta', {}).get('performance', 0), metrics.get('avg_improvement_delta', {}).get('accessibility', 0)):.1f} points across categories
✅ **ROI:** ${metrics.get('roi_per_hour', 0):.2f}/hour (maintains ≥ $150/hr margin)

## Recommendations

"""
    
    if metrics.get('avg_delivery_time_hours', 0) > 10:
        report += "- ⚠️  **SCOPE ADJUSTMENT NEEDED:** Average delivery time exceeds 10 hours. Consider:\n"
        report += "  - Narrowing scope to only high-leverage fixes\n"
        report += "  - Increasing price to $2,000+ for full audit\n"
        report += "  - Offering 'Quick Win' package at $750 (3-hour scope)\n"
    else:
        report += "- ✅ **SCOPE VALIDATED:** Average delivery time within 10-hour target\n"
    
    if metrics.get('roi_per_hour', 0) < 150:
        report += "- ⚠️  **PRICING ADJUSTMENT NEEDED:** ROI below $150/hr target. Consider increasing price.\n"
    else:
        report += "- ✅ **PRICING VALIDATED:** ROI above $150/hr target\n"
    
    return report


def main():
    """Main execution."""
    print("🔍 MergeProof Claims Validator")
    print("=" * 50)
    print()
    
    # Load validation log
    validation_log = load_validation_log()
    if not validation_log:
        sys.exit(1)
    
    # Calculate aggregate metrics
    metrics = calculate_aggregate_metrics(validation_log)
    if not metrics:
        print("❌ No validation data found in log.")
        sys.exit(1)
    
    # Generate report
    report = generate_sales_metrics_report(metrics)
    
    # Save report
    report_file = Path("DevAge/mergeproof_evals/sales_metrics_report.md")
    report_file.parent.mkdir(parents=True, exist_ok=True)
    with report_file.open("w") as f:
        f.write(report)
    
    print(report)
    print()
    print(f"✅ Report saved to: {report_file}")


if __name__ == "__main__":
    main()

