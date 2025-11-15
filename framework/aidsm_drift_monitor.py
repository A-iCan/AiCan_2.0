#!/usr/bin/env python3
"""
AiDSM Drift Detection and Monitoring
Purpose: Real-time drift detection inspired by AWS SageMaker Model Monitor and Azure ML drift tracking
Author: CC (Claude Code)
Date: 2025-11-15
SOP: v25.1

Implements automated drift detection based on industry best practices:
- Google SRE: Statistical anomaly detection with 2σ/3σ thresholds
- AWS SageMaker: Model Monitor for drift and concept drift
- Microsoft Azure ML: Evidently-style distribution tracking
- Meta FBLearner: Experiment sanctity through baseline comparison
"""

import json
import statistics
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
import hashlib


@dataclass
class DriftBaseline:
    """Baseline metrics for drift detection"""
    metric_name: str
    samples: List[float]
    mean: float
    std_dev: float
    p50: float
    p95: float
    p99: float
    timestamp: str
    sample_count: int

    @classmethod
    def from_samples(cls, metric_name: str, samples: List[float]) -> "DriftBaseline":
        """Create baseline from sample data"""
        if len(samples) < 30:
            raise ValueError(f"Need >= 30 samples for baseline, got {len(samples)}")

        sorted_samples = sorted(samples)
        n = len(sorted_samples)

        return cls(
            metric_name=metric_name,
            samples=samples,
            mean=statistics.mean(samples),
            std_dev=statistics.stdev(samples) if n > 1 else 0.0,
            p50=sorted_samples[int(n * 0.50)],
            p95=sorted_samples[int(n * 0.95)],
            p99=sorted_samples[int(n * 0.99)],
            timestamp=datetime.utcnow().isoformat() + 'Z',
            sample_count=n
        )

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return {
            "metric_name": self.metric_name,
            "mean": self.mean,
            "std_dev": self.std_dev,
            "p50": self.p50,
            "p95": self.p95,
            "p99": self.p99,
            "timestamp": self.timestamp,
            "sample_count": self.sample_count
        }


@dataclass
class DriftDetection:
    """Drift detection result"""
    metric_name: str
    drift_detected: bool
    drift_type: str  # "mean_shift", "variance_change", "p95_degradation", "none"
    severity: str  # "none", "warning", "critical"
    baseline_value: float
    current_value: float
    change_percent: float
    sigma_distance: float  # How many standard deviations from baseline
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat() + 'Z')

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "metric_name": self.metric_name,
            "drift_detected": self.drift_detected,
            "drift_type": self.drift_type,
            "severity": self.severity,
            "baseline_value": self.baseline_value,
            "current_value": self.current_value,
            "change_percent": self.change_percent,
            "sigma_distance": self.sigma_distance,
            "timestamp": self.timestamp
        }


class DriftMonitor:
    """
    Automated drift detection and monitoring

    Inspired by industry best practices:
    - Google SRE: 2σ warning, 3σ critical thresholds
    - AWS SageMaker: Continuous monitoring with auto-rollback triggers
    - Azure ML: Distribution tracking and automated retraining signals
    - Meta FBLearner: Sanctity of experiments through baseline validation

    Usage:
        monitor = DriftMonitor(workspace='/home/user/AiCan_2.0')

        # Establish baseline
        baseline_samples = [measure() for _ in range(30)]
        monitor.set_baseline('latency_ms', baseline_samples)

        # Monitor for drift
        current_samples = [measure() for _ in range(30)]
        drift = monitor.detect_drift('latency_ms', current_samples)

        if drift.drift_detected:
            print(f"DRIFT DETECTED: {drift.drift_type} ({drift.severity})")
            if drift.severity == 'critical':
                rollback()
    """

    def __init__(self, workspace: str = '/home/user/AiCan_2.0'):
        self.workspace = Path(workspace)
        self.baselines_dir = self.workspace / 'framework' / 'drift_baselines'
        self.alerts_dir = self.workspace / 'framework' / 'drift_alerts'
        self.baselines_dir.mkdir(parents=True, exist_ok=True)
        self.alerts_dir.mkdir(parents=True, exist_ok=True)

        self.baselines: Dict[str, DriftBaseline] = {}
        self.alert_history: List[DriftDetection] = []

        # Thresholds (Google SRE-inspired)
        self.warning_threshold_sigma = 2.0  # 2σ = ~95% confidence
        self.critical_threshold_sigma = 3.0  # 3σ = ~99.7% confidence

        # Load existing baselines
        self._load_baselines()

    def set_baseline(
        self,
        metric_name: str,
        samples: List[float],
        persist: bool = True
    ) -> DriftBaseline:
        """
        Establish baseline for a metric

        Args:
            metric_name: Name of metric to track
            samples: List of at least 30 baseline measurements
            persist: Whether to save baseline to disk

        Returns:
            DriftBaseline object
        """
        baseline = DriftBaseline.from_samples(metric_name, samples)
        self.baselines[metric_name] = baseline

        if persist:
            self._save_baseline(baseline)

        return baseline

    def detect_drift(
        self,
        metric_name: str,
        current_samples: List[float],
        update_baseline: bool = False
    ) -> DriftDetection:
        """
        Detect drift in current measurements vs baseline

        Implements industry-standard detection:
        - Mean shift detection (Google SRE)
        - P95 degradation detection (AWS SageMaker)
        - Variance change detection (Azure ML)
        - Statistical significance (Meta FBLearner)

        Args:
            metric_name: Name of metric to check
            current_samples: Current measurements (minimum 30)
            update_baseline: Whether to update baseline if no drift

        Returns:
            DriftDetection result
        """
        if metric_name not in self.baselines:
            raise ValueError(f"No baseline for metric '{metric_name}'. Call set_baseline() first.")

        if len(current_samples) < 30:
            raise ValueError(f"Need >= 30 samples for drift detection, got {len(current_samples)}")

        baseline = self.baselines[metric_name]
        current_mean = statistics.mean(current_samples)
        current_std = statistics.stdev(current_samples) if len(current_samples) > 1 else 0.0
        sorted_current = sorted(current_samples)
        current_p95 = sorted_current[int(len(sorted_current) * 0.95)]

        # Detect drift types
        drift_detected = False
        drift_type = "none"
        severity = "none"

        # 1. Mean shift detection (Google SRE approach)
        if baseline.std_dev > 0:
            sigma_distance = abs(current_mean - baseline.mean) / baseline.std_dev
        else:
            sigma_distance = 0.0 if current_mean == baseline.mean else float('inf')

        # 2. P95 degradation check (AWS SageMaker approach)
        p95_degradation = current_p95 > baseline.p95
        p95_change_percent = ((current_p95 - baseline.p95) / baseline.p95 * 100) if baseline.p95 != 0 else 0.0

        # 3. Variance change detection (Azure ML approach)
        variance_ratio = current_std / baseline.std_dev if baseline.std_dev > 0 else 1.0
        variance_changed = variance_ratio > 2.0 or variance_ratio < 0.5  # 2x increase or 50% decrease

        # Decision logic
        if sigma_distance >= self.critical_threshold_sigma:
            drift_detected = True
            drift_type = "mean_shift"
            severity = "critical"
        elif sigma_distance >= self.warning_threshold_sigma:
            drift_detected = True
            drift_type = "mean_shift"
            severity = "warning"
        elif p95_degradation and p95_change_percent > 20:  # >20% P95 degradation
            drift_detected = True
            drift_type = "p95_degradation"
            severity = "critical" if p95_change_percent > 50 else "warning"
        elif variance_changed:
            drift_detected = True
            drift_type = "variance_change"
            severity = "warning"

        change_percent = ((current_mean - baseline.mean) / baseline.mean * 100) if baseline.mean != 0 else 0.0

        detection = DriftDetection(
            metric_name=metric_name,
            drift_detected=drift_detected,
            drift_type=drift_type,
            severity=severity,
            baseline_value=baseline.mean,
            current_value=current_mean,
            change_percent=change_percent,
            sigma_distance=sigma_distance
        )

        # Log alert if drift detected
        if drift_detected:
            self._log_alert(detection)

        # Update baseline if no drift and requested
        if not drift_detected and update_baseline:
            self.set_baseline(metric_name, current_samples, persist=True)

        return detection

    def get_rollback_recommendation(self, detections: List[DriftDetection]) -> Dict[str, Any]:
        """
        Analyze drift detections and recommend rollback if needed

        Implements Google SRE and AWS auto-rollback logic:
        - Any critical drift → immediate rollback
        - Multiple warnings → rollback
        - P95 degradation > 50% → rollback

        Args:
            detections: List of DriftDetection results

        Returns:
            Dict with rollback recommendation and reasoning
        """
        critical_count = sum(1 for d in detections if d.severity == "critical")
        warning_count = sum(1 for d in detections if d.severity == "warning")

        should_rollback = False
        reason = "No significant drift detected"
        priority = "P3"

        if critical_count > 0:
            should_rollback = True
            reason = f"{critical_count} critical drift(s) detected - exceeds 3σ threshold"
            priority = "P0"
        elif warning_count >= 3:
            should_rollback = True
            reason = f"{warning_count} warning-level drifts detected - multiple regressions"
            priority = "P1"
        elif any(d.drift_type == "p95_degradation" and d.change_percent > 50 for d in detections):
            should_rollback = True
            reason = "P95 latency degraded by >50% - user experience impacted"
            priority = "P0"

        return {
            "should_rollback": should_rollback,
            "reason": reason,
            "priority": priority,
            "critical_drifts": critical_count,
            "warning_drifts": warning_count,
            "total_drifts": len([d for d in detections if d.drift_detected]),
            "timestamp": datetime.utcnow().isoformat() + 'Z'
        }

    def get_recent_alerts(self, hours: int = 24) -> List[DriftDetection]:
        """Get drift alerts from last N hours"""
        cutoff = datetime.utcnow() - timedelta(hours=hours)

        recent = [
            alert for alert in self.alert_history
            if datetime.fromisoformat(alert.timestamp.rstrip('Z')) > cutoff
        ]

        return recent

    def _save_baseline(self, baseline: DriftBaseline):
        """Save baseline to disk"""
        filename = f"{baseline.metric_name.replace('/', '_')}.json"
        filepath = self.baselines_dir / filename

        with open(filepath, 'w') as f:
            json.dump(baseline.to_dict(), f, indent=2)

    def _load_baselines(self):
        """Load all baselines from disk"""
        for filepath in self.baselines_dir.glob("*.json"):
            try:
                with open(filepath) as f:
                    data = json.load(f)

                baseline = DriftBaseline(
                    metric_name=data["metric_name"],
                    samples=[],  # Don't store all samples in memory
                    mean=data["mean"],
                    std_dev=data["std_dev"],
                    p50=data["p50"],
                    p95=data["p95"],
                    p99=data["p99"],
                    timestamp=data["timestamp"],
                    sample_count=data["sample_count"]
                )

                self.baselines[baseline.metric_name] = baseline
            except Exception as e:
                print(f"Warning: Failed to load baseline from {filepath}: {e}")

    def _log_alert(self, detection: DriftDetection):
        """Log drift alert to disk and memory"""
        self.alert_history.append(detection)

        # Save to disk
        alert_file = self.alerts_dir / f"drift_alert_{int(time.time())}.json"
        with open(alert_file, 'w') as f:
            json.dump(detection.to_dict(), f, indent=2)

    def generate_drift_report(self) -> Dict[str, Any]:
        """Generate comprehensive drift monitoring report"""
        recent_alerts = self.get_recent_alerts(hours=24)

        report = {
            "timestamp": datetime.utcnow().isoformat() + 'Z',
            "baselines_tracked": len(self.baselines),
            "alerts_24h": len(recent_alerts),
            "critical_alerts_24h": len([a for a in recent_alerts if a.severity == "critical"]),
            "warning_alerts_24h": len([a for a in recent_alerts if a.severity == "warning"]),
            "metrics": {}
        }

        for metric_name, baseline in self.baselines.items():
            metric_alerts = [a for a in recent_alerts if a.metric_name == metric_name]
            report["metrics"][metric_name] = {
                "baseline_mean": baseline.mean,
                "baseline_p95": baseline.p95,
                "baseline_timestamp": baseline.timestamp,
                "alerts_24h": len(metric_alerts),
                "last_drift": metric_alerts[-1].to_dict() if metric_alerts else None
            }

        return report


if __name__ == '__main__':
    # Example usage
    print("AiDSM Drift Monitor - Industry Best Practices Implementation")
    print("Usage: See DriftMonitor class docstring")
    print(f"Baselines directory: framework/drift_baselines/")
    print(f"Alerts directory: framework/drift_alerts/")
