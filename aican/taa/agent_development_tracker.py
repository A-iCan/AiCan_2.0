"""
TAA (Test-Analyze-Adapt) Agent Development Tracker

Purpose: Optimize our agent development process, not customer features

What it tracks:
- Agent execution success/failure patterns
- Prompt effectiveness (which prompts produce best results)
- Workflow reliability (which orchestration patterns work best)
- Agent iteration velocity (how fast we can improve agents)

What it does NOT track:
- Customer behavior (that's Scientific Method Lite)
- Code complexity (that's H62, built later if needed)
- Every single agent action (too noisy)

Focus: Make our agents better, faster.
"""

import json
import logging
import sqlite3
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

# Agent development metrics database
TAA_DB = Path("/home/user/AiCan_2.0/data/taa_agent_development.db")


class AgentDecisionQuality(str, Enum):
    """Quality ratings for agent decisions"""
    EXCELLENT = "excellent"  # Perfect outcome, keep this approach
    GOOD = "good"           # Worked well, minor improvements possible
    ACCEPTABLE = "acceptable"  # Worked but suboptimal
    POOR = "poor"           # Failed or produced bad output
    UNKNOWN = "unknown"     # Not yet evaluated


class AgentDevelopmentTracker:
    """
    Tracks agent development metrics to improve our system

    Use cases:
    1. EmailAgent prompt iteration
       - Track which email generation prompts produce best results
       - Measure: customer replies, open rates
       - Adapt: Improve prompts based on data

    2. ProductAgent recommendation quality
       - Track which product recommendation logic converts best
       - Measure: upsell success rate
       - Adapt: Refine recommendation algorithms

    3. Orchestrator reliability
       - Track which workflow patterns succeed most often
       - Measure: end-to-end success rate, latency
       - Adapt: Optimize orchestration logic

    4. Agent iteration velocity
       - Track how fast we can test new agent versions
       - Measure: time from idea → deployed → validated
       - Adapt: Speed up development cycle
    """

    def __init__(self):
        self.db_path = TAA_DB
        self._init_db()

    def _init_db(self):
        """Initialize TAA database for agent development metrics"""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Agent execution log
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS agent_executions (
                id INTEGER PRIMARY KEY,
                execution_id TEXT,
                agent_name TEXT,
                agent_version TEXT,
                input_summary TEXT,
                output_summary TEXT,
                decision_quality TEXT,
                latency_ms INTEGER,
                tokens_used INTEGER,
                cost_usd REAL,
                timestamp TEXT
            )
        """)

        # Prompt effectiveness tracking
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS prompt_versions (
                id INTEGER PRIMARY KEY,
                agent_name TEXT,
                prompt_version TEXT,
                prompt_hash TEXT,
                active BOOLEAN,
                created_at TEXT,
                retired_at TEXT
            )
        """)

        # Prompt performance metrics
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS prompt_performance (
                id INTEGER PRIMARY KEY,
                prompt_version TEXT,
                execution_count INTEGER,
                success_count INTEGER,
                avg_quality_score REAL,
                avg_latency_ms REAL,
                avg_cost_usd REAL,
                last_updated TEXT
            )
        """)

        # Workflow pattern success tracking
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS workflow_patterns (
                id INTEGER PRIMARY KEY,
                pattern_name TEXT,
                agent_sequence TEXT,
                success_count INTEGER,
                failure_count INTEGER,
                avg_latency_ms REAL,
                last_executed TEXT
            )
        """)

        conn.commit()
        conn.close()

    def log_agent_execution(
        self,
        execution_id: str,
        agent_name: str,
        agent_version: str,
        input_summary: str,
        output_summary: str,
        decision_quality: AgentDecisionQuality = AgentDecisionQuality.UNKNOWN,
        latency_ms: Optional[int] = None,
        tokens_used: Optional[int] = None,
        cost_usd: Optional[float] = None
    ):
        """
        Log a single agent execution for development analysis

        Example:
            tracker.log_agent_execution(
                execution_id="exec_001",
                agent_name="EmailAgent",
                agent_version="v2.3_personalized",
                input_summary="Draft welcome email for Gumroad customer",
                output_summary="Generated email with subject 'Welcome!'",
                decision_quality=AgentDecisionQuality.GOOD,
                latency_ms=450,
                tokens_used=1200,
                cost_usd=0.002
            )
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO agent_executions
            (execution_id, agent_name, agent_version, input_summary, output_summary,
             decision_quality, latency_ms, tokens_used, cost_usd, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            execution_id,
            agent_name,
            agent_version,
            input_summary,
            output_summary,
            decision_quality.value,
            latency_ms,
            tokens_used,
            cost_usd,
            datetime.utcnow().isoformat()
        ))

        conn.commit()
        conn.close()

        logging.info(f"[TAA] Logged {agent_name} execution: {execution_id}")

    def analyze_agent_performance(self, agent_name: str, days: int = 7) -> Dict[str, Any]:
        """
        Analyze agent performance over time

        Returns insights like:
        - Success rate trend
        - Average latency
        - Cost per execution
        - Quality distribution
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Get recent executions
        cursor.execute("""
            SELECT
                COUNT(*) as total_executions,
                AVG(CASE WHEN decision_quality IN ('excellent', 'good') THEN 1.0 ELSE 0.0 END) as success_rate,
                AVG(latency_ms) as avg_latency_ms,
                AVG(cost_usd) as avg_cost_usd,
                SUM(tokens_used) as total_tokens
            FROM agent_executions
            WHERE agent_name = ?
            AND timestamp >= datetime('now', '-' || ? || ' days')
        """, (agent_name, days))

        result = cursor.fetchone()
        conn.close()

        if not result or result[0] == 0:
            return {
                "agent_name": agent_name,
                "total_executions": 0,
                "success_rate": 0.0,
                "avg_latency_ms": 0.0,
                "avg_cost_usd": 0.0,
                "total_tokens": 0,
                "recommendation": "INSUFFICIENT_DATA"
            }

        total, success_rate, avg_latency, avg_cost, total_tokens = result

        # Generate recommendations
        if success_rate >= 0.90:
            recommendation = "EXCELLENT - Consider this version as baseline for future iterations"
        elif success_rate >= 0.75:
            recommendation = "GOOD - Monitor for improvements"
        elif success_rate >= 0.60:
            recommendation = "NEEDS_IMPROVEMENT - Review failures and refine prompts"
        else:
            recommendation = "POOR - Rollback or major refactor needed"

        return {
            "agent_name": agent_name,
            "total_executions": int(total),
            "success_rate": float(success_rate or 0),
            "avg_latency_ms": float(avg_latency or 0),
            "avg_cost_usd": float(avg_cost or 0),
            "total_tokens": int(total_tokens or 0),
            "recommendation": recommendation
        }

    def compare_prompt_versions(
        self,
        agent_name: str,
        version_a: str,
        version_b: str
    ) -> Dict[str, Any]:
        """
        Compare two prompt versions for the same agent

        Use case: You updated EmailAgent's email generation prompt.
        Does the new version produce better emails?

        Example:
            results = tracker.compare_prompt_versions(
                agent_name="EmailAgent",
                version_a="v2.2_basic",
                version_b="v2.3_personalized"
            )

            if results["winner"] == "version_b":
                # New prompt is better, make it default
                deploy_version("v2.3_personalized")
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Get metrics for version A
        cursor.execute("""
            SELECT
                COUNT(*) as count,
                AVG(CASE WHEN decision_quality IN ('excellent', 'good') THEN 1.0 ELSE 0.0 END) as success_rate,
                AVG(latency_ms) as avg_latency,
                AVG(cost_usd) as avg_cost
            FROM agent_executions
            WHERE agent_name = ? AND agent_version = ?
        """, (agent_name, version_a))
        a_result = cursor.fetchone()

        # Get metrics for version B
        cursor.execute("""
            SELECT
                COUNT(*) as count,
                AVG(CASE WHEN decision_quality IN ('excellent', 'good') THEN 1.0 ELSE 0.0 END) as success_rate,
                AVG(latency_ms) as avg_latency,
                AVG(cost_usd) as avg_cost
            FROM agent_executions
            WHERE agent_name = ? AND agent_version = ?
        """, (agent_name, version_b))
        b_result = cursor.fetchone()

        conn.close()

        if not a_result or not b_result or a_result[0] == 0 or b_result[0] == 0:
            return {"error": "Insufficient data for one or both versions"}

        version_a_metrics = {
            "executions": int(a_result[0]),
            "success_rate": float(a_result[1] or 0),
            "avg_latency_ms": float(a_result[2] or 0),
            "avg_cost_usd": float(a_result[3] or 0)
        }

        version_b_metrics = {
            "executions": int(b_result[0]),
            "success_rate": float(b_result[1] or 0),
            "avg_latency_ms": float(b_result[2] or 0),
            "avg_cost_usd": float(b_result[3] or 0)
        }

        # Determine winner based on success rate (primary), then latency/cost (secondary)
        if version_b_metrics["success_rate"] > version_a_metrics["success_rate"] * 1.05:
            winner = "version_b"
            reason = f"Higher success rate: {version_b_metrics['success_rate']:.2%} vs {version_a_metrics['success_rate']:.2%}"
        elif version_a_metrics["success_rate"] > version_b_metrics["success_rate"] * 1.05:
            winner = "version_a"
            reason = f"Higher success rate: {version_a_metrics['success_rate']:.2%} vs {version_b_metrics['success_rate']:.2%}"
        else:
            # Success rates similar, compare latency
            if version_b_metrics["avg_latency_ms"] < version_a_metrics["avg_latency_ms"] * 0.90:
                winner = "version_b"
                reason = f"Faster: {version_b_metrics['avg_latency_ms']:.0f}ms vs {version_a_metrics['avg_latency_ms']:.0f}ms"
            else:
                winner = "tie"
                reason = "Similar performance across all metrics"

        return {
            "agent_name": agent_name,
            "version_a": version_a_metrics,
            "version_b": version_b_metrics,
            "winner": winner,
            "reason": reason
        }

    def track_workflow_pattern(
        self,
        pattern_name: str,
        agent_sequence: List[str],
        success: bool,
        latency_ms: int
    ):
        """
        Track workflow orchestration patterns

        Use case: Which orchestration sequence works best?
        - Pattern A: SalesAgent → ProductAgent → EmailAgent
        - Pattern B: SalesAgent → EmailAgent (skip ProductAgent)

        Which is faster? Which has higher success rate?
        """
        agent_sequence_str = " → ".join(agent_sequence)

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Check if pattern exists
        cursor.execute("""
            SELECT id, success_count, failure_count, avg_latency_ms
            FROM workflow_patterns
            WHERE pattern_name = ?
        """, (pattern_name,))
        existing = cursor.fetchone()

        if existing:
            # Update existing pattern
            pattern_id, success_count, failure_count, avg_latency = existing
            new_success = success_count + (1 if success else 0)
            new_failure = failure_count + (0 if success else 1)
            total_executions = new_success + new_failure
            new_avg_latency = (avg_latency * (total_executions - 1) + latency_ms) / total_executions

            cursor.execute("""
                UPDATE workflow_patterns
                SET success_count = ?, failure_count = ?, avg_latency_ms = ?, last_executed = ?
                WHERE id = ?
            """, (new_success, new_failure, new_avg_latency, datetime.utcnow().isoformat(), pattern_id))
        else:
            # Insert new pattern
            cursor.execute("""
                INSERT INTO workflow_patterns
                (pattern_name, agent_sequence, success_count, failure_count, avg_latency_ms, last_executed)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                pattern_name,
                agent_sequence_str,
                1 if success else 0,
                0 if success else 1,
                latency_ms,
                datetime.utcnow().isoformat()
            ))

        conn.commit()
        conn.close()

        logging.info(f"[TAA] Tracked workflow pattern: {pattern_name} ({'success' if success else 'failure'})")


# Example: Track EmailAgent development iterations
def example_agent_development_tracking():
    """
    Example: How to use TAA to improve EmailAgent prompts
    """
    tracker = AgentDevelopmentTracker()

    # Scenario: Testing new personalized email prompt
    # Version v2.2: Basic template
    # Version v2.3: Personalized with customer data

    # Log v2.2 execution
    tracker.log_agent_execution(
        execution_id="exec_001",
        agent_name="EmailAgent",
        agent_version="v2.2_basic",
        input_summary="Generate welcome email for product X",
        output_summary="Generic template email",
        decision_quality=AgentDecisionQuality.ACCEPTABLE,
        latency_ms=380,
        tokens_used=1000,
        cost_usd=0.0015
    )

    # Log v2.3 execution
    tracker.log_agent_execution(
        execution_id="exec_002",
        agent_name="EmailAgent",
        agent_version="v2.3_personalized",
        input_summary="Generate welcome email for product X",
        output_summary="Personalized email with customer name and purchase details",
        decision_quality=AgentDecisionQuality.EXCELLENT,
        latency_ms=420,
        tokens_used=1200,
        cost_usd=0.0018
    )

    # After 50+ executions of each, compare
    results = tracker.compare_prompt_versions(
        agent_name="EmailAgent",
        version_a="v2.2_basic",
        version_b="v2.3_personalized"
    )

    print(json.dumps(results, indent=2))

    if results["winner"] == "version_b":
        print("\n✅ Personalized prompt wins! Deploy v2.3 as new default.")
        print(f"   Reason: {results['reason']}")
    else:
        print("\n❌ Personalized prompt doesn't improve. Keep v2.2.")


if __name__ == "__main__":
    example_agent_development_tracking()
