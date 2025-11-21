#!/usr/bin/env python3
"""
Monetization Config Validator
Guardrail: Ensures EXPERIMENTS_MERGEPROOF.yaml is valid and won't break the monetization engine

Runs as part of Scientific Gate CI workflow

Supports both schema versions:
  - v1 (legacy): config["mergeproof"]["experiments"] with simple fields
  - v2.1 (current): config["experiments"] with nested objects
"""

import sys
from pathlib import Path
from typing import Dict, List, Any

import yaml

CONFIG_PATH = Path("DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml")

# Schema v1 (legacy) required fields
V1_REQUIRED_FIELDS = [
    "id",
    "channel",
    "description",
    "time_cost_hours",
    "expected_leads",
    "prob_lead_to_call",
    "prob_call_to_deal",
    "avg_deal_revenue",
]

# Schema v2.1 (current) required fields
V2_REQUIRED_FIELDS = [
    "id",
    "hypothesis",
    "product",
    "offer",
    "channel",
    "metrics",
    "cost_tracking",
    "status",
]


def validate_yaml_structure(config: Dict[str, Any]) -> List[str]:
    """Validate YAML structure and return list of errors.

    Auto-detects schema version and validates accordingly.
    """
    errors = []

    # Detect schema version
    # v1: config["mergeproof"]["experiments"]
    # v2.1: config["experiments"]
    if "experiments" in config:
        # Schema v2.1 (current)
        experiments = config["experiments"]
        schema_version = "v2.1"
    elif "mergeproof" in config and "experiments" in config["mergeproof"]:
        # Schema v1 (legacy)
        experiments = config["mergeproof"]["experiments"]
        schema_version = "v1"
    else:
        errors.append("Missing 'experiments' list - expected at root level (v2.1) or under 'mergeproof' (v1 legacy)")
        return errors
    
    if not isinstance(experiments, list):
        errors.append("'experiments' must be a list")
        return errors

    if len(experiments) == 0:
        errors.append("'experiments' list is empty")
        return errors

    # Validate each experiment based on schema version
    required_fields = V1_REQUIRED_FIELDS if schema_version == "v1" else V2_REQUIRED_FIELDS

    for i, exp in enumerate(experiments):
        exp_id = exp.get("id", f"experiment_{i}")

        # Detect experiment schema (v1 has 'description', v2.1 has 'hypothesis')
        exp_is_v1 = "description" in exp
        exp_is_v2 = "hypothesis" in exp

        if not exp_is_v1 and not exp_is_v2:
            errors.append(f"Experiment '{exp_id}': Cannot determine schema version (missing both 'description' and 'hypothesis')")
            continue

        # Check required fields for this experiment's schema
        exp_required = V1_REQUIRED_FIELDS if exp_is_v1 else V2_REQUIRED_FIELDS

        for field in exp_required:
            # Allow flexibility for v1 schema: prob_lead_to_subscriber can substitute for prob_lead_to_call
            if field == "prob_lead_to_call" and "prob_lead_to_subscriber" in exp:
                continue  # Alternative field present

            if field not in exp:
                schema_label = "v1" if exp_is_v1 else "v2.1"
                # Make prob_call_to_deal optional (can be inferred)
                if field == "prob_call_to_deal" and exp_is_v1:
                    continue  # Optional field
                errors.append(f"Experiment '{exp_id}' ({schema_label}): Missing required field '{field}'")

        # Validate numeric fields for v1 schema
        if exp_is_v1:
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

        # Validate v2.1 schema structure
        elif exp_is_v2:
            # Check nested objects exist
            if "channel" in exp and not isinstance(exp["channel"], dict):
                errors.append(f"Experiment '{exp_id}' (v2.1): 'channel' must be an object, got {type(exp['channel']).__name__}")

            if "offer" in exp and not isinstance(exp["offer"], dict):
                errors.append(f"Experiment '{exp_id}' (v2.1): 'offer' must be an object, got {type(exp['offer']).__name__}")

            if "cost_tracking" in exp:
                if not isinstance(exp["cost_tracking"], dict):
                    errors.append(f"Experiment '{exp_id}' (v2.1): 'cost_tracking' must be an object")
                else:
                    # Validate time_cost_hours in cost_tracking
                    time_cost = exp["cost_tracking"].get("time_cost_hours")
                    if time_cost is not None and not isinstance(time_cost, (int, float)):
                        errors.append(f"Experiment '{exp_id}' (v2.1): 'cost_tracking.time_cost_hours' must be numeric")

            # Validate status is valid
            valid_statuses = ["idea", "running", "candidate", "production", "pruned"]
            if "status" in exp and exp["status"] not in valid_statuses:
                errors.append(f"Experiment '{exp_id}' (v2.1): 'status' must be one of {valid_statuses}, got '{exp['status']}'")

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
    
    # Count experiments (support both schemas)
    if "experiments" in config:
        experiments = config["experiments"]
        schema_label = "v2.1 (current)"
    else:
        experiments = config.get("mergeproof", {}).get("experiments", [])
        schema_label = "v1 (legacy)"

    print(f"✅ Config is valid")
    print(f"   Schema: {schema_label}")
    print(f"   Found {len(experiments)} experiments")
    print("")

    # Show summary
    print("📊 Experiment Summary:")
    for exp in experiments:
        exp_id = exp.get("id", "unknown")

        # Handle both schema versions for display
        if "description" in exp:
            # v1 schema
            channel = exp.get("channel", "unknown")
            ev_per_hour = (
                (exp.get("expected_leads", 0) *
                 exp.get("prob_lead_to_call", 0) *
                 exp.get("prob_call_to_deal", 0) *
                 exp.get("avg_deal_revenue", 0)) /
                exp.get("time_cost_hours", 1)
                if exp.get("time_cost_hours", 0) > 0 else 0
            )
            status = exp.get("status", "idea")
        else:
            # v2.1 schema
            channel_obj = exp.get("channel", {})
            channel = channel_obj.get("type", "unknown") if isinstance(channel_obj, dict) else str(channel_obj)
            status = exp.get("status", "idea")
            # EV calculation not available in v2.1 (would need monetization_sprint.py logic)
            ev_per_hour = "N/A"

        if isinstance(ev_per_hour, (int, float)):
            print(f"   - {exp_id}: {channel} [{status}] (EV: ${ev_per_hour:.2f}/hr)")
        else:
            print(f"   - {exp_id}: {channel} [{status}]")

    print("")
    print("✅ Validation complete - monetization engine ready")
    sys.exit(0)


if __name__ == "__main__":
    main()

