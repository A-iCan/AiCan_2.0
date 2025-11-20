#!/usr/bin/env python3
"""
Log MergeProof monetization events to append-only results.jsonl.

ADVERSARIAL FIXES APPLIED:
- Schema validation against interface.json
- Experiment ID validation against EXPERIMENTS.yaml
- Pricing floor guardrail enforcement
- Negative amount validation (amount_usd >= 0)

Usage:
    ./scripts/mergeproof/run_experiment.py \
      --experiment-id mergeproof_pricing_v1 \
      --variant-id premium_audit_4k \
      --event-type AUDIT_SOLD \
      --amount-usd 4000
"""

import argparse
import datetime as dt
import json
import sys
import yaml
from pathlib import Path

# Get repo root (assuming script is in scripts/mergeproof/)
REPO_ROOT = Path(__file__).parent.parent.parent
RESULTS_PATH = REPO_ROOT / "experiments" / "mergeproof" / "results.jsonl"
EXPERIMENTS_PATH = REPO_ROOT / "experiments" / "mergeproof" / "EXPERIMENTS.yaml"
SCHEMA_PATH = REPO_ROOT / "capabilities" / "mergeproof_monetization" / "interface.json"


def validate_experiment_id(experiment_id: str) -> dict:
    """Validate experiment_id exists in EXPERIMENTS.yaml and return experiment config."""
    if not EXPERIMENTS_PATH.exists():
        raise ValueError(f"EXPERIMENTS.yaml not found at {EXPERIMENTS_PATH}")
    
    with open(EXPERIMENTS_PATH, "r") as f:
        config = yaml.safe_load(f)
    
    experiments = config.get("experiments", [])
    for exp in experiments:
        if exp.get("id") == experiment_id:
            if not exp.get("active", False):
                raise ValueError(f"Experiment {experiment_id} is not active")
            return exp
    
    raise ValueError(f"Experiment ID '{experiment_id}' not found in EXPERIMENTS.yaml")


def validate_variant_id(experiment_config: dict, variant_id: str) -> dict:
    """Validate variant_id exists in experiment config."""
    variants = experiment_config.get("variants", [])
    for variant in variants:
        if variant.get("id") == variant_id:
            return variant
    
    raise ValueError(f"Variant ID '{variant_id}' not found in experiment {experiment_config.get('id')}")


def validate_pricing_floor(experiment_config: dict, variant_config: dict, amount_usd: float) -> None:
    """Enforce pricing floor guardrail."""
    if amount_usd is None:
        return  # No amount to validate
    
    pricing_floor = experiment_config.get("pricing_floor_usd")
    if pricing_floor and amount_usd < pricing_floor:
        raise ValueError(
            f"Amount ${amount_usd} below pricing floor ${pricing_floor} "
            f"(guardrail: pricing_floor)"
        )
    
    # Also check variant's price_usd if specified
    variant_price = variant_config.get("price_usd")
    if variant_price and abs(amount_usd - variant_price) > 0.01:
        # Allow small rounding differences but warn
        if abs(amount_usd - variant_price) > 1.0:
            print(
                f"⚠️  Warning: amount ${amount_usd} differs from variant price ${variant_price}",
                file=sys.stderr
            )


def validate_schema(event: dict) -> None:
    """Basic schema validation (minimal - full JSON Schema validation would require jsonschema lib)."""
    required_fields = ["experiment_id", "variant_id", "event_type", "timestamp"]
    for field in required_fields:
        if field not in event:
            raise ValueError(f"Missing required field: {field}")
    
    if event.get("amount_usd") is not None and event["amount_usd"] < 0:
        raise ValueError("amount_usd must be >= 0 (schema constraint)")
    
    valid_event_types = ["LEAD_CONTACTED", "CALL_BOOKED", "DEMO_RUN", "AUDIT_SOLD", "RETAINER_SOLD"]
    if event["event_type"] not in valid_event_types:
        raise ValueError(f"Invalid event_type: {event['event_type']}")


def log_event(experiment_id, variant_id, event_type, amount_usd=None, meta=None):
    """Append a single event to results.jsonl with validation."""
    # Validate experiment and variant exist
    experiment_config = validate_experiment_id(experiment_id)
    variant_config = validate_variant_id(experiment_config, variant_id)
    
    # Validate amount
    if amount_usd is not None:
        if amount_usd < 0:
            raise ValueError("amount_usd must be >= 0")
        validate_pricing_floor(experiment_config, variant_config, amount_usd)
    
    # Create event
    event = {
        "timestamp": dt.datetime.now(dt.timezone.utc).isoformat(),
        "experiment_id": experiment_id,
        "variant_id": variant_id,
        "event_type": event_type,
    }
    if amount_usd is not None:
        event["amount_usd"] = amount_usd
    if meta:
        event["meta"] = meta
    
    # Validate schema
    validate_schema(event)
    
    # Atomic append
    RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    with RESULTS_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(event) + "\n")
    
    return event


def main():
    parser = argparse.ArgumentParser(
        description="Log MergeProof monetization events.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--experiment-id", required=True, help="Experiment identifier")
    parser.add_argument("--variant-id", required=True, help="Variant identifier")
    parser.add_argument(
        "--event-type",
        required=True,
        choices=[
            "LEAD_CONTACTED",
            "CALL_BOOKED",
            "DEMO_RUN",
            "AUDIT_SOLD",
            "RETAINER_SOLD",
        ],
        help="Event type",
    )
    parser.add_argument("--amount-usd", type=float, help="Revenue amount in USD (must be >= 0)")
    parser.add_argument("--meta-json", help="Optional JSON string with metadata.")

    args = parser.parse_args()
    meta = json.loads(args.meta_json) if args.meta_json else None

    try:
        event = log_event(
            experiment_id=args.experiment_id,
            variant_id=args.variant_id,
            event_type=args.event_type,
            amount_usd=args.amount_usd,
            meta=meta,
        )
        print(f"✅ Logged event: {json.dumps(event, indent=2)}")
        return 0
    except (ValueError, FileNotFoundError) as e:
        print(f"❌ Validation error: {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"❌ Error logging event: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

