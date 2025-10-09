#!/usr/bin/env python3
"""
Prometheus Metrics Exporter for S23G Relay System
Golden Signals Implementation: Latency, Errors, Traffic, Saturation

SOLID Compliance:
- Single Responsibility: Each class handles one metric type
- Open/Closed: Extensible via IMetricsCollector interface
- Liskov Substitution: All collectors implement common interface
- Interface Segregation: Specific interfaces for different metrics
- Dependency Inversion: Depends on abstractions, not concretions
"""

import json
import logging
import os
import psutil
import sqlite3
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Protocol

from prometheus_client import (
    Counter,
    Gauge,
    Histogram,
    Info,
    start_http_server,
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# ============================================================================
# INTERFACES (Dependency Inversion)
# ============================================================================

class IMetricsCollector(Protocol):
    """Interface for metrics collection"""
    def collect(self) -> Dict[str, float]:
        """Collect metrics and return as dict"""
        ...


class IMetricsStorage(ABC):
    """Abstract interface for metrics storage"""

    @abstractmethod
    def get_recent_metrics(self, minutes: int) -> List[Dict]:
        """Get metrics from last N minutes"""
        pass

    @abstractmethod
    def calculate_percentile(self, metric_name: str, percentile: float, minutes: int) -> float:
        """Calculate percentile for metric"""
        pass


class IHealthChecker(Protocol):
    """Interface for system health checking"""
    def is_healthy(self) -> bool:
        """Check if system is healthy"""
        ...


# ============================================================================
# DATA MODELS
# ============================================================================

@dataclass
class GoldenSignals:
    """Golden Signals metrics per Google SRE"""
    latency_p95: float  # 95th percentile latency in seconds
    error_rate: float   # Error rate as percentage (0-100)
    throughput_tpm: float  # Tasks per minute
    saturation_cpu: float  # CPU usage percentage (0-100)


@dataclass
class SystemMetrics:
    """System-level metrics"""
    cpu_percent: float
    memory_percent: float
    disk_usage_percent: float
    active_agents: int
    timestamp: datetime


# ============================================================================
# METRICS STORAGE (Single Responsibility)
# ============================================================================

class SQLiteMetricsStorage(IMetricsStorage):
    """SQLite-based metrics storage implementation"""

    def __init__(self, db_path: str = "/Users/nguythe/DevAge/s23g/monitoring/metrics.db"):
        self.db_path = db_path
        self._ensure_schema()

    def _ensure_schema(self) -> None:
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

    def get_recent_metrics(self, minutes: int = 5) -> List[Dict]:
        """Get metrics from last N minutes"""
        cutoff = (datetime.now() - timedelta(minutes=minutes)).isoformat()

        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(
                """
                SELECT * FROM agent_metrics
                WHERE timestamp >= ?
                ORDER BY timestamp DESC
                """,
                (cutoff,)
            )
            return [dict(row) for row in cursor.fetchall()]

    def calculate_percentile(self, metric_name: str, percentile: float, minutes: int = 5) -> float:
        """Calculate percentile for metric over time window"""
        metrics = self.get_recent_metrics(minutes)

        if not metrics:
            return 0.0

        values = [m.get(metric_name, 0) for m in metrics if m.get(metric_name) is not None]

        if not values:
            return 0.0

        values.sort()
        index = int(len(values) * percentile)
        return values[min(index, len(values) - 1)]


# ============================================================================
# METRICS COLLECTORS (Single Responsibility per collector)
# ============================================================================

class LatencyCollector:
    """Collects and calculates latency metrics"""

    def __init__(self, storage: IMetricsStorage):
        self.storage = storage
        self.histogram = Histogram(
            'relay_task_latency_seconds',
            'Task execution latency in seconds',
            buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0, 60.0]
        )

    def collect_p95(self, minutes: int = 5) -> float:
        """Collect P95 latency from recent metrics"""
        return self.storage.calculate_percentile('task_duration', 0.95, minutes)

    def record_latency(self, duration: float) -> None:
        """Record a latency observation"""
        self.histogram.observe(duration)


class ErrorRateCollector:
    """Collects and calculates error rate metrics"""

    def __init__(self, storage: IMetricsStorage):
        self.storage = storage
        self.error_counter = Counter('relay_errors_total', 'Total errors')
        self.success_counter = Counter('relay_success_total', 'Total successes')
        self.error_rate_gauge = Gauge('relay_error_rate', 'Error rate percentage')

    def collect_error_rate(self, minutes: int = 5) -> float:
        """Calculate error rate from recent metrics"""
        metrics = self.storage.get_recent_metrics(minutes)

        if not metrics:
            return 0.0

        total = len(metrics)
        errors = sum(1 for m in metrics if not m.get('success', True))

        error_rate = (errors / total * 100) if total > 0 else 0.0
        self.error_rate_gauge.set(error_rate)

        return error_rate

    def record_error(self) -> None:
        """Record an error occurrence"""
        self.error_counter.inc()

    def record_success(self) -> None:
        """Record a successful execution"""
        self.success_counter.inc()


class ThroughputCollector:
    """Collects and calculates throughput metrics"""

    def __init__(self, storage: IMetricsStorage):
        self.storage = storage
        self.throughput_gauge = Gauge('relay_throughput_tpm', 'Tasks per minute')
        self.task_counter = Counter('relay_tasks_total', 'Total tasks processed')

    def collect_throughput(self, minutes: int = 1) -> float:
        """Calculate tasks per minute"""
        metrics = self.storage.get_recent_metrics(minutes)
        tpm = len(metrics) / minutes if minutes > 0 else 0.0

        self.throughput_gauge.set(tpm)
        return tpm

    def record_task(self) -> None:
        """Record a task execution"""
        self.task_counter.inc()


class SaturationCollector:
    """Collects system saturation metrics"""

    def __init__(self):
        self.cpu_gauge = Gauge('relay_cpu_percent', 'CPU usage percentage')
        self.memory_gauge = Gauge('relay_memory_percent', 'Memory usage percentage')
        self.disk_gauge = Gauge('relay_disk_percent', 'Disk usage percentage')

    def collect_cpu(self) -> float:
        """Collect current CPU usage"""
        cpu_percent = psutil.cpu_percent(interval=1)
        self.cpu_gauge.set(cpu_percent)
        return cpu_percent

    def collect_memory(self) -> float:
        """Collect current memory usage"""
        memory_percent = psutil.virtual_memory().percent
        self.memory_gauge.set(memory_percent)
        return memory_percent

    def collect_disk(self) -> float:
        """Collect current disk usage"""
        disk_percent = psutil.disk_usage('/').percent
        self.disk_gauge.set(disk_percent)
        return disk_percent


# ============================================================================
# AGENT MONITORING (Single Responsibility)
# ============================================================================

class AgentMonitor:
    """Monitors active agent processes"""

    def __init__(self, monitoring_dir: str = "/Users/nguythe/DevAge/s23g/monitoring"):
        self.monitoring_dir = Path(monitoring_dir)
        self.active_agents_gauge = Gauge('relay_active_agents', 'Number of active agents')

    def count_active_agents(self) -> int:
        """Count currently active agent processes"""
        pids_file = self.monitoring_dir / "monitoring_pids.json"

        if not pids_file.exists():
            return 0

        try:
            with open(pids_file) as f:
                pids_data = json.load(f)

            active_count = 0
            for pid_info in pids_data.get('pids', []):
                pid = pid_info.get('pid')
                if pid and psutil.pid_exists(pid):
                    try:
                        proc = psutil.Process(pid)
                        if proc.is_running() and proc.status() != psutil.STATUS_ZOMBIE:
                            active_count += 1
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        pass

            self.active_agents_gauge.set(active_count)
            return active_count

        except (json.JSONDecodeError, IOError) as e:
            logger.error(f"Error reading PIDs file: {e}")
            return 0


# ============================================================================
# HEALTH CHECKER (Single Responsibility)
# ============================================================================

class SystemHealthChecker:
    """Checks overall system health"""

    def __init__(self, cpu_threshold: float = 90.0, memory_threshold: float = 85.0):
        self.cpu_threshold = cpu_threshold
        self.memory_threshold = memory_threshold
        self.health_gauge = Gauge('relay_system_health', 'System health status (1=healthy, 0=unhealthy)')

    def is_healthy(self) -> bool:
        """Check if system is within healthy thresholds"""
        cpu = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory().percent

        healthy = cpu < self.cpu_threshold and memory < self.memory_threshold
        self.health_gauge.set(1 if healthy else 0)

        return healthy


# ============================================================================
# MAIN EXPORTER (Orchestrates all collectors)
# ============================================================================

class PrometheusExporter:
    """
    Main Prometheus exporter for S23G Relay System

    Orchestrates all metric collectors and exposes them via HTTP
    Following SOLID principles with dependency injection
    """

    def __init__(
        self,
        port: int = 9090,
        storage: Optional[IMetricsStorage] = None,
        metrics_dir: str = "/Users/nguythe/DevAge/s23g/monitoring"
    ):
        self.port = port
        self.storage = storage or SQLiteMetricsStorage()
        self.metrics_dir = Path(metrics_dir)

        # Initialize collectors (Dependency Injection)
        self.latency_collector = LatencyCollector(self.storage)
        self.error_collector = ErrorRateCollector(self.storage)
        self.throughput_collector = ThroughputCollector(self.storage)
        self.saturation_collector = SaturationCollector()
        self.agent_monitor = AgentMonitor(str(self.metrics_dir))
        self.health_checker = SystemHealthChecker()

        # System info
        self.info_metric = Info('relay_system', 'System information')
        self.info_metric.info({
            'version': '1.0.0',
            'deployment': 'production',
            'golden_signals': 'enabled'
        })

        logger.info(f"PrometheusExporter initialized on port {port}")

    def collect_golden_signals(self) -> GoldenSignals:
        """Collect all Golden Signals metrics"""
        return GoldenSignals(
            latency_p95=self.latency_collector.collect_p95(),
            error_rate=self.error_collector.collect_error_rate(),
            throughput_tpm=self.throughput_collector.collect_throughput(),
            saturation_cpu=self.saturation_collector.collect_cpu()
        )

    def collect_system_metrics(self) -> SystemMetrics:
        """Collect system-level metrics"""
        return SystemMetrics(
            cpu_percent=self.saturation_collector.collect_cpu(),
            memory_percent=self.saturation_collector.collect_memory(),
            disk_usage_percent=self.saturation_collector.collect_disk(),
            active_agents=self.agent_monitor.count_active_agents(),
            timestamp=datetime.now()
        )

    def update_metrics(self) -> None:
        """Update all metrics (called periodically)"""
        try:
            # Collect Golden Signals
            signals = self.collect_golden_signals()
            logger.info(f"Golden Signals - Latency P95: {signals.latency_p95:.2f}s, "
                       f"Error Rate: {signals.error_rate:.1f}%, "
                       f"Throughput: {signals.throughput_tpm:.1f} TPM, "
                       f"CPU: {signals.saturation_cpu:.1f}%")

            # Collect system metrics
            sys_metrics = self.collect_system_metrics()
            logger.info(f"System - CPU: {sys_metrics.cpu_percent:.1f}%, "
                       f"Memory: {sys_metrics.memory_percent:.1f}%, "
                       f"Active Agents: {sys_metrics.active_agents}")

            # Check health
            healthy = self.health_checker.is_healthy()
            logger.info(f"System Health: {'HEALTHY' if healthy else 'UNHEALTHY'}")

        except Exception as e:
            logger.error(f"Error updating metrics: {e}", exc_info=True)

    def start(self) -> None:
        """Start the Prometheus HTTP server"""
        logger.info(f"Starting Prometheus exporter on port {self.port}")
        start_http_server(self.port)
        logger.info(f"Prometheus metrics available at http://localhost:{self.port}/metrics")

        # Update metrics immediately
        self.update_metrics()

    def run_continuous(self, update_interval: int = 60) -> None:
        """Run continuous metrics collection"""
        self.start()

        logger.info(f"Starting continuous metrics collection (interval: {update_interval}s)")

        try:
            while True:
                time.sleep(update_interval)
                self.update_metrics()
        except KeyboardInterrupt:
            logger.info("Shutting down Prometheus exporter")


# ============================================================================
# MAIN ENTRY POINT
# ============================================================================

def main():
    """Main entry point"""
    import argparse

    parser = argparse.ArgumentParser(description='Prometheus Metrics Exporter for S23G Relay')
    parser.add_argument('--port', type=int, default=9090, help='HTTP server port')
    parser.add_argument('--interval', type=int, default=60, help='Metrics update interval (seconds)')
    parser.add_argument('--metrics-dir', type=str,
                       default='/Users/nguythe/DevAge/s23g/monitoring',
                       help='Metrics directory')

    args = parser.parse_args()

    exporter = PrometheusExporter(
        port=args.port,
        metrics_dir=args.metrics_dir
    )

    exporter.run_continuous(update_interval=args.interval)


if __name__ == '__main__':
    main()
