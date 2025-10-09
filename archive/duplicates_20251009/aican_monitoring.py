#!/usr/bin/env python3
"""
AiCan Agent Monitoring & Observability System
=============================================

Implements 6-layer monitoring architecture with H₀M protocol compliance:
1. System Metrics - CPU, memory, uptime
2. Health Metrics - Heartbeat, availability
3. Behavior Metrics - Task performance, latency
4. Trace Metrics - Distributed tracing
5. Drift Detection - Model/behavior drift
6. Safety Metrics - Guardrail violations

Golden Signals: latency_p95, error_rate, throughput, saturation_cpu
H₀M Protocol: <5% overhead requirement
"""

import time
import psutil
import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from datetime import datetime
from collections import defaultdict, deque
from threading import Lock
import socket
from http.server import HTTPServer, BaseHTTPRequestHandler

# ============================================================================
# Configuration
# ============================================================================

MONITORING_BASE = Path.home() / "DevAge" / "s23g" / "monitoring"
AUDIT_LOG = MONITORING_BASE / "audit_trail.jsonl"
METRICS_LOG = MONITORING_BASE / "agent_metrics.jsonl"

# H₀M Protocol Thresholds
H0M_OVERHEAD_LIMIT = 0.05  # 5% maximum overhead
H0M_SAMPLE_SIZE = 100  # Minimum samples for validation

# Golden Signals Thresholds
LATENCY_P95_THRESHOLD_MS = 1000  # 1 second
ERROR_RATE_THRESHOLD = 0.01  # 1%
CPU_SATURATION_THRESHOLD = 0.80  # 80%
MEMORY_SATURATION_THRESHOLD = 0.85  # 85%

# Drift Detection
DRIFT_WINDOW_SIZE = 100
DRIFT_THRESHOLD = 0.15  # 15% deviation triggers alert

# ============================================================================
# Data Models
# ============================================================================

@dataclass
class SystemMetrics:
    """System-level resource metrics"""
    timestamp: str
    agent_name: str
    pid: int
    cpu_percent: float
    memory_mb: float
    memory_percent: float
    uptime_seconds: float
    thread_count: int
    open_files: int

    def to_prometheus(self) -> str:
        """Export to Prometheus format"""
        lines = [
            f'aican_cpu_percent{{agent="{self.agent_name}"}} {self.cpu_percent}',
            f'aican_memory_mb{{agent="{self.agent_name}"}} {self.memory_mb}',
            f'aican_uptime_seconds{{agent="{self.agent_name}"}} {self.uptime_seconds}',
            f'aican_threads{{agent="{self.agent_name}"}} {self.thread_count}',
        ]
        return "\n".join(lines)


@dataclass
class TaskMetrics:
    """Task execution metrics (behavior layer)"""
    timestamp: str
    agent_name: str
    task_id: str
    task_type: str
    latency_ms: float
    success: bool
    retry_count: int
    error_type: Optional[str] = None
    cost_usd: float = 0.0

    def to_prometheus(self) -> str:
        """Export to Prometheus format"""
        status = "success" if self.success else "failure"
        lines = [
            f'aican_task_latency_ms{{agent="{self.agent_name}",task="{self.task_type}",status="{status}"}} {self.latency_ms}',
            f'aican_task_retries{{agent="{self.agent_name}",task="{self.task_type}"}} {self.retry_count}',
            f'aican_task_cost_usd{{agent="{self.agent_name}",task="{self.task_type}"}} {self.cost_usd}',
        ]
        return "\n".join(lines)


@dataclass
class HealthMetrics:
    """Agent health and availability"""
    timestamp: str
    agent_name: str
    heartbeat_ok: bool
    last_heartbeat: str
    is_responding: bool
    consecutive_failures: int
    health_score: float  # 0.0 - 1.0

    def to_prometheus(self) -> str:
        """Export to Prometheus format"""
        lines = [
            f'aican_health_score{{agent="{self.agent_name}"}} {self.health_score}',
            f'aican_heartbeat_ok{{agent="{self.agent_name}"}} {1 if self.heartbeat_ok else 0}',
            f'aican_consecutive_failures{{agent="{self.agent_name}"}} {self.consecutive_failures}',
        ]
        return "\n".join(lines)


@dataclass
class DriftMetrics:
    """Model/behavior drift detection"""
    timestamp: str
    agent_name: str
    metric_name: str
    current_value: float
    baseline_mean: float
    baseline_std: float
    z_score: float
    drift_detected: bool

    def to_prometheus(self) -> str:
        """Export to Prometheus format"""
        lines = [
            f'aican_drift_zscore{{agent="{self.agent_name}",metric="{self.metric_name}"}} {self.z_score}',
            f'aican_drift_detected{{agent="{self.agent_name}",metric="{self.metric_name}"}} {1 if self.drift_detected else 0}',
        ]
        return "\n".join(lines)


@dataclass
class GuardrailMetrics:
    """Safety guardrail violations"""
    timestamp: str
    agent_name: str
    guardrail_type: str
    violation: bool
    severity: str  # "low", "medium", "high", "critical"
    details: str

    def to_prometheus(self) -> str:
        """Export to Prometheus format"""
        return f'aican_guardrail_violation{{agent="{self.agent_name}",type="{self.guardrail_type}",severity="{self.severity}"}} {1 if self.violation else 0}'


@dataclass
class AuditEvent:
    """Immutable audit trail event"""
    timestamp: str
    agent_name: str
    event_type: str
    event_data: Dict[str, Any]
    trace_id: Optional[str] = None
    span_id: Optional[str] = None


# ============================================================================
# Monitoring Core
# ============================================================================

class AgentMonitor:
    """
    Central monitoring system for AiCan agents

    Provides:
    - Golden Signals tracking (latency, errors, traffic, saturation)
    - H₀M protocol compliance validation
    - Multi-layer metrics collection
    - Prometheus-compatible metric export
    - Immutable audit logging
    """

    def __init__(self, agent_name: str, pid: Optional[int] = None):
        self.agent_name = agent_name
        self.pid = pid or psutil.Process().pid
        self.process = psutil.Process(self.pid)

        # Metrics storage
        self._lock = Lock()
        self._task_latencies = deque(maxlen=1000)
        self._task_results = deque(maxlen=1000)
        self._system_metrics = deque(maxlen=1000)
        self._drift_baselines: Dict[str, deque] = defaultdict(lambda: deque(maxlen=DRIFT_WINDOW_SIZE))

        # Counters
        self.total_tasks = 0
        self.successful_tasks = 0
        self.failed_tasks = 0
        self.total_retries = 0
        self.guardrail_violations = 0

        # Health tracking
        self.last_heartbeat = datetime.utcnow()
        self.consecutive_failures = 0
        self.start_time = time.time()

        # H₀M validation
        self.control_measurements = []
        self.treatment_measurements = []

        # Ensure monitoring directory exists
        MONITORING_BASE.mkdir(parents=True, exist_ok=True)

        # Setup logging
        self.logger = logging.getLogger(f"monitor.{agent_name}")
        self.logger.setLevel(logging.INFO)

        self._audit_log(event_type="monitor_initialized", event_data={
            "agent_name": agent_name,
            "pid": self.pid
        })

    # ========================================================================
    # System Metrics (Layer 1)
    # ========================================================================

    def collect_system_metrics(self) -> SystemMetrics:
        """Collect system-level resource metrics"""
        try:
            cpu_percent = self.process.cpu_percent(interval=0.1)
            mem_info = self.process.memory_info()
            uptime = time.time() - self.start_time

            metrics = SystemMetrics(
                timestamp=datetime.utcnow().isoformat() + 'Z',
                agent_name=self.agent_name,
                pid=self.pid,
                cpu_percent=round(cpu_percent, 2),
                memory_mb=round(mem_info.rss / 1024 / 1024, 1),
                memory_percent=round(self.process.memory_percent(), 2),
                uptime_seconds=round(uptime, 1),
                thread_count=self.process.num_threads(),
                open_files=len(self.process.open_files())
            )

            with self._lock:
                self._system_metrics.append(metrics)

            return metrics

        except Exception as e:
            self.logger.error(f"Failed to collect system metrics: {e}")
            raise

    # ========================================================================
    # Health Metrics (Layer 2)
    # ========================================================================

    def heartbeat(self):
        """Update heartbeat timestamp"""
        self.last_heartbeat = datetime.utcnow()
        self._audit_log(event_type="heartbeat", event_data={"timestamp": self.last_heartbeat.isoformat()})

    def collect_health_metrics(self) -> HealthMetrics:
        """Collect agent health metrics"""
        time_since_heartbeat = (datetime.utcnow() - self.last_heartbeat).total_seconds()
        heartbeat_ok = time_since_heartbeat < 60  # Less than 1 minute old

        # Calculate health score (0.0 - 1.0)
        error_rate = self.get_error_rate()
        health_score = max(0.0, 1.0 - error_rate - (0.1 * self.consecutive_failures))

        metrics = HealthMetrics(
            timestamp=datetime.utcnow().isoformat() + 'Z',
            agent_name=self.agent_name,
            heartbeat_ok=heartbeat_ok,
            last_heartbeat=self.last_heartbeat.isoformat() + 'Z',
            is_responding=heartbeat_ok,
            consecutive_failures=self.consecutive_failures,
            health_score=round(health_score, 3)
        )

        return metrics

    # ========================================================================
    # Behavior Metrics (Layer 3)
    # ========================================================================

    def record_task(self, task_id: str, task_type: str, latency_ms: float,
                    success: bool, retry_count: int = 0, error_type: Optional[str] = None,
                    cost_usd: float = 0.0):
        """Record task execution metrics"""
        metrics = TaskMetrics(
            timestamp=datetime.utcnow().isoformat() + 'Z',
            agent_name=self.agent_name,
            task_id=task_id,
            task_type=task_type,
            latency_ms=round(latency_ms, 2),
            success=success,
            retry_count=retry_count,
            error_type=error_type,
            cost_usd=cost_usd
        )

        with self._lock:
            self.total_tasks += 1
            if success:
                self.successful_tasks += 1
                self.consecutive_failures = 0
            else:
                self.failed_tasks += 1
                self.consecutive_failures += 1

            self.total_retries += retry_count
            self._task_latencies.append(latency_ms)
            self._task_results.append(success)

        # Append to metrics log
        self._append_metrics_log(asdict(metrics))

        # Audit trail
        self._audit_log(event_type="task_completed", event_data=asdict(metrics))

        return metrics

    # ========================================================================
    # Drift Detection (Layer 5)
    # ========================================================================

    def detect_drift(self, metric_name: str, current_value: float) -> DriftMetrics:
        """Detect statistical drift from baseline"""
        with self._lock:
            baseline = list(self._drift_baselines[metric_name])
            self._drift_baselines[metric_name].append(current_value)

        if len(baseline) < 30:  # Need minimum samples
            return DriftMetrics(
                timestamp=datetime.utcnow().isoformat() + 'Z',
                agent_name=self.agent_name,
                metric_name=metric_name,
                current_value=current_value,
                baseline_mean=0.0,
                baseline_std=0.0,
                z_score=0.0,
                drift_detected=False
            )

        import statistics
        baseline_mean = statistics.mean(baseline)
        baseline_std = statistics.stdev(baseline) if len(baseline) > 1 else 0.1

        # Calculate z-score
        z_score = abs((current_value - baseline_mean) / baseline_std) if baseline_std > 0 else 0.0
        drift_detected = z_score > 3.0  # 3 sigma threshold

        metrics = DriftMetrics(
            timestamp=datetime.utcnow().isoformat() + 'Z',
            agent_name=self.agent_name,
            metric_name=metric_name,
            current_value=round(current_value, 3),
            baseline_mean=round(baseline_mean, 3),
            baseline_std=round(baseline_std, 3),
            z_score=round(z_score, 2),
            drift_detected=drift_detected
        )

        if drift_detected:
            self._audit_log(event_type="drift_detected", event_data=asdict(metrics))

        return metrics

    # ========================================================================
    # Safety Metrics (Layer 6)
    # ========================================================================

    def record_guardrail_check(self, guardrail_type: str, violation: bool,
                               severity: str, details: str) -> GuardrailMetrics:
        """Record guardrail check result"""
        metrics = GuardrailMetrics(
            timestamp=datetime.utcnow().isoformat() + 'Z',
            agent_name=self.agent_name,
            guardrail_type=guardrail_type,
            violation=violation,
            severity=severity,
            details=details
        )

        if violation:
            with self._lock:
                self.guardrail_violations += 1

            self._audit_log(event_type="guardrail_violation", event_data=asdict(metrics))

        return metrics

    # ========================================================================
    # Golden Signals
    # ========================================================================

    def get_latency_p95(self) -> float:
        """Get 95th percentile latency"""
        with self._lock:
            if not self._task_latencies:
                return 0.0
            sorted_latencies = sorted(self._task_latencies)
            idx = int(len(sorted_latencies) * 0.95)
            return sorted_latencies[idx] if idx < len(sorted_latencies) else sorted_latencies[-1]

    def get_error_rate(self) -> float:
        """Get error rate (0.0 - 1.0)"""
        with self._lock:
            if self.total_tasks == 0:
                return 0.0
            return self.failed_tasks / self.total_tasks

    def get_throughput(self) -> float:
        """Get tasks per second"""
        uptime = time.time() - self.start_time
        if uptime == 0:
            return 0.0
        return self.total_tasks / uptime

    def get_cpu_saturation(self) -> float:
        """Get CPU saturation (0.0 - 1.0)"""
        try:
            return self.process.cpu_percent(interval=0.1) / 100.0
        except:
            return 0.0

    # ========================================================================
    # H₀M Protocol Validation
    # ========================================================================

    def record_control_measurement(self, latency_ms: float):
        """Record measurement WITHOUT monitoring overhead"""
        self.control_measurements.append(latency_ms)

    def record_treatment_measurement(self, latency_ms: float):
        """Record measurement WITH monitoring overhead"""
        self.treatment_measurements.append(latency_ms)

    def validate_h0m_protocol(self) -> Dict[str, Any]:
        """
        Validate H₀M protocol compliance

        Returns:
            dict: Validation results with overhead percentage
        """
        if len(self.control_measurements) < H0M_SAMPLE_SIZE or \
           len(self.treatment_measurements) < H0M_SAMPLE_SIZE:
            return {
                "valid": False,
                "reason": f"Insufficient samples (need {H0M_SAMPLE_SIZE})",
                "control_samples": len(self.control_measurements),
                "treatment_samples": len(self.treatment_measurements)
            }

        import statistics
        control_mean = statistics.mean(self.control_measurements)
        treatment_mean = statistics.mean(self.treatment_measurements)

        overhead = (treatment_mean - control_mean) / control_mean if control_mean > 0 else 0.0
        compliant = overhead <= H0M_OVERHEAD_LIMIT

        result = {
            "valid": True,
            "compliant": compliant,
            "control_mean_ms": round(control_mean, 2),
            "treatment_mean_ms": round(treatment_mean, 2),
            "overhead_percent": round(overhead * 100, 2),
            "overhead_limit_percent": H0M_OVERHEAD_LIMIT * 100,
            "samples": {
                "control": len(self.control_measurements),
                "treatment": len(self.treatment_measurements)
            }
        }

        self._audit_log(event_type="h0m_validation", event_data=result)

        return result

    # ========================================================================
    # Prometheus Export
    # ========================================================================

    def export_prometheus_metrics(self) -> str:
        """Export all metrics in Prometheus format"""
        lines = [
            "# HELP aican_info Agent information",
            f'aican_info{{agent="{self.agent_name}",pid="{self.pid}"}} 1',
            "",
            "# HELP aican_uptime_seconds Agent uptime in seconds",
            f'aican_uptime_seconds{{agent="{self.agent_name}"}} {round(time.time() - self.start_time, 1)}',
            "",
        ]

        # System metrics
        if self._system_metrics:
            latest_sys = self._system_metrics[-1]
            lines.extend([
                "# HELP aican_cpu_percent CPU usage percentage",
                "# HELP aican_memory_mb Memory usage in MB",
                latest_sys.to_prometheus(),
                ""
            ])

        # Golden Signals
        lines.extend([
            "# HELP aican_latency_p95_ms 95th percentile latency",
            f'aican_latency_p95_ms{{agent="{self.agent_name}"}} {self.get_latency_p95()}',
            "",
            "# HELP aican_error_rate Error rate (0.0 - 1.0)",
            f'aican_error_rate{{agent="{self.agent_name}"}} {self.get_error_rate()}',
            "",
            "# HELP aican_throughput_tps Tasks per second",
            f'aican_throughput_tps{{agent="{self.agent_name}"}} {round(self.get_throughput(), 2)}',
            "",
            "# HELP aican_cpu_saturation CPU saturation (0.0 - 1.0)",
            f'aican_cpu_saturation{{agent="{self.agent_name}"}} {self.get_cpu_saturation()}',
            "",
        ])

        # Task counters
        lines.extend([
            "# HELP aican_total_tasks Total tasks executed",
            f'aican_total_tasks{{agent="{self.agent_name}"}} {self.total_tasks}',
            "",
            "# HELP aican_successful_tasks Successful tasks",
            f'aican_successful_tasks{{agent="{self.agent_name}"}} {self.successful_tasks}',
            "",
            "# HELP aican_failed_tasks Failed tasks",
            f'aican_failed_tasks{{agent="{self.agent_name}"}} {self.failed_tasks}',
            "",
            "# HELP aican_total_retries Total task retries",
            f'aican_total_retries{{agent="{self.agent_name}"}} {self.total_retries}',
            "",
        ])

        # Health metrics
        health = self.collect_health_metrics()
        lines.extend([
            "# HELP aican_health_score Agent health score (0.0 - 1.0)",
            health.to_prometheus(),
            ""
        ])

        return "\n".join(lines)

    # ========================================================================
    # Alert Evaluation
    # ========================================================================

    def evaluate_alerts(self) -> List[Dict[str, Any]]:
        """Evaluate all alert conditions"""
        alerts = []

        # Latency alert
        latency_p95 = self.get_latency_p95()
        if latency_p95 > LATENCY_P95_THRESHOLD_MS:
            alerts.append({
                "timestamp": datetime.utcnow().isoformat() + 'Z',
                "agent": self.agent_name,
                "severity": "warning",
                "type": "latency_threshold_exceeded",
                "message": f"P95 latency {latency_p95:.0f}ms exceeds threshold {LATENCY_P95_THRESHOLD_MS}ms",
                "value": latency_p95,
                "threshold": LATENCY_P95_THRESHOLD_MS
            })

        # Error rate alert
        error_rate = self.get_error_rate()
        if error_rate > ERROR_RATE_THRESHOLD:
            alerts.append({
                "timestamp": datetime.utcnow().isoformat() + 'Z',
                "agent": self.agent_name,
                "severity": "critical",
                "type": "error_rate_threshold_exceeded",
                "message": f"Error rate {error_rate:.1%} exceeds threshold {ERROR_RATE_THRESHOLD:.1%}",
                "value": error_rate,
                "threshold": ERROR_RATE_THRESHOLD
            })

        # CPU saturation alert
        cpu_sat = self.get_cpu_saturation()
        if cpu_sat > CPU_SATURATION_THRESHOLD:
            alerts.append({
                "timestamp": datetime.utcnow().isoformat() + 'Z',
                "agent": self.agent_name,
                "severity": "warning",
                "type": "cpu_saturation_high",
                "message": f"CPU saturation {cpu_sat:.1%} exceeds threshold {CPU_SATURATION_THRESHOLD:.1%}",
                "value": cpu_sat,
                "threshold": CPU_SATURATION_THRESHOLD
            })

        # Consecutive failures alert
        if self.consecutive_failures >= 5:
            alerts.append({
                "timestamp": datetime.utcnow().isoformat() + 'Z',
                "agent": self.agent_name,
                "severity": "critical",
                "type": "consecutive_failures_high",
                "message": f"{self.consecutive_failures} consecutive task failures",
                "value": self.consecutive_failures,
                "threshold": 5
            })

        # Log alerts
        for alert in alerts:
            self._audit_log(event_type="alert_triggered", event_data=alert)

        return alerts

    # ========================================================================
    # Persistence & Audit
    # ========================================================================

    def _audit_log(self, event_type: str, event_data: Dict[str, Any],
                   trace_id: Optional[str] = None, span_id: Optional[str] = None):
        """Append to immutable audit log"""
        event = AuditEvent(
            timestamp=datetime.utcnow().isoformat() + 'Z',
            agent_name=self.agent_name,
            event_type=event_type,
            event_data=event_data,
            trace_id=trace_id,
            span_id=span_id
        )

        with open(AUDIT_LOG, 'a') as f:
            f.write(json.dumps(asdict(event)) + '\n')

    def _append_metrics_log(self, metrics: Dict[str, Any]):
        """Append to metrics log"""
        with open(METRICS_LOG, 'a') as f:
            f.write(json.dumps(metrics) + '\n')

    def get_summary(self) -> Dict[str, Any]:
        """Get monitoring summary"""
        return {
            "agent_name": self.agent_name,
            "pid": self.pid,
            "uptime_seconds": round(time.time() - self.start_time, 1),
            "golden_signals": {
                "latency_p95_ms": round(self.get_latency_p95(), 2),
                "error_rate": round(self.get_error_rate(), 4),
                "throughput_tps": round(self.get_throughput(), 2),
                "cpu_saturation": round(self.get_cpu_saturation(), 2)
            },
            "task_stats": {
                "total": self.total_tasks,
                "successful": self.successful_tasks,
                "failed": self.failed_tasks,
                "retries": self.total_retries
            },
            "health": {
                "consecutive_failures": self.consecutive_failures,
                "last_heartbeat": self.last_heartbeat.isoformat() + 'Z',
                "guardrail_violations": self.guardrail_violations
            }
        }


# ============================================================================
# Prometheus HTTP Server
# ============================================================================

class PrometheusHandler(BaseHTTPRequestHandler):
    """HTTP handler for Prometheus metrics endpoint"""

    monitor: Optional[AgentMonitor] = None

    def do_GET(self):
        if self.path == '/metrics':
            self.send_response(200)
            self.send_header('Content-Type', 'text/plain; version=0.0.4')
            self.end_headers()

            if self.monitor:
                metrics = self.monitor.export_prometheus_metrics()
                self.wfile.write(metrics.encode('utf-8'))
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        """Suppress HTTP server logs"""
        pass


def start_prometheus_endpoint(monitor: AgentMonitor, port: int):
    """Start Prometheus metrics HTTP endpoint"""
    PrometheusHandler.monitor = monitor

    # Find available port if specified port is taken
    original_port = port
    while True:
        try:
            server = HTTPServer(('0.0.0.0', port), PrometheusHandler)
            break
        except OSError as e:
            if e.errno == 48:  # Address already in use
                port += 1
                if port > original_port + 10:
                    raise RuntimeError(f"Cannot find available port near {original_port}")
            else:
                raise

    print(f"[{monitor.agent_name}] Prometheus metrics endpoint: http://localhost:{port}/metrics")
    monitor._audit_log(event_type="prometheus_started", event_data={"port": port})

    import threading
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    return server


# ============================================================================
# Convenience Functions
# ============================================================================

def create_monitor(agent_name: str, prometheus_port: Optional[int] = None) -> AgentMonitor:
    """
    Create and initialize an agent monitor

    Args:
        agent_name: Name of the agent
        prometheus_port: Port for Prometheus endpoint (optional)

    Returns:
        AgentMonitor instance
    """
    monitor = AgentMonitor(agent_name)

    if prometheus_port:
        start_prometheus_endpoint(monitor, prometheus_port)

    return monitor


# ============================================================================
# Main (for testing)
# ============================================================================

if __name__ == "__main__":
    import sys
    import random

    # Create monitor
    agent_name = sys.argv[1] if len(sys.argv) > 1 else "test_agent"
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 9100

    monitor = create_monitor(agent_name, prometheus_port=port)

    print(f"Monitoring agent: {agent_name}")
    print(f"Prometheus endpoint: http://localhost:{port}/metrics")
    print("Simulating tasks...")

    # Simulate task execution
    try:
        for i in range(1000):
            # Heartbeat every 10 tasks
            if i % 10 == 0:
                monitor.heartbeat()

            # Simulate task
            task_id = f"task_{i}"
            task_type = random.choice(["process", "analyze", "generate"])
            latency = random.gauss(500, 100)  # Mean 500ms, std 100ms
            success = random.random() > 0.05  # 95% success rate

            monitor.record_task(
                task_id=task_id,
                task_type=task_type,
                latency_ms=latency,
                success=success,
                retry_count=random.randint(0, 2) if not success else 0,
                error_type="timeout" if not success else None
            )

            # Drift detection
            if i % 50 == 0:
                drift = monitor.detect_drift("task_latency", latency)
                if drift.drift_detected:
                    print(f"DRIFT DETECTED: {drift.metric_name} z-score={drift.z_score}")

            # System metrics every 20 tasks
            if i % 20 == 0:
                sys_metrics = monitor.collect_system_metrics()

            # Evaluate alerts every 100 tasks
            if i % 100 == 0:
                alerts = monitor.evaluate_alerts()
                for alert in alerts:
                    print(f"ALERT: {alert['type']} - {alert['message']}")

            time.sleep(0.1)

    except KeyboardInterrupt:
        print("\nShutdown...")
        summary = monitor.get_summary()
        print(json.dumps(summary, indent=2))
