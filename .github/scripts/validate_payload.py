#!/usr/bin/env python3
"""
Bus v3 Payload Validation Script
=================================

Validates repository_dispatch client_payload against bus v3 JSON Schema.
Used by .github/workflows/coordination-dispatch.yml to ensure message validity.

Usage:
    python validate_payload.py << 'EOF'
    {"schema": "v3", "kind": "MESSAGE", ...}
    EOF

Exit codes:
    0: Validation passed
    1: Validation failed (schema violation)
    2: Invalid JSON input
"""

import json
import sys
from pathlib import Path
from typing import Any, Dict

try:
    import jsonschema
except ImportError:
    print("ERROR: jsonschema module not installed. Run: pip install jsonschema", file=sys.stderr)
    sys.exit(2)


SCHEMA_PATH = Path(__file__).parent.parent.parent / "DevAge" / "bus" / "schema" / "bus_v3.schema.json"


def load_schema() -> Dict[str, Any]:
    """Load bus v3 JSON Schema."""
    if not SCHEMA_PATH.exists():
        print(f"ERROR: Schema file not found: {SCHEMA_PATH}", file=sys.stderr)
        sys.exit(2)

    with SCHEMA_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


def validate_payload(payload: Dict[str, Any], schema: Dict[str, Any]) -> bool:
    """
    Validate payload against schema.

    Returns:
        True if valid, False otherwise
    """
    try:
        jsonschema.validate(instance=payload, schema=schema)
        return True
    except jsonschema.ValidationError as e:
        print(f"VALIDATION_ERROR: {e.message}", file=sys.stderr)
        print(f"  Failed at: {' -> '.join(str(p) for p in e.path)}", file=sys.stderr)
        print(f"  Schema path: {' -> '.join(str(p) for p in e.schema_path)}", file=sys.stderr)
        return False
    except jsonschema.SchemaError as e:
        print(f"SCHEMA_ERROR: Invalid schema: {e.message}", file=sys.stderr)
        return False


def additional_validations(payload: Dict[str, Any]) -> bool:
    """
    Additional business logic validations beyond JSON Schema.

    Returns:
        True if all validations pass, False otherwise
    """
    errors = []

    # Validation 1: idempotency_key format
    idem_key = payload.get("idempotency_key", "")
    if ":" not in idem_key:
        errors.append("idempotency_key should follow format: {agent}:{issue}:{timestamp}:{sequence}")

    # Validation 2: correlation_id format (should be UUID or similar)
    corr_id = payload.get("correlation_id", "")
    if len(corr_id) < 8:
        errors.append("correlation_id too short, should be UUID or descriptive identifier")

    # Validation 3: Pointers should be valid URLs or file paths
    pointers = payload.get("pointers", {})
    for key, value in pointers.items():
        if not isinstance(value, str):
            errors.append(f"Pointer '{key}' must be a string, got {type(value).__name__}")
        elif not (value.startswith(("http://", "https://", "file://", "/"))):
            errors.append(f"Pointer '{key}' must be a URL or absolute path: {value}")

    # Validation 4: from and role should match (or from should be in allowed senders)
    from_agent = payload.get("from", "")
    role = payload.get("role", "")
    # Relaxed: allow from != role for delegation cases

    # Validation 5: to should contain at least one recipient
    to_agents = payload.get("to", [])
    if not to_agents:
        errors.append("'to' field must contain at least one recipient")

    if errors:
        for error in errors:
            print(f"BUSINESS_VALIDATION_ERROR: {error}", file=sys.stderr)
        return False

    return True


def main():
    """Main validation entry point."""
    # Read payload from stdin
    try:
        payload_str = sys.stdin.read().strip()
        if not payload_str:
            print("ERROR: No input received on stdin", file=sys.stderr)
            sys.exit(2)

        payload = json.loads(payload_str)
    except json.JSONDecodeError as e:
        print(f"JSON_DECODE_ERROR: {e}", file=sys.stderr)
        sys.exit(2)

    # Load schema
    schema = load_schema()

    # Validate against schema
    if not validate_payload(payload, schema):
        print("valid=false")
        sys.exit(1)

    # Additional validations
    if not additional_validations(payload):
        print("valid=false")
        sys.exit(1)

    # Success
    print("valid=true")
    print(f"correlation_id={payload.get('correlation_id', 'unknown')}")
    print(f"idempotency_key={payload.get('idempotency_key', 'unknown')}")
    print(f"priority={payload.get('priority', 'P2')}")
    sys.exit(0)


if __name__ == "__main__":
    main()
