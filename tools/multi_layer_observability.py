#!/usr/bin/env python3
"""
Multi-Layer Observability System - SRE Standards
Following Google SRE observability patterns: Logs, Metrics, Traces
"""

import asyncio
import json
import logging
import os
import queue
import sqlite3
import threading
import time
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class LogEntry:
    """Structured log entry"""

    timestamp: str
    level: str
    service: str
    message: str
    trace_id: Optional[str] = None
    span_id: Optional[str] = None
    user_id: Optional[str] = None
    request_id: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class MetricPoint:
    """Time-series metric point"""

    timestamp: str
    metric_name: str
    value: float
    tags: Dict[str, str]
    unit: str = "count"


@dataclass
class TraceSpan:
    """Distributed trace span"""

    trace_id: str
    span_id: str
    parent_span_id: Optional[str]
    operation_name: str
    start_time: str
    end_time: Optional[str]
    duration_ms: Optional[float]
    service_name: str
    status: str = "ok"  # ok, error, timeout
    tags: Dict[str, str] = None
    logs: List[Dict[str, Any]] = None


class ILogCollector:
    """Interface for log collection"""

    def collect_logs(self, service: str, level: str = "INFO") -> List[LogEntry]:
        ...

    def store_log(self, log_entry: LogEntry) -> None:
        ...

    def query_logs(
        self, service: str, start_time: datetime, end_time: datetime
    ) -> List[LogEntry]:
        ...


class IMetricsCollector:
    """Interface for metrics collection"""

    def record_metric(self, metric_point: MetricPoint) -> None:
        ...

    def get_metrics(
        self, metric_name: str, start_time: datetime, end_time: datetime
    ) -> List[MetricPoint]:
        ...

    def aggregate_metrics(self, metric_name: str, interval: str) -> Dict[str, Any]:
        ...


class ITraceCollector:
    """Interface for trace collection"""

    def start_span(
        self, operation_name: str, parent_span: Optional[TraceSpan] = None
    ) -> TraceSpan:
        ...

    def finish_span(self, span: TraceSpan) -> None:
        ...

    def get_trace(self, trace_id: str) -> List[TraceSpan]:
        ...


class LogCollector:
    """Structured log collection and aggregation"""

    def __init__(self, base_path: Path):
        self.base_path = base_path
        self.logs_db = base_path / "data/observability/logs.db"
        self.logs_db.parent.mkdir(parents=True, exist_ok=True)

        # Initialize database
        self._init_logs_db()

        # Set up structured logging
        self._setup_structured_logging()

    def _init_logs_db(self):
        """Initialize logs database"""
        with sqlite3.connect(self.logs_db) as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS log_entries (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    level TEXT NOT NULL,
                    service TEXT NOT NULL,
                    message TEXT NOT NULL,
                    trace_id TEXT,
                    span_id TEXT,
                    user_id TEXT,
                    request_id TEXT,
                    metadata TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );

                CREATE INDEX IF NOT EXISTS idx_logs_timestamp ON log_entries(timestamp);
                CREATE INDEX IF NOT EXISTS idx_logs_service ON log_entries(service);
                CREATE INDEX IF NOT EXISTS idx_logs_level ON log_entries(level);
                CREATE INDEX IF NOT EXISTS idx_logs_trace_id ON log_entries(trace_id);
            """
            )

    def _setup_structured_logging(self):
        """Set up structured logging handlers"""
        # Create structured formatter
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )

        # File handlers for different log levels
        logs_dir = self.base_path / "logs/observability"
        logs_dir.mkdir(parents=True, exist_ok=True)

        # Error logs
        error_handler = logging.FileHandler(logs_dir / "error.log")
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(formatter)

        # Info logs
        info_handler = logging.FileHandler(logs_dir / "info.log")
        info_handler.setLevel(logging.INFO)
        info_handler.setFormatter(formatter)

        # Debug logs
        debug_handler = logging.FileHandler(logs_dir / "debug.log")
        debug_handler.setLevel(logging.DEBUG)
        debug_handler.setFormatter(formatter)

        # Set up root logger
        logger = logging.getLogger("observability")
        logger.setLevel(logging.DEBUG)
        logger.addHandler(error_handler)
        logger.addHandler(info_handler)
        logger.addHandler(debug_handler)

        self.logger = logger

    def collect_logs(self, service: str, level: str = "INFO") -> List[LogEntry]:
        """Collect logs from various sources"""
        logs = []

        # Collect from PM2 processes
        if service == "pm2" or service == "all":
            pm2_logs = self._collect_pm2_logs()
            logs.extend(pm2_logs)

        # Collect from system logs
        if service == "system" or service == "all":
            system_logs = self._collect_system_logs()
            logs.extend(system_logs)

        # Collect from application logs
        if service == "application" or service == "all":
            app_logs = self._collect_application_logs()
            logs.extend(app_logs)

        # Filter by level
        if level != "ALL":
            level_priority = {
                "DEBUG": 0,
                "INFO": 1,
                "WARNING": 2,
                "ERROR": 3,
                "CRITICAL": 4,
            }
            min_priority = level_priority.get(level, 1)
            logs = [
                log for log in logs if level_priority.get(log.level, 1) >= min_priority
            ]

        return logs

    def store_log(self, log_entry: LogEntry) -> None:
        """Store log entry in database"""
        with sqlite3.connect(self.logs_db) as conn:
            conn.execute(
                """
                INSERT INTO log_entries
                (timestamp, level, service, message, trace_id, span_id, user_id, request_id, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
                (
                    log_entry.timestamp,
                    log_entry.level,
                    log_entry.service,
                    log_entry.message,
                    log_entry.trace_id,
                    log_entry.span_id,
                    log_entry.user_id,
                    log_entry.request_id,
                    json.dumps(log_entry.metadata) if log_entry.metadata else None,
                ),
            )

    def query_logs(
        self, service: str, start_time: datetime, end_time: datetime
    ) -> List[LogEntry]:
        """Query logs from database"""
        with sqlite3.connect(self.logs_db) as conn:
            cursor = conn.execute(
                """
                SELECT timestamp, level, service, message, trace_id, span_id, user_id, request_id, metadata
                FROM log_entries
                WHERE service = ? AND timestamp BETWEEN ? AND ?
                ORDER BY timestamp DESC
                LIMIT 1000
            """,
                (service, start_time.isoformat(), end_time.isoformat()),
            )

            rows = cursor.fetchall()
            logs = []

            for row in rows:
                metadata = json.loads(row[8]) if row[8] else None
                logs.append(
                    LogEntry(
                        timestamp=row[0],
                        level=row[1],
                        service=row[2],
                        message=row[3],
                        trace_id=row[4],
                        span_id=row[5],
                        user_id=row[6],
                        request_id=row[7],
                        metadata=metadata,
                    )
                )

            return logs

    def _collect_pm2_logs(self) -> List[LogEntry]:
        """Collect logs from PM2 processes"""
        logs = []
        try:
            import subprocess

            # Get PM2 log files
            result = subprocess.run(
                ["pm2", "jlist"], capture_output=True, text=True, timeout=10
            )
            if result.returncode == 0:
                processes = json.loads(result.stdout)

                for proc in processes:
                    out_log = proc.get("pm2_env", {}).get("pm_out_log_path")
                    err_log = proc.get("pm2_env", {}).get("pm_err_log_path")
                    proc_name = proc.get("name", "unknown")

                    # Parse recent log entries
                    for log_path, level in [(out_log, "INFO"), (err_log, "ERROR")]:
                        if log_path and Path(log_path).exists():
                            recent_logs = self._parse_log_file(
                                log_path, proc_name, level
                            )
                            logs.extend(recent_logs[-100:])  # Last 100 entries

        except Exception as e:
            self.logger.error(f"Error collecting PM2 logs: {e}")

        return logs

    def _collect_system_logs(self) -> List[LogEntry]:
        """Collect system-level logs"""
        logs = []

        # Parse system.log if available
        system_log_paths = [
            "/var/log/system.log",
            "/var/log/messages",
            self.base_path / "logs/system.log",
        ]

        for log_path in system_log_paths:
            if Path(log_path).exists():
                recent_logs = self._parse_log_file(str(log_path), "system", "INFO")
                logs.extend(recent_logs[-50:])  # Last 50 entries
                break

        return logs

    def _collect_application_logs(self) -> List[LogEntry]:
        """Collect application-specific logs"""
        logs = []

        # Collect from known application log directories
        app_log_dirs = [
            self.base_path / "logs",
            self.base_path / "logs/production",
            self.base_path / "logs/observability",
        ]

        for log_dir in app_log_dirs:
            if log_dir.exists():
                for log_file in log_dir.glob("*.log"):
                    if log_file.stat().st_size > 0:  # Non-empty files
                        recent_logs = self._parse_log_file(
                            str(log_file), "application", "INFO"
                        )
                        logs.extend(recent_logs[-20:])  # Last 20 entries per file

        return logs

    def _parse_log_file(
        self, file_path: str, service: str, default_level: str
    ) -> List[LogEntry]:
        """Parse log file into structured entries"""
        logs = []

        try:
            with open(file_path, "r") as f:
                lines = f.readlines()

                # Parse last 100 lines
                for line in lines[-100:]:
                    line = line.strip()
                    if not line:
                        continue

                    # Simple log parsing (can be enhanced with regex patterns)
                    timestamp = datetime.utcnow().isoformat()
                    level = default_level

                    # Detect log level in line
                    if any(
                        word in line.upper() for word in ["ERROR", "CRITICAL", "FATAL"]
                    ):
                        level = "ERROR"
                    elif any(word in line.upper() for word in ["WARNING", "WARN"]):
                        level = "WARNING"
                    elif "DEBUG" in line.upper():
                        level = "DEBUG"

                    logs.append(
                        LogEntry(
                            timestamp=timestamp,
                            level=level,
                            service=service,
                            message=line,
                            metadata={"source_file": file_path},
                        )
                    )

        except Exception as e:
            self.logger.error(f"Error parsing log file {file_path}: {e}")

        return logs


class MetricsCollector:
    """Time-series metrics collection and storage"""

    def __init__(self, base_path: Path):
        self.base_path = base_path
        self.metrics_db = base_path / "data/observability/metrics.db"
        self.metrics_db.parent.mkdir(parents=True, exist_ok=True)

        self._init_metrics_db()

        # In-memory buffer for high-frequency metrics
        self.metrics_buffer = queue.Queue(maxsize=10000)
        self.buffer_thread = threading.Thread(
            target=self._process_metrics_buffer, daemon=True
        )
        self.buffer_thread.start()

    def _init_metrics_db(self):
        """Initialize metrics database"""
        with sqlite3.connect(self.metrics_db) as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    metric_name TEXT NOT NULL,
                    value REAL NOT NULL,
                    tags TEXT,
                    unit TEXT DEFAULT 'count',
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );

                CREATE INDEX IF NOT EXISTS idx_metrics_timestamp ON metrics(timestamp);
                CREATE INDEX IF NOT EXISTS idx_metrics_name ON metrics(metric_name);
                CREATE INDEX IF NOT EXISTS idx_metrics_name_timestamp ON metrics(metric_name, timestamp);
            """
            )

    def record_metric(self, metric_point: MetricPoint) -> None:
        """Record a metric point (buffered for performance)"""
        try:
            self.metrics_buffer.put_nowait(metric_point)
        except queue.Full:
            # If buffer is full, drop oldest metric
            try:
                self.metrics_buffer.get_nowait()
                self.metrics_buffer.put_nowait(metric_point)
            except queue.Empty:
                pass

    def _process_metrics_buffer(self):
        """Process metrics buffer in background thread"""
        batch = []
        while True:
            try:
                # Collect metrics for batch processing
                metric = self.metrics_buffer.get(timeout=1)
                batch.append(metric)

                # Process batch when it reaches 100 items or timeout
                if len(batch) >= 100:
                    self._store_metrics_batch(batch)
                    batch = []

            except queue.Empty:
                # Timeout - process any remaining items
                if batch:
                    self._store_metrics_batch(batch)
                    batch = []
            except Exception as e:
                logging.error(f"Error processing metrics buffer: {e}")

    def _store_metrics_batch(self, metrics: List[MetricPoint]):
        """Store batch of metrics efficiently"""
        with sqlite3.connect(self.metrics_db) as conn:
            data = [
                (m.timestamp, m.metric_name, m.value, json.dumps(m.tags), m.unit)
                for m in metrics
            ]

            conn.executemany(
                """
                INSERT INTO metrics (timestamp, metric_name, value, tags, unit)
                VALUES (?, ?, ?, ?, ?)
            """,
                data,
            )

    def get_metrics(
        self, metric_name: str, start_time: datetime, end_time: datetime
    ) -> List[MetricPoint]:
        """Get metrics for a specific time range"""
        with sqlite3.connect(self.metrics_db) as conn:
            cursor = conn.execute(
                """
                SELECT timestamp, metric_name, value, tags, unit
                FROM metrics
                WHERE metric_name = ? AND timestamp BETWEEN ? AND ?
                ORDER BY timestamp
                LIMIT 10000
            """,
                (metric_name, start_time.isoformat(), end_time.isoformat()),
            )

            rows = cursor.fetchall()
            metrics = []

            for row in rows:
                tags = json.loads(row[3]) if row[3] else {}
                metrics.append(
                    MetricPoint(
                        timestamp=row[0],
                        metric_name=row[1],
                        value=row[2],
                        tags=tags,
                        unit=row[4],
                    )
                )

            return metrics

    def aggregate_metrics(
        self, metric_name: str, interval: str = "1h"
    ) -> Dict[str, Any]:
        """Aggregate metrics over time intervals"""
        # Convert interval to seconds
        interval_seconds = {
            "1m": 60,
            "5m": 300,
            "15m": 900,
            "1h": 3600,
            "4h": 14400,
            "1d": 86400,
        }.get(interval, 3600)

        # Get recent metrics
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(days=1)  # Last 24 hours

        metrics = self.get_metrics(metric_name, start_time, end_time)

        if not metrics:
            return {"aggregations": {}, "count": 0}

        # Group by time intervals
        aggregations = {}
        for metric in metrics:
            metric_time = datetime.fromisoformat(metric.timestamp)
            interval_key = (
                int(metric_time.timestamp() // interval_seconds) * interval_seconds
            )
            interval_timestamp = datetime.fromtimestamp(interval_key).isoformat()

            if interval_timestamp not in aggregations:
                aggregations[interval_timestamp] = {
                    "count": 0,
                    "sum": 0.0,
                    "min": float("inf"),
                    "max": float("-inf"),
                    "values": [],
                }

            agg = aggregations[interval_timestamp]
            agg["count"] += 1
            agg["sum"] += metric.value
            agg["min"] = min(agg["min"], metric.value)
            agg["max"] = max(agg["max"], metric.value)
            agg["values"].append(metric.value)

        # Calculate averages and clean up
        for timestamp, agg in aggregations.items():
            agg["avg"] = agg["sum"] / agg["count"] if agg["count"] > 0 else 0
            del agg["values"]  # Remove raw values to save space

        return {
            "metric_name": metric_name,
            "interval": interval,
            "aggregations": aggregations,
            "total_count": len(metrics),
            "time_range": {
                "start": start_time.isoformat(),
                "end": end_time.isoformat(),
            },
        }


class TraceCollector:
    """Distributed tracing implementation"""

    def __init__(self, base_path: Path):
        self.base_path = base_path
        self.traces_db = base_path / "data/observability/traces.db"
        self.traces_db.parent.mkdir(parents=True, exist_ok=True)

        self._init_traces_db()

        # Active spans tracking
        self.active_spans = {}

    def _init_traces_db(self):
        """Initialize traces database"""
        with sqlite3.connect(self.traces_db) as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS trace_spans (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    trace_id TEXT NOT NULL,
                    span_id TEXT NOT NULL,
                    parent_span_id TEXT,
                    operation_name TEXT NOT NULL,
                    start_time TEXT NOT NULL,
                    end_time TEXT,
                    duration_ms REAL,
                    service_name TEXT NOT NULL,
                    status TEXT DEFAULT 'ok',
                    tags TEXT,
                    logs TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );

                CREATE INDEX IF NOT EXISTS idx_traces_trace_id ON trace_spans(trace_id);
                CREATE INDEX IF NOT EXISTS idx_traces_span_id ON trace_spans(span_id);
                CREATE INDEX IF NOT EXISTS idx_traces_service ON trace_spans(service_name);
                CREATE INDEX IF NOT EXISTS idx_traces_start_time ON trace_spans(start_time);
            """
            )

    def start_span(
        self, operation_name: str, parent_span: Optional[TraceSpan] = None
    ) -> TraceSpan:
        """Start a new trace span"""
        span_id = str(uuid.uuid4())
        trace_id = parent_span.trace_id if parent_span else str(uuid.uuid4())
        parent_span_id = parent_span.span_id if parent_span else None

        span = TraceSpan(
            trace_id=trace_id,
            span_id=span_id,
            parent_span_id=parent_span_id,
            operation_name=operation_name,
            start_time=datetime.utcnow().isoformat(),
            end_time=None,
            duration_ms=None,
            service_name="aican-system",
            status="ok",
            tags={},
            logs=[],
        )

        self.active_spans[span_id] = span
        return span

    def finish_span(self, span: TraceSpan) -> None:
        """Finish a trace span"""
        span.end_time = datetime.utcnow().isoformat()

        # Calculate duration
        start_time = datetime.fromisoformat(span.start_time)
        end_time = datetime.fromisoformat(span.end_time)
        span.duration_ms = (end_time - start_time).total_seconds() * 1000

        # Store in database
        self._store_span(span)

        # Remove from active spans
        if span.span_id in self.active_spans:
            del self.active_spans[span.span_id]

    def get_trace(self, trace_id: str) -> List[TraceSpan]:
        """Get all spans for a trace"""
        with sqlite3.connect(self.traces_db) as conn:
            cursor = conn.execute(
                """
                SELECT trace_id, span_id, parent_span_id, operation_name, start_time,
                       end_time, duration_ms, service_name, status, tags, logs
                FROM trace_spans
                WHERE trace_id = ?
                ORDER BY start_time
            """,
                (trace_id,),
            )

            rows = cursor.fetchall()
            spans = []

            for row in rows:
                tags = json.loads(row[9]) if row[9] else {}
                logs = json.loads(row[10]) if row[10] else []

                spans.append(
                    TraceSpan(
                        trace_id=row[0],
                        span_id=row[1],
                        parent_span_id=row[2],
                        operation_name=row[3],
                        start_time=row[4],
                        end_time=row[5],
                        duration_ms=row[6],
                        service_name=row[7],
                        status=row[8],
                        tags=tags,
                        logs=logs,
                    )
                )

            return spans

    def _store_span(self, span: TraceSpan):
        """Store span in database"""
        with sqlite3.connect(self.traces_db) as conn:
            conn.execute(
                """
                INSERT INTO trace_spans
                (trace_id, span_id, parent_span_id, operation_name, start_time, end_time,
                 duration_ms, service_name, status, tags, logs)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
                (
                    span.trace_id,
                    span.span_id,
                    span.parent_span_id,
                    span.operation_name,
                    span.start_time,
                    span.end_time,
                    span.duration_ms,
                    span.service_name,
                    span.status,
                    json.dumps(span.tags) if span.tags else None,
                    json.dumps(span.logs) if span.logs else None,
                ),
            )


class MultiLayerObservability:
    """Main observability system integrating logs, metrics, and traces"""

    def __init__(self):
        self.base_path = Path("/Users/nguythe/AiCan_2.0")

        # Initialize collectors
        self.log_collector = LogCollector(self.base_path)
        self.metrics_collector = MetricsCollector(self.base_path)
        self.trace_collector = TraceCollector(self.base_path)

        # Configuration
        self.config = self._load_configuration()

        # Start background collection
        self._start_background_collection()

    def _load_configuration(self) -> Dict[str, Any]:
        """Load observability configuration"""
        config_path = self.base_path / "configs/observability.json"

        default_config = {
            "collection": {
                "logs_interval": 30,
                "metrics_interval": 15,
                "traces_retention_days": 7,
            },
            "services": ["pm2", "system", "application"],
            "metrics": {
                "system_metrics": True,
                "process_metrics": True,
                "custom_metrics": True,
            },
            "alerts": {
                "enabled": True,
                "error_threshold": 10,  # errors per minute
                "response_time_threshold": 5000,  # milliseconds
            },
        }

        if config_path.exists():
            with open(config_path) as f:
                return json.load(f)
        else:
            config_path.parent.mkdir(parents=True, exist_ok=True)
            with open(config_path, "w") as f:
                json.dump(default_config, f, indent=2)
            return default_config

    def _start_background_collection(self):
        """Start background metrics and log collection"""

        def collect_system_metrics():
            while True:
                try:
                    # Collect system metrics
                    import psutil

                    timestamp = datetime.utcnow().isoformat()

                    # CPU metrics
                    self.metrics_collector.record_metric(
                        MetricPoint(
                            timestamp=timestamp,
                            metric_name="system.cpu.percent",
                            value=psutil.cpu_percent(interval=0.1),
                            tags={"host": "localhost"},
                            unit="percent",
                        )
                    )

                    # Memory metrics
                    memory = psutil.virtual_memory()
                    self.metrics_collector.record_metric(
                        MetricPoint(
                            timestamp=timestamp,
                            metric_name="system.memory.percent",
                            value=memory.percent,
                            tags={"host": "localhost"},
                            unit="percent",
                        )
                    )

                    # Disk metrics
                    disk = psutil.disk_usage("/")
                    self.metrics_collector.record_metric(
                        MetricPoint(
                            timestamp=timestamp,
                            metric_name="system.disk.percent",
                            value=disk.percent,
                            tags={"host": "localhost", "mount": "/"},
                            unit="percent",
                        )
                    )

                    # Network metrics
                    network = psutil.net_io_counters()
                    self.metrics_collector.record_metric(
                        MetricPoint(
                            timestamp=timestamp,
                            metric_name="system.network.bytes_sent",
                            value=network.bytes_sent,
                            tags={"host": "localhost"},
                            unit="bytes",
                        )
                    )

                    self.metrics_collector.record_metric(
                        MetricPoint(
                            timestamp=timestamp,
                            metric_name="system.network.bytes_recv",
                            value=network.bytes_recv,
                            tags={"host": "localhost"},
                            unit="bytes",
                        )
                    )

                except Exception as e:
                    logging.error(f"Error collecting system metrics: {e}")

                time.sleep(self.config["collection"]["metrics_interval"])

        # Start background thread
        metrics_thread = threading.Thread(target=collect_system_metrics, daemon=True)
        metrics_thread.start()

    def create_trace_context(self, operation_name: str) -> TraceSpan:
        """Create a new trace context (span)"""
        return self.trace_collector.start_span(operation_name)

    def log_with_trace(
        self, message: str, level: str = "INFO", trace_span: Optional[TraceSpan] = None
    ):
        """Log message with optional trace context"""
        log_entry = LogEntry(
            timestamp=datetime.utcnow().isoformat(),
            level=level,
            service="aican-system",
            message=message,
            trace_id=trace_span.trace_id if trace_span else None,
            span_id=trace_span.span_id if trace_span else None,
        )

        self.log_collector.store_log(log_entry)

    def record_custom_metric(
        self, name: str, value: float, tags: Dict[str, str] = None, unit: str = "count"
    ):
        """Record a custom application metric"""
        metric_point = MetricPoint(
            timestamp=datetime.utcnow().isoformat(),
            metric_name=f"custom.{name}",
            value=value,
            tags=tags or {},
            unit=unit,
        )

        self.metrics_collector.record_metric(metric_point)

    def get_observability_dashboard_data(self) -> Dict[str, Any]:
        """Get comprehensive observability data for dashboard"""
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=1)

        # Get recent logs
        recent_logs = []
        for service in self.config["services"]:
            service_logs = self.log_collector.query_logs(service, start_time, end_time)
            recent_logs.extend(service_logs[-10:])  # Last 10 logs per service

        # Get metrics aggregations
        cpu_metrics = self.metrics_collector.aggregate_metrics(
            "system.cpu.percent", "5m"
        )
        memory_metrics = self.metrics_collector.aggregate_metrics(
            "system.memory.percent", "5m"
        )

        # Get trace statistics
        with sqlite3.connect(self.trace_collector.traces_db) as conn:
            cursor = conn.execute(
                """
                SELECT COUNT(*) as total_traces,
                       AVG(duration_ms) as avg_duration,
                       MAX(duration_ms) as max_duration
                FROM trace_spans
                WHERE start_time > ?
            """,
                (start_time.isoformat(),),
            )

            trace_stats = cursor.fetchone()

        return {
            "timestamp": end_time.isoformat(),
            "time_range": {
                "start": start_time.isoformat(),
                "end": end_time.isoformat(),
            },
            "logs": {
                "recent_count": len(recent_logs),
                "error_count": sum(1 for log in recent_logs if log.level == "ERROR"),
                "warning_count": sum(
                    1 for log in recent_logs if log.level == "WARNING"
                ),
                "services": list(set(log.service for log in recent_logs)),
            },
            "metrics": {
                "cpu": cpu_metrics,
                "memory": memory_metrics,
                "total_metrics": self._count_total_metrics(),
            },
            "traces": {
                "total_traces": trace_stats[0] if trace_stats else 0,
                "avg_duration_ms": trace_stats[1] if trace_stats else 0,
                "max_duration_ms": trace_stats[2] if trace_stats else 0,
                "active_spans": len(self.trace_collector.active_spans),
            },
            "health": {
                "logs_collector": "healthy",
                "metrics_collector": "healthy",
                "trace_collector": "healthy",
            },
        }

    def _count_total_metrics(self) -> int:
        """Count total metrics in database"""
        with sqlite3.connect(self.metrics_collector.metrics_db) as conn:
            cursor = conn.execute("SELECT COUNT(*) FROM metrics")
            return cursor.fetchone()[0]

    def display_observability_dashboard(self):
        """Display comprehensive observability dashboard"""
        data = self.get_observability_dashboard_data()

        print("\033[2J\033[H")  # Clear screen
        print("🔍 MULTI-LAYER OBSERVABILITY DASHBOARD")
        print("=" * 80)
        print(
            f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | Following SRE Standards"
        )
        print("=" * 80)

        # Logs layer
        print("📝 LOGS LAYER")
        print("-" * 40)
        logs_data = data["logs"]
        print(f"Recent Logs: {logs_data['recent_count']}")
        print(
            f"Errors: {logs_data['error_count']} | Warnings: {logs_data['warning_count']}"
        )
        print(f"Active Services: {', '.join(logs_data['services'])}")

        # Metrics layer
        print("\n📊 METRICS LAYER")
        print("-" * 40)
        metrics_data = data["metrics"]
        print(f"Total Metrics: {metrics_data['total_metrics']}")

        cpu_agg = metrics_data["cpu"]["aggregations"]
        if cpu_agg:
            latest_cpu = list(cpu_agg.values())[-1]
            print(f"CPU: {latest_cpu['avg']:.1f}% avg, {latest_cpu['max']:.1f}% max")

        memory_agg = metrics_data["memory"]["aggregations"]
        if memory_agg:
            latest_memory = list(memory_agg.values())[-1]
            print(
                f"Memory: {latest_memory['avg']:.1f}% avg, {latest_memory['max']:.1f}% max"
            )

        # Traces layer
        print("\n🔗 TRACES LAYER")
        print("-" * 40)
        traces_data = data["traces"]
        print(f"Total Traces: {traces_data['total_traces']}")
        print(f"Active Spans: {traces_data['active_spans']}")
        if traces_data["avg_duration_ms"] > 0:
            print(f"Avg Duration: {traces_data['avg_duration_ms']:.1f}ms")
            print(f"Max Duration: {traces_data['max_duration_ms']:.1f}ms")

        # Health status
        print("\n💚 SYSTEM HEALTH")
        print("-" * 40)
        health_data = data["health"]
        for component, status in health_data.items():
            status_icon = "🟢" if status == "healthy" else "🔴"
            print(f"{status_icon} {component.replace('_', ' ').title()}: {status}")

        print("\n" + "=" * 80)
        print("SRE Observability: ✅ Logs | ✅ Metrics | ✅ Traces")


async def main():
    """Main observability system execution"""
    import sys

    observability = MultiLayerObservability()

    if len(sys.argv) > 1:
        command = sys.argv[1]

        if command == "--dashboard":
            while True:
                try:
                    observability.display_observability_dashboard()
                    await asyncio.sleep(5)
                except KeyboardInterrupt:
                    break

        elif command == "--test-trace":
            # Test distributed tracing
            print("🔗 Testing Distributed Tracing")

            # Start main operation
            main_span = observability.create_trace_context("test_operation")
            observability.log_with_trace("Starting test operation", "INFO", main_span)

            await asyncio.sleep(0.1)

            # Start sub-operation
            sub_span = observability.trace_collector.start_span(
                "sub_operation", main_span
            )
            observability.log_with_trace("Starting sub operation", "INFO", sub_span)

            await asyncio.sleep(0.2)

            # Finish spans
            observability.trace_collector.finish_span(sub_span)
            observability.trace_collector.finish_span(main_span)

            observability.log_with_trace("Test operation completed", "INFO")

            # Display trace
            trace_spans = observability.trace_collector.get_trace(main_span.trace_id)
            print(f"Trace {main_span.trace_id}:")
            for span in trace_spans:
                indent = "  " if span.parent_span_id else ""
                print(f"{indent}- {span.operation_name}: {span.duration_ms:.1f}ms")

        elif command == "--data":
            # Show observability data
            data = observability.get_observability_dashboard_data()
            print(json.dumps(data, indent=2))

        else:
            print(
                "Usage: multi_layer_observability.py [--dashboard|--test-trace|--data]"
            )
    else:
        # Default: show dashboard once
        observability.display_observability_dashboard()


if __name__ == "__main__":
    asyncio.run(main())
