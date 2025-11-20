#!/usr/bin/env python3
"""
manage_experiment_lifecycle.py - MergeProof Experiment Lifecycle Manager

Purpose: Aggregate validation reports, update experiment status (idea → running → candidate → production | pruned)
Framework: Scientific Method + Microsoft "Agent Factory" pattern
SOP: v25.2 - Scientific Method Framework

Inspired by:
- Microsoft CoreAI "Agent Factory" (structured reviews, scalable design)
- AWS Bedrock Cost Tracking (per-experiment metrics)
- Google Vertex AI Rapid Eval (statistical significance thresholds)

Usage:
    python3 scripts/manage_experiment_lifecycle.py [--dry-run] [--update-yaml]
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime

try:
    import yaml
except ImportError:
    print("ERROR: PyYAML required. Install: pip install pyyaml")
    sys.exit(1)


def load_experiments() -> Dict:
    """Load EXPERIMENTS_MERGEPROOF.yaml"""
    experiments_file = Path("DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml")
    if not experiments_file.exists():
        print(f"ERROR: {experiments_file} not found")
        sys.exit(1)
    with open(experiments_file, 'r') as f:
        return yaml.safe_load(f)


def load_validation_reports(report_dir: Path) -> List[Dict]:
    """Load all validation reports from report directory"""
    reports = []
    if not report_dir.exists():
        return reports
    
    # Look for JSON/JSONL files with experiment IDs
    for report_file in report_dir.glob("VALIDATION_*.json*"):
        try:
            if report_file.suffix == '.jsonl':
                # JSONL format (one JSON object per line)
                with open(report_file, 'r') as f:
                    for line in f:
                        if line.strip():
                            reports.append(json.loads(line))
            else:
                # Single JSON file
                with open(report_file, 'r') as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        reports.extend(data)
                    else:
                        reports.append(data)
        except Exception as e:
            print(f"WARNING: Failed to parse {report_file}: {e}")
            continue
    
    return reports


def aggregate_metrics_by_experiment(reports: List[Dict]) -> Dict[str, Dict]:
    """Aggregate metrics by experiment ID"""
    aggregated = {}
    
    for report in reports:
        exp_id = report.get('experiment_id') or report.get('id')
        if not exp_id:
            continue
        
        if exp_id not in aggregated:
            aggregated[exp_id] = {
                'outreach_count': 0,
                'reply_count': 0,
                'call_count': 0,
                'close_count': 0,
                'revenue_total': 0.0,
                'time_spent_hours': 0.0,
                'samples': []
            }
        
        metrics = report.get('metrics', {})
        samples = report.get('samples', {})
        
        aggregated[exp_id]['outreach_count'] += samples.get('contacted', 0)
        aggregated[exp_id]['reply_count'] += samples.get('responded', 0)
        aggregated[exp_id]['call_count'] += samples.get('calls', 0)
        aggregated[exp_id]['close_count'] += samples.get('deals', 0)
        aggregated[exp_id]['revenue_total'] += metrics.get('revenue_total', 0.0)
        aggregated[exp_id]['time_spent_hours'] += samples.get('time_spent_hours', 0.0)
        aggregated[exp_id]['samples'].append(report)
    
    return aggregated


def calculate_metrics(aggregated: Dict[str, Dict]) -> Dict[str, Dict]:
    """Calculate derived metrics (rates, EV, etc.)"""
    calculated = {}
    
    for exp_id, data in aggregated.items():
        outreach = data['outreach_count']
        if outreach == 0:
            continue
        
        reply_rate = data['reply_count'] / outreach if outreach > 0 else 0.0
        call_rate = data['call_count'] / outreach if outreach > 0 else 0.0
        close_rate = data['close_count'] / outreach if outreach > 0 else 0.0
        
        # Calculate EV per hour
        revenue = data['revenue_total']
        hours = data['time_spent_hours']
        ev_per_hour = revenue / hours if hours > 0 else 0.0
        
        calculated[exp_id] = {
            **data,
            'reply_rate': reply_rate,
            'call_rate': call_rate,
            'close_rate': close_rate,
            'ev_per_hour': ev_per_hour,
            'sample_size': len(data['samples'])
        }
    
    return calculated


def evaluate_experiment_status(exp: Dict, metrics: Dict) -> str:
    """
    Evaluate experiment status based on metrics vs targets
    
    Returns: 'idea' | 'running' | 'candidate' | 'production' | 'pruned'
    """
    exp_id = exp.get('id')
    current_status = exp.get('status', 'idea')
    success_metrics = exp.get('metrics', [])
    
    if exp_id not in metrics:
        # No data yet
        if current_status == 'idea':
            return 'idea'
        elif current_status in ['running', 'candidate']:
            return current_status  # Keep current status
        else:
            return current_status
    
    exp_metrics = metrics[exp_id]
    sample_size = exp_metrics.get('sample_size', 0)
    
    # Check if we have minimum samples
    min_samples = max([m.get('min_samples', 30) for m in success_metrics], default=30)
    
    if sample_size < min_samples:
        # Not enough data yet
        if current_status == 'idea':
            return 'running'  # Promote to running once we have some data
        elif current_status in ['running', 'candidate']:
            return 'candidate'  # Promote to candidate if we have partial data
        else:
            return current_status
    
    # Evaluate against targets
    all_targets_met = True
    any_target_met = False
    
    for metric_spec in success_metrics:
        metric_key = metric_spec.get('key')
        target = metric_spec.get('target_min') or metric_spec.get('target_max')
        is_max = metric_spec.get('max_value', False)
        
        if not metric_key or target is None:
            continue
        
        actual = exp_metrics.get(metric_key, 0)
        
        if is_max:
            # For max values (like churn), lower is better
            meets_target = actual <= target
        else:
            # For min values, higher is better
            meets_target = actual >= target
        
        if meets_target:
            any_target_met = True
        else:
            all_targets_met = False
    
    # Decision logic
    if all_targets_met:
        return 'production'  # All targets met, promote to production
    elif any_target_met:
        return 'candidate'  # Some targets met, keep as candidate
    else:
        # Check NNP thresholds from config
        experiments_data = load_experiments()
        kio_thresholds = experiments_data.get('kio_thresholds', {})
        keep_nnp = kio_thresholds.get('keep_nnp', 0.70)
        integrate_nnp = kio_thresholds.get('integrate_nnp', 0.40)
        
        # Calculate NNP from metrics
        # Simplified: positive evidence = targets met, negative = targets missed
        positive = sum(1 for m in success_metrics if exp_metrics.get(m.get('key', ''), 0) >= (m.get('target_min') or 0))
        negative = len(success_metrics) - positive
        total = len(success_metrics)
        nnp = (positive - negative) / total if total > 0 else -1.0
        
        if nnp >= keep_nnp:
            return 'production'
        elif nnp >= integrate_nnp:
            return 'candidate'
        else:
            return 'pruned'  # Below threshold, prune


def update_experiment_status(experiments_data: Dict, metrics: Dict, dry_run: bool = False) -> Dict:
    """Update experiment statuses based on metrics"""
    experiments = experiments_data.get('experiments', [])
    updated = []
    changes = []
    
    for exp in experiments:
        exp_id = exp.get('id')
        old_status = exp.get('status', 'idea')
        new_status = evaluate_experiment_status(exp, metrics)
        
        if old_status != new_status:
            changes.append({
                'experiment_id': exp_id,
                'old_status': old_status,
                'new_status': new_status,
                'reason': f"Metrics evaluation: {new_status}"
            })
            exp['status'] = new_status
            if 'updated' not in exp:
                exp['updated'] = datetime.utcnow().isoformat()
        
        updated.append(exp)
    
    experiments_data['experiments'] = updated
    experiments_data['metadata']['last_updated'] = datetime.utcnow().isoformat()
    
    return experiments_data, changes


def generate_status_report(experiments_data: Dict, metrics: Dict, changes: List[Dict]) -> str:
    """Generate markdown status report"""
    experiments = experiments_data.get('experiments', [])
    
    report_lines = [
        "# MergeProof Experiment Status Report",
        f"**Generated:** {datetime.utcnow().isoformat()}",
        "",
        "## Status Summary",
        ""
    ]
    
    # Count by status
    status_counts = {}
    for exp in experiments:
        status = exp.get('status', 'idea')
        status_counts[status] = status_counts.get(status, 0) + 1
    
    for status in ['idea', 'running', 'candidate', 'production', 'pruned']:
        count = status_counts.get(status, 0)
        report_lines.append(f"- **{status.upper()}**: {count}")
    
    report_lines.extend([
        "",
        "## Status Changes",
        ""
    ])
    
    if changes:
        for change in changes:
            report_lines.append(f"### {change['experiment_id']}")
            report_lines.append(f"- **Old Status:** {change['old_status']}")
            report_lines.append(f"- **New Status:** {change['new_status']}")
            report_lines.append(f"- **Reason:** {change['reason']}")
            report_lines.append("")
    else:
        report_lines.append("No status changes.")
        report_lines.append("")
    
    report_lines.extend([
        "## Experiments by Status",
        ""
    ])
    
    for status in ['production', 'candidate', 'running', 'idea', 'pruned']:
        status_exps = [e for e in experiments if e.get('status') == status]
        if status_exps:
            report_lines.append(f"### {status.upper()} ({len(status_exps)})")
            for exp in status_exps:
                exp_id = exp.get('id')
                hypothesis = exp.get('hypothesis', '')[:100]
                report_lines.append(f"- **{exp_id}**: {hypothesis}...")
                if exp_id in metrics:
                    m = metrics[exp_id]
                    report_lines.append(f"  - Sample size: {m.get('sample_size', 0)}")
                    report_lines.append(f"  - Reply rate: {m.get('reply_rate', 0):.2%}")
                    report_lines.append(f"  - Close rate: {m.get('close_rate', 0):.2%}")
                    report_lines.append(f"  - EV/hour: ${m.get('ev_per_hour', 0):.2f}")
            report_lines.append("")
    
    report_lines.extend([
        "## Recommendations",
        ""
    ])
    
    production_exps = [e for e in experiments if e.get('status') == 'production']
    if production_exps:
        report_lines.append("### Update Pricing Docs")
        report_lines.append("The following experiments are PRODUCTION and should appear in pricing docs:")
        for exp in production_exps:
            offer = exp.get('offer', {})
            price = offer.get('price_usd_per_repo_per_month') or offer.get('price_usd_flat')
            report_lines.append(f"- {exp.get('id')}: ${price}")
        report_lines.append("")
    
    pruned_exps = [e for e in experiments if e.get('status') == 'pruned']
    if pruned_exps:
        report_lines.append("### Remove from Active Experiments")
        report_lines.append("The following experiments are PRUNED and should be removed from active offers:")
        for exp in pruned_exps:
            report_lines.append(f"- {exp.get('id')}: {exp.get('hypothesis', '')[:80]}...")
        report_lines.append("")
    
    return "\n".join(report_lines)


def main():
    parser = argparse.ArgumentParser(
        description="Manage MergeProof experiment lifecycle based on validation reports"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be changed without updating YAML"
    )
    parser.add_argument(
        "--update-yaml",
        action="store_true",
        help="Update EXPERIMENTS_MERGEPROOF.yaml with new statuses"
    )
    parser.add_argument(
        "--report-dir",
        type=Path,
        default=Path("DevAge/monetization/validation_reports"),
        help="Directory containing validation reports"
    )
    parser.add_argument(
        "--output-report",
        type=Path,
        default=Path("DevAge/monetization/EXPERIMENTS_MERGEPROOF_STATUS.md"),
        help="Output path for status report"
    )
    args = parser.parse_args()
    
    print("🔬 MergeProof Experiment Lifecycle Manager")
    print("=" * 80)
    
    # Load experiments
    print("\n[1/4] Loading experiments...")
    experiments_data = load_experiments()
    experiments = experiments_data.get('experiments', [])
    print(f"  ✅ Loaded {len(experiments)} experiments")
    
    # Load validation reports
    print(f"\n[2/4] Loading validation reports from {args.report_dir}...")
    reports = load_validation_reports(args.report_dir)
    print(f"  ✅ Loaded {len(reports)} validation reports")
    
    if not reports:
        print("  ⚠️  No validation reports found. Experiments remain in current status.")
        return
    
    # Aggregate metrics
    print("\n[3/4] Aggregating metrics by experiment...")
    aggregated = aggregate_metrics_by_experiment(reports)
    calculated = calculate_metrics(aggregated)
    print(f"  ✅ Aggregated metrics for {len(calculated)} experiments")
    
    # Update statuses
    print("\n[4/4] Evaluating experiment statuses...")
    updated_data, changes = update_experiment_status(experiments_data, calculated, dry_run=args.dry_run)
    
    if changes:
        print(f"  ✅ {len(changes)} status changes detected:")
        for change in changes:
            print(f"     {change['experiment_id']}: {change['old_status']} → {change['new_status']}")
    else:
        print("  ℹ️  No status changes needed")
    
    # Generate report
    report = generate_status_report(updated_data, calculated, changes)
    
    # Write report
    args.output_report.parent.mkdir(parents=True, exist_ok=True)
    args.output_report.write_text(report, encoding='utf-8')
    print(f"\n  ✅ Status report written to {args.output_report}")
    
    # Update YAML if requested
    if args.update_yaml and not args.dry_run and changes:
        experiments_file = Path("DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml")
        with open(experiments_file, 'w') as f:
            yaml.dump(updated_data, f, default_flow_style=False, sort_keys=False, allow_unicode=True)
        print(f"  ✅ Updated {experiments_file} with new statuses")
    elif args.dry_run:
        print("\n  [DRY RUN] Would update YAML with status changes")
    
    print("\n" + "=" * 80)
    print("✅ Experiment lifecycle management complete")
    
    if changes:
        print(f"\n📊 Summary: {len(changes)} experiments updated")
        print("   Review EXPERIMENTS_MERGEPROOF_STATUS.md for details")


if __name__ == "__main__":
    main()

