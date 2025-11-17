"""
Unit tests for aican.orchestration.cg_orchestrator

Tests the CG Orchestrator MVP:
- Bus message validation
- DIRECTIVE processing (idempotency)
- Correlation ID generation
- STATUS message creation
"""

import json
import datetime as dt
from unittest.mock import Mock, patch, MagicMock

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from aican.orchestration.cg_orchestrator import (
    CGOrchestrator,
    CGOrchestratorConfig,
    BUS_ISSUE_URL,
)
from aican.orchestrator.bus_schema_v3 import BusMessageV3, MessageType, Priority, Actor


class TestCGOrchestratorValidation:
    """Test bus message validation."""

    def test_validate_valid_message(self):
        """Valid message should pass validation."""
        config = CGOrchestratorConfig(dry_run=True)
        orchestrator = CGOrchestrator(config)

        valid_msg = {
            "schema": "v3",
            "type": "DIRECTIVE",
            "actor": "SYSTEM",
            "priority": "P0",
            "correlation_id": "test-123",
            "idempotency_key": "test-idem-123",
            "target": ["CG"],
            "timestamp": dt.datetime.utcnow().isoformat() + "Z"
        }

        # Should not raise
        orchestrator.validate_bus_message(valid_msg)

    def test_validate_missing_field(self):
        """Missing required field should raise ValueError."""
        config = CGOrchestratorConfig(dry_run=True)
        orchestrator = CGOrchestrator(config)

        invalid_msg = {
            "schema": "v3",
            "type": "DIRECTIVE",
            # Missing other required fields
        }

        try:
            orchestrator.validate_bus_message(invalid_msg)
            assert False, "Should have raised ValueError"
        except ValueError as e:
            assert "Missing required field" in str(e)

    def test_validate_invalid_schema(self):
        """Invalid schema should raise ValueError."""
        config = CGOrchestratorConfig(dry_run=True)
        orchestrator = CGOrchestrator(config)

        invalid_msg = {
            "schema": "v2",  # Wrong schema
            "type": "DIRECTIVE",
            "actor": "SYSTEM",
            "priority": "P0",
            "correlation_id": "test-123",
            "idempotency_key": "test-idem-123",
            "target": ["CG"],
            "timestamp": dt.datetime.utcnow().isoformat() + "Z"
        }

        try:
            orchestrator.validate_bus_message(invalid_msg)
            assert False, "Should have raised ValueError"
        except ValueError as e:
            assert "Invalid schema" in str(e)

    def test_validate_invalid_type(self):
        """Invalid message type should raise ValueError."""
        config = CGOrchestratorConfig(dry_run=True)
        orchestrator = CGOrchestrator(config)

        invalid_msg = {
            "schema": "v3",
            "type": "INVALID_TYPE",
            "actor": "SYSTEM",
            "priority": "P0",
            "correlation_id": "test-123",
            "idempotency_key": "test-idem-123",
            "target": ["CG"],
            "timestamp": dt.datetime.utcnow().isoformat() + "Z"
        }

        try:
            orchestrator.validate_bus_message(invalid_msg)
            assert False, "Should have raised ValueError"
        except ValueError as e:
            assert "Invalid type" in str(e)


class TestCGOrchestratorDirectiveHandling:
    """Test DIRECTIVE message processing."""

    def test_handle_directive_success(self):
        """Valid DIRECTIVE should be processed and return STATUS."""
        config = CGOrchestratorConfig(dry_run=True)
        orchestrator = CGOrchestrator(config)

        directive = {
            "schema": "v3",
            "type": "DIRECTIVE",
            "actor": "SYSTEM",
            "priority": "P0",
            "correlation_id": "system-123",
            "idempotency_key": "test-directive-001",
            "target": ["CG"],
            "timestamp": dt.datetime.utcnow().isoformat() + "Z",
            "event": "coordination:run_experiment",
            "pointers": {"issue": BUS_ISSUE_URL},
            "metadata": {
                "directive": "RUN_EXPERIMENT",
                "hypothesis_id": "H1",
                "experiment_id": "E1"
            },
            "notes": "Test directive"
        }

        status = orchestrator.handle_directive(directive)

        assert status is not None
        assert status.type == MessageType.STATUS
        assert status.actor == Actor.CG
        assert "dispatched" in status.notes.lower()
        assert status.metadata.get("hypothesis_id") == "H1"
        assert status.metadata.get("experiment_id") == "E1"

    def test_handle_directive_idempotency(self):
        """Duplicate DIRECTIVE should be skipped (idempotent)."""
        config = CGOrchestratorConfig(dry_run=True)
        orchestrator = CGOrchestrator(config)

        directive = {
            "schema": "v3",
            "type": "DIRECTIVE",
            "actor": "SYSTEM",
            "priority": "P0",
            "correlation_id": "system-123",
            "idempotency_key": "test-directive-duplicate",
            "target": ["CG"],
            "timestamp": dt.datetime.utcnow().isoformat() + "Z",
            "metadata": {},
        }

        # First call should process
        status1 = orchestrator.handle_directive(directive)
        assert status1 is not None

        # Second call should skip (idempotent)
        status2 = orchestrator.handle_directive(directive)
        assert status2 is None

    def test_handle_directive_not_for_cg(self):
        """DIRECTIVE not targeted to CG should be skipped."""
        config = CGOrchestratorConfig(dry_run=True)
        orchestrator = CGOrchestrator(config)

        directive = {
            "schema": "v3",
            "type": "DIRECTIVE",
            "actor": "SYSTEM",
            "priority": "P0",
            "correlation_id": "system-123",
            "idempotency_key": "test-directive-other",
            "target": ["CC", "CU"],  # Not for CG
            "timestamp": dt.datetime.utcnow().isoformat() + "Z",
            "metadata": {},
        }

        status = orchestrator.handle_directive(directive)
        assert status is None

    def test_handle_directive_all_target(self):
        """DIRECTIVE with ALL target should be processed by CG."""
        config = CGOrchestratorConfig(dry_run=True)
        orchestrator = CGOrchestrator(config)

        directive = {
            "schema": "v3",
            "type": "DIRECTIVE",
            "actor": "SYSTEM",
            "priority": "P1",
            "correlation_id": "system-456",
            "idempotency_key": "test-directive-all",
            "target": ["ALL"],
            "timestamp": dt.datetime.utcnow().isoformat() + "Z",
            "metadata": {},
        }

        status = orchestrator.handle_directive(directive)
        assert status is not None

    def test_handle_non_directive_raises_error(self):
        """Non-DIRECTIVE message should raise ValueError."""
        config = CGOrchestratorConfig(dry_run=True)
        orchestrator = CGOrchestrator(config)

        status_msg = {
            "schema": "v3",
            "type": "STATUS",  # Not DIRECTIVE
            "actor": "CC",
            "priority": "P2",
            "correlation_id": "cc-123",
            "idempotency_key": "status-001",
            "target": ["ALL"],
            "timestamp": dt.datetime.utcnow().isoformat() + "Z",
        }

        try:
            orchestrator.handle_directive(status_msg)
            assert False, "Should have raised ValueError"
        except ValueError as e:
            assert "Expected DIRECTIVE" in str(e)


class TestCGOrchestratorCorrelationID:
    """Test correlation ID generation."""

    def test_correlation_id_format(self):
        """Correlation ID should follow cg-YYYYMMDD-HHMMSS-XXXXXX format."""
        config = CGOrchestratorConfig(dry_run=True)
        orchestrator = CGOrchestrator(config)

        corr_id = orchestrator._generate_correlation_id()

        assert corr_id.startswith("cg-")
        parts = corr_id.split("-")
        assert len(parts) >= 4  # cg, date, time, uuid
        # Date part should be 8 digits
        assert len(parts[1]) == 8
        assert parts[1].isdigit()

    def test_correlation_id_uniqueness(self):
        """Each correlation ID should be unique."""
        config = CGOrchestratorConfig(dry_run=True)
        orchestrator = CGOrchestrator(config)

        ids = [orchestrator._generate_correlation_id() for _ in range(10)]
        assert len(set(ids)) == 10  # All unique


class TestCGOrchestratorDryRun:
    """Test dry run mode."""

    def test_dry_run_no_api_call(self):
        """Dry run should not trigger actual API calls."""
        config = CGOrchestratorConfig(dry_run=True)
        orchestrator = CGOrchestrator(config)

        directive = {
            "schema": "v3",
            "type": "DIRECTIVE",
            "actor": "SYSTEM",
            "priority": "P0",
            "correlation_id": "system-789",
            "idempotency_key": "test-dry-run",
            "target": ["CG"],
            "timestamp": dt.datetime.utcnow().isoformat() + "Z",
            "metadata": {},
        }

        # Should not raise even without mocking requests
        status = orchestrator.handle_directive(directive)
        assert status is not None
        assert "DRY RUN" in status.notes or status.metadata.get("dry_run") is True


def run_all_tests():
    """Run all tests manually."""
    import inspect

    test_classes = [
        TestCGOrchestratorValidation,
        TestCGOrchestratorDirectiveHandling,
        TestCGOrchestratorCorrelationID,
        TestCGOrchestratorDryRun,
    ]

    total_tests = 0
    passed_tests = 0
    failed_tests = []

    for test_class in test_classes:
        print(f"\n{'=' * 60}")
        print(f"Running {test_class.__name__}")
        print(f"{'=' * 60}")

        test_instance = test_class()
        test_methods = [
            method for method in dir(test_instance)
            if method.startswith("test_") and callable(getattr(test_instance, method))
        ]

        for method_name in test_methods:
            total_tests += 1
            try:
                method = getattr(test_instance, method_name)
                method()
                print(f"✓ {method_name}")
                passed_tests += 1
            except Exception as e:
                print(f"✗ {method_name}: {e}")
                failed_tests.append((test_class.__name__, method_name, str(e)))

    print(f"\n{'=' * 60}")
    print(f"Test Results: {passed_tests}/{total_tests} passed")
    print(f"{'=' * 60}")

    if failed_tests:
        print("\nFailed tests:")
        for class_name, method_name, error in failed_tests:
            print(f"  {class_name}.{method_name}: {error}")
        return False
    else:
        print("\n✓ All tests passed!")
        return True


if __name__ == "__main__":
    success = run_all_tests()
    exit(0 if success else 1)
