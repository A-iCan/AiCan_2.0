"""Metrics Collection - Golden signals (RED metrics)"""

from dataclasses import dataclass, field
from typing import Dict, List, Any
from datetime import datetime, timezone
import statistics
import logging

logger = logging.getLogger(__name__)


@dataclass
class GoldenSignals:
    """RED metrics: Rate, Errors, Duration"""
    requests: int = 0
    errors: int = 0
    error_rate_percent: float = 0.0
    
    duration_ms_samples: List[float] = field(default_factory=list)
    latency_p50_ms: float = 0.0
    latency_p95_ms: float = 0.0
    latency_p99_ms: float = 0.0
    
    success_rate_percent: float = 100.0


class MetricsCollector:
    """Collect and analyze golden signals"""
    
    def __init__(self):
        self.signals = GoldenSignals()
        self.history: List[GoldenSignals] = []
    
    def record_request(self, duration_ms: float, error: bool = False) -> None:
        """Record a single request"""
        self.signals.requests += 1
        if error:
            self.signals.errors += 1
        self.signals.duration_ms_samples.append(duration_ms)
        self._calculate_metrics()
    
    def _calculate_metrics(self) -> None:
        """Calculate all metrics"""
        self.signals.error_rate_percent = (
            (self.signals.errors / self.signals.requests * 100)
            if self.signals.requests > 0 else 0.0
        )
        self.signals.success_rate_percent = 100 - self.signals.error_rate_percent
        
        if self.signals.duration_ms_samples:
            sorted_durations = sorted(self.signals.duration_ms_samples)
            self.signals.latency_p50_ms = statistics.median(sorted_durations)
            self.signals.latency_p95_ms = sorted_durations[int(len(sorted_durations) * 0.95)]
            self.signals.latency_p99_ms = sorted_durations[int(len(sorted_durations) * 0.99)]
    
    def get_metrics_dict(self) -> Dict[str, float]:
        """Export metrics as dictionary"""
        return {
            "error_rate_percent": self.signals.error_rate_percent,
            "latency_p95_ms": self.signals.latency_p95_ms,
            "success_rate_percent": self.signals.success_rate_percent,
        }
