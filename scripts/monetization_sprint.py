#!/usr/bin/env python3
"""
[A]iCan Dev Scientific Method – MergeProof Monetization Sprint Engine
Purpose: Calculate EV/hour for experiments and rank by priority with Bayesian learning

Enterprise Best Practices (2025):
- Salesforce Agentforce: Parallel testing, consumption-based pricing
- Google Vertex AI: Rapid evaluation framework, A/B testing automation
- AWS Bedrock: Cost allocation tags, real-time experimentation scaling
- Microsoft Research: Thompson Sampling for multi-armed bandit optimization

Framework: H0M + KIO + F²S² + KASD
SOP: v25.1 compliant
"""
from __future__ import annotations

import csv
import json
import sys
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional
import yaml  # type: ignore[import]

from scripts.monetization_paths import (
    generated_dir,
    legacy_results_log_path,
    resolve_config_path,
    resolve_results_log_path,
)

# Configuration paths
CONFIG_PATH = resolve_config_path()
GENERATED_DIR = generated_dir()
RESULTS_LOG = resolve_results_log_path()
LEGACY_RESULTS_LOG = legacy_results_log_path()


@dataclass
class Experiment:
    """Individual experiment with EV calculation and Bayesian learning."""
    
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


def load_config(config_path: Path) -> Dict[str, Any]:
    """Load YAML configuration file."""
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")
    
    with config_path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_experiments(config_path: Path) -> List[Experiment]:
    """Load experiments from YAML configuration.

    Supports both legacy schema (v1) and new schema (v2.1).
    """
    data = load_config(config_path)
    experiments_data = data.get("experiments", [])

    experiments: List[Experiment] = []
    for raw in experiments_data:
        # Detect schema version by checking for 'description' (v1) vs 'hypothesis' (v2.1)
        is_legacy = "description" in raw

        if is_legacy:
            # Legacy schema (v1) - direct mapping
            exp = Experiment(
                id=str(raw["id"]),
                channel=str(raw["channel"]),
                description=str(raw["description"]),
                time_cost_hours=float(raw["time_cost_hours"]),
                expected_leads=float(raw["expected_leads"]),
                prob_lead_to_call=float(raw.get("prob_lead_to_call", raw.get("prob_lead_to_subscriber", 0.1))),
                prob_call_to_deal=float(raw.get("prob_call_to_deal", 0.5)),
                avg_deal_revenue=float(raw.get("avg_deal_revenue", 1200.0)),
                cost_allocation_tag=str(raw.get("cost_allocation_tag", "UNTAGGED")),
                test_status=str(raw.get("test_status", "READY")),
            )
        else:
            # New schema (v2.1) - extract and convert
            exp = _convert_new_schema_to_experiment(raw)

        experiments.append(exp)

    return experiments


def _convert_new_schema_to_experiment(raw: Dict[str, Any]) -> Experiment:
    """Convert new YAML schema (v2.1) to Experiment object.

    Maps:
    - hypothesis -> description
    - channel.type -> channel
    - cost_tracking.time_cost_hours -> time_cost_hours
    - metrics targets -> probability estimates
    - offer.price_* -> avg_deal_revenue
    """
    # Extract basic fields
    exp_id = str(raw["id"])
    hypothesis = str(raw.get("hypothesis", "No hypothesis provided"))

    # Extract channel (can be string or nested object in v2.1)
    channel_obj = raw.get("channel", {})
    if isinstance(channel_obj, str):
        channel_type = channel_obj
    elif isinstance(channel_obj, dict):
        channel_type = str(channel_obj.get("type", "unknown"))
    else:
        channel_type = "unknown"

    # Extract cost tracking
    cost_tracking = raw.get("cost_tracking", {})
    time_cost_hours = float(cost_tracking.get("time_cost_hours", 1.0))

    # Extract metrics and estimate probabilities
    metrics = raw.get("metrics", {})
    primary_metrics = metrics.get("primary", metrics) if isinstance(metrics, dict) else metrics

    # Find specific metrics by key
    expected_leads = 30.0  # Default minimum sample size
    prob_lead_to_call = 0.05  # Conservative default
    prob_call_to_deal = 0.02  # Conservative default

    if isinstance(primary_metrics, list):
        for metric in primary_metrics:
            if not isinstance(metric, dict):
                continue
            key = metric.get("key", "")
            if key == "outreach_count":
                expected_leads = float(metric.get("target_min", 30))
            elif key in ["reply_rate", "positive_reply_rate"]:
                prob_lead_to_call = float(metric.get("target_min", 0.05))
            elif key in ["close_rate", "closed_won_count"]:
                close_val = metric.get("target_min", 0.02)
                prob_call_to_deal = float(close_val) if close_val < 1 else 0.02

    # Extract deal revenue from offer
    offer = raw.get("offer", {})
    avg_deal_revenue = 0.0

    # Try various pricing fields
    if "price_usd_flat" in offer:
        avg_deal_revenue = float(offer["price_usd_flat"])
    elif "price_usd_per_repo_per_month" in offer:
        # Assume 12-month contract for MRR
        monthly_price = float(offer["price_usd_per_repo_per_month"])
        avg_deal_revenue = monthly_price * 12
    elif "min_acv_usd" in offer:
        avg_deal_revenue = float(offer["min_acv_usd"])
    else:
        avg_deal_revenue = 1200.0  # Default fallback

    # Extract status
    status = str(raw.get("status", "idea"))

    # Map status to test_status
    # "idea" -> "READY", "running" -> "ACTIVE", "production" -> "ACTIVE"
    test_status_map = {
        "idea": "READY",
        "running": "ACTIVE",
        "candidate": "ACTIVE",
        "production": "ACTIVE",
        "pruned": "PRUNED"
    }
    test_status = test_status_map.get(status, "READY")

    # Generate cost allocation tag from product and ID
    product = str(raw.get("product", "unknown"))
    cost_allocation_tag = f"{product.upper()}_{exp_id[:20]}"

    return Experiment(
        id=exp_id,
        channel=channel_type,
        description=hypothesis[:200],  # Truncate if too long
        time_cost_hours=time_cost_hours,
        expected_leads=expected_leads,
        prob_lead_to_call=prob_lead_to_call,
        prob_call_to_deal=prob_call_to_deal,
        avg_deal_revenue=avg_deal_revenue,
        cost_allocation_tag=cost_allocation_tag,
        test_status=test_status,
    )


def load_historical_data(log_dir: Path) -> Dict[str, Dict[str, Any]]:
    """
    Load historical experiment outcomes from CSV log files.
    
    Returns:
        Dict mapping experiment_id to aggregated statistics
    """
    history: Dict[str, Dict[str, Any]] = {}
    
    # Find all log files
    log_files = sorted(log_dir.glob("monetization_log_*.csv"))
    
    if not log_files:
        return history
    
    for log_file in log_files:
        try:
            with log_file.open("r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    exp_id = row.get("experiment_id", "").strip()
                    if not exp_id:
                        continue
                    
                    # Handle ID aliasing (config vs CSV mismatch)
                    # Map CSV IDs to config IDs
                    id_mapping = {
                        "LINKEDIN_DMS": "LINKEDIN_DMS_WARM",
                        "WARM_EMAIL": "WARM_EMAIL_PROOF",
                        "HN_SHOW_MERGEPROOF": "HN_SHOW_MERGEPROOF",
                        "REDDIT_WEBDEV_MERGEPROOF": "REDDIT_WEBDEV_MERGEPROOF",
                    }
                    exp_id = id_mapping.get(exp_id, exp_id)
                    
                    if exp_id not in history:
                        history[exp_id] = {
                            "executions": 0,
                            "deals_closed": 0,
                            "revenue_realized": 0.0,
                            "time_spent_total": 0.0,
                        }
                    
                    history[exp_id]["executions"] += 1
                    try:
                        history[exp_id]["deals_closed"] += int(row.get("deals_closed", 0) or 0)
                        history[exp_id]["revenue_realized"] += float(row.get("revenue_realized", 0.0) or 0.0)
                        history[exp_id]["time_spent_total"] += float(row.get("time_spent_hours", 0.0) or 0.0)
                    except (ValueError, TypeError):
                        pass  # Handle empty or invalid values
        except Exception as e:
            print(f"[WARNING] Failed to load {log_file.name}: {e}", file=sys.stderr)
    
    if history:
        print(f"[INFO] Loaded historical data for {len(history)} experiments")
        for exp_id, data in history.items():
            print(f"  {exp_id}: {data['executions']} executions, {data['deals_closed']} deals, ${data['revenue_realized']:.2f} revenue")
    
    return history


def apply_bayesian_updates(
    experiments: List[Experiment],
    history: Dict[str, Dict[str, Any]]
) -> List[Experiment]:
    """
    Apply Bayesian updates to experiment probabilities based on historical data.
    
    Uses Beta-Binomial model:
    - Prior: Beta(α=1, β=1) - uniform prior
    - Posterior: Beta(α + successes, β + failures)
    - Updated probability = (α + successes) / (α + successes + β + failures)
    """
    updated_experiments = []
    
    for exp in experiments:
        if exp.id in history:
            hist = history[exp.id]
            executions = hist["executions"]
            deals_closed = hist["deals_closed"]
            
            if executions > 0:
                # Bayesian update for prob_call_to_deal (simplified: deals/executions)
                # Prior: Beta(1, 1) - uniform
                prior_alpha = 1
                prior_beta = 1
                
                successes = deals_closed
                failures = executions - deals_closed
                
                # Ensure non-negative
                successes = max(0, successes)
                failures = max(0, failures)
                
                # Posterior: Beta(α + successes, β + failures)
                posterior_alpha = prior_alpha + successes
                posterior_beta = prior_beta + failures
                
                # Updated probability (mean of posterior Beta distribution)
                updated_prob = posterior_alpha / (posterior_alpha + posterior_beta)
                
                # Update prob_call_to_deal (conservative: blend with prior)
                # Use 70% weight on learned value, 30% on original
                exp.prob_call_to_deal = 0.7 * updated_prob + 0.3 * exp.prob_call_to_deal
                
                # Update Thompson Sampling parameters
                exp.alpha = int(posterior_alpha)
                exp.beta = int(posterior_beta)
                
                print(f"[INFO] Bayesian update for {exp.id}: prob_call_to_deal = {exp.prob_call_to_deal:.3f} (from {executions} executions, {deals_closed} deals)")
        
        updated_experiments.append(exp)
    
    return updated_experiments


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
    config: Dict[str, Any],
    history: Dict[str, Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Generate execution plan with enterprise metadata."""
    if history is None:
        history = {}
    # Use utcnow() for compatibility (deprecated but works on all Python versions)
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

        "bayesian_updates_applied": len(history) > 0,
        "historical_data_count": len(history),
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


def write_log_template(output_dir: Path) -> Path:
    """Create CSV log template for today."""
    output_dir.mkdir(parents=True, exist_ok=True)
    
    today_str = datetime.utcnow().strftime("%Y%m%d")
    log_path = output_dir / f"monetization_log_{today_str}.csv"
    
    # Only create if it doesn't exist
    if not log_path.exists():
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
    
    return log_path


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
        
        # Load historical data and apply Bayesian updates
        history = load_historical_data(GENERATED_DIR)
        if history:
            experiments = apply_bayesian_updates(experiments, history)
            print("[INFO] Bayesian updates applied from historical data")
        
        # Rank experiments
        ranked = rank_experiments(experiments)
        
        # Categorize by priority
        p0_threshold = config.get("metadata", {}).get("p0_threshold_ev_per_hour", 150.0)
        categorized = categorize_by_priority(ranked, p0_threshold)
        
        # Generate and save plan
        plan_obj = generate_plan(ranked, config, history)
        plan_path = save_plan(plan_obj, GENERATED_DIR)
        
        # Create log template
        log_path = write_log_template(GENERATED_DIR)
        
        # Print summary
        print_summary(plan_obj, categorized)
        
        print(f"\n✅ [SUCCESS] Plan saved to: {plan_path}")
        print(f"📋 Plan ID: {plan_obj['plan_id']}")
        print(f"📝 Log template: {log_path}")
        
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
