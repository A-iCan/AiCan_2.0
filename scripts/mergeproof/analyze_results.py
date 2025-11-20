#!/usr/bin/env python3
"""
Analyze MergeProof experiment results and produce KEEP/INTEGRATE/OMIT recommendations.

ADVERSARIAL FIXES APPLIED:
- Calculate audit_to_retainer_conversion (primary metric)
- Calculate cost_per_lead (secondary metric)
- Enhanced decision logic with statistical considerations

Usage:
    ./scripts/mergeproof/analyze_results.py \
      --experiment-id mergeproof_pricing_v1 \
      --min-leads 5
"""

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

# Get repo root (assuming script is in scripts/mergeproof/)
REPO_ROOT = Path(__file__).parent.parent.parent
RESULTS_PATH = REPO_ROOT / "experiments" / "mergeproof" / "results.jsonl"


def load_events(experiment_id: str):
    """Load all events for a given experiment_id."""
    if not RESULTS_PATH.exists():
        return []

    events = []
    with RESULTS_PATH.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if event.get("experiment_id") == experiment_id:
                events.append(event)
    return events


def summarize(events):
    """Summarize events by variant with all metrics."""
    variants = defaultdict(
        lambda: {
            "leads": 0,
            "calls_booked": 0,
            "demos_run": 0,
            "audits_sold": 0,
            "retainers_sold": 0,
            "revenue_usd": 0.0,
            "total_cost_usd": 0.0,  # For cost_per_lead calculation
        }
    )

    for e in events:
        v = variants[e["variant_id"]]
        event_type = e["event_type"]
        
        if event_type == "LEAD_CONTACTED":
            v["leads"] += 1
        elif event_type == "CALL_BOOKED":
            v["calls_booked"] += 1
        elif event_type == "DEMO_RUN":
            v["demos_run"] += 1
        elif event_type == "AUDIT_SOLD":
            v["audits_sold"] += 1
            v["revenue_usd"] += float(e.get("amount_usd", 0.0))
        elif event_type == "RETAINER_SOLD":
            v["retainers_sold"] += 1
            v["revenue_usd"] += float(e.get("amount_usd", 0.0))
        
        # Track costs if provided in meta
        if e.get("meta", {}).get("cost_usd"):
            v["total_cost_usd"] += float(e["meta"]["cost_usd"])

    # Calculate derived metrics
    for var_id, stats in variants.items():
        # Primary metric: audit_to_retainer_conversion
        if stats["audits_sold"] > 0:
            stats["audit_to_retainer_conversion"] = stats["retainers_sold"] / stats["audits_sold"]
        else:
            stats["audit_to_retainer_conversion"] = 0.0
        
        # Secondary metric: cost_per_lead
        if stats["leads"] > 0:
            stats["cost_per_lead"] = stats["total_cost_usd"] / stats["leads"]
        else:
            stats["cost_per_lead"] = 0.0

    return dict(variants)


def decide(variants, min_leads=5):
    """Produce KEEP/INTEGRATE/OMIT decisions for each variant."""
    decisions = {}
    for var_id, stats in variants.items():
        leads = stats["leads"]
        revenue = stats["revenue_usd"]
        audits = stats["audits_sold"]
        retainers = stats["retainers_sold"]
        conversion = stats.get("audit_to_retainer_conversion", 0.0)

        if leads < min_leads:
            decision = "INCONCLUSIVE"
            notes = f"Not enough leads ({leads} < {min_leads})."
        elif revenue <= 0 and (audits + retainers) == 0:
            decision = "OMIT"
            notes = "No revenue or conversions."
        elif retainers > 0 or (revenue > 0 and conversion > 0.1):
            decision = "KEEP"
            notes = (
                f"Positive revenue (${revenue:.2f}) / conversions "
                f"({audits} audits, {retainers} retainers, {conversion:.1%} conversion)."
            )
        elif revenue > 0:
            decision = "INTEGRATE"
            notes = "Revenue generated but low conversion. Needs refinement."
        else:
            decision = "INTEGRATE"
            notes = "Some signal, needs refinement."

        decisions[var_id] = {
            **stats,
            "decision": decision,
            "notes": notes,
        }

    return decisions


def main():
    parser = argparse.ArgumentParser(
        description="Analyze MergeProof experiment results.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--experiment-id", required=True, help="Experiment identifier")
    parser.add_argument(
        "--min-leads",
        type=int,
        default=5,
        help="Minimum leads required for conclusive decision (default: 5)",
    )
    parser.add_argument(
        "--format",
        choices=["json", "table"],
        default="json",
        help="Output format (default: json)",
    )

    args = parser.parse_args()

    events = load_events(args.experiment_id)
    if not events:
        print(f"⚠️  No events found for experiment: {args.experiment_id}", file=sys.stderr)
        print(json.dumps({"experiment_id": args.experiment_id, "variants": {}}, indent=2))
        return 0

    variants = summarize(events)
    decisions = decide(variants, min_leads=args.min_leads)

    result = {
        "experiment_id": args.experiment_id,
        "variants": decisions,
    }

    if args.format == "json":
        print(json.dumps(result, indent=2))
    else:
        # Table format
        print(f"\n📊 Experiment Analysis: {args.experiment_id}\n")
        print(
            f"{'Variant':<30} {'Leads':<8} {'Audits':<8} {'Retainers':<10} "
            f"{'Revenue':<12} {'Conv%':<8} {'CPL':<10} {'Decision':<12}"
        )
        print("-" * 110)
        for var_id, stats in decisions.items():
            conversion_pct = stats.get("audit_to_retainer_conversion", 0.0) * 100
            cpl = stats.get("cost_per_lead", 0.0)
            print(
                f"{var_id:<30} {stats['leads']:<8} {stats['audits_sold']:<8} "
                f"{stats['retainers_sold']:<10} ${stats['revenue_usd']:<11.2f} "
                f"{conversion_pct:<7.1f}% ${cpl:<9.2f} {stats['decision']:<12}"
            )
        print("\n📝 Notes:")
        for var_id, stats in decisions.items():
            print(f"  {var_id}: {stats['notes']}")

    return 0


if __name__ == "__main__":
    sys.exit(main())

