#!/usr/bin/env python3
"""
JSON Validator - Quarantine corrupted JSON files causing 'float' subscript errors

H₀M Compliance:
- Hypothesis: Quarantining corrupted JSON reduces monitor errors to 0
- Control: Current error state (many 'float' object is not subscriptable errors)
- One-Variable: Add JSON validation and quarantine
- Outcome Lock: Generated after validation run
"""

import json, os, sys
from pathlib import Path

def safe_read_json(path):
    """Safely read JSON file, quarantine if corrupted"""
    try:
        with open(path, 'r') as f:
            data = json.load(f)
            if not isinstance(data, (dict, list)):
                raise ValueError(f"Invalid JSON type: {type(data)}")
            return data
    except Exception as e:
        sys.stderr.write(f"⚠️  Error reading {path.name}: {e}\n")
        # quarantine corrupted file
        quarantine = Path(path).with_suffix(".bad")
        os.rename(path, quarantine)
        sys.stderr.write(f"   Quarantined to: {quarantine}\n")
        return None

def main():
    """Validate all test_cycle_*.json files"""
    base = Path("~/DevAge").expanduser()
    validated = 0
    quarantined = 0

    for f in base.glob("test_cycle_*.json"):
        result = safe_read_json(f)
        if result is not None:
            validated += 1
        else:
            quarantined += 1

    # Summary
    summary = {
        "validated": validated,
        "quarantined": quarantined,
        "total": validated + quarantined
    }

    print(f"\n✅ JSON Validation Complete:")
    print(f"   Validated: {validated}")
    print(f"   Quarantined: {quarantined}")
    print(f"   Total: {validated + quarantined}")

    return summary

if __name__ == "__main__":
    main()
