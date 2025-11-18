#!/usr/bin/env python3
"""
[A]iCan Dev Scientific Method – MergeProof Monetization Sprint Engine
Purpose: Calculate EV/hour for experiments and rank by priority

Enterprise Best Practices (2025):
- Salesforce Agentforce: Parallel testing, consumption-based pricing
- Google Vertex AI: Rapid evaluation framework, A/B testing automation
- AWS Bedrock: Cost allocation tags, real-time experimentation scaling
- Microsoft Research: Thompson Sampling for multi-armed bandit optimization

Framework: H0M + KIO + F²S² + KASD
SOP: v25.1 compliant
"""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional
import yaml  # type: ignore[import]

# Configuration paths
CONFIG_PATH = Path("DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml")
GENERATED_DIR = Path("DevAge/monetization/_generated")
RESULTS_LOG = Path("DevAge/monetization/_generated/experiment_results.jsonl")


@dataclass
class Experiment:
    """Individual experiment with EV calculation."""
    
    id: str
    channel: str
    description: str
    time_cost_hours: float
    expected_leads: float
    prob_lead_to_call: float
    prob_call_to_deal: float
    avg_deal_revenue: float = 1200.0  # Default if not specified
    cost_allocation_tag: str = "UNTAGGED"
    test_status: str = "READY"
    
    # Thompson Sampling parameters (Bayesian)
    alpha: int = 1  # Success count (prior)
    beta: int = 1   # Failure count (prior)

    @property
    def expected_revenue(self) -> float:
        """Calculate expected revenue (EV)."""
        return (
            self.expected_leads
            * self.prob_lead_to_call
            * self.prob_call_to_deal
            * self.avg_deal_revenue
        )

    @property
    def ev_per_hour(self) -> float:
        """Calculate expected value per hour invested."""
        if self.time_cost_hours <= 0:
            return 0.0
        return self.expected_revenue / self.time_cost_hours
    
    @property
    def thompson_score(self) -> float:
        """Thompson Sampling score (beta distribution mean)."""
        return self.alpha / (self.alpha + self.beta)
    
    def to_plan_dict(self) -> Dict[str, Any]:
        """Export to plan dictionary."""
        return {
            "id": self.id,
            "channel": self.channel,
            "description": self.description[:80] + "..." if len(self.description) > 80 else self.description,
            "time_cost_hours": round(self.time_cost_hours, 2),
            "expected_revenue": round(self.expected_revenue, 2),
            "ev_per_hour": round(self.ev_per_hour, 2),
            "cost_allocation_tag": self.cost_allocation_tag,
            "test_status": self.test_status,
            "thompson_score": round(self.thompson_score, 3),
        }
    
    def to_directive_line(self, rank: int, priority: str) -> str:
        """Format for Team Bus directive."""
        return f"{priority} Task {rank}: [{self.channel}] EV: ${self.ev_per_hour:,.0f}/hr | {self.description[:60]}..."


def load_config(config_path: Path) -> Dict[str, Any]:
    """Load YAML configuration file."""
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")
    
    with config_path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_experiments(config_path: Path) -> List[Experiment]:
    """Load experiments from YAML configuration."""
    data = load_config(config_path)
    experiments_data = data.get("mergeproof", {}).get("experiments", [])
    
    experiments: List[Experiment] = []
    for raw in experiments_data:
        exp = Experiment(
            id=str(raw["id"]),
            channel=str(raw["channel"]),
            description=str(raw["description"]),
            time_cost_hours=float(raw["time_cost_hours"]),
            expected_leads=float(raw["expected_leads"]),
            prob_lead_to_call=float(raw["prob_lead_to_call"]),
            prob_call_to_deal=float(raw["prob_call_to_deal"]),
            avg_deal_revenue=float(raw.get("avg_deal_revenue", 1200.0)),
            cost_allocation_tag=str(raw.get("cost_allocation_tag", "UNTAGGED")),
            test_status=str(raw.get("test_status", "READY")),
        )
        experiments.append(exp)
    
    return experiments


def rank_experiments(experiments: List[Experiment]) -> List[Experiment]:
    """
    Rank experiments by EV/hour (primary) and expected revenue (secondary).
    
    Inspired by:
    - Microsoft Research: Multi-armed bandit ranking
    - Google Vertex AI: Rapid evaluation framework
    """
    return sorted(
        experiments,
        key=lambda e: (e.ev_per_hour, e.expected_revenue),
        reverse=True,
    )


def categorize_by_priority(
    ranked: List[Experiment],
    p0_threshold: float = 150.0
) -> Dict[str, List[Experiment]]:
    """
    Categorize experiments into P0/P1/P2 based on EV/hour threshold.
    
    Inspired by: Salesforce Agentforce priority tiers
    """
    categorized = {
        "P0": [],  # High EV (≥ threshold)
        "P1": [],  # Medium EV
        "P2": [],  # Low EV
    }
    
    for exp in ranked:
        if exp.ev_per_hour >= p0_threshold:
            categorized["P0"].append(exp)
        elif exp.ev_per_hour >= p0_threshold * 0.5:
            categorized["P1"].append(exp)
        else:
            categorized["P2"].append(exp)
    
    return categorized


def generate_plan(
    ranked: List[Experiment],
    config: Dict[str, Any]
) -> Dict[str, Any]:
    """Generate execution plan with enterprise metadata."""
    today_str = datetime.utcnow().strftime("%Y%m%d")
    
    # Get P0 threshold from config
    p0_threshold = config.get("metadata", {}).get("p0_threshold_ev_per_hour", 150.0)
    
    # Categorize experiments
    categorized = categorize_by_priority(ranked, p0_threshold)
    
    plan_obj = {
        "ts": datetime.utcnow().isoformat() + "Z",
        "kind": "monetization.plan.update",
        "plan_id": f"mergeproof_sprint_{today_str}",
        "focus_track": "MergeProof",
        "sop_version": "v25.1",
        "framework": config.get("metadata", {}).get("framework", "Unknown"),
        
        # Categorized rankings
        "p0_experiments": [e.to_plan_dict() for e in categorized["P0"]],
        "p1_experiments": [e.to_plan_dict() for e in categorized["P1"]],
        "p2_experiments": [e.to_plan_dict() for e in categorized["P2"]],
        
        # All experiments ranked
        "ranking_by_ev_per_hour": [e.to_plan_dict() for e in ranked],
        
        # Summary statistics
        "summary": {
            "total_experiments": len(ranked),
            "p0_count": len(categorized["P0"]),
            "p1_count": len(categorized["P1"]),
            "p2_count": len(categorized["P2"]),
            "top_ev_per_hour": round(ranked[0].ev_per_hour, 2) if ranked else 0.0,
            "total_expected_revenue": round(sum(e.expected_revenue for e in ranked), 2),
            "total_time_cost_hours": round(sum(e.time_cost_hours for e in ranked), 2),
        },
        
        # Configuration metadata
        "config_metadata": {
            "p0_threshold_ev_per_hour": p0_threshold,
            "thompson_sampling_enabled": config.get("thompson_sampling", {}).get("enabled", False),
            "ab_testing_enabled": config.get("ab_testing", {}).get("enabled", False),
            "cost_tracking_enabled": config.get("cost_tracking", {}).get("track_per_experiment", False),
        },
        
        "notes": "Generated by monetization_sprint.py. P0 tasks are top priority for immediate execution.",
    }
    
    return plan_obj


def save_plan(plan_obj: Dict[str, Any], output_dir: Path) -> Path:
    """Save plan to JSON file."""
    output_dir.mkdir(parents=True, exist_ok=True)
    
    today_str = datetime.utcnow().strftime("%Y%m%d")
    plan_path = output_dir / f"sprint_plan_{today_str}.json"
    
    with plan_path.open("w", encoding="utf-8") as f:
        json.dump(plan_obj, f, indent=2)
    
    return plan_path


def print_summary(plan_obj: Dict[str, Any], categorized: Dict[str, List[Experiment]]) -> None:
    """Print human-readable summary."""
    print("\n" + "=" * 80)
    print("🧬 MERGEPROOF MONETIZATION SPRINT ENGINE")
    print("=" * 80)
    
    print(f"\n📊 SUMMARY:")
    print(f"   Total Experiments: {plan_obj['summary']['total_experiments']}")
    print(f"   P0 (High Priority): {plan_obj['summary']['p0_count']}")
    print(f"   P1 (Medium Priority): {plan_obj['summary']['p1_count']}")
    print(f"   P2 (Low Priority): {plan_obj['summary']['p2_count']}")
    print(f"   Top EV/Hour: ${plan_obj['summary']['top_ev_per_hour']:,.2f}")
    print(f"   Total Expected Revenue: ${plan_obj['summary']['total_expected_revenue']:,.2f}")
    print(f"   Total Time Investment: {plan_obj['summary']['total_time_cost_hours']:.1f} hours")
    
    # Print P0 tasks
    print(f"\n🎯 P0 PRIORITY TASKS (Immediate Execution):")
    if categorized["P0"]:
        for idx, exp in enumerate(categorized["P0"], start=1):
            print(f"   {idx}. [{exp.channel}]")
            print(f"      EV: ${exp.ev_per_hour:,.0f}/hr | Revenue: ${exp.expected_revenue:,.0f} | Time: {exp.time_cost_hours}h")
            print(f"      {exp.description[:70]}...")
    else:
        print("   (None - all experiments below P0 threshold)")
    
    # Print P1 tasks
    if categorized["P1"]:
        print(f"\n📌 P1 PRIORITY TASKS (Execute After P0):")
        for idx, exp in enumerate(categorized["P1"], start=1):
            print(f"   {idx}. [{exp.channel}] EV: ${exp.ev_per_hour:,.0f}/hr")
    
    print("\n" + "=" * 80)


def main() -> int:
    """Main execution."""
    try:
        # Load configuration and experiments
        config = load_config(CONFIG_PATH)
        experiments = load_experiments(CONFIG_PATH)
        
        if not experiments:
            print("❌ [ERROR] No experiments found in configuration.")
            return 1
        
        # Rank experiments
        ranked = rank_experiments(experiments)
        
        # Categorize by priority
        p0_threshold = config.get("metadata", {}).get("p0_threshold_ev_per_hour", 150.0)
        categorized = categorize_by_priority(ranked, p0_threshold)
        
        # Generate and save plan
        plan_obj = generate_plan(ranked, config)
        plan_path = save_plan(plan_obj, GENERATED_DIR)
        
        # Print summary
        print_summary(plan_obj, categorized)
        
        print(f"\n✅ [SUCCESS] Plan saved to: {plan_path}")
        print(f"📋 Plan ID: {plan_obj['plan_id']}")
        
        # Output JSON for Team Bus posting
        print("\n--- JSON OUTPUT FOR TEAM BUS ---")
        print(json.dumps(plan_obj, indent=2))
        
        return 0
        
    except FileNotFoundError as e:
        print(f"\n❌ [ERROR] Configuration file not found: {e}")
        return 1
    except yaml.YAMLError as e:
        print(f"\n❌ [ERROR] YAML parsing error: {e}")
        return 1
    except Exception as e:
        print(f"\n❌ [FATAL] Monetization Sprint failed: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
