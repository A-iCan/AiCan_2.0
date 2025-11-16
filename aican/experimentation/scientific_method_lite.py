"""
AiCan Scientific Method Framework (Lite)
Rapid experimentation with regression prevention for monetization workflows

Philosophy:
- Generate many hypotheses (email variants, timing, personalization)
- Test rapidly (A/B tests with real customers)
- Keep what works (automated rollback on regression)
- Prune what doesn't (track metrics, not just logs)

This is NOT about:
- Meta-learning infrastructure
- TAA agent analysis
- Autonomous code improvement
- H-series guardrails for codebase

This IS about:
- Optimizing customer-facing workflows
- Preventing revenue-impacting regressions
- Data-driven iteration on what customers see
"""

import json
import logging
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

import sqlite3

# Simplified experiment tracking database
EXPERIMENTS_DB = Path("/home/user/AiCan_2.0/data/experiments.db")


class ExperimentStatus(str, Enum):
    """Experiment lifecycle states"""
    DRAFT = "draft"
    RUNNING = "running"
    WINNER = "winner"
    LOSER = "loser"
    ROLLED_BACK = "rolled_back"


class WorkflowExperiment:
    """
    Lightweight experiment tracking for monetization workflows

    Use this to:
    1. Test email subject line variants
    2. Compare different product recommendation strategies
    3. A/B test personalization levels
    4. Monitor for regressions (success rate drops)
    """

    def __init__(self):
        self.db_path = EXPERIMENTS_DB
        self._init_db()

    def _init_db(self):
        """Create experiments table if not exists"""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS experiments (
                id INTEGER PRIMARY KEY,
                experiment_id TEXT UNIQUE,
                workflow_name TEXT,
                variant_name TEXT,
                hypothesis TEXT,
                status TEXT,
                created_at TEXT,
                started_at TEXT,
                completed_at TEXT
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS experiment_results (
                id INTEGER PRIMARY KEY,
                experiment_id TEXT,
                execution_id TEXT,
                outcome TEXT,
                metric_value REAL,
                customer_email TEXT,
                timestamp TEXT,
                FOREIGN KEY (experiment_id) REFERENCES experiments(experiment_id)
            )
        """)

        conn.commit()
        conn.close()

    def create_experiment(
        self,
        workflow_name: str,
        variant_name: str,
        hypothesis: str
    ) -> str:
        """
        Create a new experiment variant

        Example:
            exp.create_experiment(
                workflow_name="gumroad_sale_follow_up",
                variant_name="subject_line_emoji",
                hypothesis="Adding emoji to subject increases open rate by 10%"
            )
        """
        experiment_id = f"{workflow_name}_{variant_name}_{int(datetime.utcnow().timestamp())}"

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO experiments
            (experiment_id, workflow_name, variant_name, hypothesis, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            experiment_id,
            workflow_name,
            variant_name,
            hypothesis,
            ExperimentStatus.DRAFT,
            datetime.utcnow().isoformat()
        ))

        conn.commit()
        conn.close()

        logging.info(f"Created experiment: {experiment_id}")
        return experiment_id

    def record_outcome(
        self,
        experiment_id: str,
        execution_id: str,
        outcome: str,
        metric_value: float,
        customer_email: Optional[str] = None
    ):
        """
        Record a single experiment outcome

        Args:
            experiment_id: Which experiment variant
            execution_id: Unique workflow execution ID
            outcome: "success", "failure", "bounced", etc.
            metric_value: Numeric metric (e.g., open rate, click rate)
            customer_email: Optional customer identifier
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO experiment_results
            (experiment_id, execution_id, outcome, metric_value, customer_email, timestamp)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            experiment_id,
            execution_id,
            outcome,
            metric_value,
            customer_email,
            datetime.utcnow().isoformat()
        ))

        conn.commit()
        conn.close()

    def analyze_experiment(self, experiment_id: str) -> Dict[str, Any]:
        """
        Analyze experiment results

        Returns:
            {
                "total_executions": 100,
                "success_rate": 0.85,
                "avg_metric": 0.42,
                "recommendation": "KEEP" | "ROLLBACK"
            }
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                COUNT(*) as total,
                AVG(CASE WHEN outcome = 'success' THEN 1.0 ELSE 0.0 END) as success_rate,
                AVG(metric_value) as avg_metric
            FROM experiment_results
            WHERE experiment_id = ?
        """, (experiment_id,))

        result = cursor.fetchone()
        conn.close()

        if not result or result[0] == 0:
            return {
                "total_executions": 0,
                "success_rate": 0.0,
                "avg_metric": 0.0,
                "recommendation": "INSUFFICIENT_DATA"
            }

        total, success_rate, avg_metric = result

        # Simple regression detection: if success rate < 80%, rollback
        recommendation = "KEEP" if success_rate >= 0.80 else "ROLLBACK"

        return {
            "total_executions": int(total),
            "success_rate": float(success_rate or 0),
            "avg_metric": float(avg_metric or 0),
            "recommendation": recommendation
        }

    def compare_variants(
        self,
        workflow_name: str,
        baseline_variant: str,
        test_variant: str
    ) -> Dict[str, Any]:
        """
        Compare two variants of the same workflow

        Example:
            results = exp.compare_variants(
                workflow_name="gumroad_sale_follow_up",
                baseline_variant="original",
                test_variant="subject_line_emoji"
            )

            if results["winner"] == "test_variant":
                print("Emoji subject line wins! Rolling out to 100%")
        """
        # Get latest experiment IDs for each variant
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT experiment_id FROM experiments
            WHERE workflow_name = ? AND variant_name = ?
            ORDER BY created_at DESC LIMIT 1
        """, (workflow_name, baseline_variant))
        baseline_id = cursor.fetchone()

        cursor.execute("""
            SELECT experiment_id FROM experiments
            WHERE workflow_name = ? AND variant_name = ?
            ORDER BY created_at DESC LIMIT 1
        """, (workflow_name, test_variant))
        test_id = cursor.fetchone()

        conn.close()

        if not baseline_id or not test_id:
            return {"error": "One or both variants not found"}

        baseline_results = self.analyze_experiment(baseline_id[0])
        test_results = self.analyze_experiment(test_id[0])

        # Simple winner determination
        if test_results["success_rate"] > baseline_results["success_rate"] * 1.05:
            winner = "test_variant"
        elif baseline_results["success_rate"] > test_results["success_rate"] * 1.05:
            winner = "baseline_variant"
        else:
            winner = "tie"

        return {
            "baseline": baseline_results,
            "test": test_results,
            "winner": winner,
            "improvement": test_results["success_rate"] - baseline_results["success_rate"]
        }


# Example usage for Gumroad workflow
def example_email_subject_ab_test():
    """
    Example: A/B test email subject lines
    """
    exp = WorkflowExperiment()

    # Create baseline
    baseline_id = exp.create_experiment(
        workflow_name="gumroad_sale_follow_up",
        variant_name="original",
        hypothesis="Current subject line performs at baseline"
    )

    # Create test variant
    test_id = exp.create_experiment(
        workflow_name="gumroad_sale_follow_up",
        variant_name="subject_emoji",
        hypothesis="Adding 🚀 emoji increases open rate by 10%+"
    )

    # Simulate recording outcomes
    # In production, this happens in api/workflows/execute.py
    exp.record_outcome(
        experiment_id=baseline_id,
        execution_id="exec_001",
        outcome="success",
        metric_value=0.35,  # 35% open rate
        customer_email="customer1@example.com"
    )

    exp.record_outcome(
        experiment_id=test_id,
        execution_id="exec_002",
        outcome="success",
        metric_value=0.42,  # 42% open rate (winner!)
        customer_email="customer2@example.com"
    )

    # After 50+ executions per variant, compare
    results = exp.compare_variants(
        workflow_name="gumroad_sale_follow_up",
        baseline_variant="original",
        test_variant="subject_emoji"
    )

    print(json.dumps(results, indent=2))

    if results["winner"] == "test_variant":
        print("\n✅ Emoji subject line wins! Update default template.")
    else:
        print("\n❌ Emoji subject line loses. Keep original.")


if __name__ == "__main__":
    example_email_subject_ab_test()
