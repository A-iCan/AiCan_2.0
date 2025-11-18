#!/usr/bin/env python3
"""
[A]iCan Dev Scientific Method – Monetization Sprint Engine (MergeProof)

This script reads EXPERIMENTS_MERGEPROOF.yaml, calculates EV/hour, and generates
a daily action plan and log template.

ENHANCED: Now includes Bayesian feedback loop - reads historical CSV data to update
probabilities based on real outcomes, completing the scientific method.
"""

import csv
import json
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional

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


def load_historical_data() -> Dict[str, Dict[str, Any]]:
    """Load historical outcomes from CSV log files (Bayesian feedback loop)."""
    historical = {}
    log_dir = GENERATED_DIR
    
    if not log_dir.exists():
        return historical
    
    # Find all CSV log files
    csv_files = sorted(log_dir.glob("monetization_log_*.csv"))
    
    for csv_file in csv_files:
        try:
            with csv_file.open("r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    exp_id = row.get("experiment_id", "")
                    if not exp_id or exp_id == "experiment_id":
                        continue
                    
                    if exp_id not in historical:
                        historical[exp_id] = {
                            "total_time": 0.0,
                            "total_deals": 0,
                            "total_revenue": 0.0,
                            "executions": 0,
                        }
                    
                    # Aggregate data
                    time_spent = float(row.get("time_spent_hours", 0) or 0)
                    deals = int(row.get("deals_closed", 0) or 0)
                    revenue = float(row.get("revenue_realized", 0) or 0)
                    
                    historical[exp_id]["total_time"] += time_spent
                    historical[exp_id]["total_deals"] += deals
                    historical[exp_id]["total_revenue"] += revenue
                    historical[exp_id]["executions"] += 1
        except Exception as e:
            print(f"[WARNING] Failed to read {csv_file}: {e}", file=sys.stderr)
    
    return historical


def bayesian_update_probability(
    prior: float, observed_successes: int, observed_trials: int, alpha: float = 1.0, beta: float = 1.0
) -> float:
    """
    Bayesian update of probability using Beta-Binomial model.
    
    Uses Beta distribution as conjugate prior for binomial likelihood.
    Returns posterior mean (expected probability).
    
    Args:
        prior: Prior probability estimate
        observed_successes: Number of successful outcomes
        observed_trials: Total number of trials
        alpha: Beta distribution alpha parameter (default 1.0 = uniform prior)
        beta: Beta distribution beta parameter (default 1.0 = uniform prior)
    
    Returns:
        Updated probability (posterior mean)
    """
    if observed_trials == 0:
        return prior  # No data, return prior
    
    # Beta-Binomial posterior: Beta(alpha + successes, beta + failures)
    posterior_alpha = alpha + observed_successes
    posterior_beta = beta + (observed_trials - observed_successes)
    
    # Posterior mean
    posterior_mean = posterior_alpha / (posterior_alpha + posterior_beta)
    
    # Weighted average: blend prior and posterior based on data strength
    # More data = more weight on posterior
    data_weight = min(observed_trials / 10.0, 1.0)  # Full weight after 10 trials
    updated = (1 - data_weight) * prior + data_weight * posterior_mean
    
    return updated


def update_experiment_from_history(
    exp: Experiment, historical: Dict[str, Dict[str, Any]]
) -> Experiment:
    """Update experiment probabilities based on historical outcomes (Bayesian learning)."""
    hist = historical.get(exp.id, {})
    
    if hist.get("executions", 0) == 0:
        return exp  # No historical data, return original
    
    # Calculate actual conversion rates from history
    total_time = hist.get("total_time", 0)
    total_deals = hist.get("total_deals", 0)
    executions = hist.get("executions", 0)
    
    if executions > 0 and total_time > 0:
        # Estimate actual leads from time spent (assuming consistent time per lead)
        estimated_leads = (total_time / exp.time_cost_hours) * exp.expected_leads
        
        if estimated_leads > 0:
            # Calculate actual conversion: deals / estimated_leads
            actual_deal_rate = total_deals / estimated_leads
            
            # Bayesian update for prob_call_to_deal
            updated_prob_deal = bayesian_update_probability(
                exp.prob_call_to_deal,
                total_deals,
                int(estimated_leads),
            )
            
            # Update experiment with learned probability
            # Create new experiment with updated probability
            return Experiment(
                id=exp.id,
                channel=exp.channel,
                description=exp.description,
                time_cost_hours=exp.time_cost_hours,
                expected_leads=exp.expected_leads,
                prob_lead_to_call=exp.prob_lead_to_call,  # Keep original (harder to measure)
                prob_call_to_deal=updated_prob_deal,  # Updated from data
                avg_deal_revenue=exp.avg_deal_revenue,
            )
    
    return exp


def load_experiments(config_path: Path, use_history: bool = True) -> List[Experiment]:
    """Load experiments from YAML, optionally updating with historical data."""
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
    
    # Apply Bayesian updates from historical data
    if use_history:
        historical = load_historical_data()
        if historical:
            print(f"[INFO] Loaded historical data for {len(historical)} experiments")
            experiments = [update_experiment_from_history(exp, historical) for exp in experiments]
    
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
        "bayesian_updates_applied": len(load_historical_data()) > 0,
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


def print_ranked_output(ranked: List[Experiment], historical_applied: bool = False) -> None:
    print("\n" + "=" * 80)
    print("MERGEProof MONETIZATION SPRINT - RANKED BY EV/HOUR")
    if historical_applied:
        print("(Bayesian updates applied from historical data)")
    print("=" * 80)
    print(f"\nGenerated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

    for rank, exp in enumerate(ranked, 1):
        print(f"#{rank} - {exp.id}")
        print(f"  Channel: {exp.channel}")
        print(f"  Time: {exp.time_cost_hours} hours")
        print(f"  Expected Leads: {exp.expected_leads}")
        print(f"  Conversion: {exp.prob_lead_to_call*100:.0f}% → {exp.prob_call_to_deal*100:.1f}%")
        print(f"  Expected Revenue: ${exp.expected_revenue:,.2f}")
        print(f"  ⭐ EV/Hour: ${exp.ev_per_hour:,.2f}")
        print()


def main() -> int:
    try:
        historical = load_historical_data()
        experiments = load_experiments(CONFIG_PATH, use_history=True)
        ranked = rank_experiments(experiments)
        write_generated_files(ranked)
        print_ranked_output(ranked, historical_applied=len(historical) > 0)
        print(f"[SUCCESS] Top 3 EV/hr experiments: {[e.id for e in ranked[:3]]}")
        if historical:
            print(f"[INFO] Bayesian updates applied from {len(historical)} experiments with historical data")
        return 0
    except Exception as e:
        print(f"[FATAL ERROR] Monetization Sprint Engine failed: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
