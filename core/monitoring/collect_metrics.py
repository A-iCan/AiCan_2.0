#!/usr/bin/env python3
"""
Metrics Collection Script for Prometheus Integration

Periodically collects relay system metrics and stores them for Prometheus export.
SOLID-compliant with dependency injection and single responsibility.
"""

import json
import logging
import sqlite3
import time
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

import psutil

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# ============================================================================
# DATA MODELS
# ============================================================================

@dataclass
class MetricSample:
    """Single metric sample"""
    timestamp: str
    agent_name: str
    task_duration: float
    success: bool
    cpu_percent: float
    memory_percent: float


# ============================================================================
# METRICS COLLECTOR
# ============================================================================

class MetricsCollector:
    """
    Collects metrics from various sources and stores them

    Single Responsibility: Only metric collection and storage
    """

    def __init__(
        self,
        db_path: str = "/Users/nguythe/DevAge/s23g/monitoring/metrics.db",
        jsonl_path: str = "/Users/nguythe/DevAge/s23g/monitoring/agent_metrics.jsonl"
    ):
        self.db_path = Path(db_path)
        self.jsonl_path = Path(jsonl_path)
        self._ensure_db_schema()

    def _ensure_db_schema(self) -> None:
        """Ensure database schema exists"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS agent_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    agent_name TEXT,
                    task_duration REAL,
                    success INTEGER,
                    cpu_percent REAL,
                    memory_percent REAL
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_timestamp
                ON agent_metrics(timestamp)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_agent_name
                ON agent_metrics(agent_name)
            """)

    def collect_from_jsonl(self) -> List[MetricSample]:
        """Collect metrics from JSONL file"""
        if not self.jsonl_path.exists():
            logger.warning(f"JSONL file not found: {self.jsonl_path}")
            return []

        samples = []

        try:
            with open(self.jsonl_path, 'r') as f:
                for line in f:
                    try:
                        data = json.loads(line.strip())

                        sample = MetricSample(
                            timestamp=data.get('timestamp', datetime.now().isoformat()),
                            agent_name=data.get('agent_name', 'unknown'),
                            task_duration=float(data.get('execution_time_seconds', 0.0)),
                            success=bool(data.get('status') == 'success'),
                            cpu_percent=float(data.get('cpu_percent', 0.0)),
                            memory_percent=float(data.get('memory_percent', 0.0))
                        )

                        samples.append(sample)

                    except (json.JSONDecodeError, ValueError, KeyError) as e:
                        logger.warning(f"Error parsing line: {e}")
                        continue

        except IOError as e:
            logger.error(f"Error reading JSONL file: {e}")

        return samples

    def store_samples(self, samples: List[MetricSample]) -> int:
        """Store metric samples in database"""
        if not samples:
            return 0

        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.executemany(
                    """
                    INSERT INTO agent_metrics
                    (timestamp, agent_name, task_duration, success, cpu_percent, memory_percent)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    [
                        (
                            s.timestamp,
                            s.agent_name,
                            s.task_duration,
                            1 if s.success else 0,
                            s.cpu_percent,
                            s.memory_percent
                        )
                        for s in samples
                    ]
                )
                conn.commit()

            return len(samples)

        except sqlite3.Error as e:
            logger.error(f"Database error: {e}")
            return 0

    def cleanup_old_metrics(self, days: int = 7) -> int:
        """Remove metrics older than N days"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute(
                    """
                    DELETE FROM agent_metrics
                    WHERE datetime(timestamp) < datetime('now', ? || ' days')
                    """,
                    (f'-{days}',)
                )
                conn.commit()
                return cursor.rowcount

        except sqlite3.Error as e:
            logger.error(f"Error cleaning up old metrics: {e}")
            return 0

    def get_metrics_summary(self) -> Dict:
        """Get summary of current metrics"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row

                # Total count
                total = conn.execute("SELECT COUNT(*) as count FROM agent_metrics").fetchone()['count']

                # Recent count (last hour)
                recent = conn.execute("""
                    SELECT COUNT(*) as count FROM agent_metrics
                    WHERE datetime(timestamp) > datetime('now', '-1 hour')
                """).fetchone()['count']

                # Success rate
                success_rate = conn.execute("""
                    SELECT
                        AVG(CASE WHEN success = 1 THEN 100.0 ELSE 0.0 END) as rate
                    FROM agent_metrics
                    WHERE datetime(timestamp) > datetime('now', '-1 hour')
                """).fetchone()['rate'] or 0.0

                # Average duration
                avg_duration = conn.execute("""
                    SELECT AVG(task_duration) as avg_dur FROM agent_metrics
                    WHERE datetime(timestamp) > datetime('now', '-1 hour')
                """).fetchone()['avg_dur'] or 0.0

                return {
                    'total_metrics': total,
                    'recent_metrics_1h': recent,
                    'success_rate_1h': round(success_rate, 2),
                    'avg_duration_1h': round(avg_duration, 2),
                    'timestamp': datetime.now().isoformat()
                }

        except sqlite3.Error as e:
            logger.error(f"Error getting metrics summary: {e}")
            return {}


# ============================================================================
# CONTINUOUS COLLECTION
# ============================================================================

class ContinuousCollector:
    """
    Runs continuous metrics collection

    Single Responsibility: Orchestrates periodic collection
    """

    def __init__(self, collector: MetricsCollector, interval: int = 60):
        self.collector = collector
        self.interval = interval
        self.running = False

    def run(self) -> None:
        """Run continuous collection loop"""
        self.running = True
        logger.info(f"Starting continuous metrics collection (interval: {self.interval}s)")

        iteration = 0

        try:
            while self.running:
                iteration += 1
                logger.info(f"Collection iteration {iteration}")

                # Collect metrics
                samples = self.collector.collect_from_jsonl()
                logger.info(f"Collected {len(samples)} metric samples")

                # Store in database
                stored = self.collector.store_samples(samples)
                logger.info(f"Stored {stored} samples in database")

                # Get summary
                summary = self.collector.get_metrics_summary()
                logger.info(f"Metrics Summary: {json.dumps(summary, indent=2)}")

                # Cleanup old data every 10 iterations
                if iteration % 10 == 0:
                    removed = self.collector.cleanup_old_metrics(days=7)
                    logger.info(f"Cleaned up {removed} old metrics")

                # Wait for next iteration
                time.sleep(self.interval)

        except KeyboardInterrupt:
            logger.info("Stopping continuous collection")
            self.running = False

    def stop(self) -> None:
        """Stop continuous collection"""
        self.running = False


# ============================================================================
# MAIN
# ============================================================================

def main():
    """Main entry point"""
    import argparse

    parser = argparse.ArgumentParser(description='Metrics Collection for Prometheus')
    parser.add_argument('--interval', type=int, default=60,
                       help='Collection interval in seconds')
    parser.add_argument('--db-path', type=str,
                       default='/Users/nguythe/DevAge/s23g/monitoring/metrics.db',
                       help='Database path')
    parser.add_argument('--jsonl-path', type=str,
                       default='/Users/nguythe/DevAge/s23g/monitoring/agent_metrics.jsonl',
                       help='JSONL metrics file path')
    parser.add_argument('--once', action='store_true',
                       help='Run once and exit')

    args = parser.parse_args()

    collector = MetricsCollector(
        db_path=args.db_path,
        jsonl_path=args.jsonl_path
    )

    if args.once:
        # Run once
        logger.info("Running single collection")
        samples = collector.collect_from_jsonl()
        stored = collector.store_samples(samples)
        summary = collector.get_metrics_summary()

        print(f"\nCollected: {len(samples)} samples")
        print(f"Stored: {stored} samples")
        print(f"\nSummary:\n{json.dumps(summary, indent=2)}")

    else:
        # Continuous mode
        continuous = ContinuousCollector(collector, interval=args.interval)
        continuous.run()


if __name__ == '__main__':
    main()
