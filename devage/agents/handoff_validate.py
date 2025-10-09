#!/usr/bin/env python3
"""
Handoff validation with compiled schema + sampling
Addresses OUTCOME_LOCK_MLP_HANDOFF_VALIDATE_1759775301 ROLLBACK
"""
import time, json, uuid, random
from pathlib import Path
from datetime import datetime
import fastjsonschema  # Compiled schema (10-100x faster than jsonschema)

BASE = Path.home() / "DevAge/s23g"
HANDOFF_LOG = BASE / "bus/handoff_validated.jsonl"

# Compiled schema (once at module load)
SCHEMA = {
    "type": "object",
    "required": ["id", "from_agent", "to_agent", "payload", "ts"],
    "properties": {
        "id": {"type": "string"},
        "from_agent": {"type": "string"},
        "to_agent": {"type": "string"},
        "payload": {"type": "object"},
        "ts": {"type": "string"}
    }
}
validate_fn = fastjsonschema.compile(SCHEMA)

def validated_handoff(from_agent: str, to_agent: str, payload: dict, sample_rate=0.1):
    """
    Perform validated handoff with sampling
    Args:
        sample_rate: Fraction of handoffs to validate (default 10%)
    """
    obj = {
        "id": str(uuid.uuid4()),
        "from_agent": from_agent,
        "to_agent": to_agent,
        "payload": payload,
        "ts": datetime.utcnow().isoformat() + "Z"
    }

    # Sampling: only validate 10% of handoffs to bound overhead
    if random.random() < sample_rate:
        validate_fn(obj)  # Compiled schema validation

    # Log handoff
    HANDOFF_LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(HANDOFF_LOG, 'a') as f:
        f.write(json.dumps(obj) + "\n")

    return obj
