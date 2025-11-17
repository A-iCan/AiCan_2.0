#!/usr/bin/env python3
"""
AiCan Bus v3.1 Validator CLI

Validates bus JSONL files against the v3.1 Pydantic schema.
Measures G3_malformed_messages metric for experiments.

Usage:
    python tools/validate_bus_v3_1.py DevAge/bus/outbox/bus_outbox.jsonl
    python tools/validate_bus_v3_1.py bus/*.jsonl --summary
    python tools/validate_bus_v3_1.py --help

Features:
- Validates against aican/bus/schema_v3_1.py Pydantic models
- Backward compatible: accepts both v3 and v3.1 messages
- Reports G3_malformed_messages count
- Detailed error reporting with line numbers
- JSON output for CI/CD integration

Reference: /home/user/AiCan_2.0/docs/ADVERSARIAL_ANALYSIS_SCIENTIFIC_METHOD.md
"""

import argparse
import json
import sys
from pathlib import Path
from typing import List, Dict, Any, Tuple
from datetime import datetime
from collections import defaultdict

try:
    from aican.bus.schema_v3_1 import BusMessageV3_1, BusMessageV3
    from pydantic import ValidationError
except ImportError as e:
    print(f"ERROR: Cannot import schema models: {e}", file=sys.stderr)
    print("Ensure you're running from repository root with: python -m tools.validate_bus_v3_1", file=sys.stderr)
    sys.exit(1)


class BusValidator:
    """Validator for bus JSONL files using Pydantic schema."""

    def __init__(self, verbose: bool = False, strict: bool = False):
        self.verbose = verbose
        self.strict = strict  # If strict, v3 messages are errors (v3.1 only)
        self.stats = {
            "total_lines": 0,
            "valid_v3_1": 0,
            "valid_v3": 0,
            "invalid": 0,
            "parse_errors": 0,
            "validation_errors": 0,
            "schema_version_errors": 0
        }
        self.errors: List[Dict[str, Any]] = []

    def validate_line(self, line: str, lineno: int, filepath: str) -> Tuple[bool, Dict[str, Any]]:
        """
        Validate a single JSONL line.

        Returns:
            (is_valid, error_dict or None)
        """
        # Parse JSON
        try:
            data = json.loads(line.strip())
        except json.JSONDecodeError as e:
            return False, {
                "file": filepath,
                "line": lineno,
                "error_type": "JSONDecodeError",
                "message": str(e),
                "raw_line": line[:100]  # First 100 chars
            }

        # Check schema version
        schema_version = data.get("schema", "unknown")

        # Try v3.1 first
        try:
            msg = BusMessageV3_1.model_validate(data)
            if schema_version == "v3.1":
                return True, None
            elif schema_version == "v3":
                # v3 message validated as v3.1 (backward compatible)
                if self.strict:
                    return False, {
                        "file": filepath,
                        "line": lineno,
                        "error_type": "SchemaVersionWarning",
                        "message": f"v3 message in strict v3.1 mode (use --no-strict to allow)",
                        "correlation_id": data.get("correlation_id", "unknown")
                    }
                return True, None
            else:
                return False, {
                    "file": filepath,
                    "line": lineno,
                    "error_type": "UnknownSchemaVersion",
                    "message": f"Schema version '{schema_version}' is not v3 or v3.1",
                    "correlation_id": data.get("correlation_id", "unknown")
                }
        except ValidationError as e:
            # v3.1 validation failed, try legacy v3
            if not self.strict:
                try:
                    msg_v3 = BusMessageV3.model_validate(data)
                    return True, None  # Valid v3 message
                except ValidationError:
                    pass  # Fall through to error reporting

            # Collect validation errors
            error_details = []
            for error in e.errors():
                error_details.append({
                    "field": " -> ".join(str(loc) for loc in error["loc"]),
                    "message": error["msg"],
                    "type": error["type"]
                })

            return False, {
                "file": filepath,
                "line": lineno,
                "error_type": "ValidationError",
                "message": f"Pydantic validation failed ({len(error_details)} errors)",
                "errors": error_details,
                "correlation_id": data.get("correlation_id", "unknown"),
                "schema_version": schema_version
            }

    def validate_file(self, filepath: Path) -> None:
        """Validate a single JSONL file."""
        if not filepath.exists():
            print(f"ERROR: File not found: {filepath}", file=sys.stderr)
            self.stats["invalid"] += 1
            return

        if self.verbose:
            print(f"\nValidating: {filepath}")

        with filepath.open("r", encoding="utf-8") as f:
            for lineno, line in enumerate(f, start=1):
                line = line.strip()
                if not line:
                    continue

                self.stats["total_lines"] += 1
                is_valid, error = self.validate_line(line, lineno, str(filepath))

                if is_valid:
                    # Determine which schema version validated
                    try:
                        data = json.loads(line)
                        schema_version = data.get("schema", "v3")
                        if schema_version == "v3.1":
                            self.stats["valid_v3_1"] += 1
                        else:
                            self.stats["valid_v3"] += 1
                    except:
                        self.stats["valid_v3_1"] += 1  # Default to v3.1
                else:
                    self.stats["invalid"] += 1
                    if error["error_type"] == "JSONDecodeError":
                        self.stats["parse_errors"] += 1
                    elif error["error_type"] == "ValidationError":
                        self.stats["validation_errors"] += 1
                    elif error["error_type"] in ["UnknownSchemaVersion", "SchemaVersionWarning"]:
                        self.stats["schema_version_errors"] += 1

                    self.errors.append(error)

                    if self.verbose:
                        print(f"  ❌ Line {lineno}: {error['error_type']} - {error['message']}")

    def print_summary(self, output_format: str = "text") -> None:
        """Print validation summary."""
        if output_format == "json":
            summary = {
                "stats": self.stats,
                "G3_malformed_messages": self.stats["invalid"],
                "errors": self.errors,
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
            print(json.dumps(summary, indent=2))
        else:
            print("\n" + "=" * 80)
            print("VALIDATION SUMMARY")
            print("=" * 80)
            print(f"Total lines:        {self.stats['total_lines']}")
            print(f"Valid (v3.1):       {self.stats['valid_v3_1']}")
            print(f"Valid (v3):         {self.stats['valid_v3']}")
            print(f"Invalid:            {self.stats['invalid']}")
            print(f"  Parse errors:     {self.stats['parse_errors']}")
            print(f"  Validation errors:{self.stats['validation_errors']}")
            print(f"  Schema errors:    {self.stats['schema_version_errors']}")
            print()
            print(f"G3_malformed_messages: {self.stats['invalid']}")
            print()

            if self.stats['invalid'] > 0:
                print("ERROR DETAILS:")
                print("-" * 80)

                # Group errors by type
                errors_by_type = defaultdict(list)
                for error in self.errors:
                    errors_by_type[error["error_type"]].append(error)

                for error_type, errors in errors_by_type.items():
                    print(f"\n{error_type} ({len(errors)} occurrences):")
                    for i, error in enumerate(errors[:5], start=1):  # Show first 5
                        print(f"  {i}. {error['file']}:{error['line']}")
                        print(f"     {error['message']}")
                        if 'correlation_id' in error:
                            print(f"     correlation_id: {error['correlation_id']}")

                    if len(errors) > 5:
                        print(f"  ... and {len(errors) - 5} more")

            print("=" * 80)

            # Exit status
            if self.stats['invalid'] > 0:
                print("\n❌ VALIDATION FAILED")
                print(f"\nTo fix: Review errors above and update messages to match v3.1 schema.")
                print(f"Schema reference: aican/bus/schema_v3_1.py")
            else:
                print("\n✅ VALIDATION PASSED")
                print(f"\nAll {self.stats['total_lines']} messages are valid.")

    def exit_code(self) -> int:
        """Return exit code based on validation results."""
        return 1 if self.stats["invalid"] > 0 else 0


def main():
    parser = argparse.ArgumentParser(
        description="Validate AiCan bus JSONL files against v3.1 schema",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Validate single file
  python tools/validate_bus_v3_1.py DevAge/bus/outbox/bus_outbox.jsonl

  # Validate multiple files
  python tools/validate_bus_v3_1.py bus/*.jsonl

  # Strict mode (only v3.1, no v3)
  python tools/validate_bus_v3_1.py bus/*.jsonl --strict

  # JSON output for CI
  python tools/validate_bus_v3_1.py bus/*.jsonl --json

Exit codes:
  0: All messages valid
  1: At least one invalid message
  2: File not found or other error
        """
    )

    parser.add_argument(
        "files",
        nargs="+",
        type=Path,
        help="JSONL file(s) to validate"
    )

    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Verbose output (show each error as it occurs)"
    )

    parser.add_argument(
        "--strict",
        action="store_true",
        help="Strict mode: reject v3 messages (only allow v3.1)"
    )

    parser.add_argument(
        "--json",
        action="store_true",
        help="Output results as JSON (for CI/CD integration)"
    )

    args = parser.parse_args()

    # Create validator
    validator = BusValidator(verbose=args.verbose, strict=args.strict)

    # Validate files
    for filepath in args.files:
        validator.validate_file(filepath)

    # Print summary
    output_format = "json" if args.json else "text"
    validator.print_summary(output_format=output_format)

    # Exit with appropriate code
    sys.exit(validator.exit_code())


if __name__ == "__main__":
    main()
