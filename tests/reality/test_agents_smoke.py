"""
Agent Smoke Tests - Reality-based verification of agent ecosystem

These tests verify that agent claims are backed by actual functionality,
not just file existence or import success.

Philosophy:
    "Structure without behavior is worthless"

    Testing that files exist or modules import is like checking a car
    has wheels but never starting the engine. Always test actual
    functionality with real data.

Author: Claude Code (CC) - Infrastructure Agent
Date: 2025-11-16
SOP: v25.1 Anti-Hallucination Protocol Compliant
"""

import pytest
import subprocess
import sys
from pathlib import Path


class TestAgentCodeReality:
    """Test that P0 agent code exists and is importable."""

    def test_agents_code_exist_via_verify_claim(self):
        """
        Verify P0 agent classes can be imported using verify_claim.py.

        This uses the same mechanism as CI/CD to ensure consistency.
        """
        result = subprocess.run(
            ["python3", "scripts/verify_claim.py", "agents_code_exist", "--quiet"],
            capture_output=True,
            text=True,
            cwd=Path(__file__).parent.parent.parent,
        )

        # Should succeed (exit code 0)
        assert result.returncode == 0, (
            f"Agent code verification failed:\n"
            f"STDOUT: {result.stdout}\n"
            f"STDERR: {result.stderr}"
        )

        # Should contain verdict
        assert "VERDICT:" in result.stdout
        assert "TRUE" in result.stdout

    def test_gmail_product_agent_importable(self):
        """Test GmailProductAgent can be imported."""
        from aican.agents.gmail_product_agent import GmailProductAgent
        assert GmailProductAgent is not None

    def test_notion_integration_agent_importable(self):
        """Test NotionIntegrationAgent can be imported."""
        from aican.agents.notion_integration_agent import NotionIntegrationAgent
        assert NotionIntegrationAgent is not None

    def test_n8n_automation_agent_importable(self):
        """Test N8nAutomationAgent can be imported."""
        from aican.agents.n8n_automation_agent import N8nAutomationAgent
        assert N8nAutomationAgent is not None

    def test_product_agent_h59_importable(self):
        """Test ProductAgentH59 can be imported."""
        from aican.agents.product_agent_h59 import ProductAgentH59
        assert ProductAgentH59 is not None

    def test_master_orchestrator_importable(self):
        """Test MasterOrchestratorTu can be imported."""
        from aican.agents.master_orchestrator_tu import MasterOrchestratorTu
        assert MasterOrchestratorTu is not None

    def test_domain_models_importable(self):
        """Test domain models can be imported."""
        from aican.domain.models import LeadRecord, OpportunityRecord
        assert LeadRecord is not None
        assert OpportunityRecord is not None


class TestAgentSalesPipelineSmoke:
    """Test that sales pipeline agents can be instantiated and used."""

    def test_sales_pipeline_smoke_via_verify_claim(self):
        """
        Verify sales pipeline smoke test passes using verify_claim.py.

        This tests:
        - LeadRecord creation
        - ProductAgentH59 instantiation
        - GmailProductAgent instantiation

        This uses the same mechanism as CI/CD to ensure consistency.
        """
        result = subprocess.run(
            ["python3", "scripts/verify_claim.py", "agents_sales_pipeline_smoke", "--quiet"],
            capture_output=True,
            text=True,
            cwd=Path(__file__).parent.parent.parent,
        )

        # Should succeed (exit code 0)
        assert result.returncode == 0, (
            f"Sales pipeline smoke test failed:\n"
            f"STDOUT: {result.stdout}\n"
            f"STDERR: {result.stderr}"
        )

        # Should contain verdict
        assert "VERDICT:" in result.stdout
        assert "TRUE" in result.stdout

    def test_lead_record_creation(self):
        """Test LeadRecord can be created with real data."""
        from aican.domain.models import LeadRecord
        import uuid

        lead = LeadRecord(
            id=str(uuid.uuid4()),
            email="smoke@example.com",
            name="Smoke Test",
            tags=[]
        )

        assert lead.email == "smoke@example.com"
        assert lead.name == "Smoke Test"
        assert isinstance(lead.tags, list)

    def test_product_agent_h59_instantiation(self):
        """Test ProductAgentH59 can be instantiated."""
        from aican.agents.product_agent_h59 import ProductAgentH59

        agent = ProductAgentH59()
        assert agent is not None

    def test_gmail_product_agent_instantiation(self):
        """Test GmailProductAgent can be instantiated."""
        from aican.agents.gmail_product_agent import GmailProductAgent

        agent = GmailProductAgent()
        assert agent is not None


class TestRuntimeGuardInfrastructure:
    """Test that runtime guard infrastructure exists and works."""

    def test_runtime_guard_importable(self):
        """Test runtime_guard module can be imported."""
        from aican.agents import runtime_guard
        assert runtime_guard is not None

    def test_check_core_agents_callable(self):
        """Test check_core_agents() can be called."""
        from aican.agents.runtime_guard import check_core_agents

        statuses = check_core_agents()

        # Should return a list
        assert isinstance(statuses, list)

        # Should have at least one agent
        assert len(statuses) > 0

        # Each status should have expected fields
        for status in statuses:
            assert hasattr(status, "name")
            assert hasattr(status, "is_running")
            assert hasattr(status, "expected_process_hint")
            assert hasattr(status, "p0_required")

    def test_get_operational_status_callable(self):
        """Test get_operational_status() can be called."""
        from aican.agents.runtime_guard import get_operational_status

        status = get_operational_status()

        # Should return a dict
        assert isinstance(status, dict)

        # Should have expected keys
        assert "operational" in status
        assert "p0_agents_running" in status
        assert "p0_agents_total" in status
        assert "agents" in status
        assert "blockers" in status

        # operational should be a boolean
        assert isinstance(status["operational"], bool)

        # agent counts should be non-negative
        assert status["p0_agents_running"] >= 0
        assert status["p0_agents_total"] > 0  # Should have at least one P0 agent

    def test_runtime_guard_via_verify_claim(self):
        """
        Verify runtime guard infrastructure check passes using verify_claim.py.

        This uses the same mechanism as CI/CD to ensure consistency.
        """
        result = subprocess.run(
            ["python3", "scripts/verify_claim.py", "agents_runtime_infrastructure", "--quiet"],
            capture_output=True,
            text=True,
            cwd=Path(__file__).parent.parent.parent,
        )

        # Should succeed (exit code 0)
        assert result.returncode == 0, (
            f"Runtime guard infrastructure check failed:\n"
            f"STDOUT: {result.stdout}\n"
            f"STDERR: {result.stderr}"
        )

        # Should contain verdict
        assert "VERDICT:" in result.stdout
        assert "TRUE" in result.stdout


class TestBusIntegration:
    """Test that bus integration works."""

    def test_bus_message_v3_importable(self):
        """Test Bus v3 message classes can be imported."""
        from aican.bus.message_v3 import (
            BusMessageV3,
            BusWriter,
            Directive,
            DirectiveKind,
            Pointer,
            PointerType,
            Result,
            MessageStatus,
        )

        assert BusMessageV3 is not None
        assert BusWriter is not None
        assert Directive is not None
        assert DirectiveKind is not None
        assert Pointer is not None
        assert PointerType is not None
        assert Result is not None
        assert MessageStatus is not None

    def test_report_agent_status_to_bus_script_exists(self):
        """Test report_agent_status_to_bus.py script exists and is executable."""
        script_path = Path(__file__).parent.parent.parent / "scripts" / "report_agent_status_to_bus.py"

        assert script_path.exists(), f"Script not found: {script_path}"
        assert script_path.is_file()
        # Check if executable (on Unix-like systems)
        import os
        assert os.access(script_path, os.X_OK), f"Script not executable: {script_path}"


if __name__ == "__main__":
    # Allow running tests directly
    pytest.main([__file__, "-v"])
