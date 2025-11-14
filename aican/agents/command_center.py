#!/usr/bin/env python3
"""
Agent Command Center - Observability & Control Plane

Inspired by:
- Salesforce Agentforce Command Center (unified observability)
- Google SRE Golden Signals (latency, errors, traffic, saturation)
- AWS CloudWatch Dashboards (real-time metrics)

Features:
- Real-time agent metrics (Golden Signals)
- Performance dashboards (P50, P95, P99)
- Anomaly detection (statistical process control)
- Circuit breaker controls
- Cost tracking (token usage → USD)

Architecture:
┌──────────────────────────────────┐
│  Agents (ClaudeSDKAgent)         │
│  - emit metrics on every execute │
└────────────┬─────────────────────┘
             │
     ┌───────▼──────────────────┐
     │  Metrics Collector       │
     │  - buffer metrics        │
     │  - aggregate (1-min)     │
     └───────┬──────────────────┘
             │
     ┌───────▼──────────────────┐
     │  Time-Series Database    │
     │  (SQLite + JSON)         │
     └───────┬──────────────────┘
             │
     ┌───────▼──────────────────┐
     │  Query Engine            │
     │  - golden_signals()      │
     │  - cost_report()         │
     │  - anomaly_detect()      │
     └───────┬──────────────────┘
             │
     ┌───────▼──────────────────┐
     │  Dashboard API           │
     │  (JSON/HTML output)      │
     └──────────────────────────┘
"""

import json
import logging
import statistics
import sqlite3
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)


@dataclass
class GoldenSignals:
    """Google SRE Golden Signals for monitoring"""

    latency_p50_ms: float
    latency_p95_ms: float
    latency_p99_ms: float
    error_rate_pct: float
    throughput_per_hour: float
    saturation_cpu_pct: float  # Agent utilization

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class AgentMetric:
    """Single metric data point"""

    timestamp: datetime
    agent_id: str
    metric_type: str  # latency, error, tokens, cost
    value: float
    metadata: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp.isoformat(),
            "agent_id": self.agent_id,
            "metric_type": self.metric_type,
            "value": self.value,
            "metadata": self.metadata,
        }


class AgentCommandCenter:
    """
    Centralized observability and control plane for agents

    Design Principles (Salesforce Agentforce):
    1. Unified View: Single pane of glass for all agents
    2. Real-Time: Metrics updated every 1 minute
    3. Actionable: Alerts + circuit breakers
    4. Historical: 30-day retention for trend analysis
    """

    def __init__(
        self,
        db_path: str = "/home/user/AiCan_2.0/.aican/command_center.db",
        retention_days: int = 30,
    ):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.retention_days = retention_days

        # Initialize database
        self.conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._initialize_schema()

        # Metric buffer (flush every 1 minute)
        self.metric_buffer: List[AgentMetric] = []
        self.last_flush = datetime.utcnow()

        logger.info(f"AgentCommandCenter initialized: {self.db_path}")

    def _initialize_schema(self):
        """Create metrics table with time-series indexes"""
        cursor = self.conn.cursor()

        # Metrics table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                agent_id TEXT NOT NULL,
                metric_type TEXT NOT NULL,
                value REAL NOT NULL,
                metadata TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """
        )

        # Indexes for fast time-series queries
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_agent_time ON metrics(agent_id, timestamp DESC)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_type_time ON metrics(metric_type, timestamp DESC)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_timestamp ON metrics(timestamp DESC)"
        )

        # Aggregated metrics (pre-computed hourly)
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS metrics_hourly (
                hour TEXT NOT NULL,
                agent_id TEXT NOT NULL,
                metric_type TEXT NOT NULL,
                count INTEGER,
                sum REAL,
                avg REAL,
                min REAL,
                max REAL,
                p50 REAL,
                p95 REAL,
                p99 REAL,
                PRIMARY KEY (hour, agent_id, metric_type)
            )
        """
        )

        self.conn.commit()

    def record_metric(
        self,
        agent_id: str,
        metric_type: str,
        value: float,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        """
        Record a metric data point

        Args:
            agent_id: Agent identifier
            metric_type: Type of metric (latency, error, tokens, cost)
            value: Metric value
            metadata: Additional context
        """
        metric = AgentMetric(
            timestamp=datetime.utcnow(),
            agent_id=agent_id,
            metric_type=metric_type,
            value=value,
            metadata=metadata or {},
        )

        self.metric_buffer.append(metric)

        # Auto-flush if buffer full or 1 minute elapsed
        if len(self.metric_buffer) >= 100 or (
            datetime.utcnow() - self.last_flush
        ).total_seconds() > 60:
            self._flush_metrics()

    def _flush_metrics(self):
        """Flush buffered metrics to database"""
        if not self.metric_buffer:
            return

        cursor = self.conn.cursor()

        for metric in self.metric_buffer:
            cursor.execute(
                """
                INSERT INTO metrics (timestamp, agent_id, metric_type, value, metadata)
                VALUES (?, ?, ?, ?, ?)
            """,
                (
                    metric.timestamp.isoformat(),
                    metric.agent_id,
                    metric.metric_type,
                    metric.value,
                    json.dumps(metric.metadata),
                ),
            )

        self.conn.commit()
        logger.debug(f"Flushed {len(self.metric_buffer)} metrics to database")

        self.metric_buffer = []
        self.last_flush = datetime.utcnow()

    def get_golden_signals(
        self,
        agent_id: Optional[str] = None,
        time_window_minutes: int = 60,
    ) -> GoldenSignals:
        """
        Get Golden Signals for monitoring

        Args:
            agent_id: Optional - filter by agent
            time_window_minutes: Time window for aggregation

        Returns:
            GoldenSignals object
        """
        self._flush_metrics()  # Ensure latest data

        cutoff_time = (datetime.utcnow() - timedelta(minutes=time_window_minutes)).isoformat()

        cursor = self.conn.cursor()

        # Query latency metrics
        query = """
            SELECT value FROM metrics
            WHERE metric_type = 'latency' AND timestamp >= ?
        """
        params: List[Any] = [cutoff_time]

        if agent_id:
            query += " AND agent_id = ?"
            params.append(agent_id)

        cursor.execute(query, params)
        latencies = [row["value"] for row in cursor.fetchall()]

        # Calculate percentiles
        if latencies:
            latencies_sorted = sorted(latencies)
            latency_p50 = statistics.median(latencies_sorted)
            latency_p95 = latencies_sorted[int(len(latencies_sorted) * 0.95)]
            latency_p99 = latencies_sorted[int(len(latencies_sorted) * 0.99)]
        else:
            latency_p50 = latency_p95 = latency_p99 = 0.0

        # Error rate
        query_total = """
            SELECT COUNT(*) as count FROM metrics
            WHERE metric_type IN ('latency', 'error') AND timestamp >= ?
        """
        query_errors = """
            SELECT COUNT(*) as count FROM metrics
            WHERE metric_type = 'error' AND timestamp >= ?
        """

        if agent_id:
            query_total += " AND agent_id = ?"
            query_errors += " AND agent_id = ?"
            params_total = [cutoff_time, agent_id]
            params_errors = [cutoff_time, agent_id]
        else:
            params_total = [cutoff_time]
            params_errors = [cutoff_time]

        cursor.execute(query_total, params_total)
        total_count = cursor.fetchone()["count"]

        cursor.execute(query_errors, params_errors)
        error_count = cursor.fetchone()["count"]

        error_rate = (error_count / total_count * 100) if total_count > 0 else 0.0

        # Throughput (requests per hour)
        throughput = (total_count / time_window_minutes) * 60

        # Saturation (simplified - based on concurrent executions)
        # In production, would track actual CPU/memory
        saturation = min((total_count / (time_window_minutes * 10)) * 100, 100.0)

        return GoldenSignals(
            latency_p50_ms=latency_p50,
            latency_p95_ms=latency_p95,
            latency_p99_ms=latency_p99,
            error_rate_pct=error_rate,
            throughput_per_hour=throughput,
            saturation_cpu_pct=saturation,
        )

    def get_cost_report(
        self,
        agent_id: Optional[str] = None,
        time_window_hours: int = 24,
    ) -> Dict[str, Any]:
        """
        Get cost report (token usage → USD)

        Args:
            agent_id: Optional - filter by agent
            time_window_hours: Time window in hours

        Returns:
            Cost breakdown by agent
        """
        self._flush_metrics()

        cutoff_time = (datetime.utcnow() - timedelta(hours=time_window_hours)).isoformat()

        cursor = self.conn.cursor()

        query = """
            SELECT agent_id, SUM(value) as total_cost
            FROM metrics
            WHERE metric_type = 'cost' AND timestamp >= ?
        """
        params: List[Any] = [cutoff_time]

        if agent_id:
            query += " AND agent_id = ?"
            params.append(agent_id)

        query += " GROUP BY agent_id ORDER BY total_cost DESC"

        cursor.execute(query, params)
        rows = cursor.fetchall()

        cost_by_agent = {row["agent_id"]: row["total_cost"] for row in rows}
        total_cost = sum(cost_by_agent.values())

        return {
            "total_cost_usd": round(total_cost, 4),
            "time_window_hours": time_window_hours,
            "cost_by_agent": {
                agent_id: round(cost, 4) for agent_id, cost in cost_by_agent.items()
            },
            "top_spender": max(cost_by_agent, key=cost_by_agent.get) if cost_by_agent else None,
        }

    def detect_anomalies(
        self,
        agent_id: str,
        metric_type: str = "latency",
        window_hours: int = 24,
        threshold_sigma: float = 3.0,
    ) -> List[Dict[str, Any]]:
        """
        Detect anomalies using statistical process control

        Args:
            agent_id: Agent to monitor
            metric_type: Metric to analyze
            window_hours: Historical window for baseline
            threshold_sigma: Number of standard deviations for anomaly

        Returns:
            List of anomaly events
        """
        self._flush_metrics()

        cutoff_time = (datetime.utcnow() - timedelta(hours=window_hours)).isoformat()

        cursor = self.conn.cursor()
        cursor.execute(
            """
            SELECT timestamp, value FROM metrics
            WHERE agent_id = ? AND metric_type = ? AND timestamp >= ?
            ORDER BY timestamp ASC
        """,
            (agent_id, metric_type, cutoff_time),
        )

        rows = cursor.fetchall()
        if len(rows) < 10:
            return []  # Not enough data

        values = [row["value"] for row in rows]

        # Calculate baseline statistics
        mean = statistics.mean(values)
        stdev = statistics.stdev(values)
        upper_bound = mean + (threshold_sigma * stdev)
        lower_bound = mean - (threshold_sigma * stdev)

        # Find anomalies
        anomalies = []
        for row in rows:
            value = row["value"]
            if value > upper_bound or value < lower_bound:
                anomalies.append(
                    {
                        "timestamp": row["timestamp"],
                        "value": value,
                        "expected_range": [lower_bound, upper_bound],
                        "deviation_sigma": abs(value - mean) / stdev if stdev > 0 else 0,
                    }
                )

        return anomalies

    def get_dashboard_data(self) -> Dict[str, Any]:
        """
        Get complete dashboard data (for API/UI)

        Returns:
            JSON-serializable dashboard data
        """
        # Global golden signals
        global_signals = self.get_golden_signals()

        # Per-agent golden signals
        cursor = self.conn.cursor()
        cursor.execute("SELECT DISTINCT agent_id FROM metrics ORDER BY agent_id")
        agent_ids = [row["agent_id"] for row in cursor.fetchall()]

        agent_signals = {
            agent_id: self.get_golden_signals(agent_id=agent_id)
            for agent_id in agent_ids
        }

        # Cost report
        cost_report = self.get_cost_report()

        # Recent errors
        cursor.execute(
            """
            SELECT timestamp, agent_id, value, metadata FROM metrics
            WHERE metric_type = 'error'
            ORDER BY timestamp DESC
            LIMIT 10
        """
        )
        recent_errors = [dict(row) for row in cursor.fetchall()]

        return {
            "global_signals": global_signals.to_dict(),
            "agent_signals": {
                agent_id: signals.to_dict()
                for agent_id, signals in agent_signals.items()
            },
            "cost_report": cost_report,
            "recent_errors": recent_errors,
            "dashboard_updated_at": datetime.utcnow().isoformat(),
        }

    def cleanup_old_metrics(self):
        """Delete metrics older than retention period"""
        cutoff_date = (datetime.utcnow() - timedelta(days=self.retention_days)).isoformat()

        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM metrics WHERE timestamp < ?", (cutoff_date,))
        deleted = cursor.rowcount
        self.conn.commit()

        if deleted > 0:
            logger.info(f"Cleaned up {deleted} old metrics (retention: {self.retention_days} days)")

    def close(self):
        """Close database connection"""
        self._flush_metrics()
        if self.conn:
            self.conn.close()


# Global singleton
_command_center: Optional[AgentCommandCenter] = None


def get_command_center() -> AgentCommandCenter:
    """Get global command center instance"""
    global _command_center
    if _command_center is None:
        _command_center = AgentCommandCenter()
    return _command_center
