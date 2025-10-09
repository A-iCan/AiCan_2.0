#!/usr/bin/env python3
"""
AiCan Agent Monitoring - Optimized for H₀M Protocol Compliance

Key Optimizations:
1. Asynchronous metric collection (background thread)
2. Batched writes to reduce I/O overhead
3. Sampling instead of recording every event
4. Lock-free ring buffers for metrics
5. Lazy evaluation of expensive operations

Target: <5% overhead per H₀M protocol
"""

import time
import psutil
import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any, Deque
from dataclasses import dataclass, asdict
from datetime import datetime
from collections import deque
from threading import Lock, Thread
import queue

# Configuration
MONITORING_BASE = Path.home() / "DevAge" / "s23g" / "monitoring"
AUDIT_LOG = MONITORING_BASE / "audit_trail.jsonl"
METRICS_LOG = MONITORING_BASE / "agent_metrics.jsonl"

# Optimization settings
BATCH_SIZE = 50  # Batch writes for efficiency
SAMPLING_RATE = 0.1  # Sample 10% of tasks (reduces overhead 90%)
ASYNC_FLUSH_INTERVAL = 10  # Flush buffers every 10 seconds


@dataclass
class QuickMetrics:
    """Lightweight metrics for fast recording"""
    timestamp: float  # Unix timestamp (faster than ISO string)
    task_id: str
    latency_ms: float
    success: bool


class LowOverheadMonitor:
    """
    Optimized monitoring with <5% overhead

    Strategies:
    - Background thread for I/O operations
    - Ring buffers instead of immediate writes
    - Sampling for high-frequency events
    - Lazy metric calculation
    """

    def __init__(self, agent_name: str, sampling_rate: float = SAMPLING_RATE):
        self.agent_name = agent_name
        self.pid = psutil.Process().pid
        self.sampling_rate = sampling_rate

        # Fast in-memory counters (atomic-ish operations)
        self.total_tasks = 0
        self.successful_tasks = 0
        self.failed_tasks = 0

        # Ring buffers (lock-free reads, occasional writes)
        self._task_latencies = deque(maxlen=1000)
        self._task_results = deque(maxlen=1000)

        # Async write queue
        self._write_queue = queue.Queue(maxsize=1000)

        # Background writer thread
        self._running = True
        self._writer_thread = Thread(target=self._async_writer, daemon=True)
        self._writer_thread.start()

        # Last heartbeat
        self.last_heartbeat = time.time()

        # Start time
        self.start_time = time.time()

        MONITORING_BASE.mkdir(parents=True, exist_ok=True)

    def record_task_fast(self, task_id: str, latency_ms: float, success: bool):
        """
        Fast task recording with minimal overhead

        Optimizations:
        - No string formatting
        - No I/O operations
        - Simple counter increments
        - Ring buffer append (O(1))
        """
        # Update counters (fast)
        self.total_tasks += 1
        if success:
            self.successful_tasks += 1
        else:
            self.failed_tasks += 1

        # Append to ring buffer (fast)
        self._task_latencies.append(latency_ms)
        self._task_results.append(success)

        # Sample for detailed logging (reduces overhead)
        if self.total_tasks % int(1 / self.sampling_rate) == 0:
            metrics = QuickMetrics(
                timestamp=time.time(),
                task_id=task_id,
                latency_ms=latency_ms,
                success=success
            )
            # Queue for async write (non-blocking)
            try:
                self._write_queue.put_nowait(asdict(metrics))
            except queue.Full:
                pass  # Drop sample if queue full (prevents blocking)

    def heartbeat_fast(self):
        """Fast heartbeat update (just timestamp)"""
        self.last_heartbeat = time.time()

    def get_latency_p95_fast(self) -> float:
        """Fast P95 calculation (lazy evaluation)"""
        if not self._task_latencies:
            return 0.0
        sorted_latencies = sorted(self._task_latencies)
        idx = int(len(sorted_latencies) * 0.95)
        return sorted_latencies[idx] if idx < len(sorted_latencies) else sorted_latencies[-1]

    def get_error_rate_fast(self) -> float:
        """Fast error rate calculation"""
        if self.total_tasks == 0:
            return 0.0
        return self.failed_tasks / self.total_tasks

    def get_summary_fast(self) -> Dict[str, Any]:
        """Fast summary (no I/O)"""
        uptime = time.time() - self.start_time
        return {
            "agent_name": self.agent_name,
            "uptime_seconds": round(uptime, 1),
            "total_tasks": self.total_tasks,
            "successful_tasks": self.successful_tasks,
            "failed_tasks": self.failed_tasks,
            "error_rate": round(self.get_error_rate_fast(), 4),
            "latency_p95_ms": round(self.get_latency_p95_fast(), 2),
            "throughput_tps": round(self.total_tasks / uptime if uptime > 0 else 0, 2)
        }

    def export_prometheus_fast(self) -> str:
        """Fast Prometheus export"""
        summary = self.get_summary_fast()

        lines = [
            f'aican_uptime_seconds{{agent="{self.agent_name}"}} {summary["uptime_seconds"]}',
            f'aican_total_tasks{{agent="{self.agent_name}"}} {self.total_tasks}',
            f'aican_successful_tasks{{agent="{self.agent_name}"}} {self.successful_tasks}',
            f'aican_failed_tasks{{agent="{self.agent_name}"}} {self.failed_tasks}',
            f'aican_error_rate{{agent="{self.agent_name}"}} {summary["error_rate"]}',
            f'aican_latency_p95_ms{{agent="{self.agent_name}"}} {summary["latency_p95_ms"]}',
            f'aican_throughput_tps{{agent="{self.agent_name}"}} {summary["throughput_tps"]}',
        ]

        return "\n".join(lines) + "\n"

    def _async_writer(self):
        """Background thread for async I/O operations"""
        batch = []

        while self._running:
            try:
                # Collect batch
                while len(batch) < BATCH_SIZE:
                    try:
                        item = self._write_queue.get(timeout=ASYNC_FLUSH_INTERVAL)
                        batch.append(item)
                    except queue.Empty:
                        break

                # Flush batch if non-empty
                if batch:
                    self._flush_batch(batch)
                    batch = []

            except Exception as e:
                logging.error(f"Async writer error: {e}")

    def _flush_batch(self, batch: List[Dict]):
        """Flush batch of metrics to disk"""
        try:
            with open(METRICS_LOG, 'a') as f:
                for item in batch:
                    f.write(json.dumps(item) + '\n')
        except Exception as e:
            logging.error(f"Failed to flush batch: {e}")

    def shutdown(self):
        """Shutdown monitoring"""
        self._running = False
        self._writer_thread.join(timeout=5)


def create_optimized_monitor(agent_name: str, sampling_rate: float = SAMPLING_RATE) -> LowOverheadMonitor:
    """Create optimized monitor"""
    return LowOverheadMonitor(agent_name, sampling_rate=sampling_rate)


# ============================================================================
# Prometheus HTTP Server (same as before)
# ============================================================================

from http.server import HTTPServer, BaseHTTPRequestHandler

class OptimizedPrometheusHandler(BaseHTTPRequestHandler):
    """HTTP handler for Prometheus metrics"""
    monitor: Optional[LowOverheadMonitor] = None

    def do_GET(self):
        if self.path == '/metrics':
            self.send_response(200)
            self.send_header('Content-Type', 'text/plain; version=0.0.4')
            self.end_headers()

            if self.monitor:
                metrics = self.monitor.export_prometheus_fast()
                self.wfile.write(metrics.encode('utf-8'))
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        pass


def start_prometheus_endpoint_optimized(monitor: LowOverheadMonitor, port: int):
    """Start Prometheus endpoint"""
    OptimizedPrometheusHandler.monitor = monitor

    # Find available port
    original_port = port
    while True:
        try:
            server = HTTPServer(('0.0.0.0', port), OptimizedPrometheusHandler)
            break
        except OSError as e:
            if e.errno == 48:
                port += 1
                if port > original_port + 10:
                    raise
            else:
                raise

    print(f"[{monitor.agent_name}] Prometheus (optimized): http://localhost:{port}/metrics")

    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()

    return server


# ============================================================================
# Optimized wrapper for easy integration
# ============================================================================

class OptimizedMonitoredAgent:
    """Lightweight monitored agent with <5% overhead"""

    def __init__(self, agent_name: str, prometheus_port: Optional[int] = None,
                 sampling_rate: float = SAMPLING_RATE):
        self.monitor = create_optimized_monitor(agent_name, sampling_rate=sampling_rate)

        if prometheus_port:
            start_prometheus_endpoint_optimized(self.monitor, prometheus_port)

    def record_task(self, task_id: str, latency_ms: float, success: bool):
        """Record task (optimized)"""
        self.monitor.record_task_fast(task_id, latency_ms, success)

    def heartbeat(self):
        """Heartbeat (optimized)"""
        self.monitor.heartbeat_fast()

    def get_summary(self):
        """Get summary"""
        return self.monitor.get_summary_fast()


# ============================================================================
# Main
# ============================================================================

if __name__ == "__main__":
    import random

    print("Testing optimized monitoring...")
    monitor = create_optimized_monitor("test_agent_optimized", sampling_rate=0.1)

    # Simulate 1000 tasks
    for i in range(1000):
        latency = random.gauss(10, 2)
        success = random.random() > 0.05
        monitor.record_task_fast(f"task_{i}", latency, success)

        if i % 100 == 0:
            monitor.heartbeat_fast()

    print("\nSummary:")
    print(json.dumps(monitor.get_summary_fast(), indent=2))

    print("\nPrometheus metrics:")
    print(monitor.export_prometheus_fast())

    monitor.shutdown()
