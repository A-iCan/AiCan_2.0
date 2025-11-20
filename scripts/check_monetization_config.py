#!/usr/bin/env python3
"""
Monetization Config Validator
Guardrail: Ensures EXPERIMENTS_MERGEPROOF.yaml is valid and won't break the monetization engine

Runs as part of Scientific Gate CI workflow
"""

import sys
from pathlib import Path
from typing import Dict, List, Any

import yaml

CONFIG_PATH = Path("DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml")
REQUIRED_FIELDS = [
    "id",
    "channel",
    "description",
    "time_cost_hours",
    "expected_leads",
    "prob_lead_to_call",
    "prob_call_to_deal",
    "avg_deal_revenue",
]


def validate_yaml_structure(config: Dict[str, Any]) -> List[str]:
    """Validate YAML structure and return list of errors."""
    errors = []
    
    if "mergeproof" not in config:
        errors.append("Missing 'mergeproof' key at root level")
        return errors
    
    mergeproof = config["mergeproof"]
    
    if "experiments" not in mergeproof:
        errors.append("Missing 'experiments' list in 'mergeproof'")
        return errors
    
    experiments = mergeproof["experiments"]
    
    if not isinstance(experiments, list):
        errors.append("'experiments' must be a list")
        return errors
    
    if len(experiments) == 0:
        errors.append("'experiments' list is empty")
        return errors
    
    # Validate each experiment
    for i, exp in enumerate(experiments):
        exp_id = exp.get("id", f"experiment_{i}")
        
        # Check required fields
        for field in REQUIRED_FIELDS:
            if field not in exp:
                errors.append(f"Experiment '{exp_id}': Missing required field '{field}'")
        
        # Validate numeric fields
        numeric_fields = [
            "time_cost_hours",
            "expected_leads",
            "prob_lead_to_call",
            "prob_call_to_deal",
            "avg_deal_revenue",
        ]
        
        for field in numeric_fields:
            if field in exp:
                value = exp[field]
                if not isinstance(value, (int, float)):
                    errors.append(f"Experiment '{exp_id}': '{field}' must be numeric, got {type(value).__name__}")
                elif field.startswith("prob_"):
                    # Probabilities must be in [0, 1]
                    if not (0 <= value <= 1):
                        errors.append(f"Experiment '{exp_id}': '{field}' must be between 0 and 1, got {value}")
                elif field in ["time_cost_hours", "expected_leads", "avg_deal_revenue"]:
                    # These must be non-negative
                    if value < 0:
                        errors.append(f"Experiment '{exp_id}': '{field}' must be non-negative, got {value}")
    
    return errors


def main():
    """Main validation function."""
    print("=" * 60)
    print("MONETIZATION CONFIG VALIDATOR")
    print("=" * 60)
    print("")
    
    if not CONFIG_PATH.exists():
        print(f"❌ Config file not found: {CONFIG_PATH}")
        print("   This is a CRITICAL error - monetization engine will fail")
        sys.exit(1)
    
    try:
        with open(CONFIG_PATH, 'r') as f:
            config = yaml.safe_load(f)
    except yaml.YAMLError as e:
        print(f"❌ YAML parse error: {e}")
        print("   This is a CRITICAL error - monetization engine will fail")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error reading config: {e}")
        sys.exit(1)
    
    errors = validate_yaml_structure(config)
    
    if errors:
        print("❌ Validation FAILED:")
        print("")
        for error in errors:
            print(f"  - {error}")
        print("")
        print("This will break the monetization sprint engine.")
        print("Fix these errors before merging.")
        sys.exit(1)
    
    # Count experiments
    experiments = config.get("mergeproof", {}).get("experiments", [])
    print(f"✅ Config is valid")
    print(f"   Found {len(experiments)} experiments")
    print("")
    
    # Show summary
    print("📊 Experiment Summary:")
    for exp in experiments:
        exp_id = exp.get("id", "unknown")
        channel = exp.get("channel", "unknown")
        ev_per_hour = (
            (exp.get("expected_leads", 0) *
             exp.get("prob_lead_to_call", 0) *
             exp.get("prob_call_to_deal", 0) *
             exp.get("avg_deal_revenue", 0)) /
            exp.get("time_cost_hours", 1)
            if exp.get("time_cost_hours", 0) > 0 else 0
        )
        print(f"   - {exp_id}: {channel} (EV: ${ev_per_hour:.2f}/hr)")
    
    print("")
    print("✅ Validation complete - monetization engine ready")
    sys.exit(0)


if __name__ == "__main__":
    main()

