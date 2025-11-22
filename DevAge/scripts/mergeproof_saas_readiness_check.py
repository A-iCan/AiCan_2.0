#!/usr/bin/env python3
"""
MergeProof SaaS Readiness Check.

Verifies that the SaaS API can boot and process requests.
This is a lightweight sanity check for CI, not a full integration test.
"""

import sys
from pathlib import Path

# Add repo root to path for imports
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def check_core_imports():
    """Check that core library imports work."""
    try:
        from aican.mergeproof.core import (
            CiRunInput,
            CiRunAnalysis,
            GateDecision,
            TestCaseResult,
            evaluate_ci_run,
            decide_gate,
        )
        print("✅ Core library imports work")
        return True
    except ImportError as e:
        print(f"❌ Core library import failed: {e}")
        return False


def check_saas_imports():
    """Check that SaaS app imports work."""
    try:
        from aican.mergeproof.saas import get_app, app
        print("✅ SaaS app imports work")
        return True
    except ImportError as e:
        print(f"❌ SaaS app import failed: {e}")
        return False


def check_saas_app_boot():
    """Check that SaaS app can be instantiated."""
    try:
        from aican.mergeproof.saas import get_app

        app = get_app()
        assert app is not None
        print("✅ SaaS app boots successfully")
        return True
    except Exception as e:
        print(f"❌ SaaS app boot failed: {e}")
        return False


def check_end_to_end_synthetic():
    """Check end-to-end with synthetic payload."""
    try:
        from aican.mergeproof.core import CiRunInput, TestCaseResult, evaluate_ci_run, decide_gate

        # Create synthetic input
        ci = CiRunInput(
            repo="test_repo",
            commit_sha="abc123",
            branch="main",
            provider="github-actions",
            workflow_name="test",
            run_id="123",
            tests=[
                TestCaseResult(
                    name="test_example",
                    status="passed",
                    duration_seconds=1.0,
                    flaky=False,
                )
            ],
            metrics={
                "total_tests": 10.0,
                "failed_tests": 0.0,
                "flake_rate": 0.0,
                "avg_duration_seconds": 1.0,
            },
        )

        # Evaluate
        analysis = evaluate_ci_run(ci)
        decision = decide_gate(analysis)

        # Should allow (all tests passing)
        assert decision.allow is True
        assert decision.risk_score < 0.4  # Below threshold

        print("✅ End-to-end synthetic test passes")
        return True
    except Exception as e:
        print(f"❌ End-to-end synthetic test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def main() -> int:
    """Run all readiness checks."""
    print("🔬 MergeProof SaaS Readiness Check")
    print("=" * 60)

    checks = [
        ("Core imports", check_core_imports),
        ("SaaS imports", check_saas_imports),
        ("SaaS app boot", check_saas_app_boot),
        ("End-to-end synthetic", check_end_to_end_synthetic),
    ]

    passed = 0
    total = len(checks)

    for name, check_func in checks:
        print(f"\n[{passed + 1}/{total}] {name}...")
        if check_func():
            passed += 1
        else:
            print(f"❌ {name} failed")
            return 1

    print("\n" + "=" * 60)
    print(f"✅ All {passed}/{total} checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())

