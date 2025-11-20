#!/usr/bin/env python3
"""
Real Metric Collector for AiCan Dev Scientific Method

Replaces mock measurements with actual metric collection from:
- Test execution (pytest)
- Performance benchmarks
- System metrics
- API endpoints

Industry Pattern: AWS SageMaker (experiment tracking), Google Vertex AI (metrics)
"""

import subprocess
import time
import json
import statistics
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime, timezone


@dataclass
class MetricSample:
    """Single metric measurement"""
    name: str
    value: float
    timestamp: str
    metadata: Dict[str, any] = None


@dataclass
class MetricCollection:
    """Collection of metric samples for statistical analysis"""
    metric_name: str
    samples: List[float]
    mean: float
    median: float
    std_dev: float
    min: float
    max: float
    n: int
    collected_at: str

    @classmethod
    def from_samples(cls, metric_name: str, samples: List[float]) -> "MetricCollection":
        """Create collection from samples"""
        if not samples:
            raise ValueError(f"No samples provided for {metric_name}")

        return cls(
            metric_name=metric_name,
            samples=samples,
            mean=statistics.mean(samples),
            median=statistics.median(samples),
            std_dev=statistics.stdev(samples) if len(samples) > 1 else 0.0,
            min=min(samples),
            max=max(samples),
            n=len(samples),
            collected_at=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        )


class RealMetricCollector:
    """
    Collects actual metrics from running systems and tests.

    Replaces RapidExperimentRunner mock measurements with real data.
    """

    def __init__(self, workspace: Path = Path("/home/user/AiCan_2.0")):
        self.workspace = workspace

    def collect_pytest_metrics(
        self,
        test_paths: Optional[List[str]] = None,
        n_runs: int = 5
    ) -> Dict[str, MetricCollection]:
        """
        Collect metrics from pytest execution.

        Args:
            test_paths: Specific tests to run (None = all tests)
            n_runs: Number of runs for statistical significance

        Returns:
            Dict of metric_name -> MetricCollection
        """
        metrics = {
            'success_rate': [],
            'execution_time_ms': [],
            'passed_tests': [],
            'failed_tests': []
        }

        for run in range(n_runs):
            result = self._run_pytest(test_paths)

            metrics['success_rate'].append(result['success_rate'])
            metrics['execution_time_ms'].append(result['duration_ms'])
            metrics['passed_tests'].append(result['passed'])
            metrics['failed_tests'].append(result['failed'])

            # Brief delay between runs
            if run < n_runs - 1:
                time.sleep(0.1)

        # Convert to MetricCollection objects
        collections = {}
        for metric_name, samples in metrics.items():
            if samples:  # Only include if we have samples
                collections[metric_name] = MetricCollection.from_samples(
                    metric_name, samples
                )

        return collections

    def _run_pytest(self, test_paths: Optional[List[str]] = None) -> Dict:
        """
        Execute pytest and extract metrics.

        Returns:
            Dict with passed, failed, duration_ms, success_rate
        """
        # Build pytest command
        cmd = ['pytest', '--tb=short', '-q', '--json-report', '--json-report-file=/tmp/pytest_report.json']

        if test_paths:
            cmd.extend(test_paths)
        else:
            cmd.append('tests/')  # Default to all tests

        start_time = time.time()

        try:
            result = subprocess.run(
                cmd,
                cwd=self.workspace,
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout
            )

            duration_ms = (time.time() - start_time) * 1000

            # Try to parse JSON report if available
            report_path = Path('/tmp/pytest_report.json')
            if report_path.exists():
                with open(report_path) as f:
                    report = json.load(f)

                passed = report.get('summary', {}).get('passed', 0)
                failed = report.get('summary', {}).get('failed', 0)
            else:
                # Fallback: parse output
                passed = result.stdout.count(' PASSED')
                failed = result.stdout.count(' FAILED')

            total = passed + failed
            success_rate = passed / total if total > 0 else 0.0

            return {
                'passed': passed,
                'failed': failed,
                'total': total,
                'success_rate': success_rate,
                'duration_ms': duration_ms,
                'exit_code': result.returncode
            }

        except subprocess.TimeoutExpired:
            return {
                'passed': 0,
                'failed': 1,
                'total': 1,
                'success_rate': 0.0,
                'duration_ms': 300000,  # Timeout duration
                'exit_code': -1
            }
        except Exception as e:
            print(f"Warning: pytest execution failed: {e}")
            return {
                'passed': 0,
                'failed': 1,
                'total': 1,
                'success_rate': 0.0,
                'duration_ms': 0,
                'exit_code': -1
            }

    def collect_api_metrics(
        self,
        endpoint_url: str,
        n_requests: int = 30
    ) -> Dict[str, MetricCollection]:
        """
        Collect API performance metrics.

        Args:
            endpoint_url: API endpoint to test
            n_requests: Number of requests for statistical significance

        Returns:
            Dict of metric_name -> MetricCollection
        """
        metrics = {
            'latency_p95_ms': [],
            'latency_p50_ms': [],
            'error_rate': [],
            'success_rate': []
        }

        latencies = []
        errors = 0

        for i in range(n_requests):
            start = time.time()

            try:
                result = subprocess.run(
                    ['curl', '-s', '-o', '/dev/null', '-w', '%{http_code}', endpoint_url],
                    capture_output=True,
                    text=True,
                    timeout=30
                )

                latency_ms = (time.time() - start) * 1000
                latencies.append(latency_ms)

                status_code = result.stdout.strip()
                if not status_code.startswith('2'):
                    errors += 1

            except Exception:
                errors += 1
                latencies.append(30000)  # Timeout

        # Calculate metrics
        latencies_sorted = sorted(latencies)
        p50_idx = int(len(latencies_sorted) * 0.50)
        p95_idx = int(len(latencies_sorted) * 0.95)

        return {
            'latency_p95_ms': MetricCollection.from_samples(
                'latency_p95_ms',
                [latencies_sorted[p95_idx]]
            ),
            'latency_p50_ms': MetricCollection.from_samples(
                'latency_p50_ms',
                [latencies_sorted[p50_idx]]
            ),
            'error_rate': MetricCollection.from_samples(
                'error_rate',
                [errors / n_requests]
            ),
            'success_rate': MetricCollection.from_samples(
                'success_rate',
                [(n_requests - errors) / n_requests]
            )
        }

    def collect_custom_metric(
        self,
        metric_name: str,
        measurement_fn: callable,
        n_samples: int = 30
    ) -> MetricCollection:
        """
        Collect custom metric using provided measurement function.

        Args:
            metric_name: Name of the metric
            measurement_fn: Function that returns a float measurement
            n_samples: Number of samples to collect

        Returns:
            MetricCollection
        """
        samples = []

        for i in range(n_samples):
            try:
                value = measurement_fn()
                samples.append(float(value))
            except Exception as e:
                print(f"Warning: measurement {i+1} failed: {e}")
                # Continue collecting other samples

        if not samples:
            raise ValueError(f"No valid samples collected for {metric_name}")

        return MetricCollection.from_samples(metric_name, samples)

    def collect_baseline_metrics(
        self,
        metric_specs: List[Dict[str, str]],
        test_paths: Optional[List[str]] = None
    ) -> Dict[str, MetricCollection]:
        """
        Collect baseline metrics based on metric specifications.

        Args:
            metric_specs: List of metric specifications (name, type)
            test_paths: Test paths for pytest metrics

        Returns:
            Dict of metric_name -> MetricCollection
        """
        collections = {}

        for spec in metric_specs:
            metric_name = spec.get('name', '')
            metric_type = spec.get('type', 'auto')

            # Auto-detect metric type from name
            if metric_type == 'auto':
                if 'rate' in metric_name.lower() or 'success' in metric_name.lower():
                    metric_type = 'pytest'
                elif 'latency' in metric_name.lower() or 'time' in metric_name.lower():
                    metric_type = 'pytest'
                else:
                    metric_type = 'pytest'  # Default

            # Collect metrics based on type
            if metric_type == 'pytest':
                pytest_collections = self.collect_pytest_metrics(test_paths, n_runs=5)

                # Map metric names
                if metric_name in pytest_collections:
                    collections[metric_name] = pytest_collections[metric_name]
                elif metric_name == 'success_rate' and 'success_rate' in pytest_collections:
                    collections[metric_name] = pytest_collections['success_rate']
                elif 'execution_time' in metric_name and 'execution_time_ms' in pytest_collections:
                    collections[metric_name] = pytest_collections['execution_time_ms']

        return collections


# Example usage
if __name__ == '__main__':
    collector = RealMetricCollector()

    print("="*80)
    print("Real Metric Collector - Example")
    print("="*80)
    print()

    # Collect pytest metrics
    print("Collecting pytest metrics (5 runs)...")
    pytest_metrics = collector.collect_pytest_metrics(
        test_paths=['tests/test_88_comprehensive.py'],
        n_runs=5
    )

    for metric_name, collection in pytest_metrics.items():
        print(f"\n{metric_name}:")
        print(f"  Mean: {collection.mean:.2f}")
        print(f"  Median: {collection.median:.2f}")
        print(f"  Std Dev: {collection.std_dev:.2f}")
        print(f"  Range: [{collection.min:.2f}, {collection.max:.2f}]")
        print(f"  Samples: n={collection.n}")

    print("\n" + "="*80)
