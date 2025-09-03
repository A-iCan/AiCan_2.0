#!/usr/bin/env python3
"""
Metrics Collection and Reporting System
Collects and reports code quality metrics across the organization
"""

import asyncio
import json
import sqlite3
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
import os
from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd
from collections import defaultdict

logger = logging.getLogger(__name__)


@dataclass
class MetricSnapshot:
    """Represents a snapshot of metrics at a point in time"""

    timestamp: datetime
    file_path: str
    language: str
    lines_of_code: int
    complexity: float
    security_score: float
    performance_score: float
    documentation_score: float
    overall_score: float
    issues_count: int
    improvements_applied: int


class MetricsDatabase:
    """Manages metrics storage in SQLite"""

    def __init__(self, db_path: str = "code_metrics.db"):
        self.db_path = db_path
        self._init_database()

    def _init_database(self):
        """Initialize database schema"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS metric_snapshots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    file_path TEXT NOT NULL,
                    language TEXT,
                    lines_of_code INTEGER,
                    complexity REAL,
                    security_score REAL,
                    performance_score REAL,
                    documentation_score REAL,
                    overall_score REAL,
                    issues_count INTEGER,
                    improvements_applied INTEGER,
                    UNIQUE(timestamp, file_path)
                )
            """
            )

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS improvement_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    file_path TEXT NOT NULL,
                    improvement_type TEXT,
                    before_score REAL,
                    after_score REAL,
                    description TEXT
                )
            """
            )

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS system_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    total_files INTEGER,
                    average_quality REAL,
                    files_improved INTEGER,
                    total_issues_fixed INTEGER,
                    tu_agent_approvals INTEGER,
                    tu_agent_rejections INTEGER
                )
            """
            )

            # Create indexes
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_file_timestamp ON metric_snapshots(file_path, timestamp)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_timestamp ON metric_snapshots(timestamp)"
            )

    def save_snapshot(self, snapshot: MetricSnapshot):
        """Save a metric snapshot"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO metric_snapshots (
                    timestamp, file_path, language, lines_of_code, complexity,
                    security_score, performance_score, documentation_score,
                    overall_score, issues_count, improvements_applied
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
                (
                    snapshot.timestamp.isoformat(),
                    snapshot.file_path,
                    snapshot.language,
                    snapshot.lines_of_code,
                    snapshot.complexity,
                    snapshot.security_score,
                    snapshot.performance_score,
                    snapshot.documentation_score,
                    snapshot.overall_score,
                    snapshot.issues_count,
                    snapshot.improvements_applied,
                ),
            )

    def get_file_history(self, file_path: str, days: int = 30) -> List[Dict[str, Any]]:
        """Get metric history for a file"""
        since = (datetime.now() - timedelta(days=days)).isoformat()

        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                """
                SELECT * FROM metric_snapshots
                WHERE file_path = ? AND timestamp >= ?
                ORDER BY timestamp
            """,
                (file_path, since),
            )

            columns = [desc[0] for desc in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def get_system_summary(self) -> Dict[str, Any]:
        """Get system-wide metrics summary"""
        with sqlite3.connect(self.db_path) as conn:
            # Latest metrics
            latest = conn.execute(
                """
                SELECT 
                    COUNT(DISTINCT file_path) as total_files,
                    AVG(overall_score) as avg_quality,
                    AVG(security_score) as avg_security,
                    AVG(performance_score) as avg_performance,
                    SUM(issues_count) as total_issues
                FROM metric_snapshots
                WHERE timestamp >= datetime('now', '-1 day')
            """
            ).fetchone()

            # Improvement trends
            improvements = conn.execute(
                """
                SELECT 
                    COUNT(*) as total_improvements,
                    AVG(after_score - before_score) as avg_improvement
                FROM improvement_history
                WHERE timestamp >= datetime('now', '-7 days')
            """
            ).fetchone()

            return {
                "total_files": latest[0] or 0,
                "average_quality": latest[1] or 0.0,
                "average_security": latest[2] or 0.0,
                "average_performance": latest[3] or 0.0,
                "total_issues": latest[4] or 0,
                "weekly_improvements": improvements[0] or 0,
                "average_improvement": improvements[1] or 0.0,
            }


class MetricsCollector:
    """Collects metrics from the autonomous code improver"""

    def __init__(self, db_path: str = "code_metrics.db"):
        self.db = MetricsDatabase(db_path)
        self.collection_interval = 300  # 5 minutes
        self.running = False
        self._collection_task = None

    async def start_collection(self, code_improver):
        """Start collecting metrics"""
        self.code_improver = code_improver
        self.running = True

        logger.info("Starting metrics collection")

        # Initial collection
        await self._collect_metrics()

        # Start periodic collection
        self._collection_task = asyncio.create_task(self._periodic_collection())

    async def stop_collection(self):
        """Stop collecting metrics"""
        self.running = False
        if self._collection_task:
            self._collection_task.cancel()

        logger.info("Metrics collection stopped")

    async def _periodic_collection(self):
        """Periodically collect metrics"""
        while self.running:
            try:
                await asyncio.sleep(self.collection_interval)
                await self._collect_metrics()
            except Exception as e:
                logger.error(f"Error in periodic collection: {e}")

    async def _collect_metrics(self):
        """Collect current metrics"""
        timestamp = datetime.now()

        # Collect file-level metrics
        for file_path, metrics in self.code_improver.code_metrics.items():
            # Detect language
            language = "python"
            if file_path.endswith((".js", ".jsx")):
                language = "javascript"
            elif file_path.endswith((".ts", ".tsx")):
                language = "typescript"
            elif file_path.endswith(".go"):
                language = "go"

            snapshot = MetricSnapshot(
                timestamp=timestamp,
                file_path=file_path,
                language=language,
                lines_of_code=metrics.lines_of_code,
                complexity=metrics.complexity,
                security_score=metrics.security_score,
                performance_score=metrics.performance_score,
                documentation_score=metrics.documentation_score,
                overall_score=metrics.overall_score,
                issues_count=len(metrics.issues),
                improvements_applied=0,  # Will be updated from improvement history
            )

            self.db.save_snapshot(snapshot)

        # Collect system-level metrics
        stats = self.code_improver.stats
        tu_metrics = self.code_improver.tu_agent.get_approval_metrics()

        with sqlite3.connect(self.db.db_path) as conn:
            conn.execute(
                """
                INSERT INTO system_metrics (
                    timestamp, total_files, average_quality, files_improved,
                    total_issues_fixed, tu_agent_approvals, tu_agent_rejections
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
                (
                    timestamp.isoformat(),
                    len(self.code_improver.code_metrics),
                    sum(
                        m.overall_score
                        for m in self.code_improver.code_metrics.values()
                    )
                    / max(1, len(self.code_improver.code_metrics)),
                    stats["improvements_applied"],
                    stats["security_issues_fixed"] + stats["performance_optimizations"],
                    tu_metrics["metrics"]["approved_requests"],
                    tu_metrics["metrics"]["rejected_requests"],
                ),
            )

        logger.info(
            f"Collected metrics for {len(self.code_improver.code_metrics)} files"
        )

    def save_improvement(
        self,
        file_path: str,
        improvement_type: str,
        before_score: float,
        after_score: float,
        description: str,
    ):
        """Save an improvement record"""
        with sqlite3.connect(self.db.db_path) as conn:
            conn.execute(
                """
                INSERT INTO improvement_history (
                    timestamp, file_path, improvement_type,
                    before_score, after_score, description
                ) VALUES (?, ?, ?, ?, ?, ?)
            """,
                (
                    datetime.now().isoformat(),
                    file_path,
                    improvement_type,
                    before_score,
                    after_score,
                    description,
                ),
            )

    async def record_workflow_execution(
        self, workflow_id: str, execution_time: float, status: str
    ):
        """Record workflow execution metrics (for API compatibility)"""
        logger.info(
            f"Workflow {workflow_id} executed in {execution_time:.2f}s with status: {status}"
        )
        # Implementation can be expanded to store workflow metrics

    async def record_agent_execution(
        self, agent_id: str, task_type: str, execution_time: float, success: bool
    ):
        """Record agent execution metrics (for API compatibility)"""
        logger.info(
            f"Agent {agent_id} executed {task_type} in {execution_time:.2f}s, success: {success}"
        )
        # Implementation can be expanded to store agent metrics

    async def get_all_metrics(self) -> Dict[str, Any]:
        """Get all collected metrics (for API compatibility)"""
        try:
            summary = self.db.get_system_summary()
            return {
                "system_summary": summary,
                "timestamp": datetime.now().isoformat(),
                "collection_active": self.running,
            }
        except Exception as e:
            logger.error(f"Error getting metrics: {e}")
            return {"error": str(e), "timestamp": datetime.now().isoformat()}


class MetricsReporter:
    """Generates reports from collected metrics"""

    def __init__(self, db_path: str = "code_metrics.db"):
        self.db = MetricsDatabase(db_path)

    def generate_summary_report(self) -> Dict[str, Any]:
        """Generate a summary report"""
        summary = self.db.get_system_summary()

        # Add trends
        with sqlite3.connect(self.db.db_path) as conn:
            # Quality trend over past week
            trend_data = conn.execute(
                """
                SELECT 
                    DATE(timestamp) as date,
                    AVG(overall_score) as avg_score
                FROM metric_snapshots
                WHERE timestamp >= datetime('now', '-7 days')
                GROUP BY DATE(timestamp)
                ORDER BY date
            """
            ).fetchall()

            summary["quality_trend"] = [
                {"date": row[0], "score": row[1]} for row in trend_data
            ]

            # Top improved files
            top_improved = conn.execute(
                """
                SELECT 
                    file_path,
                    SUM(after_score - before_score) as total_improvement,
                    COUNT(*) as improvement_count
                FROM improvement_history
                WHERE timestamp >= datetime('now', '-7 days')
                GROUP BY file_path
                ORDER BY total_improvement DESC
                LIMIT 10
            """
            ).fetchall()

            summary["top_improved_files"] = [
                {"file": row[0].split("/")[-1], "improvement": row[1], "count": row[2]}
                for row in top_improved
            ]

            # Language distribution
            lang_dist = conn.execute(
                """
                SELECT 
                    language,
                    COUNT(DISTINCT file_path) as file_count,
                    AVG(overall_score) as avg_score
                FROM metric_snapshots
                WHERE timestamp = (SELECT MAX(timestamp) FROM metric_snapshots)
                GROUP BY language
            """
            ).fetchall()

            summary["language_distribution"] = [
                {"language": row[0], "files": row[1], "avg_score": row[2]}
                for row in lang_dist
            ]

        return summary

    def generate_file_report(self, file_path: str) -> Dict[str, Any]:
        """Generate detailed report for a specific file"""
        history = self.db.get_file_history(file_path)

        if not history:
            return {"error": "No data for file"}

        # Latest metrics
        latest = history[-1]

        # Calculate improvements
        first = history[0]
        improvement = latest["overall_score"] - first["overall_score"]

        # Get improvement history
        with sqlite3.connect(self.db.db_path) as conn:
            improvements = conn.execute(
                """
                SELECT * FROM improvement_history
                WHERE file_path = ?
                ORDER BY timestamp DESC
                LIMIT 10
            """,
                (file_path,),
            ).fetchall()

        return {
            "file_path": file_path,
            "current_metrics": {
                "overall_score": latest["overall_score"],
                "security_score": latest["security_score"],
                "performance_score": latest["performance_score"],
                "documentation_score": latest["documentation_score"],
                "complexity": latest["complexity"],
                "lines_of_code": latest["lines_of_code"],
            },
            "improvement_over_time": improvement,
            "history": history,
            "recent_improvements": [
                {
                    "timestamp": imp[1],
                    "type": imp[3],
                    "before": imp[4],
                    "after": imp[5],
                    "description": imp[6],
                }
                for imp in improvements
            ],
        }

    def generate_charts(self, output_dir: str = "metrics_reports"):
        """Generate visual charts"""
        os.makedirs(output_dir, exist_ok=True)

        # Quality trend chart
        summary = self.generate_summary_report()

        if summary.get("quality_trend"):
            dates = [item["date"] for item in summary["quality_trend"]]
            scores = [item["score"] for item in summary["quality_trend"]]

            plt.figure(figsize=(10, 6))
            plt.plot(dates, scores, marker="o")
            plt.title("Code Quality Trend (Past Week)")
            plt.xlabel("Date")
            plt.ylabel("Average Quality Score")
            plt.xticks(rotation=45)
            plt.tight_layout()
            plt.savefig(os.path.join(output_dir, "quality_trend.png"))
            plt.close()

        # Language distribution pie chart
        if summary.get("language_distribution"):
            languages = [item["language"] for item in summary["language_distribution"]]
            file_counts = [item["files"] for item in summary["language_distribution"]]

            plt.figure(figsize=(8, 8))
            plt.pie(file_counts, labels=languages, autopct="%1.1f%%")
            plt.title("Code Distribution by Language")
            plt.savefig(os.path.join(output_dir, "language_distribution.png"))
            plt.close()

        logger.info(f"Charts saved to {output_dir}")

    def export_to_csv(self, output_file: str = "code_metrics.csv"):
        """Export metrics to CSV"""
        with sqlite3.connect(self.db.db_path) as conn:
            df = pd.read_sql_query(
                """
                SELECT * FROM metric_snapshots
                ORDER BY timestamp DESC
            """,
                conn,
            )

            df.to_csv(output_file, index=False)
            logger.info(f"Metrics exported to {output_file}")


# Global instances
_collector = None
_reporter = None


def get_metrics_collector(db_path: str = "code_metrics.db") -> MetricsCollector:
    """Get or create global metrics collector"""
    global _collector
    if _collector is None:
        _collector = MetricsCollector(db_path)
    return _collector


def get_metrics_reporter(db_path: str = "code_metrics.db") -> MetricsReporter:
    """Get or create global metrics reporter"""
    global _reporter
    if _reporter is None:
        _reporter = MetricsReporter(db_path)
    return _reporter
