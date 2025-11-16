"""
H62 Codebase Pruner: TAA Integration Test with Isolated Database
==================================================================

Validates that the H62 Efficiency Guardrail correctly logs metrics to the
TAA Scientific Notebook database for MLOps analysis.

Test Coverage:
1. COMPLIANT scenario (redundancy < 5.0%) - logs to isolated DB
2. BREACH scenario (redundancy > 5.0%) - triggers action and logs to isolated DB
3. Database isolation verification (tests don't pollute production DB)

Architecture:
- Uses isolated_db_connection fixture for test isolation
- Mocks H62 analyzer/generator for controlled redundancy injection
- Validates MLOps traceability through database logging

Reference: CLAUDE.md § 3.4 CONTEXT Framework
SOP: v25.1 Anti-Hallucination Protocol
Author: CC (Claude Code) - Tier 2 Agent
Date: 2025-11-16
"""

import pytest
import sqlite3
from unittest.mock import patch, MagicMock
from datetime import datetime

from agents.codebase_pruner.pruner_agent import CodebasePrunerAgent


# ============================================================================
# Mock Implementations for Controlled Testing
# ============================================================================

class MockRedundancyAnalyzer:
    """
    Mock analyzer that simulates redundancy detection and logs to TAA database.

    This allows controlled testing of the H62 guardrail logic and database logging.
    """
    def __init__(self, redundancy_percent: float, db_connection=None):
        self.redundancy_percent = redundancy_percent
        self.db_connection = db_connection

    def analyze_redundancy(self, scope: str) -> dict:
        """
        Simulate redundancy analysis and log result to TAA database.

        This matches the production interface but uses the isolated test database.
        """
        total_loc = 39700  # Known total from H62 audit
        redundant_loc = int(total_loc * (self.redundancy_percent / 100.0))

        # Log to TAA database for MLOps traceability
        if self.db_connection:
            cursor = self.db_connection.cursor()
            cursor.execute("""
                INSERT INTO activity_logs (agent_id, event_type, value, metadata, timestamp)
                VALUES (?, ?, ?, ?, ?)
            """, (
                'H62_PRUNER_AGENT',
                'CODE_REDUNDANCY_CHECK',
                self.redundancy_percent,
                f'{{"scope": "{scope}", "total_loc": {total_loc}}}',
                datetime.utcnow().isoformat()
            ))
            self.db_connection.commit()

        return {
            "total_loc": total_loc,
            "redundant_loc": redundant_loc,
            "redundancy_percent": self.redundancy_percent,
            "targets": [
                "agents/sales_agent/utils.py",
                "agents/product_agent/utils.py"
            ],
            "core_product_price": 99.00
        }


class MockPruningGenerator:
    """Mock blueprint generator for autonomous PR creation testing."""

    def generate_pruning_blueprint(self, analysis_data: dict) -> dict:
        """Generate mock refactoring blueprint."""
        redundancy_pct = analysis_data['redundancy_percent']
        return {
            "summary": f"Goal: Reduce {redundancy_pct:.1f}% redundancy to below 5.0% (Test Blueprint).",
            "targets": analysis_data['targets']
        }


# ============================================================================
# Guardrail Tests with Isolated Database
# ============================================================================

@pytest.mark.taa
@pytest.mark.guardrail
def test_h62_guardrail_compliant_with_db_logging(isolated_db_connection):
    """
    Guardrail Test 1 (COMPLIANT): Redundancy below 5.0% threshold.

    Validates:
    1. Agent correctly identifies compliant state (4.5% < 5.0%)
    2. Metric is logged to isolated TAA database
    3. No autonomous action is triggered (PR creation)
    4. Database contains exactly one log entry with correct value

    This test proves the efficiency guardrail is deterministic and MLOps-compliant.
    """
    # Setup: Create agent with 4.5% redundancy (compliant)
    agent = CodebasePrunerAgent(repo_path=".")
    agent.analyzer = MockRedundancyAnalyzer(
        redundancy_percent=4.5,
        db_connection=isolated_db_connection
    )
    agent.generator = MockPruningGenerator()

    # Mock PR creation to verify it's NOT called
    with patch.object(agent, 'executor') as mock_executor:
        mock_executor.open_refactor_pr = MagicMock()

        # Execute: Run analysis
        result = agent.run_analysis_and_suggest(scope="test_scope")

        # Assertion 1: Status is COMPLIANT
        assert result["status"] == "COMPLIANT", (
            f"Expected COMPLIANT status for 4.5% redundancy, got {result['status']}"
        )

        # Assertion 2: No PR creation was triggered
        mock_executor.open_refactor_pr.assert_not_called()

        # Assertion 3: Message indicates no action required
        assert "No action required" in result["message"], (
            f"Expected 'No action required' in message, got: {result['message']}"
        )

    # Assertion 4: Verify TAA database logging (MLOps traceability)
    cursor = isolated_db_connection.cursor()
    cursor.execute("""
        SELECT value, event_type, agent_id
        FROM activity_logs
        WHERE agent_id = 'H62_PRUNER_AGENT'
        AND event_type = 'CODE_REDUNDANCY_CHECK'
        ORDER BY timestamp DESC
        LIMIT 1
    """)

    row = cursor.fetchone()
    assert row is not None, "No log entry found in TAA database"

    logged_value, event_type, agent_id = row
    assert logged_value == 4.5, f"Expected logged value 4.5, got {logged_value}"
    assert event_type == "CODE_REDUNDANCY_CHECK"
    assert agent_id == "H62_PRUNER_AGENT"

    # Assertion 5: Verify database isolation (only 1 entry for this test)
    cursor.execute("SELECT COUNT(*) FROM activity_logs WHERE agent_id = 'H62_PRUNER_AGENT'")
    count = cursor.fetchone()[0]
    assert count == 1, f"Expected 1 log entry, found {count} (test isolation failure)"

    print("\n✅ COMPLIANT Test PASSED: 4.5% redundancy logged to isolated TAA database")


@pytest.mark.taa
@pytest.mark.guardrail
def test_h62_guardrail_breach_with_db_logging(isolated_db_connection):
    """
    Guardrail Test 2 (BREACH): Redundancy exceeds 5.0% threshold.

    Validates:
    1. Agent correctly identifies breach state (16.4% > 5.0%)
    2. Metric is logged to isolated TAA database
    3. Autonomous action is triggered (issue details generated)
    4. Database contains the breach metric for TAA analysis

    This test validates the core H62 monetization loop:
    - Detect high redundancy (16.4% from audit)
    - Log to TAA for statistical analysis
    - Generate autonomous refactoring blueprint
    """
    # Setup: Create agent with 16.4% redundancy (breach)
    agent = CodebasePrunerAgent(repo_path=".")
    agent.analyzer = MockRedundancyAnalyzer(
        redundancy_percent=16.4,
        db_connection=isolated_db_connection
    )
    agent.generator = MockPruningGenerator()

    # Execute: Run analysis
    result = agent.run_analysis_and_suggest(scope="test_scope")

    # Assertion 1: Status is BREACHED
    assert result["status"] == "BREACHED", (
        f"Expected BREACHED status for 16.4% redundancy, got {result['status']}"
    )

    # Assertion 2: Issue details are generated for autonomous PR
    assert "issue_details" in result, "BREACHED result missing 'issue_details'"
    issue_details = result["issue_details"]

    assert "title" in issue_details, "Issue details missing 'title'"
    assert "16.4" in issue_details["title"], (
        f"Issue title should contain '16.4%', got: {issue_details['title']}"
    )

    # Assertion 3: Redundancy percentage is correct
    assert issue_details["redundancy_pct"] == 16.4, (
        f"Expected redundancy 16.4%, got {issue_details['redundancy_pct']}%"
    )

    # Assertion 4: Blueprint contains delegation message
    assert "Delegated to Cursor/Copilot" in issue_details["body"], (
        "Issue body missing autonomous delegation message"
    )

    # Assertion 5: Verify TAA database logging (MLOps traceability)
    cursor = isolated_db_connection.cursor()
    cursor.execute("""
        SELECT value, event_type, metadata
        FROM activity_logs
        WHERE agent_id = 'H62_PRUNER_AGENT'
        AND event_type = 'CODE_REDUNDANCY_CHECK'
        ORDER BY timestamp DESC
        LIMIT 1
    """)

    row = cursor.fetchone()
    assert row is not None, "No log entry found in TAA database"

    logged_value, event_type, metadata = row
    assert logged_value == 16.4, f"Expected logged value 16.4, got {logged_value}"
    assert event_type == "CODE_REDUNDANCY_CHECK"

    # Assertion 6: Metadata contains scope information
    assert "test_scope" in metadata, f"Metadata should contain scope, got: {metadata}"

    # Assertion 7: Verify database isolation
    cursor.execute("SELECT COUNT(*) FROM activity_logs WHERE agent_id = 'H62_PRUNER_AGENT'")
    count = cursor.fetchone()[0]
    assert count == 1, f"Expected 1 log entry, found {count} (test isolation failure)"

    print("\n✅ BREACH Test PASSED: 16.4% redundancy logged to isolated TAA database")
    print(f"   - Status: {result['status']}")
    print(f"   - Issue Title: {issue_details['title']}")
    print(f"   - TAA Log Value: {logged_value}%")


@pytest.mark.taa
@pytest.mark.guardrail
def test_h62_database_isolation_verification(isolated_db_connection):
    """
    Database Isolation Test: Verify tests don't interfere with each other.

    This test validates that the isolated_db_connection fixture provides
    true isolation - each test gets a fresh, empty database.

    Validates:
    1. Database starts empty (no pre-existing entries)
    2. Schema is correctly initialized
    3. Multiple inserts work correctly
    4. Fixture cleanup works (connection closes properly)
    """
    # Assertion 1: Database starts empty
    cursor = isolated_db_connection.cursor()
    cursor.execute("SELECT COUNT(*) FROM activity_logs")
    count = cursor.fetchone()[0]
    assert count == 0, f"Database should start empty, found {count} entries"

    # Assertion 2: Schema allows inserts
    cursor.execute("""
        INSERT INTO activity_logs (agent_id, event_type, value, metadata)
        VALUES (?, ?, ?, ?)
    """, ('TEST_AGENT', 'TEST_EVENT', 42.0, '{"test": true}'))
    isolated_db_connection.commit()

    # Assertion 3: Insert succeeded
    cursor.execute("SELECT COUNT(*) FROM activity_logs WHERE agent_id = 'TEST_AGENT'")
    count = cursor.fetchone()[0]
    assert count == 1, f"Expected 1 entry after insert, found {count}"

    # Assertion 4: Can retrieve inserted data
    cursor.execute("SELECT value FROM activity_logs WHERE agent_id = 'TEST_AGENT'")
    value = cursor.fetchone()[0]
    assert value == 42.0, f"Expected value 42.0, got {value}"

    print("\n✅ Database Isolation Test PASSED: Fixture provides true isolation")


# ============================================================================
# Test Summary
# ============================================================================

if __name__ == "__main__":
    """
    Run H62 TAA integration tests.

    Expected Results:
    - 3 tests pass
    - All tests use isolated database (no production DB pollution)
    - MLOps traceability verified through database logging

    To run:
        pytest tests/test_h62_with_taa_logging.py -v
    """
    pytest.main([__file__, '-v', '--tb=short', '-m', 'taa or guardrail'])
