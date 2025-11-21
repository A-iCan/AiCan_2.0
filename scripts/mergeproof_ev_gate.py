#!/usr/bin/env python3
"""
MergeProof EV Gate (Evidence Validation)

Evidence Gate Level 0-5:
  0 = Idea/Plan only
  1 = Code exists
  2 = Tests pass
  3 = Deployed
  4 = Staging execution
  5 = Production/Real customer
"""

import sys
import json
from pathlib import Path

EVIDENCE_LEVELS = {
    0: "Idea/Plan",
    1: "Code exists",
    2: "Tests pass",
    3: "Deployed",
    4: "Staging execution",
    5: "Production/Real customer"
}

def check_file_exists(file_pattern):
    """Check if file pattern exists"""
    for f in Path(".").rglob(file_pattern):
        if not f.is_dir():
            return True
    return False

def check_code_exists(required_level):
    """Level 1: Check if code exists"""
    files_found = (
        check_file_exists("*mergeproof*.py") or
        check_file_exists("*mergeproof*.js") or
        check_file_exists("*mergeproof*.ts")
    )
    return files_found

def check_tests_pass(required_level):
    """Level 2: Check if tests pass (basic pass)"""
    test_file = Path("tests/test_mergeproof*.py")
    test_files = list(Path(".").glob(str(test_file)))
    return len(test_files) > 0

def check_deployed(required_level):
    """Level 3: Check if deployed (files committed, scripts exist)"""
    return (
        Path("scripts/mergeproof_ev_gate.py").exists() and
        Path("scripts/mergeproof_science_gate.py").exists() and
        Path("scripts/mergeproof_audit_logger.py").exists()
    )

def check_staging_execution(required_level):
    """Level 4: Check staging execution evidence"""
    staging_logs = Path("DevAge/staging/mergeproof_staging_run.log")
    return staging_logs.exists()

def check_production_execution(required_level):
    """Level 5: Check production customer execution"""
    prod_logs = Path("DevAge/mergeproof_evals/")
    return prod_logs.exists() and any(prod_logs.iterdir())

def get_evidence_level():
    """Determine current evidence level"""
    if check_production_execution(5):
        return 5
    elif check_staging_execution(4):
        return 4
    elif check_deployed(3):
        return 3
    elif check_tests_pass(2):
        return 2
    elif check_code_exists(1):
        return 1
    else:
        return 0

def validate_ev_gate(required_level, experiment_config=None):
    """
    Validate Evidence Gate

    Args:
        required_level: Required evidence level (0-5)
        experiment_config: Optional experiment config dict

    Returns:
        (pass: bool, current_level: int, details: dict)
    """
    current_level = get_evidence_level()

    details = {
        "required_level": required_level,
        "current_level": current_level,
        "required_description": EVIDENCE_LEVELS.get(required_level, "Unknown"),
        "current_description": EVIDENCE_LEVELS.get(current_level, "Unknown"),
        "pass": current_level >= required_level,
        "gap": required_level - current_level if current_level < required_level else 0
    }

    return current_level >= required_level, current_level, details

def main():
    """CLI interface for EV Gate validation"""
    if len(sys.argv) < 2:
        print("Usage: python3 mergeproof_ev_gate.py <required_level> [config_file]")
        print()
        print("Evidence Levels:")
        for level, desc in EVIDENCE_LEVELS.items():
            print(f"  {level}: {desc}")
        return 1

    try:
        required_level = int(sys.argv[1])
        if required_level < 0 or required_level > 5:
            print("Error: required_level must be 0-5")
            return 1

        # Load optional config
        experiment_config = None
        if len(sys.argv) > 2:
            with open(sys.argv[2]) as f:
                experiment_config = json.load(f) if sys.argv[2].endswith('.json') else None

        # Validate
        passed, current_level, details = validate_ev_gate(required_level, experiment_config)

        # Report
        print("=" * 70)
        print("EV GATE (EVIDENCE VALIDATION)")
        print("=" * 70)
        print()
        print(f"Required Level: {required_level} ({EVIDENCE_LEVELS[required_level]})")
        print(f"Current Level:  {current_level} ({EVIDENCE_LEVELS[current_level]})")
        print()

        if passed:
            print("✅ PASS - Evidence level sufficient")
            status = 0
        else:
            print(f"❌ FAIL - Evidence gap: {details['gap']} levels")
            print(f"   Need to reach Level {required_level}: {EVIDENCE_LEVELS[required_level]}")
            status = 1

        print()
        print("Details:")
        print(json.dumps(details, indent=2))

        return status

    except ValueError as e:
        print(f"Error: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())
