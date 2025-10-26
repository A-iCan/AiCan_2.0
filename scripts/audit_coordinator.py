#!/usr/bin/env python3
"""
Audit Coordinator - Evidence-First Bridge-Ops Orchestration Hook

Resilient coordinator invoked by repository_dispatch to:
1. Capture payload from environment or stdin (evidence-first)
2. Save raw payload to .artifacts/gumroad/sale_payload.json
3. Create VAR-style audit record with verification

Usage:
  python scripts/audit_coordinator.py [--stdin]

Environment:
  - GITHUB_EVENT_PATH: Path to event payload JSON (default source)
  - GITHUB_OUTPUT: Path to write outputs
"""

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import shlex


def load_payload_resilient():
    """
    Evidence-first payload loading with multiple fallbacks.
    
    Priority:
    1. GITHUB_EVENT_PATH (GitHub Actions environment)
    2. stdin (--stdin flag or piped input)
    3. Empty payload (fail-safe mode)
    
    Returns:
        tuple: (event_dict, source_type)
    """
    # Try environment variable first
    event_path = os.environ.get("GITHUB_EVENT_PATH")
    if event_path and Path(event_path).exists():
        try:
            with open(event_path, "r") as f:
                event = json.load(f)
            print(f"[Audit Coordinator] Loaded payload from environment: {event_path}")
            return event, "environment"
        except (json.JSONDecodeError, IOError) as e:
            print(f"[Audit Coordinator] Warning: Failed to load from {event_path}: {e}")
    
    # Try stdin if --stdin flag present or stdin is not a tty
    if "--stdin" in sys.argv or not sys.stdin.isatty():
        try:
            # Read with size limit to prevent memory issues (10MB max)
            MAX_STDIN_SIZE = 10 * 1024 * 1024  # 10MB
            # Use buffer.read() to properly limit bytes read
            stdin_data = sys.stdin.buffer.read(MAX_STDIN_SIZE).decode('utf-8').strip()
            if stdin_data:
                event = json.loads(stdin_data)
                print("[Audit Coordinator] Loaded payload from stdin")
                return event, "stdin"
        except (json.JSONDecodeError, ValueError, UnicodeDecodeError) as e:
            print(f"[Audit Coordinator] Warning: Failed to load from stdin: {e}")
    
    # Fail-safe: return empty payload
    print("[Audit Coordinator] Warning: No valid payload source found, using fail-safe empty payload")
    return {}, "fail-safe"


def compute_payload_hash(data):
    """Compute SHA256 hash of payload for verification"""
    payload_str = json.dumps(data, sort_keys=True)
    return hashlib.sha256(payload_str.encode()).hexdigest()


def main():
    """Main coordinator entry point"""
    print("[Audit Coordinator] Starting evidence-first processing...")
    start_time = datetime.now(timezone.utc)
    
    # Load payload with resilience
    event, source_type = load_payload_resilient()
    
    # Extract client_payload from repository_dispatch event
    client_payload = event.get("client_payload", {})
    sale_id = client_payload.get("sale_id", "unknown")
    event_type = event.get("action", "unknown")
    
    print(f"[Audit Coordinator] Processing sale: {sale_id}")
    print(f"[Audit Coordinator] Source: {source_type}")
    print(f"[Audit Coordinator] Payload: {json.dumps(client_payload, indent=2)}")
    
    # Create artifacts directory structure
    artifacts_dir = Path(".artifacts")
    gumroad_dir = artifacts_dir / "gumroad"
    gumroad_dir.mkdir(parents=True, exist_ok=True)
    
    # Save raw payload to Gumroad-specific artifact
    payload_artifact = {
        "event_type": event_type,
        "client_payload": client_payload,
        "raw_event": event,
        "processed_at": start_time.isoformat(),
        "coordinator": "audit_coordinator.py",
        "version": "bridge-ops-v2-evidence-first",
        "source": source_type
    }
    
    sale_payload_path = gumroad_dir / "sale_payload.json"
    with open(sale_payload_path, "w") as f:
        json.dump(payload_artifact, f, indent=2)
    
    print(f"[Audit Coordinator] Saved payload artifact: {sale_payload_path}")
    
    # Create VAR-style audit record (Verification And Record)
    # Following SOP v14 bus message format with verification field
    timestamp = start_time.isoformat()
    payload_hash = compute_payload_hash(payload_artifact)
    
    # Perform actual verification
    artifact_exists = sale_payload_path.exists()
    
    # Build verification command (for reproducibility)
    # Note: Command is for documentation/audit purposes; actual verification is done in Python
    escaped_path = shlex.quote(str(sale_payload_path))
    verify_script = (
        f"import json, hashlib; "
        f"print(hashlib.sha256(json.dumps(json.load(open({escaped_path})), "
        f"sort_keys=True).encode()).hexdigest())"
    )
    verification_command = f"test -f {escaped_path} && python3 -c {shlex.quote(verify_script)}"
    
    var_record = {
        "from": "audit_coordinator",
        "to": "ALL",
        "priority": "P1",
        "sop": "v14.0",
        "type": "TELEMETRY",
        "ts": timestamp,
        "correlation_id": f"gumroad-sale-{sale_id}-{int(start_time.timestamp())}",
        "stream": "audit",
        "payload": {
            "event_type": "GUMROAD_SALE_RECEIVED",
            "sale_id": sale_id,
            "status": "PAYLOAD_CAPTURED",
            "source": source_type,
            "artifact_path": str(sale_payload_path),
            "payload_hash": payload_hash,
            "client_payload_summary": {
                "sale_id": client_payload.get("sale_id"),
                "email_hash": client_payload.get("email_hash"),
                "timestamp": client_payload.get("timestamp"),
                "price": client_payload.get("price"),
                "currency": client_payload.get("currency")
            }
        },
        "event_id": f"audit-gumroad-{sale_id}",
        "verification": {
            "artifact_exists": artifact_exists,
            "payload_hash": payload_hash,
            "verification_command": verification_command,
            "timestamp": timestamp,
            "agent_id": "audit_coordinator"
        }
    }
    
    # Save VAR audit record
    var_audit_path = artifacts_dir / f"var_audit_{sale_id}_{int(start_time.timestamp())}.json"
    with open(var_audit_path, "w") as f:
        json.dump(var_record, f, indent=2)
    
    print(f"[Audit Coordinator] Created VAR audit record: {var_audit_path}")
    
    # Future: CU2 will implement orchestration logic here
    # - Create branch from main
    # - Generate PR with license activation
    # - Apply labels and request review
    
    end_time = datetime.now(timezone.utc)
    processing_time_ms = (end_time - start_time).total_seconds() * 1000
    
    print(f"[Audit Coordinator] Complete. Processing time: {processing_time_ms:.2f}ms")
    
    # Write outputs for GitHub Actions
    github_output = os.environ.get("GITHUB_OUTPUT")
    if github_output:
        with open(github_output, "a") as f:
            f.write(f"sale_id={sale_id}\n")
            f.write(f"artifact_path={sale_payload_path}\n")
            f.write(f"var_audit_path={var_audit_path}\n")
            f.write(f"payload_hash={payload_hash}\n")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
