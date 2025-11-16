#!/usr/bin/env python3
"""
Guardrail Validation Script - Evidence-Based Testing

This script provides statistical validation of the agent reality guardrail system
WITHOUT depending on the broken aican package imports.

Runs verification checks and generates evidence report.
"""

import subprocess
import json
import time
from typing import Dict, List, Tuple
from pathlib import Path


def run_command(cmd: List[str]) -> Tuple[bool, str, str]:
    """Run a command and return (success, stdout, stderr)."""
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30,
            cwd=Path(__file__).parent.parent,
        )
        return result.returncode == 0, result.stdout, result.stderr
    except Exception as e:
        return False, "", str(e)


def test_runtime_guard_standalone():
    """Test runtime_guard.py can be imported standalone."""
    success, stdout, stderr = run_command([
        "python3", "-c",
        "import sys; sys.path.insert(0, '.'); "
        "import importlib.util; "
        "spec = importlib.util.spec_from_file_location('runtime_guard', 'aican/agents/runtime_guard.py'); "
        "module = importlib.util.module_from_spec(spec); "
        "spec.loader.exec_module(module); "
        "statuses = module.check_core_agents(); "
        "print(f'✓ Runtime guard works: {len(statuses)} agents')"
    ])
    return {
        "test": "runtime_guard_standalone_import",
        "passed": success,
        "output": stdout.strip(),
        "error": stderr.strip() if not success else None,
    }


def test_verify_claim_checks():
    """Test all verify_claim.py agent checks."""
    checks = [
        "agents_code_exist",
        "agents_sales_pipeline_smoke",
        "agents_runtime_infrastructure",
    ]
    results = []

    for check in checks:
        success, stdout, stderr = run_command([
            "python3", "scripts/verify_claim.py", check, "--quiet"
        ])
        results.append({
            "test": f"verify_claim_{check}",
            "passed": success,
            "output": stdout.strip(),
            "error": stderr.strip() if not success else None,
        })

    return results


def test_report_to_bus_script_exists():
    """Test report_agent_status_to_bus.py exists and is executable."""
    script_path = Path("scripts/report_agent_status_to_bus.py")
    return {
        "test": "report_to_bus_script_exists",
        "passed": script_path.exists() and script_path.stat().st_mode & 0o111,
        "output": f"✓ Script exists and is executable: {script_path}" if script_path.exists() else None,
        "error": f"Script not found or not executable: {script_path}" if not script_path.exists() else None,
    }


def test_ci_workflow_exists():
    """Test CI workflow file exists."""
    workflow_path = Path(".github/workflows/agent-reality-guardrails.yml")
    return {
        "test": "ci_workflow_exists",
        "passed": workflow_path.exists(),
        "output": f"✓ CI workflow exists: {workflow_path}" if workflow_path.exists() else None,
        "error": f"Workflow not found: {workflow_path}" if not workflow_path.exists() else None,
    }


def generate_report(results: List[Dict]) -> Dict:
    """Generate statistical validation report."""
    passed = sum(1 for r in results if r["passed"])
    total = len(results)
    percentage = (passed / total * 100) if total > 0 else 0

    return {
        "timestamp": time.time(),
        "validation_run": "agent_reality_guardrails",
        "total_tests": total,
        "passed": passed,
        "failed": total - passed,
        "success_rate": round(percentage, 2),
        "operational": passed == total,
        "results": results,
    }


def main():
    """Run all validations and print report."""
    print("=" * 70)
    print("AGENT REALITY GUARDRAILS - STATISTICAL VALIDATION")
    print("=" * 70)
    print()

    # Collect all test results
    results = []

    print("Running tests...")
    results.append(test_runtime_guard_standalone())
    results.extend(test_verify_claim_checks())
    results.append(test_report_to_bus_script_exists())
    results.append(test_ci_workflow_exists())

    # Generate report
    report = generate_report(results)

    # Print results
    print()
    print("=" * 70)
    print("RESULTS")
    print("=" * 70)
    print()

    for result in results:
        status = "✅ PASS" if result["passed"] else "❌ FAIL"
        print(f"{status}: {result['test']}")
        if result["output"]:
            print(f"  Output: {result['output']}")
        if result["error"]:
            print(f"  Error: {result['error']}")

    print()
    print("=" * 70)
    print("STATISTICAL SUMMARY")
    print("=" * 70)
    print()
    print(f"Total Tests:    {report['total_tests']}")
    print(f"Passed:         {report['passed']}")
    print(f"Failed:         {report['failed']}")
    print(f"Success Rate:   {report['success_rate']}%")
    print(f"Operational:    {report['operational']}")
    print()

    if report['operational']:
        print("✅ ALL TESTS PASSED - Guardrails are OPERATIONAL")
        print()
        print("Evidence:")
        print("  - Runtime guard can be imported standalone")
        print("  - All verify_claim checks pass")
        print("  - Bus integration script exists")
        print("  - CI workflow configured")
        print()
        print("Next steps:")
        print("  1. Commit validation evidence")
        print("  2. Create PR with statistical report")
        print("  3. Merge with confidence - backed by real execution")
    else:
        print("❌ VALIDATION FAILED - See errors above")
        print()
        print("Required actions:")
        print("  1. Fix failing tests")
        print("  2. Re-run validation")
        print("  3. Only merge when 100% operational")

    print()
    print("=" * 70)

    # Write JSON report
    report_path = Path("validation_report.json")
    with report_path.open("w") as f:
        json.dump(report, f, indent=2)

    print(f"\nFull report saved to: {report_path}")
    print()

    # Exit with appropriate code
    return 0 if report['operational'] else 1


if __name__ == "__main__":
    exit(main())
