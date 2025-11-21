#!/usr/bin/env python3
"""
Log Monetization Experiment Outcome
Updates CSV + structured JSONL logs with actual results for adaptive loop

Usage:
    python3 scripts/log_outcome.py --id LINKEDIN_DMS_WARM --contacted 20 --responded 5 --calls 2 --deals 1 --revenue 1000 --time 1.5 --notes "Day 2 execution"
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, Optional

import yaml

LOG_DIR = Path("DevAge/monetization/_generated")
CONFIG_PATH = Path("DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml")
STRUCTURED_LOG = LOG_DIR / "experiment_results.jsonl"


def load_experiment_metadata(experiment_id: str) -> Dict[str, Any]:
    """Return experiment metadata (channel, description, etc.) from config."""
    if not CONFIG_PATH.exists():
        return {}
    try:
        with CONFIG_PATH.open("r", encoding="utf-8") as fh:
            data = yaml.safe_load(fh) or {}
    except yaml.YAMLError:
        return {}

    # Handle both schema formats: mergeproof.experiments (nested) or experiments (flat)
    experiments = data.get("mergeproof", {}).get("experiments")
    if not experiments:
        experiments = data.get("experiments", [])
    for exp in experiments:
        if str(exp.get("id")) == experiment_id:
            return exp
    return {}


def validate_payload(payload: Dict[str, Any]) -> None:
    """Validate payload structure before writing (GUARD: Prevent invalid entries)."""
    required_keys = {"ts", "experiment_id", "channel", "metrics", "samples"}
    missing = required_keys - payload.keys()
    if missing:
        raise ValueError(f"Payload missing required keys: {missing}")
    
    # Validate timestamp format (GUARD: Prevent timezone-less timestamps)
    ts = payload["ts"]
    if not isinstance(ts, str):
        raise ValueError(f"Timestamp must be string, got {type(ts)}")
    if not (ts.endswith("+00:00") or ts.endswith("Z") or "+" in ts):
        raise ValueError(f"Timestamp missing timezone: {ts}. Must include timezone (e.g., +00:00 or Z)")
    
    # Validate metrics structure
    metrics = payload.get("metrics", {})
    required_metrics = {"response_rate", "meeting_rate", "deal_rate", "revenue_per_contact", "revenue_total"}
    missing_metrics = required_metrics - metrics.keys()
    if missing_metrics:
        raise ValueError(f"Metrics missing keys: {missing_metrics}")
    
    # Validate samples structure
    samples = payload.get("samples", {})
    required_samples = {"contacted", "responded", "calls", "deals", "time_spent_hours"}
    missing_samples = required_samples - samples.keys()
    if missing_samples:
        raise ValueError(f"Samples missing keys: {missing_samples}")
    
    # GUARD: Warn if contacted is 0 (infrastructure experiments should use contacted=1 minimum)
    if samples.get("contacted", 0) == 0:
        print("⚠️  WARNING: contacted=0. Infrastructure experiments should use contacted=1 minimum.", file=sys.stderr)
        print("   This entry may fail Guardrail 0 validation.", file=sys.stderr)


def append_structured_log(
    *,
    experiment_id: str,
    channel: str,
    contacted: int,
    responded: int,
    calls: int,
    deals: int,
    revenue: float,
    time_spent: float,
    notes: str,
) -> None:
    """Write a JSONL entry consumed by dev_method/scientific pruner."""
    STRUCTURED_LOG.parent.mkdir(parents=True, exist_ok=True)
    
    # GUARD: Ensure timezone is always included (prevent recurrence of timestamp bug)
    ts = datetime.now(timezone.utc).isoformat()
    # Verify timezone is present
    if not (ts.endswith("+00:00") or "+" in ts):
        raise RuntimeError(f"Timestamp generation failed: missing timezone: {ts}")

    metrics = {
        "response_rate": (responded / contacted) if contacted else 0.0,
        "meeting_rate": (calls / contacted) if contacted else 0.0,
        "deal_rate": (deals / contacted) if contacted else 0.0,
        "revenue_per_contact": (revenue / contacted) if contacted else 0.0,
        "revenue_total": revenue,
    }
    samples = {
        "contacted": contacted,
        "responded": responded,
        "calls": calls,
        "deals": deals,
        "time_spent_hours": time_spent,
    }

    payload = {
        "ts": ts,
        "experiment_id": experiment_id,
        "channel": channel,
        "metrics": metrics,
        "samples": samples,
        "notes": notes,
    }
    
    # GUARD: Validate before writing
    validate_payload(payload)
    
    # Write entry
    with STRUCTURED_LOG.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(payload) + "\n")
    
    # GUARD: Self-verify after writing (prevent corruption)
    try:
        with STRUCTURED_LOG.open("r", encoding="utf-8") as fh:
            lines = fh.readlines()
            last_line = lines[-1].strip() if lines else ""
            if last_line:
                parsed = json.loads(last_line)
                if parsed.get("ts") != ts or parsed.get("experiment_id") != experiment_id:
                    raise RuntimeError("Self-verification failed: written entry doesn't match")
    except Exception as e:
        print(f"⚠️  WARNING: Self-verification failed: {e}", file=sys.stderr)
        # Don't fail, but warn


def log_outcome(
    experiment_id: str,
    contacted: int,
    responded: int = 0,
    calls: int = 0,
    deals: int = 0,
    revenue: float = 0.0,
    time_spent: float = 0.0,
    notes: str = ""
):
    """Log experiment outcome to CSV."""
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    metadata = load_experiment_metadata(experiment_id)
    channel = metadata.get("channel", experiment_id)

    # Find or create today's log file
    today = datetime.now().strftime("%Y%m%d")
    log_file = LOG_DIR / f"monetization_log_{today}.csv"
    
    # Check if file exists and has header
    file_exists = log_file.exists()
    
    with open(log_file, 'a', newline='') as f:
        fieldnames = [
            "date",
            "experiment_id",
            "channel",
            "time_spent_hours",
            "leads_contacted",
            "responses_received",
            "calls_booked",
            "deals_closed",
            "revenue_realized",
            "notes",
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        
        if not file_exists:
            writer.writeheader()
        
        writer.writerow({
            "date": datetime.now().isoformat(),
            "experiment_id": experiment_id,
            "channel": channel,
            "time_spent_hours": time_spent,
            "leads_contacted": contacted,
            "responses_received": responded,
            "calls_booked": calls,
            "deals_closed": deals,
            "revenue_realized": revenue,
            "notes": notes,
        })
    
    append_structured_log(
        experiment_id=experiment_id,
        channel=channel,
        contacted=contacted,
        responded=responded,
        calls=calls,
        deals=deals,
        revenue=revenue,
        time_spent=time_spent,
        notes=notes,
    )

    print(f"✅ Logged outcome to {log_file}")
    print(f"   Experiment: {experiment_id}")
    print(f"   Channel: {channel}")
    print(f"   Contacted: {contacted}, Responded: {responded}, Calls: {calls}, Deals: {deals}")
    print(f"   Revenue: ${revenue:.2f}, Time: {time_spent}h")
    
    # Calculate conversion rates
    if contacted > 0:
        lead_to_call = calls / contacted
        call_to_deal = deals / calls if calls > 0 else 0
        print(f"   P(Lead→Call): {lead_to_call:.1%}")
        print(f"   P(Call→Deal): {call_to_deal:.1%}")
        print(f"   ⚠️  n={contacted} {'✅ (n≥30)' if contacted >= 30 else '⚠️  (n<30, need more samples)'}")


def main():
    parser = argparse.ArgumentParser(description="Log monetization experiment outcome")
    parser.add_argument("--id", required=True, help="Experiment ID")
    parser.add_argument("--contacted", type=int, required=True, help="Number of leads contacted")
    parser.add_argument("--responded", type=int, default=0, help="Number of responses received")
    parser.add_argument("--calls", type=int, default=0, help="Number of calls booked")
    parser.add_argument("--deals", type=int, default=0, help="Number of deals closed")
    parser.add_argument("--revenue", type=float, default=0.0, help="Revenue realized ($)")
    parser.add_argument("--time", type=float, required=True, help="Time spent (hours)")
    parser.add_argument("--notes", default="", help="Additional notes")
    
    args = parser.parse_args()
    
    log_outcome(
        experiment_id=args.id,
        contacted=args.contacted,
        responded=args.responded,
        calls=args.calls,
        deals=args.deals,
        revenue=args.revenue,
        time_spent=args.time,
        notes=args.notes,
    )


if __name__ == "__main__":
    main()
