#!/usr/bin/env python3
"""
MergeProof Monetization Sprint Engine v2.1 - YAML v2.1 Compatible
Purpose: Generate execution plans from EXPERIMENTS_MERGEPROOF.yaml v2.1 schema

CHANGES FROM v1:
- Reads v2.1 schema (hypothesis, product, offer, segment, channel, metrics)
- Extracts cost_tracking.time_cost_hours
- Derives channel string from channel.type
- Generates EV from offer pricing and conversion assumptions
- ZERO historical data dependency (starts fresh)

Authority: SOP v25.2 § 0.9 (autonomous blocker execution)
"""
import json
import sys
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional
import yaml  # type: ignore[import]

# Configuration
CONFIG_PATH = Path("DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml")
OUTPUT_DIR = Path("DevAge/monetization/_generated")


@dataclass
class ExperimentV2:
    """Experiment from YAML v2.1 schema."""

    id: str
    hypothesis: str
    product: str
    offer_name: str
    price_usd: float  # Monthly or one-time
    channel_type: str
    segment_roles: str
    time_cost_hours: float
    status: str

    # Conversion assumptions (defaults until we have real data)
    prob_lead_to_call: float = 0.10  # 10% reply rate
    prob_call_to_deal: float = 0.30  # 30% of calls close
    expected_leads: float = 10.0  # Per execution

    @property
    def expected_revenue(self) -> float:
        """Calculate expected revenue per execution."""
        # For SaaS: price * 12 months * expected conversions
        if "month" in str(self.price_usd).lower() or self.product == "mergeproof_ci":
            annual_value = self.price_usd * 12
        else:
            annual_value = self.price_usd

        conversions = self.expected_leads * self.prob_lead_to_call * self.prob_call_to_deal
        return annual_value * conversions

    @property
    def ev_per_hour(self) -> float:
        """Expected value per hour invested."""
        if self.time_cost_hours <= 0:
            return 0.0
        return self.expected_revenue / self.time_cost_hours

    def to_dict(self) -> Dict[str, Any]:
        """Export for JSON."""
        return {
            "id": self.id,
            "hypothesis": self.hypothesis[:100] + "..." if len(self.hypothesis) > 100 else self.hypothesis,
            "product": self.product,
            "offer": self.offer_name,
            "price_usd": self.price_usd,
            "channel": self.channel_type,
            "segment": self.segment_roles,
            "time_cost_hours": round(self.time_cost_hours, 2),
            "expected_revenue": round(self.expected_revenue, 2),
            "ev_per_hour": round(self.ev_per_hour, 2),
            "status": self.status,
        }


def load_experiments_v2(config_path: Path) -> List[ExperimentV2]:
    """Load experiments from YAML v2.1 schema."""
    if not config_path.exists():
        raise FileNotFoundError(f"Config not found: {config_path}")

    with config_path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    experiments_data = data.get("experiments", [])
    if not experiments_data:
        raise ValueError("No experiments found in YAML")

    experiments: List[ExperimentV2] = []

    for raw in experiments_data:
        # Extract v2.1 fields
        exp_id = raw.get("id", "UNKNOWN")
        hypothesis = raw.get("hypothesis", "No hypothesis")
        product = raw.get("product", "unknown")

        # Extract offer details
        offer = raw.get("offer", {})
        offer_name = offer.get("name", "Unknown Offer")

        # Get price (handle different price fields)
        price_usd = (
            offer.get("price_usd_per_repo_per_month") or
            offer.get("price_usd") or
            offer.get("price") or
            0.0
        )

        # Extract channel (handle both v2.1 dict and legacy string)
        channel = raw.get("channel", {})
        if isinstance(channel, str):
            channel_type = channel  # Legacy format
        elif isinstance(channel, dict):
            channel_type = channel.get("type", "unknown")  # v2.1 format
        else:
            channel_type = "unknown"

        # Extract segment (handle both v2.1 dict and legacy missing)
        segment = raw.get("segment", {})
        if isinstance(segment, dict):
            roles = segment.get("roles", [])
            segment_roles = ", ".join(roles) if isinstance(roles, list) else str(roles)
        else:
            # Legacy experiments may not have segment
            segment_roles = raw.get("target_audience", "unknown")

        # Extract cost tracking (handle both v2.1 nested and legacy top-level)
        cost_tracking = raw.get("cost_tracking", {})
        if isinstance(cost_tracking, dict) and "time_cost_hours" in cost_tracking:
            time_cost_hours = float(cost_tracking.get("time_cost_hours", 1.0))
        else:
            # Legacy format has time_cost_hours at top level
            time_cost_hours = float(raw.get("time_cost_hours", 1.0))

        # Status
        status = raw.get("status", "idea")

        exp = ExperimentV2(
            id=exp_id,
            hypothesis=hypothesis,
            product=product,
            offer_name=offer_name,
            price_usd=float(price_usd),
            channel_type=channel_type,
            segment_roles=segment_roles,
            time_cost_hours=time_cost_hours,
            status=status,
        )
        experiments.append(exp)

    return experiments


def rank_experiments(experiments: List[ExperimentV2]) -> List[ExperimentV2]:
    """Rank by EV/hour (primary), expected revenue (secondary)."""
    return sorted(
        experiments,
        key=lambda e: (e.ev_per_hour, e.expected_revenue),
        reverse=True,
    )


def categorize_by_priority(
    ranked: List[ExperimentV2],
    p0_threshold: float = 150.0
) -> Dict[str, List[ExperimentV2]]:
    """Categorize into P0/P1/P2 based on EV/hour."""
    categorized = {"P0": [], "P1": [], "P2": []}

    for exp in ranked:
        if exp.ev_per_hour >= p0_threshold:
            categorized["P0"].append(exp)
        elif exp.ev_per_hour >= p0_threshold * 0.5:
            categorized["P1"].append(exp)
        else:
            categorized["P2"].append(exp)

    return categorized


def generate_plan(ranked: List[ExperimentV2]) -> Dict[str, Any]:
    """Generate execution plan."""
    today_str = datetime.utcnow().strftime("%Y%m%d")
    categorized = categorize_by_priority(ranked, 150.0)

    return {
        "ts": datetime.utcnow().isoformat() + "Z",
        "kind": "monetization.plan.v2",
        "plan_id": f"mergeproof_sprint_v2_{today_str}",
        "schema_version": "2.1",
        "focus": "MergeProof - First Real Customer Execution",

        "p0_experiments": [e.to_dict() for e in categorized["P0"]],
        "p1_experiments": [e.to_dict() for e in categorized["P1"]],
        "p2_experiments": [e.to_dict() for e in categorized["P2"]],

        "summary": {
            "total_experiments": len(ranked),
            "p0_count": len(categorized["P0"]),
            "p1_count": len(categorized["P1"]),
            "p2_count": len(categorized["P2"]),
            "top_ev_per_hour": round(ranked[0].ev_per_hour, 2) if ranked else 0.0,
            "total_expected_revenue": round(sum(e.expected_revenue for e in ranked), 2),
        },

        "notes": [
            "Schema v2.1 compatible - first working execution after schema upgrade",
            "EV calculations based on assumptions (no historical customer data yet)",
            "Revenue = $0 currently - execute P0 to generate first real data",
            "Generated by monetization_sprint_v2.py (autonomous blocker fix)",
        ]
    }


def print_summary(plan: Dict[str, Any], categorized: Dict[str, List[ExperimentV2]]) -> None:
    """Print execution summary."""
    print("\n" + "=" * 80)
    print("🎯 MERGEPROOF MONETIZATION SPRINT v2.1")
    print("=" * 80)

    print(f"\n📊 SUMMARY:")
    print(f"   Schema: v2.1 (YAML v2.1 compatible)")
    print(f"   Total Experiments: {plan['summary']['total_experiments']}")
    print(f"   P0 (High Priority): {plan['summary']['p0_count']}")
    print(f"   Top EV/Hour: ${plan['summary']['top_ev_per_hour']:,.2f}")
    print(f"   Total Expected Revenue: ${plan['summary']['total_expected_revenue']:,.2f}")

    if categorized["P0"]:
        print(f"\n🚀 P0 PRIORITY (Execute NOW):")
        for idx, exp in enumerate(categorized["P0"], start=1):
            print(f"\n   {idx}. {exp.id}")
            print(f"      Offer: {exp.offer_name} (${exp.price_usd}/mo)")
            print(f"      Channel: {exp.channel_type}")
            print(f"      Target: {exp.segment_roles}")
            print(f"      EV: ${exp.ev_per_hour:,.0f}/hr | Time: {exp.time_cost_hours}h")
            print(f"      Status: {exp.status}")
    else:
        print("\n   (No P0 experiments - all below $150/hr threshold)")

    print("\n" + "=" * 80)
    print("⚠️  IMPORTANT: These are THEORETICAL calculations")
    print("   Current revenue: $0.00")
    print("   Execute P0 experiments to generate REAL conversion data")
    print("=" * 80 + "\n")


def main() -> int:
    """Main execution."""
    try:
        print("Loading YAML v2.1 experiments...")
        experiments = load_experiments_v2(CONFIG_PATH)
        print(f"✅ Loaded {len(experiments)} experiments")

        print("Ranking by EV/hour...")
        ranked = rank_experiments(experiments)

        print("Categorizing by priority...")
        categorized = categorize_by_priority(ranked)

        print("Generating execution plan...")
        plan = generate_plan(ranked)

        # Save plan
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        today_str = datetime.utcnow().strftime("%Y%m%d")
        plan_path = OUTPUT_DIR / f"sprint_plan_v2_{today_str}.json"

        with plan_path.open("w", encoding="utf-8") as f:
            json.dump(plan, f, indent=2)

        print(f"✅ Plan saved: {plan_path}")

        # Print summary
        print_summary(plan, categorized)

        # Output JSON for verification
        print("--- JSON OUTPUT ---")
        print(json.dumps(plan, indent=2))

        return 0

    except Exception as e:
        print(f"\n❌ [ERROR] {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
