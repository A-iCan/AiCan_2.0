#!/usr/bin/env python3
"""
Relay Guard Policies - Strict No-Bash Enforcement
Per SRE best practices: reject shell commands, enforce S²3G outcome locks
Research Foundation: Google SRE Golden Signals + OpenTelemetry standards
"""
from __future__ import annotations
import json
import time
import os
import uuid
from datetime import datetime, timezone
from typing import Dict, Tuple, Any

# Allowed execution policies (NO shell/bash)
ALLOWED_TYPES = {"python_script", "python_module"}
DENIED_FIELDS = {"shell", "shell_command", "bash", "sh", "cmd"}

def validate_task(task: Dict[str, Any]) -> Tuple[bool, str]:
    """
    Validate task against strict no-bash policy
    Returns: (is_valid, error_message)
    """
    # Check execution policy
    exec_policy = task.get("exec_policy") or task.get("type")

    if exec_policy not in ALLOWED_TYPES:
        return False, f"unsupported_exec_policy:{exec_policy} (only {ALLOWED_TYPES} allowed)"

    # Check for forbidden shell fields
    for field in DENIED_FIELDS:
        if field in task:
            return False, f"forbidden_field:{field} (shell execution not permitted)"

    # Validate argv structure
    argv = task.get("argv", [])
    if not isinstance(argv, list):
        return False, "bad_argv:must_be_list"

    if any(not isinstance(a, str) for a in argv):
        return False, "bad_argv:non_string_argument"

    # Validate entry point exists
    entry = task.get("entry")
    if not entry:
        return False, "missing_entry_point"

    return True, "PASS"

def outcome_lock(
    experiment: str,
    decision: str,
    signals: Dict[str, Any],
    meta: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Create S²3G compliant outcome lock with Golden Signals
    Decision must be PASS or FAIL (never UNKNOWN)

    Research Foundation:
    - Google SRE: Golden Signals (latency, traffic, errors, saturation)
    - OpenTelemetry: Standardized metrics format
    """
    assert decision in ("PASS", "FAIL"), f"Invalid decision: {decision} (must be PASS or FAIL)"

    lock = {
        "experiment_id": experiment,
        "decision": decision,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "golden_signals": {
            "latency_p95_ms": signals.get("latency_p95_ms", 0.0),
            "error_rate_pct": signals.get("error_rate_pct", 0.0),
            "throughput_tpm": signals.get("throughput_tpm", 0.0),
            "saturation_cpu": signals.get("saturation_cpu", 0.0)
        },
        "meta": meta,
        "schema": "S2_3G_v1",
        "trace_id": f"RELAY_GUARD_{int(time.time())}",
        "span_id": uuid.uuid4().hex[:16],
        "research_foundation": [
            "Google SRE Golden Signals",
            "OpenTelemetry Metrics Standards",
            "AWS Well-Architected Observability"
        ]
    }
    return lock

def write_outcome_lock(root: str, lock: Dict[str, Any]) -> str:
    """
    Write outcome lock to filesystem with S²3G schema
    Returns: path to written file
    """
    outdir = os.path.expanduser(f"{root}/outcome_locks")
    os.makedirs(outdir, exist_ok=True)

    exp_id = lock["experiment_id"].replace(" ", "_")
    filename = f"{exp_id}_{uuid.uuid4().hex[:8]}.json"
    filepath = os.path.join(outdir, filename)

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(lock, f, indent=2)

    # Also append to truth bus (JSONL)
    truth_bus = os.path.join(outdir, "../truth_bus.jsonl")
    try:
        with open(truth_bus, "a", encoding="utf-8") as f:
            f.write(json.dumps(lock) + "\n")
    except Exception:
        pass  # Truth bus is optional

    return filepath

def create_rejection_lock(task: Dict[str, Any], reason: str, root: str) -> str:
    """
    Create FAIL outcome lock for rejected tasks
    """
    lock = outcome_lock(
        experiment="RELAY_POLICY_ENFORCEMENT",
        decision="FAIL",
        signals={
            "latency_p95_ms": 0.0,
            "error_rate_pct": 100.0,
            "throughput_tpm": 0.0,
            "saturation_cpu": 0.0
        },
        meta={
            "reason": reason,
            "task_id": task.get("id") or task.get("coordination_id", "unknown"),
            "rejected_field": task.get("exec_policy") or task.get("type"),
            "policy": "NO_BASH_STRICT"
        }
    )
    return write_outcome_lock(root, lock)
