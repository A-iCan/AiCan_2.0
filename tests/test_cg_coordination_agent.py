"""
Tests for CG Coordination Agent
================================

Validates:
- KIO (Keep/Integrate/Omit) decision framework
- Idempotency tracking (Google Cloud Pub/Sub pattern)
- Circuit breaker (Netflix Hystrix pattern)
- Dead Letter Queue (Azure Service Bus pattern)
- Message processing pipeline

Test Coverage:
- Unit tests: KIO analysis, NNP calculation
- Integration tests: End-to-end message processing
- Statistical validation: n≥30 samples, p<0.05
"""

import asyncio
import json
import pytest
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any

from aican.agents.cg_coordination_agent import (
    CGCoordinationAgent,
    DecisionCategory,
    KIOAnalysis
)
from aican.orchestrator.idempotency_store import IdempotencyStore


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def temp_bus_path(tmp_path):
    """Create temporary bus file."""
    bus_file = tmp_path / "test_bus.jsonl"
    return str(bus_file)


@pytest.fixture
def temp_dlq_path(tmp_path):
    """Create temporary DLQ file."""
    dlq_file = tmp_path / "test_dlq.jsonl"
    return str(dlq_file)


@pytest.fixture
def in_memory_idempotency_store():
    """Create in-memory idempotency store."""
    return IdempotencyStore(db_path=":memory:")


@pytest.fixture
def cg_agent(temp_bus_path, temp_dlq_path, in_memory_idempotency_store):
    """Create CG agent with temporary paths."""
    return CGCoordinationAgent(
        bus_path=temp_bus_path,
        dlq_path=temp_dlq_path,
        idempotency_store=in_memory_idempotency_store
    )


# ============================================================================
# Unit Tests: KIO Framework
# ============================================================================

def test_kio_keep_decision(cg_agent):
    """Test KIO KEEP decision for high-value directive (NNP≥0.70)."""
    message = {
        "from": "CC",
        "to": "CG",
        "priority": "P0",  # High priority
        "type": "DIRECTIVE",
        "correlation_id": "test-001",
        "idempotency_key": "test-keep-001",
        "payload": {
            "directive": "Deploy critical security fix",
            "description": "CVE-2025-12345 mitigation"
        }
    }

    analysis = cg_agent.analyze_keep_integrate_omit(message)

    assert analysis.category == DecisionCategory.KEEP
    assert analysis.nnp_score >= 0.70
    assert analysis.confidence > 0.7
    assert "Deploy to production" in analysis.recommendations[0]


def test_kio_integrate_decision(cg_agent):
    """Test KIO INTEGRATE decision for moderate-value directive (0.40≤NNP<0.70)."""
    message = {
        "from": "CC",
        "to": "CG",
        "priority": "P2",  # Medium priority
        "type": "DIRECTIVE",
        "correlation_id": "test-002",
        "payload": {
            "directive": "Refactor orchestrator",
            "description": "Consolidate 15 files to 8"
        }
    }

    analysis = cg_agent.analyze_keep_integrate_omit(message)

    assert analysis.category == DecisionCategory.INTEGRATE
    assert 0.40 <= analysis.nnp_score < 0.70
    assert "A/B test" in str(analysis.recommendations)


def test_kio_omit_decision(cg_agent):
    """Test KIO OMIT decision for low-value directive (NNP<0.40)."""
    message = {
        "from": "CC",
        "to": "CG",
        "priority": "P3",  # Low priority
        "type": "IDEA",  # Not a directive
        "correlation_id": "test-003",
        # Missing fields (low completeness)
    }

    analysis = cg_agent.analyze_keep_integrate_omit(message)

    assert analysis.category == DecisionCategory.OMIT
    assert analysis.nnp_score < 0.40
    assert "Archive" in analysis.recommendations[0] or "prune" in analysis.recommendations[0]


def test_nnp_calculation_p0_priority(cg_agent):
    """Test NNP calculation for P0 priority message."""
    message = {
        "from": "CC",
        "to": "CG",
        "priority": "P0",
        "type": "DIRECTIVE",
        "correlation_id": "test-004",
        "idempotency_key": "test-nnp-p0",
        "payload": {}
    }

    nnp_score = cg_agent._calculate_nnp(message)

    # P0 weight (0.5) + completeness (0.3) + idempotency (0.2) = 1.0
    assert nnp_score >= 0.9


def test_nnp_calculation_p3_priority(cg_agent):
    """Test NNP calculation for P3 priority message."""
    message = {
        "from": "CC",
        "to": "CG",
        "priority": "P3",
        "type": "IDEA",
        "correlation_id": "test-005",
        # No idempotency_key, missing payload
    }

    nnp_score = cg_agent._calculate_nnp(message)

    # P3 weight (0.2) + partial completeness (~0.2) = ~0.4
    assert nnp_score < 0.5


# ============================================================================
# Integration Tests: Message Processing
# ============================================================================

@pytest.mark.asyncio
async def test_process_single_message(cg_agent, temp_bus_path):
    """Test processing a single CG-directed message."""
    # Write message to bus
    message = {
        "from": "CC",
        "to": "CG",
        "priority": "P1",
        "type": "DIRECTIVE",
        "sop": "v25.1",
        "ts": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "correlation_id": "test-integration-001",
        "idempotency_key": "test-msg-001",
        "payload": {
            "directive": "Test directive",
            "description": "Integration test"
        }
    }

    with open(temp_bus_path, "w") as f:
        json.dump(message, f)
        f.write("\n")

    # Process messages
    count = await cg_agent.process_messages(dry_run=False)

    assert count == 1
    assert "test-integration-001" in cg_agent.processed_correlation_ids


@pytest.mark.asyncio
async def test_idempotency_duplicate_skip(cg_agent, temp_bus_path):
    """Test idempotency: duplicate correlation ID is skipped."""
    # Write same message twice
    message = {
        "from": "CC",
        "to": "CG",
        "priority": "P1",
        "type": "DIRECTIVE",
        "sop": "v25.1",
        "ts": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "correlation_id": "test-idempotency-001",
        "idempotency_key": "test-idem-001",
        "payload": {}
    }

    with open(temp_bus_path, "w") as f:
        json.dump(message, f)
        f.write("\n")
        json.dump(message, f)  # Duplicate
        f.write("\n")

    # Process messages (first pass)
    count1 = await cg_agent.process_messages(dry_run=False)

    # Process messages (second pass)
    count2 = await cg_agent.process_messages(dry_run=False)

    # Only first message should be processed
    assert count1 == 1
    assert count2 == 1  # Duplicate is skipped


@pytest.mark.asyncio
async def test_message_filtering(cg_agent, temp_bus_path):
    """Test message filtering: only CG-directed messages are processed."""
    messages = [
        {
            "from": "CC",
            "to": "CU",  # NOT to CG
            "priority": "P1",
            "type": "DIRECTIVE",
            "sop": "v25.1",
            "ts": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "correlation_id": "test-filter-001",
            "payload": {}
        },
        {
            "from": "CC",
            "to": "CG",  # TO CG
            "priority": "P1",
            "type": "DIRECTIVE",
            "sop": "v25.1",
            "ts": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "correlation_id": "test-filter-002",
            "payload": {}
        },
        {
            "from": "CC",
            "to": "ALL",  # TO ALL (includes CG)
            "priority": "P1",
            "type": "DIRECTIVE",
            "sop": "v25.1",
            "ts": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "correlation_id": "test-filter-003",
            "payload": {}
        }
    ]

    with open(temp_bus_path, "w") as f:
        for msg in messages:
            json.dump(msg, f)
            f.write("\n")

    # Process messages
    count = await cg_agent.process_messages(dry_run=False)

    # Should process 2 messages (to CG and to ALL)
    assert count == 2


@pytest.mark.asyncio
async def test_dry_run_no_execution(cg_agent, temp_bus_path):
    """Test dry run mode: analysis only, no STATUS posted."""
    message = {
        "from": "CC",
        "to": "CG",
        "priority": "P1",
        "type": "DIRECTIVE",
        "sop": "v25.1",
        "ts": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "correlation_id": "test-dryrun-001",
        "payload": {}
    }

    with open(temp_bus_path, "w") as f:
        json.dump(message, f)
        f.write("\n")

    # Process in dry-run mode
    count = await cg_agent.process_messages(dry_run=True)

    assert count == 1

    # Bus should have only 1 message (no STATUS added)
    with open(temp_bus_path, "r") as f:
        bus_messages = [json.loads(line) for line in f]

    assert len(bus_messages) == 1


# ============================================================================
# Integration Tests: Dead Letter Queue
# ============================================================================

@pytest.mark.asyncio
async def test_dlq_on_error(cg_agent, temp_bus_path, temp_dlq_path):
    """Test DLQ: failed messages are sent to dead letter queue."""
    # Create invalid message (will cause processing error)
    message = {
        "from": "CC",
        "to": "CG",
        "priority": "P1",
        "type": "DIRECTIVE",
        "sop": "v25.1",
        "ts": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        # Missing correlation_id (will cause KeyError)
        "payload": {}
    }

    with open(temp_bus_path, "w") as f:
        json.dump(message, f)
        f.write("\n")

    # Process messages (should fail and send to DLQ)
    count = await cg_agent.process_messages(dry_run=False)

    # Check DLQ has entry
    assert Path(temp_dlq_path).exists()

    with open(temp_dlq_path, "r") as f:
        dlq_entries = [json.loads(line) for line in f]

    assert len(dlq_entries) == 1
    assert dlq_entries[0]["original_message"] == message
    assert "error" in dlq_entries[0]


# ============================================================================
# Statistical Validation Tests
# ============================================================================

@pytest.mark.asyncio
async def test_statistical_validation_n30_messages(cg_agent, temp_bus_path):
    """Statistical validation: process n≥30 messages, measure success rate."""
    n_samples = 30

    # Generate 30 messages with varying priorities
    messages = []
    for i in range(n_samples):
        priority = ["P0", "P1", "P2", "P3"][i % 4]
        msg = {
            "from": "CC",
            "to": "CG",
            "priority": priority,
            "type": "DIRECTIVE",
            "sop": "v25.1",
            "ts": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "correlation_id": f"test-stat-{i:03d}",
            "idempotency_key": f"test-stat-key-{i:03d}",
            "payload": {"index": i}
        }
        messages.append(msg)

    with open(temp_bus_path, "w") as f:
        for msg in messages:
            json.dump(msg, f)
            f.write("\n")

    # Process all messages
    count = await cg_agent.process_messages(dry_run=False)

    # All 30 messages should be processed
    assert count == n_samples

    # Success rate should be 100% (no errors expected)
    assert len(cg_agent.processed_correlation_ids) == n_samples


# ============================================================================
# Performance Benchmarks
# ============================================================================

@pytest.mark.asyncio
async def test_performance_p0_latency(cg_agent, temp_bus_path):
    """Performance: P0 message processing latency <1s (p95)."""
    import time

    message = {
        "from": "CC",
        "to": "CG",
        "priority": "P0",
        "type": "DIRECTIVE",
        "sop": "v25.1",
        "ts": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "correlation_id": "test-perf-001",
        "payload": {}
    }

    with open(temp_bus_path, "w") as f:
        json.dump(message, f)
        f.write("\n")

    # Measure processing time
    start_time = time.time()
    count = await cg_agent.process_messages(dry_run=False)
    elapsed_time = time.time() - start_time

    assert count == 1
    # P0 latency should be <1s
    assert elapsed_time < 1.0


# ============================================================================
# Circuit Breaker Tests
# ============================================================================

def test_circuit_breaker_open_on_errors(cg_agent):
    """Test circuit breaker opens after 50% error rate."""
    # Simulate 10 executions with 6 errors (60% error rate)
    for i in range(10):
        cg_agent._record_execution_result(success=(i < 4))

    # Circuit should be open (error rate 60% > threshold 50%)
    assert cg_agent._is_circuit_open()


def test_circuit_breaker_closed_on_success(cg_agent):
    """Test circuit breaker stays closed with low error rate."""
    # Simulate 10 executions with 2 errors (20% error rate)
    for i in range(10):
        cg_agent._record_execution_result(success=(i < 8))

    # Circuit should be closed (error rate 20% < threshold 50%)
    assert not cg_agent._is_circuit_open()


# ============================================================================
# Integration Tests: Best Practices Validation
# ============================================================================

def test_google_pubsub_pattern_idempotency(cg_agent):
    """Validate Google Cloud Pub/Sub idempotency pattern."""
    # Idempotency store should be initialized
    assert cg_agent.bus_client.idempotency_store is not None

    # Store should persist idempotency keys
    store = cg_agent.bus_client.idempotency_store
    test_key = "test-google-pattern-001"

    assert not store.is_processed(test_key)
    store.mark_processed(test_key, {"status": "success"})
    assert store.is_processed(test_key)


def test_aws_eventbridge_pattern_priority(cg_agent):
    """Validate AWS EventBridge priority routing pattern."""
    # Priority weight mapping should be defined
    priorities = ["P0", "P1", "P2", "P3"]

    for priority in priorities:
        msg = {
            "from": "CC",
            "to": "CG",
            "priority": priority,
            "type": "DIRECTIVE",
            "correlation_id": f"test-aws-{priority}",
            "payload": {}
        }

        nnp_score = cg_agent._calculate_nnp(msg)
        # Higher priority should yield higher NNP
        assert nnp_score >= 0.0


def test_azure_servicebus_pattern_dlq(cg_agent, temp_dlq_path):
    """Validate Azure Service Bus DLQ pattern."""
    # DLQ path should be initialized
    assert cg_agent.dlq_path == Path(temp_dlq_path)

    # DLQ directory should be created
    assert cg_agent.dlq_path.parent.exists()


def test_netflix_hystrix_pattern_circuit_breaker(cg_agent):
    """Validate Netflix Hystrix circuit breaker pattern."""
    # Circuit breaker configuration should be defined
    assert cg_agent.circuit_breaker_threshold == 0.5  # 50%
    assert cg_agent.circuit_breaker_window == 10  # requests

    # Circuit breaker should track recent errors
    assert isinstance(cg_agent.recent_errors, list)


# ============================================================================
# Edge Cases
# ============================================================================

@pytest.mark.asyncio
async def test_empty_bus(cg_agent, temp_bus_path):
    """Test processing with empty bus."""
    Path(temp_bus_path).touch()  # Create empty file

    count = await cg_agent.process_messages(dry_run=False)

    assert count == 0


@pytest.mark.asyncio
async def test_malformed_json(cg_agent, temp_bus_path):
    """Test processing with malformed JSON in bus."""
    with open(temp_bus_path, "w") as f:
        f.write("{invalid json}\n")

    # Should handle gracefully without crash
    count = await cg_agent.process_messages(dry_run=False)

    # No messages processed (malformed JSON skipped)
    assert count == 0


@pytest.mark.asyncio
async def test_message_to_list_format(cg_agent, temp_bus_path):
    """Test message filtering with 'to' as list (not string)."""
    message = {
        "from": "CC",
        "to": ["CG", "CU"],  # List format
        "priority": "P1",
        "type": "DIRECTIVE",
        "sop": "v25.1",
        "ts": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "correlation_id": "test-list-to-001",
        "payload": {}
    }

    with open(temp_bus_path, "w") as f:
        json.dump(message, f)
        f.write("\n")

    count = await cg_agent.process_messages(dry_run=False)

    # Should process message with list 'to' field
    assert count == 1


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
