#!/usr/bin/env python3
"""
Monetization experiment schema validator.

Validates that monetization experiments in experiments/monetization/
follow the required format and contain necessary fields.
"""

import sys
from pathlib import Path
from typing import List, Tuple

REQUIRED_SECTIONS = ["Hypothesis", "Method", "Results", "Conclusion"]
EXPERIMENT_DIR = Path("experiments/monetization")


def validate_experiment_file(file_path: Path) -> Tuple[bool, List[str]]:
    """Validate a single experiment file."""
    errors = []
    
    if not file_path.exists():
        return False, [f"File not found: {file_path}"]
    
    content = file_path.read_text(encoding="utf-8")
    
    # Check for required sections
    for section in REQUIRED_SECTIONS:
        if f"## {section}" not in content and f"# {section}" not in content:
            errors.append(f"Missing required section: {section}")
    
    # Check for experiment ID
    if "**Experiment ID:**" not in content and "Experiment ID:" not in content:
        errors.append("Missing Experiment ID field")
    
    return len(errors) == 0, errors


def main() -> int:
    """Main validation entry point."""
    if not EXPERIMENT_DIR.exists():
        print(f"⚠️  {EXPERIMENT_DIR} directory not found")
        return 0  # Not an error if directory doesn't exist
    
    experiment_files = list(EXPERIMENT_DIR.glob("M-*.md"))
    
    if not experiment_files:
        print(f"⚠️  No experiment files found in {EXPERIMENT_DIR}")
        return 0  # Not an error if no experiments yet
    
    all_valid = True
    for exp_file in experiment_files:
        is_valid, errors = validate_experiment_file(exp_file)
        if not is_valid:
            all_valid = False
            print(f"❌ {exp_file.name}:")
            for error in errors:
                print(f"   - {error}")
        else:
            print(f"✅ {exp_file.name}: Valid")
    
    if not all_valid:
        print("\n❌ Some experiment files are invalid")
        return 1
    
    print(f"\n✅ All {len(experiment_files)} experiment file(s) are valid")
    return 0


if __name__ == "__main__":
    sys.exit(main())

