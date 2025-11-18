#!/usr/bin/env python3
"""
monetization_sprint.py

[A]iCan Dev Scientific Method – MergeProof Monetization Sprint Engine

* Treats each outbound channel as a hypothesis.
* Uses EV/hour (expected revenue per hour) as the objective.
* Outputs:
  * Ranked console plan
  * JSON plan file
  * CSV log template (for tracking real outcomes)

Config: DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml
"""

from __future__ import annotations

import csv
import json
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
            "description": self.description,
            "time_cost_hours": self.time_cost_hours,
            "expected_leads": self.expected_leads,
            "prob_lead_to_call": self.prob_lead_to_call,
            "prob_call_to_deal": self.prob_call_to_deal,
            "avg_deal_revenue": self.avg_deal_revenue,
            "expected_revenue": round(self.expected_revenue, 2),
            "ev_per_hour": round(self.ev_per_hour, 2),
        }


def load_experiments(config_path: Path) -> List[Experiment]:
    if not config_path.exists():
        raise FileNotFoundError(
            f"Config file not found: {config_path}. "
            "Create DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml first."
        )

    with config_path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    experiments_data = data.get("experiments", [])
    experiments: List[Experiment] = []

    for raw in experiments_data:
        try:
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
        except KeyError as e:
            raise ValueError(
                f"Missing required field {e} in experiment config: {raw}"
            ) from e

    if not experiments:
        raise ValueError("No experiments defined in config.")

    return experiments


def rank_experiments(experiments: List[Experiment]) -> List[Experiment]:
    # Sort by EV/hour descending, then by expected_revenue descending
    return sorted(
        experiments,
        key=lambda e: (e.ev_per_hour, e.expected_revenue),
        reverse=True,
    )


def print_plan(experiments: List[Experiment]) -> None:
    print("\n[A]iCan Monetization Sprint – MergeProof")
    print("=======================================\n")
    print("Ranked by EV/hour (expected revenue per hour of your time):\n")

    for idx, exp in enumerate(experiments, start=1):
        print(f"{idx}. [{exp.id}] {exp.channel}")
        print(f"   Description      : {exp.description}")
        print(f"   Time cost (hrs)  : {exp.time_cost_hours:.2f}")
        print(f"   Expected leads   : {exp.expected_leads:.1f}")
        print(f"   P(lead → call)   : {exp.prob_lead_to_call:.2f}")
        print(f"   P(call → deal)   : {exp.prob_call_to_deal:.2f}")
        print(f"   Avg deal revenue : ${exp.avg_deal_revenue:,.2f}")
        print(f"   Expected revenue : ${exp.expected_revenue:,.2f}")
        print(f"   EV/hour          : ${exp.ev_per_hour:,.2f}\n")

    print(
        "Pick the top 1–3 experiments that fit the hours you actually have TODAY, "
        "run them, and log real outcomes in the generated CSV."
    )


def write_generated_files(experiments: List[Experiment]) -> None:
    GENERATED_DIR.mkdir(parents=True, exist_ok=True)

    today_str = datetime.utcnow().strftime("%Y%m%d")

    plan_path = GENERATED_DIR / f"monetization_plan_{today_str}.json"
    log_path = GENERATED_DIR / f"monetization_log_{today_str}.csv"

    # JSON plan
    plan_obj = {
        "ts": datetime.utcnow().isoformat() + "Z",
        "kind": "monetization.plan",
        "plan_id": f"mergeproof_{today_str}",
        "experiments_ranked": [e.to_plan_dict() for e in experiments],
        "notes": (
            "Generated by monetization_sprint.py using EV/hour ranking. "
            "Use the CSV log to record real outcomes and update the YAML config over time."
        ),
    }

    with plan_path.open("w", encoding="utf-8") as f:
        json.dump(plan_obj, f, indent=2)

    # CSV log template
    fieldnames = [
        "date",
        "experiment_id",
        "channel",
        "description",
        "time_spent_hours",
        "leads_contacted",
        "leads_responded",
        "calls_booked",
        "deals_closed",
        "revenue_realized",
        "notes",
    ]

    with log_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

    print(f"\n[INFO] Wrote plan JSON to: {plan_path}")
    print(f"[INFO] Wrote log CSV template to: {log_path}\n")


def main() -> None:
    experiments = load_experiments(CONFIG_PATH)
    ranked = rank_experiments(experiments)
    print_plan(ranked)
    write_generated_files(ranked)


if __name__ == "__main__":
    main()
