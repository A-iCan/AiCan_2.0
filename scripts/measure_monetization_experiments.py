#!/usr/bin/env python3
"""
Monetization Experiment Measurement Tracker
Tracks actual conversion rates and updates probabilities based on real data

Scientific Method: n≥30 rule for statistical validity
"""

import csv
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

import yaml

CONFIG_PATH = Path("DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml")
LOG_DIR = Path("DevAge/monetization/_generated")
MIN_SAMPLES = 30  # Statistical validity threshold


def load_experiment_logs() -> Dict[str, List[Dict]]:
    """Load all experiment logs from CSV files."""
    logs = {}
    
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    
    for log_file in LOG_DIR.glob("monetization_log_*.csv"):
        with open(log_file, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                exp_id = row.get('experiment_id', '')
                if exp_id:
                    if exp_id not in logs:
                        logs[exp_id] = []
                    logs[exp_id].append(row)
    
    return logs


def calculate_conversion_rates(experiment_id: str, logs: List[Dict]) -> Dict[str, float]:
    """Calculate actual conversion rates from logs."""
    if not logs:
        return {}
    
    total_leads = sum(int(log.get('leads_contacted', 0) or 0) for log in logs)
    total_responses = sum(int(log.get('responses_received', 0) or 0) for log in logs)
    total_calls = sum(int(log.get('calls_booked', 0) or 0) for log in logs)
    total_deals = sum(int(log.get('deals_closed', 0) or 0) for log in logs)
    
    if total_leads == 0:
        return {}
    
    prob_lead_to_call = total_calls / total_leads if total_leads > 0 else 0.0
    prob_call_to_deal = total_deals / total_calls if total_calls > 0 else 0.0
    
    return {
        'n_samples': total_leads,
        'prob_lead_to_call': round(prob_lead_to_call, 3),
        'prob_call_to_deal': round(prob_call_to_deal, 3),
        'total_revenue': sum(float(log.get('revenue_realized', 0) or 0) for log in logs),
        'statistically_valid': total_leads >= MIN_SAMPLES
    }


def update_experiment_probabilities():
    """Update EXPERIMENTS_MERGEPROOF.yaml with actual conversion rates."""
    print("=" * 60)
    print("MONETIZATION EXPERIMENT MEASUREMENT TRACKER")
    print("=" * 60)
    print("")
    
    # Load current config
    with open(CONFIG_PATH, 'r') as f:
        config = yaml.safe_load(f)
    
    # Load experiment logs
    logs = load_experiment_logs()
    
    print(f"📊 Found logs for {len(logs)} experiments")
    print("")
    
    updates = []
    
    # Process each experiment
    # Handle both schema formats: mergeproof.experiments (nested) or experiments (flat)
    experiments = config.get('mergeproof', {}).get('experiments')
    if not experiments:
        experiments = config.get('experiments', [])
    for exp in experiments:
        exp_id = exp.get('id', '')
        if exp_id not in logs:
            print(f"⚠️  {exp_id}: No logs found")
            continue
        
        rates = calculate_conversion_rates(exp_id, logs[exp_id])
        if not rates:
            print(f"⚠️  {exp_id}: No data")
            continue
        
        n = rates['n_samples']
        prob_lead_to_call = rates['prob_lead_to_call']
        prob_call_to_deal = rates['prob_call_to_deal']
        valid = rates['statistically_valid']
        
        current_lead_to_call = exp.get('prob_lead_to_call', 0)
        current_call_to_deal = exp.get('prob_call_to_deal', 0)
        
        print(f"📈 {exp_id}:")
        print(f"   Samples: {n} {'✅ (n≥30)' if valid else '⚠️  (n<30)'}")
        print(f"   P(Lead→Call): {current_lead_to_call:.1%} → {prob_lead_to_call:.1%}")
        print(f"   P(Call→Deal): {current_call_to_deal:.1%} → {prob_call_to_deal:.1%}")
        print(f"   Total Revenue: ${rates['total_revenue']:.2f}")
        
        if valid:
            # Update probabilities
            exp['prob_lead_to_call'] = prob_lead_to_call
            exp['prob_call_to_deal'] = prob_call_to_deal
            updates.append(exp_id)
            print(f"   ✅ Updated probabilities")
        else:
            print(f"   ⚠️  Need {MIN_SAMPLES - n} more samples for statistical validity")
        
        print("")
    
    if updates:
        # Save updated config
        with open(CONFIG_PATH, 'w') as f:
            yaml.dump(config, f, default_flow_style=False, sort_keys=False)
        
        print(f"✅ Updated {len(updates)} experiments with validated probabilities")
        print(f"   Re-run monetization_sprint.py to get updated rankings")
    else:
        print("⚠️  No experiments have n≥30 samples yet")
        print("   Continue collecting data before updating probabilities")
    
    print("")
    print("=" * 60)


if __name__ == "__main__":
    try:
        update_experiment_probabilities()
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

