#!/usr/bin/env python3
"""
Reality smoke tests for P0 KEEP agents.

These tests call verify_claim.py to ensure agent infrastructure is functional.
Part of the 4-layer guardrail system to prevent hallucinations about agent status.

Tests:
    - test_agents_code_exist: Verifies P0 agents can be imported
    - test_agents_sales_pipeline_smoke: Verifies sales pipeline functional

Anti-hallucination principle:
"No claim is valid without executable evidence"
"""

import subprocess
import sys
from pathlib import Path

# Project root
PROJECT_ROOT = Path(__file__).parent.parent.parent


def test_agents_code_exist():
    """
    Test that P0 KEEP agents exist and can be imported.

    Uses verify_claim.py to check:
    - NotionIntegrationAgent
    - N8nAutomationAgent
    - ProductAgentH59
    - Domain models (LeadRecord, OpportunityRecord)
    """
    result = subprocess.run(
        ["python3", "scripts/verify_claim.py", "agents_code_exist"],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True
    )

    # Assert check passed
    assert result.returncode == 0, (
        f"agents_code_exist check failed!\n"
        f"STDOUT: {result.stdout}\n"
        f"STDERR: {result.stderr}"
    )

    # Verify claim output
    assert "TRUE" in result.stdout, "Expected TRUE verdict in output"
    assert "P0 KEEP agents importable" in result.stdout


def test_agents_sales_pipeline_smoke():
    """
    Test that sales pipeline is functional end-to-end.

    Uses verify_claim.py to check:
    - Lead creation
    - Lead mutation (with_tag)
    - Opportunity creation and linkage
    - Agent instantiation
    """
    result = subprocess.run(
        ["python3", "scripts/verify_claim.py", "agents_sales_pipeline_smoke"],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True
    )

    # Assert check passed
    assert result.returncode == 0, (
        f"agents_sales_pipeline_smoke check failed!\n"
        f"STDOUT: {result.stdout}\n"
        f"STDERR: {result.stderr}"
    )

    # Verify claim output
    assert "TRUE" in result.stdout, "Expected TRUE verdict in output"
    assert "Sales pipeline smoke test" in result.stdout
    assert "Lead → Opportunity → Agent" in result.stdout


def test_runtime_guard_exists():
    """
    Test that runtime_guard.py exists and is executable.

    This is Layer 1 of the guardrail system.
    """
    runtime_guard = PROJECT_ROOT / "aican" / "agents" / "runtime_guard.py"
    assert runtime_guard.exists(), "runtime_guard.py must exist"
    assert runtime_guard.is_file(), "runtime_guard.py must be a file"

    # Test it can be imported
    result = subprocess.run(
        ["python3", "-c", "from aican.agents.runtime_guard import check_core_agents"],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True
    )
    assert result.returncode == 0, f"runtime_guard.py import failed: {result.stderr}"


def test_bus_reporter_exists():
    """
    Test that report_agent_status_to_bus.py exists and is executable.

    This is Layer 2 of the guardrail system.
    """
    bus_reporter = PROJECT_ROOT / "scripts" / "report_agent_status_to_bus.py"
    assert bus_reporter.exists(), "report_agent_status_to_bus.py must exist"
    assert bus_reporter.is_file(), "report_agent_status_to_bus.py must be a file"


if __name__ == "__main__":
    # Run tests directly
    print("Running agent smoke tests...")
    print()

    print("1. Testing agents_code_exist...")
    try:
        test_agents_code_exist()
        print("   ✅ PASSED")
    except AssertionError as e:
        print(f"   ❌ FAILED: {e}")
        sys.exit(1)

    print()
    print("2. Testing agents_sales_pipeline_smoke...")
    try:
        test_agents_sales_pipeline_smoke()
        print("   ✅ PASSED")
    except AssertionError as e:
        print(f"   ❌ FAILED: {e}")
        sys.exit(1)

    print()
    print("3. Testing runtime_guard exists...")
    try:
        test_runtime_guard_exists()
        print("   ✅ PASSED")
    except AssertionError as e:
        print(f"   ❌ FAILED: {e}")
        sys.exit(1)

    print()
    print("4. Testing bus_reporter exists...")
    try:
        test_bus_reporter_exists()
        print("   ✅ PASSED")
    except AssertionError as e:
        print(f"   ❌ FAILED: {e}")
        sys.exit(1)

    print()
    print("=" * 80)
    print("✅ ALL AGENT SMOKE TESTS PASSED")
    print("=" * 80)
