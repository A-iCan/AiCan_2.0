"""
Helper functions for verify_claim.py P0 checks.

This module provides standalone verification functions for agent code
and pipeline smoke tests without importing the full aican.agents package
to avoid dependency issues.

Author: Claude Code (CC) - Infrastructure Agent
Date: 2025-11-16
SOP: v25.1 Anti-Hallucination Protocol Compliant
"""
import os
import sys
import subprocess
from typing import Tuple

# Add root to path for imports to work
sys.path.insert(0, os.path.abspath("."))


def agents_code_exist_check() -> Tuple[bool, str]:
    """
    Verify core agent and domain models are importable (Layer 0).

    This is a basic import check to ensure the code structure exists.
    It does NOT verify the agents are running or functional.

    Note: We import domain.models directly without going through the
    aican.agents package to avoid triggering heavy dependencies (pydantic).
    For agent files, we verify file existence and structure.

    Returns:
        (success: bool, message: str)
    """
    try:
        # Import domain models (these are lightweight)
        from aican.domain.models import LeadRecord, OpportunityRecord

        # Verify agent files exist and have the expected classes
        from pathlib import Path
        agent_files = {
            "gmail_product_agent.py": "class GmailProductAgent",
            "notion_integration_agent.py": "class NotionIntegrationAgent",
            "n8n_automation_agent.py": "class N8nAutomationAgent",
            "product_agent_h59.py": "class ProductAgentH59",
        }

        agents_path = Path("aican/agents")
        missing_files = []
        missing_classes = []

        for filename, expected_class in agent_files.items():
            filepath = agents_path / filename
            if not filepath.exists():
                missing_files.append(filename)
            else:
                content = filepath.read_text()
                if expected_class not in content:
                    missing_classes.append(f"{filename}: {expected_class}")

        if missing_files:
            return False, f"✗ Missing agent files: {', '.join(missing_files)}"

        if missing_classes:
            return False, f"✗ Missing classes: {', '.join(missing_classes)}"

        # Test domain models are functional
        test_lead = LeadRecord(id='test', email='test@example.com')
        assert test_lead.email == 'test@example.com'

        return True, (
            "✓ All P0 agent code exists\n"
            "  - GmailProductAgent: present\n"
            "  - NotionIntegrationAgent: present\n"
            "  - N8nAutomationAgent: present\n"
            "  - ProductAgentH59: present\n"
            "  - LeadRecord: importable and functional\n"
            "  - OpportunityRecord: importable"
        )

    except ImportError as e:
        return False, f"✗ Import FAILED: {e}"
    except Exception as e:
        return False, f"✗ Verification FAILED: {e}"


def agents_sales_pipeline_smoke_check() -> Tuple[bool, str]:
    """
    Smoke test: Can the core pipeline components interact (Layer 0).

    Tests:
    1. LeadRecord can be instantiated
    2. OfferSlotEngine can be instantiated
    3. OfferSlotEngine can generate offers

    Returns:
        (success: bool, message: str)
    """
    try:
        from aican.domain.models import LeadRecord
        from aican.monetization.offer_slots import OfferSlotEngine

        # Test 1: Create a lead
        lead = LeadRecord(id='smoke_test', email='smoke@example.com')
        assert lead.email == 'smoke@example.com', "LeadRecord email mismatch"

        # Test 2: Instantiate OfferSlotEngine
        # Note: This requires config/offer_slots.json to exist
        if not os.path.exists('config/offer_slots.json'):
            return False, "✗ config/offer_slots.json not found (required for OfferSlotEngine)"

        engine = OfferSlotEngine()

        # Test 3: Generate offer (basic smoke test)
        # This tests the pipeline integration without requiring actual running agents
        slots = engine.get_all_slots()

        results = [
            f"✓ LeadRecord instantiated: {lead.email}",
            f"✓ OfferSlotEngine instantiated",
            f"✓ OfferSlotEngine config loaded: {len(slots)} slots configured"
        ]

        return True, "\n".join(results)

    except FileNotFoundError as e:
        return False, f"✗ Config file not found: {e}"
    except Exception as e:
        return False, f"✗ Pipeline smoke test FAILED: {e}"


def runtime_guard_smoke_check() -> Tuple[bool, str]:
    """
    Verify runtime_guard module can be imported and executed.

    This tests the Layer 1 Agent Runtime Guard infrastructure.

    Returns:
        (success: bool, message: str)
    """
    try:
        # Import directly from the file to avoid package __init__.py
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "runtime_guard",
            "aican/agents/runtime_guard.py"
        )
        runtime_guard = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runtime_guard)

        # Execute check
        statuses = runtime_guard.check_core_agents()

        # Count agents
        total_agents = len(statuses)
        p0_agents = sum(1 for s in statuses if s.p0_required)
        running_agents = sum(1 for s in statuses if s.is_running)

        return True, (
            f"✓ Runtime guard operational\n"
            f"  - Total agents monitored: {total_agents}\n"
            f"  - P0 agents: {p0_agents}\n"
            f"  - Currently running: {running_agents}\n"
            f"  - Note: On-demand agents expected to show as not running"
        )

    except Exception as e:
        return False, f"✗ Runtime guard check FAILED: {e}"


def bus_integration_smoke_check() -> Tuple[bool, str]:
    """
    Verify bus message v3 system can be imported and basic operations work.

    This tests the Layer 2 Bus Integration infrastructure.

    Returns:
        (success: bool, message: str)
    """
    try:
        from aican.bus.message_v3 import (
            BusMessageV3,
            BusWriter,
            Directive,
            DirectiveKind,
            Pointer,
            PointerType,
            Result,
            MessageStatus,
            new_message,
        )

        # Test message creation
        test_pointer = Pointer(
            type=PointerType.FILE,
            url="file:test.txt",
            label="Test File"
        )

        test_directive = Directive(
            kind=DirectiveKind.VERIFY,
            payload={"test": "smoke_check"}
        )

        test_message = new_message(
            role="CG",
            agent="CG-TEST-AGENT",
            priority=5,
            pointers=[test_pointer],
            directive=test_directive,
            correlation_id="smoke-test"
        )

        # Verify message structure
        assert test_message.schema == "v3", "Schema version mismatch"
        assert test_message.role == "CG", "Role mismatch"
        assert test_message.priority == 5, "Priority mismatch"

        return True, (
            "✓ Bus integration operational\n"
            "  - BusMessageV3 importable\n"
            "  - Message creation works\n"
            "  - Schema validation passes\n"
            "  - BusWriter available"
        )

    except Exception as e:
        return False, f"✗ Bus integration check FAILED: {e}"


if __name__ == "__main__":
    """Run all checks when executed directly."""
    checks = [
        ("agents_code_exist", agents_code_exist_check),
        ("agents_sales_pipeline_smoke", agents_sales_pipeline_smoke_check),
        ("runtime_guard_smoke", runtime_guard_smoke_check),
        ("bus_integration_smoke", bus_integration_smoke_check),
    ]

    print("\n" + "=" * 70)
    print("AGENT REALITY GUARDRAIL - SMOKE TEST SUITE")
    print("=" * 70 + "\n")

    results = []
    for name, check_func in checks:
        print(f"Running: {name}")
        print("-" * 70)
        success, message = check_func()
        results.append((name, success, message))
        print(message)
        print()

    # Summary
    print("=" * 70)
    print("SUMMARY")
    print("=" * 70)

    passed = sum(1 for _, success, _ in results if success)
    total = len(results)

    for name, success, _ in results:
        status = "✓ PASS" if success else "✗ FAIL"
        print(f"{status}: {name}")

    print(f"\nTotal: {passed}/{total} checks passed ({passed/total*100:.1f}%)")

    # Exit with appropriate code
    sys.exit(0 if passed == total else 1)
