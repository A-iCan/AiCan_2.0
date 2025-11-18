#!/usr/bin/env python3
"""
AiCan Bus v3 Message Validator

Validates JSONL files against the bus_v3.json schema to enforce structural guardrails
and measure G3_malformed_messages metric for scientific rigor.

Usage:
    python3 tools/validate_bus_v3.py <file1.jsonl> [file2.jsonl ...]
    python3 tools/validate_bus_v3.py --schema schema/bus_v3.json <file.jsonl>

Exit Codes:
    0: All messages valid
    1: One or more validation errors found
"""

import argparse
import json
import sys
from pathlib import Path
from jsonschema import Draft202012Validator, exceptions as js_exceptions


def load_schema(schema_path: Path) -> dict:
    """Load JSON schema from file."""
    with schema_path.open("r", encoding="utf-8") as f:
        return json.load(f)


def iter_jsonl(path: Path):
    """Iterate over JSONL file, yielding (line_number, parsed_object) tuples."""
    with path.open("r", encoding="utf-8") as f:
        for lineno, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                yield lineno, json.loads(line)
            except json.JSONDecodeError as e:
                yield lineno, {"__parse_error__": str(e)}


def validate_file(path: Path, validator: Draft202012Validator) -> tuple[int, int, list]:
    """
    Validate a JSONL file against the schema.

    Returns:
        (valid_count, invalid_count, errors)
        where errors is a list of (line_number, error_type, error_message) tuples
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
    """Main entry point for validator."""
    parser = argparse.ArgumentParser(
        description="Validate AiCan bus v3 JSONL files against schema."
    )
    parser.add_argument(
        "paths",
        nargs="+",
        help="JSONL file(s) to validate."
    )
    parser.add_argument(
        "--schema",
        default="schema/bus_v3.json",
        help="Path to bus v3 JSON schema (default: schema/bus_v3.json)."
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Show detailed error messages."
    )

    args = parser.parse_args()

    # Load schema
    schema_path = Path(args.schema)
    if not schema_path.exists():
        print(f"ERROR: Schema file not found: {schema_path}", file=sys.stderr)
        sys.exit(1)

    schema = load_schema(schema_path)
    validator = Draft202012Validator(schema)

    # Validate each file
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

        print(f"\n{path}:")
        print(f"  ✅ Valid messages: {valid}")
        print(f"  ❌ Invalid messages: {invalid}")

        if errors and args.verbose:
            print(f"\n  Errors:")
            for lineno, error_type, error_msg in errors:
                print(f"    Line {lineno}: [{error_type}] {error_msg}")

    # Summary
    print(f"\n{'='*60}")
    print(f"TOTAL: {total_valid} valid, {total_invalid} invalid")
    print(f"{'='*60}")

    if total_invalid > 0:
        print(f"\n❌ Validation FAILED - {total_invalid} messages do not conform to schema")
        print(f"Run with --verbose to see detailed errors")
        sys.exit(1)
    else:
        print(f"\n✅ All messages conform to bus v3 schema")
        sys.exit(0)


if __name__ == "__main__":
    main()
