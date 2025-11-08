#!/usr/bin/env python3
# scripts/usage_events.py
"""
Emit billing/analytics events to STDOUT (picked by Actions logs or Cloud Run logger).
Structure is Stripe-friendly for metered billing.
"""
import json
import os
import sys
import time
from typing import Any, Dict


def usage_event(event: Dict[str, Any]) -> None:
    """
    Emit a single billing/analytics event to STDOUT.
    Structure is Stripe-friendly for metered billing.
    """
    base = {
        "ts": int(time.time()),
        "service": "aican-bridge",
        "schema": "usage.v1",
    }
    base.update(event)
    print("USAGE_EVENT " + json.dumps(base), flush=True)


if __name__ == "__main__":
    # quick manual test
    usage_event(
        {
            "event_type": "directive.accepted",
            "agent_id": "AutonomousCodeImprover",
            "correlation_id": "dev-test",
            "unit": "automation",
            "quantity": 1,
            "pr_number": 106,
            "confidence": 0.99,
        }
    )
