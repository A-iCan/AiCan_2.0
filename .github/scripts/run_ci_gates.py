import asyncio
import json
from datetime import timedelta

from aican.validation.ci_gates import (
    create_ci_gate_system,
    Milestone,
    TestSuite,
    TestCase,
    TestType,
    GateStatus,
)


async def main():
    ci = create_ci_gate_system()

    milestone = Milestone(
        id="pr_gate",
        name="PR Quality Gate",
        description="Automated checks enforced on PRs",
        max_retries=1,
        auto_advance=False,
    )

    unit = TestSuite(id="unit", name="Unit Tests", parallel_execution=True, fail_fast=False)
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

    if report.gate_status not in (GateStatus.OPEN,):
        raise SystemExit(f"CI Gates not open: {report.gate_status}")


if __name__ == "__main__":
    asyncio.run(main())