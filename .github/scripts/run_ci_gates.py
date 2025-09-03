import asyncio
import json
from datetime import timedelta

try:
    from aican.validation.ci_gates import (
        create_ci_gate_system,
        Milestone,
        TestSuite,
        TestCase,
        TestType,
        GateStatus,
    )

    AICAN_AVAILABLE = True
except ImportError:
    # Fallback if AiCan modules are not available
    AICAN_AVAILABLE = False
    import subprocess
    import sys
    from datetime import datetime


async def main():
    if AICAN_AVAILABLE:
        # Use full AiCan CI gate system
        ci = create_ci_gate_system()

        milestone = Milestone(
            id="pr_gate",
            name="PR Quality Gate",
            description="Automated checks enforced on PRs",
            max_retries=1,
            auto_advance=False,
        )

        unit = TestSuite(
            id="unit", name="Unit Tests", parallel_execution=True, fail_fast=False
        )
        unit.add_test(
            TestCase(
                id="pytest",
                name="Pytest Unit",
                test_type=TestType.UNIT,
                command="pytest -q",
                critical=True,
                timeout=timedelta(minutes=5),
            )
        )
        milestone.add_test_suite(unit)

        ci.register_milestone(milestone)
        report = await ci.execute_milestone_tests("pr_gate")

        with open("gate_report.json", "w") as f:
            json.dump(
                {
                    "milestone_id": report.milestone_id,
                    "gate_status": report.gate_status.value,
                    "passed": report.passed_tests,
                    "total": report.total_tests,
                    "retry_attempts": report.retry_attempts,
                },
                f,
                indent=2,
            )

        if report.gate_status not in ("OPEN",):
            raise SystemExit(f"CI Gates not open: {report.gate_status}")
    else:
        # Fallback to simple implementation
        print("AiCan modules not available, using simplified CI gates")

        # Run basic syntax checks
        tests = [
            ("pytest --collect-only -q", "Test Collection"),
            (
                "python -m py_compile aican/policy/policy_engine.py",
                "Policy Engine Syntax",
            ),
        ]

        passed = 0
        total = len(tests)

        for command, name in tests:
            try:
                result = subprocess.run(
                    command, shell=True, capture_output=True, timeout=60
                )
                if result.returncode == 0:
                    passed += 1
                    print(f"✅ {name}: PASSED")
                else:
                    print(f"❌ {name}: FAILED")
            except Exception as e:
                print(f"❌ {name}: ERROR - {e}")

        gate_status = "OPEN" if passed == total else "BLOCKED"

        with open("gate_report.json", "w") as f:
            json.dump(
                {
                    "milestone_id": "fallback_pr_gate",
                    "gate_status": gate_status,
                    "passed": passed,
                    "total": total,
                    "retry_attempts": 0,
                    "fallback_mode": True,
                    "generated_at": datetime.now().isoformat(),
                },
                f,
                indent=2,
            )

        if gate_status != "OPEN":
            raise SystemExit(f"CI Gates not open: {gate_status}")


if __name__ == "__main__":
    asyncio.run(main())
