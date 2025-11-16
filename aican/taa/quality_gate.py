"""
TAA Quality Gate System
Ensures agents work as advertised before we sell them to customers

Purpose: Protect reputation by validating agents before launch

Philosophy:
- NEVER sell an agent that hasn't been validated
- NEVER claim a capability we haven't tested
- NEVER charge for a workflow with <95% success rate

This is NOT about:
- Customer A/B testing (that's Scientific Method Lite)
- Development iteration speed (that's agent_development_tracker)

This IS about:
- Pre-launch validation
- Quality assurance
- Reputation protection
"""

import json
import logging
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

# Quality gate database
QUALITY_GATE_DB = Path("/home/user/AiCan_2.0/data/taa_quality_gate.db")


class ValidationStatus(str, Enum):
    """Validation states for agents/workflows"""
    NOT_TESTED = "not_tested"
    IN_PROGRESS = "in_progress"
    PASSED = "passed"
    FAILED = "failed"
    BLOCKED = "blocked"  # Blocked from production until fixed


class QualityStandard(str, Enum):
    """Quality standards we enforce"""
    RELIABILITY = "reliability"  # Must work >95% of the time
    ACCURACY = "accuracy"        # Must produce correct outputs
    PERFORMANCE = "performance"  # Must meet latency requirements
    SAFETY = "safety"           # Must not leak data, spam, etc.


@dataclass
class QualityGate:
    """Definition of a quality gate that must pass before launch"""
    name: str
    standard: QualityStandard
    threshold: float
    test_count_required: int
    description: str


# Define quality gates for monetization workflow
GUMROAD_EMAIL_QUALITY_GATES = [
    QualityGate(
        name="email_delivery_reliability",
        standard=QualityStandard.RELIABILITY,
        threshold=0.95,  # 95% of emails must send successfully
        test_count_required=50,
        description="Email sends must succeed >95% of the time"
    ),
    QualityGate(
        name="email_personalization_accuracy",
        standard=QualityStandard.ACCURACY,
        threshold=0.90,  # 90% of emails must be properly personalized
        test_count_required=30,
        description="Emails must include correct customer name, product, price"
    ),
    QualityGate(
        name="workflow_latency",
        standard=QualityStandard.PERFORMANCE,
        threshold=5.0,  # 95th percentile latency <5 seconds
        test_count_required=50,
        description="Gumroad sale → email sent in <5 seconds (P95)"
    ),
    QualityGate(
        name="no_data_leakage",
        standard=QualityStandard.SAFETY,
        threshold=1.0,  # 100% - zero tolerance
        test_count_required=20,
        description="Never send customer A's data to customer B"
    )
]


class TAA_QualityGateSystem:
    """
    Quality gate system that validates agents before production

    Use cases:
    1. Before selling Gumroad email automation:
       - Run 50 test sales through workflow
       - Validate >95% success rate
       - Block launch if validation fails

    2. Before advertising "personalized emails":
       - Test email generation with 30 different scenarios
       - Verify personalization works correctly
       - Block advertising if emails are generic

    3. Before charging $49/mo:
       - Prove workflow reliability over 100+ test runs
       - Ensure consistent quality
       - Block payment if quality drops
    """

    def __init__(self):
        self.db_path = QUALITY_GATE_DB
        self._init_db()

    def _init_db(self):
        """Initialize quality gate database"""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Quality gate definitions
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS quality_gates (
                id INTEGER PRIMARY KEY,
                workflow_name TEXT,
                gate_name TEXT,
                standard TEXT,
                threshold REAL,
                test_count_required INTEGER,
                description TEXT,
                status TEXT,
                created_at TEXT,
                UNIQUE(workflow_name, gate_name)
            )
        """)

        # Test results for quality gates
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS gate_test_results (
                id INTEGER PRIMARY KEY,
                workflow_name TEXT,
                gate_name TEXT,
                test_id TEXT,
                passed BOOLEAN,
                metric_value REAL,
                details TEXT,
                timestamp TEXT
            )
        """)

        # Production readiness status
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS production_readiness (
                id INTEGER PRIMARY KEY,
                workflow_name TEXT UNIQUE,
                all_gates_passed BOOLEAN,
                ready_for_production BOOLEAN,
                blocked_reason TEXT,
                last_validated TEXT
            )
        """)

        conn.commit()
        conn.close()

    def register_quality_gates(
        self,
        workflow_name: str,
        gates: List[QualityGate]
    ):
        """
        Register quality gates for a workflow

        Example:
            taa.register_quality_gates(
                workflow_name="gumroad_sale_follow_up",
                gates=GUMROAD_EMAIL_QUALITY_GATES
            )
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        for gate in gates:
            cursor.execute("""
                INSERT OR REPLACE INTO quality_gates
                (workflow_name, gate_name, standard, threshold, test_count_required,
                 description, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                workflow_name,
                gate.name,
                gate.standard.value,
                gate.threshold,
                gate.test_count_required,
                gate.description,
                ValidationStatus.NOT_TESTED.value,
                datetime.utcnow().isoformat()
            ))

        conn.commit()
        conn.close()

        logging.info(f"[TAA] Registered {len(gates)} quality gates for {workflow_name}")

    def record_test_result(
        self,
        workflow_name: str,
        gate_name: str,
        test_id: str,
        passed: bool,
        metric_value: float,
        details: Optional[str] = None
    ):
        """
        Record a single test result for a quality gate

        Example:
            # Test: Does email send successfully?
            taa.record_test_result(
                workflow_name="gumroad_sale_follow_up",
                gate_name="email_delivery_reliability",
                test_id="test_001",
                passed=True,
                metric_value=1.0,
                details="Email sent successfully to test@example.com"
            )
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO gate_test_results
            (workflow_name, gate_name, test_id, passed, metric_value, details, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            workflow_name,
            gate_name,
            test_id,
            passed,
            metric_value,
            details,
            datetime.utcnow().isoformat()
        ))

        conn.commit()
        conn.close()

    def evaluate_quality_gate(
        self,
        workflow_name: str,
        gate_name: str
    ) -> Dict[str, Any]:
        """
        Evaluate if a quality gate passes

        Returns:
            {
                "gate_name": "email_delivery_reliability",
                "status": "PASSED" | "FAILED" | "INSUFFICIENT_DATA",
                "tests_run": 52,
                "tests_required": 50,
                "success_rate": 0.96,
                "threshold": 0.95,
                "recommendation": "APPROVE_FOR_PRODUCTION"
            }
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Get gate definition
        cursor.execute("""
            SELECT threshold, test_count_required, description
            FROM quality_gates
            WHERE workflow_name = ? AND gate_name = ?
        """, (workflow_name, gate_name))
        gate_def = cursor.fetchone()

        if not gate_def:
            conn.close()
            return {"error": f"Quality gate {gate_name} not found"}

        threshold, required_count, description = gate_def

        # Get test results
        cursor.execute("""
            SELECT
                COUNT(*) as total_tests,
                AVG(CASE WHEN passed = 1 THEN 1.0 ELSE 0.0 END) as success_rate,
                AVG(metric_value) as avg_metric
            FROM gate_test_results
            WHERE workflow_name = ? AND gate_name = ?
        """, (workflow_name, gate_name))
        results = cursor.fetchone()

        conn.close()

        if not results or results[0] == 0:
            return {
                "gate_name": gate_name,
                "status": "INSUFFICIENT_DATA",
                "tests_run": 0,
                "tests_required": required_count,
                "success_rate": 0.0,
                "threshold": threshold,
                "recommendation": "BLOCK_PRODUCTION - No test data"
            }

        tests_run, success_rate, avg_metric = results

        # Determine status
        if tests_run < required_count:
            status = "INSUFFICIENT_DATA"
            recommendation = f"BLOCK_PRODUCTION - Need {required_count - tests_run} more tests"
        elif success_rate >= threshold:
            status = "PASSED"
            recommendation = "APPROVE_FOR_PRODUCTION"
        else:
            status = "FAILED"
            recommendation = f"BLOCK_PRODUCTION - Success rate {success_rate:.1%} below threshold {threshold:.1%}"

        return {
            "gate_name": gate_name,
            "description": description,
            "status": status,
            "tests_run": int(tests_run),
            "tests_required": required_count,
            "success_rate": float(success_rate or 0),
            "threshold": threshold,
            "avg_metric": float(avg_metric or 0),
            "recommendation": recommendation
        }

    def check_production_readiness(
        self,
        workflow_name: str
    ) -> Dict[str, Any]:
        """
        Check if workflow is ready for production

        Returns:
            {
                "workflow_name": "gumroad_sale_follow_up",
                "ready_for_production": True | False,
                "gates_passed": 4,
                "gates_failed": 0,
                "gates_pending": 0,
                "blocking_issues": [],
                "recommendation": "APPROVE_FOR_LAUNCH" | "BLOCK_LAUNCH"
            }
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Get all gates for this workflow
        cursor.execute("""
            SELECT gate_name FROM quality_gates
            WHERE workflow_name = ?
        """, (workflow_name,))
        gates = cursor.fetchall()

        conn.close()

        if not gates:
            return {
                "workflow_name": workflow_name,
                "ready_for_production": False,
                "error": "No quality gates defined for this workflow"
            }

        # Evaluate each gate
        gates_passed = 0
        gates_failed = 0
        gates_pending = 0
        blocking_issues = []
        gate_results = []

        for (gate_name,) in gates:
            result = self.evaluate_quality_gate(workflow_name, gate_name)
            gate_results.append(result)

            if result["status"] == "PASSED":
                gates_passed += 1
            elif result["status"] == "FAILED":
                gates_failed += 1
                blocking_issues.append(result["recommendation"])
            else:
                gates_pending += 1
                blocking_issues.append(result["recommendation"])

        # Overall readiness
        ready_for_production = (gates_failed == 0 and gates_pending == 0)

        if ready_for_production:
            recommendation = "✅ APPROVE_FOR_LAUNCH - All quality gates passed"
        else:
            recommendation = f"❌ BLOCK_LAUNCH - {gates_failed} failed, {gates_pending} pending"

        return {
            "workflow_name": workflow_name,
            "ready_for_production": ready_for_production,
            "gates_total": len(gates),
            "gates_passed": gates_passed,
            "gates_failed": gates_failed,
            "gates_pending": gates_pending,
            "blocking_issues": blocking_issues if not ready_for_production else [],
            "recommendation": recommendation,
            "gate_details": gate_results
        }


# Example: Validate Gumroad email workflow before launch
def example_validate_before_launch():
    """
    Example: Run validation tests before selling Gumroad email automation
    """
    taa = TAA_QualityGateSystem()

    # Step 1: Register quality gates
    taa.register_quality_gates(
        workflow_name="gumroad_sale_follow_up",
        gates=GUMROAD_EMAIL_QUALITY_GATES
    )

    print("📋 Quality gates registered for Gumroad email workflow\n")

    # Step 2: Run tests (simulated)
    print("🧪 Running validation tests...\n")

    # Test email delivery reliability (50 tests)
    for i in range(52):
        taa.record_test_result(
            workflow_name="gumroad_sale_follow_up",
            gate_name="email_delivery_reliability",
            test_id=f"delivery_test_{i}",
            passed=(i % 20 != 0),  # Simulate 95% success rate
            metric_value=1.0 if (i % 20 != 0) else 0.0
        )

    # Test personalization accuracy (30 tests)
    for i in range(32):
        taa.record_test_result(
            workflow_name="gumroad_sale_follow_up",
            gate_name="email_personalization_accuracy",
            test_id=f"personalization_test_{i}",
            passed=(i % 10 != 0),  # Simulate 90% accuracy
            metric_value=1.0 if (i % 10 != 0) else 0.0
        )

    # Test latency (50 tests)
    for i in range(52):
        latency = 2.5 + (i % 10) * 0.2  # Simulate 2.5-4.5s latency
        taa.record_test_result(
            workflow_name="gumroad_sale_follow_up",
            gate_name="workflow_latency",
            test_id=f"latency_test_{i}",
            passed=(latency < 5.0),
            metric_value=latency
        )

    # Test data safety (20 tests)
    for i in range(22):
        taa.record_test_result(
            workflow_name="gumroad_sale_follow_up",
            gate_name="no_data_leakage",
            test_id=f"safety_test_{i}",
            passed=True,  # 100% - no leakage
            metric_value=1.0
        )

    # Step 3: Check production readiness
    print("📊 Evaluating production readiness...\n")
    readiness = taa.check_production_readiness("gumroad_sale_follow_up")

    print(json.dumps(readiness, indent=2))

    print(f"\n{readiness['recommendation']}\n")

    if readiness["ready_for_production"]:
        print("✅ SAFE TO LAUNCH - Workflow validated and ready for customers")
    else:
        print("❌ DO NOT LAUNCH - Fix blocking issues first:")
        for issue in readiness["blocking_issues"]:
            print(f"   • {issue}")


if __name__ == "__main__":
    example_validate_before_launch()
