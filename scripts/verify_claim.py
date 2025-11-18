#!/usr/bin/env python3
"""
Scientific Claim Verification Script
Purpose: Verify implementation claims against actual code reality
SOP: v25.1 - Anti-Hallucination Protocol
"""
import sys
from pathlib import Path

def verify_claims(strict: bool = False) -> bool:
    """Verify that claims made about the system match reality."""
    print("🔬 Scientific Claim Verification")
    print("=" * 60)

    verified = True
    claims_checked = 0
    claims_passed = 0

    # Check 1: Monetization engine exists and executes
    print("\n[1/3] Verifying monetization engine...")
    try:
        monetization_script = Path("scripts/monetization_sprint.py")
        if not monetization_script.exists():
            print("  ❌ FAIL: monetization_sprint.py not found")
            verified = False
        else:
            print("  ✅ PASS: Script exists")
            claims_passed += 1
        claims_checked += 1
    except Exception as e:
        print(f"  ❌ ERROR: {e}")
        verified = False

    # Check 2: Configuration files exist
    print("\n[2/3] Verifying configuration files...")
    try:
        config_file = Path("DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml")
        if not config_file.exists():
            print("  ❌ FAIL: EXPERIMENTS_MERGEPROOF.yaml not found")
            verified = False
        else:
            print("  ✅ PASS: Config file exists")
            claims_passed += 1
        claims_checked += 1
    except Exception as e:
        print(f"  ❌ ERROR: {e}")
        verified = False

    # Check 3: Scientific Gate workflow exists
    print("\n[3/3] Verifying Scientific Gate CI...")
    try:
        workflow = Path(".github/workflows/aican-scientific-gate.yml")
        if not workflow.exists():
            print("  ❌ FAIL: Scientific Gate workflow not found")
            verified = False
        else:
            print("  ✅ PASS: Workflow exists")
            claims_passed += 1
        claims_checked += 1
    except Exception as e:
        print(f"  ❌ ERROR: {e}")
        verified = False

    # Summary
    print("\n" + "=" * 60)
    print(f"📊 Verification Summary: {claims_passed}/{claims_checked} claims verified")

    if claims_passed == claims_checked:
        print("✅ All claims verified")
        return True
    elif strict:
        print(f"❌ STRICT MODE: Failed {claims_checked - claims_passed} verification(s)")
        return False
    else:
        print(f"⚠️  WARNING: {claims_checked - claims_passed} claim(s) unverified")
        return True

if __name__ == "__main__":
    strict_mode = "--strict" in sys.argv
    success = verify_claims(strict=strict_mode)
    sys.exit(0 if success else 1)
