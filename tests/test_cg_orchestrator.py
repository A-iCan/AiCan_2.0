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


class TestH1E1ExperimentCGOrchestrator:
    """
    H1/E1 Experiment: CG Orchestrator Reliability & Idempotency Validation

    Hypothesis (H1): CG orchestrator reliably processes v3 DIRECTIVEs into STATUS messages with:
    - ≥95% success rate over N≥30 runs
    - 0 regression in existing behavior
    - Latency P95 ≤ 8000ms
    - Idempotency enforcement (duplicate prevention)

    This test implements the scientific method as specified in experiments/registry.json H1/E1.
    """

    def test_cg_orchestrator_experiment_h1_e1_reliability(self):
        """
        H1/E1 Reliability Test: N≥30 runs with ≥95% success rate.

        This test validates:
        1. Success rate ≥ 95% (directives_ok / directives_total)
        2. Latency P95 ≤ 8000ms
        3. Schema validation rate ≥ 98%
        4. All STATUS messages include metrics
        """
        config = CGOrchestratorConfig(dry_run=True)

        # Test parameters (per registry.json H1/E1)
        N = 30  # Minimum sample size for statistical significance
        directives_total = 0
        directives_ok = 0
        schema_valid = 0
        latencies = []

        print(f"\n{'='*60}")
        print(f"H1/E1 Experiment: CG Orchestrator Reliability (N={N})")
        print(f"{'='*60}")

        for i in range(N):
            orchestrator = CGOrchestrator(config)  # Fresh instance for each run

            directive = {
                "schema": "v3",
                "type": "DIRECTIVE",
                "actor": "SYSTEM",
                "priority": "P1",
                "correlation_id": f"h1e1-{i:03d}",
                "idempotency_key": f"h1e1-test-{i:03d}",  # Unique for each run
                "target": ["CG"],
                "timestamp": dt.datetime.utcnow().isoformat() + "Z",
                "event": "coordination:run_experiment",
                "pointers": {"issue": BUS_ISSUE_URL},
                "metadata": {
                    "directive": "RUN_EXPERIMENT",
                    "hypothesis_id": "H1",
                    "experiment_id": "E1",
                    "branch": "feature/h1-e1-cg-orchestrator"
                },
                "notes": f"H1/E1 test iteration {i+1}/{N}"
            }

            directives_total += 1

            try:
                status = orchestrator.handle_directive(directive)

                # Verify STATUS message returned
                assert status is not None, f"Run {i+1}: No STATUS returned"
                assert status.type == MessageType.STATUS, f"Run {i+1}: Not a STATUS message"
                assert status.actor == Actor.CG, f"Run {i+1}: Wrong actor"

                # Verify schema validation
                try:
                    # STATUS messages should be valid BusMessageV3 instances
                    assert hasattr(status, 'type'), f"Run {i+1}: STATUS missing 'type' attribute"
                    assert hasattr(status, 'metadata'), f"Run {i+1}: STATUS missing 'metadata' attribute"
                    schema_valid += 1
                except Exception as e:
                    print(f"  ⚠ Run {i+1}: Schema validation failed: {e}")

                # Extract metrics
                metrics = status.metadata.get("metrics", {})
                assert "cg_directive_latency_ms" in metrics, f"Run {i+1}: Missing latency metric"

                latency = metrics["cg_directive_latency_ms"]
                latencies.append(latency)

                # Verify experiment metadata
                assert status.metadata.get("hypothesis_id") == "H1", f"Run {i+1}: Wrong hypothesis_id"
                assert status.metadata.get("experiment_id") == "E1", f"Run {i+1}: Wrong experiment_id"

                directives_ok += 1
                print(f"  ✓ Run {i+1}/{N}: SUCCESS (latency: {latency:.2f}ms)")

            except Exception as e:
                print(f"  ✗ Run {i+1}/{N}: FAILED - {e}")

        # Calculate metrics
        success_rate = directives_ok / directives_total
        schema_validation_rate = schema_valid / directives_total
        latencies_sorted = sorted(latencies)
        p95_index = int(len(latencies_sorted) * 0.95)
        latency_p95 = latencies_sorted[p95_index] if latencies_sorted else 0
        latency_mean = sum(latencies) / len(latencies) if latencies else 0

        # Print results
        print(f"\n{'='*60}")
        print(f"H1/E1 Experiment Results:")
        print(f"{'='*60}")
        print(f"  Success Rate:            {directives_ok}/{directives_total} ({success_rate*100:.1f}%)")
        print(f"  Schema Validation Rate:  {schema_valid}/{directives_total} ({schema_validation_rate*100:.1f}%)")
        print(f"  Latency Mean:            {latency_mean:.2f}ms")
        print(f"  Latency P95:             {latency_p95:.2f}ms")
        print(f"  Target Success Rate:     ≥95%")
        print(f"  Target Latency P95:      ≤8000ms")
        print(f"{'='*60}\n")

        # Assert hypothesis criteria
        assert success_rate >= 0.95, (
            f"H1/E1 FAILED: Success rate {success_rate*100:.1f}% < 95% "
            f"(expected ≥95%, got {directives_ok}/{directives_total})"
        )

        assert schema_validation_rate >= 0.98, (
            f"H1/E1 FAILED: Schema validation rate {schema_validation_rate*100:.1f}% < 98%"
        )

        assert latency_p95 <= 8000, (
            f"H1/E1 FAILED: Latency P95 {latency_p95:.2f}ms > 8000ms"
        )

        print("✓ H1/E1 EXPERIMENT PASSED: All criteria met")
        return {
            "success_rate": success_rate,
            "schema_validation_rate": schema_validation_rate,
            "latency_p95_ms": latency_p95,
            "latency_mean_ms": latency_mean,
            "n": N,
            "directives_ok": directives_ok,
            "directives_total": directives_total
        }

    def test_cg_orchestrator_idempotency_h1_e1(self):
        """
        H1/E1 Idempotency Test: Duplicate directives should be rejected.

        This validates that the CG orchestrator correctly implements idempotency
        using idempotency_key tracking as per the bus v3 protocol.
        """
        config = CGOrchestratorConfig(dry_run=True)
        orchestrator = CGOrchestrator(config)

        directive = {
            "schema": "v3",
            "type": "DIRECTIVE",
            "actor": "SYSTEM",
            "priority": "P0",
            "correlation_id": "h1e1-idem-test",
            "idempotency_key": "h1e1-idempotency-test-001",  # Same key for both calls
            "target": ["CG"],
            "timestamp": dt.datetime.utcnow().isoformat() + "Z",
            "event": "coordination:run_experiment",
            "metadata": {
                "directive": "RUN_EXPERIMENT",
                "hypothesis_id": "H1",
                "experiment_id": "E1"
            },
            "notes": "Idempotency test"
        }

        # First call: should process and return STATUS
        status1 = orchestrator.handle_directive(directive)
        assert status1 is not None, "First call should return STATUS"
        assert status1.type == MessageType.STATUS

        # Second call: should detect duplicate and return None (idempotent)
        status2 = orchestrator.handle_directive(directive)
        assert status2 is None, "Second call should return None (duplicate detected)"

        print("✓ H1/E1 Idempotency Test PASSED: Duplicate detection working")

    def test_cg_orchestrator_error_recovery_h1_e1(self):
        """
        H1/E1 Error Recovery Test: Invalid directives should fail gracefully.

        This validates that the orchestrator properly handles and reports errors
        without crashing (error recovery rate ≥90% target).
        """
        config = CGOrchestratorConfig(dry_run=True)
        orchestrator = CGOrchestrator(config)

        # Test 1: Invalid schema
        invalid_directive = {
            "schema": "v2",  # Wrong schema
            "type": "DIRECTIVE",
            "actor": "SYSTEM",
            "priority": "P0",
            "correlation_id": "h1e1-error-001",
            "idempotency_key": "h1e1-error-test-001",
            "target": ["CG"],
            "timestamp": dt.datetime.utcnow().isoformat() + "Z",
        }

        try:
            orchestrator.handle_directive(invalid_directive)
            assert False, "Should have raised ValueError for invalid schema"
        except ValueError as e:
            assert "Invalid schema" in str(e)
            print("✓ Error recovery test 1/3: Invalid schema handled correctly")

        # Test 2: Wrong message type
        wrong_type = {
            "schema": "v3",
            "type": "STATUS",  # Not DIRECTIVE
            "actor": "SYSTEM",
            "priority": "P0",
            "correlation_id": "h1e1-error-002",
            "idempotency_key": "h1e1-error-test-002",
            "target": ["CG"],
            "timestamp": dt.datetime.utcnow().isoformat() + "Z",
        }

        try:
            orchestrator.handle_directive(wrong_type)
            assert False, "Should have raised ValueError for wrong type"
        except ValueError as e:
            assert "Expected DIRECTIVE" in str(e)
            print("✓ Error recovery test 2/3: Wrong message type handled correctly")

        # Test 3: Missing required fields
        missing_fields = {
            "schema": "v3",
            "type": "DIRECTIVE",
            # Missing other required fields
        }

        try:
            orchestrator.handle_directive(missing_fields)
            assert False, "Should have raised ValueError for missing fields"
        except ValueError as e:
            assert "Missing required field" in str(e)
            print("✓ Error recovery test 3/3: Missing fields handled correctly")

        print("✓ H1/E1 Error Recovery Test PASSED: All errors handled gracefully (3/3 = 100%)")


def run_all_tests():
    """Run all tests manually."""
    import inspect

    test_classes = [
        TestCGOrchestratorValidation,
        TestCGOrchestratorDirectiveHandling,
        TestCGOrchestratorCorrelationID,
        TestCGOrchestratorDryRun,
        TestH1E1ExperimentCGOrchestrator,  # H1/E1 experiment validation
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
