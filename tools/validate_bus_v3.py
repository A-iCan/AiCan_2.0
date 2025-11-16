#!/usr/bin/env python3
"""
AiCan Bus v3 Message Validator

Validates JSONL bus message files against the v3 JSON Schema.
Computes G3_malformed_messages metric for E1 experiment.

Usage:
    python tools/validate_bus_v3.py message_bus.jsonl
    python tools/validate_bus_v3.py message_bus.jsonl bus_outbox.jsonl
    python tools/validate_bus_v3.py --schema schema/bus_v3.json message_bus.jsonl
"""
import argparse
import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator, exceptions as js_exceptions


def load_schema(schema_path: Path):
    """Load JSON Schema from file."""
    with schema_path.open("r", encoding="utf-8") as f:
        return json.load(f)


def iter_jsonl(path: Path):
    """Iterate over JSONL file, yielding (lineno, obj) tuples."""
    with path.open("r", encoding="utf-8") as f:
        for lineno, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                yield lineno, json.loads(line)
            except json.JSONDecodeError as e:
                yield lineno, {"__parse_error__": str(e)}


def validate_file(path: Path, validator: Draft202012Validator):
    """
    Validate all messages in a JSONL file.

    Returns:
        tuple: (valid_count, invalid_count, errors)
    """
    valid = 0
    invalid = 0
    errors = []

    for lineno, obj in iter_jsonl(path):
        if "__parse_error__" in obj:
            invalid += 1
            errors.append((lineno, "JSONDecodeError", obj["__parse_error__"]))
            continue

        try:
            validator.validate(obj)
            valid += 1
        except js_exceptions.ValidationError as e:
            invalid += 1
            errors.append((lineno, "ValidationError", e.message))

    return valid, invalid, errors


def main():
    ap = argparse.ArgumentParser(description="Validate AiCan bus v3 JSONL files.")
    ap.add_argument(
        "paths",
        nargs="+",
        help="JSONL file(s) to validate, e.g. message_bus.jsonl bus_outbox.jsonl"
    )
    ap.add_argument(
        "--schema",
        default="schema/bus_v3.json",
        help="Path to bus v3 JSON schema."
    )
    args = ap.parse_args()

    schema_path = Path(args.schema)
    if not schema_path.exists():
        print(f"[ERROR] Schema not found: {schema_path}", file=sys.stderr)
        sys.exit(1)

    schema = load_schema(schema_path)
    validator = Draft202012Validator(schema)

    total_valid = 0
    total_invalid = 0

    for p in args.paths:
        path = Path(p)
        if not path.exists():
            print(f"[WARN] File not found: {path}", file=sys.stderr)
            continue

        valid, invalid, errors = validate_file(path, validator)
        total_valid += valid
        total_invalid += invalid

        print(f"\nFile: {path}")
        print(f"  valid:   {valid}")
        print(f"  invalid: {invalid}")

        for lineno, etype, msg in errors[:10]:
            print(f"    line {lineno}: {etype}: {msg}")

        if len(errors) > 10:
            print(f"    ... {len(errors) - 10} more errors not shown")

    print("\n=== Summary ===")
    print(f"Total valid:   {total_valid}")
    print(f"Total invalid: {total_invalid}")
    print(f"G3_malformed_messages: {total_invalid}")

    # Exit with error if any invalid messages
    if total_invalid > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
