#!/usr/bin/env python3
"""
[A]iCan Dev Scientific Method – Monetization Sprint Engine (MergeProof)

This script reads EXPERIMENTS_MERGEPROOF.yaml, calculates EV/hour, and generates
a daily action plan and log template.
"""

import csv
import json
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any

import yaml  # type: ignore[import]

CONFIG_PATH = Path("DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml")
GENERATED_DIR = Path("DevAge/monetization/_generated")


@dataclass
class Experiment:
    id: str
    channel: str
    description: str
    time_cost_hours: float
    expected_leads: float
    prob_lead_to_call: float
    prob_call_to_deal: float
    avg_deal_revenue: float

    @property
    def expected_revenue(self) -> float:
        return (
            self.expected_leads
            * self.prob_lead_to_call
            * self.prob_call_to_deal
            * self.avg_deal_revenue
        )

    @property
    def ev_per_hour(self) -> float:
        if self.time_cost_hours <= 0:
            return 0.0
        return self.expected_revenue / self.time_cost_hours

    def to_plan_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "channel": self.channel,
            "time_cost_hours": self.time_cost_hours,
            "expected_revenue": round(self.expected_revenue, 2),
            "ev_per_hour": round(self.ev_per_hour, 2),
        }


def load_experiments(config_path: Path) -> List[Experiment]:
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")
    with config_path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    # Handle both old format (experiments at root) and new format (under mergeproof)
    if "mergeproof" in data and "experiments" in data["mergeproof"]:
        experiments_data = data["mergeproof"]["experiments"]
    elif "experiments" in data:
        experiments_data = data["experiments"]
    else:
        raise ValueError("No experiments found in config file")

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
            avg_deal_revenue=float(raw["avg_deal_revenue"]),
        )
        experiments.append(exp)
    return experiments


def rank_experiments(experiments: List[Experiment]) -> List[Experiment]:
    return sorted(
        experiments, key=lambda e: (e.ev_per_hour, e.expected_revenue), reverse=True
    )


def write_generated_files(experiments: List[Experiment]) -> None:
    GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    today_str = datetime.now().strftime("%Y%m%d")
    plan_path = GENERATED_DIR / f"monetization_plan_{today_str}.json"
    log_path = GENERATED_DIR / f"monetization_log_{today_str}.csv"

    plan_obj = {
        "ts": datetime.now().isoformat() + "Z",
        "kind": "monetization.plan",
        "plan_id": f"mergeproof_{today_str}",
        "experiments_ranked": [e.to_plan_dict() for e in experiments],
    }
    with plan_path.open("w", encoding="utf-8") as f:
        json.dump(plan_obj, f, indent=2)

    fieldnames = [
        "date",
        "experiment_id",
        "channel",
        "time_spent_hours",
        "deals_closed",
        "revenue_realized",
        "notes",
    ]
    with log_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

    print(f"✅ Plan written to: {plan_path}")
    print(f"✅ Log template written to: {log_path}")


def print_ranked_output(ranked: List[Experiment]) -> None:
    print("\n" + "=" * 80)
    print("MERGEProof MONETIZATION SPRINT - RANKED BY EV/HOUR")
    print("=" * 80)
    print(f"\nGenerated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

    for rank, exp in enumerate(ranked, 1):
        print(f"#{rank} - {exp.id}")
        print(f"  Channel: {exp.channel}")
        print(f"  Time: {exp.time_cost_hours} hours")
        print(f"  Expected Leads: {exp.expected_leads}")
        print(f"  Conversion: {exp.prob_lead_to_call*100:.0f}% → {exp.prob_call_to_deal*100:.0f}%")
        print(f"  Expected Revenue: ${exp.expected_revenue:,.2f}")
        print(f"  ⭐ EV/Hour: ${exp.ev_per_hour:,.2f}")
        print()


def main() -> int:
    try:
        experiments = load_experiments(CONFIG_PATH)
        ranked = rank_experiments(experiments)
        write_generated_files(ranked)
        print_ranked_output(ranked)
        print(f"[SUCCESS] Top 3 EV/hr experiments: {[e.id for e in ranked[:3]]}")
        return 0
    except Exception as e:
        print(f"[FATAL ERROR] Monetization Sprint Engine failed: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
