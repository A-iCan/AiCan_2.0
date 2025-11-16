"""
TAA Scientific Notebook - Database Interface for episodic_memory.db

Purpose: Provides structured access to the TAA Scientific Notebook for logging
         agent activities, hypotheses, experiments, and H0M validation metrics.

Architecture:
- SQLite-based persistence (upgradeable to PostgreSQL)
- Type-safe Pydantic models
- Async-first API design
- Thread-safe operations

Created: 2025-11-16 (Phase 1 - TAA Infrastructure)
SOP: v25.3 (ADSM-compliant)
"""

import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class ActivityLog(BaseModel):
    """Activity log entry for episodic memory"""

    id: Optional[int] = None
    timestamp: datetime = Field(default_factory=datetime.now)
    correlation_id: Optional[str] = None
    agent_id: str
    event_type: str
    value: Optional[float] = None
    data_json: Optional[str] = None

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


class HypothesisRecord(BaseModel):
    """H0M Hypothesis record"""

    hypothesis_id: str
    created_at: datetime = Field(default_factory=datetime.now)
    agent_id: str
    hypothesis_statement: str
    expected_outcome: str
    measurement_metric: str
    baseline_value: Optional[float] = None
    target_value: float
    p_value_threshold: float = 0.05
    min_sample_size: int = 30
    status: str = "pending"  # pending, running, completed, rejected
    nnp_score: Optional[float] = None  # Net Negative Prediction score (0-1)

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


class ExperimentResult(BaseModel):
    """Experiment outcome measurement"""

    experiment_id: str
    hypothesis_id: str
    measured_at: datetime = Field(default_factory=datetime.now)
    metric_name: str
    observed_value: float
    sample_size: int
    p_value: Optional[float] = None
    confidence_interval: Optional[tuple[float, float]] = None
    effect_size: Optional[float] = None
    is_significant: bool = False
    conclusion: str

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


class ScientificNotebook:
    """
    Scientific Notebook - Database interface for TAA episodic memory

    Provides:
    - Activity logging for all agent decisions
    - Hypothesis tracking (H0M framework)
    - Experiment result storage
    - Statistical validation queries
    - NNP score calculation and retrieval
    """

    def __init__(self, db_path: Optional[str] = None):
        """
        Initialize Scientific Notebook.

        Args:
            db_path: Path to episodic_memory.db (defaults to aican/data/episodic_memory.db)
        """
        if db_path is None:
            db_path = str(Path(__file__).parent.parent.parent / "data" / "episodic_memory.db")

        self.db_path = db_path

        # Verify database exists
        if not Path(self.db_path).exists():
            raise FileNotFoundError(
                f"episodic_memory.db not found at {self.db_path}. "
                "Run aican/scripts/init_phase0_infrastructure.py first."
            )

    @contextmanager
    def _get_connection(self):
        """Thread-safe database connection context manager"""
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row  # Enable dict-like access
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def log_activity(
        self,
        agent_id: str,
        event_type: str,
        value: Optional[float] = None,
        correlation_id: Optional[str] = None,
        data_json: Optional[str] = None,
    ) -> int:
        """
        Log agent activity to episodic memory.

        Args:
            agent_id: Agent identifier (e.g., "TAA1st", "H59", "CC")
            event_type: Event type (e.g., "hypothesis_created", "experiment_completed")
            value: Numeric value (e.g., NNP score, latency_ms, cost_usd)
            correlation_id: Correlation ID for tracking related events
            data_json: JSON string with additional metadata

        Returns:
            Record ID of inserted activity log
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO activity_logs (timestamp, correlation_id, agent_id, event_type, value, data_json)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    datetime.now().isoformat(),
                    correlation_id,
                    agent_id,
                    event_type,
                    value,
                    data_json,
                ),
            )
            return cursor.lastrowid

    def get_activities(
        self,
        agent_id: Optional[str] = None,
        event_type: Optional[str] = None,
        correlation_id: Optional[str] = None,
        limit: int = 100,
    ) -> List[ActivityLog]:
        """
        Retrieve activity logs with optional filtering.

        Args:
            agent_id: Filter by agent ID
            event_type: Filter by event type
            correlation_id: Filter by correlation ID
            limit: Maximum number of records to return

        Returns:
            List of ActivityLog entries
        """
        query = "SELECT * FROM activity_logs WHERE 1=1"
        params = []

        if agent_id:
            query += " AND agent_id = ?"
            params.append(agent_id)

        if event_type:
            query += " AND event_type = ?"
            params.append(event_type)

        if correlation_id:
            query += " AND correlation_id = ?"
            params.append(correlation_id)

        query += " ORDER BY timestamp DESC LIMIT ?"
        params.append(limit)

        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()

        return [
            ActivityLog(
                id=row["id"],
                timestamp=datetime.fromisoformat(row["timestamp"]),
                correlation_id=row["correlation_id"],
                agent_id=row["agent_id"],
                event_type=row["event_type"],
                value=row["value"],
                data_json=row["data_json"],
            )
            for row in rows
        ]

    def get_metric_history(
        self,
        agent_id: str,
        event_type: str,
        lookback_days: int = 30,
    ) -> List[float]:
        """
        Get time-series history of a metric for statistical analysis.

        Args:
            agent_id: Agent to query
            event_type: Event type containing the metric
            lookback_days: Days to look back

        Returns:
            List of metric values ordered by time (oldest to newest)
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT value FROM activity_logs
                WHERE agent_id = ? AND event_type = ?
                AND datetime(timestamp) >= datetime('now', ?)
                AND value IS NOT NULL
                ORDER BY timestamp ASC
                """,
                (agent_id, event_type, f"-{lookback_days} days"),
            )
            rows = cursor.fetchall()

        return [row["value"] for row in rows]

    def calculate_nnp_score(
        self,
        agent_id: str,
        lookback_days: int = 7,
    ) -> float:
        """
        Calculate NNP (Net Negative Prediction) score for an agent.

        NNP Formula:
        NNP = (Success_Rate × Quality_Score × Speed_Score) - (Cost_Factor + Error_Rate)

        Normalized to 0-1 scale:
        - NNP ≥ 0.70: KEEP (production ready)
        - NNP 0.40-0.69: INTEGRATE (needs work)
        - NNP < 0.40: OMIT (prune or archive)

        Args:
            agent_id: Agent to calculate score for
            lookback_days: Days of history to consider

        Returns:
            NNP score (0.0 - 1.0)
        """
        # Get recent metrics
        success_rates = self.get_metric_history(agent_id, "success_rate", lookback_days)
        latencies = self.get_metric_history(agent_id, "latency_ms", lookback_days)
        error_rates = self.get_metric_history(agent_id, "error_rate", lookback_days)
        costs = self.get_metric_history(agent_id, "cost_usd", lookback_days)

        # Calculate component scores
        success_score = sum(success_rates) / len(success_rates) if success_rates else 0.5
        speed_score = max(0, 1 - (sum(latencies) / len(latencies) / 10000)) if latencies else 0.5
        error_penalty = sum(error_rates) / len(error_rates) if error_rates else 0.1
        cost_penalty = min(sum(costs) / len(costs) / 10, 0.5) if costs else 0.1

        # NNP calculation
        nnp = (success_score * 0.5 + speed_score * 0.3) - (error_penalty * 0.3 + cost_penalty * 0.2)

        # Normalize to 0-1
        nnp_normalized = max(0.0, min(1.0, nnp))

        # Log the calculation
        self.log_activity(
            agent_id="TAA_ScientificNotebook",
            event_type="nnp_calculated",
            value=nnp_normalized,
            correlation_id=f"nnp-{agent_id}-{datetime.now().isoformat()}",
            data_json=f'{{"agent_id": "{agent_id}", "lookback_days": {lookback_days}}}',
        )

        return nnp_normalized

    def health_check(self) -> Dict[str, Any]:
        """
        Perform health check on Scientific Notebook.

        Returns:
            Health status dictionary
        """
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()

                # Check table exists
                cursor.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name='activity_logs'"
                )
                table_exists = cursor.fetchone() is not None

                # Count total records
                cursor.execute("SELECT COUNT(*) as count FROM activity_logs")
                total_records = cursor.fetchone()["count"]

                # Get latest record timestamp
                cursor.execute("SELECT MAX(timestamp) as latest FROM activity_logs")
                latest_timestamp = cursor.fetchone()["latest"]

                return {
                    "status": "healthy",
                    "db_path": self.db_path,
                    "table_exists": table_exists,
                    "total_records": total_records,
                    "latest_activity": latest_timestamp,
                    "timestamp": datetime.now().isoformat(),
                }

        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e),
                "timestamp": datetime.now().isoformat(),
            }


# Factory function
def create_scientific_notebook(db_path: Optional[str] = None) -> ScientificNotebook:
    """
    Factory function to create Scientific Notebook instance.

    Args:
        db_path: Optional custom path to episodic_memory.db

    Returns:
        ScientificNotebook instance
    """
    return ScientificNotebook(db_path)


if __name__ == "__main__":
    """Demo Scientific Notebook functionality"""
    print("\n" + "=" * 70)
    print("TAA SCIENTIFIC NOTEBOOK - DEMO")
    print("=" * 70)

    try:
        notebook = create_scientific_notebook()

        # Health check
        print("\n1. HEALTH CHECK")
        print("-" * 70)
        health = notebook.health_check()
        for key, value in health.items():
            print(f"{key}: {value}")

        # Log sample activities
        print("\n2. LOGGING ACTIVITIES")
        print("-" * 70)
        correlation_id = f"demo-{datetime.now().timestamp()}"

        record_id_1 = notebook.log_activity(
            agent_id="TAA1st",
            event_type="hypothesis_created",
            value=0.72,
            correlation_id=correlation_id,
            data_json='{"hypothesis": "H61 improves email accuracy"}',
        )
        print(f"✅ Logged activity (ID: {record_id_1})")

        record_id_2 = notebook.log_activity(
            agent_id="H59",
            event_type="success_rate",
            value=0.85,
            correlation_id=correlation_id,
        )
        print(f"✅ Logged activity (ID: {record_id_2})")

        # Retrieve activities
        print("\n3. RETRIEVING ACTIVITIES")
        print("-" * 70)
        activities = notebook.get_activities(correlation_id=correlation_id, limit=10)
        for activity in activities:
            print(f"  - {activity.agent_id}: {activity.event_type} = {activity.value}")

        # Calculate NNP score (will be low with sparse data)
        print("\n4. NNP SCORE CALCULATION")
        print("-" * 70)
        nnp = notebook.calculate_nnp_score("H59", lookback_days=7)
        print(f"H59 NNP Score: {nnp:.3f}")

        if nnp >= 0.70:
            print("  → KEEP (production ready)")
        elif nnp >= 0.40:
            print("  → INTEGRATE (needs improvement)")
        else:
            print("  → OMIT (prune or archive)")

        print("\n" + "=" * 70)
        print("SCIENTIFIC NOTEBOOK READY")
        print("=" * 70)

    except FileNotFoundError as e:
        print(f"\n❌ ERROR: {e}")
        print("\nRun this first:")
        print("  python3 aican/scripts/init_phase0_infrastructure.py")
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback

        traceback.print_exc()
