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

# Configuration paths
CONFIG_PATH = Path("DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml")
GENERATED_DIR = Path("DevAge/monetization/_generated")
RESULTS_LOG = Path("DevAge/monetization/_generated/experiment_results.jsonl")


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
                    # Auto-generate mapping from config to handle all experiments
                    # Also support common aliases
                    id_mapping = {
                        "LINKEDIN_DMS": "LINKEDIN_DMS_WARM",
                        "WARM_EMAIL": "WARM_EMAIL_PROOF",
                        "WARM_EMAIL_MERGEPROOF": "WARM_EMAIL_PROOF",
                        "HN_SHOW_MERGEPROOF": "HN_SHOW_MERGEPROOF",
                        "REDDIT_WEBDEV_MERGEPROOF": "REDDIT_WEBDEV_MERGEPROOF",
                        "TWITTER_X_TECH_THREAD": "TWITTER_X_TECH_THREAD",
                        "COLD_EMAIL_GENERIC": "COLD_EMAIL_GENERIC",
                    }
                    original_id = exp_id
                    exp_id = id_mapping.get(exp_id, exp_id)
                    
                    # Warn if mapping was used (helps identify mismatches)
                    if original_id != exp_id:
                        print(f"[WARNING] Mapped CSV ID '{original_id}' to config ID '{exp_id}'", file=sys.stderr)
                    
                    if exp_id not in history:
                        history[exp_id] = {
                            "executions": 0,
                            "leads_contacted": 0,
                            "leads_responded": 0,
                            "calls_booked": 0,
                            "deals_closed": 0,
                            "revenue_realized": 0.0,
                            "time_spent_total": 0.0,
                        }
                    
                    history[exp_id]["executions"] += 1
                    try:
                        history[exp_id]["leads_contacted"] += int(row.get("leads_contacted", 0) or 0)
                        history[exp_id]["leads_responded"] += int(row.get("leads_responded", 0) or 0)
                        history[exp_id]["calls_booked"] += int(row.get("calls_booked", 0) or 0)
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
            print(f"  {exp_id}: {data['executions']} executions, {data['leads_contacted']} leads, {data['calls_booked']} calls, {data['deals_closed']} deals, ${data['revenue_realized']:.2f} revenue")
    
    return history


def apply_bayesian_updates(
    experiments: List[Experiment],
    history: Dict[str, Dict[str, Any]],
    min_samples: int = 5
) -> List[Experiment]:
    """
    Apply Bayesian updates to experiment probabilities based on historical data.
    
    Uses Beta-Binomial model with proper funnel tracking:
    - P(lead→call): Beta(α + calls_booked, β + (leads_contacted - calls_booked))
    - P(call→deal): Beta(α + deals_closed, β + (calls_booked - deals_closed))
    
    Requires minimum sample size to prevent overfitting.
    Uses weighted priors for small samples.
    """
    updated_experiments = []
    
    for exp in experiments:
        if exp.id in history:
            hist = history[exp.id]
            executions = hist["executions"]
            leads_contacted = hist["leads_contacted"]
            calls_booked = hist["calls_booked"]
            deals_closed = hist["deals_closed"]
            
            # Skip if insufficient data
            if executions < min_samples:
                print(f"[INFO] Skipping Bayesian update for {exp.id}: only {executions} executions (need {min_samples})")
                updated_experiments.append(exp)
                continue
            
            # Prior: Beta(1, 1) - uniform
            prior_alpha = 1
            prior_beta = 1
            
            # Update prob_lead_to_call if we have leads data
            if leads_contacted > 0:
                successes_call = calls_booked
                failures_call = leads_contacted - calls_booked
                
                # Ensure non-negative
                successes_call = max(0, successes_call)
                failures_call = max(0, failures_call)
                
                # Posterior: Beta(α + successes, β + failures)
                posterior_alpha_call = prior_alpha + successes_call
                posterior_beta_call = prior_beta + failures_call
                
                # Updated probability (mean of posterior Beta distribution)
                updated_prob_call = posterior_alpha_call / (posterior_alpha_call + posterior_beta_call)
                
                # Use weighted update: more weight on prior for small samples
                # Weight = max(5, n) for prior, n for data
                prior_weight = max(5, leads_contacted)
                data_weight = leads_contacted
                total_weight = prior_weight + data_weight
                
                exp.prob_lead_to_call = (prior_weight * exp.prob_lead_to_call + data_weight * updated_prob_call) / total_weight
                
                # Bounds checking
                exp.prob_lead_to_call = max(0.0, min(1.0, exp.prob_lead_to_call))
                
                print(f"[INFO] Bayesian update for {exp.id}: prob_lead_to_call = {exp.prob_lead_to_call:.3f} (from {leads_contacted} leads, {calls_booked} calls)")
            
            # Update prob_call_to_deal if we have calls data
            if calls_booked > 0:
                successes_deal = deals_closed
                failures_deal = calls_booked - deals_closed
                
                # Ensure non-negative
                successes_deal = max(0, successes_deal)
                failures_deal = max(0, failures_deal)
                
                # Posterior: Beta(α + successes, β + failures)
                posterior_alpha_deal = prior_alpha + successes_deal
                posterior_beta_deal = prior_beta + failures_deal
                
                # Updated probability (mean of posterior Beta distribution)
                updated_prob_deal = posterior_alpha_deal / (posterior_alpha_deal + posterior_beta_deal)
                
                # Use weighted update: more weight on prior for small samples
                prior_weight = max(5, calls_booked)
                data_weight = calls_booked
                total_weight = prior_weight + data_weight
                
                exp.prob_call_to_deal = (prior_weight * exp.prob_call_to_deal + data_weight * updated_prob_deal) / total_weight
                
                # Bounds checking
                exp.prob_call_to_deal = max(0.0, min(1.0, exp.prob_call_to_deal))
                
                # Update Thompson Sampling parameters
                exp.alpha = int(posterior_alpha_deal)
                exp.beta = int(posterior_beta_deal)
                
                print(f"[INFO] Bayesian update for {exp.id}: prob_call_to_deal = {exp.prob_call_to_deal:.3f} (from {calls_booked} calls, {deals_closed} deals)")
            elif leads_contacted == 0 and calls_booked == 0:
                # Fallback: use old method if no funnel data available
                # This handles legacy CSV entries without leads/calls data
                if executions > 0:
                    successes = deals_closed
                    failures = executions - deals_closed
                    successes = max(0, successes)
                    failures = max(0, failures)
                    
                    posterior_alpha = prior_alpha + successes
                    posterior_beta = prior_beta + failures
                    updated_prob = posterior_alpha / (posterior_alpha + posterior_beta)
                    
                    # Very conservative: 50% weight on prior
                    prior_weight = max(10, executions)
                    data_weight = executions
                    total_weight = prior_weight + data_weight
                    
                    exp.prob_call_to_deal = (prior_weight * exp.prob_call_to_deal + data_weight * updated_prob) / total_weight
                    exp.prob_call_to_deal = max(0.0, min(1.0, exp.prob_call_to_deal))
                    
                    exp.alpha = int(posterior_alpha)
                    exp.beta = int(posterior_beta)
                    
                    print(f"[INFO] Bayesian update for {exp.id} (legacy): prob_call_to_deal = {exp.prob_call_to_deal:.3f} (from {executions} executions, {deals_closed} deals)")
        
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
    config: Dict[str, Any]
) -> Dict[str, Any]:
    """Generate execution plan with enterprise metadata."""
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
        
        "bayesian_updates_applied": True,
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
            # Get minimum sample size from config (default: 5)
            min_samples = config.get("thompson_sampling", {}).get("min_samples_before_pruning", 5)
            experiments = apply_bayesian_updates(experiments, history, min_samples=min_samples)
            print(f"[INFO] Bayesian updates applied from historical data (min_samples={min_samples})")
        
        # Rank experiments
        ranked = rank_experiments(experiments)
        
        # Categorize by priority
        p0_threshold = config.get("metadata", {}).get("p0_threshold_ev_per_hour", 150.0)
        categorized = categorize_by_priority(ranked, p0_threshold)
        
        # Generate and save plan
        plan_obj = generate_plan(ranked, config)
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
