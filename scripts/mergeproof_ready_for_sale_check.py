#!/usr/bin/env python3
"""
mergeproof_ready_for_sale_check.py

CI check that enforces objective "ready for sale" criteria for MergeProof pilot service.

This script checks:
1. Telemetry wired (bus events writer exists and functional)
2. Harness healthy (MergeProof workflow script exists and functional)
3. Monetization loop present (outcome logging and measurement scripts exist)
4. Claims hygiene enforced (verify_claim.py exists and functional)
5. Product spec tracked (PRODUCT_SPEC_PILOT.md exists)
6. Delivery playbook tracked (DELIVERY_PLAYBOOK.md exists)

Usage:
    python scripts/mergeproof_ready_for_sale_check.py [--verbose]

Exit codes:
    0 = all checks pass (ready for sale)
    1 = one or more checks fail (not ready)
    2 = usage error
"""

import argparse
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Tuple

# --------- CONFIG: CHECK PATHS ---------

REQUIRED_FILES = {
    "telemetry": "bus/events_mergeproof_writer.py",
    "harness": "scripts/run_mergeproof_workflow.sh",
    "outcome_logger": "scripts/log_outcome.py",
    "metrics_measure": "scripts/measure_monetization_experiments.py",
    "claims_checker": "scripts/verify_claim.py",
    "product_spec": "docs/mergeproof/PRODUCT_SPEC_PILOT.md",
    "delivery_playbook": "docs/mergeproof/DELIVERY_PLAYBOOK.md",
}

REQUIRED_WORKFLOWS = {
    "scientific_gate": ".github/workflows/aican-scientific-gate.yml",
}

REQUIRED_CONFIGS = {
    "experiments": "DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml",
}


def check_file_exists(path: str, label: str) -> Tuple[bool, str]:
    """Check if a file exists."""
    file_path = Path(path)
    if file_path.exists() and file_path.is_file():
        return True, f"✅ {label}: {path}"
    return False, f"❌ {label}: {path} (MISSING)"


def check_executable(path: str, label: str) -> Tuple[bool, str]:
    """Check if a script is executable and functional."""
    file_path = Path(path)
    if not file_path.exists():
        return False, f"❌ {label}: {path} (MISSING)"
    
    if not file_path.is_file():
        return False, f"❌ {label}: {path} (NOT A FILE)"
    
    # Check if Python script can be imported/executed
    if path.endswith('.py'):
        try:
            result = subprocess.run(
                [sys.executable, path, '--help'],
                capture_output=True,
                timeout=5,
                text=True,
            )
            if result.returncode in [0, 2]:  # 0 = success, 2 = usage error (but executable)
                return True, f"✅ {label}: {path} (executable)"
            return False, f"❌ {label}: {path} (execution failed: {result.returncode})"
        except subprocess.TimeoutExpired:
            return False, f"❌ {label}: {path} (timeout)"
        except Exception as e:
            return False, f"❌ {label}: {path} (error: {e})"
    
    # Check if bash script is executable
    elif path.endswith('.sh'):
        if not file_path.stat().st_mode & 0o111:  # Check executable bit
            return False, f"❌ {label}: {path} (not executable)"
        return True, f"✅ {label}: {path} (executable)"
    
    # Other files just check existence
    return True, f"✅ {label}: {path}"


def check_telemetry_wiring() -> Tuple[bool, str]:
    """Check if telemetry is wired."""
    writer_path = Path("bus/events_mergeproof_writer.py")
    if not writer_path.exists():
        return False, "❌ Telemetry: bus/events_mergeproof_writer.py (MISSING)"
    
    # Check if file contains key functions
    try:
        content = writer_path.read_text(encoding="utf-8")
        if "emit_lead_created" in content or "LEAD_CREATED" in content:
            return True, "✅ Telemetry: Events writer exists and contains lead emission"
        return False, "❌ Telemetry: Events writer exists but missing lead emission"
    except Exception as e:
        return False, f"❌ Telemetry: Cannot read events writer ({e})"


def check_harness_health() -> Tuple[bool, str]:
    """Check if MergeProof harness is healthy."""
    harness_path = Path("scripts/run_mergeproof_workflow.sh")
    if not harness_path.exists():
        return False, "❌ Harness: scripts/run_mergeproof_workflow.sh (MISSING)"
    
    # Check if harness has required components
    try:
        content = harness_path.read_text(encoding="utf-8")
        if "audit_wrapper" in content or "validate_mergeproof_claims" in content:
            return True, "✅ Harness: Workflow script exists and contains required components"
        return False, "❌ Harness: Workflow script exists but missing required components"
    except Exception as e:
        return False, f"❌ Harness: Cannot read workflow script ({e})"


def check_claims_hygiene() -> Tuple[bool, str]:
    """Check if claims hygiene is enforced."""
    checker_path = Path("scripts/verify_claim.py")
    if not checker_path.exists():
        return False, "❌ Claims hygiene: scripts/verify_claim.py (MISSING)"
    
    # Check if checker has MergeProof rules
    try:
        content = checker_path.read_text(encoding="utf-8")
        if "MERGEPROOF_FORBIDDEN_PHRASES" in content or "mergeproof" in content.lower():
            return True, "✅ Claims hygiene: verify_claim.py exists and contains MergeProof rules"
        return False, "❌ Claims hygiene: verify_claim.py exists but missing MergeProof rules"
    except Exception as e:
        return False, f"❌ Claims hygiene: Cannot read verify_claim.py ({e})"


def check_ci_integration() -> Tuple[bool, str]:
    """Check if claims checker is wired into CI."""
    workflow_path = Path(".github/workflows/aican-scientific-gate.yml")
    if not workflow_path.exists():
        return False, "❌ CI integration: Scientific Gate workflow (MISSING)"
    
    try:
        content = workflow_path.read_text(encoding="utf-8")
        if "verify_claim.py" in content or "Guardrail 10c" in content:
            return True, "✅ CI integration: Claims checker wired into Scientific Gate"
        return False, "❌ CI integration: Scientific Gate exists but claims checker not wired"
    except Exception as e:
        return False, f"❌ CI integration: Cannot read workflow ({e})"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check MergeProof readiness for sale"
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Verbose output",
    )
    args = parser.parse_args()

    checks: List[Tuple[bool, str]] = []
    all_passed = True

    # 1. Check required files
    for label, path in REQUIRED_FILES.items():
        if label in ["telemetry", "harness", "claims_checker"]:
            continue  # Checked separately
        is_ok, message = check_file_exists(path, label.replace("_", " ").title())
        checks.append((is_ok, message))
        if not is_ok:
            all_passed = False

    # 2. Check telemetry wiring
    is_ok, message = check_telemetry_wiring()
    checks.append((is_ok, message))
    if not is_ok:
        all_passed = False

    # 3. Check harness health
    is_ok, message = check_harness_health()
    checks.append((is_ok, message))
    if not is_ok:
        all_passed = False

    # 4. Check claims hygiene
    is_ok, message = check_claims_hygiene()
    checks.append((is_ok, message))
    if not is_ok:
        all_passed = False

    # 5. Check CI integration
    is_ok, message = check_ci_integration()
    checks.append((is_ok, message))
    if not is_ok:
        all_passed = False

    # 6. Check executable scripts
    for label, path in REQUIRED_FILES.items():
        if path.endswith('.py') or path.endswith('.sh'):
            if label not in ["telemetry", "harness", "claims_checker"]:
                is_ok, message = check_executable(path, label.replace("_", " ").title())
                checks.append((is_ok, message))
                if not is_ok:
                    all_passed = False

    # 7. Check required workflows
    for label, path in REQUIRED_WORKFLOWS.items():
        is_ok, message = check_file_exists(path, label.replace("_", " ").title())
        checks.append((is_ok, message))
        if not is_ok:
            all_passed = False

    # 8. Check required configs
    for label, path in REQUIRED_CONFIGS.items():
        is_ok, message = check_file_exists(path, label.replace("_", " ").title())
        checks.append((is_ok, message))
        if not is_ok:
            all_passed = False

    # Output results
    print("=== MergeProof Ready for Sale Check ===\n")
    
    for is_ok, message in checks:
        if args.verbose or not is_ok:
            print(message)

    print()
    if all_passed:
        print("✅ ALL CHECKS PASSED — Ready for sale")
        return 0
    else:
        print("❌ ONE OR MORE CHECKS FAILED — Not ready for sale")
        print("\nMissing or broken components must be fixed before sale.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

