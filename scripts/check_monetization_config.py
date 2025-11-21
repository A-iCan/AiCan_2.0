#!/usr/bin/env python3
"""
Monetization Config Validator
Guardrail: Ensures EXPERIMENTS_MERGEPROOF.yaml is valid and won't break the monetization engine

Runs as part of Scientific Gate CI workflow
"""

import sys
from pathlib import Path
from typing import Dict, List, Any, Tuple

import yaml

CONFIG_PATH = Path("DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml")
# Required fields that must exist (either flat or derivable from nested structures)
# The sprint engine derives these from nested structures, so we check for derivability
REQUIRED_FIELDS = ["id"]  # Only id is strictly required

# Fields that must be derivable (either flat or from nested structures)
DERIVABLE_FIELDS = {
    "time_cost_hours": ["time_cost_hours", "cost_tracking.time_cost_hours"],
    "expected_leads": ["expected_leads", "metrics.outreach_count"],
    "prob_lead_to_call": ["prob_lead_to_call", "metrics.call_book_rate", "metrics.reply_rate"],
    "prob_call_to_deal": ["prob_call_to_deal", "metrics.close_rate"],
    "avg_deal_revenue": ["avg_deal_revenue", "offer.price_usd_flat", "offer.price_usd_per_repo_per_month"],
}


def validate_yaml_structure(config: Dict[str, Any]) -> Tuple[List[str], List[str]]:
    """Validate YAML structure and return (errors, warnings).
    
    Errors: Missing required fields or invalid values (block processing)
    Warnings: Missing derivable fields (sprint engine has defaults, so non-blocking)
    
    Accepts both schema formats:
    - mergeproof.experiments (nested, preferred)
    - experiments (flat at root, legacy)
    
    Matches monetization_sprint.py behavior for backward compatibility.
    """
    errors = []
    warnings = []
    
    # Try nested structure first (preferred)
    if "mergeproof" in config and isinstance(config["mergeproof"], dict):
        mergeproof = config["mergeproof"]
        if "experiments" in mergeproof:
            experiments = mergeproof["experiments"]
        else:
            errors.append("Missing 'experiments' list in 'mergeproof'")
            return errors
    # Fall back to flat structure (legacy, matches sprint engine)
    elif "experiments" in config:
        experiments = config["experiments"]
    else:
        errors.append("Missing 'experiments' list (expected either 'mergeproof.experiments' or 'experiments' at root)")
        return errors
    
    if not isinstance(experiments, list):
        errors.append("'experiments' must be a list")
        return errors
    
    if len(experiments) == 0:
        errors.append("'experiments' list is empty")
        return errors
    
    # Validate each experiment
    for i, exp in enumerate(experiments):
        exp_id = exp.get("id", f"experiment_{i}")
        
        # Check required fields (must exist)
        for field in REQUIRED_FIELDS:
            if field not in exp:
                errors.append(f"Experiment '{exp_id}': Missing required field '{field}'")
        
        # Check derivable fields (must exist either flat or in nested structures)
        for field, possible_paths in DERIVABLE_FIELDS.items():
            derivable = False
            value = None
            
            # Check flat field first
            if field in exp:
                derivable = True
                value = exp[field]
            else:
                # Check nested structures
                for path in possible_paths:
                    if path.startswith("metrics."):
                        # Metrics path (e.g., "metrics.outreach_count" means find key="outreach_count" in metrics)
                        metric_key = path.split(".", 1)[1]  # "outreach_count"
                        metrics = exp.get("metrics")
                        if isinstance(metrics, list):
                            # Flat metrics list
                            for metric in metrics:
                                if isinstance(metric, dict) and metric.get("key") == metric_key:
                                    derivable = True
                                    value = metric.get("target_min") or metric.get("target_max")
                                    break
                        elif isinstance(metrics, dict):
                            # Nested metrics dict (primary, guardrails, etc.)
                            # Check primary section first (most common)
                            primary = metrics.get("primary", [])
                            if isinstance(primary, list):
                                for metric in primary:
                                    if isinstance(metric, dict) and metric.get("key") == metric_key:
                                        derivable = True
                                        value = metric.get("target_min") or metric.get("target_max")
                                        break
                            # Also check other sections if primary didn't have it
                            if not derivable:
                                for section_name, section in metrics.items():
                                    if section_name == "primary":
                                        continue  # Already checked
                                    if isinstance(section, list):
                                        for metric in section:
                                            if isinstance(metric, dict) and metric.get("key") == metric_key:
                                                derivable = True
                                                value = metric.get("target_min") or metric.get("target_max")
                                                break
                                        if derivable:
                                            break
                    elif "." in path:
                        # Nested path (e.g., "cost_tracking.time_cost_hours", "offer.price_usd_per_repo_per_month")
                        parts = path.split(".")
                        current = exp
                        for part in parts:
                            if isinstance(current, dict) and part in current:
                                current = current[part]
                            else:
                                current = None
                                break
                        if current is not None:
                            derivable = True
                            value = current
                            break
                    else:
                        # Simple flat key
                        if path in exp:
                            derivable = True
                            value = exp[path]
                            break
            
            if not derivable:
                # Warn but don't fail - sprint engine has defaults for all derivable fields
                # This allows experiments to be processed even if some fields are missing
                warnings.append(
                    f"Experiment '{exp_id}': Cannot derive '{field}' from any of: {', '.join(possible_paths)} "
                    f"(will use sprint engine default)"
                )
            elif value is not None:
                # Validate numeric value if found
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
    
    return errors, warnings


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
    
    errors, warnings = validate_yaml_structure(config)
    
    # Show warnings first (non-blocking)
    if warnings:
        print("⚠️  Validation WARNINGS (non-blocking, sprint engine has defaults):")
        print("")
        for warning in warnings:
            print(f"  - {warning}")
        print("")
    
    # Errors are blocking
    if errors:
        print("❌ Validation FAILED:")
        print("")
        for error in errors:
            print(f"  - {error}")
        print("")
        print("This will break the monetization sprint engine.")
        print("Fix these errors before merging.")
        sys.exit(1)
    
    # Count experiments (handle both schema formats)
    experiments = config.get("mergeproof", {}).get("experiments", [])
    if not experiments:
        experiments = config.get("experiments", [])
    
    if warnings:
        print(f"⚠️  Config has warnings but is processable")
    else:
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

